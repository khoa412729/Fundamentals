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
        File.WriteAllText(target, Process.GetCurrentProcess().Id.ToString());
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

static class OfficeTimeoutTest
{
    static int Main(string[] args)
    {
        if (args.Length != 0)
        {
            if (args.Length != 4 || args[0] != "office-worker" ||
                (args[3] != "inspect" && args[3] != "write")) return 2;
            var result = Office.Worker(args[1], args[2], args[3] == "inspect");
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
            return 0;
        }
        finally { File.Delete(doc); }
    }
}
