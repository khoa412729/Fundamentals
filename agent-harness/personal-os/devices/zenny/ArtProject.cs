using System;
using System.Collections.Generic;
using System.IO;
using System.Diagnostics;
using System.Web.Script.Serialization;
using System.Text.RegularExpressions;
using Map = System.Collections.Generic.Dictionary<string,object>;

internal static partial class Art
{
    static readonly string[] HarborFiles = {
        "harbor.gd","harbor.tscn","harbor_test.gd","project.godot","flight.json","impact.wav","relay.wav"
    };
    static string[] GameSources(string dir)
    {
        var spec=(Map)Read(Path.Combine(dir,"plan.json"))["settings"];
        return spec.ContainsKey("mode") && "harbor".Equals(spec["mode"]) ? HarborFiles : GameFiles;
    }
    static readonly string[] GameFiles = {
        "flight.gd", "flight.tscn", "flight_test.gd", "project.godot", "sky.gdshader",
        "flight.json", "impact.wav", "relay.wav"
    };
    static readonly string[] ThreeFiles = {
        "LICENSE","build/three.module.js","examples/jsm/controls/OrbitControls.js",
        "examples/jsm/loaders/GLTFLoader.js","examples/jsm/utils/BufferGeometryUtils.js",
        "build/three.core.js","examples/jsm/utils/SkeletonUtils.js"
    };

    // The trusted local installation selects Three.js. No package path in the plan.
    static Map Three(BoundTask.LocalFiles guard,Map pins,string dir)
    {
        string config=Path.Combine(Root,"three.path");
        guard.Bind(config,false);
        string local=File.ReadAllText(config,Utf).Trim();
        Map result=new Map();
        foreach (var key in ThreeFiles)
        {
            string name=key.Replace('/',Path.DirectorySeparatorChar);
            string source=Path.Combine(local,name);
            if ((key=="build/three.core.js" || key.EndsWith("/SkeletonUtils.js")) && !File.Exists(source)) continue;
            guard.Bind(source,false);
            result[key]=Digest(source);
            if (dir==null) continue;
            if (!Equals(result[key],pins[key])) throw new InvalidDataException();
            string target=Path.Combine(dir,"three",name);
            Directory.CreateDirectory(Path.GetDirectoryName(target));
            guard.Bind(target,true);
            File.Copy(source,target);
            guard.Bind(target,false);
            if (!Equals(result[key],Digest(target))) throw new InvalidDataException();
        }
        if (dir!=null && pins.Count!=result.Count) throw new InvalidDataException();
        return result;
    }

    static readonly string[] Guides = {
        "direction","painting","form","play","assets","layout","landscape","figures","materials","production","critique","archive","cuts","derivatives","comparison","taste"
    };

    internal static object Guide(string topic)
    {
        if (Array.IndexOf(Guides,topic)<0) throw new ArgumentException();
        return new {topic,role="advisory",text=Resource("guide-"+topic)};
    }

    static object ProjectWorker(string app,string dir,string backend,BoundTask.LocalFiles guard)
    {
        // The job contains data. Execute only embedded code, never import a project module.
        string code="__name__='studio'\n";
        if (backend=="GODOT_PROJECT" || backend=="THREE_VIEWER")
        {
            var folder=Directory.CreateDirectory(Path.Combine(dir,"play_study"));
            foreach (string name in backend=="THREE_VIEWER" ? new[]{"index.html","viewer.js"} : GameSources(dir))
            {
                if (name.EndsWith(".wav") || name.EndsWith(".json")) continue;
                string text=Resource("play-"+name), path=Path.Combine(folder.FullName,name);
                New(path,text);
                guard.Bind(path,false);
                if (File.ReadAllText(path,Utf)!=text) throw new InvalidDataException();
            }
            code+="import sys, os\n__file__=os.path.join(sys.argv[-1], 'art_play.py')\n"+Resource("art_play.py");
        }
        else
        {
            // Allow installed numeric libraries without processing .pth files or caller PYTHONPATH.
            code+="import sys, sysconfig\nsys.path.append(sysconfig.get_path('platlib'))\n"+Resource("art_direction.py");
        }
        return RunWorker(app,"-I -B -S -X utf8 - \""+dir+"\"",dir,code+"\n"+Resource("art_project.py"));
    }

