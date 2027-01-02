using System;
using System.Diagnostics;
using System.IO;
using System.Web.Script.Serialization;
using Map = System.Collections.Generic.Dictionary<string,object>;

internal static partial class Art
{
    // Like three.path, bindings live on this computer. Recipes cannot select programs.
    static string ProgramPath(string name, BoundTask.LocalFiles guard)
    {
        if(name=="blender") return Find(true,guard);
        string config=Path.Combine(Root,"tools.json");
        guard.Bind(config,false);
        var tool=(Map)Read(config)[name];
        string path=(string)tool["path"];
        guard.Bind(path,false);
        string stem=Path.GetFileNameWithoutExtension(path).ToLowerInvariant();
        if(Path.GetExtension(path).ToLowerInvariant()!=".exe" ||
            !(stem==name || name=="godot" && stem.StartsWith("godot_v",StringComparison.Ordinal)) ||
            !Equals(Digest(path),tool["sha256"])) throw new InvalidDataException("Check "+name);
        return path;
    }

    static Map PythonTask(BoundTask.LocalFiles guard,object payload,params string[] modules)
    {
        string python=Device.Interpreter(guard,Device.Pins());
        string code="__name__='studio'\nimport sys,sysconfig,base64,json\nsys.path.append(sysconfig.get_path('platlib'))\n";
        foreach(string module in modules) code+=Resource(module)+"\n";
        code+=Resource("art_production.py")+"\nprint(json.dumps(produce(json.loads(base64.b64decode('"+
            Convert.ToBase64String(Utf.GetBytes(Zenny.Json(payload)))+"')))))\n";
        var info=new ProcessStartInfo(python,"-I -B -S -X utf8 -") {
            UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=Path.GetDirectoryName(python),
            RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,
            StandardOutputEncoding=Utf,StandardErrorEncoding=Utf
        };
        WorkerEnvironment.Apply(info);
        using(var p=Process.Start(info))
        {
            var output=p.StandardOutput.ReadToEndAsync();
            var error=p.StandardError.ReadToEndAsync();
            var bytes=Utf.GetBytes(code);
            p.StandardInput.BaseStream.Write(bytes,0,bytes.Length);
            p.StandardInput.Close();
            p.WaitForExit();
            if(p.ExitCode!=0)
            {
                var lines=error.Result.Trim().Split('\n');
                throw new ArgumentException(lines[lines.Length-1]);
            }
            return new JavaScriptSerializer {MaxJsonLength=int.MaxValue}.Deserialize<Map>(output.Result);
        }
    }

    static Map Probe()
    {
        using(var g=new BoundTask.LocalFiles())
        {
            var tools=new Map();
            foreach(string name in new[]{"godot","inkscape","ffmpeg","ffprobe"})
            {
                try { tools[name]=ProgramPath(name,g); }
                catch(Exception e) { tools[name]=null; tools[name+"Error"]=e.GetType().Name; }
            }
            try { return PythonTask(g,new {tools}); }
            catch(Exception e) { return new Map {{"error",e.GetType().Name}}; }
        }
    }

