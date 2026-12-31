using System.IO;
using System.Diagnostics;
using System.Collections.Generic;
using System;
using System.Drawing;
using System.Threading.Tasks;
using System.Windows.Forms;

sealed class Dashboard : Form
{
    readonly NotifyIcon icon = new NotifyIcon();
    readonly Label health, resources;
    readonly TextBox result;
    readonly Button refresh, copy, jobs, inspect, runPlan, stopPlan;
    readonly TextBox planName;
    string manifest;
    const string StopTag = "Zenny Harness dashboard stop";
    readonly Color ink = Color.FromArgb(22, 45, 61);
    Label Line(string text, int y, int height, float size)
    {
        var x = new Label { Text = text, Location = new Point(28, y), Size = new Size(525, height),
            Font = new Font("Segoe UI", size), ForeColor = ink };
        Controls.Add(x);
        return x;
    }
    Button ActionButton(string text, int x, int width)
    {
        var b = new Button { Text = text, Location = new Point(x, 404), Size = new Size(width, 40),
            FlatStyle = FlatStyle.Flat, BackColor = Color.FromArgb(15, 102, 98), ForeColor = Color.White };
        b.FlatAppearance.BorderSize = 0;
        Controls.Add(b);
        return b;
    }
    public Dashboard()
    {
        Text = "Zenny Harness";
        Font = new Font("Segoe UI", 10);
        BackColor = Color.FromArgb(245, 248, 250);
        ClientSize = new Size(580, 590);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        Line("Zenny Harness", 20, 46, 22);
        Line("WINDOWS   /   " + Zenny.Version + "      " + Environment.ProcessorCount + " logical processors", 70, 26, 10);
        resources = Line("", 98, 28, 10);
        var bundles = ActionButton("Export reports...", 385, 167);
        bundles.Top = 20;
        bundles.BringToFront();
        bundles.Click += delegate {
            using (var dialog = new ReportDialog()) dialog.ShowDialog(this);
        };
        Line("Universal Agent", 133, 32, 14);
        health = Line("Checking local agent...", 170, 82, 10);
        result = new TextBox {
            Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical,
            Location = new Point(28, 258), Size = new Size(524, 130),
            BackColor = Color.White, ForeColor = ink, BorderStyle = BorderStyle.FixedSingle,
            Text = "Verified copy   /   Choose a source and destination.\r\nExisting files are preserved."
        };
        Controls.Add(result);
        copy = ActionButton("Copy file", 28, 121);
        refresh = ActionButton("Refresh", 161, 115);
        jobs = ActionButton("Receipts", 288, 116);
        jobs.Click += async delegate {
            SetIdle(false);
            result.Text = "Reading agent receipts...";
            var data = await Task.Run(() => Zenny.Probe(true));
            if (IsDisposed) return;
            result.Text = data == null ? "Agent receipts unavailable" : Zenny.Json(data);
            SetIdle(true);
        };
        var hide = ActionButton("Move to tray", 416, 136);
        planName = new TextBox { ReadOnly = true, Location = new Point(28, 462), Width = 524,
            Text = "Choose a trusted file plan to inspect before running." };
        Controls.Add(planName);
        inspect = ActionButton("Inspect plan...", 28, 155);
        runPlan = ActionButton("Run / Resume (2 workers)", 195, 230);
        stopPlan = ActionButton("Stop", 437, 115);
        inspect.Top = runPlan.Top = stopPlan.Top = 505;
        runPlan.Enabled = stopPlan.Enabled = false;
        inspect.Click += delegate {
            using (var dialog = new OpenFileDialog { Filter = "JSON manifest|*.json|All files|*.*" })
            {
                if (dialog.ShowDialog(this) != DialogResult.OK) return;
                manifest = planName.Text = dialog.FileName;
                ExecutePlan(true);
            }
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
        Shown += delegate { UpdateStatus(); };
        icon.Icon = SystemIcons.Application;
        icon.Text = Text;
        icon.DoubleClick += delegate { RestoreWindow(); };
        icon.ContextMenuStrip = new ContextMenuStrip();
        icon.ContextMenuStrip.Items.Add("Open", null, delegate { RestoreWindow(); });
        icon.ContextMenuStrip.Items.Add("Exit", null, delegate { Application.Exit(); });
        FormClosed += delegate { Application.ExitThread(); };
    }
    void SetIdle(bool idle)
    {
        jobs.Enabled = copy.Enabled = inspect.Enabled = idle;
        runPlan.Enabled = idle && manifest != null;
        stopPlan.Enabled = false;
    }
    async void ExecutePlan(bool inspectOnly)
    {
        SetIdle(false);
        result.Text = inspectOnly ? "Inspecting targets..." : "Preparing copy...";
        try
        {
            var path = manifest;
            var start = new ProcessStartInfo(typeof(Dashboard).Assembly.Location,
                (inspectOnly ? "inspect-plan" : "copy-plan") + " \"" + path + "\" 2") {
                UseShellExecute = false, RedirectStandardOutput = true, CreateNoWindow = true,
                StandardOutputEncoding = System.Text.Encoding.UTF8
            };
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
                var output = await Task.Run(() => {
                    var text = child.StandardOutput.ReadToEnd();
                    child.WaitForExit();
                    return "Exit " + child.ExitCode + "\r\n" + text;
                });
                if (!IsDisposed) result.Text = output;
            }
        }
        catch (Exception e) { if (!IsDisposed) result.Text = e.Message; }
        finally { if (!IsDisposed) SetIdle(true); }
    }
    sealed class ReportDialog : Form
    {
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
            control.SetBounds(x, y, width, height);
            Controls.Add(control);
        }

