using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Map = System.Collections.Generic.Dictionary<string,object>;

// Read projections only. Never dispatch, interpret stored paths or treat a
// historical worker receipt as proof of the bytes currently on disk.
partial class Workspace
{
    sealed class WorkItem
    {
        internal string Id, Name, State, Details, Place, Folder, Source, Client;
        internal string Primary, PrimaryHash, ParentJob;
        internal DateTime Updated, Started;
        internal readonly List<string> Files = new List<string>();
        internal string Key { get { return (Source=="Art" ? null : Folder) + "|" + Id; } }
        internal bool StoppedUnconfirmed { get { return Source=="Archive" && State=="STOPPED_UNCONFIRMED_NO_RETRY"; } }
        internal bool Active { get { return State == "RUNNING" || State == "PAUSED" ||
            State == "VERIFYING" || State == "STOP_REQUESTED" || State == "PAUSE_REQUESTED"; } }
        internal int Group
        {
            get {
                if (Active || State == "QUEUED" || State == "WAITING") return 1;
                if (State == "VERIFIED" || State == "EXPORTED" || State == "COMPLETED") return 2;
                if (State == "PLANNED" || State == "STARTED" || State == "OBSERVED" || State == "RECEIPT_ONLY") return 0;
                return 3;
            }
        }
    }

    sealed class WorkIndex
    {
        internal readonly List<WorkItem> Rows = new List<WorkItem>();
        internal readonly List<string> Errors = new List<string>();
        readonly HashSet<string> seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        internal static readonly Regex ImageType = new Regex(@"\.(png|jpe?g|webp|bmp|gif)\z", RegexOptions.IgnoreCase);
        internal static readonly Regex DocumentType = new Regex(
            @"\.(pdf|docx|xlsx|pptx|rtf|txt|md|csv|tsv|html|mp4|webm|mov|kra|blend|glb|obj|fbx)\z", RegexOptions.IgnoreCase);
        // Retain a submission (including failed starts) unless a durable
        // observation has the same scope, canonical folder and job ID.
        internal static IEnumerable<WorkItem> Merge(IEnumerable<WorkItem> session, IEnumerable<WorkItem> durable)
        {
            var linked=new HashSet<string>(durable.Where(j=>(j.Source=="Art" || j.Source=="Material") && j.State!="PLANNED").Select(j=>j.Id));
            var detached=new HashSet<string>(durable.Where(j=>j.Source=="Detached").Select(j=>j.Key),
                StringComparer.OrdinalIgnoreCase);
            var starting=new HashSet<string>(session.Where(j=>j.Active).Select(j=>j.Id));
            return session.Where(j=>j.Folder!=null ? !detached.Contains(j.Key) : !linked.Contains(j.Id))
                .Concat(durable.Where(j=>j.State!="PLANNED" || !starting.Contains(j.Id)))
                .OrderByDescending(j=>j.Updated);
        }

        internal static void BindSubmission(WorkItem item,string dir,Map response)
        {
            if (String.IsNullOrEmpty(dir) || response==null) return;
            var id=Field(response,"job");
            if (!Regex.IsMatch(id,@"\A[a-f0-9]{32}\z")) return;
            item.Folder=dir;
            item.Id=id;
        }

