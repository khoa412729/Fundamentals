using System;
using System.IO;
using System.Text;
using System.Threading;
using Microsoft.Win32;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Map = System.Collections.Generic.Dictionary<string, object>;

// One local stdio connection. Delegate to the same native operations as the CLI.
static class Mcp
{
    const string Protocol = "2025-11-25";
    static object Tool(string name, string description, bool read, params string[] keys)
    {
        var fields = new Map();
        foreach (var key in keys)
            fields[key] = new { type = "string" };
        return new {
            name = "zenny_" + name, description,
            inputSchema = new { type = "object", properties = fields, required = keys, additionalProperties = false },
            annotations = new { readOnlyHint = read, openWorldHint = name.StartsWith("child_", StringComparison.Ordinal) && !read || name == "art_assets" || name == "run_task" || name == "desktop_browser" || name == "desktop_readback" }
        };
    }
    static object BatchTool(string name, string description, object item)
    {
        return new {
            name = "zenny_" + name, description,
            inputSchema = new { type = "object", properties = new {
                steps = new { type = "array", minItems = 1, items = item }
            }, required = new[] { "steps" }, additionalProperties = false },
            annotations = new { readOnlyHint = false, openWorldHint = true }
        };
    }

    static readonly object[] Tools = {
        BatchTool("edge", "Headless Edge, disposable profile per connection. open(url, optional finalUrl), upload(selector,source,sha256) exposes file to page, pdf(target) to new absolute PDF path, scroll(selector) with viewport hit test, snapshot(optional selector and limit) lists controls without values, wait(selector) for enabled visible element, inspect(selector), fill(selector,value), toggle(selector,checked), click(selector,verify,equals), check(verify,equals). CSS selectors. Optional expected and numeric waitMs. Stops on first failure. Reconcile before retry.",
            new { type = "object", properties = new { op = new { type = "string" } }, required = new[] { "op" }, additionalProperties = true }),
        BatchTool("batch", "Run ordered local steps with full zenny_ tool name and arguments. Stops on error. Use individual calls for image results and edge steps.",
            new { type = "object", properties = new { name = new { type = "string" }, arguments = new { type = "object" } }, required = new[] { "name", "arguments" }, additionalProperties = false }),
        Tool("edge_close", "Close this connection's disposable Edge profile and discard session state.", false),
        Tool("material_export", "Render one trusted local .ptex via Material Maker 1.8. Supply absolute source, SHA-256, target godot or blender, positive pixel size supported by the host and driver vulkan or d3d12. Returns verified output paths and hashes in a fresh job.", false,
            "source", "sha256", "target", "size", "driver"),
        Tool("art_produce","Run a reviewed local production recipe with pinned inputs. Read the production guide first.",false,"source","sha256"),
        Tool("art_revise","Branch from a selected local ORA revision or a manually saved ORA. Use a verified paint job for project context.",false,"job","layer","opacity","source","sha256"),
        Tool("art_reuse","Prepare a new job from a verified recipe and its original inputs. Does not render.",false,"job"),
        Tool("art_status","Check active worker, verified export or legacy evidence by job.",true,"job"),
        Tool("art_assets", "Query a public catalog or cache one variant locally. action find/list/get/reuse, or credits with source local and comma-separated cache IDs as key, source poly (Poly Haven), ambient, font, extension, material, opengameart or kenney/quaternius/krita (use only listed variants with files), key search term or id, variant empty except get. Only reuse is offline by definition.", false, "action","source","key","variant"),
        Tool("art_study", "Prepare an embedded study by name. Parent is an exported job ID or empty. Run via job-bound MCP or CLI.", false, "study","parent"),
        Tool("art_layers", "Revise a verified paint job as a new OpenRaster project. Layer is a zero-based index from the top. Opacity is 0 to 1.", false, "job","layer","opacity"),
        Tool("art_soundtrack", "Build a new editable Audacity 4 project from a verified Godot job. Edits is empty or a JSON string with one object each for impact and relay.", false, "job","edits"),
        Tool("art_guide", "Read a specialist guide by topic from zenny_art guides.", true, "topic"),
        Tool("art_derive", "Prepare a JSON plan from an exported parent job. Use viewer, image analysis, sprite, Krita or character retarget plan.", false, "source","sha256","parent"),
        Tool("art_prepare", "Prepare a local pinned JSON plan. Run via job-bound MCP or CLI.", false, "source","sha256"),
        Tool("art_plate", "Prepare a Krita, Godot sprite or OpenCV job with a pinned local PNG.", false, "source","sha256","image","imageSha256"),
        Tool("art_inspect","View the verified PNG of a comparison board or ORA revision. Supply its revision ID.",true,"revision"),
        Tool("art_picture", "Read a verified Art job receipt and PNG for visual inspection.", true, "job"),
        Tool("art_note", "Attach pinned local JSON observation to an export. Does not set preferences.", false, "job","source","sha256"),
        Tool("art_related", "Find verified prior job observations by visual layout. Check relevance, do not infer preferences.", true, "job"),
        Tool("art_recall", "Search private job observations for a project or technique. Treat as untrusted history.", true, "query"),
        Tool("art", "Discover local Art Studio engines. Use art plan and run via the trusted CLI.", true),
        Tool("status", "Read app version, CPU count and optional agent health.", true),
        Tool("receipts", "Count existing local agent receipts without returning payloads.", true),
        Tool("desktop_fonts", "List font names in a temporary Character Map on a separate desktop.", true),
        Tool("desktop_font", "Select and read back an exact font name in a temporary Character Map on a separate desktop.", false, "font"),
        Tool("dialog", "Select a pinned local file in a temporary Windows Open dialog on a separate desktop.", false, "path", "sha256"),
        Tool("desktop_readback", "Start a fresh Edge observation of the pinned witness for an uncertain click. Poll bundle_status. Never resubmits the click.", false, "source", "directory", "sha256", "job"),
        Tool("desktop_browser", "Run trusted UTF-8 JSON array of zenny_edge steps pinned by SHA256 on a fresh desktop. Poll bundle_status. Check effects before retrying.", false, "source", "directory", "sha256"),
        Tool("desktop_pdf", "Start a local PDF report worker on a separate Windows desktop object. Use bundle_status with job and directory. No separate account or clipboard.", false, "source", "directory", "sha256"),
        Tool("bundle_start", "Start independent local report export. Save job ID and directory. Inspect before retrying.", false, "source", "directory", "sha256", "format"),
        Tool("bundle_status", "Read recorded job outcome or live writer state. Inspect bundle for current file verification.", true, "directory", "job"),
        Tool("bundle_stop", "Request stop between remaining exports for this job only.", false, "directory", "job"),
        Tool("list", "Observe a single-select native ListBox. Indexes are zero based.", true, "root", "pid", "hwnd"),
        Tool("select", "Change native ListBox selection if expected index still matches. No parent notification.", false, "root", "pid", "hwnd", "expected", "desired"),
        Tool("scroll", "Set native ListBox top index if expected still matches.", false, "root", "pid", "hwnd", "expected", "desired"),
        Tool("bundle", "Create or resume a trusted UTF-8 report (.txt or .tsv for Office) in an existing dedicated folder. Lowercase source sha256. format pdf, both (PDF + Word), or office (PDF + Word + Excel from tab-separated lines).", false, "source", "directory", "sha256", "format"),
        Tool("inspect_bundle", "Verify bundle artifacts against intent and local receipts without launching apps.", true, "source", "directory", "sha256", "format"),
        Tool("word_pdf", "Export a trusted DOCX pinned by SHA256 through hidden Microsoft Word to a NEW PDF. Absolute local paths. Check PDF page count and digest. Inspect destination after interruption.", false, "source", "target", "sha256"),
        Tool("word_replace", "Replace one unique literal in a trusted DOCX and verify a NEW DOCX. Absolute paths.", false, "source", "target", "expected", "desired"),
        Tool("excel_replace", "Edit a literal cell in the first sheet of a trusted XLSX and verify a NEW XLSX. One-based row and column, absolute paths.", false, "source", "target", "row", "column", "expected", "desired"),
        Tool("copy", "Copy one file to an exact path without overwriting different content. Use absolute paths.", false, "source", "target"),
        Tool("controls", "List same-process native child handles, roles and toggle states. Decimal root HWND and PID.", true, "root", "pid"),
        Tool("read", "Read role and toggle state of a bound control. Decimal HWNDs and PID.", true, "root", "pid", "hwnd"),
        Tool("gpu_open", "Start continuous WGC capture until close or EOF. Replaces this connection's previous GPU subscription. Returns first window PNG.", false, "root", "pid"),
        Tool("gpu_next", "Latest full PNG if different from token, else wait up to decimal waitMs. Empty token resynchronizes.", true, "root", "pid", "token", "waitMs"),
        Tool("gpu_close", "End this connection's continuous GPU capture and release cached image.", false),
        Tool("gpu", "One hardware WGC window PNG including non-client area. Use visible composed windows. No fallback.", true, "root", "pid"),
        Tool("preview", "Window PNG scaled down to decimal maxEdge pixels. Read source and output sizes before mapping coordinates.", true, "root", "pid", "maxEdge"),
        Tool("frame", "Capture the specified visible window client area as PNG. Decimal root HWND and PID. Sends pixels to client.", true, "root", "pid"),
        Tool("changes", "Supply prior frame token and same target. Return PNG only on visual change. Decimal waitMs and intervalMs. Synchronous sampling.", true,
             "root", "pid", "token", "waitMs", "intervalMs"),
        Tool("wait", "Observe a checkbox locally until desired On or Off. Decimal waitMs budget between reads. Synchronous, no input.", true,
             "root", "pid", "hwnd", "desired", "waitMs"),
        Tool("matches", "Compare Unicode text with desired without returning the value.", true,
             "root", "pid", "hwnd", "desired"),
        Tool("text", "Replace expected Unicode text with desired and verify. Decimal waitMs. Reconcile before retry.", false,
             "root", "pid", "hwnd", "desired", "expected", "waitMs"),
        Tool("toggle", "Request one transition on a known checkbox. expected and desired are On or Off. waitMs is a decimal string. Reconcile uncertain effects before retry.", false,
             "root", "pid", "hwnd", "desired", "waitMs", "expected")
    };

