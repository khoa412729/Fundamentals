using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

internal static class Office
{
    internal static bool IsReportSource(string path)
    {
        string ext = Path.GetExtension(path);
        return String.Equals(ext, ".txt", StringComparison.OrdinalIgnoreCase) ||
               String.Equals(ext, ".tsv", StringComparison.OrdinalIgnoreCase);
    }

    // Only fixed phases and numeric evidence cross the worker boundary.
    // Never forward an exception message (it may contain workbook content).
    internal enum ExcelPhase { Writer, Write, StageRead, WriterClose, Publish, PublishedRead, Inspect }
    internal sealed class ExcelFailure : IOException
    {
        readonly ExcelPhase phase;
        readonly int workerMs, phaseMs, comRetries;
        readonly bool modal;
        internal ExcelFailure(ExcelPhase phase, int code, int workerMs, int phaseMs, bool modal, int comRetries)
            : base("Excel worker failed")
        {
            this.phase = phase;
            this.workerMs = workerMs;
            this.phaseMs = phaseMs;
            this.modal = modal;
            this.comRetries = comRetries;
            HResult = code;
        }

        internal object Report()
        {
            return new { status = "FAILED", error = "ExcelFailure", code = HResult,
                phase = phase.ToString(), workerMs, phaseMs, modal, comRetries, published = phase == ExcelPhase.PublishedRead };
        }

        internal static ExcelFailure Read(Dictionary<string, object> row)
        {
            object status, error, label, code, total, elapsed, dialog, retries;
            ExcelPhase phase;
            if (row == null || !row.TryGetValue("status", out status) || !"FAILED".Equals(status) ||
                !row.TryGetValue("error", out error) || !"ExcelFailure".Equals(error) ||
                !row.TryGetValue("phase", out label) || !Enum.TryParse(label as string, out phase) ||
                !Enum.IsDefined(typeof(ExcelPhase), phase) || !phase.ToString().Equals(label) ||
                !row.TryGetValue("code", out code) || !(code is int) ||
                !row.TryGetValue("workerMs", out total) || !(total is int) ||
                !row.TryGetValue("phaseMs", out elapsed) || !(elapsed is int) ||
                !row.TryGetValue("modal", out dialog) || !(dialog is bool) ||
                !row.TryGetValue("comRetries", out retries) || !(retries is int) || (int)retries < 0 ||
                (int)elapsed < 0 || (int)total < (int)elapsed) return null;
            return new ExcelFailure(phase, (int)code, (int)total, (int)elapsed, (bool)dialog, (int)retries);
        }
    }

    const string BundleDeadline = "ZENNY_BUNDLE_WORKER_TIMEOUT_MS";
    const string EditDeadline = "ZENNY_EDIT_WORKER_TIMEOUT_MS";

    [DllImport("kernel32.dll")]
    static extern IntPtr GetCurrentProcess();

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool DuplicateHandle(IntPtr owner, Microsoft.Win32.SafeHandles.SafeFileHandle file,
        IntPtr recipient, out IntPtr copy, uint access, bool inherit, uint options);

    static void HoldUntilExit(Process worker, FileStream file)
    {
        // This is a handle in the child, not in this process. The OS closes it
        // at worker exit. Do not let Office or other descendants inherit it.
        IntPtr copy;
        const uint DuplicateSameAccess = 2;
        if (!DuplicateHandle(GetCurrentProcess(), file.SafeFileHandle, worker.Handle,
            out copy, 0, false, DuplicateSameAccess))
            throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
    }

    // Only arm inside the child. If its launcher disappears, limit this
    // harness process without terminating Word, Excel or any user process.
    static System.Threading.Timer Watchdog(string variable)
    {
        string deadline = Environment.GetEnvironmentVariable(variable);
        if (deadline == null) return null;
        Environment.SetEnvironmentVariable(variable, null);
        return new System.Threading.Timer(delegate { Process.GetCurrentProcess().Kill(); },
            null, int.Parse(deadline), System.Threading.Timeout.Infinite);
    }

    internal static System.Threading.Timer EditWatchdog()
    {
        return Watchdog(EditDeadline);
    }

    // Only the office-worker CLI entry point calls this on its STA thread.
    internal static object Worker(string source, string target, bool inspect)
    {
        using (var watchdog = Watchdog(BundleDeadline))
        {
            if (watchdog == null) return Export(source, target, inspect);
            // Process.StandardInput may emit an encoding preamble on launch.
            // Require a complete line after both handle transfers, never a
            // raw first byte or an empty pipe left by a lost parent.
            using (var signal = new StreamReader(Console.OpenStandardInput(), Encoding.UTF8, true))
                if (signal.ReadLine() != "begin") throw new EndOfStreamException();
            return Export(source, target, inspect);
        }
    }