        internal static bool Ordinary(string file)
        {
            return File.Exists(file) && (File.GetAttributes(file) & FileAttributes.ReparsePoint) == 0;
        }
        static bool Ordinary(DirectoryInfo dir)
        {
            return dir.Exists && (dir.Attributes & FileAttributes.ReparsePoint) == 0;
        }
        void Try(string path, Action read)
        {
            try { read(); }
            catch (Exception e) { Errors.Add(path + " · " + e.Message); }
        }
        static Map Read(string path)
        {
            if (!Ordinary(path)) throw new InvalidDataException();
            using (var stream = File.Open(path,FileMode.Open,FileAccess.Read,FileShare.ReadWrite | FileShare.Delete))
            using (var reader = new StreamReader(stream))
                return new JavaScriptSerializer { MaxJsonLength=int.MaxValue }.Deserialize<Map>(reader.ReadToEnd());
        }
        static string Field(Map row, string key)
        {
            object value;
            return row.TryGetValue(key,out value) ? Convert.ToString(value) : "";
        }
        static void Assets(WorkItem job)
        {
            foreach (var file in new DirectoryInfo(job.Folder).EnumerateFiles())
                if ((ImageType.IsMatch(file.Name) || DocumentType.IsMatch(file.Name) ||
                     job.Source=="Art" && file.Name=="editable.ora") &&
                    (file.Attributes & FileAttributes.ReparsePoint)==0) job.Files.Add(file.FullName);
            job.Files.Sort(StringComparer.OrdinalIgnoreCase);
            string final=Path.Combine(job.Folder,"final.png");
            if (job.Files.Remove(final)) job.Files.Insert(0,final);
        }
        // Completed artwork may contain dozens of high resolution frames.
        // Read recorded status here and reserve full Verify for explicit checks.
        void Studio(DirectoryInfo dir)
        {
            var intent = Path.Combine(dir.FullName,"intent.json");
            var data = Read(intent);
            if (Field(data,"job") != dir.Name) throw new InvalidDataException();
            var done = Path.Combine(dir.FullName,"done.json");
            var item = new WorkItem { Source="Art", Id=dir.Name, Name="Art Studio", Folder=dir.FullName,
                Place=Field(data,"backend"), Updated=File.GetLastWriteTime(intent), State="PLANNED" };
            var claim = Path.Combine(dir.FullName,"claimed");
            var info = Ordinary(done) ? done : Path.Combine(dir.FullName,"progress.json");
            bool claimed = Ordinary(claim);
            if (claimed) item.Started = File.GetCreationTime(claim);
            bool active = claimed && Art.Active(dir.FullName);
            item.State = active ? "RUNNING" : claimed ? "RECONCILE" : "PLANNED";
            if (Ordinary(info))
            {
                var report = Read(info);
                item.Details = Zenny.Json(report);
                item.Updated = File.GetLastWriteTime(info);
                var status = Field(report,"status");
                if (info == done)
                {
                    if (status == "EXPORTED" && Field(report,"job") == dir.Name)
                        item.State = active ? "VERIFYING" : "EXPORTED";
                    else item.State = status == "CANCELLED" ? status : "RECONCILE";
                }
                else if (active)
                {
                    if (Ordinary(Path.Combine(dir.FullName,"cancel"))) item.State="STOP_REQUESTED";
                    else if (Ordinary(Path.Combine(dir.FullName,"pause")))
                        item.State=status=="PAUSED" ? "PAUSED" : "PAUSE_REQUESTED";
                    item.Name += " · " + status;
                }
            }
            Rows.Add(item);
            Assets(item);
            if (Ordinary(done)) item.Files.Add(done);
        }

        // Only use fixed publication slots. Neither summary, baseFile, nor a recipe
        // path is a navigation target. Actual content verification is on demand.
        static readonly string[] Publications = {
            "editable.ora","soundtrack.aup4","motion.mp4","editable.svg",
            "derive/game.blend","project.zip","inventory.json","board.png","surface/surface.blend","test.json","credits.json","orm.png","material.ptex","revised.ptex","graph.json","proofs.png"
        };

