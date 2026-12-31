using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

// Capability probe on a fresh desktop object in the current station/session.
// Only the worker thread binds to it. No desktop switch, global input or clipboard.
internal static class Desktop
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct Startup
    {
        public int size;
        public string reserved, desktop, title;
        public int x, y, width, height, cols, rows, fill, flags;
        public short show, extra;
        public IntPtr data, input, output, error;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct Child { public IntPtr process, thread; public uint pid, tid; }
    [StructLayout(LayoutKind.Sequential)]
    struct JobLimits
    {
        public long processTime, jobTime;
        public uint flags;
        public UIntPtr minWorking, maxWorking;
        public uint active;
        public UIntPtr affinity;
        public uint priority, scheduling;
        public ulong readOps, writeOps, otherOps, readBytes, writeBytes, otherBytes;
        public UIntPtr processMemory, jobMemory, peakProcess, peakJob;
    }
    delegate bool Visit(IntPtr hwnd, IntPtr unused);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr CreateDesktop(string name, IntPtr device, IntPtr mode, uint flags, uint access, IntPtr security);
    [DllImport("user32.dll", SetLastError = true)] static extern bool SetThreadDesktop(IntPtr desktop);
    [DllImport("user32.dll")] static extern bool CloseDesktop(IntPtr desktop);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint GetClipboardSequenceNumber();
    [DllImport("user32.dll")] static extern bool EnumDesktopWindows(IntPtr desktop, Visit callback, IntPtr unused);
    [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr parent, Visit callback, IntPtr unused);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr window, out uint pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int GetClassName(IntPtr hwnd, StringBuilder name, int size);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr SendMessageTimeout(IntPtr hwnd, uint message, IntPtr w, IntPtr l,
        uint flags, uint timeout, out UIntPtr result);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CreateProcess(string file, StringBuilder args, IntPtr pa, IntPtr ta, bool inherit,
        uint flags, IntPtr env, string cwd, ref Startup si, out Child pi);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr CreateJobObject(IntPtr sa, string name);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool SetInformationJobObject(IntPtr job, int kind, ref JobLimits limits, int size);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
    [DllImport("kernel32.dll", SetLastError = true)] static extern uint ResumeThread(IntPtr thread);
    [DllImport("kernel32.dll")] static extern bool TerminateProcess(IntPtr process, uint code);
    [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr handle, uint ms);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);

    [DllImport("user32.dll")] static extern IntPtr GetThreadDesktop(uint thread);
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern bool GetUserObjectInformation(IntPtr handle, int index, StringBuilder text, int size, out int needed);

    internal static bool Bound(uint tid, string expected)
    {
        var text = new StringBuilder(128);
        int size;
        return GetUserObjectInformation(GetThreadDesktop(tid), 2, text, text.Capacity * 2, out size)
            && String.Equals(expected, text.ToString(), StringComparison.Ordinal);
    }

    internal static bool Current(string expected) { return Bound(GetCurrentThreadId(), expected); }

    internal static int Witness(int pid, string expected)
    {
        int matching = 0;
        using (var app = Process.GetProcessById(pid))
        {
            if (!String.Equals(app.ProcessName, "msedge", StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException();
            foreach (ProcessThread thread in app.Threads)
                using (thread)
                    if (Bound((uint)thread.Id, expected)) matching++;
        }
        if (matching == 0) throw new InvalidOperationException("No Edge thread on target desktop");
        return matching;
    }

    internal static IntPtr Create(string name)
    {
        IntPtr h = CreateDesktop(name, IntPtr.Zero, IntPtr.Zero, 0, 0xC3, IntPtr.Zero);
        if (h == IntPtr.Zero) throw new Win32Exception();
        return h;
    }

    internal static void Release(IntPtr h)
    {
        if (h != IntPtr.Zero && !CloseDesktop(h)) throw new Win32Exception();
    }

    static bool Owned(IntPtr h, Child app)
    {
        uint pid;
        return GetWindowThreadProcessId(h, out pid) != 0 && pid == app.pid &&
            WaitForSingleObject(app.process, 0) == 258;
    }

    static IntPtr Find(IntPtr desktop, Child app, bool fixture)
    {
        IntPtr control = IntPtr.Zero;
        EnumDesktopWindows(desktop, delegate(IntPtr root, IntPtr unused) {
            if (Owned(root, app))
                EnumChildWindows(root, delegate(IntPtr h, IntPtr ignore) {
                    if (!Owned(h, app)) return true;
                    var name = new StringBuilder(256);
                    GetClassName(h, name, name.Capacity);
                    if (fixture ? name.ToString().StartsWith("WindowsForms10.LISTBOX.", StringComparison.OrdinalIgnoreCase)
                                : name.ToString().Equals("ComboBox", StringComparison.OrdinalIgnoreCase))
                    {
                        UIntPtr count;
                        if (SendMessageTimeout(h, fixture ? 0x18Bu : 0x146u, IntPtr.Zero, IntPtr.Zero,
                            0x22, 500, out count) != IntPtr.Zero && unchecked((int)count.ToUInt64()) > 1)
                            control = h;
                    }
                    return control == IntPtr.Zero;
                }, IntPtr.Zero);
            return control == IntPtr.Zero;
        }, IntPtr.Zero);
        return control;
    }

    static int Message(Child app, IntPtr h, uint msg, int index)
    {
        UIntPtr result;
        if (!Owned(h, app) || SendMessageTimeout(h, msg, new IntPtr(index), IntPtr.Zero,
            0x22, 1000, out result) == IntPtr.Zero) throw new IOException();
        return unchecked((int)result.ToUInt64());
    }

    [DllImport("user32.dll", EntryPoint = "SendMessageTimeoutW", CharSet = CharSet.Unicode)]
    static extern IntPtr TextMessage(IntPtr hwnd, uint msg, IntPtr w, StringBuilder buffer,
        uint flags, uint timeout, out UIntPtr result);
    [DllImport("user32.dll", EntryPoint = "GetWindowLongW")]
    static extern int Style(IntPtr hwnd, int index);
    [DllImport("user32.dll")] static extern uint WaitForInputIdle(IntPtr process, uint timeout);

    static string Label(Child app, IntPtr combo, int index)
    {
        // CB_GETLBTEXT has no capacity parameter. Only call it for strings on
        // this isolated system control after checking CB_GETLBTEXTLEN.
        int length = Message(app, combo, 0x149, index);
        if (length <= 0 || length >= 1024) throw new InvalidDataException();
        var text = new StringBuilder(1024);
        UIntPtr copied;
        if (!Owned(combo, app) || TextMessage(combo, 0x148, new IntPtr(index), text,
            0x22, 1000, out copied) == IntPtr.Zero || copied.ToUInt64() != (ulong)text.Length ||
            text.Length == 0 || text.Length > length) throw new InvalidDataException();
        return text.ToString();
    }

    static object Fonts(IntPtr desktop, Child child, string name, string requested, Stopwatch clock)
    {
        if (WaitForInputIdle(child.process, 10000) != 0) throw new TimeoutException();
        // Advanced view also has code-page and group combos. Identify the font
        // selector by matching its items against independently installed families.
        var candidates = new System.Collections.Generic.List<IntPtr>();
        EnumDesktopWindows(desktop, delegate(IntPtr root, IntPtr unused) {
            if (Owned(root, child))
                EnumChildWindows(root, delegate(IntPtr h, IntPtr ignore) {
                    var cls = new StringBuilder(256);
                    if (!Owned(h, child) || GetClassName(h, cls, cls.Capacity) == 0 ||
                        !cls.ToString().Equals("ComboBox", StringComparison.OrdinalIgnoreCase)) return true;
                    int style = Style(h, -16);
                    if ((style & 0x30) == 0 || (style & 0x200) != 0) candidates.Add(h);
                    return true;
                }, IntPtr.Zero);
            return true;
        }, IntPtr.Zero);
        var installed = new System.Collections.Generic.HashSet<string>(StringComparer.OrdinalIgnoreCase);
        using (var catalog = new System.Drawing.Text.InstalledFontCollection())
            foreach (var family in catalog.Families)
                using (family) installed.Add(family.Name);
        foreach (IntPtr h in candidates)
        {
            int count = Message(child, h, 0x146, 0);
            if (count < 2 || count > 65536) continue;
            string[] fonts = new string[count];
            int matches = 0;
            for (int i = 0; i < count; i++)
            {
                if (clock.ElapsedMilliseconds >= 15000) throw new TimeoutException();
                fonts[i] = Label(child, h, i);
                if (installed.Contains(fonts[i])) matches++;
            }
            if (matches < 2 || Message(child, h, 0x146, 0) != count) continue;
            int before = Message(child, h, 0x147, 0);
            if (requested == null)
                return new { desktop = name, child.pid, app = "charmap.exe", count, fonts, before,
                    elapsedMs = clock.ElapsedMilliseconds };
            int desired = Array.IndexOf(fonts, requested);
            if (desired < 0) throw new ArgumentException("Font not listed");
            if (Label(child, h, desired) != requested ||
                (before != desired && Message(child, h, 0x14E, desired) != desired))
                throw new InvalidOperationException();
            int after = Message(child, h, 0x147, 0);
            if (after != desired || Label(child, h, after) != requested) throw new InvalidDataException();
            return new { desktop = name, child.pid, app = "charmap.exe", count, before, desired, after,
                selectedFont = requested, elapsedMs = clock.ElapsedMilliseconds };
        }
        throw new InvalidOperationException("No verified font selector");
    }

    // Use IDLE's own File > Open handler. The expected path is passed to
    // the verifier, never to loadfile. Keep the editor profile disposable.
    const string IdleScript = @"
import os, sys
os.environ['USERPROFILE'] = os.getcwd()
from tkinter import Tk
from idlelib.editor import EditorWindow
root = Tk()
root.withdraw()
editor = EditorWindow(root=root)
root.update()
editor.io.open()
root.update()
expected = sys.argv[1]
if not editor.io.filename or not os.path.samefile(editor.io.filename, expected):
    sys.exit(2)
with open(expected, encoding='utf-8-sig') as source:
    if editor.text.get('1.0', 'end-1c') != source.read():
        sys.exit(3)
root.destroy()
sys.exit(73)
";

    [DllImport("user32.dll")] static extern IntPtr GetWindow(IntPtr h, uint command);
    [DllImport("user32.dll")] static extern IntPtr GetParent(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsWindowEnabled(IntPtr h);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("kernel32.dll")] static extern bool GetExitCodeProcess(IntPtr process, out uint code);

    static bool Target(Child child, IntPtr h, string name, string cls)
    {
        var text = new StringBuilder(128);
        return Owned(h, child) && Current(name) &&
            GetClassName(h, text, text.Capacity) > 0 && text.ToString() == cls;
    }

    static bool EditorDialog(Child child, string name, IntPtr h)
    {
        return Target(child, h, name, "#32770") && IsWindowVisible(h) && IsWindowEnabled(h) &&
            Target(child, GetWindow(h, 4), name, "TkTopLevel"); // GW_OWNER
    }

    // Enumerate the exact HDESK again before writing and submitting. An
    // inherited owner or a foreground window is not evidence of membership.
    static bool StillOwned(IntPtr desktop, Child child, string name, IntPtr dialog, IntPtr edit)
    {
        bool found = false;
        EnumDesktopWindows(desktop, delegate(IntPtr h, IntPtr unused) {
            if (h == dialog && EditorDialog(child, name, h)) found = true;
            return true;
        }, IntPtr.Zero);
        return found && IsChild(dialog, edit) && Target(child, edit, name, "Edit") &&
            IsWindowVisible(edit) && IsWindowEnabled(edit) && Target(child, GetParent(edit), name, "ComboBox");
    }

    static object OpenInEditor(IntPtr desktop, Child child, string name, string path, Stopwatch clock)
    {
        IntPtr dialog = IntPtr.Zero, edit = IntPtr.Zero;
        long stableSince = 0;
        while (true)
        {
            if (WaitForSingleObject(child.process, 50) != 258) throw new IOException("Editor exited");
            if (clock.ElapsedMilliseconds > 15000)
            {
                using (var log = new StreamWriter(Console.OpenStandardError()))
                {
                    EnumDesktopWindows(desktop, delegate(IntPtr h, IntPtr unused) {
                        if (Owned(h,child) && IsWindowVisible(h)) {
                            var cls = new StringBuilder(128);
                            GetClassName(h,cls,128);
                            var owner = new StringBuilder(128);
                            GetClassName(GetWindow(h,4),owner,128);
                            log.WriteLine("window {0} owner {1} enabled {2}",cls,owner,IsWindowEnabled(h));
                            EnumChildWindows(h,delegate(IntPtr c, IntPtr ignore) {
                                if (Owned(c,child) && IsWindowVisible(c)) {
                                    GetClassName(c,cls,128);
                                    GetClassName(GetParent(c),owner,128);
                                    log.WriteLine("child {0} parent {1} enabled {2}",cls,owner,IsWindowEnabled(c));
                                }
                                return true;
                            },IntPtr.Zero);
                        }
                        return true;
                    },IntPtr.Zero);
                    log.WriteLine("IDLE dialog timeout: matches={0} member={1} descendant={2} active={3}",
                        edit != IntPtr.Zero, StillOwned(desktop, child, name, dialog, edit),
                        IsChild(dialog, edit), Current(name));
                }
                throw new TimeoutException("Editor dialog");
            }
            IntPtr priorDialog = dialog, priorEdit = edit;
            dialog = edit = IntPtr.Zero;
            int matches = 0;
            EnumDesktopWindows(desktop, delegate(IntPtr h, IntPtr unused) {
                if (EditorDialog(child, name, h))
                    EnumChildWindows(h, delegate(IntPtr field, IntPtr ignore) {
                        if (Target(child, field, name, "Edit") && IsWindowVisible(field) &&
                            IsWindowEnabled(field) && Target(child, GetParent(field), name, "ComboBox"))
                        {
                            matches++;
                            dialog = h;
                            edit = field;
                        }
                        return true;
                    }, IntPtr.Zero);
                return true;
            }, IntPtr.Zero);
            if (matches > 1) throw new InvalidDataException("Ambiguous filename");
            // Initial shell navigation can destroy and replace the edit.
            // Reacquire only before the first write, never repeat submission.
            if (matches == 0 || priorDialog != dialog || priorEdit != edit ||
                !StillOwned(desktop, child, name, dialog, edit))
                stableSince = clock.ElapsedMilliseconds;
            else if (clock.ElapsedMilliseconds - stableSince >= 500) break;
        }
        // Wait for initial folder navigation. WM_SETTEXT and WM_GETTEXT are
        // system-marshalled across processes. Never send CDM_* pointers here.

        var value = new StringBuilder(path, path.Length + 2);
        UIntPtr result;
        if (TextMessage(edit, 0xC, IntPtr.Zero, value, 0x22, 1500, out result) == IntPtr.Zero ||
            result == UIntPtr.Zero) throw new IOException("Filename entry");
        value.Length = 0;
        if (TextMessage(edit, 0xD, new IntPtr(value.Capacity), value, 0x22, 1500, out result) == IntPtr.Zero ||
            value.ToString() != path || !StillOwned(desktop, child, name, dialog, edit) ||
            !PostMessage(dialog, 0x111, new IntPtr(1), IntPtr.Zero)) throw new IOException("Filename check");
        uint code;
        if (WaitForSingleObject(child.process, 10000) != 0) throw new EndOfStreamException("Editor readback");
        if (!GetExitCodeProcess(child.process, out code) || code != 73) throw new InvalidDataException("Editor text");
        return new { desktop = name, child.pid, app = "IDLE", editorTextEqual = true, elapsedMs = clock.ElapsedMilliseconds };
    }

    [DllImport("user32.dll")] static extern bool IsChild(IntPtr parent, IntPtr child);

    static object Probe(IntPtr desktop, string name, string file, bool fixture, bool fonts, string requested, string idlePath, string home)
    {
        if (!SetThreadDesktop(desktop)) throw new Win32Exception();
        var si = new Startup { size = Marshal.SizeOf(typeof(Startup)), desktop = name };
        // The console fixture needs a live stdin. Its private console is hidden.
        if (fixture) si.flags = 1; // STARTF_USESHOWWINDOW, SW_HIDE
        var args = new StringBuilder("\"" + file + "\"" + (fixture ? " list" : ""));
        if (idlePath != null) args.Append(" -I -S -B -c \"" + IdleScript + "\" \"" + idlePath + "\"");
        var job = CreateJobObject(IntPtr.Zero, null);
        if (job == IntPtr.Zero) throw new Win32Exception();
        var child = new Child();
        try
        {
            var limits = new JobLimits { flags = 0x2000 }; // KILL_ON_JOB_CLOSE even on disconnect
            if (!SetInformationJobObject(job, 9, ref limits, Marshal.SizeOf(typeof(JobLimits))))
                throw new Win32Exception();
            if (!CreateProcess(file, args, IntPtr.Zero, IntPtr.Zero, false, fixture ? 0x14u : idlePath != null ? 0x08000004u : 4u,
                IntPtr.Zero, home ?? Path.GetDirectoryName(file), ref si, out child)) throw new Win32Exception();
            if (!AssignProcessToJobObject(job, child.process) || ResumeThread(child.thread) == uint.MaxValue)
                throw new Win32Exception();
            var clock = Stopwatch.StartNew();
            if (idlePath != null) return OpenInEditor(desktop, child, name, idlePath, clock);
            IntPtr h;
            while ((h = Find(desktop, child, fixture)) == IntPtr.Zero)
            {
                if (WaitForSingleObject(child.process, 50) != 258) throw new IOException("Child exited");
                if (clock.ElapsedMilliseconds > 10000) throw new TimeoutException();
            }
            if (fonts) return Fonts(desktop, child, name, requested, clock);
            // LB_GETCURSEL or CB_GETCURSEL, followed by one local selection.
            uint read = fixture ? 0x188u : 0x147u;
            int before = Message(child, h, read, 0);
            int desired = before == 0 ? 1 : 0;
            if (Message(child, h, fixture ? 0x186u : 0x14Eu, desired) != desired)
                throw new InvalidOperationException();
            int after = Message(child, h, read, 0);
            if (after != desired) throw new InvalidDataException();
            return new { desktop = name, child.pid, app = Path.GetFileName(file), before, desired, after,
                elapsedMs = clock.ElapsedMilliseconds };
        }
        finally
        {
            if (child.process != IntPtr.Zero) TerminateProcess(child.process, 0);
            CloseHandle(job);
            if (child.thread != IntPtr.Zero) CloseHandle(child.thread);
            if (child.process != IntPtr.Zero)
            {
                uint exited = WaitForSingleObject(child.process, 3000);
                CloseHandle(child.process);
                if (exited != 0) throw new TimeoutException();
            }
        }
    }

    internal static object Execute(string[] args)
    {
        if (args.Length == 5 && args[1] == "idle")
        {
            string path = Dialog.Validate(args[3], args[4]);
            string python = Path.GetFullPath(args[2]);
            if (python != args[2] || !Path.GetFileName(python).Equals("python.exe", StringComparison.OrdinalIgnoreCase) ||
                !Path.GetExtension(path).Equals(".txt", StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException();
            using (var source = File.OpenRead(path))
            {
                if (!Zenny.Hash(source).Equals(args[4], StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Source changed");
                var home = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), "ZennyIdle-" + Guid.NewGuid().ToString("N")));
                try { return ExecuteCore(args, path, home.FullName); }
                finally { home.Delete(true); }
            }
        }
        return ExecuteCore(args, null, null);
    }

    static object ExecuteCore(string[] args, string idlePath, string home)
    {
        bool fixture = args.Length == 3 && args[1] == "fixture";
        bool fonts = (args.Length == 2 && args[1] == "fonts") ||
            (args.Length == 3 && args[1] == "font" && args[2].Length > 0);
        if (idlePath == null && !fixture && !fonts && !(args.Length == 2 && args[1] == "charmap")) throw new ArgumentException();
        string file = idlePath != null ? args[2] : fixture ? Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Fixture.exe")
                              : Path.Combine(Environment.SystemDirectory, "charmap.exe");
        if (fixture && !String.Equals(Path.GetFullPath(args[2]), file, StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException();
        if (!File.Exists(file)) throw new FileNotFoundException();
        var fg = GetForegroundWindow();
        uint clipboard = GetClipboardSequenceNumber();
        string name = "Zenny-" + Guid.NewGuid().ToString("N");
        // READOBJECTS, CREATEWINDOW, ENUMERATE and WRITEOBJECTS. No SWITCHDESKTOP.
        IntPtr desktop = Create(name);
        object evidence = null;
        Exception failure = null;
        try
        {
            var worker = new Thread(delegate() {
                try { evidence = Probe(desktop, name, file, fixture, fonts, fonts && args.Length == 3 ? args[2] : null, idlePath, home); }
                catch (Exception e) { failure = e; }
            });
            worker.Start();
            worker.Join();
        }
        finally { Release(desktop); }
        if (failure != null) throw failure;
        return new { status = "VERIFIED", evidence,
            foregroundEndpointsEqual = fg == GetForegroundWindow(),
            clipboardSequenceEqual = clipboard == GetClipboardSequenceNumber() };
    }

    internal static int Run(string[] args)
    {
        object result = Execute(args);
        using (var output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)))
            output.WriteLine(Zenny.Json(result));
        return 0;
    }
}
