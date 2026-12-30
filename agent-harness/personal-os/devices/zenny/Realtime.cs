using System;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

// One explicitly chosen client area. No desktop fallback, input or transport service.
static partial class Realtime
{
    [StructLayout(LayoutKind.Sequential)]
    struct Rect { public int left, top, right, bottom; }
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h, out Rect r);
    [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr value);
    sealed class Frame
    {
        public int width, height;
        public long sequence, tick;
        public string png;
        public object patches, metrics;
        public int outputWidth, outputHeight;
    }
    sealed partial class Session
    {
        internal IntPtr hwnd;
        internal uint pid, tid;
        internal int interval;
        internal bool pixels;
        internal Func<Frame, bool> deliver;
        internal int budget;
        internal readonly Stopwatch clock = Stopwatch.StartNew();
        internal readonly object gate = new object();
        internal readonly ManualResetEvent stop = new ManualResetEvent(false);
        internal Frame latest;
        internal string reason;
        internal long samples, changes, replaced, unstable;
        internal void End(string why)
        {
            lock (gate)
            {
                if (reason == null) reason = why;
                stop.Set();
                Monitor.PulseAll(gate);
            }
        }
        internal bool Bound()
        {
            uint owner;
            return tid != 0 && GetWindowThreadProcessId(hwnd, out owner) == tid && owner == pid;
        }
        internal void Capture()
        {
            try
            {
                SetThreadDpiAwarenessContext(new IntPtr(-4));
                while (!stop.WaitOne(0))
                {
                    long start = clock.ElapsedMilliseconds;
                    if (!Bound()) { End("TARGET_LOST"); return; }
                    Rect r, after;
                    if (!GetClientRect(hwnd, out r) || r.right <= 0 || r.bottom <= 0 || !IsWindowVisible(hwnd) || IsIconic(hwnd))
                    { End("TARGET_UNAVAILABLE"); return; }
                    using (var image = new Bitmap(r.right, r.bottom, PixelFormat.Format24bppRgb))
                    {
                        using (var g = Graphics.FromImage(image))
                        {
                            IntPtr dc = g.GetHdc();
                            try
                            {
                                if (!PrintWindow(hwnd, dc, 1)) { End("CAPTURE_FAILED"); return; }
                            }
                            finally { g.ReleaseHdc(dc); }
                        }
                        if (!Bound()) { End("TARGET_LOST"); return; }
                        if (!GetClientRect(hwnd, out after) || after.right != r.right ||
                            after.bottom != r.bottom || !IsWindowVisible(hwnd) || IsIconic(hwnd)) Interlocked.Increment(ref unstable);
                        else Publish(image, start);
                    }
                    if (deliver != null)
                    {
                        if (latest != null)
                        {
                            if (deliver(latest)) return;
                            latest = null;
                        }
                        if (clock.ElapsedMilliseconds >= budget) { End("UNCHANGED"); return; }
                    }
                    long wait = interval - (clock.ElapsedMilliseconds - start);
                    if (deliver != null) wait = Math.Min(wait, budget - clock.ElapsedMilliseconds);
                    if (wait > 0) stop.WaitOne((int)wait);
                    else Thread.Yield();
                }
            }
            catch (Exception e) { End(e.GetType().Name); }
        }
    }

    public static int Run(string[] args)
    {
        if (args.Length < 4 || args.Length > 5 || (args.Length == 5 && args[4] != "png" && args[4] != "tiles"))
            throw new ArgumentException();
        var s = new Session { hwnd = new IntPtr(long.Parse(args[1])), pid = uint.Parse(args[2]),
                              interval = int.Parse(args[3]), pixels = args.Length == 5, tiles = args.Length == 5 && args[4] == "tiles" };
        if (s.interval < 0) throw new ArgumentException();
        uint owner;
        s.tid = GetWindowThreadProcessId(s.hwnd, out owner);
        using (var writer = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)))
        {
            writer.AutoFlush = true;
            if (s.tid == 0 || owner != s.pid)
            {
                writer.WriteLine(Zenny.Json(new { type = "end", reason = "TARGET_MISMATCH" }));
                return 1;
            }
            var input = new Thread(delegate() {
                try {
                    using (var reader = new StreamReader(Console.OpenStandardInput()))
                    {
                        string line;
                        while ((line = reader.ReadLine()) != null && line != "stop") {}
                    }
                    s.End("STOPPED");
                } catch (IOException) { s.End("INPUT_CLOSED"); }
            });
            input.IsBackground = true;
            input.Start();
            var capture = new Thread(s.Capture);
            capture.IsBackground = true;
            capture.Start();
            long sent = 0, lastSent = 0, patches = 0;
            while (true)
            {
                Frame frame;
                lock (s.gate)
                {
                    while (s.reason == null && s.latest == null) Monitor.Wait(s.gate);
                    if (s.reason != null) break;
                    frame = s.latest;
                    s.latest = null;
                }
                if (!s.Bound()) { s.End("TARGET_LOST"); break; }
                if (frame.patches != null && lastSent != frame.sequence - 1)
                { s.End("BASE_MISMATCH"); break; }
                writer.WriteLine(Zenny.Json(new { type = "frame", seq = frame.sequence,
                    captureMs = frame.tick, emitMs = s.clock.ElapsedMilliseconds,
                    width = frame.width, height = frame.height,
                    frame.metrics, png = frame.png, tiles = frame.patches, baseSeq = frame.patches == null ? 0 : lastSent }));
                lastSent = frame.sequence;
                if (frame.patches != null) patches++;
                sent++;
            }
            lock (s.gate)
                writer.WriteLine(Zenny.Json(new { type = "end", reason = s.reason,
                    samples = s.samples, changes = s.changes, sent = sent, replaced = s.replaced,
                    patchFrames = patches, unstable = s.unstable, elapsedMs = s.clock.ElapsedMilliseconds }));
            return s.reason == "STOPPED" ? 0 : 1;
        }
    }
}