        static WorkItem Revision(DirectoryInfo dir)
        {
            if(!Ordinary(dir) || dir.Parent==null || dir.Parent.Name!="edits" || !Ordinary(dir.Parent) ||
                !Regex.IsMatch(dir.Name,@"\A[a-f0-9]{32}\z")) return null;
            var receipt=Path.Combine(dir.FullName,"handoff.json");
            if(!Ordinary(receipt)) return null; // the producer may still be writing
            var record=Read(receipt);
            var item=new WorkItem {Source="Revision",Name="Art Studio",Id=dir.Name,Folder=dir.FullName,
                State="UNVERIFIED",Updated=File.GetLastWriteTime(receipt),Started=dir.CreationTime};
            string slot=Field(record,"main");
            if(!record.ContainsKey("main")) // 1.4 paint and Audacity handoffs
                slot=record.ContainsKey("ora") ? "editable.ora" :
                     record.ContainsKey("tracks") ? "soundtrack.aup4" : "";
            var known=Array.IndexOf(Publications,slot);
            var hash=Field(record,"sha256");
            var parent=Field(record,"job");
            if(Regex.IsMatch(parent,@"\A[a-f0-9]{32}\z")) item.ParentJob=parent;
            if(known>=0)
            {
                item.Place=Publications[known];
                var file=Path.Combine(dir.FullName,item.Place.Replace('/',Path.DirectorySeparatorChar));
                if(Ordinary(new DirectoryInfo(Path.GetDirectoryName(file))) && Ordinary(file))
                {
                    item.Files.Add(file);
                    if(Field(record,"status")=="VERIFIED" && Regex.IsMatch(hash,@"\A[a-f0-9]{64}\z") &&
                       (!record.ContainsKey("revision") || Field(record,"revision")==item.Id))
                    {
                        item.State="EXPORTED";
                        item.Primary=file;
                        item.PrimaryHash=hash;
                    }
                }
                if(slot=="editable.svg")
                    foreach(var proof in dir.EnumerateFiles("*.png").OrderBy(f=>f.Name))
                        if(Regex.IsMatch(proof.Name,@"\A[0-9]+(-[a-fA-F0-9]{6})?\.png\z") &&
                           Ordinary(proof.FullName)) item.Files.Add(proof.FullName);
                string sub=slot=="derive/game.blend" ? "derive" : slot=="surface/surface.blend" ? "surface" : slot=="soundtrack.aup4" ? "audio" :
                    slot=="test.json" ? "playtest" : "";
                var folder=new DirectoryInfo(Path.Combine(dir.FullName,sub));
                if(Ordinary(folder))
                {
                    var names=sub=="derive" ? new[]{"game.png","game.glb","collision.glb","game.json"} :
                        sub=="surface" ? new[]{"surface.png","surface.glb"} : sub=="audio" ?
                        new[]{"mix.wav"} : sub=="playtest" ? new[]{"pilot.png","crossing-0.png","play.json"} :
                        slot=="board.png" ? new[]{"observations.json"} : slot=="project.zip" ? new[]{"inventory.json"} :
                        slot=="editable.ora" ? new[]{"final.png","revision.json"} : new string[0];
                    foreach(var name in names)
                    {
                        var path=Path.Combine(folder.FullName,name);
                        if(Ordinary(path)) item.Files.Add(path);
                    }
                }
            }
            item.Files.Add(receipt);
            var recipe=Path.Combine(dir.FullName,"recipe.json");
            if(Ordinary(recipe)) item.Files.Add(recipe);
            item.Details=Zenny.Json(new {revision=item.Id,job=item.ParentJob,output=item.Place,sha256=item.PrimaryHash});
            return item;
        }

        internal static bool RevisionMatches(WorkItem item)
        {
            if(item.Source!="Revision" || item.Primary==null) return false;
            using(var guard=new BoundTask.LocalFiles())
            {
                guard.Bind(Path.Combine(item.Folder,"handoff.json"),false);
                guard.Bind(item.Primary,false);
                var current=Revision(new DirectoryInfo(item.Folder));
                if(current==null || current.Primary!=item.Primary || current.PrimaryHash!=item.PrimaryHash)
                    return false;
                using(var stream=File.OpenRead(item.Primary)) return Zenny.Hash(stream)==item.PrimaryHash;
            }
        }

