// Compile alone. Run with the built harness path, and optionally --excel
// on an initialized Office device to exercise the real publication path.
using System;
using System.IO;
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

    static void Synthetic(Type excel, string target)
    {
        var verify = Bind<Func<string, string, Action, int?>>(excel, "VerifyPublished");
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

    static void RealExcel(Type excel, string target)
    {
        var publish = Bind<Func<string, Action<object, string>, Action<object, string>, int?>>(excel, "Publish");
        var workbook = Bind<Action<object, string, string[][], int, bool>>(excel, "Workbook");
        string[][] rows = { new [] { "0012", "=1+2" }, new [] { "", "H\u00e0 N\u1ed9i" } };
        int writes = 0, reads = 0;
        string pin = null;
        DateTime stamp = DateTime.MinValue;
        int? recovery = publish(target, delegate(object books, string stage) {
            Require(++writes == 1);
            workbook(books, stage, rows, 2, true);
        }, delegate(object books, string path) {
            if (path == target && ++reads == 1)
            {
                stamp = File.GetLastWriteTimeUtc(path);
                Require(Digest(path) == pin);
                throw new COMException("simulated busy read", Busy);
            }
            workbook(books, path, rows, 2, false);
            if (path != target) pin = Digest(path);
        });
        Require(recovery == Busy && writes == 1 && reads == 2);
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
            Synthetic(excel, Path.Combine(dir, "test.xlsx"));
            if (args.Length == 2 && args[1] == "--excel")
                RealExcel(excel, Path.Combine(dir, "real.xlsx"));
        }
        finally { Directory.Delete(dir, true); }
    }
}