    internal static Map Assets(string action,string source,string key,string variant)
    {
        using (var g=new BoundTask.LocalFiles())
        {
            string py=Device.Interpreter(g,Device.Pins());
            string dir=Path.Combine(Root,"assets");
            Directory.CreateDirectory(Root);
            g.Bind(Path.Combine(Root,"probe"),true);
            Directory.CreateDirectory(dir);
            g.Bind(Path.Combine(dir,"probe"),true);
            var info=new ProcessStartInfo(py,"-I -B -S -X utf8 -") {
                UseShellExecute=false, CreateNoWindow=true, WorkingDirectory=Path.GetDirectoryName(py),
                RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,
                StandardOutputEncoding=Utf
            };
            WorkerEnvironment.Apply(info);
            info.EnvironmentVariables["LOCALAPPDATA"]=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            // Only base64-encoded JSON data crosses the boundary into the embedded adapter.
            string data=Convert.ToBase64String(Utf.GetBytes(Zenny.Json(new[]{action,source,key,variant})));
            using (var p=Process.Start(info))
            {
                var output=p.StandardOutput.ReadToEndAsync();
                var error=p.StandardError.ReadToEndAsync();
                p.StandardInput.Write("__name__='studio'\n"+Resource("art_assets.py")+
                    "\nimport base64\nprint(json.dumps(request(*json.loads(base64.b64decode('"+data+"')))))\n");
                p.StandardInput.Close();
                p.WaitForExit();
                if (p.ExitCode!=0)
                {
                    var lines=error.Result.Trim().Split('\n');
                    throw new InvalidDataException(lines[lines.Length-1]);
                }
                return new JavaScriptSerializer {MaxJsonLength=int.MaxValue}.Deserialize<Map>(output.Result);
            }
        }
    }

    internal static object Prepared(string job)
    {
        return new {job,intentSha256=Digest(Path.Combine(Folder(job),"intent.json")),status="PLANNED"};
    }

    internal static object Picture(string job)
    {
        var receipt=Verify(job);
        string path=Path.Combine(Folder(job),"final.png");
        using (var g=new BoundTask.LocalFiles())
        {
            g.Bind(path,false);
            if (Digest(path)!=(string)receipt["png"]) throw new InvalidDataException();
            return new { isError=false,content=new object[] {
                new {type="text",text=Zenny.Json(receipt)},
                new {type="image",mimeType="image/png",data=Convert.ToBase64String(File.ReadAllBytes(path))}
            }};
        }
    }

    internal static object Reuse(string job)
    {
        Verify(job);
        using(var g=new BoundTask.LocalFiles())
        {
            var source=Bind(job,g);
            var dir=Folder(job);
            var plate=source["render"]!=null && source["parent"]==null ? Path.Combine(dir,"render.png") : null;
            return Prepared(Plan(Path.Combine(dir,"plan.json"),(string)source["plan"],(string)source["parent"],0,null,plate,(string)source["render"],Path.Combine(dir,"motion.glb")));
        }
    }

    static string Kind(Map note)
    {
        string kind=note.ContainsKey("kind")?(string)note["kind"]:"observation";
        if(Array.IndexOf(new[]{"observation","hypothesis","technique","failure","correction","alternative","owner-feedback"},kind)<0)
            throw new ArgumentException("Unknown lesson kind. Preferences belong in the owner settings.");
        return kind;
    }

    // Resolve fixed slots from an ID. A handoff path never selects what MCP reads.
    static string EditFolder(string id)
    {
        if(!Regex.IsMatch(id,@"\A[a-f0-9]{32}\z")) throw new ArgumentException("Select a revision ID");
        return Path.Combine(Root,"edits",id);
    }

    static string CheckedFile(BoundTask.LocalFiles g,string dir,string name,object hash)
    {
        string path=Path.Combine(dir,name);
        g.Bind(path,false);
        if(!Equals(hash,Digest(path))) throw new InvalidDataException("Changed "+name);
        return path;
    }

