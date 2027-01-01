using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using Map = System.Collections.Generic.Dictionary<string, object>;

static class Browser
{
    internal static Process Start(bool dedicated = false, bool bound = false)
    {
        string node = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
                                   @"nodejs\node.exe");
        if (!File.Exists(node)) return null;
        string code;
        using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("Browser.js"))
        using (var reader = new StreamReader(stream)) code = reader.ReadToEnd();
        using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("Sensitive.cjs"))
        using (var reader = new StreamReader(stream)) code += "\n" + reader.ReadToEnd();
        // Only the embedded program goes on the command line. All requests stay on stdin.
        var start = new ProcessStartInfo(node, "-e \"" + code.Replace("\"", "\\\"") + "\"") {
            UseShellExecute = false, CreateNoWindow = true, RedirectStandardInput = true,
            RedirectStandardOutput = true, WorkingDirectory = Path.GetDirectoryName(node)
        };
        if (dedicated) start.Arguments += " -- desktop-worker";
        if (bound) start.Arguments += " -- bound-task";
        WorkerEnvironment.Apply(start);
        return Process.Start(start);
    }

    // A separate desktop job runs one trusted, pinned array in one profile.
    // Recheck ownership and cooperative stop between steps, retain no DOM data.
    internal static Map DesktopBatch(string source, string hash, string desktop, string prefix, string dir, string parent)
    {
        var row = new Map { {"status", "RECONCILE"}, {"completed", 0} };
        var watch = Stopwatch.StartNew();
        try
        {
            if (desktop == null || !Desktop.Current(desktop)) throw new InvalidOperationException();
            if (parent != null) row["parentJob"] = parent;
            byte[] bytes = File.ReadAllBytes(source);
            using (var stream = new MemoryStream(bytes))
                if (Zenny.Hash(stream) != hash) { row["status"] = "STALE"; return row; }
            var encoding = new UTF8Encoding(false, true);
            var serializer = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
            var steps = serializer.DeserializeObject(encoding.GetString(bytes).TrimStart('\uFEFF')) as System.Collections.IList;
            if (steps == null || steps.Count == 0) throw new InvalidDataException();
            foreach (object item in steps)
                if (!(item is Map) || !((Map)item).ContainsKey("op")) throw new InvalidDataException();
            if (parent != null)
            {
                // Derive a fresh observation from the pinned original plan.
                // Never send the original action or arbitrary extra steps.
                var prior = Bundle.Status(dir, parent, false);
                if (!"RECONCILE".Equals(prior["status"]) || !prior.ContainsKey("planHash") ||
                    !hash.Equals(prior["planHash"]) || (int)prior["steps"] != steps.Count)
                    throw new InvalidDataException();
                int index = (int)prior["completed"];
                var action = (Map)steps[index];
                if (!"click".Equals(action["op"])) throw new InvalidDataException();
                object rawWitness;
                if (!action.TryGetValue("witness", out rawWitness) || !(rawWitness is Map))
                    throw new InvalidDataException();
                var witness = (Map)rawWitness;
                string url = (string)witness["url"], selector = (string)witness["verify"], expected = (string)witness["equals"];
                var uri = new Uri(url, UriKind.Absolute);
                if ((uri.Scheme != "https" && uri.Scheme != "http") ||
                    String.IsNullOrEmpty(selector) || String.IsNullOrEmpty(expected)) throw new InvalidDataException();
                steps = new object[] { new { op = "open", url }, new { op = "check", verify = selector, equals = expected, detectDuplicates = true } };
                row["checkedStep"] = index + 1;
            }
            else
            {
                row["planHash"] = hash;
                foreach (Map item in steps) item.Remove("witness");
            }
            row["steps"] = steps.Count;
            using (var child = Start(true))
            {
                if (child == null) { row["status"] = "NODE_UNAVAILABLE"; return row; }
                string status = "RECONCILE";
                try
                {
                    var pipe = child.StandardInput.BaseStream;
                    byte[] hello = encoding.GetBytes("witness\n");
                    pipe.Write(hello, 0, hello.Length);
                    pipe.Flush();
                    int pid = Int32.Parse(child.StandardOutput.ReadLine());
                    int completed = 0;
                    foreach (var step in steps)
                    {
                        row["edgeThreads"] = Desktop.Witness(pid, desktop);
                        // Publish only a verified prefix. After a crash the next step
                        // might already have taken effect. Never replay automatically.
                        Bundle.Progress(prefix, completed, steps.Count, parent == null ? hash : null,
                            parent, parent == null ? 0 : (int)row["checkedStep"]);
                        if (File.Exists(prefix + ".stop")) { status = "STOPPED"; break; }
                        byte[] data = encoding.GetBytes(Zenny.Json(new object[] { step }) + "\n");
                        pipe.Write(data, 0, data.Length);
                        pipe.Flush();
                        var reply = serializer.Deserialize<Map>(child.StandardOutput.ReadLine());
                        status = (string)reply["status"];
                        if (status != "VERIFIED") break;
                        row["completed"] = ++completed;
                    }
                    row["edgeThreads"] = Desktop.Witness(pid, desktop);
                }
                finally
                {
                    child.StandardInput.Close();
                    child.WaitForExit();
                }
                if (child.ExitCode == 0) row["status"] = status;
            }
        }
        catch (Exception e) { row["error"] = e.GetType().Name; }
        finally
        {
            row["ms"] = watch.ElapsedMilliseconds;
            if (parent != null)
                row["effect"] = "VERIFIED".Equals(row["status"]) ? "MATCH" :
                    "DUPLICATE_WITNESS".Equals(row["status"]) ? "AMBIGUOUS" : "UNCONFIRMED";
        }
        return row;
    }

    public static int Run()
    {
        using (var child = Start())
        using (var output = Console.OpenStandardOutput())
        {
            if (child == null)
            {
                using (var writer = new StreamWriter(output, new UTF8Encoding(false)))
                    writer.WriteLine("{\"status\":\"NODE_UNAVAILABLE\"}");
                return 1;
            }
            var pump = new Thread(delegate() {
                try
                {
                    using (var input = Console.OpenStandardInput())
                    using (var pipe = child.StandardInput.BaseStream)
                    {
                        var buffer = new byte[8192];
                        int n;
                        while ((n = input.Read(buffer, 0, buffer.Length)) > 0)
                        {
                            pipe.Write(buffer, 0, n);
                            pipe.Flush();
                        }
                    }
                }
                catch (IOException) {}
                catch (InvalidOperationException) {}
            });
            pump.IsBackground = true;
            pump.Start();
            try { child.StandardOutput.BaseStream.CopyTo(output); }
            catch (IOException) { return 1; }
            child.WaitForExit();
            return child.ExitCode;
        }
    }
}
