// Drive the real dialog event handlers without activating any window or input.
using System;
using System.Diagnostics;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using System.Windows.Forms;

class ReportDialogTest
{
    static Form dialog;
    static Control Field(string name)
    {
        return (Control)dialog.GetType().GetField(name, BindingFlags.Instance | BindingFlags.NonPublic).GetValue(dialog);
    }
    static void Call(string method, string value)
    {
        dialog.GetType().GetMethod(method, BindingFlags.Instance | BindingFlags.NonPublic)
            .Invoke(dialog, new object[] { value });
    }
    static void Click(string button)
    {
        typeof(Button).GetMethod("OnClick", BindingFlags.Instance | BindingFlags.NonPublic)
            .Invoke(Field(button), new object[] { EventArgs.Empty });
    }
    static void WaitFor(string status)
    {
        var clock = Stopwatch.StartNew();
        while (!Field("source").Enabled && clock.ElapsedMilliseconds < 60000)
        {
            Application.DoEvents();
            Thread.Sleep(20);
        }
        if (!Field("source").Enabled || !Field("output").Text.Contains(status))
            throw new Exception("Missing " + status + " in " + Field("output").Text);
    }
    static void CheckLayout()
    {
        dialog.PerformLayout();
        if (dialog.Visible) throw new Exception("Expected hidden form");
        foreach (Control a in dialog.Controls)
        {
            if (a.Left < 0 || a.Top < 0 || a.Right > dialog.DisplayRectangle.Width || a.Bottom > dialog.DisplayRectangle.Height)
                throw new Exception("Clipped " + a.Text);
            if ((a is TextBox || a is ComboBox) && String.IsNullOrEmpty(a.AccessibleName))
                throw new Exception("Missing accessible name");
            foreach (Control b in dialog.Controls)
                if (a != b && a.Left < b.Right && a.Right > b.Left && a.Top < b.Bottom && a.Bottom > b.Top)
                    throw new Exception("Overlap " + a.Text + " and " + b.Text);
        }
    }

    static void WaitForPlan(string text)
    {
        var clock = Stopwatch.StartNew();
        while (!Field("inspect").Enabled && clock.ElapsedMilliseconds < 30000)
        {
            Application.DoEvents();
            Thread.Sleep(20);
        }
        if (!Field("inspect").Enabled || !Field("result").Text.Contains(text))
            throw new Exception("Missing " + text + " in " + Field("result").Text);
    }

