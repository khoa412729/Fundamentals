// Windows integration test. Never switches desktops, drives global input,
// changes the clipboard or needs the owner's physical desktop for rendering.
// Compile with csc /r:System.Drawing.dll /r:System.Windows.Forms.dll DashboardDesktopTest.cs
// Run DashboardDesktopTest.exe <path-to-built-ZennyHarness.exe>.
using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;

static class DashboardDesktopTest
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
    struct MonitorInfo
    {
        public int size;
        public int left, top, right, bottom, workLeft, workTop, workRight, workBottom, flags;
    }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CreateProcess(string file, StringBuilder command, IntPtr pa, IntPtr ta, bool inherit,
        uint flags, IntPtr environment, string cwd, ref Startup si, out Child process);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll")] static extern bool GetExitCodeProcess(IntPtr h, out uint code);
    [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h, uint ms);
    [DllImport("kernel32.dll")] static extern bool TerminateProcess(IntPtr h, uint code);
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr h, uint flags);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern bool GetMonitorInfo(IntPtr monitor, ref MonitorInfo info);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int GetWindowText(IntPtr h, StringBuilder text, int size);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr SendMessage(IntPtr h, int msg, IntPtr w, IntPtr l);

    const BindingFlags Private = BindingFlags.NonPublic | BindingFlags.Instance;
    static object Desktop(Assembly app, string method, object value)
    {
        return app.GetType("Desktop", true).GetMethod(method, BindingFlags.NonPublic | BindingFlags.Static)
            .Invoke(null, new object[] { value });
    }

    static void Require(bool condition, string reason)
    {
        if (!condition) throw new InvalidOperationException(reason);
    }

    static Control Field(Form form, string name)
    {
        return (Control)form.GetType().GetField(name, Private).GetValue(form);
    }

    static int Message(Control c, int id, int wp, int lp)
    {
        uint pid;
        Require(c.IsHandleCreated && c.Visible && c.Enabled &&
            GetWindowThreadProcessId(c.Handle, out pid) == GetCurrentThreadId() &&
            pid == Process.GetCurrentProcess().Id, "Target ownership");
        return unchecked((int)SendMessage(c.Handle, id, new IntPtr(wp), new IntPtr(lp)).ToInt64());
    }

    static int Pack(Point p)
    {
        Require(p.X == (short)p.X && p.Y == (short)p.Y, "Message coordinates");
        return (p.Y << 16) | (p.X & 0xffff);
    }

    static string Geometry(Control c)
    {
        string label = c.AccessibleName ?? c.Text;
        if (label.Length > 25) label = label.Substring(0, 25);
        return c.GetType().Name + " [" + label + "] " + c.Bounds;
    }

    static void Layout(Form form)
    {
        form.PerformLayout();
        form.Update();
        Application.DoEvents();
        foreach (Control c in form.Controls)
        {
            Require(c.Visible && IsWindowVisible(c.Handle) && form.ClientRectangle.Contains(c.Bounds),
                "Window bounds " + Geometry(c) + " in " + form.ClientRectangle + " dpi=" + GetDpiForWindow(form.Handle));
            foreach (Control other in form.Controls)
                if (c != other && c.Bounds.IntersectsWith(other.Bounds))
                    throw new InvalidOperationException("Overlap " + Geometry(c) + " and " + Geometry(other) +
                        " in " + form.ClientRectangle + " dpi=" + GetDpiForWindow(form.Handle));
        }
    }

    static string Exercise(Assembly app, string desktop, bool scaled)
    {
        Require((bool)Desktop(app, "Current", desktop), "Worker desktop");
        if (scaled) Require(SetThreadDpiAwarenessContext(new IntPtr(-4)) != IntPtr.Zero, "Per-monitor v2");
        Application.EnableVisualStyles();
        using (var form = (Form)Activator.CreateInstance(app.GetType("Dashboard", true)))
        {
            form.ShowInTaskbar = false;
            form.Show();
            Layout(form);
            uint dpi = GetDpiForWindow(form.Handle);
            var monitor = new MonitorInfo { size = Marshal.SizeOf(typeof(MonitorInfo)) };
            Require(dpi > 0 && GetMonitorInfo(MonitorFromWindow(form.Handle, 0), ref monitor),
                "Monitor and DPI");
            var tasks = (ComboBox)Field(form, "activity");
            var search = (TextBox)Field(form, "search");
            var result = (TextBox)Field(form, "result");
            var type = form.GetType();
            var add = type.GetMethod("RecordResult", Private);
            const string term = "Ti\u1ebfng Vi\u1ec7t";
            var detail = new StringBuilder(term);
            for (int i = 1; i <= 80; i++) detail.Append("\r\nReport line ").Append(i);
            add.Invoke(form, new object[] { "Report", "Checked", detail.ToString() });
            add.Invoke(form, new object[] { "Copy", "Verified", "Second item" });
            type.GetMethod("SetIdle", Private).Invoke(form, new object[] { true });
            int oldWidth = result.Width;
            form.Width += 36;
            Layout(form);
            Require(result.Width > oldWidth && tasks.Items.Count == 2 && search.Focus(), "Resize or focus");

            // Native WM_CHAR into the real filter. Read the EDIT string back
            // through User32 and independently observe the selected activity.
            foreach (char ch in term) Message(search, 0x102, ch, 1);
            var text = new StringBuilder(128);
            Require(GetWindowText(search.Handle, text, text.Capacity) == term.Length &&
                text.ToString() == term && tasks.Items.Count == 1 && result.Text == detail.ToString(),
                "Unicode filtering");

            // EM_POSFROMCHAR gives this exact control's current client geometry.
            // A targeted click must move the caret, independently read via EM_GETSEL.
            int xy = Message(search, 0xD6, 1, 0);
            Require(xy != -1, "Character geometry");
            var client = new Point((short)xy, search.ClientSize.Height / 2);
            var screen = search.PointToScreen(client);
            Require(search.ClientRectangle.Contains(client) && search.PointToClient(screen) == client &&
                screen.X >= monitor.left && screen.X < monitor.right &&
                screen.Y >= monitor.top && screen.Y < monitor.bottom &&
                form.GetChildAtPoint(form.PointToClient(screen)) == search, "Search hit test");
            int before = Message(search, 0xB0, 0, 0);
            Message(search, 0x201, 1, Pack(client));
            Message(search, 0x202, 0, Pack(client));
            int caret = Message(search, 0xB0, 0, 0);
            Require(caret != before && (caret & 0xffff) == 1 && (caret >> 16) == 1, "Caret click");

            // WM_MOUSEWHEEL uses screen coordinates, unlike button messages.
            Require(result.Focus(), "Report focus");
            Point wheel = result.PointToScreen(new Point(result.ClientSize.Width / 2, result.ClientSize.Height / 2));
            int top = Message(result, 0xce, 0, 0);
            Message(result, 0x20A, -120 << 16, Pack(wheel));
            Application.DoEvents();
            int after = Message(result, 0xce, 0, 0);
            Require(after > top && result.Text == detail.ToString(), "Wheel readback");
            Require(search.Focus(), "Search refocus");
            Message(search, 0x100, 27, 1);
            Message(search, 0x101, 27, unchecked((int)0xc0000001));
            Require(search.TextLength == 0 && tasks.Items.Count == 2 && result.Text == "Second item", "Escape");
            Require((bool)Desktop(app, "Current", desktop) && IsWindowVisible(form.Handle), "Final desktop");
            return String.Format("PASS dashboard visible, mode={0} dpi={1} monitorOrigin=({2},{3}) " +
                "Unicode={4} caret=1 scroll={5}->{6} Escape, resize", scaled ? "PMv2" : "default",
                dpi, monitor.left, monitor.top, term.Length, top, after);
        }
    }

    // Bind before the STA creates any HWNDs. Only the test process is launched.
    static void Run(Assembly app, string mode)
    {
        string name = "Zenny-" + Guid.NewGuid().ToString("N");
        string output = Path.Combine(Path.GetTempPath(), name + ".txt");
        string exe = Assembly.GetExecutingAssembly().Location;
        IntPtr foreground = GetForegroundWindow();
        IntPtr desk = (IntPtr)Desktop(app, "Create", name);
        var child = new Child();
        try
        {
            var startup = new Startup { size = Marshal.SizeOf(typeof(Startup)), desktop = name };
            var args = new StringBuilder("\"" + exe + "\" \"" + app.Location + "\" " + name + " " + mode);
            if (!CreateProcess(exe, args, IntPtr.Zero, IntPtr.Zero, false, 0x08000000,
                IntPtr.Zero, Path.GetDirectoryName(exe), ref startup, out child)) throw new Win32Exception();
            if (WaitForSingleObject(child.process, 60000) != 0)
            {
                TerminateProcess(child.process, 1);
                WaitForSingleObject(child.process, 5000);
                throw new TimeoutException("Dashboard test worker");
            }
            uint code;
            if (!GetExitCodeProcess(child.process, out code)) throw new Win32Exception();
            var evidence = File.ReadAllText(output);
            Console.WriteLine("{0} foregroundEndpointsEqual={1}", evidence, foreground == GetForegroundWindow());
            Require(code == 0 && evidence.StartsWith("PASS "), "Worker " + mode);
        }
        finally
        {
            if (child.process != IntPtr.Zero) CloseHandle(child.process);
            if (child.thread != IntPtr.Zero) CloseHandle(child.thread);
            Desktop(app, "Release", desk);
            if (File.Exists(output)) File.Delete(output);
        }
    }

    [STAThread]
    static int Main(string[] args)
    {
        if (args.Length != 1 && args.Length != 3) return 2;
        var app = Assembly.LoadFrom(Path.GetFullPath(args[0]));
        if (args.Length == 1)
        {
            try
            {
                Run(app, "default");
                Run(app, "scaled");
                return 0;
            }
            catch (Exception e) { Console.Error.WriteLine(e.Message); return 1; }
        }
        Guid id;
        if (!args[1].StartsWith("Zenny-") || !Guid.TryParseExact(args[1].Substring(6), "N", out id)) return 2;
        string report;
        try { report = Exercise(app, args[1], args[2] == "scaled"); }
        catch (Exception e) { report = "FAIL " + e.GetType().Name + " " + e.Message; }
        using (var f = File.Open(Path.Combine(Path.GetTempPath(), args[1] + ".txt"), FileMode.CreateNew, FileAccess.Write))
        using (var writer = new StreamWriter(f)) writer.Write(report);
        return report.StartsWith("PASS ") ? 0 : 1;
    }
}