    static object Export(string source, string target, bool inspect)
    {
        switch (Path.GetExtension(target).ToLowerInvariant())
        {
            case ".docx": return inspect ? Word.Document(source, target, true) : TextDocument.Document(source, target);
            case ".xlsx": return inspect ? Excel.Document(source, target, true) : Spreadsheet.Document(source, target);
            default: throw new ArgumentException("Expected .docx or .xlsx");
        }
    }

    static string FileArgument(string file)
    {
        // These are Windows file names, never arbitrary shell fragments.
        string path = Path.GetFullPath(file);
        if (path.IndexOf('"') >= 0 || path.EndsWith("\\") || path.EndsWith("/"))
            throw new ArgumentException();
        return "\"" + path + "\"";
    }

    internal static object Document(string source, string target, bool inspect)
    {
        return Document(source, target, inspect, 90000);
    }

    internal static object Document(string source, string target, bool inspect, int timeoutMs, string edit = null)
    {
        return Launch(source, target, inspect, timeoutMs, edit, null, null);
    }

    internal static void BundleDocument(string source, string target, FileStream intent, FileStream input,
                                        int timeoutMs = 90000)
    {
        if (intent == null || input == null) throw new ArgumentNullException();
        Launch(source, target, false, timeoutMs, null, intent, input);
    }

    static object Launch(string source, string target, bool inspect, int timeoutMs, string edit,
                         FileStream intent, FileStream pinnedSource)
    {
        if (timeoutMs <= 0) throw new ArgumentOutOfRangeException();
        var start = new ProcessStartInfo {
            FileName = Assembly.GetExecutingAssembly().Location,
            Arguments = "office-worker " + FileArgument(source) + " " + FileArgument(target) +
                (edit != null ? " edit" : inspect ? " inspect" : " write"),
            UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardInput = edit != null || intent != null, RedirectStandardOutput = true, StandardOutputEncoding = Encoding.UTF8
        };
        WorkerEnvironment.Apply(start);
        // The edit protocol (including Word PDF) carries JSON on stdin, not
        // the bundle handoff signal. Keep the two entry points independent.
        if (intent != null || edit != null)
            start.EnvironmentVariables[intent != null ? BundleDeadline : EditDeadline] = checked(timeoutMs + 5000).ToString();
        try
        {
            using (var child = Process.Start(start))
            {
                if (child == null) throw new IOException("Office worker did not start");
                var clock = Stopwatch.StartNew();
                // Drain concurrently. A COM server can retain an inherited pipe handle.
                Task<string> output = child.StandardOutput.ReadToEndAsync();
                if (intent != null)
                {
                    using (var signal = child.StandardInput)
                    {
                        HoldUntilExit(child, intent);
                        HoldUntilExit(child, pinnedSource);
                        signal.WriteLine("begin");
                    }
                }
                if (edit != null)
                {
                    // Keep document contents off the process command line.
                    byte[] data = Encoding.UTF8.GetBytes(edit);
                    var input = child.StandardInput.BaseStream;
                    input.Write(data, 0, data.Length);
                    input.Close();
                }
                if (!child.WaitForExit(Math.Max(1, timeoutMs - (int)clock.ElapsedMilliseconds)))
                {
                    // Kill only our own harness process. Publication may already
                    // have happened, so inspect the destination before retrying.
                    try { child.Kill(); }
                    catch (InvalidOperationException) { } // exited during timeout
                    throw new TimeoutException("Office worker timed out");
                }
                bool failedExcel = child.ExitCode != 0 &&
                    String.Equals(Path.GetExtension(target), ".xlsx", StringComparison.OrdinalIgnoreCase);
                if (child.ExitCode != 0 && !failedExcel) throw new IOException("Office worker failed");
                if (!output.Wait((int)Math.Max(0L, timeoutMs - clock.ElapsedMilliseconds)))
                    throw new TimeoutException("Office worker output timed out");
                var row = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(output.Result);
                if (failedExcel)
                {
                    var failure = ExcelFailure.Read(row);
                    if (failure != null) throw failure;
                    throw new IOException("Excel worker failed");
                }
                object status;
                if (row == null || !row.TryGetValue("status", out status) || !"VERIFIED".Equals(status))
                    throw new IOException("Office result unverified");
                return row;
            }
        }
        catch (TimeoutException) { throw; }
        catch (IOException) { throw; }
        catch (Exception ex) { throw new IOException("Office worker failed", ex); }
    }
}
