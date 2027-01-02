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
[assembly: AssemblyVersion("1.5.0.0")]

static class Zenny
{
    internal static string Json(object o) { return new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Serialize(o); }
    internal static string Hash(Stream s)
    {
        s.Position = 0;
        using (var h = SHA256.Create())
            return BitConverter.ToString(h.ComputeHash(s)).Replace("-", "").ToLowerInvariant();
    }

    internal static object Copy(string source, string target, string expected = null, BoundTask.LocalFiles guard = null)
    {
        string dest = Path.GetFullPath(target);
        using (var input = File.Open(source, FileMode.Open, FileAccess.Read, FileShare.Read))
        {
            string digest = Hash(input);
            if (expected != null && !String.Equals(expected, digest, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Source changed");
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
            if (guard != null) guard.Bind(dest, false);
            using (var check = File.OpenRead(dest))
            {
                if (check.Length != input.Length || Hash(check) != digest)
                    throw new IOException("Destination differs");
                return new { status = created ? "COPIED" : "ALREADY_MATCHES", bytes = input.Length, sha256 = digest };
            }
        }
    }

    public sealed class Entry
    {
        public string source { get; set; }
        public string target { get; set; }
        public string sha256 { get; set; }
    }

    // The manifest pins intent. Reconcile against files even after a lost stdout pipe.
    static int CopyPlan(string path, int workers, bool inspect)
    {
        var entries = new JavaScriptSerializer().Deserialize<Entry[]>(File.ReadAllText(path));
        var targets = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        if (entries.Length == 0 || workers < 1) throw new ArgumentException();
        foreach (var item in entries)
        {
            if (Path.GetFullPath(item.source) != item.source || Path.GetFullPath(item.target) != item.target ||
                !targets.Add(item.target) || !System.Text.RegularExpressions.Regex.IsMatch(item.sha256, @"\A[0-9a-fA-F]{64}\z"))
                throw new ArgumentException();
        }
        foreach (var item in entries)
            if (targets.Contains(item.source)) throw new ArgumentException();

        var results = new object[entries.Length];
        int verified = 0;
        Parallel.For(0, entries.Length, new ParallelOptions { MaxDegreeOfParallelism = workers }, i =>
        {
            var item = entries[i];
            try
            {
                if (inspect)
                {
                    bool match;
                    using (var stream = File.OpenRead(item.target))
                        match = String.Equals(Hash(stream), item.sha256,
                            StringComparison.OrdinalIgnoreCase);
                    results[i] = new { status = match ? "MATCH" : "CONFLICT" };
                    if (!match) return;
                }
                else
                {
                    if (File.Exists(path + ".stop")) { results[i] = new { status = "STOPPED" }; return; }
                    results[i] = Copy(item.source, item.target, item.sha256);
                }
                System.Threading.Interlocked.Increment(ref verified);
            }
            catch (Exception e) { results[i] = new { status = "FAILED", error = e.GetType().Name, code = e.HResult }; }
        });
        Print(new { verified, results });
        return verified == entries.Length ? 0 : 1;
    }

    [ThreadStatic] static string stage;
    static string Document(string name)
    {
        using (var reader = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream(name),
                                              new UTF8Encoding(false, true)))
            return reader.ReadToEnd();
    }

