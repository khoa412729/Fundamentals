// Compile only with Office.cs. No Office application or COM registration needed.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Threading;
using System.Web.Script.Serialization;

static class Word
{
    internal static object Document(string source, string target, bool inspect)
    {
        if (inspect) return new { status = "VERIFIED", app = "Word", source, target };
        if (File.Exists(source + ".finish")) return new { status = "VERIFIED" };
        File.WriteAllText(target + ".tmp", Process.GetCurrentProcess().Id.ToString());
        File.Move(target + ".tmp", target);
        Thread.Sleep(15000);
        return null;
    }
}

static class Excel
{
    internal static object Document(string source, string target, bool inspect)
    {
        return new { status = inspect ? "VERIFIED" : "FAILED", app = "Excel" };
    }
}

static class TextDocument
{
    internal static object Document(string source, string target)
    {
        return Word.Document(source, target, false);
    }
}

static class Spreadsheet
{
    internal static object Document(string source, string target)
    {
        return Excel.Document(source, target, false);
    }
}

static class OfficeTimeoutTest
{
    static void ExpectSharingViolation(string path, FileAccess access)
    {
        try
        {
            using (File.Open(path, FileMode.Open, access, FileShare.ReadWrite))
                throw new Exception("File no longer protected after parent loss");
        }
        catch (IOException e) { if ((e.HResult & 65535) != 32) throw; }
    }

    static void ParentLoss(string path)
    {
        string intent = path + ".intent", target = path + ".docx";
        File.WriteAllText(path, "original");
        File.WriteAllText(intent, "job");
        string exe = System.Reflection.Assembly.GetExecutingAssembly().Location;
        try
        {
            // A process that never received the start signal cannot write.
            var start = new ProcessStartInfo(exe, "office-worker \"" + path + "\" \"" + target + "\" write") {
                UseShellExecute = false, RedirectStandardInput = true
            };
            start.EnvironmentVariables["ZENNY_BUNDLE_WORKER_TIMEOUT_MS"] = "5000";
            using (var aborted = Process.Start(start))
            {
                aborted.StandardInput.Close();
                if (!aborted.WaitForExit(7000) || aborted.ExitCode != 3 || File.Exists(target))
                    throw new Exception("Missing handoff did not abort safely");
            }
            using (var launcher = Process.Start(new ProcessStartInfo(exe, "launch \"" + path + "\"") {
                UseShellExecute = false
            }))
            {
                var elapsed = Stopwatch.StartNew();
                while (!File.Exists(target) && !launcher.HasExited && elapsed.ElapsedMilliseconds < 8000)
                    Thread.Sleep(10);
                if (!File.Exists(target)) throw new Exception("Fake worker did not start");
                using (var worker = Process.GetProcessById(int.Parse(File.ReadAllText(target))))
                {
                    launcher.Kill();
                    if (!launcher.WaitForExit(3000) || worker.HasExited) throw new Exception("Expected orphan");
                    ExpectSharingViolation(intent, FileAccess.Read);
                    ExpectSharingViolation(path, FileAccess.Write);
                    if (File.ReadAllText(path) != "original") throw new Exception("Shared read failed");
                    // The independent deadline must beat the fake 15-second COM wait.
                    if (!worker.WaitForExit(11000)) throw new Exception("Orphan timeout missed");
                }
            }
            File.WriteAllText(path + ".finish", "retry");
            using (var lease = File.Open(intent, FileMode.Open, FileAccess.Read, FileShare.None))
            using (var input = File.OpenRead(path))
                Office.BundleDocument(path, path + ".retry.docx", lease, input);
            File.WriteAllText(path, "released");
            Console.WriteLine("PASS pre-handoff EOF, surviving worker exclusion, source pin, deadline and retry");
        }
        finally
        {
            foreach (string suffix in new [] { "", ".intent", ".docx", ".docx.tmp", ".finish" })
                File.Delete(path + suffix);
        }
    }