        void Reports(DirectoryInfo dir)
        {
            if (!Ordinary(dir) || !seen.Add(dir.FullName)) return;
            var files = new Dictionary<string,DateTime>();
            foreach (var f in dir.EnumerateFiles("zh-*"))
            {
                var match = Regex.Match(f.Name,@"\Azh-([a-f0-9]{32})\.(run|json|progress)\z");
                if (!match.Success || (f.Attributes & FileAttributes.ReparsePoint) != 0) continue;
                var id = match.Groups[1].Value;
                if (!files.ContainsKey(id) || files[id] < f.LastWriteTime) files[id] = f.LastWriteTime;
            }
            bool reportFound = false, active = false;
            foreach (var pair in files.OrderByDescending(p=>p.Value))
            {
                var id = pair.Key;
                Try(Path.Combine(dir.FullName,id), delegate {
                    var prefix = Path.Combine(dir.FullName,"zh-" + id);
                    var row = Bundle.Status(dir.FullName,id,false);
                    bool browser = row.ContainsKey("planHash") || row.ContainsKey("parentJob") || row.ContainsKey("steps");
                    bool report = row.ContainsKey("html") || row.ContainsKey("pdf") || row.ContainsKey("phase");
                    var item = new WorkItem { Source="Detached", Id=id, Folder=dir.FullName, Updated=pair.Value,
                        Client=Mcp.JobClient(dir.FullName,id),
                        Name=browser ? "Edge" : report ? "Report" : "Detached", Place=Field(row,"desktop"),
                        State=Field(row,"status"), Details=Zenny.Json(row) };
                    active |= item.Active;
                    if (Ordinary(prefix+".run")) item.Started=File.GetCreationTime(prefix+".run");
                    if (report && !reportFound) { Products(item); reportFound=true; }
                    if (Ordinary(prefix+".json")) item.Files.Add(prefix+".json");
                    Rows.Add(item);
                });
            }
            var intent = Path.Combine(dir.FullName,"intent.txt");
            if (reportFound || active || !Ordinary(intent) || new FileInfo(intent).Length>128) return;
            var marker = File.ReadAllText(intent);
            var mode = Regex.Match(marker,@"\Av1 (pdf|both|office) ([a-f0-9]{64})\z");
            if (!mode.Success) return;
            var local = new WorkItem { Source="Report", Id="report", Name="Report", Place=mode.Groups[1].Value,
                Details=marker, Folder=dir.FullName, State="UNVERIFIED", Updated=File.GetLastWriteTime(intent) };
            Products(local);
            foreach (var file in local.Files)
                if (File.GetLastWriteTime(file)>local.Updated) local.Updated=File.GetLastWriteTime(file);
            Rows.Add(local);
        }