    static Dictionary<string, object> Agent(bool receipts, bool migrate = false)
    {
        stage = "BINDING";
        var assembly = Assembly.GetExecutingAssembly();
        var pins = Device.Pins();
        if (pins == null || (pins.Length != 3 && pins.Length != 5 && pins.Length != 6)) return null;
        if (pins.Length >= 5 && !receipts)
        {
            stage = "DEVICE";
            var clock = Stopwatch.StartNew();
            var result = Device.Invoke(new [] { "child", "status" }, true);
            stage = "RESULT";
            result["elapsed_ms"] = (int)clock.ElapsedMilliseconds;
            return result;
        }
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string agent = Path.GetFullPath(Path.Combine(root, @"..\ZennyUniversalAgent\agent.py"));
        // Pin names and bytes and hold the checked components through exit.
        using (var guard = new BoundTask.LocalFiles())
        {
            string config = Path.Combine(root, "python.path");
            stage = "CONFIG";
            guard.Bind(config, false);
            string py = File.ReadAllText(config).Trim();
            using (var bytes = new MemoryStream(Encoding.UTF8.GetBytes(py)))
                if (Hash(bytes) != pins[0]) return null;
            stage = "INTERPRETER";
            guard.Bind(py, false);
            using (var executable = File.OpenRead(py))
                if (Hash(executable) != pins[1]) return null;
            if (!receipts)
            {
                stage = "AGENT";
                guard.Bind(agent, false);
                using (var scriptFile = File.OpenRead(agent))
                    if (Hash(scriptFile) != pins[2]) return null;
            }
            var jobs = Path.Combine(Path.GetDirectoryName(agent), "jobs");
            var copies = Path.GetFullPath(Path.Combine(root, @"..\..\Sandbox\zenny-universal-runtime-candidate-v28\jobs"));
            var arguments = receipts ? "\"" + jobs + "\" --copy-jobs \"" + copies + "\"" : "\"" + agent + "\"";
            if (receipts && pins.Length == 6)
            {
                // The dedicated package only opens the old store on explicit import.
                var archive = Path.GetFullPath(Path.Combine(root, @"..\ZennyHarness.History"));
                arguments = migrate ? arguments + " --snapshot \"" + archive + "\"" :
                    "\"" + archive + "\" --history";
            }
            else if (migrate) throw new InvalidOperationException();
            var start = new ProcessStartInfo(py, "-I -B -S - " + arguments) {
                UseShellExecute = false, CreateNoWindow = true, RedirectStandardInput = true,
                RedirectStandardOutput = true, RedirectStandardError = true, WorkingDirectory = root
            };
            WorkerEnvironment.Apply(start);
            stage = "START";
            using (var p = Process.Start(start))
            using (var script = new StreamReader(assembly.GetManifestResourceStream(receipts ? "receipts.py" : "status.py")))
            {
                var output = p.StandardOutput.ReadToEndAsync();
                p.StandardError.BaseStream.CopyToAsync(Stream.Null);
                p.StandardInput.Write(script.ReadToEnd());
                p.StandardInput.Close();
                stage = "WAIT";
                if (!p.WaitForExit(30000))
                {
                    try { p.Kill(); } catch (InvalidOperationException) { }
                    return null;
                }
                stage = "RESULT";
                if (p.ExitCode != 0 || !output.Wait(1000)) return null;
                return new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(output.Result);
            }
        }
    }

    internal static Dictionary<string, object> Probe(bool receipts = false)
    {
        try { return Agent(receipts); } catch (Exception) { return null; }
    }

