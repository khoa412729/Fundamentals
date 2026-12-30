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
            var start = new ProcessStartInfo(Application.ExecutablePath,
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
