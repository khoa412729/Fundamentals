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

    internal static object Capabilities()
    {
        string python = Dependency("PHYSICAL_PAINT");
        return new { version=1, GODOT_PROJECT=python, THREE_VIEWER="Requires pinned Python + local three.path", ART_DIRECTION="Requires pinned Python + OpenCV + NumPy",
            guides=Guides, studies=new[]{"wet","glaze","focus","grade","courier","damper","signal"}, MS_PAINT_NATIVE="BLOCKED_NO_DOCUMENT_BINDING",
            KRITA_NATIVE=Dependency("KRITA_NATIVE"), BLENDER_NATIVE=Dependency("BLENDER_NATIVE"),
            PHYSICAL_PAINT=python, MATERIAL_MAKER_18=MaterialMaker.Doctor(), fallback=false };
    }

    static Map Read(string path)
    {
        using (var s = new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read|FileShare.Delete))
        using (var r = new StreamReader(s,Utf))
        {
            if (s.Length>262144) throw new InvalidDataException();
            return new JavaScriptSerializer { RecursionLimit=16 }.Deserialize<Map>(r.ReadToEnd());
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

    internal static string Plan(string source, string digest, string parent = null, int through = 0, string replay = null, string plate = null, string plateHash = null)
    {
        using (var g = new BoundTask.LocalFiles())
        {
            g.Bind(source,false);
            if (Digest(source)!=digest || Path.GetExtension(source)!=".json") throw new InvalidDataException();
            string backend = (string)Read(source)["backend"];
            if (backend!="KRITA_NATIVE" && backend!="BLENDER_NATIVE" && backend!="PHYSICAL_PAINT" && backend!="GODOT_PROJECT" && backend!="THREE_VIEWER" && backend!="ART_DIRECTION")
                throw new NotSupportedException();
            if (parent!=null && plate!=null) throw new ArgumentException();
            if (backend=="THREE_VIEWER" && parent==null) throw new ArgumentException("Choose a Blender export");
            if ((parent!=null || plate!=null) && backend!="KRITA_NATIVE" && backend!="ART_DIRECTION" &&
                backend!="THREE_VIEWER" && backend!="GODOT_PROJECT")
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
            string model=null;
            Map libraries=null;
            if (parent!=null)
            {
                var origin=Verify(parent);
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
            New(Path.Combine(dir,"intent.json"),Zenny.Json(new {job=id,backend,plan=digest,parent,replay,model,libraries,
                render=parent==null && plate==null ? null : Digest(Path.Combine(dir,"render.png"))}));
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
            long peak=0;
            while (!p.WaitForExit(150))
            {
                if (clock.ElapsedMilliseconds>3600000) { p.Kill(); throw new TimeoutException(); }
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
                    Directory.GetFiles(dir).Length!=(backend=="THREE_VIEWER" ? 4 : intent["render"]==null ? 2 : 3))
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
                        New(script,Resource("art_blender.py"));
                        g.Bind(script,false);
                        if (File.ReadAllText(script,Utf)!=Resource("art_blender.py")) throw new InvalidDataException();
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

    internal static Map Verify(string id)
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
            if ((string)data["backend"]=="KRITA_NATIVE") verify("editable.kra","kra");
            if ((string)data["backend"]=="BLENDER_NATIVE")
            {
                verify("editable.blend","blend");
                var plan=Read(Path.Combine(dir,"plan.json"));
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
                if (Convert.ToInt32(plan["seconds"])>0)
                {
                    int n=0;
                    foreach (string hash in (System.Collections.IEnumerable)data["frames"])
                    {
                        string path=Path.Combine(dir,"frames",(++n).ToString("D4")+".png");
                        g.Bind(path,false);
                        if (Digest(path)!=hash) throw new InvalidDataException();
                    }
                    if (n!=80) throw new InvalidDataException();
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
                    required.AddRange(GameFiles);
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
            if (op=="status" || op=="preview")
            {
                bool active=Active(dir);
                bool claimed=File.Exists(Path.Combine(dir,"claimed"));
                if (!active && claimed && !File.Exists(Path.Combine(dir,"done.json")))
                    return new {job=id,status="RECONCILE"};
                foreach (var name in new[]{"done.json","progress.json"})
                {
                    var path=Path.Combine(dir,name);
                    if (!File.Exists(path)) continue;
                    var row=Read(path);
                    if ((string)row["status"]=="EXPORTED" && !active)
                    {
                        try { return Verify(id); }
                        catch { return new {job=id,status="RECONCILE"}; }
                    }
                    if ((string)row["status"]=="EXPORTED") row["status"]="VERIFYING";
                    return row;
                }
                return new {job=id,status=File.Exists(Path.Combine(dir,"claimed"))?"CHECK_WORKER":"PLANNED"};
            }
            if (op=="pause" || op=="cancel" || op=="resume")
            {
                if (!Active(dir) || File.Exists(Path.Combine(dir,"done.json")))
                    throw new InvalidOperationException();
                var path=Path.Combine(dir,op=="cancel"?"cancel":"pause");
                if (op=="resume") File.Delete(path);
                else New(path,id);
                return new {job=id,request=op};
            }
            throw new ArgumentException();
        }
    }
}
