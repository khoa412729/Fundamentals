// Drive the real dialog event handlers without activating any window or input.
using System;
using System.Diagnostics;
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
            using (dialog = (Form)Activator.CreateInstance(assembly.GetType("Dashboard+ReportDialog", true)))
            {
                var handle = dialog.Handle;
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
                    if (!Field("stop").Enabled || !Field("output").Text.Contains("\"completed\":2"))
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
                Console.WriteLine("PASS detached job discovery, progress, stop request, terminal receipt fixture");
            }
        }
        finally { Directory.Delete(parent,true); }
    }
}
