using System.IO;
using System.Diagnostics;
using System.Collections.Generic;
using System;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Windows.Forms;
using Map = System.Collections.Generic.Dictionary<string, object>;

// WinForms on the inbox Framework does not automatically retarget the
// original form layout on a monitor change. Keep one measured baseline so
// that repeated DPI transitions do not accumulate rounding or font errors.
class ViewportForm : Form, IMessageFilter
{
    sealed class Item
    {
        internal Rectangle Bounds;
        internal AnchorStyles Anchor;
        internal Font Font;
    }

    readonly Dictionary<Control, Item> layout = new Dictionary<Control, Item>();
    readonly Dictionary<ComboBox, int> dropdowns = new Dictionary<ComboBox, int>();
    readonly Dictionary<Font, Font> scaledFonts = new Dictionary<Font, Font>();
    Size initialClient, userClient, lastClient, expandedClient, expandedMinimum;
    int initialDpi, currentDpi;
    bool adjusting, filtering;
    double wheelX, wheelY;
    Point? touch;

    protected void Dropdown(ComboBox box, int width)
    {
        dropdowns.Add(box, width);
        Load += delegate {
            double dpi = currentDpi == 0 ? CurrentAutoScaleDimensions.Width : currentDpi;
            box.DropDownWidth = Math.Max(1, (int)Math.Round(width * dpi / 96));
        };
    }

    void Snapshot()
    {
        initialDpi = currentDpi = (int)Math.Round(CurrentAutoScaleDimensions.Width);
        initialClient = userClient = lastClient = ClientSize;
        foreach (Control c in Controls)
            layout.Add(c, new Item { Bounds = c.Bounds, Anchor = c.Anchor, Font = c.Font });
        TrackScrolling(initialDpi);
    }

    // A scrollable surface can also use the wheel/gesture router without
    // enabling the adaptive form layout or rewriting its AutoScroll bounds.
    internal void TrackScrolling(int dpi)
    {
        currentDpi = dpi;
        if (filtering) return;
        Application.AddMessageFilter(this);
        filtering = true;
    }

    void RememberSize()
    {
        // A compact viewport and the transient size while removing its
        // scrollbars can both be smaller than the requested content.
        if (adjusting || AutoScroll || ClientSize == lastClient) return;
        userClient = new Size((int)Math.Round(ClientSize.Width * (double)initialDpi / currentDpi),
            (int)Math.Round(ClientSize.Height * (double)initialDpi / currentDpi));
    }

    void Unfold()
    {
        if (!AutoScroll) return;
        AutoScrollPosition = Point.Empty;
        AutoScrollMinSize = Size.Empty;
        AutoScroll = false;
        ClientSize = expandedClient;
        MinimumSize = expandedMinimum;
        touch = null;
        wheelX = wheelY = 0;
    }

    internal void Fit(Rectangle area)
    {
        if (area.Width <= 0 || area.Height <= 0 || WindowState != FormWindowState.Normal) return;
        if (initialDpi == 0) Snapshot();
        RememberSize();
        bool folded = AutoScroll;
        SuspendLayout();
        try
        {
            Unfold();
            Size full = Size;
            if (full.Width > area.Width || full.Height > area.Height)
            {
                expandedClient = ClientSize;
                expandedMinimum = MinimumSize;
                foreach (Control c in Controls) c.Anchor = AnchorStyles.Top | AnchorStyles.Left;
                MinimumSize = Size.Empty;
                AutoScroll = true;
                AutoScrollMinSize = expandedClient;
                Size = new Size(Math.Min(full.Width, area.Width), Math.Min(full.Height, area.Height));
            }
            Location = new Point(Math.Max(area.Left, Math.Min(Left, area.Right - Width)),
                Math.Max(area.Top, Math.Min(Top, area.Bottom - Height)));
        }
        finally { ResumeLayout(true); }
        if (folded && !AutoScroll) RestoreAnchors();
        // Windows may have capped the outer frame to the monitor. Compare
        // later user resizes with the settled client, never the requested one.
        lastClient = ClientSize;
    }

    void RestoreAnchors()
    {
        // The Framework's anchor cache still references the old DisplayRectangle
        // until layout has resumed. Rebind only after the new size settles.
        foreach (var entry in layout) entry.Key.Anchor = entry.Value.Anchor;
    }

    internal void Retarget(int dpi, Rectangle suggested, Rectangle area)
    {
        if (dpi <= 0 || initialDpi == 0 || adjusting || WindowState != FormWindowState.Normal) return;
        RememberSize();
        adjusting = true;
        try
        {
            if (dpi != currentDpi)
            {
                SuspendLayout();
                try
                {
                    Unfold();
                    MinimumSize = Size.Empty;
                    double ratio = (double)dpi / initialDpi;
                    Func<int, int> scale = n => (int)Math.Round(n * ratio);
                    int w = scale(initialClient.Width), h = scale(initialClient.Height);
                    var target = new Size(Math.Max(w, scale(userClient.Width)), Math.Max(h, scale(userClient.Height)));
                    var oldFonts = new List<Font>(scaledFonts.Values);
                    scaledFonts.Clear();
                    // Use the original point sizes, expressed in the new window's
                    // pixels. Framework GDI can otherwise use the primary screen.
                    foreach (var pair in layout)
                    {
                        Control c = pair.Key;
                        Font original = pair.Value.Font, font;
                        if (dpi == initialDpi) font = original;
                        else if (!scaledFonts.TryGetValue(original, out font))
                        {
                            font = new Font(original.FontFamily, original.SizeInPoints * dpi / 72f,
                                original.Style, GraphicsUnit.Pixel);
                            scaledFonts.Add(original, font);
                        }
                        c.Font = font;
                        c.Anchor = AnchorStyles.Top | AnchorStyles.Left;
                    }
                    ClientSize = target;
                    foreach (var pair in layout)
                    {
                        Control c = pair.Key;
                        Rectangle b = pair.Value.Bounds;
                        var a = pair.Value.Anchor;
                        int x = scale(b.X), y = scale(b.Y), width = scale(b.Width), height = scale(b.Height);
                        if ((a & AnchorStyles.Right) != 0)
                        {
                            if ((a & AnchorStyles.Left) != 0) width += ClientSize.Width - w;
                            else x += ClientSize.Width - w;
                        }
                        if ((a & AnchorStyles.Bottom) != 0) y += ClientSize.Height - h;
                        c.SetBounds(x, y, width, height);
                    }
                    if (FormBorderStyle == FormBorderStyle.Sizable)
                        MinimumSize = SizeFromClientSize(new Size(w, h));
                    foreach (var pair in dropdowns)
                        pair.Key.DropDownWidth = Math.Max(1, (int)Math.Round(pair.Value * dpi / 96.0));
                    foreach (Font font in oldFonts) font.Dispose();
                    currentDpi = dpi;
                    Location = suggested.Location;
                }
                finally { ResumeLayout(true); }
                RestoreAnchors();
            }
            Fit(area);
        }
        finally { adjusting = false; }
    }

    // Framework autoscaling can start with the primary display's DPI when
    // the first window is on another monitor. Reconcile with this HWND.
    internal void SyncMonitor()
    {
        if (initialDpi == 0 || !IsHandleCreated || adjusting || WindowState != FormWindowState.Normal) return;
        int actual;
        try { actual = (int)Dashboard.WindowDpi(Handle); }
        catch (EntryPointNotFoundException) { return; }
        if (actual > 0 && actual != currentDpi)
            Retarget(actual, Bounds, Screen.FromHandle(Handle).WorkingArea);
    }