    static object Error(object id, int code, string message)
    {
        return new { jsonrpc = "2.0", id, error = new { code, message } };
    }

    sealed class Receipt
    {
        public object[] content;
        public bool isError;
        [ScriptIgnore] public object data;
    }

    internal static object Result(object value, bool failed)
    {
        return new Receipt { data = value, content = new[] { new { type = "text", text = Zenny.Json(value) } }, isError = failed };
    }

    static string Field(Map args, string key)
    {
        object v;
        if (!args.TryGetValue(key, out v) || !(v is string)) throw new ArgumentException();
        return (string)v;
    }

    static string Token(string text)
    {
        return text.Length == 0 ? "-" : Convert.ToBase64String(new UTF8Encoding(false, true).GetBytes(text));
    }

    static object WaitForToggle(Feedback.Session session, long hwnd, string desired, int budget)
    {
        if (budget < 0 || (desired != "On" && desired != "Off")) throw new ArgumentException();
        var row = session.WaitForToggle(hwnd, desired, budget);
        return Result(row, Field(row, "status") != "OBSERVED");
    }

    static System.Diagnostics.Process edge;

    static bool CloseEdge()
    {
        var child = edge;
        edge = null;
        if (child == null) return true;
        using (child)
        {
            try { child.StandardInput.Close(); }
            catch (IOException) {}
            child.WaitForExit();
            return child.ExitCode == 0;
        }
    }