    static Map Evidence(BoundTask.LocalFiles g,string id,string job=null)
    {
        string dir=EditFolder(id),file=Path.Combine(dir,"handoff.json");
        g.Bind(file,false);
        var receipt=Read(file);
        if(!Equals(receipt["revision"],id) || !Equals(receipt["status"],"VERIFIED"))
            throw new InvalidDataException("Unverified revision");
        if(receipt.ContainsKey("main") && Equals(receipt["main"],"board.png"))
        {
            if(job!=null) throw new ArgumentException("Select a paint revision");
            CheckedFile(g,dir,"board.png",receipt["sha256"]);
            CheckedFile(g,dir,"observations.json",receipt["observationsSha256"]);
            CheckedFile(g,dir,"recipe.json",receipt["recipeSha256"]);
            return new Map {{"revision",id},{"png",receipt["sha256"]},{"handoff",Digest(file)},{"main","board.png"}};
        }
        if(!receipt.ContainsKey("ora") || !Equals(receipt["ora"],receipt["sha256"]) ||
           (job!=null && !Equals(job,receipt["job"]))) throw new ArgumentException("Check paint job and revision");
        CheckedFile(g,dir,"editable.ora",receipt["ora"]);
        CheckedFile(g,dir,"final.png",receipt["png"]);
        return new Map {{"revision",id},{"png",receipt["png"]},{"ora",receipt["ora"]},
            {"job",receipt["job"]},{"handoff",Digest(file)},{"main","final.png"}};
    }

    internal static object InspectRevision(string id)
    {
        using(var g=new BoundTask.LocalFiles())
        {
            var evidence=Evidence(g,id);
            string path=Path.Combine(EditFolder(id),(string)evidence["main"]);
            return new {isError=false,content=new object[] {
                new {type="text",text=Zenny.Json(evidence)},
                new {type="image",mimeType="image/png",data=Convert.ToBase64String(File.ReadAllBytes(path))}
            }};
        }
    }

    static Map Proofs(BoundTask.LocalFiles g,string job,Map note)
    {
        var proofs=new Map();
        if(note.ContainsKey("revision")) proofs["revision"]=Evidence(g,(string)note["revision"],job);
        if(note.ContainsKey("beforeRevision"))
            proofs["beforeRevision"]=Evidence(g,(string)note["beforeRevision"],
                note.ContainsKey("beforeJob")?(string)note["beforeJob"]:job);
        if(note.ContainsKey("comparison"))
        {
            string id=(string)note["comparison"];
            var board=Evidence(g,id);
            if(!Equals(board["main"],"board.png")) throw new ArgumentException("Choose a comparison board");
            var inputs=(Map)Read(Path.Combine(EditFolder(id),"recipe.json"))["inputs"];
            var expected=new List<object>();
            expected.Add(proofs.ContainsKey("revision") ? ((Map)proofs["revision"])["png"] : Verify(job)["png"]);
            if(proofs.ContainsKey("beforeRevision")) expected.Add(((Map)proofs["beforeRevision"])["png"]);
            else if(note.ContainsKey("beforeJob")) expected.Add(Verify((string)note["beforeJob"])["png"]);
            foreach(var hash in expected)
            {
                bool included=false;
                foreach(Map input in inputs.Values) if(Equals(input["sha256"],hash)) included=true;
                if(!included) throw new ArgumentException("Include the selected image in the board");
            }
            proofs["comparison"]=board;
        }
        return proofs;
    }

    // Keep the decision in a normal lesson and recover its measurements
    // from the hash-checked observation file, never from caller-supplied paths.
    static Map RegionStudy(Map note,Map proofs)
    {
        if(!note.ContainsKey("studyRegion")) return null;
        if(!proofs.ContainsKey("comparison")) throw new ArgumentException("Choose a verified comparison");
        string region=(string)note["studyRegion"];
        string picked=note.ContainsKey("pickedInput")?(string)note["pickedInput"]:null;
        if(String.IsNullOrWhiteSpace(region)) throw new ArgumentException("Choose a named region");
        var board=(Map)proofs["comparison"];
        var doc=Read(Path.Combine(EditFolder((string)board["revision"]),"observations.json"));
        if(!Equals(doc["boardSha256"],board["png"])) throw new InvalidDataException("Check board image");
        var readings=new Map();
        bool found=picked==null;
        foreach(Map row in (System.Collections.IEnumerable)doc["rows"])
        {
            string label=(string)row["label"];
            if(!row.ContainsKey("regions") || !((Map)row["regions"]).ContainsKey(region))
                throw new ArgumentException("Region missing in comparison");
            if(label==picked && !Equals(row["role"],"reference")) found=true;
            var reading=new Map {{"png",row["sha256"]},{"role",row["role"]},
                {"region",((Map)row["regions"])[region]}};
            foreach(string key in new[]{"critique","cropStudy","roleColors"})
                if(row.ContainsKey(key)) reading[key]=row[key];
            readings.Add(label,reading);
        }
        if(!found) throw new ArgumentException("Choose a non-reference input or omit pickedInput");
        return new Map {{"name",region},{"pickedInput",picked},{"width",doc["width"]},
            {"ground",doc["ground"]},{"readings",readings}};
    }

