using System;
using System.Collections.Generic;
using System.IO;
using System.Diagnostics;
using System.Web.Script.Serialization;
using System.Text.RegularExpressions;
using Map = System.Collections.Generic.Dictionary<string,object>;

internal static partial class Art
{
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
        "direction","painting","form","play","assets","layout","landscape","figures","materials"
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
            foreach (string name in backend=="THREE_VIEWER" ? new[]{"index.html","viewer.js"} : GameFiles)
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
            string name="lesson-"+Guid.NewGuid().ToString("N")+".json";
            string path=Path.Combine(Folder(job),name);
            g.Bind(path,true);
            New(path,Zenny.Json(new {job,png=receipt["png"],plan=receipt["plan"],role="observation",
                recordedUtc=DateTime.UtcNow.ToString("o"),note}));
            return new {job,name,sha256=Digest(path)};
        }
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
                                results.Add(row);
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