        static void Products(WorkItem item)
        {
            foreach (var ext in new[]{"pdf","docx","xlsx","html"})
            {
                var file = Path.Combine(item.Folder,"report."+ext);
                if (Ordinary(file)) item.Files.Add(file);
            }
        }
        void Child(DirectoryInfo dir)
        {
            if (!Ordinary(dir) || !seen.Add(dir.FullName)) return;
            bool workflow = dir.Name.StartsWith("workflow-",StringComparison.Ordinal);
            var file = Path.Combine(dir.FullName,workflow ? "state.json" : "dispatch-isolated-receipt.json");
            var item = new WorkItem { Id=dir.Name, Source="Child", Name=workflow ? "Workflow" : "Child",
                Folder=dir.FullName, Updated=dir.LastWriteTime, State="UNKNOWN" };
            if (Ordinary(file))
            {
                var data=Read(file);
                var status=Field(data,"status");
                item.State=status=="VERIFIED" || status=="FAILED" || status=="STOPPED" ? status :
                    status=="COMPLETE" ? "COMPLETED" : "UNVERIFIED";
                item.Updated=File.GetLastWriteTime(file);
                // Avoid copying arbitrary child payloads, paths or request input into the index.
                item.Details=Zenny.Json(new {status=status, id=dir.Name});
                item.Files.Add(file);
            }
            Rows.Add(item);
            if (!workflow) Assets(item);
        }
        // The canonical archive audit checks the entire snapshot in Diagnostics.
        // Only project a saved receipt here. It cannot assert a present-day effect.
        void Archived(DirectoryInfo dir)
        {
            if (!Ordinary(dir) || !Regex.IsMatch(dir.Name,@"\A[A-Za-z0-9_-]{8,40}\z")) return;
            string file=Path.Combine(dir.FullName,"receipt.json");
            var item=new WorkItem {Source="Archive", Name="Archive", Id=dir.Name, Folder=dir.FullName,
                Updated=dir.LastWriteTime, State="UNKNOWN"};
            if (Ordinary(file))
            {
                var record=Read(file);
                var status=Field(record,"status");
                if (Field(record,"id")!=dir.Name) throw new InvalidDataException();
                item.State=status=="STOPPED_NO_RETRY" ? "STOPPED" : status=="VERIFIED" ? "RECEIPT_ONLY" : "UNVERIFIED";
                item.Place=Field(record,"operation");
                object value;
                var inner=record.TryGetValue("receipt",out value) ? value as Map : null;
                // Same evidence as zenny_receipts.history, without dispatch.
                if (status=="STOPPED_NO_RETRY" && item.Place=="verified_file_copy" && inner!=null &&
                    Field(inner,"status")=="STOPPED" && Field(inner,"reason")=="BACKEND_RECEIPT_MISSING")
                    item.State="STOPPED_UNCONFIRMED_NO_RETRY";
                item.Updated=File.GetLastWriteTime(file);
                item.Details=Zenny.Json(new {status=status, operation=item.Place});
                item.Files.Add(file);
            }
            Rows.Add(item);
        }
        void Scan(DirectoryInfo root, bool session)
        {
            if (!Ordinary(root)) { Errors.Add(root.FullName); return; }
            if (!session) Try(root.FullName,()=>Reports(root));
            foreach (var dir in root.EnumerateDirectories())
            {
                if (Regex.IsMatch(dir.Name,@"\A(apps-job|workflow)-[a-f0-9]{32}\z"))
                    Try(dir.FullName,()=>Child(dir));
                else if (!session && Ordinary(dir))
                    Try(dir.FullName,()=>Reports(dir));
            }
        }
        // Only enumerate local artifacts, never follow a path from a saved receipt.
        void Material(DirectoryInfo dir)
        {
            string receipt=Path.Combine(dir.FullName,"result.json");
            if(!Ordinary(receipt)) return;
            var record=Read(receipt);
            if(Field(record,"job")!=dir.Name || Field(record,"backend")!="MATERIAL_MAKER_18")
                throw new InvalidDataException();
            var item=new WorkItem {Source="Material",Name="Material Maker",Id=dir.Name,Folder=dir.FullName,
                Place=Field(record,"target"),State=Field(record,"status")=="VERIFIED"?"RECEIPT_ONLY":"FAILED",
                Updated=File.GetLastWriteTime(receipt),Started=dir.CreationTime,Details=Zenny.Json(record),
                Client=Mcp.JobClient(dir.FullName,dir.Name)};
            var textures=new DirectoryInfo(Path.Combine(dir.FullName,"textures"));
            if(item.State=="RECEIPT_ONLY" && Ordinary(textures))
                foreach(var file in textures.EnumerateFiles())
                    if(Regex.IsMatch(file.Name,@"\.(png|exr|tres)\z") && Ordinary(file.FullName)) item.Files.Add(file.FullName);
            Rows.Add(item);
        }
        internal WorkIndex(IEnumerable<string> roots)
        {
            var materials=new DirectoryInfo(MaterialMaker.Jobs);
            if(Ordinary(materials) && Ordinary(materials.Parent)) Try(materials.FullName,delegate {
                foreach(var dir in materials.EnumerateDirectories())
                    if(Regex.IsMatch(dir.Name,@"\A[a-f0-9]{32}\z") && Ordinary(dir))
                        Try(dir.FullName,()=>Material(dir));
            });
            var art = new DirectoryInfo(Path.GetDirectoryName(Art.Folder(new string('0',32))));
            if (Ordinary(art)) Try(art.FullName,delegate {
                foreach (var dir in art.EnumerateDirectories())
                    if (Regex.IsMatch(dir.Name,@"\A[a-f0-9]{32}\z") && Ordinary(dir))
                        Try(dir.FullName,()=>Studio(dir));
                var edits=new DirectoryInfo(Path.Combine(art.FullName,"edits"));
                if(Ordinary(edits))
                    foreach(var dir in edits.EnumerateDirectories())
                        Try(dir.FullName,delegate {
                            var revision=Revision(dir);
                            if(revision!=null) Rows.Add(revision);
                        });
            });
            var pins=Device.Pins();
            if (pins!=null && pins.Length==6 && Regex.IsMatch(pins[5],@"\A[a-f0-9]{64}\z"))
            {
                var engine=new DirectoryInfo(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,
                    "..","ZennyHarness.Worker-"+pins[5],"engine"));
                if (Ordinary(engine)) Try(engine.FullName,()=>Scan(engine,true));
                var archive=new DirectoryInfo(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,
                    "..","ZennyHarness.History","jobs"));
                if (Ordinary(archive) && Ordinary(archive.Parent))
                    Try(archive.FullName,delegate {
                        foreach (var dir in archive.EnumerateDirectories())
                            Try(dir.FullName,()=>Archived(dir));
                    });
            }
            foreach (var root in roots) Try(root,()=>Scan(new DirectoryInfo(root),false));
            Rows.Sort((a,b)=>a.Updated==b.Updated ? String.CompareOrdinal(a.Key,b.Key) : b.Updated.CompareTo(a.Updated));
        }
    }
}
