using System;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Runtime.InteropServices;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using Map = System.Collections.Generic.Dictionary<string, object>;

// Dedicated local job folder. Each checkpoint precedes publication, so a
// restart can promote a verified stage even after losing the process reply.
static class Bundle
{
    static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);

    static string Digest(string path)
    {
        using (var f = File.OpenRead(path)) return Zenny.Hash(f);
    }

    static void WriteOnce(string path, string value)
    {
        if (!File.Exists(path))
        {
            string temp = path + "." + Guid.NewGuid().ToString("N");
            byte[] data = Utf8.GetBytes(value);
            using (var f = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                f.Write(data, 0, data.Length);
                f.Flush(true);
            }
            File.Move(temp, path);
        }
        if (File.ReadAllText(path, Utf8) != value) throw new InvalidDataException();
    }

    static readonly HashSet<string> CleanupCodes = new HashSet<string> {
        "EBUSY", "EPERM", "EACCES", "ENOTEMPTY", "EMFILE", "ENFILE", "OTHER"
    };

    static string Render(string html, string output, string content, string desktop, Map evidence)
    {
        using (var child = Browser.Start())
        {
            if (child == null) throw new InvalidOperationException();
            object[] steps = {
                new { op = "open", url = new Uri(html).AbsoluteUri },
                new { op = "check", verify = "#report", equals = content, waitMs = 0 },
                new { op = "pdf", target = output }
            };
            byte[] data = Utf8.GetBytes(Zenny.Json(steps) + "\n");
            child.StandardInput.BaseStream.Write(data, 0, data.Length);
            child.StandardInput.BaseStream.Flush();
            string hash;
            try
            {
                var line = child.StandardOutput.ReadLine();
                if (line == null) throw new EndOfStreamException();
                var row = new JavaScriptSerializer().Deserialize<Map>(line);
                if (!"VERIFIED".Equals(row["status"]))
                {
                    evidence["renderStatus"] = Outcomes.Contains(row["status"] as string) ? row["status"] : "UNVERIFIED";
                    throw new IOException();
                }
                var results = (System.Collections.IList)row["results"];
                var pdf = (Map)results[2];
                if (desktop != null)
                    evidence["edgeThreads"] = Desktop.Witness((int)pdf["browserPid"], desktop);
                hash = (string)pdf["sha256"];
                byte[] finish = Utf8.GetBytes("finish-pdf\n");
                child.StandardInput.BaseStream.Write(finish, 0, finish.Length);
                child.StandardInput.BaseStream.Flush();
            }
            finally { child.StandardInput.Close(); }
            child.WaitForExit();
            if (child.ExitCode != 0)
            {
                evidence["renderExit"] = child.ExitCode;
                const string prefix = "PROFILE_PENDING ";
                string detail = child.StandardOutput.ReadLine();
                if (child.ExitCode != 73 || detail == null || !detail.StartsWith(prefix, StringComparison.Ordinal)
                    || !CleanupCodes.Contains(detail.Substring(prefix.Length)) || child.StandardOutput.ReadLine() != null)
                    throw new IOException();
                evidence["phase"] = "pdf";
                evidence["error"] = "ProfileCleanupPending";
                evidence["cleanupCode"] = detail.Substring(prefix.Length);
            }
            return hash;
        }
    }

    static string Publish(string dir, string name, bool inspect, Map row, Func<string,string> generate)
    {
        string file = Path.Combine(dir, name);
        string receipt = file + ".sha256";
        string stage = Path.Combine(dir, "pending-" + name);
        if (!File.Exists(receipt))
        {
            if (File.Exists(file)) return "RECONCILE";
            if (inspect) return File.Exists(stage) ? "UNRECEIPTED" : "MISSING";
            if (File.Exists(stage))
            {
                // A lost reply cannot establish provenance. Keep the bytes for
                // review without opening them in Word or Edge. Only regenerate
                // local exports from the pinned input and verified HTML.
                string saved = "unverified-" + Guid.NewGuid().ToString("N") + "-" + name;
                File.Move(stage, Path.Combine(dir, saved));
                row[name + ".preserved"] = saved;
            }
            string hash = generate(stage);
            if (Digest(stage) != hash) return "RECONCILE";
            WriteOnce(receipt, hash);
        }
        string expected = File.ReadAllText(receipt);
        // An explicit cleanup-only failure preserves the verified stage.
        // Never publish this run. Normal recovery rechecks the receipt.
        bool cleanupPending = row.ContainsKey("cleanupCode");
        if (File.Exists(file) && cleanupPending) return "RECONCILE";
        if (File.Exists(file)) return Digest(file) == expected ? "MATCH" : "CONFLICT";
        if (!File.Exists(stage) || Digest(stage) != expected) return "RECONCILE";
        if (inspect || cleanupPending) return "STAGED";
        File.Move(stage, file);
        return Digest(file) == expected ? "PUBLISHED" : "CONFLICT";
    }

    static string Job(string dir, string id)
    {
        Guid parsed;
        if (id == null || id.Length != 32 || !Guid.TryParseExact(id, "N", out parsed) || Path.GetFullPath(dir) != dir)
            throw new ArgumentException();
        return Path.Combine(dir, "zh-" + parsed.ToString("N"));
    }

    [StructLayout(LayoutKind.Sequential)]
    struct Startup
    {
        public int size;
        public IntPtr reserved, desktop, title;
        public int x, y, width, height, cols, rows, fill, flags;
        public short show, reservedSize;
        public IntPtr reservedBytes, stdin, stdout, stderr;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct ProcessInfo
    {
        public IntPtr process, thread;
        public uint pid, tid;
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CreateProcessW(string application, StringBuilder command, IntPtr processAttributes,
        IntPtr threadAttributes, bool inheritHandles, uint flags, [In] byte[] environment, string cwd,
        ref Startup startup, out ProcessInfo info);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);

    // The calling client may exit immediately. No inherited MCP stdio or resident scheduler.
    internal static object Start(string source, string dir, string hash, string format, bool separate = false)
    {
        string id = Guid.NewGuid().ToString("N");
        Job(dir, id);
        bool readback = separate && format.StartsWith("readback-", StringComparison.Ordinal);
        if (readback)
        {
            if (format.Length != 41) throw new ArgumentException();
            Job(dir, format.Substring(9));
        }
        if (!Directory.Exists(dir) || !File.Exists(source) || Path.GetFullPath(source) != source ||
            (format != "pdf" && format != "both" && format != "office" && !readback && !(separate && format == "browser")) ||
            !System.Text.RegularExpressions.Regex.IsMatch(hash, @"\A[a-f0-9]{64}\z"))
            throw new ArgumentException();
        string folder = dir.TrimEnd('\\', '/');
        if (folder.Length <= 2 || folder.IndexOf('"') >= 0 || source.IndexOf('"') >= 0)
            throw new ArgumentException();
        // ProcessStartInfo on .NET Framework inherits unrelated pipe handles
        // even when stdin/out/err are redirected. Disable inheritance at creation.
        string exe = typeof(Bundle).Assembly.Location;
        var command = new StringBuilder("\"" + exe + "\" bundle-worker \"" + source +
            "\" \"" + folder + "\" " + hash + " " + format + " " + id);
        string name = separate ? "Zenny-" + id : null;
        var startup = new Startup { size = Marshal.SizeOf(typeof(Startup)) };
        IntPtr handle = separate ? Desktop.Create(name) : IntPtr.Zero;
        try
        {
            if (separate)
            {
                command.Append(" separate");
                startup.desktop = Marshal.StringToHGlobalUni(name);
            }
            ProcessInfo info;
            if (!CreateProcessW(exe, command, IntPtr.Zero, IntPtr.Zero, false, 0x08000000 | WorkerEnvironment.Unicode,
                WorkerEnvironment.Block(), Path.GetDirectoryName(exe), ref startup, out info))
                throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
            try
            {
                // Keep the newly created object alive until the worker owns a binding.
                if (separate)
                {
                    var watch = System.Diagnostics.Stopwatch.StartNew();
                    while (!Desktop.Bound(info.tid, name))
                    {
                        if (File.Exists(Job(dir, id) + ".run")) break;
                        if (watch.ElapsedMilliseconds >= 5000)
                            return new { status = "RECONCILE", job = id, pid = info.pid };
                        System.Threading.Thread.Sleep(10);
                    }
                }
                return new { status = "STARTED", job = id, pid = info.pid, desktop = name };
            }
            finally { CloseHandle(info.thread); CloseHandle(info.process); }
        }
        finally { Marshal.FreeHGlobal(startup.desktop); Desktop.Release(handle); }
    }

    internal static int Worker(string source, string dir, string hash, string format, string id, bool separate = false)
    {
        string prefix = Job(dir, id);
        using (var active = new FileStream(prefix + ".run", FileMode.CreateNew, FileAccess.Write, FileShare.None))
        {
            string name = separate ? "Zenny-" + id : null;
            var result = separate && !Desktop.Current(name) ? new Map { {"status","DESKTOP_MISMATCH"} } :
                separate && (format == "browser" || format.StartsWith("readback-", StringComparison.Ordinal)) ?
                    Browser.DesktopBatch(source, hash, name, prefix, dir, format == "browser" ? null : format.Substring(9)) :
                Run(source, dir, hash, format, false, prefix + ".stop", name);
            if (separate) result["desktop"] = name;
            WriteOnce(prefix + ".json", Zenny.Json(result));
            return "VERIFIED".Equals(result["status"]) ? 0 : 1;
        }
    }

    internal static void Progress(string prefix, int completed, int steps, string planHash, string parentJob, int checkedStep)
    {
        string path = prefix + ".progress";
        byte[] data = Utf8.GetBytes(Zenny.Json(parentJob == null ? (object)new { completed, steps, planHash } :
            new { completed, steps, parentJob, checkedStep }));
        using (var f = new FileStream(path + ".tmp", FileMode.CreateNew, FileAccess.Write, FileShare.None))
        {
            f.Write(data, 0, data.Length);
            f.Flush(true);
        }
        if (completed == 0) File.Move(path + ".tmp", path);
        else File.Replace(path + ".tmp", path, null);
    }

    // A job file is an observation supplied by the directory, not an
    // authority. Narrow both field names and values before returning to MCP.
    // A successful historical receipt still requires independent inspection.
    static readonly HashSet<string> Outcomes = new HashSet<string> {
        "VERIFIED", "STALE", "RECONCILE", "DESKTOP_MISMATCH", "NODE_UNAVAILABLE", "STOPPED",
        "INVALID_INPUT", "DISABLED", "DUPLICATE_WITNESS", "INVALID_REQUEST", "NAVIGATION_FAILED",
        "NOT_RENDERED", "NO_UNIQUE_TARGET", "NO_UNIQUE_WITNESS", "OPEN_REQUIRED", "PAGE_CHANGED",
        "READ_ONLY", "TARGET_EXISTS", "TIMEOUT", "UNSUPPORTED", "UNVERIFIED", "POLICY_DENIED"
    };
    static readonly HashSet<string> ArtifactStates = new HashSet<string> {
        "RECONCILE", "UNRECEIPTED", "MISSING", "MATCH", "CONFLICT", "STAGED", "PUBLISHED"
    };
    static readonly HashSet<string> Errors = new HashSet<string> {
        "OfficeRequiresTxtOrTsv", "InvalidDocumentText", "ExcelRowLimit", "ExcelColumnLimit", "InvalidCell", "ExcelCellLimit",
        "ArgumentException", "InvalidOperationException", "InvalidDataException", "FileNotFoundException",
        "ProfileCleanupPending", "IOException", "UnauthorizedAccessException", "DirectoryNotFoundException", "Win32Exception",
        "KeyNotFoundException", "TimeoutException", "DecoderFallbackException", "EndOfStreamException", "COMException"
    };

    static bool ValidField(string field, string value, string id)
    {
        if (value == null) return false;
        switch (field)
        {
            case "cleanupCode": return CleanupCodes.Contains(value);
            case "renderStatus": case "status": return Outcomes.Contains(value);
            case "desktop": return String.Equals(value, "Zenny-" + id, StringComparison.OrdinalIgnoreCase);
            case "planHash": return Regex.IsMatch(value, @"\A[a-f0-9]{64}\z");
            case "parentJob": return Regex.IsMatch(value, @"\A[a-fA-F0-9]{32}\z");
            case "effect": return value == "MATCH" || value == "AMBIGUOUS" || value == "UNCONFIRMED";
            case "phase": return value == "source" || value == "intent" || value == "preflight" ||
                                 value == "html" || value == "pdf" || value == "xlsx" || value == "docx";
            case "error": return Errors.Contains(value);
            default: return ArtifactStates.Contains(value);
        }
    }

    static Map Unconfirmed(string id)
    {
        return new Map { {"job", id}, {"status", "RECONCILE"} };
    }

    internal static Map Status(string dir, string id, bool stop)
    {
        string prefix = Job(dir, id);
        string receipt = prefix + ".json";
        var row = new Map { {"job", id}, {"status", "UNKNOWN"} };
        if (!File.Exists(receipt) && File.Exists(prefix + ".run"))
        {
            try
            {
                using (File.OpenRead(prefix + ".run")) row["status"] = "RECONCILE";
            }
            catch (IOException e)
            {
                if ((e.HResult & 65535) != 32) throw;
                if (stop) WriteOnce(prefix + ".stop", id);
                row["status"] = File.Exists(prefix + ".stop") ? "STOP_REQUESTED" : "RUNNING";
            }
        }
        if (!File.Exists(receipt) && File.Exists(prefix + ".progress"))
        {
            using (var f = File.Open(prefix + ".progress", FileMode.Open, FileAccess.Read,
                FileShare.ReadWrite | FileShare.Delete))
            using (var reader = new StreamReader(f, Utf8))
            {
                if (f.Length > 256) throw new InvalidDataException();
                var progress = new JavaScriptSerializer().Deserialize<Map>(reader.ReadToEnd());
                row["steps"] = (int)progress["steps"];
                row["completed"] = (int)progress["completed"];
                if ((int)row["completed"] < 0 || (int)row["completed"] > (int)row["steps"])
                    return Unconfirmed(id);
                if (progress.ContainsKey("parentJob"))
                {
                    string parent = (string)progress["parentJob"];
                    if (!ValidField("parentJob", parent, id)) return Unconfirmed(id);
                    row["parentJob"] = parent;
                    row["checkedStep"] = (int)progress["checkedStep"];
                    if ("RECONCILE".Equals(row["status"])) row["effect"] = "UNCONFIRMED";
                }
                else if (progress.ContainsKey("planHash"))
                {
                    if (!ValidField("planHash", progress["planHash"] as string, id)) return Unconfirmed(id);
                    row["planHash"] = progress["planHash"];
                }
            }
        }
        if (File.Exists(receipt))
        {
            Map result;
            using (var f = File.OpenRead(receipt))
            using (var reader = new StreamReader(f, Utf8))
            {
                if (f.Length > 8192) return Unconfirmed(id);
                result = new JavaScriptSerializer().Deserialize<Map>(reader.ReadToEnd());
            }
            if (result == null || !result.ContainsKey("status")) return Unconfirmed(id);
            if (result.ContainsKey("renderExit"))
            {
                if (!(result["renderExit"] is int)) return Unconfirmed(id);
                row["renderExit"] = result["renderExit"];
            }
            foreach (var field in new [] { "edgeThreads", "completed", "steps", "ms", "checkedStep" })
            {
                object value;
                if (!result.TryGetValue(field, out value)) continue;
                if (!(value is int || (field == "ms" && value is long)) || Convert.ToInt64(value) < 0)
                    return Unconfirmed(id);
                row[field] = value;
            }
            foreach (var field in new [] { "desktop", "status", "planHash", "parentJob", "effect", "html", "docx", "xlsx", "pdf", "phase", "error", "cleanupCode", "renderStatus" })
            {
                object value;
                if (!result.TryGetValue(field, out value)) continue;
                if (!ValidField(field, value as string, id)) return Unconfirmed(id);
                row[field] = value;
            }
        }
        return row;
    }

    internal static Map Run(string source, string dir, string sha256, string format, bool inspect, string stopPath = null, string desktop = null)
    {
        if (format != "pdf" && format != "both" && format != "office") throw new ArgumentException();
        if (Path.GetFullPath(source) != source || Path.GetFullPath(dir) != dir) throw new ArgumentException();
        var row = new Map { {"status", "RECONCILE"} };
        string phase = "source";
        try
        {
            using (var input = File.OpenRead(source))
            {
                if (Zenny.Hash(input) != sha256) { row["status"] = "STALE"; return row; }
                string text = Utf8.GetString(File.ReadAllBytes(source)).Replace("\r\n","\n").Replace('\r','\n');
                if (text.IndexOf('\0') >= 0) throw new InvalidDataException();
                if (!inspect && format != "pdf")
                {
                    string error = null;
                    if (!Office.IsReportSource(source)) error = "OfficeRequiresTxtOrTsv";
                    // Receipt inspection and stage promotion need no Excel worker.
                    else if (format == "office" && !File.Exists(Path.Combine(dir, "report.xlsx.sha256")))
                    {
                        int columns;
                        error = Excel.CheckTable(text, out columns);
                    }
                    if (error == null && !File.Exists(Path.Combine(dir, "report.docx.sha256")))
                    {
                        // Reject text WordprocessingML cannot represent before
                        // creating the intent or publishing any other format.
                        try { System.Xml.XmlConvert.VerifyXmlChars(text); }
                        catch (System.Xml.XmlException) { error = "InvalidDocumentText"; }
                    }
                    if (error != null)
                    {
                        row["status"] = "INVALID_INPUT";
                        row["phase"] = "preflight";
                        row["error"] = error;
                        return row;
                    }
                }
                text = text.TrimStart('\uFEFF');
                phase = "intent";
                string intent = Path.Combine(dir, "intent.txt");
                string key = "v1 " + format + " " + sha256;
                if (!inspect) WriteOnce(intent, key);
                // Keep the original file object locked across launcher loss until
                // the last bundle Office worker holding it has also exited.
                using (var lease = new FileStream(intent, FileMode.Open, FileAccess.Read,
                    inspect ? FileShare.Read : FileShare.None))
                using (var reader = new StreamReader(lease, Utf8))
                {
                    if (reader.ReadToEnd() != key) throw new InvalidDataException();
                    phase = "html";
                    string html = Path.Combine(dir, "report.html");
                    string body = "<!doctype html><meta charset=utf-8><style>#report{white-space:pre-wrap;overflow-wrap:anywhere}</style><div id=report>" +
                        System.Net.WebUtility.HtmlEncode(text) + "</div>";
                    if (!inspect) WriteOnce(html, body);
                    using (var hold = File.OpenRead(html))
                    {
                        if (File.ReadAllText(html, Utf8) != body) throw new InvalidDataException();
                        row["html"] = "MATCH";
                        bool ok = true;
                        foreach (string ext in format == "office" ? new [] {"pdf","docx","xlsx"} : format == "both" ? new [] {"pdf","docx"} : new [] {"pdf"})
                        {
                            phase = ext;
                            if (!inspect && (File.Exists(Path.Combine(dir,"stop")) || (stopPath != null && File.Exists(stopPath)))) { row["status"] = "STOPPED"; return row; }
                            string result = Publish(dir, "report." + ext, inspect, row, delegate(string stage) {
                                if (ext == "pdf") return Render(html, stage, text, desktop, row);
                                Office.BundleDocument(source, stage, lease, input);
                                return Digest(stage);
                            });
                            row[ext] = result;
                            if (result != "MATCH" && result != "PUBLISHED")
                            {
                                ok = false;
                                if (!inspect) break;
                            }
                        }
                        if (ok) row["status"] = "VERIFIED";
                    }
                }
            }
        }
        catch (Exception e) { row["phase"] = phase; row["error"] = e.GetType().Name; row["code"] = e.HResult; }
        return row;
    }
}