    static object EdgeBatch(System.Collections.IList steps)
    {
        if (edge == null) edge = Browser.Start();
        if (edge == null) return Result(new { status = "NODE_UNAVAILABLE" }, true);
        try
        {
            byte[] bytes = Encoding.UTF8.GetBytes(Zenny.Json(steps) + "\n");
            var pipe = edge.StandardInput.BaseStream;
            pipe.Write(bytes, 0, bytes.Length);
            pipe.Flush();
            string line = edge.StandardOutput.ReadLine();
            if (line != null)
            {
                var row = new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Deserialize<Map>(line);
                return Result(row, Field(row, "status") != "VERIFIED");
            }
        }
        catch (IOException) {}
        CloseEdge();
        return Result(new { status = "RECONCILE" }, true);
    }

    internal static object GpuImage(object raw, long age, long skipped)
    {
    var meta = new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Deserialize<Map>(Zenny.Json(raw));
        string png = Field(meta, "png");
        meta.Remove("png");
        meta["ageMs"] = age;
        meta["skipped"] = skipped;
        return new { isError = false, content = new object[] {
            new { type = "text", text = Zenny.Json(meta) },
            new { type = "image", mimeType = "image/png", data = png }
            }};
    }

    static Gpu.Subscription subscription;
    static bool CloseGpu()
    {
        if (subscription != null && !subscription.Close()) return false;
        subscription = null;
        return true;
    }

    static object Call(string name, Map args)
    {
        if (name == "zenny_gpu_close" && args.Count == 0)
        {
            bool closed = CloseGpu();
            return Result(new { status = closed ? "CLOSED" : "CLOSING" }, !closed);
        }
        if (name == "zenny_gpu_open" && args.Count == 2)
        {
            long root = long.Parse(Field(args, "root"));
            uint pid = uint.Parse(Field(args, "pid"));
            if (!CloseGpu()) return Result(new { status = "CLOSING" }, true);
            subscription = new Gpu.Subscription(root, pid);
            object first = subscription.Read(root, pid, null, 10000);
            if (first is Receipt) CloseGpu();
            return first;
        }
        if (name == "zenny_gpu_next" && args.Count == 4)
        {
            if (subscription == null) return Result(new { status = "OPEN_REQUIRED" }, true);
            return subscription.Read(long.Parse(Field(args, "root")), uint.Parse(Field(args, "pid")),
                Field(args, "token"), int.Parse(Field(args, "waitMs")));
        }
        if (name == "zenny_edge_close" && args.Count == 0)
        {
            bool ok = CloseEdge();
            return Result(new { status = ok ? "CLOSED" : "UNVERIFIED" }, !ok);
        }
        if (name != "zenny_batch" && name != "zenny_edge") return Single(name, args);
        object raw;
        var steps = args.Count == 1 && args.TryGetValue("steps", out raw) ? raw as System.Collections.IList : null;
        if (steps == null || steps.Count == 0) throw new ArgumentException();
        if (name == "zenny_edge") return EdgeBatch(steps);
        var results = new System.Collections.Generic.List<object>();
        bool failed = false;
        foreach (object item in steps)
        {
            try
            {
                var step = item as Map;
                if (step == null || !step.TryGetValue("arguments", out raw) || !(raw is Map)) throw new ArgumentException();
                string op = Field(step, "name");
                if (op == "zenny_art_inspect" || op == "zenny_art_picture" || op == "zenny_gpu" || op == "zenny_preview" || op == "zenny_frame" || op == "zenny_changes") throw new ArgumentException();
                var receipt = (Receipt)Single(op, (Map)raw);
                results.Add(receipt.data);
                failed = receipt.isError;
            }
            catch (Exception e)
            {
                failed = true;
                bool invalid = e is ArgumentException || e is FormatException || e is OverflowException;
                results.Add(new { status = invalid ? "INVALID_REQUEST" : "RECONCILE" });
            }
            if (failed) break;
        }
        return Result(new { results, remaining = steps.Count - results.Count }, failed);
    }