    static Map Recheck(BoundTask.LocalFiles g,string job,Map row)
    {
        if(!row.ContainsKey("proofs")) return new Map(); // Earlier free-form notes.
        var saved=(Map)row["proofs"];
        var actual=Proofs(g,job,(Map)row["note"]);
        if(saved.Count!=actual.Count) throw new InvalidDataException();
        foreach(var pair in actual)
        {
            var old=(Map)saved[pair.Key];
            foreach(var field in (Map)pair.Value)
                if(!Equals(field.Value,old[field.Key])) throw new InvalidDataException("Stale evidence");
        }
        return actual;
    }

    // Attach the observation to the existing local job. Never update owner defaults.
    internal static object Note(string job,string source,string sha)
    {
        var receipt=Verify(job);
        using (var g=new BoundTask.LocalFiles())
        {
            g.Bind(source,false);
            if (Path.GetExtension(source)!=".json" || Digest(source)!=sha) throw new InvalidDataException();
            var note=Read(source);
            if (!(note["project"] is string) || !(note["observation"] is string)) throw new ArgumentException();
            var proofs=Proofs(g,job,note);
            RegionStudy(note,proofs);
            string name="lesson-"+Guid.NewGuid().ToString("N")+".json";
            string path=Path.Combine(Folder(job),name);
            g.Bind(path,true);
            New(path,Zenny.Json(new {job,png=receipt["png"],plan=receipt["plan"],role="observation",kind=Kind(note),proofs,
                before=note.ContainsKey("beforeJob") ? Verify((string)note["beforeJob"])["png"] : null,
                recordedUtc=DateTime.UtcNow.ToString("o"),note}));
            return new {job,name,sha256=Digest(path)};
        }
    }

    // Compare a small layout in premultiplied colour over a neutral ground.
    // Distance orders previous examples, never ranks the quality of the artwork.
    static int[] Layout(string job,Map receipt,string revision=null)
    {
        using (var guard=new BoundTask.LocalFiles())
        {
            string path=Path.Combine(revision==null ? Folder(job) : EditFolder(revision),"final.png");
            guard.Bind(path,false);
            using (var f=File.OpenRead(path))
            {
                if (!Equals(Zenny.Hash(f),receipt["png"])) throw new InvalidDataException();
                f.Position=0;
                using (var image=System.Drawing.Image.FromStream(f))
                using (var tile=new System.Drawing.Bitmap(32,32))
                {
                    using (var g=System.Drawing.Graphics.FromImage(tile))
                    {
                        g.Clear(System.Drawing.Color.Gray);
                        g.InterpolationMode=System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;
                        g.DrawImage(image,0,0,32,32);
                    }
                    int[] values=new int[32*32*3];
                    int i=0;
                    for(int y=0;y<32;y++) for(int x=0;x<32;x++)
                    {
                        var p=tile.GetPixel(x,y);
                        values[i++]=p.R; values[i++]=p.G; values[i++]=p.B;
                    }
                    return values;
                }
            }
        }
    }

    // Coarse RGB occupancy is independent of position. Local value gradients
    // preserve the placement and direction of boundaries even after a recolour.
    static double[] Distances(int[] lhs,int[] rhs)
    {
        var bins=new int[64];
        double edge=0;
        foreach(var rgb in new[]{lhs,rhs})
        {
            var light=new double[rgb.Length/3];
            int sign=rgb==lhs?1:-1;
            for(int i=0;i<light.Length;i++)
            {
                int r=rgb[3*i],g=rgb[3*i+1],b=rgb[3*i+2];
                bins[16*(r/64)+4*(g/64)+b/64]+=sign;
                light[i]=.2126*r+.7152*g+.0722*b;
            }
            if(rgb==lhs) continue;
            for(int i=33;i<light.Length;i++)
            {
                if(i%32==0) continue;
                foreach(int j in new[]{i-1,i-32})
                    edge+=Math.Abs(light[i]-light[j]-(.2126*(lhs[3*i]-lhs[3*j])+
                        .7152*(lhs[3*i+1]-lhs[3*j+1])+.0722*(lhs[3*i+2]-lhs[3*j+2])));
            }
        }
        int count=0;
        foreach(var b in bins) count+=Math.Abs(b);
        return new[]{count/2048.0,edge/(2*31*31)};
    }