    protected override void OnResizeEnd(EventArgs e)
    {
        base.OnResizeEnd(e);
        if (initialDpi != 0 && !adjusting && WindowState == FormWindowState.Normal)
        {
            SyncMonitor();
            var area = Screen.FromHandle(Handle).WorkingArea;
            if (AutoScroll || Size.Width > area.Width || Size.Height > area.Height) Fit(area);
        }
    }

    const int Wheel = 0x20A, HorizontalWheel = 0x20E, Gesture = 0x119, DpiChangedMessage = 0x2E0;
    [StructLayout(LayoutKind.Sequential)]
    struct GestureInfo
    {
        public uint size, flags, id;
        public IntPtr target;
        public short x, y;
        public uint instance, sequence;
        public ulong arguments;
        public uint extra;
    }
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr SendMessage(IntPtr hwnd, int message, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll")] static extern bool GetGestureInfo(IntPtr handle, ref GestureInfo info);
    [DllImport("user32.dll")] static extern bool CloseGestureInfoHandle(IntPtr handle);

    // Optional integration-test observer on one form. Do not inspect input
    // origin without a subscriber. Report only effects, never positions.
    internal Action<string, string, bool, bool> ScrollEffect { get; set; }

    [StructLayout(LayoutKind.Sequential)]
    struct Source { public uint device, origin; }
    [DllImport("user32.dll")] static extern bool GetCurrentInputMessageSource(out Source source);

    static string InputSource()
    {
        Source source;
        try { if (!GetCurrentInputMessageSource(out source)) return "UNKNOWN"; }
        catch (EntryPointNotFoundException) { return "UNKNOWN"; }
        if (source.origin == 2) return "INJECTED"; // IMO_INJECTED
        if (source.origin != 1) return "UNKNOWN"; // IMO_HARDWARE required
        // Some drivers identify touchpad wheels as a mouse. Never infer a
        // touchpad from a fractional delta or from installed devices.
        return source.device == 0x10 ? "TOUCHPAD" : "OTHER_HARDWARE";
    }

    void MoveBy(int dx, int dy)
    {
        Point scroll = AutoScrollPosition;
        int x = Math.Max(0, Math.Min(DisplayRectangle.Width - ClientSize.Width, dx - scroll.X));
        int y = Math.Max(0, Math.Min(DisplayRectangle.Height - ClientSize.Height, dy - scroll.Y));
        if (x != -scroll.X || y != -scroll.Y) AutoScrollPosition = new Point(x, y);
    }

    // Retain fractional pixels independently for precision wheel streams.
    bool ScrollWheel(int message, int keys, int delta)
    {
        if (!AutoScroll || (keys & 8) != 0) return false; // leave Ctrl gestures alone
        bool horizontal = message == HorizontalWheel || (keys & 4) != 0;
        if (horizontal ? !HorizontalScroll.Visible : !VerticalScroll.Visible) return false;
        int lines = SystemInformation.MouseWheelScrollLines;
        int distance = lines < 0 ? (horizontal ? ClientSize.Width : ClientSize.Height) :
            lines * Math.Max(1, (int)Math.Round(18 * currentDpi / 96.0));
        double amount = delta / 120.0 * distance;
        if (horizontal) wheelX += message == HorizontalWheel ? amount : -amount;
        else wheelY -= amount;
        int dx = (int)wheelX, dy = (int)wheelY;
        wheelX -= dx;
        wheelY -= dy;
        MoveBy(dx, dy);
        return true;
    }

    internal void Pan(Point position, bool begin, bool end)
    {
        if (!begin && touch.HasValue) MoveBy(touch.Value.X - position.X, touch.Value.Y - position.Y);
        touch = end ? (Point?)null : position;
    }

    // A wheel message can target the focused child, even when the pointer
    // is on a label. Intercept only messages for this form's own controls.
    public bool PreFilterMessage(ref Message m)
    {
        if (!AutoScroll || (m.Msg != Wheel && m.Msg != HorizontalWheel && m.Msg != Gesture)) return false;
        var c = Control.FromChildHandle(m.HWnd);
        if (c == null || c.FindForm() != this || !Enabled || !Visible) return false;
        var combo = c as ComboBox;
        if (combo != null && combo.DroppedDown) return false;
        if (m.Msg == Wheel && (m.WParam.ToInt64() & 12) == 0)
        {
            long xy = m.LParam.ToInt64();
            var point = PointToClient(new Point(unchecked((short)xy), unchecked((short)(xy >> 16))));
            if (!ClientRectangle.Contains(point)) return false;
            var edit = GetChildAtPoint(point) as TextBox;
            if (edit != null && edit.Multiline && edit.Enabled && edit.Visible)
            {
                if (edit == c) return false;
                // This form's own hovered EDIT can scroll while another
                // control keeps keyboard focus. Do not forward to other apps.
                SendMessage(edit.Handle, m.Msg, m.WParam, m.LParam);
                return true;
            }
        }
        return ScrollMessage(ref m);
    }

    bool ScrollMessage(ref Message m)
    {
        if (!AutoScroll || (m.Msg != Wheel && m.Msg != HorizontalWheel && m.Msg != Gesture)) return false;
        var observe = ScrollEffect;
        string kind = "PAN", source;
        var before = observe == null ? Point.Empty : AutoScrollPosition;
        if (m.Msg == Gesture)
        {
            var info = new GestureInfo { size = (uint)Marshal.SizeOf(typeof(GestureInfo)) };
            if (!GetGestureInfo(m.LParam, ref info) || info.id != 4) return false; // GID_PAN
            source = observe == null ? null : InputSource();
            try { Pan(new Point(info.x, info.y), (info.flags & 1) != 0, (info.flags & 4) != 0); }
            finally { CloseGestureInfoHandle(m.LParam); }
        }
        else
        {
            long xy = m.LParam.ToInt64();
            var point = PointToClient(new Point(unchecked((short)xy), unchecked((short)(xy >> 16))));
            if (!ClientRectangle.Contains(point)) return false;
            source = observe == null ? null : InputSource();
            int delta = unchecked((short)(m.WParam.ToInt64() >> 16));
            if (!ScrollWheel(m.Msg, (int)(m.WParam.ToInt64() & 0xffff), delta)) return false;
            kind = delta % 120 == 0 ? "WHEEL" : "FRACTIONAL";
        }
        if (observe != null)
        {
            var after = AutoScrollPosition;
            if (before != after) observe(source, kind, before.X != after.X, before.Y != after.Y);
        }
        return true;
    }

    protected override void WndProc(ref Message m)
    {
        if (m.Msg == DpiChangedMessage && m.LParam != IntPtr.Zero && initialDpi != 0 &&
            WindowState == FormWindowState.Normal && !adjusting)
        {
            var box = Rectangle.FromLTRB(Marshal.ReadInt32(m.LParam, 0), Marshal.ReadInt32(m.LParam, 4),
                Marshal.ReadInt32(m.LParam, 8), Marshal.ReadInt32(m.LParam, 12));
            Retarget((int)(m.WParam.ToInt64() & 0xffff), box, Screen.FromRectangle(box).WorkingArea);
            m.Result = IntPtr.Zero;
            return;
        }
        if (ScrollMessage(ref m)) { m.Result = IntPtr.Zero; return; }
        base.WndProc(ref m);
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing && filtering) { Application.RemoveMessageFilter(this); filtering = false; }
        base.Dispose(disposing);
        if (disposing)
        {
            foreach (var f in scaledFonts.Values) f.Dispose();
            scaledFonts.Clear();
        }
    }
}

