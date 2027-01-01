using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;
using Microsoft.Win32.SafeHandles;
using Map = System.Collections.Generic.Dictionary<string, object>;

// One trusted launcher binds one invocation before the MCP conversation.
// The expected hash must come from outside the plan. No model-provided path,
// destination, task label or approval flag is consumed by tools/call.
internal sealed class BoundTask
{
    readonly Map plan;
    readonly string operation;
    readonly string edgeClaim;
    int consumed;

    static string Value(Map m, string key)
    {
        object v;
        if (!m.TryGetValue(key, out v) || String.IsNullOrEmpty(v as string))
            throw new ArgumentException();
        return (string)v;
    }

    static void Pin(string digest)
    {
        if (!Regex.IsMatch(digest, @"\A[a-f0-9]{64}\z")) throw new ArgumentException();
    }

    internal BoundTask(string file, string expected)
    {
        Pin(expected);
        byte[] data;
        using (var guard = new LocalFiles())
        {
            guard.Bind(file, false);
            data = File.ReadAllBytes(file);
        }
        using (var stream = new MemoryStream(data))
            if (Zenny.Hash(stream) != expected) throw new InvalidDataException();
        plan = new JavaScriptSerializer().Deserialize<Map>(new UTF8Encoding(false, true).GetString(data));
        if (plan == null) throw new ArgumentException();
        operation = Value(plan, "operation");
        if (operation == "copy" && plan.Count == 4)
        {
            Pin(Value(plan, "sha256"));
            Value(plan, "source");
            Value(plan, "target");
        }
        else if (operation == "edge" && plan.Count == 3)
        {
            Value(plan, "destination");
            edgeClaim = Path.Combine(Path.GetDirectoryName(file), ".zh-edge-" + expected + ".claim");
            var steps = plan["steps"] as IList;
            if (steps == null || steps.Count == 0) throw new ArgumentException();
            foreach (var entry in steps)
            {
                var step = entry as Map;
                if (step == null) throw new ArgumentException();
                switch (Value(step, "op"))
                {
                    case "upload":
                        Pin(Value(step, "sha256"));
                        Value(step, "source");
                        break;
                    case "open": case "check": case "wait": case "fill":
                    case "toggle": case "click": case "scroll": break;
                    default: throw new ArgumentException();
                }
            }
        }
        else throw new ArgumentException();
    }

    internal object Execute()
    {
        // Consume before dispatch, including when the caller loses the reply.
        if (Interlocked.Exchange(ref consumed, 1) != 0)
            return Mcp.Result(new { status = "RECONCILE" }, true);
        using (var guard = new LocalFiles())
        {
            if (operation == "copy")
            {
                string source = Value(plan, "source"), target = Value(plan, "target");
                guard.Bind(source, false);
                guard.Bind(target, true);
                Zenny.Copy(source, target, Value(plan, "sha256"), guard);
                return Mcp.Result(new { status = "VERIFIED" }, false);
            }
            foreach (Map step in (IList)plan["steps"])
                if (Value(step, "op") == "upload") guard.Bind(Value(step, "source"), false);

            // A new stdio process may be a reconnect after losing the first
            // reply. Claim the reviewed bytes before Edge sees the plan.
            // Keep even an empty or partial marker: it is never proof of
            // delivery. Copy already checks existing bytes without rewriting.
            try
            {
                guard.Bind(edgeClaim, true);
                using (var claim = new FileStream(edgeClaim, FileMode.CreateNew, FileAccess.Write,
                    FileShare.Read, 4096, FileOptions.WriteThrough))
                {
                    claim.WriteByte(1);
                    claim.Flush(true);
                }
            }
            catch (IOException)
            {
                return Mcp.Result(new { status = "RECONCILE" }, true);
            }
            catch (UnauthorizedAccessException)
            {
                return Mcp.Result(new { status = "RECONCILE" }, true);
            }

            // Send the pinned task on the private pipe, never on argv.
            using (var child = Browser.Start(false, true))
            {
                if (child == null) return Mcp.Result(new { status = "NODE_UNAVAILABLE" }, true);
                byte[] message = Encoding.UTF8.GetBytes(Zenny.Json(plan) + "\n");
                child.StandardInput.BaseStream.Write(message, 0, message.Length);
                child.StandardInput.Close();
                var line = child.StandardOutput.ReadLine();
                child.WaitForExit();
                bool ok = child.ExitCode == 0 && line == "VERIFIED";
                return Mcp.Result(new { status = ok ? "VERIFIED" : "RECONCILE" }, !ok);
            }
        }
    }

    // In this narrow mode use local drive paths only. Retain handles that deny
    // rename/deletion through the operation. Reject reparse points at each
    // component instead of accepting a good hash through an unexpected link.
    internal sealed class LocalFiles : IDisposable
    {
        readonly List<SafeFileHandle> held = new List<SafeFileHandle>();
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        static extern SafeFileHandle CreateFile(string file, uint access, uint share, IntPtr security,
            uint disposition, uint flags, IntPtr template);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        static extern uint GetFinalPathNameByHandle(SafeFileHandle file, StringBuilder name, uint length, uint flags);

        internal void Bind(string file, bool output)
        {
            if (!Regex.IsMatch(file, @"\A[A-Za-z]:\\") || file.IndexOf(':', 2) >= 0 ||
                Path.GetFullPath(file) != file || new DriveInfo(file.Substring(0, 3)).DriveType != DriveType.Fixed)
                throw new ArgumentException();
            string current = file.Substring(0, 3);
            var parts = file.Substring(3).Split('\\');
            for (int i = 0; i < parts.Length; i++)
            {
                bool last = i == parts.Length - 1;
                string part = parts[i];
                if (part == "" || part.TrimEnd(' ', '.') != part ||
                    Regex.IsMatch(part, @"\A(CON|NUL|AUX|PRN|COM[0-9¹²³]|LPT[0-9¹²³])(?:\.|\z)",
                        RegexOptions.IgnoreCase | RegexOptions.CultureInvariant))
                    throw new ArgumentException();
                current = Path.Combine(current, part);
                // OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS | OPEN_REPARSE_POINT.
                var handle = CreateFile(current, last ? 0x80000000u : 0x81u, last ? 1u : 3u, IntPtr.Zero, 3, 0x02200000, IntPtr.Zero);
                if (handle.IsInvalid)
                {
                    int err = Marshal.GetLastWin32Error();
                    handle.Dispose();
                    if (last && output && err == 2) return;
                    throw new IOException();
                }
                held.Add(handle);
                var actual = new StringBuilder(1024);
                uint n = GetFinalPathNameByHandle(handle, actual, (uint)actual.Capacity, 0);
                var attrs = File.GetAttributes(current);
                if (n == 0 || n >= actual.Capacity || !String.Equals(actual.ToString(), @"\\?\" + current, StringComparison.OrdinalIgnoreCase) ||
                    (attrs & FileAttributes.ReparsePoint) != 0 || ((attrs & FileAttributes.Directory) != 0) == last)
                    throw new IOException();
            }
        }

        public void Dispose()
        {
            foreach (var h in held) h.Dispose();
        }
    }
}
