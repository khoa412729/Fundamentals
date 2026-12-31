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
        string dir = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), "Report UI " + Guid.NewGuid())).FullName;
        try
        {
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
                Console.WriteLine("PASS hidden report dialog handlers, pin, stop marker, resume, inspect, repeat");
            }
        }
        finally { Directory.Delete(dir,true); }
    }
}