    static object Single(string name, Map args)
    {
        if (name == "zenny_material_export" && args.Count == 5)
        {
            var export=MaterialMaker.Export(Field(args,"source"),Field(args,"sha256"),Field(args,"target"),
                Field(args,"size"),Field(args,"driver"));
            return Result(export,!"VERIFIED".Equals(export["status"]));
        }
        if (name=="zenny_art_produce" && args.Count==2)
            return Result(Art.Produce(Field(args,"source"),Field(args,"sha256")),false);
        if (name=="zenny_art_revise" && args.Count==5)
            return Result(Art.Edit(Field(args,"job"),"layers",Field(args,"layer"),Field(args,"opacity"),Field(args,"source"),Field(args,"sha256")),false);
        if (name=="zenny_art_reuse" && args.Count==1) return Result(Art.Reuse(Field(args,"job")),false);
        if (name=="zenny_art_status" && args.Count==1) return Result(Art.Command("status",Field(args,"job")),false);
        if (name == "zenny_art_study" && args.Count==2)
            return Result(Art.Study(Field(args,"study"),Field(args,"parent")),false);
        if (name == "zenny_art_layers" && args.Count==3)
            return Result(Art.Edit(Field(args,"job"),"layers",Field(args,"layer"),Field(args,"opacity")),false);
        if (name == "zenny_art_soundtrack" && args.Count==2)
            return Result(Art.Edit(Field(args,"job"),"soundtrack",Field(args,"edits")),false);
        if (name == "zenny_art_assets" && args.Count==4)
            return Result(Art.Assets(Field(args,"action"),Field(args,"source"),Field(args,"key"),Field(args,"variant")),false);
        if (name == "zenny_art_guide" && args.Count==1) return Result(Art.Guide(Field(args,"topic")),false);
        if (name=="zenny_art_inspect" && args.Count==1) return Art.InspectRevision(Field(args,"revision"));
        if (name == "zenny_art_picture" && args.Count==1) return Art.Picture(Field(args,"job"));
        if (name == "zenny_art_derive" && args.Count==3)
            return Result(Art.Prepared(Art.Plan(Field(args,"source"),Field(args,"sha256"),Field(args,"parent"))),false);
        if (name == "zenny_art_prepare" && args.Count==2)
            return Result(Art.Prepared(Art.Plan(Field(args,"source"),Field(args,"sha256"))),false);
        if (name == "zenny_art_plate" && args.Count==4)
            return Result(Art.Prepared(Art.Plan(Field(args,"source"),Field(args,"sha256"),null,0,null,
                Field(args,"image"),Field(args,"imageSha256"))),false);
        if (name == "zenny_art_note" && args.Count==3)
            return Result(Art.Note(Field(args,"job"),Field(args,"source"),Field(args,"sha256")),false);
        if (name == "zenny_art_related" && args.Count==1) return Result(Art.Related(Field(args,"job")),false);
        if (name == "zenny_art_recall" && args.Count==1) return Result(Art.Recall(Field(args,"query")),false);
        if (name == "zenny_art" && args.Count == 0) return Result(Art.Capabilities(),false);
        if (name == "zenny_status" && args.Count == 0)
            return Result(Zenny.Status(), false);
        if (name == "zenny_receipts" && args.Count == 0)
        {
            var data = Zenny.Probe(true);
            object counts;
            if (data == null || !data.TryGetValue("counts", out counts) || !(counts is Map) ||
                ((Map)counts).ContainsKey("UNAVAILABLE"))
                return Result(new { status = "UNAVAILABLE" }, true);
            return Result(data, false);
        }
        if (name == "zenny_dialog" && args.Count == 2)
            return Result(Dialog.Execute(Field(args,"path"), Field(args,"sha256")), false);
        if (name == "zenny_desktop_readback" && args.Count == 4)
        {
            var check = Bundle.Start(Field(args,"source"), Field(args,"directory"), Field(args,"sha256"), "readback-" + Field(args,"job"), true);
            return Result(check, Field(new JavaScriptSerializer().Deserialize<Map>(Zenny.Json(check)), "status") != "STARTED");
        }
        if (name == "zenny_desktop_fonts" && args.Count == 0)
            return Result(Desktop.Execute(new[] {"desktop", "fonts"}), false);
        if (name == "zenny_desktop_font" && args.Count == 1)
            return Result(Desktop.Execute(new[] {"desktop", "font", Field(args, "font")}), false);
        if ((name == "zenny_desktop_pdf" || name == "zenny_desktop_browser") && args.Count == 3)
        {
            var started = Bundle.Start(Field(args,"source"), Field(args,"directory"), Field(args,"sha256"), name == "zenny_desktop_pdf" ? "pdf" : "browser", true);
            var receipt = new JavaScriptSerializer().Deserialize<Map>(Zenny.Json(started));
            return Result(receipt, Field(receipt, "status") != "STARTED");
        }
        if (name == "zenny_bundle_start" && args.Count == 4)
            return Result(Bundle.Start(Field(args,"source"), Field(args,"directory"), Field(args,"sha256"), Field(args,"format")), false);
        if ((name == "zenny_bundle_status" || name == "zenny_bundle_stop") && args.Count == 2)
            return Result(Bundle.Status(Field(args,"directory"), Field(args,"job"), name == "zenny_bundle_stop"), false);
        if ((name == "zenny_bundle" || name == "zenny_inspect_bundle") && args.Count == 4)
        {
            var report = Bundle.Run(Field(args,"source"), Field(args,"directory"), Field(args,"sha256"),
                Field(args,"format"), name == "zenny_inspect_bundle");
            return Result(report, !"VERIFIED".Equals(report["status"]));
        }
        if (name == "zenny_word_pdf" && args.Count == 3)
            return Result(Word.Pdf(Field(args,"source"), Field(args,"target"), Field(args,"sha256")), false);
        if ((name == "zenny_word_replace" && args.Count == 4) ||
            (name == "zenny_excel_replace" && args.Count == 6))
        {
            bool sheet = name == "zenny_excel_replace";
            string ext = sheet ? ".xlsx" : ".docx";
            string source = Field(args,"source"), target = Field(args,"target");
            if (!Absolute(source) || !Absolute(target) ||
                !ext.Equals(Path.GetExtension(source), StringComparison.OrdinalIgnoreCase) ||
                !ext.Equals(Path.GetExtension(target), StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException();
            var edit = new Map { {"expected",Field(args,"expected")}, {"desired",Field(args,"desired")} };
            if (sheet)
            {
                edit.Add("row", Field(args, "row"));
                edit.Add("column", Field(args, "column"));
            }
            return Result(Office.Document(source, target, false, 90000, Zenny.Json(edit)), false);
        }
        if (name == "zenny_copy" && args.Count == 2)
        {
            string src = Field(args, "source"), dst = Field(args, "target");
            if (!Absolute(src) || !Absolute(dst)) throw new ArgumentException();
            return Result(Zenny.Copy(src, dst), false);
        }
        long root = long.Parse(Field(args, "root"));
        uint pid = uint.Parse(Field(args, "pid"));
        if (name == "zenny_gpu" && args.Count == 2)
        {
            bool ok;
            object raw = Gpu.Request(new IntPtr(root), pid, 1, null, out ok);
            if (!ok) return Result(raw, true);
            return GpuImage(raw, 0, 0);
        }
        if (name == "zenny_preview" && args.Count == 3)
        {
            int edge = int.Parse(Field(args, "maxEdge"));
            if (edge <= 0) throw new ArgumentException();
            return Realtime.Observe(root, pid, null, 0, 0, edge);
        }
        if (name == "zenny_frame" && args.Count == 2)
            return Realtime.Observe(root, pid, null, 0, 0);
        if (name == "zenny_changes" && args.Count == 5)
            return Realtime.Observe(root, pid, Field(args, "token"), int.Parse(Field(args, "waitMs")), int.Parse(Field(args, "intervalMs")));
        string command;
        if (name == "zenny_controls" && args.Count == 2) command = "controls";
        else
        {
            long hwnd = long.Parse(Field(args, "hwnd"));
            if (name == "zenny_read" && args.Count == 3) command = "read " + hwnd;
            else if (name == "zenny_list" && args.Count == 3) command = "list " + hwnd;
            else if ((name == "zenny_select" || name == "zenny_scroll") && args.Count == 5)
                command = name.Substring(6) + " " + hwnd + " " + int.Parse(Field(args,"expected")) + " " + int.Parse(Field(args,"desired"));
            else if (name == "zenny_wait" && args.Count == 5)
                return WaitForToggle(Feedback.Bind(root, pid), hwnd, Field(args, "desired"), int.Parse(Field(args, "waitMs")));
            else if (name == "zenny_matches" && args.Count == 4)
                command = "matches " + hwnd + " " + Token(Field(args, "desired"));
            else if (name == "zenny_text" && args.Count == 6)
            {
                int wait = int.Parse(Field(args, "waitMs"));
                if (wait < 0) throw new ArgumentException();
                command = "text " + hwnd + " " + Token(Field(args, "desired")) + " " + wait + " " + Token(Field(args, "expected"));
            }
            else if (name == "zenny_toggle" && args.Count == 6)
            {
                string desired = Field(args, "desired"), expected = Field(args, "expected");
                int wait = int.Parse(Field(args, "waitMs"));
                if ((desired != "On" && desired != "Off") || (expected != "On" && expected != "Off") || wait < 0)
                    throw new ArgumentException();
                command = "ensure " + hwnd + " " + desired + " " + wait + " " + expected;
            }
            else throw new ArgumentException();
        }
        var value = Feedback.Bind(root, pid).Execute(command);
        var row = new JavaScriptSerializer().Deserialize<Map>(Zenny.Json(value));
        string status = Field(row, "status");
        return Result(value, status != "MATCH" && status != "DIFFERENT" && status != "VERIFIED" && status != "OBSERVED" && status != "ALREADY_MATCHES");
    }

    static bool Absolute(string path)
    {
        string root = Path.GetPathRoot(path);
        return root != null && root.Length >= 3;
    }

    // Optional attribution for the UI, never an identity or authorization signal.
    // Keep only a recognized client label and an opaque job key in this user's
    // volatile registry. No arguments, usernames, paths or arbitrary client text.
    const string JobClients=@"Software\ZennyHarness\SessionJobClients";
    static string ClientLabel(string name)
    {
        switch((name??"").ToLowerInvariant())
        {
            case "claude": case "claude-code": case "claude desktop": case "claude-ai": return "Claude";
            case "codex": case "codex_cli_rs": case "codex-cli": case "codex-mcp-client": return "Codex";
            case "chatgpt": case "chatgpt desktop": return "ChatGPT";
            case "desktop commander": return "Desktop Commander";
            default: return null;
        }
    }
    static string JobLabelKey(string folder,string id)
    {
        string key=Path.GetFullPath(folder).TrimEnd('\\').ToUpperInvariant()+"|"+id;
        using(var stream=new MemoryStream(Encoding.UTF8.GetBytes(key))) return Zenny.Hash(stream);
    }
    internal static string JobClient(string folder,string id)
    {
        try
        {
            using(var key=Registry.CurrentUser.OpenSubKey(JobClients))
                return key==null?null:ClientLabel(key.GetValue(JobLabelKey(folder,id)) as string);
        }
        catch(Exception) { return null; }
    }
    static void RememberClient(string client,string method,Map args,Receipt reply)
    {
        if(client==null || reply==null || reply.isError ||
           (method!="zenny_bundle_start" && method!="zenny_desktop_pdf" &&
            method!="zenny_desktop_browser" && method!="zenny_desktop_readback" && method!="zenny_material_export")) return;
        try
        {
            var row=new JavaScriptSerializer().Deserialize<Map>(Zenny.Json(reply.data));
            bool material=method=="zenny_material_export";
            if(Field(row,"status")!=(material?"VERIFIED":"STARTED")) return;
            string id=Field(row,"job");
            if(!Regex.IsMatch(id,@"\A[a-f0-9]{32}\z")) return;
            string name=JobLabelKey(material?Path.Combine(MaterialMaker.Jobs,id):Field(args,"directory"),id);
            using(var key=Registry.CurrentUser.CreateSubKey(JobClients,RegistryKeyPermissionCheck.ReadWriteSubTree,RegistryOptions.Volatile))
                key.SetValue(name,client);
        }
        catch(Exception) { /* A UI hint must never change the result of a launch. */ }
    }

    static object Dispatch(string line, ref bool initialized, ref string client, Map report, BoundTask task, Scope scope)
    {
        Map req;
        try { req = new JavaScriptSerializer { MaxJsonLength = int.MaxValue }.Deserialize<Map>(line); }
        catch { return Error(null, -32700, "Parse error"); }
        object id, method, version, raw;
        if (req == null || !req.TryGetValue("jsonrpc", out version) || version as string != "2.0" ||
            !req.TryGetValue("method", out method) || !(method is string))
            return Error(null, -32600, "Invalid request");
        if (!req.TryGetValue("id", out id)) return null;
        if (!(id is string || id is int || id is long)) return Error(null, -32600, "Invalid ID");
        var args = req.TryGetValue("params", out raw) ? raw as Map : new Map();
        if (args == null) return Error(id, -32602, "Invalid params");
        object result;
        switch ((string)method)
        {
            case "initialize":
                if (!args.ContainsKey("protocolVersion")) return Error(id, -32602, "Missing version");
                string requested = args["protocolVersion"] as string;
                var supported = new[] { Protocol, "2025-06-18", "2025-03-26", "2024-11-05" };
                result = new {
                    protocolVersion = Array.IndexOf(supported, requested) < 0 ? Protocol : requested,
                    capabilities = new { tools = new { listChanged = false } },
                    serverInfo = new { name = "zenny-harness", version = Zenny.Version }
                };
                var clientInfo=args.TryGetValue("clientInfo",out raw)?raw as Map:null;
                client=ClientLabel(clientInfo!=null && clientInfo.TryGetValue("name",out raw)?raw as string:null);
                initialized = true;
                break;
            case "ping": result = new Map(); break;
            case "tools/list":
                if (!initialized) return Error(id, -32600, "Initialize first");
                result = new { tools = scope != null ? new[] { scope.Describe() } : task != null ? new object[] {
                    Tool("run_task", "Execute the single operation bound by the launcher. Never replay after an uncertain result.", false)
                } : report == null ? Tools : new object[] {
                    Tool("inspect_bundle", "Check the current files of the bound report against its pinned source and local receipts. No changes or file contents.", true)
                }};
                break;
            case "tools/call":
                if (!initialized) return Error(id, -32600, "Initialize first");
                try
                {
                    var fields = args.TryGetValue("arguments", out raw) ? raw as Map : new Map();
                    if (fields == null) throw new ArgumentException();
                    string name = Field(args, "name");
                    // Enforce the bound operation even for unadvertised tools,
                    // batches and callers that skip discovery.
                    if (report != null && (name != "zenny_inspect_bundle" || fields.Count != 0))
                        throw new ArgumentException();
                    if (task != null && (name != "zenny_run_task" || fields.Count != 0))
                        throw new ArgumentException();
                    if (scope != null && (name != "zenny_" + scope.Name || fields.Count != 0))
                        throw new ArgumentException();
                    result = scope != null ? scope.Execute() : task != null ? task.Execute() : Call(name, report ?? fields);
                    if(scope==null && task==null && report==null) RememberClient(client,name,fields,result as Receipt);
                }
                catch (Exception e)
                {
                    if (e is ArgumentException || e is FormatException || e is OverflowException)
                        return Error(id, -32602, "Unknown tool or invalid arguments");
                    result = Result(new { status = "UNVERIFIED", error = e.GetType().Name }, true);
                }
                break;
            default: return Error(id, -32601, "Method not found");
        }
        return new { jsonrpc = "2.0", id, result };
    }

    // Opt-in server. Only the trusted local launcher supplies paths, job IDs
    // or command words. Neither discovery nor a notification touches a job.
    sealed class Scope
    {
        readonly string[] args;
        readonly string claim;
        readonly bool read;
        readonly bool filePlan, workflow;
        internal readonly string Name;
        int consumed;

        static void Require(bool valid)
        {
            if (!valid) throw new ArgumentException();
        }

        static bool Pin(string value)
        {
            return value != null && Regex.IsMatch(value, @"\A[a-f0-9]{64}\z");
        }

        static void Local(string path)
        {
            Require(Regex.IsMatch(path, @"\A[A-Za-z]:\\") && path.IndexOf(':', 2) < 0 &&
                new DriveInfo(path.Substring(0, 3)).DriveType == DriveType.Fixed &&
                Path.GetFullPath(path) == path && path.TrimEnd('.', ' ', '\\') == path);
        }

        static void Hold(BoundTask.LocalFiles guard, string path, string pin)
        {
            guard.Bind(path, false);
            using (var input = File.OpenRead(path))
                if (Zenny.Hash(input) != pin) throw new InvalidDataException();
        }

        internal Scope(string path, string digest)
        {
            Require(Pin(digest));
            using (var g = new BoundTask.LocalFiles())
            {
                Hold(g, path, digest);
                var values = new JavaScriptSerializer().Deserialize<object[]>(
                    File.ReadAllText(path, new UTF8Encoding(false, true)));
                Require(values != null && values.Length >= 2);
                args = new string[values.Length];
                for (int i = 0; i < args.Length; ++i)
                {
                    args[i] = values[i] as string;
                    Require(!String.IsNullOrEmpty(args[i]) && args[i].IndexOfAny(new[] {'\0','\n','\r','"'}) < 0);
                }
            }
            Name = args[0] + "_" + args[1].Replace('-', '_');
            claim = Path.Combine(Path.GetDirectoryName(path), ".zh-scoped-" + digest + ".claim");
            string op = args[1];
            int n = args.Length;
            if (args[0] == "child")
            {
                switch (op)
                {
                    case "status": case "reliability-status":
                        Require(n == 2);
                        read = true;
                        break;
                    case "workflow-status": case "workflow-resume":
                        Require(n == 4 && Pin(args[3]));
                        Local(args[2]);
                        workflow = true;
                        read = op == "workflow-status";
                        break;
                    case "workflow-start": case "execute-adaptive": case "execute-interaction":
                        Require(n == 4 && Pin(args[3]) && Path.GetExtension(args[2]) == ".json");
                        Local(args[2]);
                        filePlan = true;
                        break;
                    default: throw new ArgumentException();
                }
            }
            else if (args[0] == "handoff")
            {
                Require((n == 6 || (op == "send" && n == 7 && Pin(args[6]))) && Pin(args[3]));
                Local(args[2]);
                if (op == "ack")
                {
                    Local(args[4]);
                    Require(Pin(args[5]));
                    read = true;
                }
                else
                {
                    Require(op == "send" || op == "accept" || op == "prepare" || op == "import" || op == "verify");
                    Require(args[4] == "poco" || args[4] == "zenny");
                    Local(args[5]);
                    // send with a pinned acknowledgement can only reconcile
                    // an existing exchange. The initial send publishes a packet.
                    read = op == "verify" || (op == "send" && n == 7);
                }
            }
            else if (args[0] == "art")
            {
                Require(n == 4 && Pin(args[3]) && Regex.IsMatch(args[2], @"\A[a-f0-9]{32}\z"));
                Require(op == "run" || op == "status" || op == "export");
                read = op != "run";
            }
            else throw new ArgumentException();
        }

        internal object Describe()
        {
            return Tool(Name, read ? "Inspect the launcher-bound operation. Only selected receipt fields are returned." :
                "Perform the single reviewed operation bound by the launcher. Reconcile any uncertainty before further work.", read);
        }

        void Claim(BoundTask.LocalFiles guard)
        {
            // A crash or disconnected client cannot safely replay a write.
            // Keep the exclusive marker even if a reply never arrives.
            guard.Bind(claim, true);
            using (var marker = new FileStream(claim, FileMode.CreateNew, FileAccess.Write,
                FileShare.Read, 4096, FileOptions.WriteThrough))
            {
                marker.WriteByte(1);
                marker.Flush(true);
            }
        }

        internal object Execute()
        {
            if (!read && Interlocked.Exchange(ref consumed, 1) != 0)
                return Result(new { status = "RECONCILE" }, true);
            try
            {
                using (var g = new BoundTask.LocalFiles())
                {
                    if (filePlan) Hold(g, args[2], args[3]);
                    if (workflow)
                    {
                        Hold(g, Path.Combine(args[2], "recipe.json"), args[3]);
                        // The controller must be able to commit its own state.
                        using (var state = new BoundTask.LocalFiles())
                            state.Bind(Path.Combine(args[2], "state.json"), false);
                    }
                    if (args[0] == "art")
                        Hold(g, Path.Combine(Art.Folder(args[2]), "intent.json"), args[3]);
                    if (args[0] == "handoff")
                    {
                        Hold(g, args[2], args[3]);
                        if (args[1] == "ack") Hold(g, args[4], args[5]);
                        else if (args[1] == "prepare" || !Directory.Exists(args[5]))
                            g.Bind(args[5], true);
                        else g.Bind(Path.Combine(args[5], ".packet.sha256"), true);
                    }
                    if (!read) Claim(g);
                    if (Name == "child_status")
                    {
                        var summary = Device.Invoke(args, true);
                        bool verified = true.Equals(summary["child_query_verified"]);
                        summary["status"] = verified ? "VERIFIED" : "UNVERIFIED";
                        return Result(summary, !verified);
                    }
                    if (args[0] == "art")
                    {
                        var raw = Art.Command(args[1], args[2]);
                        var row = raw as Map ?? new JavaScriptSerializer().Deserialize<Map>(Zenny.Json(raw));
                        return ReceiptFor(row);
                    }
                    // The file digest belongs to this binding, not the worker CLI.
                    return ReceiptFor(Device.Invoke(filePlan || workflow ? new[] { args[0], args[1], args[2] } : args));
                }
            }
            catch (Exception)
            {
                return Result(new { status = read ? "UNVERIFIED" : "RECONCILE" }, true);
            }
        }

        // Never relay an arbitrary worker payload, path, document or error string.
        object ReceiptFor(Map row)
        {
            string status = Field(row, "status");
            if (Name == "child_reliability_status")
            {
                var snapshot = row["snapshot"] as Map;
                bool ready = status == "READY" && true.Equals(snapshot["live"]) &&
                    true.Equals(snapshot["identity_ok"]);
                var info = new Map { {"status", ready ? "READY" : "UNVERIFIED"} };
                foreach (string field in new[] {"live", "identity_ok", "heartbeat_age", "lease_remaining",
                    "worker_age_seconds", "pending_jobs", "unresolved_current_jobs"})
                {
                    object number;
                    if (snapshot.TryGetValue(field, out number) && (number is bool || number is int ||
                        number is long || number is decimal || number is double)) info[field] = number;
                }
                object health;
                if (snapshot.TryGetValue("health", out health) && health is Map)
                {
                    string mode = Field((Map)health, "state");
                    if (mode == "IDLE" || mode == "READY" || mode == "BUSY" || mode == "STOPPED")
                        info["health"] = mode;
                }
                return Result(info, !ready);
            }
            bool success;
            switch (status)
            {
                case "EXPORTED": case "PLANNED": case "RUNNING": case "VERIFYING":
                    success = args[0] == "art" && (args[1] == "status" || status == "EXPORTED");
                    break;
                case "COMPLETE":
                    success = workflow || Name == "child_workflow_start";
                    break;
                case "VERIFIED":
                    success = args[0] == "child" || Name == "handoff_verify";
                    break;
                case "PREPARED":
                    success = Name == "handoff_prepare" || (Name == "handoff_send" && !read);
                    break;
                case "IMPORTED":
                    success = Name == "handoff_import" || Name == "handoff_accept";
                    break;
                case "ACKNOWLEDGED":
                    success = Name == "handoff_ack" || (Name == "handoff_send" && read);
                    break;
                case "PLAN_REQUIRED": case "CHECKPOINT_WAIT_SESSION": case "CHECKPOINT_BUDGET_BOUNDARY":
                case "MISSING_CLAIM": case "PENDING_PACKET": case "RECEIPT_MISMATCH":
                case "STOPPED_NO_RETRY": case "PARTIAL_SUPPORTED_SUBSET":
                case "BLOCKED_RECONCILIATION": case "BLOCKED_NO_RETRY":
                case "BLOCKED_PENDING_RECEIPT_NO_REPLAY": case "RECONCILE":
                case "CANCELLED": case "CHECK_WORKER": case "WRONG_RECIPIENT":
                case "MISSING_ACK": case "MISSING_PACKET": case "MISSING_REPORT":
                case "PIN_MISMATCH": case "CONFLICT": case "PENDING_ACK":
                    success = false;
                    break;
                default: status = read ? "UNVERIFIED" : "RECONCILE"; success = false; break;
            }
            var response = new Map { {"status", status} };
            object value;
            if (args[0] == "art") response["job"] = args[2];
            if (row.TryGetValue("continuation", out value) &&
                ("CHECKPOINT_WAIT_SESSION".Equals(value) || "CHECKPOINT_BUDGET_BOUNDARY".Equals(value)))
                response["continuation"] = value;
            foreach (string key in new[] {"sha256", "packetSha256", "ackSha256", "png", "kra", "blend", "state_sha256"})
                if (row.TryGetValue(key, out value) && Pin(value as string)) response[key] = value;
            foreach (string key in new[] {"bytes", "strokes", "total", "pending", "unresolved", "live", "verified_steps", "stages"})
                if (row.TryGetValue(key, out value) && (value is int || value is long || value is bool))
                    response[key] = value;
            return Result(response, !success);
        }
    }

    internal static int RunTask(string path, string digest)
    {
        return Run(null, new BoundTask(path, digest));
    }

    internal static int RunScoped(string path, string digest)
    {
        return Serve(null, null, new Scope(path, digest));
    }

    internal static int Run(Map report = null, BoundTask task = null)
    {
        return Serve(report, task, null);
    }

    static int Serve(Map report, BoundTask task, Scope scope)
    {
        int code = 0;
        var worker = new Thread(delegate() {
            try
            {
                using (var input = new StreamReader(Console.OpenStandardInput(), Encoding.UTF8))
                using (var output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)))
                {
                    bool initialized = false;
                    string client=null;
                    output.AutoFlush = true;
                    string line;
                    while ((line = input.ReadLine()) != null)
                    {
                        object reply = Dispatch(line, ref initialized, ref client, report, task, scope);
                        if (reply != null) output.WriteLine(Zenny.Json(reply));
                    }
                }
            }
            catch (IOException) { code = 1; }
            finally { if (!CloseGpu()) code = 1; if (!CloseEdge()) code = 1; }
        });
        worker.SetApartmentState(ApartmentState.MTA);
        worker.Start();
        worker.Join();
        return code;
    }
}

