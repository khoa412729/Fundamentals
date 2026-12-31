using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

// A real Explorer-style common dialog, owned by a disposable harness process.
// Its hook accepts only that dialog. No simulated keystrokes or global hooks.
internal static class Dialog
{
    delegate IntPtr Hook(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct OpenFileName
    {
        public int size;
        public IntPtr owner, instance, filter, custom;
        public int customLength, filterIndex;
        public IntPtr file;
        public int capacity;
        public IntPtr fileTitle;
        public int titleCapacity;
        public string directory, title;
        public uint flags;
        public ushort offset, extension;
        public IntPtr defaultExt, data;
        public Hook hook;
        public IntPtr template, reserved;
        public int reservedLength, extraFlags;
    }
    [DllImport("comdlg32.dll", CharSet = CharSet.Unicode)]
    static extern bool GetOpenFileName(ref OpenFileName options);
    [DllImport("comdlg32.dll")] static extern int CommDlgExtendedError();
    [DllImport("user32.dll")] static extern bool SetThreadDesktop(IntPtr desktop);
    [DllImport("user32.dll")] static extern IntPtr GetParent(IntPtr child);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr window, out uint pid);
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint GetClipboardSequenceNumber();

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr SendMessage(IntPtr h, uint msg, IntPtr w, string text);
    [DllImport("user32.dll")] static extern IntPtr SetTimer(IntPtr h, IntPtr id, uint delay, IntPtr callback);
    [DllImport("user32.dll")] static extern bool KillTimer(IntPtr h, IntPtr id);

    [DllImport("user32.dll")] static extern bool IsWindowEnabled(IntPtr window);
    [DllImport("user32.dll")] static extern IntPtr GetDlgItem(IntPtr window, int id);

    internal static string Validate(string path, string sha256)
    {
        string full = Path.GetFullPath(path);
        if (!String.Equals(full, path, StringComparison.Ordinal) || full.StartsWith(@"\\") ||
            full.IndexOf('"') >= 0 || full.EndsWith("\\") || full.Length >= 32768 ||
            !System.Text.RegularExpressions.Regex.IsMatch(sha256, @"\A[0-9a-fA-F]{64}\z") ||
            new DriveInfo(Path.GetPathRoot(full)).DriveType == DriveType.Network)
            throw new ArgumentException();
        return full;
    }

    static string Choose(string path, string desktop)
    {
        const int capacity = 32768;
        const uint Explorer = 0x80000, EnableHook = 0x20, NoRecent = 0x02000000,
            NoChangeDir = 8, NoDereferenceLinks = 0x100000, RequireFileAndPath = 0x1800;
        bool submitted = false, accepted = false;
        uint thread = GetCurrentThreadId();
        Hook callback = delegate(IntPtr child, uint msg, IntPtr w, IntPtr l) {
            // WM_NOTIFY, NMHDR.code follows two pointer-sized fields.
            if (msg == 0x4E && l != IntPtr.Zero)
            {
                int code = Marshal.ReadInt32(l, 2 * IntPtr.Size);
                // Wait until the shell has populated the directory and finished
                // updating its file name field. Reset on CDN_FOLDERCHANGE.
                if (code == -603 && !submitted)
                    SetTimer(child, new IntPtr(73), 500, IntPtr.Zero);
                if (code == -606 && submitted) { accepted = true; KillTimer(child, new IntPtr(73)); } // CDN_FILEOK
            }
            if (msg == 0x113 && w.ToInt32() == 73 && !accepted)
            {
                // Shell initialization can discard IDOK under load. This owned
                // dialog only returns a path. Stop on FILEOK or worker timeout.
                SetTimer(child, w, 750, IntPtr.Zero);
                uint pid;
                IntPtr dialog = GetParent(child);
                if (GetWindowThreadProcessId(dialog, out pid) == thread &&
                    IsWindowEnabled(dialog) && IsWindowEnabled(GetDlgItem(dialog, 1)))
                {
                    SendMessage(dialog, 0x468, new IntPtr(0x480), path); // CDM_SETCONTROLTEXT edt1
                    submitted = PostMessage(dialog, 0x111, new IntPtr(1), IntPtr.Zero);
                }
            }
            return IntPtr.Zero;
        };
        IntPtr buffer = Marshal.AllocHGlobal(capacity * 2);
        try
        {
            var chars = (path + "\0").ToCharArray();
            Marshal.Copy(chars, 0, buffer, chars.Length);
            var options = new OpenFileName {
                size = Marshal.SizeOf(typeof(OpenFileName)), directory = Path.GetDirectoryName(path),
                file = buffer, capacity = capacity, hook = callback, title = "Zenny Harness",
                flags = Explorer | EnableHook | NoRecent | NoChangeDir | NoDereferenceLinks | RequireFileAndPath | 4
            };
            if (!Desktop.Current(desktop)) throw new InvalidOperationException();
            if (!GetOpenFileName(ref options))
                throw new System.ComponentModel.Win32Exception(CommDlgExtendedError());
            GC.KeepAlive(callback);
            if (!submitted || !accepted || !Desktop.Current(desktop)) throw new InvalidOperationException();
            return Marshal.PtrToStringUni(buffer);
        }
        finally { Marshal.FreeHGlobal(buffer); }
    }

