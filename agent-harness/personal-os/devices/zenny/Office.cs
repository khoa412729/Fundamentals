using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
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

    // Only the office-worker CLI entry point calls this on its STA thread.
    internal static object Worker(string source, string target, bool inspect)
    {
        switch (Path.GetExtension(target).ToLowerInvariant())
        {
            case ".docx": return Word.Document(source, target, inspect);
            case ".xlsx": return Excel.Document(source, target, inspect);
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
        if (timeoutMs <= 0) throw new ArgumentOutOfRangeException();
        var start = new ProcessStartInfo {
            FileName = Assembly.GetExecutingAssembly().Location,
            Arguments = "office-worker " + FileArgument(source) + " " + FileArgument(target) +
                (edit != null ? " edit" : inspect ? " inspect" : " write"),
            UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardInput = edit != null, RedirectStandardOutput = true, StandardOutputEncoding = Encoding.UTF8
        };
        try
        {
            using (var child = Process.Start(start))
            {
                if (child == null) throw new IOException("Office worker did not start");
                var clock = Stopwatch.StartNew();
                // Drain concurrently. A COM server can retain an inherited pipe handle.
                Task<string> output = child.StandardOutput.ReadToEndAsync();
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
                if (child.ExitCode != 0) throw new IOException("Office worker failed");
                if (!output.Wait((int)Math.Max(0L, timeoutMs - clock.ElapsedMilliseconds)))
                    throw new TimeoutException("Office worker output timed out");
                var row = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(output.Result);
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