sealed class Dashboard : ViewportForm
{
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr value);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern IntPtr GetWindowDpiAwarenessContext(IntPtr window);
    [DllImport("user32.dll")] static extern bool AreDpiAwarenessContextsEqual(IntPtr first, IntPtr second);
    [DllImport("user32.dll", EntryPoint = "GetDpiForWindow")] internal static extern uint WindowDpi(IntPtr window);

    internal static void EnableHighDpi()
    {
        // Set the UI thread before WinForms creates even its parking window.
        // Leave automation, capture and headless worker coordinates alone.
        try
        {
            if (SetThreadDpiAwarenessContext(new IntPtr(-4)) != IntPtr.Zero) return;
        }
        catch (EntryPointNotFoundException) { }
        SetProcessDPIAware();
    }

    internal static bool NativeDpi(IntPtr window)
    {
        return AreDpiAwarenessContextsEqual(GetWindowDpiAwarenessContext(window), new IntPtr(-4));
    }

    internal static void FitWorkArea(Form form, Rectangle area)
    {
        ((ViewportForm)form).Fit(area);
    }

    internal static void StartLayout(Form form)
    {
        form.SuspendLayout();
        form.AutoScaleDimensions = new SizeF(96, 96);
        form.AutoScaleMode = AutoScaleMode.Dpi;
        // Windows may create a minimized window with a zero-size client.
        // Fit only when normal bounds exist, without moving a taskbar icon.
        EventHandler fit = null;
        fit = delegate {
            if (form.WindowState != FormWindowState.Normal || form.ClientSize.IsEmpty) return;
            form.Resize -= fit;
            FitWorkArea(form, Screen.FromHandle(form.Handle).WorkingArea);
            ((ViewportForm)form).SyncMonitor();
        };
        form.Load += delegate {
            form.Resize += fit;
            fit(form, EventArgs.Empty);
        };
    }

    readonly NotifyIcon icon = new NotifyIcon();
    readonly Label workerTitle, health, resources;
    readonly TextBox result, planName;
    readonly Button refresh, copy, jobs, inspect, runPlan, stopPlan;
    readonly ComboBox activity = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList,
        AccessibleName = "This session's file tasks and agent receipt checks", Enabled = false };
    readonly List<Record> history = new List<Record>();
    readonly TextBox search = new TextBox { AccessibleName = "Search session activity", Enabled = false };
    readonly Timer sampling = new Timer { Interval = 2000 };
    readonly Stopwatch sample = new Stopwatch();
    readonly Timer healthTimer = new Timer { Interval = 15000 };
    readonly Func<bool, Map> readAgent;
    bool initialized, busy, monitoring, checking, closing;
    int observation;
    TimeSpan lastCpu;
    string manifest, inspectedHash;
    const string StopTag = "Zenny Harness dashboard stop";
    const AnchorStyles Wide = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right;
    const AnchorStyles Foot = AnchorStyles.Bottom | AnchorStyles.Left;
    static readonly Color Ink = Color.FromArgb(22, 45, 61);
    static readonly Color Accent = Color.FromArgb(15, 102, 98);
    Label Line(string text, int x, int y, int w, int h, float size, bool heading = false)
    {
        var label = new Label { Text = text, Location = new Point(x, y), Size = new Size(w, h),
            Font = new Font("Segoe UI", size, heading ? FontStyle.Bold : FontStyle.Regular),
            ForeColor = heading ? Accent : Ink, UseMnemonic = false };
        Controls.Add(label);
        return label;
    }
    Button ActionButton(string text, int x, int y, int width, bool primary = false)
    {
        var b = new Button { Text = text, Location = new Point(x, y), Size = new Size(width, 38),
            FlatStyle = FlatStyle.Flat, BackColor = primary ? Accent : Color.White,
            ForeColor = primary ? Color.White : Ink };
        b.FlatAppearance.BorderColor = primary ? Accent : Color.FromArgb(162, 181, 190);
        if (primary) b.EnabledChanged += delegate {
            b.BackColor = b.Enabled ? Accent : Color.FromArgb(229, 237, 240);
            b.FlatAppearance.BorderColor = b.Enabled ? Accent : Color.FromArgb(182, 199, 207);
        };
        Controls.Add(b);
        return b;
    }
    internal static Map ReadAgent(bool receipts)
    {
        if (receipts) return Zenny.Probe(true);
        var pins = Device.Pins();
        if (pins == null) return null;
        if (pins.Length == 3) return Zenny.Probe(); // Legacy agent only.
        return Device.Invoke(new [] { "child", "reliability-status" }, false);
    }

    public Dashboard() : this(ReadAgent) { }
    internal Dashboard(Func<bool, Map> reader)
    {
        readAgent = reader;
        StartLayout(this);
        Text = "Zenny Harness";
        Font = new Font("Segoe UI", 10);
        BackColor = Color.FromArgb(245, 248, 250);
        ClientSize = new Size(736, 580);
        MinimumSize = Size;
        StartPosition = FormStartPosition.CenterScreen;
        Line("Zenny Harness", 22, 14, 250, 45, 20, true);
        Line("Windows   /   " + Zenny.Version, 276, 28, 168, 26, 10);
        refresh = ActionButton("&Refresh", 450, 16, 116);
        var hide = ActionButton("Move to &tray", 576, 16, 136);
        refresh.Anchor = hide.Anchor = AnchorStyles.Right | AnchorStyles.Top;
        workerTitle = Line("Local worker", 24, 72, 330, 25, 10, true);
        health = Line("Checking local worker...", 24, 99, 334, 68, 10);
        health.AccessibleName = "Local worker connection";
        Line("Dashboard process", 370, 72, 342, 25, 10, true);
        resources = Line("", 370, 99, 342, 68, 10);
        resources.AccessibleName = "Dashboard resource use";
        resources.Anchor = Wide;
        copy = ActionButton("&Copy file...", 24, 182, 148, true);
        var bundles = ActionButton("&Export reports...", 182, 182, 176);
        var detached = ActionButton("View &jobs...", 368, 182, 168);
        jobs = ActionButton("Legacy rece&ipts", 546, 182, 166);
        jobs.Anchor = Wide;
        bundles.Click += delegate {
            using (var dialog = new ReportDialog()) dialog.ShowDialog(this);
        };
        detached.Click += delegate {
            using (var dialog = new DetachedDialog()) dialog.ShowDialog(this);
        };
        Line("Session activity", 24, 244, 147, 27, 10, true);
        activity.SetBounds(174, 240, 312, 30);
        Dropdown(activity, 538);
        activity.Anchor = Wide;
        activity.SelectedIndexChanged += delegate {
            var item = activity.SelectedItem as Record;
            if (item != null) result.Text = item.Details;
        };
        Controls.Add(activity);
        var searchLabel = Line("Search", 498, 244, 64, 27, 10);
        searchLabel.Anchor = search.Anchor = AnchorStyles.Top | AnchorStyles.Right;
        search.SetBounds(563, 240, 149, 30);
        search.TextChanged += delegate { FilterHistory(); };
        search.KeyDown += delegate(object sender, KeyEventArgs e) {
            if (e.KeyCode != Keys.Escape) return;
            search.Clear();
            e.SuppressKeyPress = true;
        };
        Controls.Add(search);
        result = new TextBox {
            Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical,
            Location = new Point(24, 278), Size = new Size(688, 134),
            Anchor = Wide, AccessibleName = "Task details",
            BackColor = Color.White, ForeColor = Ink, BorderStyle = BorderStyle.FixedSingle,
            Text = "Copy files without overwriting existing content. Choose a trusted JSON plan below for a batch.\r\n\r\nUse View jobs for detached browser and report workers, or Export reports for report history."
        };
        Controls.Add(result);
        jobs.Click += async delegate {
            SetIdle(false);
            result.Text = "Reading legacy agent receipts...";
            try
            {
                Map data = null;
                try { data = await Task.Run(() => readAgent(true)); }
                catch (Exception) { } // A failed read is not an empty history.
                if (closing || IsDisposed) return;
                var counts = Value(data, "counts") as Map;
                bool available = counts != null && !counts.ContainsKey("UNAVAILABLE");
                if (available)
                    foreach (object n in counts.Values)
                        if (!(n is int) || (int)n < 0) available = false;
                RecordResult("Legacy receipts", !available ? "Unavailable" : counts.Count == 0 ? "Empty" : "Read",
                    !available ? "Legacy receipt history unavailable. Current worker jobs are separate." :
                    counts.Count == 0 ? "No legacy receipts found." : "Legacy agent receipts\r\n" + Zenny.Json(counts));
            }
            finally { if (!closing && !IsDisposed) SetIdle(true); }
        };
        Line("File plan", 24, 439, 108, 28, 10, true).Anchor = Foot;
        planName = new TextBox { ReadOnly = true, Location = new Point(134, 435), Width = 578,
            Anchor = Foot | AnchorStyles.Right, AccessibleName = "Selected copy plan",
            Text = "Select a plan to inspect its destinations before running." };
        Controls.Add(planName);
        inspect = ActionButton("Inspect &plan...", 24, 478, 184);
        runPlan = ActionButton("Run / Res&ume (2 workers)", 218, 478, 294, true);
        stopPlan = ActionButton("&Stop", 522, 478, 190);
        inspect.Anchor = runPlan.Anchor = Foot;
        stopPlan.Anchor = Foot | AnchorStyles.Right;
        Line("Stop skips pending copies. Active copies can finish.", 24, 530, 478, 29, 10).Anchor = Foot;
        var studio = ActionButton("Art Studio...", 522, 526, 190);
        studio.Anchor = Foot | AnchorStyles.Right;
        studio.Click += delegate { using (var dialog = new ArtDialog()) dialog.ShowDialog(this); };
        runPlan.Enabled = stopPlan.Enabled = false;
        inspect.Click += delegate {
            using (var dialog = new OpenFileDialog { Filter = "JSON manifest|*.json|All files|*.*" })
                if (dialog.ShowDialog(this) == DialogResult.OK) InspectPlan(dialog.FileName);
        };
        runPlan.Click += delegate { ExecutePlan(false); };
        stopPlan.Click += delegate {
            try
            {
                using (var file = new FileStream(manifest + ".stop", FileMode.CreateNew, FileAccess.Write))
                using (var writer = new StreamWriter(file)) writer.Write(StopTag);
                stopPlan.Enabled = false;
                result.AppendText("\r\nStop requested. Active copies can finish.");
            }
            catch (Exception e) { result.AppendText("\r\n" + e.Message); }
        };
        copy.Click += delegate { Choose(); };
        refresh.Click += delegate { UpdateStatus(); };
        hide.Click += delegate { StartTray(); Hide(); };
        sampling.Tick += delegate { SampleResources(); };
        healthTimer.Tick += delegate { UpdateStatus(); };
        // Resize and VisibleChanged can run inside HWND creation. Wait
        // until the framework has shown the first complete control tree.
        Shown += delegate { initialized = true; MonitorVisibility(); };
        VisibleChanged += delegate { MonitorVisibility(); };
        Resize += delegate { MonitorVisibility(); };
        EnabledChanged += delegate { MonitorVisibility(); };
        icon.Icon = SystemIcons.Application;
        icon.Text = Text;
        icon.DoubleClick += delegate { RestoreWindow(); };
        icon.ContextMenuStrip = new ContextMenuStrip();
        icon.ContextMenuStrip.Items.Add("Open", null, delegate { RestoreWindow(); });
        icon.ContextMenuStrip.Items.Add("Exit", null, delegate { Application.Exit(); });
        FormClosed += delegate { Application.ExitThread(); };
        ResumeLayout(true);
    }
    protected override void OnLayout(LayoutEventArgs e)
    {
        base.OnLayout(e);
        // Framework WinForms can scale a multiline edit's bottom anchor
        // twice at 200%. Use the actual scaled form and footer positions.
        if (result == null || planName == null) return;
        int gap = Math.Max(1, result.Font.Height);
        int height = planName.Top - gap - result.Top;
        if (height > 0 && result.Height != height) result.Height = height;
    }

    void SetIdle(bool idle)
    {
        busy = !idle;
        MonitorVisibility();
        jobs.Enabled = copy.Enabled = inspect.Enabled = idle;
        search.Enabled = idle && history.Count != 0;
        if (!idle) { search.Clear(); activity.SelectedIndex = -1; }
        activity.Enabled = idle && activity.Items.Count != 0;
        runPlan.Enabled = idle && inspectedHash != null;
        stopPlan.Enabled = false;
    }
    sealed class Record
    {
        internal string Summary, Details;
        public override string ToString() { return Summary; }
    }

    void FilterHistory()
    {
        string term = search.Text;
        activity.BeginUpdate();
        try
        {
            activity.Items.Clear();
            foreach (var item in history)
                if (item.Summary.IndexOf(term, StringComparison.OrdinalIgnoreCase) >= 0 ||
                    item.Details.IndexOf(term, StringComparison.OrdinalIgnoreCase) >= 0)
                    activity.Items.Add(item);
            if (activity.Items.Count > 0) activity.SelectedIndex = 0;
            else result.Text = "No matching activity. Press Esc to clear the search.";
            activity.Enabled = search.Enabled && activity.Items.Count > 0;
        }
        finally { activity.EndUpdate(); }
    }

    void RecordResult(string operation, string state, string details)
    {
        var item = new Record {
            Summary = DateTime.Now.ToString("T") + "    " + operation + "    " + state,
            Details = details
        };
        history.Insert(0, item);
        activity.Items.Insert(0, item);
        activity.SelectedIndex = 0;
    }

    void InspectPlan(string path)
    {
        manifest = planName.Text = path;
        inspectedHash = null;
        ExecutePlan(true);
    }

    async void ExecutePlan(bool inspectOnly)
    {
        SetIdle(false);
        string operation = inspectOnly ? "Inspect plan" : "Copy plan";
        result.Text = inspectOnly ? "Inspecting targets..." : "Preparing copy...";
        string path = manifest;
        try
        {
            var start = new ProcessStartInfo(typeof(Dashboard).Assembly.Location,
                (inspectOnly ? "inspect-plan" : "copy-plan") + " \"" + path + "\" 2") {
                UseShellExecute = false, RedirectStandardOutput = true, CreateNoWindow = true,
                StandardOutputEncoding = System.Text.Encoding.UTF8
            };
            WorkerEnvironment.Apply(start);
            // Hold the manifest for reading across the child operation. A changed
            // plan must be inspected again before clearing even our own marker.
            using (var input = await Task.Run(() => File.OpenRead(path)))
            {
                string digest = await Task.Run(() => Zenny.Hash(input));
                if (IsDisposed) return;
                if (!inspectOnly && inspectedHash != digest)
                    throw new IOException("Plan changed. Inspect the plan again before running.");
                using (var child = await Task.Run(() => {
                    string marker = path + ".stop";
                    if (!inspectOnly && File.Exists(marker))
                    {
                        if (new FileInfo(marker).Length > 128 || File.ReadAllText(marker) != StopTag)
                            throw new IOException("Review the external .stop marker before resuming.");
                        File.Delete(marker);
                    }
                    return Process.Start(start);
                }))
                {
                    if (!IsDisposed)
                    {
                        result.Text = (inspectOnly ? "Inspecting" : "Copying") + "   /   PID " + child.Id;
                        stopPlan.Enabled = !inspectOnly;
                    }
                    string output = await Task.Run(() => {
                        var text = child.StandardOutput.ReadToEnd();
                        child.WaitForExit();
                        return text;
                    });
                    if (IsDisposed) return;
                    // A missing destination is an expected nonzero inspection.
                    // A CLI parse/validation failure has no results and must not
                    // enable Run / Resume.
                    var row = new System.Web.Script.Serialization.JavaScriptSerializer { MaxJsonLength = int.MaxValue }
                        .Deserialize<Dictionary<string, object>>(output);
                    object results, count;
                    if (row == null || !row.TryGetValue("results", out results) ||
                        !(results is System.Collections.IList) || !row.TryGetValue("verified", out count) || !(count is int))
                        throw new InvalidDataException("No plan result. Inspect the plan again.\r\n" + output);
                    int total = ((System.Collections.IList)results).Count;
                    string summary = String.Format("{0}/{1} verified", count, total);
                    inspectedHash = digest;
                    RecordResult(operation, summary, summary + "    /    " + path + "\r\n" + output);
                }
            }
        }
        catch (Exception e)
        {
            inspectedHash = null;
            if (!IsDisposed) RecordResult(operation, "Review required", path + "\r\n" + e.Message);
        }
        finally { if (!IsDisposed) SetIdle(true); }
    }
    internal sealed class DetachedDialog : ViewportForm
    {
        readonly Button source = new Button { Text = "Job folder..." };
        readonly Button readback = new Button { Text = "Check receipt...", Enabled = false };
        string planHash;
        string startingJob;
        readonly Stopwatch startup = new Stopwatch();
        readonly Button reload = new Button { Text = "Rescan", Enabled = false };
        readonly Button stop = new Button { Text = "Request stop", Enabled = false };
        readonly ComboBox jobs = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList };
        readonly TextBox folder = new TextBox { ReadOnly = true };
        readonly TextBox output = new TextBox {
            Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, BackColor = Color.White
        };
        int revision;
        bool busy;

        public DetachedDialog()
        {
            StartLayout(this);
            Text = "Detached browser and report jobs";
            Font = new Font("Segoe UI", 10);
            ClientSize = new Size(625, 445);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterParent;
            var hint = new Label { Text = "Choose a trusted folder. Select a job ID to read progress or its saved receipt." };
            hint.SetBounds(20, 18, 585, 28);
            source.SetBounds(20, 51, 116, 34);
            folder.SetBounds(146, 55, 459, 26);
            jobs.SetBounds(20, 103, 325, 28);
            reload.SetBounds(355, 99, 100, 34);
            stop.SetBounds(465, 99, 140, 34);
            folder.AccessibleName = "Selected job folder";
            jobs.AccessibleName = "Detached job ID";
            output.AccessibleName = "Job progress and receipt";
            output.SetBounds(20, 148, 585, 135);
            var note = new Label { Text = "Stop is cooperative. A step in progress can finish. Closing this view leaves jobs running. Verify external effects before retrying. This view never replays actions." };
            note.SetBounds(20, 299, 585, 60);
            readback.SetBounds(20, 364, 150, 36);
            var warning = new Label { Text = "Select the original trusted plan to open its receipt URL in a fresh browser. Page scripts can run. No click is repeated." };
            warning.SetBounds(182, 364, 423, 76);
            // Keep parent font inheritance from scaling these controls a
            // second time when adding them to the DPI-scaled form.
            hint.Font = output.Font = note.Font = warning.Font = Font;
            Controls.AddRange(new Control[] { hint, source, folder, jobs, reload, stop, output, note, readback, warning });
            readback.Click += delegate {
                using (var picker = new OpenFileDialog { Title = "Check receipt using the original trusted plan", RestoreDirectory = true })
                    if (picker.ShowDialog(this) == DialogResult.OK) CheckReceipt(picker.FileName);
            };
            source.Click += delegate {
                using (var picker = new FolderBrowserDialog { ShowNewFolderButton = false })
                    if (picker.ShowDialog(this) == DialogResult.OK) Discover(picker.SelectedPath);
            };
            reload.Click += delegate { Discover(folder.Text); };
            jobs.SelectedIndexChanged += delegate { ReadStatus(false); };
            stop.Click += delegate { ReadStatus(true); };
            ResumeLayout(true);
        }

        async void PollLater()
        {
            int current = revision;
            await Task.Delay(1000);
            if (!IsDisposed && current == revision) ReadStatus(false);
        }

        void Busy(bool value)
        {
            busy = value;
            source.Enabled = !value;
            jobs.Enabled = !value && jobs.Items.Count > 0;
            reload.Enabled = !value && folder.TextLength > 0;
            if (value) { revision++; stop.Enabled = readback.Enabled = false; planHash = null; }
        }

        async void Discover(string dir)
        {
            if (busy) return;
            Busy(true);
            string previous = dir == folder.Text ? jobs.SelectedItem as string : null;
            folder.Text = dir;
            jobs.Items.Clear();
            output.Text = "Scanning job IDs...";
            try
            {
                var ids = await Task.Run(() => {
                    // Show the most recently updated jobs first. Timestamps order
                    // the picker only. Status still comes from the selected job.
                    var found = new Dictionary<string, DateTime>();
                    foreach (var file in new DirectoryInfo(dir).EnumerateFiles("zh-*"))
                    {
                        var match = System.Text.RegularExpressions.Regex.Match(file.Name,
                            @"\Azh-([0-9a-f]{32})\.(run|json|progress)\z");
                        if (!match.Success) continue;
                        var id = match.Groups[1].Value;
                        DateTime previousTime;
                        if (!found.TryGetValue(id, out previousTime) || file.LastWriteTimeUtc > previousTime)
                            found[id] = file.LastWriteTimeUtc;
                    }
                    var sorted = new List<string>(found.Keys);
                    sorted.Sort((a, b) => found[b] == found[a] ? String.CompareOrdinal(a, b) : found[b].CompareTo(found[a]));
                    return sorted;
                });
                if (IsDisposed) return;
                foreach (string id in ids) jobs.Items.Add(id);
                output.Text = ids.Count + (ids.Count == 1 ? " job found." : " jobs found.") +
                    (ids.Count == 0 ? "" : " Select a job ID. Most recently updated first.");
            }
            catch (Exception e) { if (!IsDisposed) output.Text = e.Message; }
            finally { if (!IsDisposed) Busy(false); }
            if (!IsDisposed && previous != null && jobs.Items.Contains(previous)) jobs.SelectedItem = previous;
        }

        async void CheckReceipt(string path)
        {
            string id = jobs.SelectedItem as string, dir = folder.Text, hash = planHash;
            if (busy || id == null || hash == null) return;
            Busy(true);
            output.Text = "Checking original plan...";
            string child = null;
            try
            {
                child = await Task.Run(() => {
                    using (var stream = File.OpenRead(path))
                    {
                        if (Zenny.Hash(stream) != hash) throw new IOException("Source changed. Select the original plan.");
                        // The worker rechecks the parent and digest and derives only open + check.
                        var launch = Bundle.Start(path, dir, hash, "readback-" + id, true);
                        return (string)new System.Web.Script.Serialization.JavaScriptSerializer()
                            .Deserialize<Dictionary<string, object>>(Zenny.Json(launch))["job"];
                    }
                });
            }
            catch (Exception e)
            {
                if (!IsDisposed) { output.Text = e.Message; planHash = hash; readback.Enabled = true; }
            }
            finally { if (!IsDisposed) Busy(false); }
            if (IsDisposed || child == null) return;
            startingJob = child;
            startup.Restart();
            jobs.Items.Add(child);
            jobs.SelectedItem = child;
        }

        async void ReadStatus(bool cancel)
        {
            var id = jobs.SelectedItem as string;
            if (busy || id == null) return;
            string dir = folder.Text;
            Busy(true);
            try
            {
                var row = await Task.Run(() => Bundle.Status(dir, id, cancel));
                if (IsDisposed) return;
                string progress = row.ContainsKey("completed") && row.ContainsKey("steps")
                    ? String.Format("    /    {0} of {1} steps", row["completed"], row["steps"]) : "";
                output.Text = row["status"] + progress + "    /    Checked " + DateTime.Now.ToString("T")
                    + "\r\n" + Zenny.Json(row);
                if (id == startingJob && "UNKNOWN".Equals(row["status"]))
                {
                    if (startup.ElapsedMilliseconds < 5000) PollLater();
                    else output.AppendText("\r\nWorker unconfirmed. Rescan to inspect this job.");
                }
                else startingJob = null;
                if ("RECONCILE".Equals(row["status"]) && !row.ContainsKey("parentJob") &&
                    row.ContainsKey("planHash") && row.ContainsKey("completed") && row.ContainsKey("steps") &&
                    Convert.ToInt64(row["completed"]) >= 0 && Convert.ToInt64(row["completed"]) < Convert.ToInt64(row["steps"]))
                {
                    string hash = row["planHash"] as string;
                    if (hash != null && System.Text.RegularExpressions.Regex.IsMatch(hash, @"\A[a-f0-9]{64}\z"))
                    {
                        planHash = hash;
                        readback.Enabled = true;
                    }
                }
                stop.Enabled = "RUNNING".Equals(row["status"]);
                if (stop.Enabled || "STOP_REQUESTED".Equals(row["status"])) PollLater();
            }
            catch (Exception e) { if (!IsDisposed) output.Text = e.Message; }
            finally { if (!IsDisposed) Busy(false); }
        }
    }

    internal sealed class ReportDialog : ViewportForm
    {
        readonly CheckBox separate = new CheckBox { Text = "PDF on a separate desktop object" };
        bool desktopActive, requestStop;
        readonly Button browse = new Button { Text = "Job history..." };
        readonly ComboBox history = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList };
        readonly Button source = new Button { Text = "Select text..." };
        readonly Button folder = new Button { Text = "Job folder..." };
        readonly TextBox path = new TextBox { ReadOnly = true };
        readonly TextBox destination = new TextBox { ReadOnly = true };
        readonly TextBox pin = new TextBox { ReadOnly = true };
        readonly ComboBox format = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList };
        readonly Button check = new Button { Text = "Inspect" };
        readonly Button run = new Button { Text = "Run / Resume" };
        readonly Button stop = new Button { Text = "Stop" };
        readonly TextBox output = new TextBox {
            ReadOnly = true, Multiline = true, ScrollBars = ScrollBars.Vertical, BackColor = Color.White
        };

        void Place(Control control, int x, int y, int width, int height)
        {
            if (control is Label || control == output) control.Font = Font;
            control.SetBounds(x, y, width, height);
            Controls.Add(control);
        }

        public ReportDialog()
        {
            StartLayout(this);
            Text = "Export reports";
            Font = new Font("Segoe UI", 10);
            ClientSize = new Size(660, 530);
            StartPosition = FormStartPosition.CenterParent;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = MinimizeBox = false;
            Place(new Label { Text = "Choose a UTF-8 text file and a dedicated, trusted local folder for this job." }, 20, 18, 620, 30);
            Place(source, 20, 50, 135, 34);
            Place(path, 165, 54, 475, 29);
            Place(new Label { Text = "Pinned SHA-256" }, 20, 98, 140, 28);
            pin.Font = new Font("Consolas", 9);
            Place(pin, 165, 96, 475, 28);
            Place(folder, 20, 131, 135, 34);
            Place(destination, 165, 135, 475, 29);
            format.Items.AddRange(new object[] { "PDF", "PDF + Word", "PDF + Word + Excel" });
            format.SelectedIndex = 0;
            Place(format, 20, 186, 209, 30);
            Place(check, 245, 182, 105, 36);
            Place(run, 360, 182, 165, 36);
            Place(stop, 535, 182, 105, 36);
            Place(separate, 20, 226, 620, 26);
            Place(new Label { Text = "Same Windows session. Clipboard, files and credentials remain shared.\nNew renders check Edge binding. Existing files may be reused." }, 20, 253, 620, 46);
            Place(output, 20, 303, 620, 108);
            Place(new Label { Text = "Stop takes effect between exports. Closing this dialog leaves the process running.\nTo recover, select the same file, folder and formats, then inspect or resume." }, 20, 420, 620, 58);
            Place(browse, 20, 478, 135, 34);
            Place(history, 165, 482, 475, 30);
            Dropdown(history, 620);
            history.AccessibleName = "Report history";
            path.AccessibleName = "Report source";
            destination.AccessibleName = "Report job folder";
            pin.AccessibleName = "Report input SHA-256";
            format.AccessibleName = "Export format";
            output.AccessibleName = "Report status and receipt";
            browse.Click += delegate {
                using (var picker = new FolderBrowserDialog { Description = "Choose the parent of your report folders", ShowNewFolderButton = false })
                    if (picker.ShowDialog(this) == DialogResult.OK) LoadJobs(picker.SelectedPath);
            };
            history.SelectedIndexChanged += delegate {
                var job = history.SelectedItem as ReportJob;
                if (job == null) return;
                destination.Text = job.Directory;
                format.SelectedIndex = job.Index;
                path.Clear();
                pin.Text = job.Hash;
                output.Text = job + "\r\nSelect the original source to verify its digest before continuing.";
                Idle(true);
            };
            source.Click += delegate { SelectSource(); };
            folder.Click += delegate {
                using (var picker = new FolderBrowserDialog { Description = "Select a dedicated report folder" })
                {
                    if (picker.ShowDialog(this) != DialogResult.OK) return;
                    if (picker.SelectedPath == Path.GetPathRoot(picker.SelectedPath))
                    {
                        output.Text = "Choose a dedicated subfolder.";
                        return;
                    }
                    if (history.SelectedItem != null)
                    {
                        history.SelectedIndex = -1;
                        path.Clear();
                        pin.Clear();
                    }
                    destination.Text = picker.SelectedPath;
                    output.Clear();
                    Idle(true);
                }
            };
            format.SelectedIndexChanged += delegate {
                separate.Enabled = Mode == "pdf";
                if (!separate.Enabled) separate.Checked = false;
                output.Clear();
            };
            check.Click += delegate { Execute(true); };
            run.Click += delegate { Execute(false); };
            stop.Click += delegate {
                if (desktopActive)
                {
                    requestStop = true;
                    stop.Enabled = false;
                    output.AppendText("\r\nRequesting stop before render. Active exports can finish.");
                    return;
                }
                try
                {
                    using (var file = new FileStream(Path.Combine(destination.Text, "stop"), FileMode.CreateNew, FileAccess.Write))
                    using (var writer = new StreamWriter(file)) writer.Write(StopTag + " " + pin.Text + " " + Mode);
                    stop.Enabled = false;
                    output.AppendText("\r\nStop requested.");
                }
                catch (Exception e) { output.AppendText("\r\n" + e.Message); }
            };
            Idle(true);
            ResumeLayout(true);
        }

        sealed class ReportJob
        {
            internal string Directory, Hash, Summary;
            internal int Index;
            internal DateTime Created;
            public override string ToString() { return Summary; }
        }

        static List<ReportJob> Scan(string root)
        {
            var jobs = new List<ReportJob>();
            foreach (string dir in Directory.EnumerateDirectories(root))
            {
                try
                {
                    var intent = new FileInfo(Path.Combine(dir, "intent.txt"));
                    if ((File.GetAttributes(dir) & FileAttributes.ReparsePoint) != 0 ||
                        !intent.Exists || (intent.Attributes & FileAttributes.ReparsePoint) != 0 ||
                        intent.Length > 128) continue;
                    var match = System.Text.RegularExpressions.Regex.Match(File.ReadAllText(intent.FullName),
                        @"\Av1 (pdf|both|office) ([a-f0-9]{64})\z");
                    if (!match.Success) continue;
                    string mode = match.Groups[1].Value;
                    int index = Array.IndexOf(new [] { "pdf", "both", "office" }, mode);
                    int found = 0;
                    string[] extensions = { "pdf", "docx", "xlsx" };
                    for (int i = 0; i <= index; ++i)
                        if (File.Exists(Path.Combine(dir, "report." + extensions[i]))) ++found;
                    jobs.Add(new ReportJob {
                        Directory = dir, Hash = match.Groups[2].Value, Index = index,
                        Created = intent.LastWriteTime,
                        Summary = String.Format("Unverified   {0}/{1} files   {2}   {3:g}   {4}", found,
                            index + 1, mode, intent.LastWriteTime, Path.GetFileName(dir))
                    });
                }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
            jobs.Sort((a, b) => b.Created.CompareTo(a.Created));
            return jobs;
        }

        async void LoadJobs(string root)
        {
            Idle(false);
            if (history.SelectedItem != null)
            {
                destination.Clear();
                path.Clear();
                pin.Clear();
            }
            history.Items.Clear();
            output.Text = "Reading direct job folders...";
            try
            {
                var entries = await Task.Run(() => Scan(root));
                if (IsDisposed) return;
                foreach (var job in entries) history.Items.Add(job);
                output.Text = entries.Count + " readable jobs in " + root +
                    "\r\nUnverified file counts only. Select a job, then select its original text file and inspect.";
            }
            catch (Exception e) { if (!IsDisposed) output.Text = e.Message; }
            finally { if (!IsDisposed) Idle(true); }
        }

        string Mode { get { return new [] { "pdf", "both", "office" }[format.SelectedIndex]; } }

        void Idle(bool idle)
        {
            source.Enabled = folder.Enabled = browse.Enabled = idle;
            history.Enabled = idle && history.Items.Count > 0;
            format.Enabled = idle && history.SelectedItem == null;
            separate.Enabled = idle && Mode == "pdf";
            check.Enabled = run.Enabled = idle && path.TextLength != 0 && pin.TextLength != 0 && destination.TextLength != 0;
            stop.Enabled = false;
        }

        void SelectSource()
        {
            using (var picker = new OpenFileDialog { Filter = "UTF-8 text and tab-separated files|*.txt;*.tsv" })
            {
                if (picker.ShowDialog(this) != DialogResult.OK) return;
                BindSource(picker.FileName);
            }
        }

        async void BindSource(string selected)
        {
            Idle(false);
            var job = history.SelectedItem as ReportJob;
            path.Clear();
            if (job == null) pin.Clear();
            output.Text = "Hashing source...";
            try
            {
                string hash = await Task.Run(() => {
                    using (var stream = File.OpenRead(selected)) return Zenny.Hash(stream);
                });
                if (IsDisposed) return;
                if (job != null && job.Hash != hash)
                {
                    output.Text = "Source changed. Select a file matching the original digest.";
                    return;
                }
                path.Text = selected;
                pin.Text = hash;
                output.Text = job == null ? "" : job.ToString();
            }
            catch (Exception e) { if (!IsDisposed) output.Text = e.Message; }
            finally { if (!IsDisposed) Idle(true); }
        }

        static void ResumeMarker(string input, string dir, string expected, string mode)
        {
            string marker = Path.Combine(dir, "stop");
            if (!File.Exists(marker)) return;
            if (new FileInfo(marker).Length > 128 || File.ReadAllText(marker) != StopTag + " " + expected + " " + mode)
                throw new IOException("Review the external stop marker before resuming.");
            using (var stream = File.OpenRead(input))
            {
                if (Zenny.Hash(stream) != expected) throw new IOException("Source changed since selection.");
                File.Delete(marker);
            }
        }

        async Task SeparatePdf(string input, string dir, string expected)
        {
            if (Mode != "pdf") throw new ArgumentException("Separate desktop requires PDF only.");
            desktopActive = true;
            requestStop = false;
            try
            {
                string launch = await Task.Run(() => {
                    using (var stream = File.OpenRead(input))
                    {
                        if (Zenny.Hash(stream) != expected) throw new IOException("Source changed since selection.");
                        ResumeMarker(input, dir, expected, "pdf");
                        return Zenny.Json(Bundle.Start(input, dir, expected, "pdf", true));
                    }
                });
                if (IsDisposed) return;
                output.Text = launch;
                var data = new System.Web.Script.Serialization.JavaScriptSerializer()
                    .Deserialize<Dictionary<string, object>>(launch);
                string id = (string)data["job"];
                var watch = Stopwatch.StartNew();
                while (!IsDisposed)
                {
                    bool cancel = requestStop;
                    var row = await Task.Run(() => Bundle.Status(dir, id, cancel));
                    if (IsDisposed) return;
                    output.Text = Zenny.Json(row);
                    string state = (string)row["status"];
                    if (state != "UNKNOWN" && state != "RUNNING" && state != "STOP_REQUESTED") break;
                    stop.Enabled = !requestStop;
                    if (state == "UNKNOWN" && watch.ElapsedMilliseconds > 5000)
                    {
                        output.AppendText("\r\nWorker unconfirmed. Check bundle-status with this job ID.");
                        break;
                    }
                    await Task.Delay(300);
                }
            }
            finally { desktopActive = false; }
        }

        async void Execute(bool inspectOnly)
        {
            Idle(false);
            output.Text = "Checking input...";
            string input = path.Text, dir = destination.Text, expected = pin.Text;
            string mode = Mode;
            var start = new ProcessStartInfo(typeof(Dashboard).Assembly.Location,
                (inspectOnly ? "inspect-bundle" : "bundle") + " \"" + input + "\" \"" + dir + "\" " + expected + " " + mode) {
                UseShellExecute = false, RedirectStandardOutput = true, CreateNoWindow = true,
                StandardOutputEncoding = System.Text.Encoding.UTF8
            };
            try
            {
                if (!inspectOnly && separate.Checked)
                {
                    await SeparatePdf(input, dir, expected);
                    return;
                }
                WorkerEnvironment.Apply(start);
                using (var process = await Task.Run(() => {
                    if (!inspectOnly) ResumeMarker(input, dir, expected, mode);
                    return Process.Start(start);
                }))
                {
                    if (!IsDisposed)
                    {
                        output.Text = (inspectOnly ? "Inspecting" : "Exporting") + "   /   PID " + process.Id;
                        stop.Enabled = !inspectOnly;
                    }
                    string receipt = await Task.Run(() => {
                        string text = process.StandardOutput.ReadToEnd();
                        process.WaitForExit();
                        return "Exit " + process.ExitCode + "\r\n" + text;
                    });
                    if (!IsDisposed) output.Text = receipt;
                }
            }
            catch (Exception e) { if (!IsDisposed) output.Text = e.Message; }
            finally { if (!IsDisposed) Idle(true); }
        }
    }

    public void StartTray() { icon.Visible = true; }
    void RestoreWindow() { Show(); WindowState = FormWindowState.Normal; Activate(); }
    protected override void Dispose(bool disposing)
    {
        if (disposing && !closing)
        {
            closing = true;
            monitoring = false;
            healthTimer.Dispose();
            sampling.Dispose();
            icon.Visible = false;
            icon.Dispose();
        }
        base.Dispose(disposing);
    }
    internal static object Value(Map data, string key)
    {
        object result;
        return data != null && data.TryGetValue(key, out result) ? result : null;
    }

    internal static double Seconds(object value)
    {
        if (!(value is double || value is decimal || value is int || value is long)) return Double.NaN;
        double number = Convert.ToDouble(value);
        return Double.IsInfinity(number) ? Double.NaN : number;
    }

    internal static string Duration(double seconds)
    {
        if (!(seconds >= 0)) return "unknown";
        if (seconds > 0 && seconds < 1) return "<1s";
        if (seconds < 60) return (int)seconds + "s";
        if (seconds < 3600) return (int)seconds / 60 + "m " + (int)seconds % 60 + "s";
        if (seconds >= 3600000) return "1000h+";
        return (int)seconds / 3600 + "h " + (int)seconds / 60 % 60 + "m";
    }

    static string Jobs(object count)
    {
        if (!(count is int) || (int)count < 0) return "?";
        return (int)count > 99999 ? "99999+" : count.ToString();
    }

    // Only a snapshot of the worker's own report. These observations never
    // enable an operation or grant permission to use the session.
    static string Reliability(Map data)
    {
        bool verified;
        return Reliability(data, out verified);
    }

    internal static string Reliability(Map data, out bool verified)
    {
        verified = false;
        var snapshot = Value(data, "snapshot") as Map;
        if (snapshot == null) return "Worker status unavailable.\nNative copy remains available.";
        object live = Value(snapshot, "live");
        object mode = Value(Value(snapshot, "health") as Map, "state");
        string state = "IDLE".Equals(mode) ? "idle" : "BUSY".Equals(mode) ? "busy" :
            "READY".Equals(mode) ? "ready" : "STOPPED".Equals(mode) ? "stopped" : null;
        double age = Seconds(Value(snapshot, "heartbeat_age"));
        double lease = Seconds(Value(snapshot, "lease_remaining"));
        string pending = Jobs(Value(snapshot, "pending_jobs"));
        string unresolved = Jobs(Value(snapshot, "unresolved_current_jobs"));
        var reasons = Value(data, "reasons") as System.Collections.IList;
        verified = "READY".Equals(Value(data, "status")) && reasons != null && reasons.Count == 0 &&
            true.Equals(Value(snapshot, "identity_ok")) && true.Equals(live) && age >= 0 && lease > 0 &&
            state != null && state != "stopped" && pending != "?" && unresolved == "0";
        string report = false.Equals(live) ? (state == "stopped" ? "Worker stopped" : "Worker offline") :
            lease <= 0 ? "Worker lease expired" :
            !true.Equals(Value(snapshot, "identity_ok")) ? "Worker identity unconfirmed" :
            verified ? "Ready    /    Worker " + state :
            (state == "busy" || state == "idle") ? "Reported " + state + "    /    Check required" : "Worker unconfirmed";
        return report + "\nHeartbeat age " + Duration(age) + "    /    Lease " +
            (lease <= 0 ? "expired" : Duration(lease)) + "\nPending " + pending + "    /    Unresolved " + unresolved;
    }

    internal static string AgentSummary(Map data)
    {
        if (data != null && (data.ContainsKey("snapshot") || data.ContainsKey("status"))) return Reliability(data);
        if (data == null) return "Worker unavailable. Check local diagnostics.\nNative copy remains available.";
        object pins, parent, worker, stopped, query;
        bool verified = data.TryGetValue("parent_verified", out parent) && true.Equals(parent);
        string count = verified && data.TryGetValue("pins", out pins) && pins is int
            ? pins + " verified" : "unverified";
        bool checkedChild = data.TryGetValue("child_query_verified", out query) && true.Equals(query);
        string state = "unverified";
        if (checkedChild && data.TryGetValue("worker", out worker))
        {
            if ("OFFLINE".Equals(worker))
                state = data.TryGetValue("stopped_reported", out stopped) && true.Equals(stopped)
                    ? "stopped" : "offline";
            if ("LIVE_IDLE_REPORTED".Equals(worker)) state = "online, idle";
            if ("LIVE_BUSY_REPORTED".Equals(worker)) state = "online, busy";
            if ("LIVE_READY_REPORTED".Equals(worker)) state = "reported ready";
            if ("LIVE_HEALTH_UNCONFIRMED".Equals(worker)) state = "online, health unconfirmed";
        }
        return "Parent pins    " + count + "\nChild worker    " + state
            + "\nLegacy agent    /    No lease information";
    }
    void SampleResources()
    {
        using (var process = Process.GetCurrentProcess())
        {
            var cpu = process.TotalProcessorTime;
            double elapsed = sample.Elapsed.TotalMilliseconds;
            int cores = Environment.ProcessorCount;
            string usage = elapsed <= 0 ? "sampling..." :
                ((cpu - lastCpu).TotalMilliseconds / (elapsed * cores)).ToString("P1");
            lastCpu = cpu;
            sample.Restart();
            resources.Text = String.Format("CPU    {0}    /    {1} logical processors\nWorking set    {2:N1} MiB\nPID    {3}    /    Session    {4}",
                usage, cores, process.WorkingSet64 / 1048576.0, process.Id, process.SessionId);
        }
    }
    void MonitorVisibility()
    {
        if (!initialized || closing || IsDisposed || !IsHandleCreated) return;
        bool shown = Visible && WindowState != FormWindowState.Minimized;
        if (sampling.Enabled != shown)
        {
            sampling.Enabled = shown;
            sample.Reset();
            if (shown) SampleResources();
        }
        bool active = shown && Enabled && !busy;
        if (active == monitoring) return;
        monitoring = active;
        ++observation;
        healthTimer.Stop();
        if (active) UpdateStatus();
    }

    async void UpdateStatus()
    {
        if (!monitoring || checking || closing) return;
        // Keep the refresh button, keyboard focus, search and selected
        // activity untouched. Only one bounded read can be in flight.
        checking = true;
        healthTimer.Stop();
        int revision = observation;
        workerTitle.Text = "Local worker    /    Checking...";
        try
        {
            Map data = null;
            try { data = await Task.Run(() => readAgent(false)); }
            catch (Exception) { } // Binding, timeout and malformed output all invalidate the sample.
            if (closing || IsDisposed || !monitoring || observation != revision) return;
            health.Text = AgentSummary(data);
            workerTitle.Text = "Local worker    /    Checked " + DateTime.Now.ToString("HH:mm:ss");
        }
        finally
        {
            checking = false;
            if (monitoring && !closing && !IsDisposed)
            {
                if (observation != revision) UpdateStatus(); // Visible again after a stale read.
                else healthTimer.Start();
            }
        }
    }
    async void Choose()
    {
        using (var src = new OpenFileDialog())
        using (var dst = new SaveFileDialog { OverwritePrompt = false, Title = "Choose destination (existing files preserved)" })
        {
            if (src.ShowDialog(this) != DialogResult.OK) return;
            dst.FileName = Path.GetFileName(src.FileName);
            if (dst.ShowDialog(this) != DialogResult.OK) return;
            SetIdle(false);
            result.Text = "Copying and verifying...";
            try
            {
                string source = src.FileName, target = dst.FileName;
                var receipt = await Task.Run(() => Zenny.Copy(source, target));
                if (!IsDisposed) RecordResult("Copy file", "Verified", target + "\r\n" + Zenny.Json(receipt));
            }
            catch (Exception e) { if (!IsDisposed) RecordResult("Copy file", "Review required", e.Message); }
            finally { if (!IsDisposed) SetIdle(true); }
        }
    }
}
