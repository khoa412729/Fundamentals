using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;
using System.Web.Script.Serialization;
using Map = System.Collections.Generic.Dictionary<string, object>;

// Explicit CLI entry points only. Do not expose the device worker or a file
// receiver through the single-purpose MCP servers.
static class Device
{
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string[] Components = { "manifest.json", "child-manifest.json", "child_backend.py" };
    static readonly HashSet<string> Queries = new HashSet<string> {
        "status", "engine-status", "adaptive-status", "interaction-status", "reliability-status"
    };
    static readonly HashSet<string> Plans = new HashSet<string> {
        "workflow-status", "workflow-start", "workflow-resume", "interaction-profile",
        "execute-plan", "execute-isolated", "execute-adaptive", "execute-interaction"
    };

    internal static string[] Pins()
    {
        using (var data = Assembly.GetExecutingAssembly().GetManifestResourceStream("diagnostics.pins"))
        {
            if (data == null) return null;
            using (var reader = new StreamReader(data)) return reader.ReadToEnd().Split(' ');
        }
    }

    static void Hold(BoundTask.LocalFiles guard, string path, string expected)
    {
        guard.Bind(path, false);
        using (var stream = File.OpenRead(path))
            if (!String.Equals(Zenny.Hash(stream), expected, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("Device binding changed");
    }

    // Session journals may change independently of the package. Inspect
    // names and attributes only, while executable inputs stay hash-locked.
    // Keep the accepted data suffixes aligned with pack_worker.check_state.
    static readonly HashSet<string> StateTypes = new HashSet<string>(StringComparer.OrdinalIgnoreCase) {
        ".json", ".jsonl", ".log", ".txt", ".tmp", ".lock", ".bak", ".pid",
        ".csv", ".tsv", ".png", ".bmp", ".jpg", ".jpeg", ".webp", ".db",
        ".sqlite", ".sqlite3", ".pending", ".partial", ".done", ".ready",
        ".lease", ".marker", ".sha256", ".md", ".bin", ".flag", ".part",
        ".docx", ".xlsx", ".pptx", ".pdf", ".rtf", ".zip"
    };

    static void CheckEngine(string engine, HashSet<string> pinned)
    {
        var dirs = new Stack<DirectoryInfo>();
        dirs.Push(new DirectoryInfo(engine));
        while (dirs.Count > 0)
        {
            var directory = dirs.Pop();
            FileSystemInfo[] entries;
            try { entries = directory.GetFileSystemInfos(); }
            catch (DirectoryNotFoundException)
            {
                if (directory.FullName == engine) throw;
                continue; // Transient state disappeared. Pinned files are held above.
            }
            foreach (var item in entries)
            {
                if (pinned.Contains(item.FullName)) continue;
                string name = item.Name.ToLowerInvariant();
                if ((item.Attributes & FileAttributes.ReparsePoint) != 0 ||
                    name.TrimEnd('.', ' ') != name || name == "__pycache__" ||
                    name.EndsWith(".local", StringComparison.Ordinal) ||
                    name.EndsWith(".deps.json", StringComparison.Ordinal) ||
                    name.EndsWith(".runtimeconfig.json", StringComparison.Ordinal))
                    throw new InvalidDataException("Unexpected worker entry");
                if (item is DirectoryInfo)
                {
                    // Generated output folders like apps-job-* cannot be named
                    // in a Python import statement. Leave their contents alone.
                    if (!name.Contains("-")) dirs.Push((DirectoryInfo)item);
                }
                else if (!StateTypes.Contains(item.Extension) && name != "stop" && name != "ready")
                    throw new InvalidDataException("Unexpected worker file");
            }
        }
    }

    internal static string Interpreter(BoundTask.LocalFiles guard, string[] pins)
    {
        if (pins == null || (pins.Length != 3 && pins.Length != 5 && pins.Length != 6)) throw new InvalidOperationException();
        string cfg = Path.Combine(Root, "python.path");
        guard.Bind(cfg, false);
        string path = File.ReadAllText(cfg).Trim();
        using (var data = new MemoryStream(Encoding.UTF8.GetBytes(path)))
            if (Zenny.Hash(data) != pins[0]) throw new InvalidDataException();
        Hold(guard, path, pins[1]);
        return path;
    }

    static string Quote(string s)
    {
        // Only command words, absolute paths, IDs and digests are expected.
        if (String.IsNullOrEmpty(s) || s.IndexOfAny(new [] {'"', '\r', '\n', '\0'}) >= 0)
            throw new ArgumentException();
        int trailing = s.Length - s.TrimEnd('\\').Length;
        return "\"" + s + new string('\\', trailing) + "\"";
    }

    internal static Map Invoke(string[] request, bool summary = false)
    {
        bool handoff = request.Length > 0 && request[0] == "handoff";
        if (handoff)
        {
            if (request.Length < 6) throw new ArgumentException();
            switch (request[1])
            {
                case "prepare": case "import": case "verify": case "ack":
                    if (request.Length != 6) throw new ArgumentException();
                    break;
                case "send":
                    if (request.Length > 8) throw new ArgumentException();
                    break;
                case "accept":
                    if (request.Length > 7) throw new ArgumentException();
                    break;
                default: throw new ArgumentException();
            }
        }
        else if (request.Length < 2 || request[0] != "child" ||
                 !(request.Length == 2 && (Queries.Contains(request[1]) ||
                     request[1] == "probe" || request[1] == "notepad-test") ||
                   request.Length == 3 && Plans.Contains(request[1])))
            throw new ArgumentException();

        var pins = Pins();
        using (var guard = new BoundTask.LocalFiles())
        {
            string py = Interpreter(guard, pins);
            int parentCount = 0, childCount = 0;
            string runtime = null;
            bool packagedEngine = false;
            var json = new JavaScriptSerializer();
            if (!handoff)
            {
                if (pins.Length < 5) throw new InvalidOperationException("Worker not bound");
                if (pins.Length == 6 && !System.Text.RegularExpressions.Regex.IsMatch(pins[5], @"\A[a-f0-9]{64}\z"))
                    throw new InvalidDataException("Invalid worker binding");
                string folder = pins.Length == 6 ? "ZennyHarness.Worker-" + pins[5] : "ZennyUniversalAgent";
                runtime = Path.GetFullPath(Path.Combine(Root, "..", folder));
                for (int i = 0; i < Components.Length; i++)
                    Hold(guard, Path.Combine(runtime, Components[i]), pins[i + 2]);
                // Pin the transitive worker inputs for the entire operation,
                // including the interval after the dispatcher's own preflight.
                string engine = Path.Combine(runtime, "engine");
                var pinned = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                for (int i = 0; i < 2; i++)
                {
                    var manifest = json.Deserialize<Map>(File.ReadAllText(Path.Combine(runtime, Components[i])));
                    var files = (Map)manifest["pins"];
                    if (files.Count == 0) throw new InvalidDataException();
                    foreach (var pair in files)
                    {
                        Hold(guard, pair.Key, pair.Value as string);
                        if (pins.Length == 6 && String.Equals(Path.GetDirectoryName(pair.Key), engine,
                            StringComparison.OrdinalIgnoreCase)) pinned.Add(pair.Key);
                    }
                    if (i == 0) parentCount = files.Count;
                    else childCount = files.Count;
                }
                packagedEngine = pinned.Count > 0;
                if (packagedEngine) CheckEngine(engine, pinned);
            }
            var command = new StringBuilder("-I -B -S -X utf8 ");
            command.Append(handoff ? "-" : Quote(Path.Combine(runtime, Components[2])));
            for (int i = 1; i < request.Length; ++i)
            {
                bool file = handoff && (i == 2 || i == (request[1] == "ack" ? 4 : 5));
                command.Append(" " + Quote(file ? Path.GetFullPath(request[i]) : request[i]));
            }
            var info = new ProcessStartInfo(py, command.ToString()) {
                UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = Root,
                RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true,
                StandardOutputEncoding = Encoding.UTF8
            };
            WorkerEnvironment.Apply(info);
            if (packagedEngine) info.EnvironmentVariables["PYTHONDONTWRITEBYTECODE"] = "1";
            using (var p = Process.Start(info))
            {
                var output = p.StandardOutput.ReadToEndAsync();
                p.StandardError.BaseStream.CopyToAsync(Stream.Null);
                if (handoff)
                    using (var program = Assembly.GetExecutingAssembly().GetManifestResourceStream("handoff.py"))
                        program.CopyTo(p.StandardInput.BaseStream);
                p.StandardInput.Close();
                // Only read-only status queries have an outer deadline.
                // The installed dispatcher owns workflow timeouts and receipts.
                if ((summary || (!handoff && request[1] == "reliability-status")) && !p.WaitForExit(30000))
                {
                    try { p.Kill(); } catch (InvalidOperationException) { }
                    throw new TimeoutException();
                }
                p.WaitForExit();
                // The worker may already have committed a change. Lost or
                // truncated output cannot be treated as permission to retry.
                Map result;
                try
                {
                    if (!output.Wait(3000)) throw new IOException();
                    result = json.Deserialize<Map>(output.Result);
                    if (result == null || !(result["status"] is string)) throw new InvalidDataException();
                    if (p.ExitCode != 0 && !handoff)
                    {
                        // The controller deliberately exits 2 for these durable
                        // outcomes. Preserve the receipt so it can be reconciled.
                        switch (result["status"] as string)
                        {
                            case "STOPPED_NO_RETRY": case "PARTIAL_SUPPORTED_SUBSET":
                            case "BLOCKED_RECONCILIATION": case "BLOCKED_NO_RETRY":
                            case "BLOCKED_PENDING_RECEIPT_NO_REPLAY":
                                if (p.ExitCode == 2 && !summary) return result;
                                break;
                        }
                        throw new IOException();
                    }
                }
                catch
                {
                    if (summary) throw;
                    return new Map { {"status","RECONCILE"} };
                }
                if (!summary) return result;
                var state = result.ContainsKey("state") ? result["state"] as Map : null;
                bool verified = p.ExitCode == 0 && "VERIFIED".Equals(result["status"]) && state != null;
                object health, live, mode;
                live = mode = null;
                if (verified)
                {
                    state.TryGetValue("live", out live);
                    if (state.TryGetValue("health", out health) && health is Map)
                        ((Map)health).TryGetValue("state", out mode);
                }
                string worker = false.Equals(live) ? "OFFLINE" : !true.Equals(live) ? "UNVERIFIED" :
                    "IDLE".Equals(mode) ? "LIVE_IDLE_REPORTED" :
                    "BUSY".Equals(mode) ? "LIVE_BUSY_REPORTED" :
                    "READY".Equals(mode) ? "LIVE_READY_REPORTED" : "LIVE_HEALTH_UNCONFIRMED";
                return new Map { {"parent_verified",true}, {"pins",parentCount},
                    {"child_pins",childCount}, {"dedicated",pins.Length == 6}, {"packaged_engine",packagedEngine},
                    {"child_query_verified",verified}, {"worker",worker},
                    {"stopped_reported",verified && "STOPPED".Equals(mode)}, {"entrypoint","harness"} };
            }
        }
    }
}
