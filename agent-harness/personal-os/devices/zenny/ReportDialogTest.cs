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
        }
        finally { Directory.Delete(parent,true); }
    }
}