    internal static object Related(string job,string context="")
    {
        int[] target=Layout(job,Verify(job));
        var rows=new List<Map>();
        var skipped=new List<string>();
        foreach (string dir in Directory.EnumerateDirectories(Root))
        {
            string id=Path.GetFileName(dir);
            if (id==job || !Regex.IsMatch(id,@"\A[a-f0-9]{32}\z")) continue;
            try
            {
                using (var guard=new BoundTask.LocalFiles())
                {
                    guard.Bind(Path.Combine(dir,"intent.json"),false);
                    var files=Directory.GetFiles(dir,"lesson-*.json");
                    if (files.Length==0) continue;
                    var source=Verify(id);
                    int[] original=null;
                    foreach(var path in files)
                    {
                        try
                        {
                            guard.Bind(path,false);
                            var item=Read(path);
                            if (!Equals(item["job"],id) || !Equals(item["png"],source["png"]) ||
                                !Equals(item["plan"],source["plan"]) || !Equals(item["role"],"observation"))
                                throw new InvalidDataException();
                            var note=(Map)item["note"];
                            if(context.Length!=0 && Zenny.Json(note).IndexOf(context,StringComparison.OrdinalIgnoreCase)<0) continue;
                            var proofs=Recheck(guard,id,item);
                            int[] other=proofs.ContainsKey("revision") ?
                                Layout(id,(Map)proofs["revision"],(string)note["revision"]) :
                                (original ?? (original=Layout(id,source)));
                            var distance=Distances(target,other);
                            int difference=0;
                            for(int i=0;i<target.Length;i++) difference+=Math.Abs(target[i]-other[i]);
                            rows.Add(new Map {{"proofs",proofs},{"study",RegionStudy(note,proofs)},{"paletteDistance",distance[0]},{"edgeDistance",distance[1]},
                                {"kind",Kind(note)},{"recipe",source["plan"]},{"job",id},{"meanChannelDistance",difference/(double)target.Length},
                                {"backend",source["backend"]},{"note",item["note"]},{"sha256",Digest(path)}});
                        }
                        catch(Exception) { skipped.Add(id+"/"+Path.GetFileName(path)); }
                    }
                }
            }
            catch(Exception) { skipped.Add(id); }
        }
        Func<Map,double> distanceTo=row=>(double)row["meanChannelDistance"]/255+
            (double)row["edgeDistance"]/255+(double)row["paletteDistance"];
        rows.Sort((a,b)=>distanceTo(a).CompareTo(distanceTo(b)));
        return new {job,role="Historical observations only. Inspect the images and check fit for the current brief.",
                    results=rows,skipped};
    }

    internal static object Recall(string query)
    {
        var results=new List<Map>();
        var skipped=new List<string>();
        if (Directory.Exists(Root))
        foreach (string dir in Directory.EnumerateDirectories(Root))
        {
            string id=Path.GetFileName(dir);
            if (!Regex.IsMatch(id,@"\A[a-f0-9]{32}\z")) continue;
            try
            {
                using (var g=new BoundTask.LocalFiles())
                {
                    g.Bind(Path.Combine(dir,"intent.json"),false);
                    foreach (var path in Directory.EnumerateFiles(dir,"lesson-*.json"))
                    {
                        try
                        {
                            g.Bind(path,false);
                            var text=File.ReadAllText(path,Utf);
                            var row=new JavaScriptSerializer {MaxJsonLength=int.MaxValue}.Deserialize<Map>(text);
                            if (id.Equals(row["job"]) && text.IndexOf(query,StringComparison.OrdinalIgnoreCase)>=0)
                            {
                                var proofs=Recheck(g,id,row);
                                var study=RegionStudy((Map)row["note"],proofs);
                                if(study!=null) row["study"]=study;
                                results.Add(row);
                            }
                        }
                        catch (Exception) { skipped.Add(id+"/"+Path.GetFileName(path)); }
                    }
                }
            }
            catch (Exception) { skipped.Add(id); }
        }
        return new {role="historical observations; verify outputs before reuse",results,skipped};
    }
}