    // The file picker supplies only the selected files. Generate the same
    // pinned recipe as CLI and keep its copy with the new handoff.
    internal static Map Selection(string op,string[] paths)
    {
        if(paths.Length==0 || (op!="archive" && op!="compare" && paths.Length!=1)) throw new ArgumentException();
        if(op!="archive" && op!="restore" && op!="derive" && op!="compare") throw new ArgumentException();
        var inputs=new Map(StringComparer.OrdinalIgnoreCase);
        using(var guard=new BoundTask.LocalFiles())
        {
            foreach(var path in paths)
            {
                guard.Bind(path,false);
                var key=op=="compare" ? "view"+(inputs.Count+1) : op=="restore"?"archive":op=="derive"?"model":Path.GetFileName(path);
                inputs.Add(key,new {path,sha256=Digest(path)});
            }
        }
        string file=Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString("N")+".json");
        byte[] data=Utf.GetBytes(Zenny.Json(new {operation=op,inputs}));
        using(var stream=new FileStream(file,FileMode.CreateNew,FileAccess.Write))
            stream.Write(data,0,data.Length);
        try
        {
            using(var expected=new MemoryStream(data)) return Produce(file,Zenny.Hash(expected));
        }
        finally { File.Delete(file); }
    }

    internal static Map Produce(string file,string hash)
    {
        using(var g=new BoundTask.LocalFiles())
        {
            g.Bind(file,false);
            if(Path.GetExtension(file)!=".json" || Digest(file)!=hash) throw new InvalidDataException();
            var recipe=Read(file);
            string op=(string)recipe["operation"];
            var tools=new Map();
            string[] modules;
            string job=null;
            var expected=new Map();
            string script=null;
            if(op=="vector")
            {
                tools["inkscape"]=ProgramPath("inkscape",g);
                modules=new[]{"art_vector.py"};
            }
            else if(op=="material") modules=new[]{"art_material.py"};
            else if(op=="proofs") modules=new[]{"art_direction.py"};
            else if(op=="mix") modules=new[]{"art_media.py","art_audacity.py"};
            else if(op=="package") modules=new[]{"art_assets.py"};
            else if(op=="archive" || op=="restore") modules=new[]{"art_archive.py"};
            else if(op=="compare") modules=new[]{"art_critique.py","art_compare.py","art_flip.py"};
            else if(op=="cut")
            {
                tools["ffmpeg"]=ProgramPath("ffmpeg",g);
                tools["ffprobe"]=ProgramPath("ffprobe",g);
                modules=new[]{"art_video.py"};
            }
            else if(op=="surface" || op=="derive")
            {
                tools["blender"]=ProgramPath("blender",g);
                script=Resource("art_surface.py");
                modules=new string[0];
            }
            else if(op=="video" || op=="playtest")
            {
                var id=(string)recipe["job"];
                var receipt=Verify(id);
                job=Folder(id);
                if(op=="video")
                {
                    if(!"BLENDER_NATIVE".Equals(receipt["backend"]) || !receipt.ContainsKey("frames"))
                        throw new ArgumentException("Choose verified animation");
                    tools["ffmpeg"]=ProgramPath("ffmpeg",g);
                    tools["ffprobe"]=ProgramPath("ffprobe",g);
                    modules=new[]{"art_video.py"};
                }
                else
                {
                    if(!"GODOT_PROJECT".Equals(receipt["backend"])) throw new ArgumentException("Choose verified Godot project");
                    tools["godot"]=ProgramPath("godot",g);
                    var files=GameSources(job);
                    foreach(var name in files)
                    {
                        if(name.EndsWith(".json") || name.EndsWith(".wav")) continue;
                        string template=Resource("play-"+name);
                        if(files==HarborFiles && name=="project.godot")
                            template=template.Replace("Cinder Reef","Night Ferry").Replace("flight.tscn","harbor.tscn");
                        expected[name]=template;
                    }
                    modules=new[]{"art_preview.py"};
                }
            }
            else throw new ArgumentException("Unknown production operation");
            var inputs=new Map();
            if(recipe.ContainsKey("inputs"))
                foreach(var item in (Map)recipe["inputs"])
                {
                    var data=(Map)item.Value;
                    string src=(string)data["path"];
                    g.Bind(src,false);
                    if(!Equals(Digest(src),data["sha256"])) throw new ArgumentException("Changed input "+item.Key);
                    inputs[item.Key]=src;
                }
            string folder=Path.Combine(Root,"edits",Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(Path.GetDirectoryName(folder));
            g.Bind(Path.Combine(Path.GetDirectoryName(folder),"probe"),true);
            Directory.CreateDirectory(folder);
            g.Bind(Path.Combine(folder,"recipe.json"),true);
            File.Copy(file,Path.Combine(folder,"recipe.json"));
            var result=PythonTask(g,new {tools,inputs,recipe,folder,job,expected,script},modules);
            // Receipts use portable paths. Bind only a canonical, local descendant.
            string main=Path.Combine(folder,((string)result["main"]).Replace('/',Path.DirectorySeparatorChar));
            if(!main.StartsWith(folder+Path.DirectorySeparatorChar,StringComparison.Ordinal)) throw new InvalidDataException();
            g.Bind(main,false);
            result["summary"]=main;
            result["sha256"]=Digest(main);
            result["recipeSha256"]=hash;
            if(job!=null) result["job"]=recipe["job"];
            result["revision"]=Path.GetFileName(folder);
            result["status"]="VERIFIED";
            New(Path.Combine(folder,"handoff.json"),Zenny.Json(result));
            return result;
        }
    }
}
