using System;
using System.IO;
using System.Text;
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

    static string Render(string html, string output, string content)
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
            child.StandardInput.Close();
            var line = child.StandardOutput.ReadLine();
            child.WaitForExit();
            if (child.ExitCode != 0 || line == null) throw new IOException();
            var row = new JavaScriptSerializer().Deserialize<Map>(line);
            if (!"VERIFIED".Equals(row["status"])) throw new IOException();
            var results = (System.Collections.IList)row["results"];
            return (string)((Map)results[2])["sha256"];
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
        if (File.Exists(file)) return Digest(file) == expected ? "MATCH" : "CONFLICT";
        if (!File.Exists(stage) || Digest(stage) != expected) return "RECONCILE";
        if (inspect) return "STAGED";
        File.Move(stage, file);
        return Digest(file) == expected ? "PUBLISHED" : "CONFLICT";
    }

    internal static Map Run(string source, string dir, string sha256, string format, bool inspect)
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
                string text = Utf8.GetString(File.ReadAllBytes(source)).TrimStart('\uFEFF').Replace("\r\n","\n").Replace('\r','\n');
                if (text.IndexOf('\0') >= 0) throw new InvalidDataException();
                phase = "intent";
                string intent = Path.Combine(dir, "intent.txt");
                string key = "v1 " + format + " " + sha256;
                if (!inspect) WriteOnce(intent, key);
                // Serialize writers before touching pending files. A lost process
                // releases the handle without leaving a stale lock file.
                using (var reader = new StreamReader(new FileStream(intent, FileMode.Open,
                    FileAccess.Read, inspect ? FileShare.Read : FileShare.None), Utf8))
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
                            if (!inspect && File.Exists(Path.Combine(dir,"stop"))) { row["status"] = "STOPPED"; return row; }
                            string result = Publish(dir, "report." + ext, inspect, row, delegate(string stage) {
                                if (ext == "pdf") return Render(html, stage, text);
                                Office.Document(source, stage, false);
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
