// Default and --monitors run on a separate desktop. --scroll SECONDS
// explicitly opens a visible test surface on the current desktop. No mode
// switches desktops, drives global input or changes Windows settings.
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
using Map = System.Collections.Generic.Dictionary<string, object>;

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
        double expected = edit.Font.Unit == GraphicsUnit.Pixel ? edit.Font.Size :
            edit.Font.SizeInPoints * dpi / 72.0;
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
        var observer = form.GetType().BaseType.GetProperty("ScrollEffect", Private);
        var effects = new Effects();
        observer.SetValue(form, new Action<string, string, bool, bool>(effects.Count), null);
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
        var outside = System.Windows.Forms.Message.Create(form.Handle, 0x20e,
            new IntPtr(120 << 16), new IntPtr(Pack(form.PointToScreen(new Point(-20, -20)))));
        Require(!((IMessageFilter)form).PreFilterMessage(ref outside) && form.AutoScrollPosition == Point.Empty,
            "Out-of-viewport wheel");
        observer.SetValue(form, null, null);
        Require(effects.horizontal > 0 && effects.vertical > 0 && effects.fractional > 0 &&
            effects.Status == "NOT_OBSERVED", "Synthetic input counted as touchpad hardware or effects missing");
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

    // Only the data source is substituted. Exercise real timer, visibility,
    // click and async completion paths without contacting an installed agent.
    sealed class Worker
    {
        internal readonly ManualResetEventSlim release = new ManualResetEventSlim();
        internal volatile string mode = "normal";
        internal int reads;
        internal Map Read(bool receipts)
        {
            if (receipts) return new Map { { "counts", new Map { { "UNAVAILABLE", 1 } } } };
            string scenario = mode;
            Interlocked.Increment(ref reads);
            if (scenario == "blocked" && !release.Wait(5000)) throw new TimeoutException();
            if (scenario == "failed") throw new IOException("private failure");
            var snapshot = new Map {
                { "live", true }, { "identity_ok", scenario != "mismatch" },
                { "health", new Map { { "state", "IDLE" } } }, { "heartbeat_age", 5.01m },
                { "lease_remaining", scenario == "blocked" ? -1 : 5115.54 },
                { "pending_jobs", 2 }, { "unresolved_current_jobs", 0 }
            };
            if (scenario == "missing") snapshot.Remove("lease_remaining");
            if (scenario == "review") snapshot["unresolved_current_jobs"] = 1;
            return new Map { { "status", "READY" }, { "reasons", new object[0] }, { "snapshot", snapshot } };
        }
        internal Form Open(Assembly app)
        {
            return (Form)Activator.CreateInstance(app.GetType("Dashboard", true), Private, null,
                new object[] { new Func<bool, Map>(Read) }, null);
        }
    }

    static void WaitUntil(Func<bool> condition, string reason)
    {
        var watch = Stopwatch.StartNew();
        while (!condition() && watch.ElapsedMilliseconds < 6000)
        {
            Application.DoEvents();
            Thread.Sleep(10);
        }
        Require(condition(), reason);
    }

    static System.Windows.Forms.Timer PollTimer(Form form)
    {
        return (System.Windows.Forms.Timer)form.GetType().GetField("healthTimer", Private).GetValue(form);
    }

    static void CheckWorker(Form form, Worker worker)
    {
        var timer = PollTimer(form);
        var refresh = (Button)Field(form, "refresh");
        var health = Field(form, "health");
        var search = Field(form, "search");
        var tasks = (ComboBox)Field(form, "activity");
        var result = Field(form, "result");
        var selection = tasks.SelectedItem;
        string query = search.Text, content = result.Text;
        int interval = timer.Interval, before = worker.reads;
        worker.mode = "blocked";
        timer.Interval = 100;
        try
        {
            WaitUntil(() => worker.reads > before && !timer.Enabled, "Timed worker refresh");
            timer.Interval = interval;
            refresh.PerformClick();
            refresh.PerformClick();
        }
        finally { worker.release.Set(); }
        WaitUntil(() => timer.Enabled, "Blocked read completion");
        Require(worker.reads == before + 1 && health.Text.Contains("expired") && !health.Text.Contains("Ready"),
            "Overlapping reads or expired lease accepted");
        foreach (var scenario in new [] { "missing", "review", "mismatch", "failed", "normal" })
        {
            before = worker.reads;
            worker.mode = scenario;
            refresh.PerformClick();
            WaitUntil(() => worker.reads > before && timer.Enabled, "Manual worker refresh " + scenario);
            Require(worker.reads == before + 1 && health.Text.Contains("Ready") == (scenario == "normal"),
                "Readiness " + scenario + " " + health.Text);
            if (scenario == "missing") Require(health.Text.Contains("Lease unknown"), "Missing lease");
            if (scenario == "review") Require(health.Text.Contains("Unresolved 1"), "Unresolved count " + health.Text);
            if (scenario == "failed") Require(health.Text.Contains("unavailable") &&
                !health.Text.Contains("private") && !health.Text.Contains("Heartbeat"), "Failed sample left stale state");
        }
        Require(search.Focused && query == search.Text && content == result.Text &&
            tasks.SelectedItem == selection, "Refresh interrupted keyboard focus or activity");
    }

    // DoEvents can uninstall an automatic WinForms context between calls.
    // Keep a single explicit STA target throughout the worker: async health
    // completions and timer handles must never migrate to a pool thread.
    static void PumpOnSta()
    {
        WindowsFormsSynchronizationContext.AutoInstall = false;
        SynchronizationContext.SetSynchronizationContext(new WindowsFormsSynchronizationContext());
        Control.CheckForIllegalCrossThreadCalls = true;
    }

    static string stage = "initialize";

    static string Exercise(Assembly app, string desktop, bool scaled, bool minimized)
    {
        Require((bool)Desktop(app, "Current", desktop), "Worker desktop");
        // Exercise the shipped launch helper. A test-only DPI override would
        // hide regressions where production still runs DPI-virtualized.
        if (scaled) app.GetType("Dashboard", true)
            .GetMethod("EnableHighDpi", BindingFlags.NonPublic | BindingFlags.Static).Invoke(null, null);
        Awareness(IntPtr.Zero, scaled);
        Application.EnableVisualStyles();
        PumpOnSta();
        var worker = new Worker();
        using (var form = worker.Open(app))
        {
            form.ShowInTaskbar = false;
            if (minimized) form.WindowState = FormWindowState.Minimized;
            stage = "show";
            form.Show();
            stage = "initial-layout";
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
            var health = Field(form, "health");
            WaitUntil(() => PollTimer(form).Enabled && health.Text.Contains("Worker idle"), "Initial worker health");
            Require(health.Text.Contains("Heartbeat age 5s") && health.Text.Contains("Lease 1h 25m") &&
                health.Text.Contains("Pending 2") && health.Text.Contains("Unresolved 0"), "Worker metrics");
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
            stage = "refresh";
            CheckWorker(form, worker);
            stage = "input";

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
            stage = "dialogs";
            string reports = Dialog(app, form, "ReportDialog", scaled, dpi, monitor);
            string jobs = Dialog(app, form, "DetachedDialog", scaled, dpi, monitor);
            stage = "transition";
            SmallWorkArea(form, monitor);
            Transition(form, dpi, monitor, search);
            Require(tasks.Items.Count == 2 && result.Text == "Second item", "Transition changed activity");
            stage = "legacy";
            var legacy = (Button)Field(form, "jobs");
            legacy.PerformClick();
            WaitUntil(() => legacy.Enabled && PollTimer(form).Enabled, "Legacy receipt completion");
            Require(tasks.Text.Contains("Unavailable") && result.Text.Contains("history unavailable"),
                "Unavailable legacy receipts reported as read");
            stage = "hide-restore";
            form.Hide();
            Require(!PollTimer(form).Enabled, "Background health polling");
            form.Show();
            WaitUntil(() => PollTimer(form).Enabled, "Resume health polling");
            Require((bool)Desktop(app, "Current", desktop) && IsWindowVisible(form.Handle), "Final desktop");
            stage = "dispose";
            return String.Format("PASS dashboard visible, mode={0} dpi={1} monitorOrigin=({2},{3}) " +
                "Unicode={4} caret=1 scroll={5}->{6} Escape, resize, live-health-fixture, legacy-receipts, wheel-xy, pan-points, compact-scroll, simulated-DPI-return monitor={7}x{8} {9} {10} {11}",
                minimized ? "PMv2-restored" : scaled ? "PMv2" : "default", dpi, monitor.left, monitor.top, term.Length, top, after,
                monitor.right - monitor.left, monitor.bottom - monitor.top, main, reports, jobs);
        }
    }

    static string Json(Assembly app, object result)
    {
        return (string)app.GetType("Zenny", true).GetMethod("Json",
            BindingFlags.Static | BindingFlags.NonPublic).Invoke(null, new object[] { result });
    }

    static void InitDisplay(Assembly app)
    {
        app.GetType("Dashboard", true).GetMethod("EnableHighDpi",
            BindingFlags.NonPublic | BindingFlags.Static).Invoke(null, null);
        Awareness(IntPtr.Zero, true);
        Application.EnableVisualStyles();
    }

    // Move a real form between enumerated monitors. Do not send WM_DPICHANGED
    // or call Fit/Retarget in this path. Require Windows to report new DPI.
    static uint CheckScreen(Form form, Screen screen, float points)
    {
        Layout(form);
        var edit = Field(form, "search");
        var items = (ComboBox)Field(form, "activity");
        uint dpi = GetDpiForWindow(form.Handle);
        var monitor = new MonitorInfo { size = Marshal.SizeOf(typeof(MonitorInfo)) };
        Require(GetMonitorInfo(MonitorFromWindow(form.Handle, 0), ref monitor) && dpi != 0 &&
            Rectangle.FromLTRB(monitor.left, monitor.top, monitor.right, monitor.bottom) == screen.Bounds,
            "Monitor target");
        Measure(form, edit, true, dpi, monitor);
        Require(Math.Abs(points * dpi / 72.0 - FontPixels(edit)) <= 1 &&
            Math.Abs(items.DropDownWidth - 538.0 * dpi / 96) <= 1, "Monitor scaling");
        return dpi;
    }

    static uint MoveTo(Form form, Screen screen, float points)
    {
        var work = screen.WorkingArea;
        form.Location = new Point(work.Left + (work.Width - form.Width) / 2,
                                  work.Top + (work.Height - form.Height) / 2);
        return CheckScreen(form, screen, points);
    }

    static string Monitors(Assembly app, string desktop)
    {
        Require((bool)Desktop(app, "Current", desktop), "Worker desktop");
        InitDisplay(app);
        PumpOnSta();
        var screens = Screen.AllScreens;
        int checkedMoves = 0, mixed = 0;
        uint start = 0, other = 0;
        var worker = new Worker();
        using (var form = worker.Open(app))
        {
            form.ShowInTaskbar = false;
            form.Show();
            var home = Screen.FromHandle(form.Handle);
            float points = Field(form, "search").Font.SizeInPoints;
            start = CheckScreen(form, home, points);
            Size original = form.ClientSize;
            foreach (var candidate in screens)
            {
                if (candidate.Bounds == home.Bounds) continue;
                uint dpi = MoveTo(form, candidate, points);
                Require(MoveTo(form, home, points) == start && form.ClientSize == original,
                    "Monitor return");
                checkedMoves++;
                if (dpi != start) { mixed++; other = dpi; }
            }
        }
        Require((bool)Desktop(app, "Current", desktop), "Worker desktop after move");
        return Json(app, new { status = mixed > 0 ? "VERIFIED" : "NOT_OBSERVED", monitorCount = screens.Length,
            roundTrips = checkedMoves, mixedDpiRoundTrips = mixed, startDpi = start, otherDpi = other });
    }

    sealed class Effects
    {
        internal int horizontal, vertical, touchpadX, touchpadY, pan, fractional, otherHardware, injected, unknown;
        internal void Count(string source, string kind, bool x, bool y)
        {
            if (x) horizontal++;
            if (y) vertical++;
            if (kind == "PAN") pan++;
            if (kind == "FRACTIONAL") fractional++;
            if (source == "TOUCHPAD")
            {
                if (x) touchpadX++;
                if (y) touchpadY++;
            }
            else if (source == "OTHER_HARDWARE") otherHardware++;
            else if (source == "INJECTED") injected++;
            else unknown++;
        }

        internal string Status
        {
            get { return touchpadX > 0 && touchpadY > 0 ? "VERIFIED" :
                touchpadX > 0 || touchpadY > 0 ? "PARTIAL" : "NOT_OBSERVED"; }
        }
    }

    // This opt-in fixture instantiates only the app's scrolling base form.
    // No file actions, agent, external windows, input injection, keyboard or
    // clipboard access. Print aggregate effects only. No history is stored.
    static int LiveScroll(Assembly app, int seconds)
    {
        InitDisplay(app);
        var counts = new Effects();
        int mismatches = 0;
        var clock = new Stopwatch();
        using (var font = new Font("Segoe UI", 11))
        using (var form = (Form)Activator.CreateInstance(app.GetType("ViewportForm", true)))
        using (var timer = new System.Windows.Forms.Timer { Interval = 200 })
        {
            form.SuspendLayout();
            form.AutoScaleDimensions = new SizeF(96, 96);
            form.AutoScaleMode = AutoScaleMode.Dpi;
            form.FormBorderStyle = FormBorderStyle.FixedDialog;
            form.MaximizeBox = false;
            form.StartPosition = FormStartPosition.CenterScreen;
            form.Font = font;
            form.ClientSize = new Size(540, 320);
            var surface = new Panel { Size = new Size(1080, 640), BackColor = Color.FromArgb(238, 246, 246) };
            form.Controls.Add(surface);
            form.ResumeLayout(true);
            surface.Paint += delegate(object sender, PaintEventArgs e) {
                int step = Math.Max(24, form.Font.Height * 2);
                using (var brush = new SolidBrush(Color.FromArgb(154, 202, 201)))
                {
                    for (int x = 0; x < surface.Width; x += step)
                        for (int y = 0; y < surface.Height; y += step)
                            e.Graphics.FillEllipse(brush, x, y, 5, 5);
                }
                var area = form.ClientRectangle;
                area.Offset(-surface.Left, -surface.Top);
                string tip = "Cu\u1ed9n hai ng\u00f3n tay tr\u00ean b\u00e0n di chu\u1ed9t\n" +
                    "theo chi\u1ec1u d\u1ecdc v\u00e0 chi\u1ec1u ngang.\n\n" +
                    "D\u1ecdc   " + counts.vertical + "        Ngang   " + counts.horizontal;
                TextRenderer.DrawText(e.Graphics, tip, form.Font, area, Color.FromArgb(12, 70, 70),
                    TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPrefix);
            };
            var observer = form.GetType().GetProperty("ScrollEffect", Private);
            Action<string, string, bool, bool> onScroll = delegate(string source, string kind, bool x, bool y) {
                if (clock.Elapsed.TotalSeconds >= seconds || Form.ActiveForm != form) return;
                Rect rect;
                if (!GetWindowRect(surface.Handle, out rect) ||
                    form.PointToClient(new Point(rect.left, rect.top)) != form.AutoScrollPosition)
                {
                    mismatches++;
                    return;
                }
                counts.Count(source, kind, x, y);
                surface.Invalidate();
            };
            form.Shown += delegate {
                var area = Screen.FromHandle(form.Handle).WorkingArea;
                form.Size = new Size(Math.Min(area.Width, form.Width), Math.Min(area.Height, form.Height));
                form.Location = new Point(area.Left + (area.Width - form.Width) / 2, area.Top + (area.Height - form.Height) / 2);
                form.GetType().GetMethod("TrackScrolling", Private).Invoke(form,
                    new object[] { (int)GetDpiForWindow(form.Handle) });
                form.AutoScroll = true;
                form.AutoScrollMinSize = surface.Size;
                form.AutoScrollPosition = new Point((surface.Width - form.ClientSize.Width) / 2,
                                                     (surface.Height - form.ClientSize.Height) / 2);
                observer.SetValue(form, onScroll, null);
                clock.Start();
                timer.Start();
            };
            timer.Tick += delegate {
                int left = seconds - (int)clock.Elapsed.TotalSeconds;
                if (left <= 0) { form.Close(); return; }
                form.Text = "Zenny Harness  /  Touchpad  /  " + left + " s  /  " + counts.Status;
            };
            Application.Run(form);
            timer.Stop();
            clock.Stop();
        }
        Console.WriteLine(Json(app, new {
            status = mismatches > 0 ? "FAILED" : counts.Status, elapsedMs = clock.ElapsedMilliseconds,
            horizontalEffects = counts.horizontal, verticalEffects = counts.vertical,
            windowsTouchpadX = counts.touchpadX, windowsTouchpadY = counts.touchpadY,
            panEffects = counts.pan, fractionalEffects = counts.fractional,
            otherHardware = counts.otherHardware, unknownSource = counts.unknown,
            injected = counts.injected, readbackMismatches = mismatches
        }));
        return mismatches == 0 ? 0 : 1;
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
            if (mode == "monitors" && code == 0 && evidence.StartsWith("PASS "))
                Console.WriteLine(evidence.Substring(5));
            else Console.WriteLine("{0} foregroundEndpointsEqual={1}", evidence, foreground == GetForegroundWindow());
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
        if (args.Length < 1 || args.Length > 3) return 2;
        var app = Assembly.LoadFrom(Path.GetFullPath(args[0]));
        if (args.Length == 2 || (args.Length == 3 && args[1] == "--scroll"))
        {
            try
            {
                if (args.Length == 2 && args[1] == "--monitors") Run(app, "monitors");
                else
                {
                    int seconds;
                    if (args.Length != 3 || !int.TryParse(args[2], out seconds) || seconds < 1 || seconds > 300) return 2;
                    Application.SetUnhandledExceptionMode(UnhandledExceptionMode.ThrowException);
                    return LiveScroll(app, seconds);
                }
                return 0;
            }
            catch (Exception e) { Console.Error.WriteLine("Display observation failed " + e.GetType().Name); return 1; }
        }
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
        try { report = args[2] == "monitors" ? "PASS " + Monitors(app, args[1]) :
            Exercise(app, args[1], args[2] != "default", args[2] == "minimized"); }
        catch (Exception e)
        {
            e = e.GetBaseException();
            report = "FAIL " + e.GetType().Name + " stage=" + stage;
            if (args[2] != "monitors") report += " " + e.Message + " " + new StackTrace(e, false);
        }
        using (var f = File.Open(Path.Combine(Path.GetTempPath(), args[1] + ".txt"), FileMode.CreateNew, FileAccess.Write))
        using (var writer = new StreamWriter(f)) writer.Write(report);
        return report.StartsWith("PASS ") ? 0 : 1;
    }
}
