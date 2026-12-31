using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

// Hardware capture. ABI from Windows.Graphics.Capture metadata,
// windows.graphics.capture.interop.h, windows.graphics.directx.direct3d11.interop.h
// and d3d11.h. No SDK assembly or third-party runtime on the device.
sealed class Gpu : IDisposable
{
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr window, out uint pid);
    [DllImport("combase.dll")] static extern int RoInitialize(int mode);
    [DllImport("combase.dll")] static extern void RoUninitialize();
    [DllImport("combase.dll")] static extern int WindowsCreateString(
        [MarshalAs(UnmanagedType.LPWStr)] string value, int length, out IntPtr result);
    [DllImport("combase.dll")] static extern int WindowsDeleteString(IntPtr value);
    [DllImport("combase.dll")] static extern int RoGetActivationFactory(IntPtr name, ref Guid iid, out IntPtr result);
    [DllImport("d3d11.dll")] static extern int D3D11CreateDevice(IntPtr adapter, int driver, IntPtr software,
        int flags, IntPtr levels, int count, int sdk, out IntPtr device, out int level, out IntPtr context);
    [DllImport("d3d11.dll")] static extern int CreateDirect3D11DeviceFromDXGIDevice(IntPtr dxgi, out IntPtr device);

    [StructLayout(LayoutKind.Sequential)]
    struct Dimensions { public int width, height; }
    [StructLayout(LayoutKind.Sequential)]
    struct TextureDesc
    {
        public int width, height, mips, arraySize, format, samples, quality, usage, bind, cpu, misc;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct Mapped { public IntPtr data; public int stride, depth; }

    delegate int ForWindow(IntPtr self, IntPtr window, ref Guid iid, out IntPtr item);
    delegate int GetSize(IntPtr self, out Dimensions size);
    delegate int CreatePool(IntPtr self, IntPtr device, int format, int buffers, Dimensions size, out IntPtr pool);
    delegate int CreateSession(IntPtr self, IntPtr item, out IntPtr session);
    delegate int Invoke(IntPtr self);
    delegate int GetObject(IntPtr self, out IntPtr result);
    delegate int GetInterface(IntPtr self, ref Guid iid, out IntPtr result);
    delegate void GetDesc(IntPtr self, out TextureDesc desc);
    delegate int CreateTexture(IntPtr self, ref TextureDesc desc, IntPtr initial, out IntPtr texture);
    delegate void CopyResource(IntPtr self, IntPtr destination, IntPtr source);
    delegate int Map(IntPtr self, IntPtr texture, int index, int mode, int flags, out Mapped result);
    delegate void Unmap(IntPtr self, IntPtr texture, int index);

    static T Slot<T>(IntPtr obj, int index) where T : class
    {
        var entry = Marshal.ReadIntPtr(Marshal.ReadIntPtr(obj), index * IntPtr.Size);
        return (T)(object)Marshal.GetDelegateForFunctionPointer(entry, typeof(T));
    }
    static void Check(int hr) { if (hr < 0) Marshal.ThrowExceptionForHR(hr, new IntPtr(-1)); }
    readonly Stack<Action> cleanup = new Stack<Action>();
    public void Dispose() { while (cleanup.Count > 0) cleanup.Pop()(); }

    void Own(IntPtr ptr, bool close = false)
    {
        if (ptr == IntPtr.Zero) throw new InvalidOperationException();
        cleanup.Push(delegate { Marshal.Release(ptr); });
        if (close)
        {
            var closable = Query(ptr, "30d5a829-7fa4-4026-83bb-d75bae4ea99e");
            cleanup.Push(delegate { Slot<Invoke>(closable, 6)(closable); });
        }
    }
    IntPtr Query(IntPtr ptr, string id)
    {
        var iid = new Guid(id);
        IntPtr result;
        Check(Marshal.QueryInterface(ptr, ref iid, out result));
        Own(result);
        return result;
    }
    IntPtr Factory(string type, string id)
    {
        var iid = new Guid(id);
        string full = "Windows.Graphics.Capture." + type;
        IntPtr name, result;
        Check(WindowsCreateString(full, full.Length, out name));
        try { Check(RoGetActivationFactory(name, ref iid, out result)); }
        finally { WindowsDeleteString(name); }
        Own(result);
        return result;
    }
    bool captured;
    bool tiles;
    volatile bool stop;
    Action<object, string> publish;

    // One explicit live subscription per MCP connection. Never queue frames.
    internal sealed class Subscription
    {
        readonly IntPtr window;
        readonly uint owner, thread;
        readonly object gate = new object();
        readonly Gpu gpu = new Gpu();
        readonly Thread worker;
        object latest, terminal;
        string token;
        long version, delivered;
        readonly Stopwatch clock = Stopwatch.StartNew();
        long observed;

        internal Subscription(long root, uint pid)
        {
            window = new IntPtr(root);
            owner = pid;
            uint actual;
            thread = GetWindowThreadProcessId(window, out actual);
            if (!Bound(window, owner, thread)) { terminal = new { status = "TARGET_MISMATCH" }; return; }
            gpu.publish = delegate(object row, string digest) {
                lock (gate)
                {
                    latest = row;
                    token = digest;
                    observed = clock.ElapsedMilliseconds;
                    version++;
                    Monitor.PulseAll(gate);
                }
            };
            worker = new Thread(Run) { IsBackground = true };
            worker.SetApartmentState(ApartmentState.MTA);
            worker.Start();
        }

        void Run()
        {
            object end;
            try { using (gpu) end = gpu.Capture(window, owner, 0, null); }
            catch (Exception e) { end = new { status = "FAILED", gpu.stage, code = e.HResult }; }
            lock (gate)
            {
                terminal = end;
                latest = null;
                Monitor.PulseAll(gate);
            }
        }

        internal bool Close()
        {
            gpu.stop = true;
            return worker == null || worker.Join(5000);
        }

        internal object Read(long root, uint pid, string previous, int wait)
        {
            if (wait < 0) throw new ArgumentException();
            if (root != window.ToInt64() || pid != owner)
                return Mcp.Result(new { status = "TARGET_MISMATCH" }, true);
            long start = clock.ElapsedMilliseconds;
            object frame;
            long skipped, age;
            lock (gate)
            {
                while (terminal == null && (latest == null || token == previous))
                {
                    long remaining = wait - (clock.ElapsedMilliseconds - start);
                    if (remaining <= 0) break;
                    Monitor.Wait(gate, (int)remaining);
                }
                if (terminal != null) return Mcp.Result(terminal, true);
                if (!Bound(window, owner, thread)) return Mcp.Result(new { status = "TARGET_MISMATCH" }, true);
                if (latest == null) return Mcp.Result(new { status = "TIMEOUT" }, true);
                age = clock.ElapsedMilliseconds - observed;
                if (token == previous) return Mcp.Result(new { status = "UNCHANGED", token, ageMs = age }, false);
                frame = latest;
                skipped = Math.Max(0L, version - delivered - 1);
                delivered = version;
            }
            return Mcp.GpuImage(frame, age, skipped);
        }
    }
    int keyRequested;

    void Commands()
    {
        try
        {
            using (var input = new StreamReader(Console.OpenStandardInput()))
            {
                string line;
                while ((line = input.ReadLine()) != null && line != "stop")
                    if (line == "key") Interlocked.Exchange(ref keyRequested, 1);
            }
        }
        catch (IOException) {}
        finally { stop = true; }
    }

    string stage = "target";
    static bool Bound(IntPtr window, uint pid, uint thread)
    {
        uint owner;
        return thread != 0 && pid != 0 && GetWindowThreadProcessId(window, out owner) == thread && owner == pid;
    }

    const int Bgra = 87;
    object Capture(IntPtr window, uint pid, int count, StreamWriter output)
    {
        var clock = Stopwatch.StartNew();
        uint owner;
        uint thread = GetWindowThreadProcessId(window, out owner);
        if (!Bound(window, pid, thread)) return new { status = "TARGET_MISMATCH" };
        stage = "activation";
        Check(RoInitialize(1));
        cleanup.Push(RoUninitialize);
        var factory = Factory("GraphicsCaptureItem", "3628e81b-3cac-4c60-b7f4-23ce0e0c3356");
        var iid = new Guid("79c3f95b-31f7-4ec2-a464-632ef5d30760");
        IntPtr item, device, context, wrapped, pool, session, frame, surface, texture, staging;
        stage = "window";
        Check(Slot<ForWindow>(factory, 3)(factory, window, ref iid, out item));
        Own(item);
        Dimensions size, content;
        Check(Slot<GetSize>(item, 7)(item, out size));
        if (size.width <= 0 || size.height <= 0) return new { status = "EMPTY" };

        stage = "hardware";
        int level;
        // D3D_DRIVER_TYPE_HARDWARE and D3D11_CREATE_DEVICE_BGRA_SUPPORT.
        Check(D3D11CreateDevice(IntPtr.Zero, 1, IntPtr.Zero, 32, IntPtr.Zero, 0, 7, out device, out level, out context));
        Own(device);
        Own(context);
        var dxgi = Query(device, "54ec77fa-1377-44e6-8c32-88fd5f44c84c");
        Check(CreateDirect3D11DeviceFromDXGIDevice(dxgi, out wrapped));
        Own(wrapped);
        var direct = Query(wrapped, "a37624ab-8d5f-4650-9d3e-9eae3d9bc670");
        stage = "pool";
        var statics = Factory("Direct3D11CaptureFramePool", "589b103f-6bbc-5df5-a991-02e28b3b66d5");
        Check(Slot<CreatePool>(statics, 6)(statics, direct, Bgra, 2, size, out pool));
        Own(pool, true);
        Check(Slot<CreateSession>(pool, 10)(pool, item, out session));
        Own(session, true);
        if (!Bound(window, pid, thread)) return new { status = "TARGET_MISMATCH" };
        stage = "capture";
        double setupMs = clock.Elapsed.TotalMilliseconds;
        Check(Slot<Invoke>(session, 6)(session));
        // Fixed dimensions for the lifetime of this capture. On resize the
        // client rebinds, so a single readback texture serves every frame.
        TextureDesc desc = new TextureDesc { width = size.width, height = size.height,
            mips = 1, arraySize = 1, format = Bgra, samples = 1, usage = 3, cpu = 0x20000 };
        Check(Slot<CreateTexture>(device, 5)(device, ref desc, IntPtr.Zero, out staging));
        Own(staging);
        int permanent = cleanup.Count;
        bool live = count == 0;
        if (live && publish == null) new Thread(Commands) { IsBackground = true }.Start();
        var history = live || count > 1 || tiles ? new Realtime.History() : null;
        int sent = 0;
        long duplicates = 0;
        double duplicateCompareMs = 0;
        double deadline = setupMs + 3000;
        while (true)
        {
            if (!live && clock.Elapsed.TotalMilliseconds >= deadline) return new { status = "TIMEOUT", sent, duplicates, duplicateCompareMs };
            object row;
            string digest;
            try
            {
                stage = "capture";
                if (!Bound(window, pid, thread)) return new { status = "TARGET_MISMATCH" };
                double start = sent == 0 ? setupMs : clock.Elapsed.TotalMilliseconds;
                var next = Slot<GetObject>(pool, 7);
                while (true)
                {
                    if (live && stop)
                    {
                        captured = true;
                        return new { status = "STOPPED", sent, duplicates, duplicateCompareMs };
                    }
                    if (live && !Bound(window, pid, thread)) return new { status = "TARGET_MISMATCH" };
                    Check(next(pool, out frame));
                    if (frame != IntPtr.Zero) break;
                    if (!live && clock.Elapsed.TotalMilliseconds >= deadline) return new { status = "TIMEOUT", sent, duplicates, duplicateCompareMs };
                    Thread.Sleep(2);
                }
                double received = clock.Elapsed.TotalMilliseconds;
                Own(frame, true);
                Check(Slot<GetSize>(frame, 8)(frame, out content));
                if (content.width != size.width || content.height != size.height) return new { status = "RESIZED" };
                stage = "readback";
                Check(Slot<GetObject>(frame, 6)(frame, out surface));
                Own(surface);
                var access = Query(surface, "a9b3d012-3df2-4ee3-b8d1-8695f457d3c1");
                iid = new Guid("6f15aaf2-d208-4e89-9ab4-489535d34f9c");
                Check(Slot<GetInterface>(access, 3)(access, ref iid, out texture));
                Own(texture);

                Slot<GetDesc>(texture, 10)(texture, out desc);
                if (desc.width != size.width || desc.height != size.height || desc.format != Bgra || desc.samples != 1 || desc.mips != 1 || desc.arraySize != 1)
                    throw new InvalidDataException();
                Slot<CopyResource>(context, 47)(context, staging, texture);
                Mapped pixels;
                Check(Slot<Map>(context, 14)(context, staging, 0, 1, 0, out pixels));
                try
                {
                    double mapped = clock.Elapsed.TotalMilliseconds;
                    using (var view = new Bitmap(size.width, size.height, pixels.stride, PixelFormat.Format32bppRgb, pixels.data))
                    using (var rgb = new Bitmap(size.width, size.height, PixelFormat.Format24bppRgb))
                    using (var stream = new MemoryStream())
                    {
                        using (var g = Graphics.FromImage(rgb)) g.DrawImageUnscaled(view, 0, 0);
                        double converted = clock.Elapsed.TotalMilliseconds;
                        // A lost base invalidates the delta chain. Only a fresh
                        // WGC sample can establish the next independent image.
                        if (live && Interlocked.Exchange(ref keyRequested, 0) != 0)
                            history = new Realtime.History();
                        bool reset = true;
                        var dirty = history == null ? null : history.Compare(rgb, tiles, out reset);
                        if (history != null && dirty == null)
                        {
                            duplicates++;
                            duplicateCompareMs += clock.Elapsed.TotalMilliseconds - converted;
                            continue;
                        }
                        double compared = clock.Elapsed.TotalMilliseconds;
                        int edge = Realtime.History.Edge;
                        bool key = !tiles || reset || dirty.Count ==
                            ((size.width + edge - 1) / edge) * ((size.height + edge - 1) / edge);
                        var patches = key ? null : Realtime.Patches(rgb, dirty);
                        if (key) rgb.Save(stream, ImageFormat.Png);
                        double encoded = clock.Elapsed.TotalMilliseconds;
                        if (!Bound(window, pid, thread)) return new { status = "TARGET_MISMATCH" };
                        string token = digest = key ? Zenny.Hash(stream) : null;
                        row = new { status = "CAPTURED", size.width, size.height, seq = ++sent, token,
                            setupMs = sent == 1 ? setupMs : 0, captureMs = received - start,
                            readbackMs = mapped - received, convertMs = converted - mapped,
                            compareMs = compared - converted, encodeMs = encoded - compared,
                            duplicates, duplicateCompareMs,
                            baseSeq = key ? 0 : sent - 1, tiles = patches,
                            metrics = tiles ? Realtime.Metrics(dirty, size.width, size.height, key) : null,
                            png = key ? Convert.ToBase64String(stream.GetBuffer(), 0, (int)stream.Length) : null };
                    }
                }
                finally { Slot<Unmap>(context, 15)(context, staging, 0); }
                if (sent == count) { captured = true; return row; }
            }
            finally { while (cleanup.Count > permanent) cleanup.Pop()(); }
            // A slow consumer must not hold the mapped resource or frame pool lease.
            if (publish != null) publish(row, digest);
            else output.WriteLine(Zenny.Json(row));
            deadline = clock.Elapsed.TotalMilliseconds + 3000;
        }
    }

    internal static int Run(string[] args)
    {
        if (args.Length < 3 || args.Length > 5 || (args.Length == 5 && args[4] != "tiles")) throw new ArgumentException();
        bool live = args.Length >= 4 && args[3] == "live";
        int count = live ? 0 : args.Length >= 4 ? int.Parse(args[3]) : 1;
        if (!live && count < 1) throw new ArgumentException();
        IntPtr window = new IntPtr(long.Parse(args[1]));
        uint pid = uint.Parse(args[2]);
        using (var output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)) { AutoFlush = true })
        {
            bool ok;
            output.WriteLine(Zenny.Json(Request(window, pid, count, output, out ok, args.Length == 5)));
            return ok ? 0 : 1;
        }
    }

    internal static object Request(IntPtr window, uint pid, int count, StreamWriter output, out bool ok, bool incremental = false)
    {
        bool success = false;
        object result = null;
        var worker = new Thread(delegate() {
            using (var gpu = new Gpu { tiles = incremental })
            {
                try { result = gpu.Capture(window, pid, count, output); success = gpu.captured; }
                catch (Exception e) { result = new { status = "FAILED", gpu.stage, error = e.GetType().Name, code = e.HResult }; }
            }
        });
        worker.IsBackground = true;
        worker.SetApartmentState(ApartmentState.MTA);
        worker.Start();
        bool done = worker.Join(count == 1 ? 10000 : Timeout.Infinite);
        ok = done && success;
        if (!done) return new { status = "TIMEOUT", stage = "worker" };
        return result;
    }
}
