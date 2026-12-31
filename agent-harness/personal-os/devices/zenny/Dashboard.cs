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
        var detached = ActionButton("Browser jobs...", 385, 167);
        detached.Top = 126;
        detached.BringToFront();
        detached.Click += delegate {
            using (var dialog = new DetachedDialog()) dialog.ShowDialog(this);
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
            WorkerEnvironment.Apply(start);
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
    sealed class DetachedDialog : Form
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
            Text = "Detached browser and report jobs";
            Font = new Font("Segoe UI", 10);
            ClientSize = new Size(625, 445);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterParent;
            var hint = new Label { Text = "Choose a trusted job folder. Select an ID to read progress or the saved receipt." };
            hint.SetBounds(20, 18, 585, 28);
            source.SetBounds(20, 51, 116, 34);
            folder.SetBounds(146, 55, 459, 26);
            jobs.SetBounds(20, 103, 325, 28);
            reload.SetBounds(355, 99, 100, 34);
            stop.SetBounds(465, 99, 140, 34);
            output.SetBounds(20, 148, 585, 135);
            var note = new Label { Text = "Stop is cooperative. A step in progress can finish. Closing this view leaves jobs running. Verify external effects before retrying. This view never replays actions." };
            note.SetBounds(20, 299, 585, 60);
            readback.SetBounds(20, 364, 150, 36);
            var warning = new Label { Text = "Select the original trusted plan to open its receipt URL in a fresh browser. Page scripts can run. No click is repeated." };
            warning.SetBounds(182, 356, 423, 80);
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
                    var found = new HashSet<string>();
                    foreach (string file in Directory.EnumerateFiles(dir, "zh-*"))
                    {
                        var match = System.Text.RegularExpressions.Regex.Match(Path.GetFileName(file),
                            @"\Azh-([0-9a-f]{32})\.(run|json|progress)\z");
                        if (match.Success) found.Add(match.Groups[1].Value);
                    }
                    var sorted = new List<string>(found);
                    sorted.Sort(StringComparer.Ordinal);
                    return sorted;
                });
                if (IsDisposed) return;
                foreach (string id in ids) jobs.Items.Add(id);
                output.Text = ids.Count + (ids.Count == 1 ? " job found." : " jobs found.") + " Select a job ID.";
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
                output.Text = Zenny.Json(row);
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

    sealed class ReportDialog : Form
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
            control.SetBounds(x, y, width, height);
            Controls.Add(control);
        }

        public ReportDialog()
        {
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
            history.DropDownWidth = 620;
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
        if (disposing && !IsDisposed) { icon.Visible = false; icon.Dispose(); }
        base.Dispose(disposing);
    }
    static string AgentSummary(Dictionary<string, object> data)
    {
        if (data == null) return "Unverified   /   Check the local Python and agent pins.";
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
