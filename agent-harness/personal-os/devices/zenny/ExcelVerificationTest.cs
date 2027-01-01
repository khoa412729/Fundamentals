// Compile alone. Run with the built harness path, and optionally --excel
// on an initialized Office device to exercise the real publication path.
using System;
using System.IO;
using System.Diagnostics;
using System.Text.RegularExpressions;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

static class ExcelVerificationTest
{
    const int Busy = unchecked((int)0x8001010A);

    static string Digest(string path)
    {
        using (var stream = File.OpenRead(path))
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
    }

    static T Bind<T>(Type excel, string name) where T : class
    {
        return Delegate.CreateDelegate(typeof(T), excel.GetMethod(name,
            BindingFlags.Static | BindingFlags.NonPublic)) as T;
    }

    static void Require(bool condition)
    {
        if (!condition) throw new Exception("Unexpected publication result");
    }

    static void Reject(Action action, Exception expected)
    {
        try { action(); }
        catch (Exception failure) { if (failure != expected) throw; return; }
        throw new Exception("Suppressed verification failure");
    }

    delegate string PinRead(FileStream file, string expected, Action<bool> read, out int? recovered);

    static void Refusals(Type excel)
    {
        var retry = Bind<Func<int, int, int, bool, int>>(excel, "RetryDelay");
        foreach (int rejected in new [] { 1, 2 })
        {
            Require(retry(rejected, 0, 0, false) == 100);
            Require(retry(rejected, 0, 0, true) == -1);
            Require(retry(rejected, 2000, 0, false) == -1);
            Require(retry(rejected, 100, 40, false) == -1);
        }
        Require(retry(0, 5, 0, false) == -1);
        // Exercise real STA registration and restoration even without Office.
        const BindingFlags hidden = BindingFlags.NonPublic;
        var context = excel.GetNestedType("Readback", hidden);
        var filter = excel.GetNestedType("ExcelFilter", hidden);
        var phase = excel.Assembly.GetType("Office+ExcelPhase", true);
        object run = Activator.CreateInstance(context, hidden | BindingFlags.Instance, null,
            new object[] { Enum.Parse(phase, "Inspect") }, null);
        Func<IDisposable> register = delegate {
            return (IDisposable)Activator.CreateInstance(filter, hidden | BindingFlags.Instance,
                null, new object[] { run }, null);
        };
        var field = excel.GetField("filter", hidden | BindingFlags.Static);
        using (var outer = register())
        {
            using (var inner = register()) Require(field.GetValue(null) == inner);
            Require(field.GetValue(null) == outer);
        }
        Require(field.GetValue(null) == null);
        Console.WriteLine("PASS bounded RPC refusals, modal veto and nested STA filter lifetime");
    }

    static void Synthetic(Type excel, string target)
    {
        var check = Bind<PinRead>(excel, "VerifyPinned");
        Func<string, string, Action, int?> verify = delegate(string path, string expected, Action read) {
            int? recovered;
            int calls = 0;
            using (var input = File.OpenRead(path))
                Require(check(input, expected, delegate(bool fresh) {
                    Require(fresh == (calls++ != 0));
                    read();
                }, out recovered) == expected);
            return recovered;
        };
        File.WriteAllText(target, "synthetic publication");
        string pin = Digest(target);
        DateTime stamp = File.GetLastWriteTimeUtc(target);
        int reads = 0;
        foreach (int code in new [] { Busy, unchecked((int)0x80010001), unchecked((int)0x800AC472) })
        {
            reads = 0;
            int? recovery = verify(target, pin, delegate {
                // Neither an independent writer nor a rename may race either read.
                try
                {
                    using (File.Open(target, FileMode.Open, FileAccess.Write, FileShare.ReadWrite))
                        throw new Exception("Unprotected workbook");
                }
                catch (IOException error) { if ((error.HResult & 65535) != 32) throw; }
                try { File.Move(target, target + ".moved"); throw new Exception("Rename succeeded"); }
                catch (IOException error) { if ((error.HResult & 65535) != 32) throw; }
                if (++reads == 1) throw new TargetInvocationException(new COMException("busy", code));
                Require(Digest(target) == pin);
            });
            Require(recovery == code && reads == 2);
        }
        foreach (var error in new Exception[] {
            new InvalidDataException("Cell differs"),
            new COMException("Excel error", unchecked((int)0x800A03EC)),
            new InvalidOperationException("Cleanup failed", new COMException("busy", Busy)),
            new IOException("Unreadable workbook") })
        {
            reads = 0;
            Reject(delegate { verify(target, pin, delegate { ++reads; throw error; }); }, error);
            Require(reads == 1);
        }
        var persistent = new COMException("busy", Busy);
        reads = 0;
        Reject(delegate { verify(target, pin, delegate { ++reads; throw persistent; }); }, persistent);
        Require(reads == 2);
        var mismatch = new InvalidDataException("Cell differs");
        reads = 0;
        Reject(delegate { verify(target, pin, delegate {
            if (++reads == 1) throw persistent;
            throw mismatch;
        }); }, mismatch);
        Require(reads == 2 && Digest(target) == pin && File.GetLastWriteTimeUtc(target) == stamp);
        File.WriteAllText(target, "different bytes");
        reads = 0;
        try { verify(target, pin, delegate { ++reads; }); throw new Exception("Accepted changed file"); }
        catch (InvalidDataException) { Require(reads == 0 && File.ReadAllText(target) == "different bytes"); }
        Console.WriteLine("PASS pinned reads, transient refusal, persistent error, cell mismatch and drift");
    }