    internal static object Worker(string path, string sha256)
    {
        Validate(path, sha256);
        using (var pinned = File.OpenRead(path))
        {
            if (!String.Equals(Zenny.Hash(pinned), sha256, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Source changed");
            var fg = GetForegroundWindow();
            uint clipboard = GetClipboardSequenceNumber();
            string name = "Zenny-" + Guid.NewGuid().ToString("N");
            IntPtr desktop = Desktop.Create(name);
            string selected = null;
            Exception failure = null;
            try
            {
                var worker = new Thread(delegate() {
                    try
                    {
                        if (!SetThreadDesktop(desktop)) throw new InvalidOperationException();
                        selected = Choose(path, name);
                    }
                    catch (Exception e) { failure = e; }
                });
                worker.SetApartmentState(ApartmentState.STA);
                worker.Start();
                worker.Join();
            }
            finally { Desktop.Release(desktop); }
            if (failure != null) throw failure;
            if (!String.Equals(selected, path, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Path differs");
            using (var readback = File.OpenRead(selected))
            {
                var digest = Zenny.Hash(readback);
                if (!String.Equals(digest, sha256, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Readback differs");
                return new { status = "VERIFIED", desktop = name, selected, sha256 = digest,
                    bytes = readback.Length, foregroundEndpointsEqual = fg == GetForegroundWindow(),
                    clipboardSequenceEqual = clipboard == GetClipboardSequenceNumber() };
            }
        }
    }

    internal static object Execute(string path, string sha256)
    {
        Validate(path, sha256);
        var start = new ProcessStartInfo {
            FileName = Assembly.GetExecutingAssembly().Location,
            Arguments = "dialog-worker \"" + path + "\" " + sha256,
            UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true,
            StandardOutputEncoding = Encoding.UTF8
        };
        WorkerEnvironment.Apply(start);
        using (var child = Process.Start(start))
        {
            var output = child.StandardOutput.ReadToEndAsync();
            if (!child.WaitForExit(20000))
            {
                try { child.Kill(); }
                catch (InvalidOperationException) { }
                throw new TimeoutException();
            }
            if (child.ExitCode != 0 || !output.Wait(1000)) throw new IOException("Dialog failed");
            var row = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(output.Result);
            if (!"VERIFIED".Equals(row["status"]) ||
                !String.Equals(path, (string)row["selected"], StringComparison.OrdinalIgnoreCase) ||
                !String.Equals(sha256, (string)row["sha256"], StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException();
            return row;
        }
    }
}