    internal const string Version = "1.5.0";
    internal static object Status(bool diagnostic = true)
    {
        return new { version = Version, processors = Environment.ProcessorCount,
                     nativeCopy = true, agent = diagnostic ? Probe() : null, diagnosticStage = diagnostic ? stage : null };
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
            if (args.Length == 3 && args[0] == "mcp-scoped")
                return Mcp.RunScoped(args[1], args[2]);
            if (args.Length == 1 && args[0] == "skill-context")
            {
                Print(new {status = "VERIFIED", version = Version, skill = new {
                    name = "zenny", role = "advisory", command = "skill-context", available = true,
                    instructions = Document("interaction-guide.md"), references = new {
                        interaction = Document("interaction.md"), app_cards = Document("app-cards.md")
                    }
                }});
                return 0;
            }
            if (args.Length == 1 && args[0] == "import-history")
            {
                var imported = Agent(true, true);
                if (imported == null) { Print(new {status = "UNAVAILABLE"}); return 1; }
                Print(imported);
                return 0;
            }
            if (args.Length >= 2 && args[0] == "art")
            {
                if (args.Length==7 && args[1]=="material")
                {
                    var receipt=MaterialMaker.Export(args[2],args[3],args[4],args[5],args[6]);
                    Print(receipt);
                    return "VERIFIED".Equals(receipt["status"]) ? 0 : 1;
                }
                if (args[1]=="child" && args.Length==5)
                    Print(Art.ChildStudio(args[2],args[3],args[4]));
                else if (args[1]=="study" && (args.Length==3 || args.Length==4))
                    Print(Art.Study(args[2],args.Length==4 ? args[3] : null));
                else if (args[1]=="produce" && args.Length==4) Print(Art.Produce(args[2],args[3]));
                else if (args[1]=="reuse" && args.Length==3) Print(Art.Reuse(args[2]));
                else if (args[1]=="layers" && args.Length==7) Print(Art.Edit(args[2],"layers",args[3],args[4],args[5],args[6]));
                else if (args[1]=="edit" && args.Length==5) Print(Art.Edit(args[2],"edit","","",args[3],args[4]));
                else if (args[1]=="layers" && args.Length==5)
                    Print(Art.Edit(args[2],"layers",args[3],args[4]));
                else if (args[1]=="edit" && (args.Length==2 || args.Length==3)) Print(Art.Edit(args.Length==2?null:args[2],"edit"));
                else if (args[1]=="soundtrack" && (args.Length==3 || args.Length==5))
                    Print(Art.Edit(args[2],"soundtrack",args.Length==5 ? Art.EditFile(args[3],args[4]) : ""));
                else if (args[1]=="assets" && (args.Length==5 || args.Length==6))
                    Print(Art.Assets(args[2],args[3],args[4],args.Length==6 ? args[5] : ""));
                else if (args.Length==3 && args[1]=="guide") Print(Art.Guide(args[2]));
                else if (args.Length==5 && args[1]=="note") Print(Art.Note(args[2],args[3],args[4]));
                else if (args.Length==4 && args[1]=="related") Print(Art.Related(args[2],args[3]));
                else if (args.Length==3 && args[1]=="related") Print(Art.Related(args[2]));
                else if (args.Length==3 && args[1]=="recall") Print(Art.Recall(args[2]));
                else if (args.Length==6 && args[1]=="plate")
                    Print(new {job=Art.Plan(args[2],args[3],null,0,null,args[4],args[5])});
                else if (args.Length==6 && (args[1]=="paint-probe" || args[1]=="paint-worker")) Print(ArtPaint.Probe(args));
                else if ((args.Length==7 && args[1]=="detail") || (args.Length==8 && args[1]=="compare"))
                    Print(ArtReview.Review(args));
                else if (args.Length==3 && args[1]=="sheet") Print(ArtReview.Sheet(args[2]));
                else if (args[1]=="replay" && args.Length==4)
                    Print(new {job=Art.Replay(args[2],int.Parse(args[3]))});
                else if (args[1]=="plan" && (args.Length==4 || args.Length==5))
                    Print(new {job=Art.Plan(args[2],args[3],args.Length==5 ? args[4] : null)});
                else if (args.Length==3 || (args.Length==2 && (args[1]=="doctor" || args[1]=="capabilities")))
                    Print(Art.Command(args[1],args.Length==3 ? args[2] : null));
                else throw new ArgumentException();
                return 0;
            }
            if (args.Length > 0 && (args[0] == "child" || args[0] == "handoff"))
            {
                var result = Device.Invoke(args);
                Print(result);
                if (args.Length==2 && args[0]=="child" && args[1]=="reliability-status" &&
                    "READY".Equals(result["status"])) return 0;
                switch (result["status"] as string)
                {
                    case "VERIFIED": case "PREPARED": case "IMPORTED": case "ACKNOWLEDGED": return 0;
                    default: return 1;
                }
            }
            if (args.Length == 4 && args[0] == "office-worker" && args[3] == "edit")
            {
                using (var watchdog = Office.EditWatchdog())
                using (var input = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false, true)))
                {
                    var edit = new JavaScriptSerializer().Deserialize<Dictionary<string,string>>(input.ReadToEnd());
                    if (Path.GetExtension(args[2]).Equals(".xlsx", StringComparison.OrdinalIgnoreCase))
                        Print(Excel.Replace(args[1], args[2], int.Parse(edit["row"]), int.Parse(edit["column"]),
                            edit["expected"], edit["desired"]));
                    else if (Path.GetExtension(args[2]).Equals(".pdf", StringComparison.OrdinalIgnoreCase))
                        Print(Word.PdfWorker(args[1], args[2], edit["sha256"]));
                    else Print(Word.Replace(args[1], args[2], edit["expected"], edit["desired"]));
                }
                return 0;
            }
            if (args.Length == 4 && args[0] == "word-pdf")
            {
                Print(Word.Pdf(args[1], args[2], args[3]));
                return 0;
            }
            if (args.Length > 0 && args[0] == "desktop") return Desktop.Run(args);
            if (args.Length > 0 && args[0] == "gpu") return Gpu.Run(args);
            if (args.Length == 4 && args[0] == "office-worker" && (args[3] == "inspect" || args[3] == "write"))
            {
                Print(Office.Worker(args[1], args[2], args[3] == "inspect"));
                return 0;
            }
            if (args.Length == 3 && (args[0] == "word" || args[0] == "inspect-word" ||
                args[0] == "excel" || args[0] == "inspect-excel"))
            {
                string extension = args[0].EndsWith("excel") ? ".xlsx" : ".docx";
                if (!String.Equals(Path.GetExtension(args[2]), extension, StringComparison.OrdinalIgnoreCase))
                    throw new ArgumentException();
                Print(Office.Document(args[1], args[2], args[0].StartsWith("inspect-")));
                return 0;
            }
            if ((args.Length == 6 || (args.Length == 7 && args[6] == "separate")) && args[0] == "bundle-worker")
                return Bundle.Worker(args[1], args[2], args[3], args[4], args[5], args.Length == 7);
            if (args.Length == 3 && (args[0] == "dialog" || args[0] == "dialog-worker"))
            {
                Print(args[0] == "dialog" ? Dialog.Execute(args[1],args[2]) : Dialog.Worker(args[1],args[2]));
                return 0;
            }
            if (args.Length == 5 && args[0] == "desktop-readback")
            {
                Print(Bundle.Start(args[1], args[2], args[3], "readback-" + args[4], true));
                return 0;
            }
            if (args.Length == 4 && (args[0] == "desktop-pdf" || args[0] == "desktop-browser"))
            {
                Print(Bundle.Start(args[1], args[2], args[3], args[0] == "desktop-pdf" ? "pdf" : "browser", true));
                return 0;
            }
            if (args.Length == 5 && args[0] == "bundle-start")
            {
                Print(Bundle.Start(args[1], args[2], args[3], args[4]));
                return 0;
            }
            if (args.Length == 3 && (args[0] == "bundle-status" || args[0] == "bundle-stop"))
            {
                Print(Bundle.Status(args[1], args[2], args[0] == "bundle-stop"));
                return 0;
            }
            if (args.Length == 5 && (args[0] == "bundle" || args[0] == "inspect-bundle"))
            {
                var row = Bundle.Run(args[1], args[2], args[3], args[4], args[0] == "inspect-bundle");
                Print(row);
                return "VERIFIED".Equals(row["status"]) ? 0 : 1;
            }
            if (args.Length == 3 && (args[0] == "copy-plan" || args[0] == "inspect-plan"))
                return CopyPlan(args[1], int.Parse(args[2]), args[0] == "inspect-plan");
            if (args.Length == 5 && args[0] == "mcp-report")
                return Mcp.Run(new Dictionary<string, object> {
                    {"source", args[1]}, {"directory", args[2]}, {"sha256", args[3]}, {"format", args[4]}
                });
            if (args.Length == 3 && args[0] == "mcp-task") return Mcp.RunTask(args[1], args[2]);
            if (args.Length == 1 && args[0] == "mcp") return Mcp.Run();
            if (args.Length == 1 && args[0] == "browser") return Browser.Run();
            if (args.Length > 0 && args[0] == "uia") return Feedback.Run(args);
            if (args.Length > 0 && args[0] == "watch") return Realtime.Run(args);
            if (args.Length == 0 || (args.Length == 1 && args[0] == "tray"))
            {
                Dashboard.EnableHighDpi();
                Application.EnableVisualStyles();
                Workspace.Start(args.Length != 0);
            }
            else if (args.Length == 1 && args[0] == "native-status")
                Print(Status(false));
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
                Dashboard.EnableHighDpi();
                Application.EnableVisualStyles();
                Print(Workspace.RenderCheck());
            }
            else { Print(new { usage = "skill-context | import-history | mcp-scoped PLAN SHA256 | art material FILE SHA256 godot/blender SIZE vulkan/d3d12 | art study NAME [PARENT_JOB]|child prepare/run/inspect/edit JOB INTENT_SHA256|produce RECIPE SHA256|reuse JOB|retry JOB|abort JOB|layers JOB INDEX OPACITY [ORA SHA256]|edit [JOB [ORA SHA256]]|soundtrack JOB [EDITS SHA256]|assets find/list/get/reuse SOURCE KEY [VARIANT]|guide TOPIC|note JOB FILE SHA256|recall QUERY|related JOB|plate PLAN SHA256 PNG SHA256|doctor|plan FILE SHA256 [PARENT_JOB]|sheet JOB|detail JOB X Y W H|compare JOB OTHER X Y W H|replay JOB COUNT|run|status|preview|pause|resume|cancel|export JOB | child OP [PLAN] | handoff prepare/import/verify/ack/send/accept | dialog PATH SHA256 | desktop-readback SOURCE DIRECTORY SHA256 JOB | desktop idle PYTHON_EXE PATH.txt SHA256 | desktop charmap|fonts|font NAME | desktop-browser SOURCE DIRECTORY SHA256 | desktop-pdf SOURCE DIRECTORY SHA256 | gpu HWND PID [CHANGES-or-live [tiles]] | word-pdf SOURCE.docx TARGET.pdf SHA256 | word/inspect-word SOURCE TARGET | excel/inspect-excel SOURCE TARGET | bundle-status/bundle-stop DIRECTORY JOB | bundle-start/bundle/inspect-bundle SOURCE DIRECTORY SHA256 pdf|both|office | mcp | mcp-task PLAN SHA256 | mcp-report SOURCE DIRECTORY SHA256 pdf|both|office | browser | uia HWND PID | watch HWND PID INTERVAL_MS [png|tiles] | native-status | status | receipts | copy SOURCE DEST | copy-plan/inspect-plan MANIFEST WORKERS | tray | ui-test" }); return 2; }
            return 0;
        }
        catch (ArgumentException e)
        {
            if (args.Length>0 && args[0]=="art") Print(new {status="FAILED",error=e.GetType().Name,detail=e.Message});
            else Print(new {status="FAILED",error=e.GetType().Name,code=e.HResult});
            return 1;
        }
        catch (Office.ExcelFailure e) { Print(e.Report()); return 1; }
        catch (Exception e) { Print(new { status = "FAILED", error = e.GetType().Name, code = e.HResult }); return 1; }
    }
}