    // No Office installation needed. A persistent sharing violation must
    // reach the CLI with its phase and HRESULT, without reading the workbook.
    static void LockedInspect(string exe, string target)
    {
        string source = Path.ChangeExtension(target, ".tsv");
        File.WriteAllText(source, "sensitive-fixture");
        string before = Digest(target);
        var info = new ProcessStartInfo(exe, "inspect-excel \"" + source + "\" \"" + target + "\"") {
            UseShellExecute = false, RedirectStandardOutput = true
        };
        using (File.Open(target, FileMode.Open, FileAccess.ReadWrite, FileShare.None))
        using (var p = Process.Start(info))
        {
            var output = p.StandardOutput.ReadToEndAsync();
            Require(p.WaitForExit(15000) && p.ExitCode == 1 && output.Wait(2000));
            string row = output.Result;
            Require(row.Contains("\"phase\":\"Inspect\"") && row.Contains("\"published\":false") &&
                row.Contains("\"code\":" + unchecked((int)0x80070020)) &&
                !row.Contains("sensitive-fixture") && !row.Contains(Path.GetFileName(target)));
            int total = int.Parse(Regex.Match(row, "\"workerMs\":([0-9]+)").Groups[1].Value);
            int elapsed = int.Parse(Regex.Match(row, "\"phaseMs\":([0-9]+)").Groups[1].Value);
            Require(total == elapsed && elapsed > 0);
        }
        Require(before == Digest(target));
        Console.WriteLine("PASS persistent sharing violation, phase, elapsed time and HRESULT through CLI");
    }

    static void RealExcel(Type excel, string target)
    {
        var publish = Bind<Func<string, Action<object, string>, Action<object, string>, object>>(excel, "Publish");
        var workbook = Bind<Action<object, string, string[][], int, bool>>(excel, "Workbook");
        string[][] rows = { new [] { "0012", "=1+2" }, new [] { "", "H\u00e0 N\u1ed9i" } };
        int writes = 0, reads = 0, staged = 0;
        string pin = null;
        DateTime stamp = DateTime.MinValue;
        Action<object, string> write = delegate(object books, string stage) {
            Require(++writes == 1);
            workbook(books, stage, rows, 2, true);
        };
        Action<object, string> read = delegate(object books, string path) {
            if (path != target && ++staged == 1)
                throw new COMException("simulated busy stage", Busy);
            if (path == target && ++reads == 1)
            {
                stamp = File.GetLastWriteTimeUtc(path);
                Require(Digest(path) == pin);
                throw new COMException("simulated busy read", Busy);
            }
            workbook(books, path, rows, 2, false);
            if (path != target) pin = Digest(path);
        };
        object recovery;
        try { recovery = publish(target, write, read); }
        catch (IOException failure)
        {
            // Same fixed, content-free evidence as the worker CLI. Include
            // callback counts to distinguish injected refusals from COM errors.
            var report = failure.GetType().GetMethod("Report", BindingFlags.Instance | BindingFlags.NonPublic);
            if (report == null) throw;
            throw new InvalidOperationException(String.Format(
                "Excel HRESULT=0x{0:X8} writes={1} stageReads={2} publishedReads={3} {4}",
                failure.HResult, writes, staged, reads, report.Invoke(failure, null)), failure);
        }
        Require(writes == 1 && staged == 2 && reads == 2);
        foreach (var name in new [] { "recoveredStageHresult", "recoveredReadHresult" })
            Require((int)recovery.GetType().GetField(name,
                BindingFlags.Instance | BindingFlags.NonPublic).GetValue(recovery) == Busy);
        Require(Digest(target) == pin && File.GetLastWriteTimeUtc(target) == stamp);
        Console.WriteLine("PASS Excel staged validation, single publication and fresh session readback after injected refusal");
    }

    [STAThread]
    static void Main(string[] args)
    {
        Type excel = Assembly.LoadFrom(args[0]).GetType("Excel", true);
        string dir = Path.Combine(Path.GetTempPath(), "Zenny verification " + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        try
        {
            Refusals(excel);
            Synthetic(excel, Path.Combine(dir, "test.xlsx"));
            LockedInspect(Path.GetFullPath(args[0]), Path.Combine(dir, "test.xlsx"));
            if (args.Length == 2 && args[1] == "--excel")
                RealExcel(excel, Path.Combine(dir, "real.xlsx"));
        }
        finally { Directory.Delete(dir, true); }
    }
}