    static void EditParentLoss(string path)
    {
        string stage = path + ".pdf";
        File.WriteAllText(path, "pinned");
        string exe = System.Reflection.Assembly.GetExecutingAssembly().Location;
        try
        {
            using (var launcher = Process.Start(new ProcessStartInfo(exe, "edit-launch \"" + path + "\"") {
                UseShellExecute = false
            }))
            {
                var elapsed = Stopwatch.StartNew();
                while (!File.Exists(stage) && !launcher.HasExited && elapsed.ElapsedMilliseconds < 8000)
                    Thread.Sleep(10);
                if (!File.Exists(stage)) throw new Exception("Edit did not receive its JSON input");
                using (var worker = Process.GetProcessById(int.Parse(File.ReadAllText(stage))))
                {
                    launcher.Kill();
                    if (!launcher.WaitForExit(3000) || worker.HasExited) throw new Exception("Expected orphan edit");
                    ExpectSharingViolation(path, FileAccess.Write);
                    // A process looked up by PID does not own a queryable ExitCode.
                    // The fake export sleeps 15s, so exiting by 11s proves it was interrupted.
                    if (!worker.WaitForExit(11000))
                        throw new Exception("Edit worker deadline missed");
                }
            }
            File.WriteAllText(path, "released");
            Console.WriteLine("PASS orphan edit worker deadline and source release");
        }
        finally { File.Delete(path); File.Delete(stage); File.Delete(stage + ".tmp"); }
    }

    static int Main(string[] args)
    {
        if (args.Length == 2 && args[0] == "edit-launch")
        {
            Office.Document(args[1], args[1] + ".pdf", false, 3500, "{\"sha256\":\"pin\"}");
            return 0;
        }
        if (args.Length == 4 && args[0] == "office-worker" && args[3] == "edit")
        {
            using (var watchdog = Office.EditWatchdog())
            using (var reader = new StreamReader(Console.OpenStandardInput()))
            using (var input = File.OpenRead(args[1]))
            {
                if (reader.ReadToEnd() != "{\"sha256\":\"pin\"}") return 4;
                Word.Document(args[1], args[2], false);
                return 0;
            }
        }
        if (args.Length == 2 && args[0] == "launch")
        {
            using (var lease = File.Open(args[1] + ".intent", FileMode.Open, FileAccess.Read, FileShare.None))
            using (var input = File.OpenRead(args[1]))
                Office.BundleDocument(args[1], args[1] + ".docx", lease, input, 3500);
            return 0;
        }
        if (args.Length != 0)
        {
            if (args.Length != 4 || args[0] != "office-worker" ||
                (args[3] != "inspect" && args[3] != "write")) return 2;
            object result;
            try { result = Office.Worker(args[1], args[2], args[3] == "inspect"); }
            catch (EndOfStreamException) { return 3; }
            using (var writer = new StreamWriter(Console.OpenStandardOutput(), new System.Text.UTF8Encoding(false)))
                writer.WriteLine(new JavaScriptSerializer().Serialize(result));
            return 0;
        }

        string path = Path.Combine(Path.GetTempPath(), "Ti\u1ebfng Vi\u1ec7t " + Guid.NewGuid().ToString("N"));
        string doc = path + ".DOCX", sheet = path + ".xlsx";
        try
        {
            var word = (Dictionary<string, object>)Office.Document(path, doc, true);
            if (!"Word".Equals(word["app"]) || !path.Equals(word["source"]) || !doc.Equals(word["target"]))
                throw new Exception("Path or Word routing mismatch");
            var excel = (Dictionary<string, object>)Office.Document(path, sheet, true);
            if (!"Excel".Equals(excel["app"])) throw new Exception("Excel routing mismatch");
            try { Office.Document(path, sheet, false); throw new Exception("Accepted failed result"); }
            catch (IOException) { }
            var clock = Stopwatch.StartNew();
            try { Office.Document(path, doc, false, 1200); throw new Exception("Missed timeout"); }
            catch (TimeoutException)
            {
                if (clock.ElapsedMilliseconds > 5000) throw new Exception("Worker was not bounded");
                int pid = int.Parse(File.ReadAllText(doc));
                Process worker;
                try { worker = Process.GetProcessById(pid); }
                catch (ArgumentException) { worker = null; }
                if (worker != null)
                    using (worker)
                        if (!worker.WaitForExit(1000)) throw new Exception("Worker still running");
            }
            Console.WriteLine("PASS Office worker routing, failure and timeout");
            ParentLoss(path + "-handoff");
            EditParentLoss(path + "-edit.docx");
            return 0;
        }
        finally { File.Delete(doc); }
    }
}