    static void CheckDashboard(Assembly assembly, string parent)
    {
        using (dialog = (Form)Activator.CreateInstance(assembly.GetType("Dashboard", true)))
        {
            var handle = dialog.Handle;
            CheckLayout();
            int start = Field("result").Height;
            dialog.Width += 196;
            dialog.Height += 110;
            CheckLayout();
            if (Field("result").Height <= start) throw new Exception("Result did not grow");
            var type = dialog.GetType();
            var sample = type.GetMethod("SampleResources", BindingFlags.Instance | BindingFlags.NonPublic);
            sample.Invoke(dialog, null);
            Thread.Sleep(30);
            sample.Invoke(dialog, null);
            if (!Field("resources").Text.Contains("Working set") || Field("resources").Text.Contains("sampling"))
                throw new Exception("Resource sample missing");
            var summary = type.GetMethod("AgentSummary", BindingFlags.Static | BindingFlags.NonPublic);
            var data = new Dictionary<string, object> {
                { "parent_verified", true }, { "pins", 25 }, { "child_query_verified", false },
                { "worker", "LIVE_READY_REPORTED" }
            };
            string health = (string)summary.Invoke(null, new object[] { data });
            if (!health.Contains("25 verified") || health.Contains("ready")) throw new Exception("Unverified worker");
            data["child_query_verified"] = true;
            data["worker"] = "OFFLINE";
            data["stopped_reported"] = true;
            if (!((string)summary.Invoke(null, new object[] { data })).Contains("stopped"))
                throw new Exception("Missing stopped state");

            string plan = Path.Combine(parent, "copy plan.json");
            string source = Path.Combine(parent, "source.txt");
            string target = Path.Combine(parent, "target.txt");
            File.WriteAllText(source, "Sample");
            string hash;
            using (var sha = SHA256.Create())
                hash = BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(source))).Replace("-", "").ToLowerInvariant();
            string entry = "[{\"source\":\"" + source.Replace("\\", "\\\\") + "\",\"target\":\"" +
                target.Replace("\\", "\\\\") + "\",\"sha256\":\"" + hash + "\"}]";
            File.WriteAllText(plan, "[]");
            Call("InspectPlan", plan);
            WaitForPlan("No plan result");
            if (Field("runPlan").Enabled) throw new Exception("Invalid plan enabled run");
            File.WriteAllText(plan, entry);
            Call("InspectPlan", plan);
            WaitForPlan("0/1 verified");
            if (!Field("runPlan").Enabled) throw new Exception("Missing file blocked copy");
            File.WriteAllText(plan + ".stop", "Zenny Harness dashboard stop");
            File.AppendAllText(plan, " ");
            Click("runPlan");
            WaitForPlan("Plan changed");
            if (Field("runPlan").Enabled || !File.Exists(plan + ".stop") || File.Exists(target))
                throw new Exception("Changed plan had side effects");
            Call("InspectPlan", plan);
            WaitForPlan("0/1 verified");
            Click("runPlan");
            WaitForPlan("1/1 verified");
            if (File.Exists(plan + ".stop") || File.ReadAllText(target) != "Sample")
                throw new Exception("Missing verified copy");
            var history = (ComboBox)Field("activity");
            if (history.Items.Count != 5 || !history.Enabled) throw new Exception("Missing activity history");
            history.SelectedIndex = 2;
            if (!Field("result").Text.Contains("Plan changed")) throw new Exception("Recall failed");
            Field("search").Text = "changed";
            if (!history.Enabled || history.Items.Count != 1 || !Field("result").Text.Contains("Plan changed"))
                throw new Exception("Activity search");
            Field("search").Text = "no such task";
            if (history.Enabled || !Field("search").Enabled || !Field("result").Text.Contains("No matching"))
                throw new Exception("Empty search");
            Field("search").Text = "";
            if (history.Items.Count != 5 || !history.Enabled || !Field("result").Text.Contains("1/1 verified"))
                throw new Exception("Clear activity search");
            Console.WriteLine("PASS hidden dashboard layout, resize, resource sampling, worker status, activity and copy plan binding");
        }
    }

    [STAThread]
    static void Main(string[] args)
    {
        Application.EnableVisualStyles();
        // Keep awaits and WinForms timers on the pumped STA across hidden form disposal.
        SynchronizationContext.SetSynchronizationContext(new WindowsFormsSynchronizationContext());
        string parent = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), "Report UI " + Guid.NewGuid())).FullName;
        try
        {
            string dir = Directory.CreateDirectory(Path.Combine(parent, "PDF job")).FullName;
            var assembly = Assembly.LoadFrom(args[0]);
            CheckDashboard(assembly, parent);
            using (dialog = (Form)Activator.CreateInstance(assembly.GetType("Dashboard+ReportDialog", true)))
            {
                var handle = dialog.Handle;
                CheckLayout();
                string src = Path.Combine(dir, "input.txt");
                File.WriteAllText(src, "Report from UI");
                Field("path").Text = src;
                Field("destination").Text = dir;
                using (var sha = SHA256.Create())
                    Field("pin").Text = BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(src))).Replace("-", "").ToLowerInvariant();
                dialog.GetType().GetMethod("Idle", BindingFlags.Instance | BindingFlags.NonPublic)
                    .Invoke(dialog, new object[] { true });
                if (!Field("run").Enabled) throw new Exception("Run unavailable");
                Click("stop");
                string marker = Path.Combine(dir,"stop");
                if (!File.Exists(marker)) throw new Exception("Stop missing");
                File.AppendAllText(src,"changed");
                Click("run");
                WaitFor("Source changed");
                if (!File.Exists(marker)) throw new Exception("Stale resume removed stop");
                File.WriteAllText(src,"Report from UI");
                Click("run");
                WaitFor("PUBLISHED");
                if (File.Exists(marker) || !File.Exists(Path.Combine(dir,"report.pdf"))) throw new Exception();
                Click("check");
                WaitFor("MATCH");
                Click("run");
                WaitFor("MATCH");
                string digest = Field("pin").Text;
                string office = Directory.CreateDirectory(Path.Combine(parent, "Office job")).FullName;
                File.WriteAllText(Path.Combine(office, "intent.txt"), "v1 office " + digest);
                string bad = Directory.CreateDirectory(Path.Combine(parent, "Bad")).FullName;
                File.WriteAllText(Path.Combine(bad, "intent.txt"), "v1 pdf invalid");
                string nested = Directory.CreateDirectory(Path.Combine(bad, "Nested")).FullName;
                File.WriteAllText(Path.Combine(nested, "intent.txt"), "v1 both " + digest);
                Call("LoadJobs", parent);
                WaitFor("2 readable jobs");
                var history = (ComboBox)Field("history");
                if (history.Items.Count != 2) throw new Exception("History scope");
                int pdfIndex = history.Items[0].ToString().Contains("PDF job") ? 0 : 1;
                history.SelectedIndex = 1 - pdfIndex;
                if (Field("destination").Text != office || ((ComboBox)Field("format")).SelectedIndex != 2 ||
                    !Field("output").Text.Contains("Unverified   0/3")) throw new Exception("Office history");
                if (Field("separate").Enabled) throw new Exception("Office desktop unsupported");
                history.SelectedIndex = pdfIndex;
                if (Field("destination").Text != dir || Field("run").Enabled || Field("pin").Text != digest ||
                    !Field("output").Text.Contains("Unverified   1/1")) throw new Exception("PDF history");
                File.AppendAllText(src, "changed");
                Call("BindSource", src);
                WaitFor("Source changed");
                if (Field("run").Enabled || Field("pin").Text != digest) throw new Exception("Pin mismatch");
                File.WriteAllText(src, "Report from UI");
                Call("BindSource", src);
                WaitFor("Unverified");
                if (!Field("check").Enabled) throw new Exception("Inspect unavailable");
                Click("check");
                WaitFor("MATCH");
                if (!Field("separate").Enabled) throw new Exception("Desktop PDF unavailable");
                ((CheckBox)Field("separate")).Checked = true;
                File.AppendAllText(src, "changed");
                Click("run");
                WaitFor("Source changed");
                File.WriteAllText(src, "Report from UI");
                string isolated = Directory.CreateDirectory(Path.Combine(parent, "Separate PDF")).FullName;
                Field("destination").Text = isolated;
                Click("run");
                WaitFor("PUBLISHED");
                if (!Field("output").Text.Contains("Zenny-") || !Field("output").Text.Contains("edgeThreads") ||
                    !File.Exists(Path.Combine(isolated, "report.pdf"))) throw new Exception("Desktop evidence");
                Click("check");
                WaitFor("MATCH");
                Console.WriteLine("PASS separate desktop PDF, stale input and current readback");
                Console.WriteLine("PASS history scope, metadata, source digest binding and inspection");
                Console.WriteLine("PASS hidden report dialog handlers, pin, stop marker, resume, inspect, repeat");
            }
            using (dialog = (Form)Activator.CreateInstance(assembly.GetType("Dashboard+DetachedDialog", true)))
            {
                var handle = dialog.Handle;
                CheckLayout();
                string id = Guid.NewGuid().ToString("N");
                string prefix = Path.Combine(parent, "zh-" + id);
                File.WriteAllText(prefix + ".progress", "{\"completed\":2,\"steps\":4}");
                File.WriteAllText(Path.Combine(parent, "zh-invalid.json"), "{}");
                using (var active = new FileStream(prefix + ".run", FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    Call("Discover", parent);
                    WaitFor("1 job found");
                    var jobs = (ComboBox)Field("jobs");
                    if (jobs.Items.Count != 1 || (string)jobs.Items[0] != id) throw new Exception("Job scope");
                    jobs.SelectedIndex = 0;
                    WaitFor("RUNNING");
                    if (!Field("stop").Enabled || !Field("output").Text.Contains("2 of 4 steps") ||
                        !Field("output").Text.Contains("\"completed\":2"))
                        throw new Exception("Expected active browser progress");
                    Click("stop");
                    WaitFor("STOP_REQUESTED");
                    if (File.ReadAllText(prefix + ".stop") != id || Field("stop").Enabled)
                        throw new Exception("Cooperative cancellation");
                }
                File.WriteAllText(prefix + ".json", "{\"status\":\"STOPPED\",\"completed\":2,\"steps\":4}");
                Click("reload");
                WaitFor("STOPPED");
                if (Field("stop").Enabled || Field("readback").Enabled) throw new Exception("Terminal job");
                string plan = Path.Combine(parent, "original.json");
                const string original = @"[{""op"":""click""}]"; // No witness: fail before opening Edge.
                File.WriteAllText(plan, original);
                string hash;
                using (var sha = SHA256.Create())
                    hash = BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(plan))).Replace("-", "").ToLowerInvariant();
                string receipt = @"{""status"":""RECONCILE"",""completed"":0,""steps"":1,""planHash"":""" + hash + @"""}";
                File.WriteAllText(prefix + ".json", receipt);
                Click("reload");
                WaitFor("RECONCILE");
                if (!Field("readback").Enabled) throw new Exception("Missing readback");
                File.AppendAllText(plan, " ");
                Call("CheckReceipt", plan);
                WaitFor("Source changed");
                var list = (ComboBox)Field("jobs");
                if (list.Items.Count != 1 || !Field("readback").Enabled) throw new Exception("Stale launch");
                File.WriteAllText(plan, original);
                Call("CheckReceipt", plan);
                var clock = Stopwatch.StartNew();
                while (!Field("output").Text.Contains("UNCONFIRMED") && clock.ElapsedMilliseconds < 15000)
                {
                    Application.DoEvents();
                    Thread.Sleep(20);
                }
                WaitFor("UNCONFIRMED");
                if (list.Items.Count != 2 || (string)list.SelectedItem == id || Field("readback").Enabled ||
                    !Field("output").Text.Contains(id) || File.ReadAllText(prefix + ".json") != receipt)
                    throw new Exception("Child readback or parent preservation");
                Console.WriteLine("PASS pinned readback, stale plan, missing witness, child tracking and parent preservation");
                string older = Guid.NewGuid().ToString("N");
                string olderFile = Path.Combine(parent, "zh-" + older + ".json");
                File.WriteAllText(olderFile, "{\"status\":\"STOPPED\"}");
                File.SetLastWriteTimeUtc(olderFile, DateTime.UtcNow.AddDays(-1));
                string selected = list.SelectedItem as string;
                Click("reload");
                WaitFor("UNCONFIRMED");
                if (list.Items.Count != 3 || (string)list.Items[2] != older || (string)list.SelectedItem != selected)
                    throw new Exception("Expected most recent jobs first and existing selection");
                Console.WriteLine("PASS detached job discovery, recency, progress, stop request, terminal receipt fixture");
            }
        }
        finally { Directory.Delete(parent,true); }
    }
}