        public ReportDialog()
        {
            Text = "Export reports";
            Font = new Font("Segoe UI", 10);
            ClientSize = new Size(660, 480);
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
            Place(output, 20, 236, 620, 175);
            Place(new Label { Text = "Stop takes effect between exports. Closing this dialog leaves the process running.\nTo recover, select the same file, folder and formats, then inspect or resume." }, 20, 420, 620, 58);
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
                    destination.Text = picker.SelectedPath;
                    output.Clear();
                    Idle(true);
                }
            };
            format.SelectedIndexChanged += delegate { output.Clear(); };
            check.Click += delegate { Execute(true); };
            run.Click += delegate { Execute(false); };
            stop.Click += delegate {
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
        }

        string Mode { get { return new [] { "pdf", "both", "office" }[format.SelectedIndex]; } }

        void Idle(bool idle)
        {
            source.Enabled = folder.Enabled = format.Enabled = idle;
            check.Enabled = run.Enabled = idle && pin.TextLength != 0 && destination.TextLength != 0;
            stop.Enabled = false;
        }

        async void SelectSource()
        {
            using (var picker = new OpenFileDialog { Filter = "UTF-8 text|*.txt" })
            {
                if (picker.ShowDialog(this) != DialogResult.OK) return;
                Idle(false);
                string selected = path.Text = picker.FileName;
                pin.Clear();
                output.Text = "Hashing source...";
                try
                {
                    string hash = await Task.Run(() => {
                        using (var stream = File.OpenRead(selected)) return Zenny.Hash(stream);
                    });
                    if (IsDisposed) return;
                    pin.Text = hash;
                    output.Clear();
                }
                catch (Exception e) { if (!IsDisposed) output.Text = e.Message; }
                finally { if (!IsDisposed) Idle(true); }
            }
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
                using (var process = await Task.Run(() => {
                    string marker = Path.Combine(dir, "stop");
                    if (!inspectOnly && File.Exists(marker))
                    {
                        using (var stream = File.OpenRead(input))
                        {
                            if (Zenny.Hash(stream) != expected) throw new IOException("Source changed since selection.");
                            if (new FileInfo(marker).Length > 128 || File.ReadAllText(marker) != StopTag + " " + expected + " " + mode)
                                throw new IOException("Review the external stop marker before resuming.");
                            File.Delete(marker);
                        }
                    }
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
        if (disposing && !IsDisposed) { icon.Visible = false; icon.Dispose(); }
        base.Dispose(disposing);
    }
    static string AgentSummary(Dictionary<string, object> data)
    {
        if (data == null) return "Unverified   /   Check python.path and the sibling agent installation.";
        object pins, parent, worker, stopped, elapsed;
        bool verified = data.TryGetValue("parent_verified", out parent) && true.Equals(parent);
        string count = verified && data.TryGetValue("pins", out pins) && pins is int
            ? pins.ToString() : "Unverified";
        string state = data.TryGetValue("worker", out worker) && worker is string
            ? (string)worker : "UNVERIFIED";
        if (data.TryGetValue("stopped_reported", out stopped) && true.Equals(stopped))
            state += " (STOPPED)";
        return "Parent pins   /   " + count + "\nChild worker   /   " + state
            + "\nLast checked   /   " + DateTime.Now.ToString("T")
            + (data.TryGetValue("elapsed_ms", out elapsed) && elapsed is int
                ? "      Probe   /   " + elapsed + " ms" : "");
    }
    async void UpdateStatus()
    {
        refresh.Enabled = false;
        using (var process = Process.GetCurrentProcess())
            resources.Text = String.Format("Dashboard PID {0}    /    Session {1}    /    Working set {2:N1} MiB    /    {3:T}",
                process.Id, process.SessionId, process.WorkingSet64 / 1048576.0, DateTime.Now);
        health.Text = "Checking local agent...";
        var a = await Task.Run(() => Zenny.Probe());
        if (IsDisposed) return;
        health.Text = AgentSummary(a);
        refresh.Enabled = true;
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
                if (!IsDisposed) result.Text = Zenny.Json(receipt);
            }
            catch (Exception e) { result.Text = e.Message; }
            finally { if (!IsDisposed) SetIdle(true); }
        }
    }
}