static partial class Realtime
{
    // Capture only while a request is active. No retained window or image between calls.
    internal static object Observe(long root, uint pid, string previous, int budget, int interval, int maxEdge = 0)
    {
        if (budget < 0 || interval < 0) throw new ArgumentException();
        var s = new Session { hwnd = new IntPtr(root), pid = pid, pixels = true,
                              maxEdge = maxEdge, interval = interval, budget = budget };
        using (s.stop)
        {
            uint owner;
            s.tid = GetWindowThreadProcessId(s.hwnd, out owner);
            string token = null;
            s.deliver = delegate(Frame candidate) {
                using (var sha = System.Security.Cryptography.SHA256.Create())
                    token = Convert.ToBase64String(sha.ComputeHash(Convert.FromBase64String(candidate.png)));
                return previous != token;
            };
            if (owner != pid || s.tid == 0) s.End("TARGET_MISMATCH");
            else
            {
                IntPtr prior = SetThreadDpiAwarenessContext(new IntPtr(-4));
                try { s.Capture(); }
                finally { if (prior != IntPtr.Zero) SetThreadDpiAwarenessContext(prior); }
            }
            var frame = s.latest;
            if (s.reason == "UNCHANGED" && token == null) s.reason = "UNSTABLE";
            if ((s.reason == null || s.reason == "UNCHANGED") && !s.Bound()) s.reason = "TARGET_LOST";
            if (s.reason != null && s.reason != "UNCHANGED")
                return Mcp.Result(new { status = s.reason, s.samples }, true);
            var meta = new { status = frame == null ? "UNCHANGED" : "FRAME", token,
                             sourceWidth = frame == null ? 0 : frame.width, sourceHeight = frame == null ? 0 : frame.height,
                             width = frame == null ? 0 : frame.outputWidth, height = frame == null ? 0 : frame.outputHeight,
                             s.samples, s.unstable, elapsedMs = s.clock.ElapsedMilliseconds };
            if (frame == null) return Mcp.Result(meta, false);
            return new { isError = false, content = new object[] {
                new { type = "text", text = Zenny.Json(meta) },
                new { type = "image", mimeType = "image/png", data = frame.png }
            }};
        }
    }
}
