using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

[assembly: AssemblyTitle("Zenny Harness")]
[assembly: AssemblyVersion("0.4.0.0")]

static class Zenny
{
    internal static string Json(object o) { return new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Serialize(o); }
    static string Hash(Stream s)
    {
        s.Position = 0;
        using (var h = SHA256.Create())
            return BitConverter.ToString(h.ComputeHash(s)).Replace("-", "").ToLowerInvariant();
    }

    internal static object Copy(string source, string target)
    {
        string dest = Path.GetFullPath(target);
        using (var input = File.Open(source, FileMode.Open, FileAccess.Read, FileShare.Read))
        {
            string digest = Hash(input);
            bool created = false;
            if (!File.Exists(dest))
            {
                string temp = Path.Combine(Path.GetDirectoryName(dest), ".zh-" + Guid.NewGuid().ToString("N"));
                bool ours = false;
                try
                {
                    using (var output = new FileStream(temp, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None))
                    {
                        ours = true;
                        input.Position = 0;
                        input.CopyTo(output);
                        output.Flush(true);
                        if (Hash(output) != digest) throw new IOException("Staging mismatch");
                    }
                    try { File.Move(temp, dest); created = true; }
                    catch (IOException) { if (!File.Exists(dest)) throw; }
                }
                finally { if (ours && !created) File.Delete(temp); }
            }
            using (var check = File.OpenRead(dest))
            {
                if (check.Length != input.Length || Hash(check) != digest)
                    throw new IOException("Destination differs");
                return new { status = created ? "COPIED" : "ALREADY_MATCHES", bytes = input.Length, sha256 = digest };
            }
        }
    }

    internal static Dictionary<string, object> Agent(bool receipts)
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string agent = Path.GetFullPath(Path.Combine(root, @"..\ZennyUniversalAgent\agent.py"));
        string config = Path.Combine(root, "python.path");
        if (!File.Exists(agent) || !File.Exists(config)) return null;
        var py = File.ReadAllText(config).Trim();
        if (!Path.IsPathRooted(py) || !File.Exists(py)) return null;
        var jobs = Path.Combine(Path.GetDirectoryName(agent), "jobs");
        var copies = Path.GetFullPath(Path.Combine(root, @"..\..\Sandbox\zenny-universal-runtime-candidate-v28\jobs"));
        var arguments = receipts ? "\"" + jobs + "\" --copy-jobs \"" + copies + "\"" : "\"" + agent + "\"";
        var start = new ProcessStartInfo(py, "-I -B - " + arguments) {
            UseShellExecute = false, CreateNoWindow = true, RedirectStandardInput = true,
            RedirectStandardOutput = true, WorkingDirectory = root
        };
        using (var p = Process.Start(start))
        using (var script = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream(receipts ? "receipts.py" : "status.py")))
        {
            p.StandardInput.Write(script.ReadToEnd());
            p.StandardInput.Close();
            string data = p.StandardOutput.ReadToEnd();
            p.WaitForExit();
            if (p.ExitCode != 0) return null;
            return new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(data);
        }
    }

    internal static Dictionary<string, object> Probe(bool receipts = false)
    {
        try { return Agent(receipts); } catch (Exception) { return null; }
    }

    internal const string Version = "0.4.0";
    internal static object Status()
    {
        return new { version = Version, processors = Environment.ProcessorCount,
                     nativeCopy = true, agent = Probe() };
    }

    static void Print(object data)
    {
        using (var output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)))
            output.WriteLine(Json(data));
    }

    [STAThread]
    static int Main(string[] args)
    {
        try
        {
            if (args.Length == 1 && args[0] == "mcp") return Mcp.Run();
            if (args.Length == 1 && args[0] == "browser") return Browser.Run();
            if (args.Length > 0 && args[0] == "uia") return Feedback.Run(args);
            if (args.Length > 0 && args[0] == "watch") return Realtime.Run(args);
            if (args.Length == 0 || (args.Length == 1 && args[0] == "tray"))
            {
                Application.EnableVisualStyles();
                using (var form = new Dashboard())
                {
                    if (args.Length == 0) Application.Run(form);
                    else { form.StartTray(); Application.Run(); }
                }
            }
            else if (args.Length == 1 && args[0] == "status")
                Print(Status());
            else if (args.Length == 1 && args[0] == "receipts")
            {
                var data = Probe(true);
                if (data == null) { Print(new { status = "UNAVAILABLE" }); return 1; }
                Print(data);
            }
            else if (args.Length == 3 && args[0] == "copy")
                Print(Copy(args[1], args[2]));
            else if (args.Length == 1 && args[0] == "ui-test")
            {
                Application.EnableVisualStyles();
                using (var form = new Dashboard())
                using (var bmp = new Bitmap(form.Width, form.Height))
                {
                    form.DrawToBitmap(bmp, form.ClientRectangle);
                    Print(new { status = "RENDERED", controls = form.Controls.Count });
                }
            }
            else { Print(new { usage = "mcp | browser | uia HWND PID | watch HWND PID INTERVAL_MS [png|tiles] | status | receipts | copy SOURCE DEST | tray | ui-test" }); return 2; }
            return 0;
        }
        catch (Exception e) { Print(new { status = "FAILED", error = e.GetType().Name, code = e.HResult }); return 1; }
    }
}
