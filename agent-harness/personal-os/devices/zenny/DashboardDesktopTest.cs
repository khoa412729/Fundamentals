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
    [StructLayout(LayoutKind.Sequential)]
    struct Rect { public int left, top, right, bottom; }
    [DllImport("user32.dll")] static extern IntPtr GetThreadDpiAwarenessContext();
    [DllImport("user32.dll")] static extern IntPtr GetWindowDpiAwarenessContext(IntPtr h);
    [DllImport("user32.dll")] static extern bool AreDpiAwarenessContextsEqual(IntPtr first, IntPtr second);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out Rect bounds);
    [DllImport("gdi32.dll", EntryPoint = "GetObjectW")]
    static extern int ReadFont(IntPtr font, int size, [Out] byte[] data);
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
            var canvas = form.AutoScroll ? form.DisplayRectangle : form.ClientRectangle;
            Require(c.Visible && IsWindowVisible(c.Handle) && canvas.Contains(c.Bounds),
                "Window bounds " + Geometry(c) + " in " + form.ClientRectangle + " dpi=" + GetDpiForWindow(form.Handle));
            foreach (Control other in form.Controls)
                if (c != other && c.Bounds.IntersectsWith(other.Bounds))
                    throw new InvalidOperationException("Overlap " + Geometry(c) + " and " + Geometry(other) +
                        " in " + form.ClientRectangle + " dpi=" + GetDpiForWindow(form.Handle));
        }
    }

    static void Awareness(IntPtr window, bool scaled)
    {
        IntPtr context = new IntPtr(scaled ? -4 : -1); // PER_MONITOR_AWARE_V2 or UNAWARE
        Require(AreDpiAwarenessContextsEqual(GetThreadDpiAwarenessContext(), context), "Thread DPI awareness");
        if (window != IntPtr.Zero)
            Require(AreDpiAwarenessContextsEqual(GetWindowDpiAwarenessContext(window), context), "Window DPI awareness");
    }

    static int FontPixels(Control edit)
    {
        // WM_GETFONT identifies the font the native EDIT actually uses.
        // LOGFONTW.lfHeight is the first signed 32-bit value, in pixels.
        IntPtr font = SendMessage(edit.Handle, 0x31, IntPtr.Zero, IntPtr.Zero);
        var data = new byte[92];
        Require(font != IntPtr.Zero && ReadFont(font, data.Length, data) == data.Length, "Native EDIT font " + Geometry(edit));
        int pixels = Math.Abs(BitConverter.ToInt32(data, 0));
        return pixels;
    }

    static string Measure(Form form, Control edit, bool scaled, uint dpi, MonitorInfo monitor)
    {
        Awareness(form.Handle, scaled);
        Awareness(edit.Handle, scaled);
        string name = form.GetType().Name;
        Require(GetDpiForWindow(form.Handle) == dpi && GetDpiForWindow(edit.Handle) == dpi,
            name + " changed monitor DPI");
        Rect native;
        Require(GetWindowRect(form.Handle, out native), name + " native bounds unavailable");
        var outer = Rectangle.FromLTRB(native.left, native.top, native.right, native.bottom);
        var work = Rectangle.FromLTRB(monitor.workLeft, monitor.workTop, monitor.workRight, monitor.workBottom);
        var client = form.RectangleToScreen(form.ClientRectangle);
        Require(outer == form.Bounds && outer.Contains(client) && work.Contains(client),
            name + " window " + outer + " client " + client + " work area " + work);

        int pixels = FontPixels(edit);
        double expected = edit.Font.SizeInPoints * dpi / 72.0;
        Require(Math.Abs(pixels - expected) <= 1, name + " font " + pixels + "px, expected " + expected);
        foreach (Control control in form.Controls)
        {
            if (!(control is Label) && !(control is Button)) continue;
            var flags = TextFormatFlags.NoPadding | TextFormatFlags.WordBreak;
            if (control is Label && !((Label)control).UseMnemonic) flags |= TextFormatFlags.NoPrefix;
            Size text = TextRenderer.MeasureText(control.Text, control.Font,
                new Size(control.ClientSize.Width, int.MaxValue), flags);
            Require(text.Width <= control.ClientSize.Width && text.Height <= control.ClientSize.Height,
                name + " text " + text + " clipped in " + Geometry(control));
        }
        return String.Format("{0}={1}x{2},client={3}x{4},font={5}px", name, outer.Width, outer.Height,
            client.Width, client.Height, pixels);
    }

    static string Dialog(Assembly app, Form owner, string name, bool scaled, uint dpi, MonitorInfo monitor)
    {
        using (var dialog = (Form)Activator.CreateInstance(app.GetType("Dashboard+" + name, true)))
        {
            dialog.ShowInTaskbar = false;
            dialog.Show(owner);
            Layout(dialog);
            var output = Field(dialog, "output");
            Transition(dialog, dpi, monitor, output);
            return Measure(dialog, output, scaled, dpi, monitor);
        }
    }

    // Exercise the actual WM_DPICHANGED handler without changing display
    // settings. The physical window remains on the original monitor.
    static void ChangeDpi(Form form, int dpi, MonitorInfo monitor)
    {
        var bounds = new Rect { left = monitor.workLeft + 2, top = monitor.workTop + 2,
            right = monitor.workLeft + 2 + form.Width, bottom = monitor.workTop + 2 + form.Height };
        IntPtr data = Marshal.AllocHGlobal(Marshal.SizeOf(typeof(Rect)));
        try
        {
            Marshal.StructureToPtr(bounds, data, false);
            SendMessage(form.Handle, 0x2e0, new IntPtr(dpi | (dpi << 16)), data);
        }
        finally { Marshal.FreeHGlobal(data); }
        Layout(form);
    }

    static void Transition(Form form, uint dpi, MonitorInfo monitor, Control edit)
    {
        var saved = form.ClientSize;
        var input = edit.Text;
        int font = FontPixels(edit);
        int target = dpi >= 144 ? 120 : 144;
        foreach (int next in new int[] { target, (int)dpi })
        {
            ChangeDpi(form, next, monitor);
            int expected = (int)Math.Round(font * next / (double)dpi);
            Require(Math.Abs(FontPixels(edit) - expected) <= 1 && edit.Text == input,
                "Transition " + form.Name + " target=" + next + " font=" + FontPixels(edit) + " expected=" + expected);
            if (form.GetType().Name == "Dashboard")
            {
                Require(Math.Abs(((ComboBox)Field(form, "activity")).DropDownWidth - 538.0 * next / 96) <= 1,
                    "Transition dropdown " + next);
                // Reproduce the short CI desktop even on a high-resolution
                // monitor. Return directly from a scrolled, constrained form.
                if (next == target)
                {
                    var area = new Rectangle(monitor.workLeft, monitor.workTop, form.Width * 3 / 4, form.Height * 2 / 3);
                    form.GetType().GetMethod("FitWorkArea", BindingFlags.Static | BindingFlags.NonPublic)
                        .Invoke(null, new object[] { form, area });
                    form.ScrollControlIntoView(Field(form, "stopPlan"));
                    Application.DoEvents();
                    Require(form.AutoScroll && area.Contains(form.Bounds), "Expected compact transition");
                }
            }
        }
        Require(form.ClientSize == saved && !form.AutoScroll,
            "DPI round trip " + form.GetType().Name + " expected " + saved + " got " + form.ClientSize);
    }

    static void Scrolls(Form form)
    {
        var point = form.PointToScreen(new Point(12, 12));
        int xy = Pack(point);
        // A precision stream's total movement must equal one full detent.
        form.AutoScrollPosition = Point.Empty;
        for (int i = 0; i < 12; i++) Message(form, 0x20a, -10 << 16, xy);
        int fractional = form.AutoScrollPosition.Y;
        form.AutoScrollPosition = Point.Empty;
        Message(form, 0x20a, -120 << 16, xy);
        Require(fractional < 0 && Math.Abs(form.AutoScrollPosition.Y - fractional) <= 1,
            "Fractional vertical wheel " + fractional + " vs " + form.AutoScrollPosition.Y);
        form.AutoScrollPosition = Point.Empty;
        var routed = System.Windows.Forms.Message.Create(Field(form, "result").Handle, 0x20a,
            new IntPtr(-120 << 16), new IntPtr(xy));
        Require(((IMessageFilter)form).PreFilterMessage(ref routed) && form.AutoScrollPosition.Y == fractional,
            "Scroll the panel outside the focused report");
        Message(form, 0x20e, 30 << 16, xy);
        int horizontal = form.AutoScrollPosition.X;
        Require(horizontal < 0 && form.AutoScrollPosition.Y == fractional, "Horizontal wheel");
        Message(form, 0x20a, (30 << 16) | 4, xy);
        Require(form.AutoScrollPosition.X == 0, "Shift wheel reverse");
        form.AutoScrollPosition = Point.Empty;
        // GESTUREINFO handles belong to User32. Use the decoded points for
        // direct pan tests; no global touch or pointer injection.
        var pan = form.GetType().BaseType.GetMethod("Pan", Private);
        pan.Invoke(form, new object[] { new Point(180, 100), true, false });
        pan.Invoke(form, new object[] { new Point(155, 68), false, true });
        Require(form.AutoScrollPosition == new Point(-25, -32), "Pan " + form.AutoScrollPosition);
        pan.Invoke(form, new object[] { new Point(0, 0), true, true });
        Require(form.AutoScrollPosition == new Point(-25, -32), "Pan did not reset");
    }

    static void SmallWorkArea(Form form, MonitorInfo monitor)
    {
        // Shrink only this test window. A nonzero origin catches code that
        // centers relative to the primary screen instead of the work area.
        var area = new Rectangle(monitor.workLeft + 12, monitor.workTop + 18,
            form.Width * 3 / 4, form.Height * 2 / 3);
        form.GetType().GetMethod("FitWorkArea", BindingFlags.Static | BindingFlags.NonPublic)
            .Invoke(null, new object[] { form, area });
        Application.DoEvents();
        Require(form.AutoScroll && area.Contains(form.Bounds),
            "Work area " + area + " did not constrain " + form.Bounds);
        Scrolls(form);
        var last = Field(form, "stopPlan");
        form.ScrollControlIntoView(last);
        Application.DoEvents();
        var center = new Point(last.Left + last.Width / 2, last.Top + last.Height / 2);
        Require(form.AutoScrollPosition.X < 0 && form.AutoScrollPosition.Y < 0 &&
            form.ClientRectangle.Contains(last.Bounds) && form.GetChildAtPoint(center) == last,
            "Last button " + Geometry(last) + " scroll=" + form.AutoScrollPosition +
            " viewport=" + form.ClientRectangle);
        var full = Rectangle.FromLTRB(monitor.workLeft, monitor.workTop, monitor.workRight, monitor.workBottom);
        form.GetType().GetMethod("FitWorkArea", BindingFlags.Static | BindingFlags.NonPublic)
            .Invoke(null, new object[] { form, full });
        Layout(form);
        Require(!form.AutoScroll && (last.Anchor & AnchorStyles.Bottom) != 0, "Expanded anchors");
    }

    static string Exercise(Assembly app, string desktop, bool scaled, bool minimized)
    {
        Require((bool)Desktop(app, "Current", desktop), "Worker desktop");
        // Exercise the shipped launch helper. A test-only DPI override would
        // hide regressions where production still runs DPI-virtualized.
        if (scaled) app.GetType("Dashboard", true)
            .GetMethod("EnableHighDpi", BindingFlags.NonPublic | BindingFlags.Static).Invoke(null, null);
        Awareness(IntPtr.Zero, scaled);
        Application.EnableVisualStyles();
        using (var form = (Form)Activator.CreateInstance(app.GetType("Dashboard", true)))
        {
            form.ShowInTaskbar = false;
            if (minimized) form.WindowState = FormWindowState.Minimized;
            form.Show();
            if (minimized)
            {
                Application.DoEvents();
                Require(form.WindowState == FormWindowState.Minimized, "Expected minimized launch");
                form.WindowState = FormWindowState.Normal;
                Application.DoEvents();
            }
            Layout(form);
            uint dpi = GetDpiForWindow(form.Handle);
            var monitor = new MonitorInfo { size = Marshal.SizeOf(typeof(MonitorInfo)) };
            Require((scaled ? dpi > 0 : dpi == 96) && GetMonitorInfo(MonitorFromWindow(form.Handle, 0), ref monitor),
                "Monitor and DPI");
            var tasks = (ComboBox)Field(form, "activity");
            Require(Math.Abs(tasks.DropDownWidth - 538.0 * dpi / 96) <= 1, "Activity dropdown DPI");
            var search = (TextBox)Field(form, "search");
            var result = (TextBox)Field(form, "result");
            string main = Measure(form, search, scaled, dpi, monitor);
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
            string reports = Dialog(app, form, "ReportDialog", scaled, dpi, monitor);
            string jobs = Dialog(app, form, "DetachedDialog", scaled, dpi, monitor);
            SmallWorkArea(form, monitor);
            Transition(form, dpi, monitor, search);
            Require(tasks.Items.Count == 2 && result.Text == "Second item", "Transition changed activity");
            Require((bool)Desktop(app, "Current", desktop) && IsWindowVisible(form.Handle), "Final desktop");
            return String.Format("PASS dashboard visible, mode={0} dpi={1} monitorOrigin=({2},{3}) " +
                "Unicode={4} caret=1 scroll={5}->{6} Escape, resize, wheel-xy, pan-points, compact-scroll, simulated-DPI-return monitor={7}x{8} {9} {10} {11}",
                minimized ? "PMv2-restored" : scaled ? "PMv2" : "default", dpi, monitor.left, monitor.top, term.Length, top, after,
                monitor.right - monitor.left, monitor.bottom - monitor.top, main, reports, jobs);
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
            if (mode == "minimized") { startup.flags = 1; startup.show = 7; }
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
                Run(app, "minimized");
                return 0;
            }
            catch (Exception e) { Console.Error.WriteLine(e.Message); return 1; }
        }
        Guid id;
        if (!args[1].StartsWith("Zenny-") || !Guid.TryParseExact(args[1].Substring(6), "N", out id)) return 2;
        string report;
        Application.SetUnhandledExceptionMode(UnhandledExceptionMode.ThrowException);
        try { report = Exercise(app, args[1], args[2] != "default", args[2] == "minimized"); }
        catch (Exception e) { report = "FAIL " + e.GetType().Name + " " + e.Message; }
        using (var f = File.Open(Path.Combine(Path.GetTempPath(), args[1] + ".txt"), FileMode.CreateNew, FileAccess.Write))
        using (var writer = new StreamWriter(f)) writer.Write(report);
        return report.StartsWith("PASS ") ? 0 : 1;
    }
}
