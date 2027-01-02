using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using System.Drawing;
using System.Threading;
using System.Runtime.InteropServices;
using Map = System.Collections.Generic.Dictionary<string,object>;

internal static partial class Art
{
    const string KritaPin = "451cb0049fe450ba2165310162d5298b64bf89e0ac624388809278e5376d3c47";
    const string BlenderPin = "d576453c48446f461461062eb8ea6c782258b11a76720721dea98da3ae5f6084";
    static readonly string Root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "ZennyHarnessArt");
    static readonly string Plugin = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), @"krita\pykrita\zenny_art");
    static readonly UTF8Encoding Utf = new UTF8Encoding(false,true);
    static string Resource(string name)
    {
        using (var r = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream(name), Utf))
            return r.ReadToEnd();
    }

    static string Find(bool blender, BoundTask.LocalFiles guard)
    {
        var dir = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
        string key = blender ? "blender" : "krita";
        string configured = Path.Combine(Root, key + ".path");
        string file = null;
        if (File.Exists(configured))
        {
            guard.Bind(configured,false);
            file = File.ReadAllText(configured,Utf).Trim();
        }
        else
        {
            if (blender) dir = Path.Combine(dir,"Blender Foundation");
            foreach (var sub in Directory.GetDirectories(dir,blender ? "Blender *" : "Krita*"))
            {
                string candidate = Path.Combine(sub,blender ? "blender.exe" : @"bin\krita.exe");
                if (!File.Exists(candidate)) continue;
                guard.Bind(candidate,false);
                if (Digest(candidate)==(blender ? BlenderPin : KritaPin)) file=candidate;
            }
        }
        if (file == null || !Path.GetFileName(file).Equals(key+".exe",StringComparison.OrdinalIgnoreCase))
            throw new FileNotFoundException();
        guard.Bind(file,false);
        if (Digest(file)!=(blender ? BlenderPin : KritaPin)) throw new InvalidDataException();
        if (!blender)
        {
            foreach (string part in new[]{"art_plan.py","art_krita.py"})
            {
                string target = Path.Combine(Plugin,part=="art_plan.py" ? part : "__init__.py");
                guard.Bind(target,false);
                if (File.ReadAllText(target,Utf)!=Resource(part)) throw new InvalidDataException();
            }
        }
        return file;
    }

    static string Digest(string path)
    {
        using (var stream = File.OpenRead(path)) return Zenny.Hash(stream);
    }

    static string Dependency(string backend)
    {
        try
        {
            using (var g = new BoundTask.LocalFiles())
            {
                if (backend=="PHYSICAL_PAINT") Device.Interpreter(g,Device.Pins());
                else Find(backend=="BLENDER_NATIVE",g);
                return "PIN_MATCH";
            }
        }
        catch (Exception e) { return e.GetType().Name; }
    }

    static object Host(bool blender)
    {
        try
        {
            using(var guard=new BoundTask.LocalFiles())
            {
                var path=Find(blender,guard);
                return new {version=FileVersionInfo.GetVersionInfo(path).ProductVersion,
                    occupied=Process.GetProcessesByName(blender?"blender":"krita").Length>0};
            }
        }
        catch(Exception e) { return e.GetType().Name; }
    }

    internal static object Capabilities()
    {
        string python = Dependency("PHYSICAL_PAINT");
        var checks=Probe();
        string three;
        try { using(var g=new BoundTask.LocalFiles()) { Three(g,null,null); three="FILES_PRESENT"; } }
        catch(Exception e) { three=e.GetType().Name; }
        return new { version=2, checks, GODOT_PROJECT=checks.ContainsKey("godot")?checks["godot"]:"NOT_PROBED",
            THREE_VIEWER=three, ART_DIRECTION=checks.ContainsKey("cv2")?checks["cv2"]:"NOT_PROBED",
            hosts=new {krita=Host(false),blender=Host(true)},
            guides=Guides, studies=new[]{"wet","glaze","focus","grade","courier","damper","signal","harbor"}, MS_PAINT_NATIVE="BLOCKED_NO_DOCUMENT_BINDING",
            KRITA_NATIVE=Dependency("KRITA_NATIVE"), BLENDER_NATIVE=Dependency("BLENDER_NATIVE"),
            PHYSICAL_PAINT=python, MATERIAL_MAKER_18=MaterialMaker.Doctor(), fallback=false };
    }

    static Map Read(string path)
    {
        using (var s = new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read|FileShare.Delete))
        using (var r = new StreamReader(s,Utf))
        {
            return new JavaScriptSerializer { MaxJsonLength=int.MaxValue }.Deserialize<Map>(r.ReadToEnd());
        }
    }

    static void New(string path, string data)
    {
        using (var f = new FileStream(path,FileMode.CreateNew,FileAccess.Write))
        using (var w = new StreamWriter(f,Utf)) w.Write(data);
    }

    internal static string Folder(string id)
    {
        if (!Regex.IsMatch(id,@"\A[a-f0-9]{32}\z")) throw new ArgumentException();
        return Path.Combine(Root,id);
    }

    internal static string Plan(string source, string digest, string parent = null, int through = 0, string replay = null, string plate = null, string plateHash = null, string cachedMotion = null)
    {
        using (var g = new BoundTask.LocalFiles())
        {
            g.Bind(source,false);
            if (Digest(source)!=digest || Path.GetExtension(source)!=".json") throw new InvalidDataException();
            var spec=Read(source);
            string backend = (string)spec["backend"];
            if (backend!="KRITA_NATIVE" && backend!="BLENDER_NATIVE" && backend!="PHYSICAL_PAINT" && backend!="GODOT_PROJECT" && backend!="THREE_VIEWER" && backend!="ART_DIRECTION")
                throw new NotSupportedException();
            Map character=null;
            if(backend=="BLENDER_NATIVE" && Equals(spec["assembly"],"character") && spec.ContainsKey("design"))
                character=(Map)spec["design"];
            bool retarget=character!=null && character.ContainsKey("retarget");
            if(character!=null && (retarget || character.ContainsKey("speech") || character.ContainsKey("expressions")))
                PythonTask(g,new {tools=new Map(),recipe=new {operation="check_actor"},
                    inputs=new {plan=source},folder=Root},"art_retarget.py","art_speech.py","art_blender.py");
            if (parent!=null && plate!=null) throw new ArgumentException();
            if (backend=="THREE_VIEWER" && parent==null) throw new ArgumentException("Choose a Blender export");
            if ((parent!=null || plate!=null) && backend!="KRITA_NATIVE" && backend!="ART_DIRECTION" &&
                backend!="THREE_VIEWER" && backend!="GODOT_PROJECT" && !(retarget && plate==null))
                throw new ArgumentException();
            if (backend=="ART_DIRECTION" && parent==null && plate==null) throw new ArgumentException("Choose an image");
            if (plate!=null)
            {
                g.Bind(plate,false);
                if (!String.Equals(Path.GetExtension(plate),".png",StringComparison.OrdinalIgnoreCase)
                    || Digest(plate)!=plateHash) throw new InvalidDataException();
                using (var image=Image.FromFile(plate))
                    if (image.RawFormat.Guid!=System.Drawing.Imaging.ImageFormat.Png.Guid) throw new InvalidDataException();
            }
            if(backend=="GODOT_PROJECT")
            {
                var options=(Map)spec["settings"];
                if(options.ContainsKey("mode") && Equals(options["mode"],"harbor") && (parent!=null || plate!=null))
                    throw new ArgumentException("Harbor uses a 3D vessel. Omit the flight sprite.");
                PythonTask(g,new {tools=new Map(),recipe=new {operation="check_route",settings=options},inputs=new Map(),folder=Root},"art_play.py");
            }
            var origin=parent==null ? null : Verify(parent);
            string motion=null,motionSource=null;
            if(retarget)
            {
                var settings=(Map)character["retarget"];
                motion=(string)settings["sha256"];
                if(settings.ContainsKey("path")== (parent!=null))
                    throw new ArgumentException("Use either a verified Blender parent or a pinned GLB path");
                if(parent!=null)
                {
                    if(!Equals(origin["backend"],"BLENDER_NATIVE") || !Equals(((Map)origin["exports"])["glb"],motion))
                        throw new InvalidDataException("Check parent motion export");
                    motionSource=Path.Combine(Folder(parent),"mechanism.glb");
                }
                else motionSource=cachedMotion ?? (string)settings["path"];
                g.Bind(motionSource,false);
                if(!String.Equals(Path.GetExtension(motionSource),".glb",StringComparison.OrdinalIgnoreCase) ||
                   !Equals(Digest(motionSource),motion)) throw new InvalidDataException("Changed motion GLB");
                PythonTask(g,new {tools=new Map(),recipe=new {operation="check_motion",settings},
                    inputs=new {motion=motionSource},folder=Root},"art_retarget.py");
            }
            bool native=backend=="KRITA_NATIVE" && spec.ContainsKey("nativeSource") && Equals(spec["nativeSource"],true);
            if(native && (origin==null || !"KRITA_NATIVE".Equals(origin["backend"]) || spec.ContainsKey("plateFit")))
                throw new ArgumentException("nativeSource requires a verified Krita parent and no plateFit");
            if(backend=="KRITA_NATIVE" && (origin!=null || plate!=null))
            {
                string input=plate ?? Path.Combine(Folder(parent),"final.png");
                g.Bind(input,false);
                var size=(System.Collections.IList)spec["canvas"];
                string fit=spec.ContainsKey("plateFit")?(string)spec["plateFit"]:"exact";
                if(fit!="exact" && fit!="contain" && fit!="cover" && fit!="stretch") throw new ArgumentException("Unknown plateFit");
                using(var im=Image.FromFile(input))
                    if(fit=="exact" && (im.Width!=Convert.ToInt32(size[0]) || im.Height!=Convert.ToInt32(size[1])))
                        throw new ArgumentException("Input "+im.Width+"x"+im.Height+" vs canvas "+size[0]+"x"+size[1]+
                            ". Match canvas"+(native?" for KRA.":" or set plateFit to contain, cover or stretch."));
            }
            Directory.CreateDirectory(Root);
            g.Bind(Path.Combine(Root,"probe"),true);
            string id = Guid.NewGuid().ToString("N");
            string dir = Folder(id);
            Directory.CreateDirectory(dir);
            string plan = Path.Combine(dir,"plan.json");
            g.Bind(plan,true);
            if (replay==null) File.Copy(source,plan);
            else
            {
                var copy=Read(source);
                copy["through"]=through;
                New(plan,Zenny.Json(copy));
                digest=Digest(plan);
            }
            string model=null,sourceKra=null;
            Map libraries=null;
            if(retarget)
            {
                string dest=Path.Combine(dir,"motion.glb");
                g.Bind(dest,true);
                File.Copy(motionSource,dest);
                g.Bind(dest,false);
                if(!Equals(Digest(dest),motion)) throw new InvalidDataException("Motion copy changed");
            }
            else if (parent!=null)
            {
                if(native)
                {
                    var kra=Path.Combine(Folder(parent),"editable.kra");
                    g.Bind(kra,false);
                    sourceKra=(string)origin["kra"];
                    if(Digest(kra)!=sourceKra) throw new InvalidDataException();
                    File.Copy(kra,Path.Combine(dir,"source.kra"));
                }
                if (backend=="THREE_VIEWER")
                {
                    if (!"BLENDER_NATIVE".Equals(origin["backend"])) throw new ArgumentException();
                    string path=Path.Combine(Folder(parent),"mechanism.glb");
                    g.Bind(path,false);
                    model=(string)((Map)origin["exports"])["glb"];
                    if (Digest(path)!=model) throw new InvalidDataException();
                    libraries=Three(g,null,null);
                    File.Copy(path,Path.Combine(dir,"model.glb"));
                }

                string img=Path.Combine(Folder(parent),"final.png");
                g.Bind(img,false);
                if (Digest(img)!=(string)origin["png"]) throw new InvalidDataException();
                File.Copy(img,Path.Combine(dir,"render.png"));
            }
            if (plate!=null) File.Copy(plate,Path.Combine(dir,"render.png"));
            New(Path.Combine(dir,"intent.json"),Zenny.Json(new {job=id,backend,plan=digest,parent,replay,model,libraries,sourceKra,motion,generation=2,
                render=retarget || (parent==null && plate==null) ? null : Digest(Path.Combine(dir,"render.png"))}));
            return id;
        }
    }

    static Map Bind(string id, BoundTask.LocalFiles guard)
    {
        string dir=Folder(id), path=Path.Combine(dir,"intent.json");
        guard.Bind(path,false);
        var intent=Read(path);
        string plan=Path.Combine(dir,"plan.json");
        guard.Bind(plan,false);
        if ((string)intent["job"]!=id || Digest(plan)!=(string)intent["plan"] ||
            (string)Read(plan)["backend"]!=(string)intent["backend"]) throw new InvalidDataException();
        string plate=Path.Combine(dir,"render.png");
        if (intent["render"]!=null || File.Exists(plate))
        {
            guard.Bind(plate,false);
            if (Digest(plate)!=(string)intent["render"]) throw new InvalidDataException();
        }
        if(intent.ContainsKey("motion") && intent["motion"]!=null)
        {
            string glb=Path.Combine(dir,"motion.glb");
            guard.Bind(glb,false);
            if(!Equals(Digest(glb),intent["motion"]) ||
               !Equals(((Map)((Map)Read(plan)["design"])["retarget"])["sha256"],intent["motion"]))
                throw new InvalidDataException("Check staged motion");
        }
        if(intent.ContainsKey("sourceKra") && intent["sourceKra"]!=null)
        {
            var kra=Path.Combine(dir,"source.kra");
            guard.Bind(kra,false);
            if(!Equals(Digest(kra),intent["sourceKra"])) throw new InvalidDataException();
        }
        if ("THREE_VIEWER".Equals(intent["backend"]))
        {
            string model=Path.Combine(dir,"model.glb");
            guard.Bind(model,false);
            if (Digest(model)!=(string)intent["model"]) throw new InvalidDataException();
        }
        return intent;
    }

    internal static string Replay(string id, int through)
    {
        var data=Verify(id);
        if (!data.ContainsKey("strokes") || through<1 || through>Convert.ToInt32(data["strokes"]))
            throw new ArgumentException();
        using (var g=new BoundTask.LocalFiles())
        {
            var intent=Bind(id,g);
            string plate=intent["render"]!=null && intent["parent"]==null ? Path.Combine(Folder(id),"render.png") : null;
            return Plan(Path.Combine(Folder(id),"plan.json"),(string)data["plan"],
                        (string)intent["parent"],through,id,plate,(string)intent["render"]);
        }
    }

    internal static bool Active(string dir)
    {
        var path=Path.Combine(dir,"claimed");
        if (!File.Exists(path)) return false;
        try { using (File.Open(path,FileMode.Open,FileAccess.Read,FileShare.None)) return false; }
        catch (IOException e) { return (e.HResult&65535)==32; }
    }

    static object RunWorker(string file,string args,string dir, string code)
    {
        var info = new ProcessStartInfo(file,args) { UseShellExecute=false,CreateNoWindow=true,
            WorkingDirectory=Path.GetDirectoryName(file), RedirectStandardInput=true,
            RedirectStandardOutput=true,RedirectStandardError=true };
        WorkerEnvironment.Apply(info);
        var clock=Stopwatch.StartNew();
        using (var p=Process.Start(info))
        {
            p.BeginOutputReadLine();
            p.BeginErrorReadLine();
            if (code!=null) p.StandardInput.Write(code);
            p.StandardInput.Close();
            TrackWorker(dir,p);
            long peak=0;
            while (!p.WaitForExit(150))
            {
                if (File.Exists(Path.Combine(dir,"abort"))) { p.Kill(); p.WaitForExit(); throw new OperationCanceledException(); }
                try
                {
                    p.Refresh();
                    peak=Math.Max(peak,p.PeakWorkingSet64);
                }
                catch (InvalidOperationException) { if (!p.WaitForExit(100)) throw; }
                catch (System.ComponentModel.Win32Exception) { if (!p.WaitForExit(100)) throw; }
            }
            int exit=p.ExitCode;
            long? cpu=null;
            try { cpu=(long)p.TotalProcessorTime.TotalMilliseconds; }
            catch (InvalidOperationException) { }
            catch (System.ComponentModel.Win32Exception) { }
            return new {pid=p.Id,exit,elapsedMs=clock.ElapsedMilliseconds,
                peakBytes=peak==0 ? (long?)null : peak,cpuMs=cpu};
        }
    }

    internal static void TrackWorker(string dir,Process p)
    {
        try
        {
            New(Path.Combine(dir,"worker.json"),Zenny.Json(new {pid=p.Id,start=p.StartTime.ToUniversalTime().Ticks}));
        }
        catch(InvalidOperationException) { if(!p.HasExited) throw; }
    }

    static object WorkerState(string dir)
    {
        try
        {
            var rec=Read(Path.Combine(dir,"worker.json"));
            using(var p=Process.GetProcessById(Convert.ToInt32(rec["pid"])))
            {
                if(p.StartTime.ToUniversalTime().Ticks!=Convert.ToInt64(rec["start"])) return null;
                string file=Path.Combine(dir,"progress.json");
                return new {pid=p.Id,cpuMs=(long)p.TotalProcessorTime.TotalMilliseconds,workingBytes=p.WorkingSet64,
                    elapsedMs=(long)(DateTime.UtcNow-p.StartTime.ToUniversalTime()).TotalMilliseconds,
                    checkpointUtc=File.Exists(file)?File.GetLastWriteTimeUtc(file).ToString("o"):null,
                    pauseRequested=File.Exists(Path.Combine(dir,"pause")),cancelRequested=File.Exists(Path.Combine(dir,"cancel"))};
            }
        }
        catch(Exception) { return null; }
    }

    // An invocation inside an authenticated child session can operate on a
    // prepared document. Never dispatch user commands into another session.
    // The pinned worker answers a parent-oriented identity question. Its own
    // child cannot be its parent. Keep the READY result with the exact process
    // lifetime and require independent session evidence on the receiving end.
    static bool ChildRole(Map state,bool preparing,int caller,int workerSession)
    {
        if(!state.ContainsKey("snapshot") || !state.ContainsKey("reasons")) return false;
        var snap=(Map)state["snapshot"];
        if(!true.Equals(snap["live"]) || !true.Equals(snap["listener_denied"])) return false;
        var health=(Map)snap["health"];
        int parent=Convert.ToInt32(health["parent"]), child=Convert.ToInt32(health["session"]);
        if(parent<=0 || child<=0 || parent==child || workerSession!=child ||
           Convert.ToInt32(snap["session"])!=child || !"IDLE".Equals(health["state"])) return false;
        var reasons=(System.Collections.IList)state["reasons"];
        if(preparing)
            return caller==parent && "READY".Equals(state["status"]) && true.Equals(snap["identity_ok"]) && reasons.Count==0;
        // Fail closed for stale heartbeats, a short lease, pending work, or any
        // new reason. This role match alone never authorizes a child operation.
        return caller==child && "BLOCKED".Equals(state["status"]) && false.Equals(snap["identity_ok"]) &&
            reasons.Count==1 && "IDENTITY_MISMATCH".Equals(reasons[0]);
    }

    [DllImport("kernel32.dll")] static extern uint WTSGetActiveConsoleSessionId();
    [DllImport("wtsapi32.dll",SetLastError=true)] static extern bool WTSGetChildSessionId(out uint id);
    [DllImport("wtsapi32.dll")] static extern bool WTSIsChildSessionsEnabled(out bool enabled);
    [DllImport("wtsapi32.dll")] static extern bool WTSQuerySessionInformationW(
        IntPtr server,int session,int field,out IntPtr data,out int size);
    [DllImport("wtsapi32.dll")] static extern void WTSFreeMemory(IntPtr data);

    // Inside a child, WTSGetChildSessionId asks about a further nested
    // session. A missing ID is meaningful only after checking the caller,
    // its active WTS connection, console parent and the exact live viewer.
    static bool NestedView(Map state,int caller,int workerSession,Map viewer)
    {
        var snap=(Map)state["snapshot"];
        var h=(Map)snap["health"];
        var reasons=(System.Collections.IList)state["reasons"];
        int parent=Convert.ToInt32(h["parent"]);
        return "BLOCKED".Equals(state["status"]) && reasons.Count==2 &&
            reasons.Contains("SESSION_NOT_LIVE") && reasons.Contains("IDENTITY_MISMATCH") &&
            false.Equals(snap["live"]) && false.Equals(snap["identity_ok"]) &&
            true.Equals(snap["listener_denied"]) && snap["session"]==null &&
            caller>0 && parent>0 && caller!=parent && caller==workerSession &&
            caller==Convert.ToInt32(h["session"]) && "IDLE".Equals(h["state"]) &&
            Equals(snap["pending_jobs"],0) && Equals(snap["unresolved_current_jobs"],0) &&
            "READY".Equals(snap["host_status"]) && "READY".Equals(viewer["status"]) &&
            "background".Equals(viewer["phase"]) && true.Equals(viewer["phase_applied"]) &&
            true.Equals(viewer["active"]) && true.Equals(viewer["connected_event"]) &&
            true.Equals(viewer["login_event"]) && Equals(viewer["parent"],parent) &&
            Equals(viewer["child_session_id"],caller);
    }

    static bool LocalChild(Map state,int caller,int workerSession)
    {
        var pins=Device.Pins();
        if(pins==null || pins.Length!=6 || !Regex.IsMatch(pins[5],@"\A[a-f0-9]{64}\z")) return false;
        uint id;
        bool enabled;
        if(caller<=0 || caller!=workerSession || WTSGetChildSessionId(out id) ||
            Marshal.GetLastWin32Error()!=1168 || !WTSIsChildSessionsEnabled(out enabled) || !enabled) return false;
        IntPtr data;
        int bytes;
        if(!WTSQuerySessionInformationW(IntPtr.Zero,caller,8,out data,out bytes)) return false;
        try { if(data==IntPtr.Zero || bytes!=4 || Marshal.ReadInt32(data)!=0) return false; }
        finally { WTSFreeMemory(data); }

        string dir=Path.Combine(Directory.GetParent(AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\')).FullName,
            "ZennyHarness.Worker-"+pins[5],"engine");
        using(var guard=new BoundTask.LocalFiles())
        {
            string path=Path.Combine(dir,"live-receipt.json");
            guard.Bind(path,false);
            var viewer=Read(path);
            if(!NestedView(state,caller,workerSession,viewer) ||
                WTSGetActiveConsoleSessionId()!=Convert.ToUInt32(viewer["parent"])) return false;
            // The parent-oriented queue cannot attribute an unresolved job
            // to a null session. Recheck using the actual worker session.
            foreach(string folder in Directory.EnumerateDirectories(dir,"apps-job-*"))
            {
                string started=Path.Combine(folder,"started.json");
                guard.Bind(started,true);
                if(!File.Exists(started)) continue;
                string receipt=Path.Combine(folder,"receipt.json");
                guard.Bind(receipt,true);
                if(!File.Exists(receipt))
                {
                    var row=Read(started);
                    if(!row.ContainsKey("session") || row["session"]==null ||
                        Convert.ToInt32(row["session"])==caller) return false;
                }
            }
            string finish=Path.Combine(dir,"finish.flag");
            guard.Bind(finish,true);
            return !File.Exists(finish);
        }
    }

    internal static object ChildStudio(string op,string id,string expected)
    {
        bool preparing=op=="prepare";
        if(!preparing && op!="run" && op!="inspect" && op!="edit") throw new ArgumentException("Use prepare, run, edit or inspect");
        var state=Device.Invoke(new[]{"child","reliability-status"},false);
        var blocked=new {status="BLOCKED",readiness=state};
        if(!state.ContainsKey("snapshot")) return blocked;
        var snap=(Map)state["snapshot"];
        var health=(Map)snap["health"];
        if(!true.Equals(snap["live"]) && (preparing || !health.ContainsKey("pid") ||
            !"IDLE".Equals(health["state"]) || snap["session"]!=null)) return blocked;
        int session=Process.GetCurrentProcess().SessionId;
        using(var worker=Process.GetProcessById(Convert.ToInt32(health["pid"])))
        using(var guard=new BoundTask.LocalFiles())
        {
            bool nested=!true.Equals(snap["live"]);
            if(nested ? !LocalChild(state,session,worker.SessionId) :
                !ChildRole(state,preparing,session,worker.SessionId)) return blocked;
            string dir=Folder(id),intent=Path.Combine(dir,"intent.json");
            guard.Bind(intent,false);
            if(Digest(intent)!=expected) throw new InvalidDataException("Changed child intent");
            int parent=Convert.ToInt32(health["parent"]),child=worker.SessionId;
            long started=worker.StartTime.ToUniversalTime().Ticks;
            var key=String.Join("-",id,expected,parent,child,worker.Id,started);
            // Keep this outside the job. A planned job accepts only its original inputs.
            string proof=Path.Combine(Root,"child-"+key+".json");
            if(preparing && !File.Exists(proof))
            {
                guard.Bind(proof,true);
                New(proof,Zenny.Json(new {key,utc=DateTime.UtcNow.ToString("o"),state}));
            }
            if(!File.Exists(proof)) return new {status="BLOCKED",reason="Run art child prepare in the live parent"};
            guard.Bind(proof,false);
            var saved=Read(proof);
            var admission=(Map)saved["state"];
            if(!key.Equals(saved["key"]) || !ChildRole(admission,true,parent,child) ||
                Convert.ToInt32(((Map)((Map)admission["snapshot"])["health"])["pid"])!=worker.Id || worker.HasExited)
                throw new InvalidDataException("Reconcile parent and child");
            var parentEvidence=Digest(proof);
            if(preparing) return new {status="READY",job=id,parent,child,parentEvidence};
            var name="child-"+Guid.NewGuid().ToString("N")+".json";
            object result=op=="run" ? (object)Run(id) : op=="edit" ? Edit(id,"edit") : Verify(id);
            var record=new {job=id,operation=op,session,parent,parentEvidence,nested,intentSha256=expected,utc=DateTime.UtcNow.ToString("o"),result};
            var path=Path.Combine(dir,name);
            guard.Bind(path,true);
            New(path,Zenny.Json(record));
            return new {status="RECORDED",name,sha256=Digest(path),record};
        }
    }

    internal static Map Run(string id)
    {
        using (var g=new BoundTask.LocalFiles())
        using (var mutex=new Mutex(false,@"Local\ZennyHarnessArt"))
        {
            var intent=Bind(id,g);
            string dir=Folder(id), backend=(string)intent["backend"];
            bool project=backend=="GODOT_PROJECT" || backend=="THREE_VIEWER" || backend=="ART_DIRECTION";
            string app=project || backend=="PHYSICAL_PAINT" ? Device.Interpreter(g,Device.Pins()) : Find(backend=="BLENDER_NATIVE",g);
            try { if (!mutex.WaitOne(0)) throw new InvalidOperationException("Busy"); }
            catch (AbandonedMutexException) { }
            try
            {
                if (Directory.GetDirectories(dir).Length!=0 ||
                    Directory.GetFiles(dir).Length!=(backend=="THREE_VIEWER" || (intent.ContainsKey("sourceKra") && intent["sourceKra"]!=null)
                    ? 4 : intent["render"]!=null || (intent.ContainsKey("motion") && intent["motion"]!=null) ? 3 : 2))
                    throw new InvalidOperationException("Inspect existing job");
                if (!project && (Process.GetProcessesByName("krita").Length!=0 || Process.GetProcessesByName("blender").Length!=0))
                    throw new InvalidOperationException("Host occupied");
                New(Path.Combine(dir,"claimed"),id);
                using (var lease=File.OpenRead(Path.Combine(dir,"claimed")))
                {
                    object metrics;
                    if (backend=="KRITA_NATIVE") metrics=Desktop.PaintDocument(app,dir);
                    else if (backend=="BLENDER_NATIVE")
                    {
                        string script=Path.Combine(dir,"scene.py");
                        string code=Resource("art_retarget.py")+"\n"+Resource("art_speech.py")+"\n"+Resource("art_blender.py");
                        New(script,code);
                        g.Bind(script,false);
                        if (File.ReadAllText(script,Utf)!=code) throw new InvalidDataException();
                        metrics=RunWorker(app,"-b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 -P \""+script+"\" -- \""+dir+"\"",dir,null);
                    }
                    else if (project)
                    {
                        if (backend=="THREE_VIEWER") Three(g,(Map)intent["libraries"],dir);
                        metrics=ProjectWorker(app,dir,backend,g);
                    }
                    else metrics=RunWorker(app,"-I -B -S -X utf8 - \""+dir+"\"",dir,Resource("art_plan.py")+"\n"+Resource("art_physical.py"));
                    New(Path.Combine(dir,"metrics.json"),Zenny.Json(metrics));
                    return Verify(id);
                }
            }
            finally { mutex.ReleaseMutex(); }
        }
    }

    internal static Map Verify(string id,bool inspectLegacy=false)
    {
        using (var g=new BoundTask.LocalFiles())
        {
            var intent=Bind(id,g);
            var dir=Folder(id);
            string file=Path.Combine(dir,"done.json");
            g.Bind(file,false);
            var data=Read(file);
            if ((string)data["status"]!="EXPORTED" || (string)data["job"]!=id ||
                (string)data["plan"]!=(string)intent["plan"] || (string)data["backend"]!=(string)intent["backend"])
                throw new InvalidDataException();
            Action<string,string> verify=(name,key)=>{
                string path=Path.Combine(dir,name);
                g.Bind(path,false);
                if (Digest(path)!=(string)data[key]) throw new InvalidDataException();
            };
            verify("final.png","png");
            if ((string)data["backend"]=="KRITA_NATIVE") { verify("editable.kra","kra"); if(data.ContainsKey("catalog")) verify("presets.json","catalog"); }
            if ((string)data["backend"]=="BLENDER_NATIVE")
            {
                verify("editable.blend","blend");
                var plan=Read(Path.Combine(dir,"plan.json"));
                if(intent.ContainsKey("motion") && intent["motion"]!=null &&
                   !Equals(((Map)((Map)data["actor"])["retarget"])["sourceSha256"],intent["motion"]))
                    throw new InvalidDataException("Verify retarget evidence");
                var views=(Map)data["views"];
                foreach (string face in (System.Collections.IEnumerable)plan["views"])
                {
                    if (!Regex.IsMatch(face,@"\A(hero|front|side|rear)\z")) throw new InvalidDataException();
                    string path=Path.Combine(dir,face=="hero" ? "final.png" : face+".png");
                    g.Bind(path,false);
                    if (Digest(path)!=(string)((Map)views[face])["sha256"]) throw new InvalidDataException();
                }
                var exports=(Map)data["exports"];
                foreach (string fmt in (System.Collections.IEnumerable)plan["exports"])
                {
                    if (!Regex.IsMatch(fmt,@"\A(glb|obj|fbx)\z")) throw new InvalidDataException();
                    string path=Path.Combine(dir,"mechanism."+fmt);
                    g.Bind(path,false);
                    if (Digest(path)!=(string)exports[fmt]) throw new InvalidDataException();
                }
                if (Convert.ToDouble(plan["seconds"])>0)
                {
                    int expected=plan.ContainsKey("fps") ? checked((int)Math.Round(Convert.ToDouble(plan["seconds"])*Convert.ToDouble(plan["fps"]))) : 80;
                    if(expected<=0) throw new InvalidDataException();
                    if(!data.ContainsKey("frames") && inspectLegacy && !intent.ContainsKey("generation") &&
                        !plan.ContainsKey("fps") && Convert.ToInt32(data["frame"])==expected)
                    {
                        for(int i=1;i<=expected;i++)
                        {
                            string frame=Path.Combine(dir,"frames",i.ToString("D4")+".png");
                            g.Bind(frame,false);
                            using(var im=Image.FromFile(frame))
                                if(im.RawFormat.Guid!=System.Drawing.Imaging.ImageFormat.Png.Guid) throw new InvalidDataException();
                        }
                        data["status"]="LEGACY_UNVERIFIED";
                        data["missing"]="original frame hashes";
                    }
                    else
                    {
                    int n=0;
                    foreach (string hash in (System.Collections.IEnumerable)data["frames"])
                    {
                        string path=Path.Combine(dir,"frames",(++n).ToString("D4")+".png");
                        g.Bind(path,false);
                        if (Digest(path)!=hash) throw new InvalidDataException();
                    }
                    if (n!=expected || (data.ContainsKey("frame") && Convert.ToInt32(data["frame"])!=n)) throw new InvalidDataException();
                    }
                }
            }
            else if ((string)data["backend"]=="GODOT_PROJECT" || (string)data["backend"]=="THREE_VIEWER")
            {
                var files=(Map)data["files"];
                var required=new List<string>();
                if ((string)data["backend"]=="THREE_VIEWER")
                {
                    required.AddRange(new[]{"index.html","viewer.js","portable.html","study.glb"});
                    foreach(string key in ThreeFiles)
                        if (((Map)intent["libraries"]).ContainsKey(key)) required.Add("three/"+key);
                }
                else
                {
                    required.AddRange(GameSources(dir));
                    if (intent["render"]!=null) required.Add("ship.png");
                }
                foreach (var name in required)
                {
                    string path=Path.Combine(dir,"project",name.Replace('/',Path.DirectorySeparatorChar));
                    g.Bind(path,false);
                    if (Digest(path)!=(string)files[name]) throw new InvalidDataException();
                }
                if (files.Count!=required.Count) throw new InvalidDataException();
            }
            else if ((string)data["backend"]=="ART_DIRECTION")
            {
                var settings=(Map)Read(Path.Combine(dir,"plan.json"))["settings"];
                if (settings.ContainsKey("revision"))
                {
                    verify("mask.png","mask");
                    verify("review.png","review");
                }
            }
            else
            {
                verify("journal.jsonl","journal");
                // Older dry jobs published only the journal. A declared ORA must match.
                if ((string)data["backend"]=="PHYSICAL_PAINT" &&
                    (data.ContainsKey("ora") || Read(Path.Combine(dir,"plan.json")).ContainsKey("wet")))
                    verify("editable.ora","ora");
            }
            using (var image=Image.FromFile(Path.Combine(dir,"final.png")))
                if (image.RawFormat.Guid!=System.Drawing.Imaging.ImageFormat.Png.Guid) throw new InvalidDataException();
            string metric=Path.Combine(dir,"metrics.json");
            if(!File.Exists(metric) && inspectLegacy && !intent.ContainsKey("generation") &&
                "PHYSICAL_PAINT".Equals(data["backend"]) && !data.ContainsKey("ora"))
            {
                data["status"]="LEGACY_UNVERIFIED";
                data["missing"]="original worker metrics";
                return data;
            }
            g.Bind(metric,false);
            var resources=Read(metric);
            if (resources.ContainsKey("exit") && Convert.ToInt32(resources["exit"])!=0)
                throw new InvalidDataException();
            if ((string)data["backend"]=="KRITA_NATIVE" &&
                (!Equals(data["pid"],resources["pid"]) || !Equals(data["desktop"],resources["desktop"])))
                throw new InvalidDataException();
            data["resources"]=resources;
            return data;
        }
    }

    internal static object Command(string op, string id)
    {
        if (op=="doctor" || op=="capabilities") return Capabilities();
        if (op=="run") return Run(id);
        if (op=="export") return Verify(id);
        using (var g=new BoundTask.LocalFiles())
        {
            var intent=Bind(id,g);
            var dir=Folder(id);
            if (op=="retry")
            {
                if(Active(dir) || WorkerState(dir)!=null || !File.Exists(Path.Combine(dir,"claimed")))
                    throw new InvalidOperationException("Check worker before retry");
                var done=Path.Combine(dir,"done.json");
                string claimedPath=Path.Combine(dir,"claimed");
                g.Bind(claimedPath,false);
                g.Bind(done,false);
                var cancelled=Read(done);
                if(File.ReadAllText(claimedPath,Utf)!=id || !"CANCELLED".Equals(cancelled["status"]) ||
                   cancelled.ContainsKey("job") && !Equals(cancelled["job"],id) ||
                   cancelled.ContainsKey("plan") && !Equals(cancelled["plan"],intent["plan"]))
                    throw new InvalidOperationException("Only confirmed cancellation can be retried. Inspect uncertain effects.");
                string input=intent["parent"]==null && intent["render"]!=null ? Path.Combine(dir,"render.png") : null;
                return Prepared(Plan(Path.Combine(dir,"plan.json"),(string)intent["plan"],(string)intent["parent"],0,null,input,(string)intent["render"],Path.Combine(dir,"motion.glb")));
            }
            if (op=="status" || op=="preview")
            {
                bool active=Active(dir);
                bool claimed=File.Exists(Path.Combine(dir,"claimed"));
                if (!active && claimed && !File.Exists(Path.Combine(dir,"done.json")))
                    return new {job=id,status="RECONCILE",reason="Interrupted or orphaned worker",worker=WorkerState(dir)};
                foreach (var name in new[]{"done.json","progress.json"})
                {
                    var path=Path.Combine(dir,name);
                    if (!File.Exists(path)) continue;
                    var row=Read(path);
                    if ((string)row["status"]=="EXPORTED" && !active)
                    {
                        try { return Verify(id,true); }
                        catch(Exception ex) { return new {job=id,status="RECONCILE",reason="Missing, changed or invalid export",error=ex.GetType().Name}; }
                    }
                    if ((string)row["status"]=="EXPORTED") row["status"]="VERIFYING";
                    if(active) row["worker"]=WorkerState(dir);
                    if("RECONCILE".Equals(row["status"]) && "KRITA_NATIVE".Equals(intent["backend"]) && intent["render"]!=null)
                    {
                        using(var im=Image.FromFile(Path.Combine(dir,"render.png")))
                            row["inputSize"]=new[]{im.Width,im.Height};
                        row["canvas"]=Read(Path.Combine(dir,"plan.json"))["canvas"];
                    }
                    return row;
                }
                return new {job=id,status=active?"RUNNING":"PLANNED",worker=active?WorkerState(dir):null};
            }
            if (op=="abort" || op=="pause" || op=="cancel" || op=="resume")
            {
                if (!Active(dir) || File.Exists(Path.Combine(dir,"done.json")))
                    throw new InvalidOperationException();
                var path=Path.Combine(dir,op=="cancel" || op=="abort" ? op : "pause");
                if (op=="resume") File.Delete(path);
                else New(path,id);
                return new {job=id,request=op};
            }
            throw new ArgumentException();
        }
    }
}
