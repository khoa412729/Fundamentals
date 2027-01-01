using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Map = System.Collections.Generic.Dictionary<string,object>;

// One trusted local graph per process. No PowerShell profile, external bridge or GUI configuration.
internal static class MaterialMaker
{
    const string EnginePin = "db80a31620e44c25c1c590c58766ed12bc3efe9ee47bbc6029bc11b6e7789871";
    const string AssetsPin = "e81a18b9b6db03eb635693011636b46eff2abf77ef691dd06cf671ca597f3d3e";
    const string Binary = "material_maker.exe";
    static readonly string Local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
    static readonly string Root = Path.Combine(Local,"ZennyHarnessMaterial");
    internal static readonly string Jobs=Path.Combine(Root,"jobs");
    static readonly UTF8Encoding Utf = new UTF8Encoding(false,true);

    internal static string Digest(string path)
    {
        using(var input=File.OpenRead(path)) return Zenny.Hash(input);
    }

    static string Find(BoundTask.LocalFiles guard)
    {
        var packages=Directory.GetDirectories(Path.Combine(Local,@"Microsoft\WinGet\Packages"),"RodZill4.MaterialMaker_*");
        foreach(string package in packages)
        {
            string folder=Path.Combine(package,"material_maker_1_8_windows");
            string path=Path.Combine(folder,Binary);
            if(!File.Exists(path)) continue;
            guard.Bind(path,false);
            if(Digest(path)==EnginePin) return folder;
        }
        throw new FileNotFoundException("WinGet Material Maker 1.8 pin mismatch or missing installation");
    }

    internal static string Doctor()
    {
        try
        {
            using(var guard=new BoundTask.LocalFiles())
            {
                Assets(Find(guard),guard);
                return "PIN_MATCH";
            }
        }
        catch(Exception e) { return e.GetType().Name; }
    }

    // Hash the ordinal, LF-separated "relative Windows path + space + lowercase SHA-256" list.
    static List<string> Assets(string folder, BoundTask.LocalFiles guard)
    {
        var names=new List<string>();
        foreach(string part in new[]{"nodes","export"})
        {
            string dir=Path.Combine(folder,part);
            if(Directory.GetDirectories(dir).Length!=0) throw new InvalidDataException("Unexpected asset directory");
            foreach(string path in Directory.GetFiles(dir)) names.Add(Path.Combine(part,Path.GetFileName(path)));
        }
        names.Sort(StringComparer.Ordinal);
        var lines=new List<string>();
        foreach(string name in names)
        {
            string path=Path.Combine(folder,name);
            guard.Bind(path,false);
            lines.Add(name+" "+Digest(path));
        }
        using(var bytes=new MemoryStream(Utf.GetBytes(String.Join("\n",lines))))
            if(Zenny.Hash(bytes)!=AssetsPin) throw new InvalidDataException("Material Maker asset pin mismatch");
        return names;
    }

    static void Save(string path,string data)
    {
        using(var s=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None))
        using(var w=new StreamWriter(s,Utf)) w.Write(data);
    }

    static string Runtime(BoundTask.LocalFiles guard)
    {
        string installed=Find(guard);
        string scene;
        using(var reader=new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("material_start.tscn"),Utf))
            scene=reader.ReadToEnd();
        string dir=Path.Combine(Root,"mm18-"+Zenny.Version);
        string file=Path.Combine(dir,Binary);
        string main=Path.Combine(dir,"start.tscn");
        string cfg=Path.Combine(dir,"override.cfg");
        string settings="[application]\nconfig/custom_user_dir_name=\"ZennyHarnessMM18\"\nrun/main_scene=\""+
            main.Replace('\\','/')+"\"\n";
        if(!Directory.Exists(dir))
        {
            var names=Assets(installed,guard);
            string temp=dir+"-"+Guid.NewGuid().ToString("N");
            Directory.CreateDirectory(Path.Combine(temp,"nodes"));
            Directory.CreateDirectory(Path.Combine(temp,"export"));
            names.Add(Binary);
            foreach(string name in names) File.Copy(Path.Combine(installed,name),Path.Combine(temp,name));
            Save(Path.Combine(temp,"start.tscn"),scene);
            Save(Path.Combine(temp,"override.cfg"),settings);
            Directory.Move(temp,dir);
        }
        guard.Bind(file,false);
        guard.Bind(main,false);
        guard.Bind(cfg,false);
        if(Directory.GetFiles(dir).Length!=3 || Directory.GetDirectories(dir).Length!=2 ||
           Digest(file)!=EnginePin || File.ReadAllText(main,Utf)!=scene || File.ReadAllText(cfg,Utf)!=settings)
            throw new InvalidDataException("Material Maker runtime verification failed");
        Assets(dir,guard);
        Directory.CreateDirectory(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
            @"ZennyHarnessMM18\export_targets"));
        return file;
    }

    // Keep export filenames and code under the pinned built-in profiles.
    static void CheckGraph(object value)
    {
        var fields=value as Map;
        if(fields!=null)
        {
            foreach(var field in fields)
            {
                string text=field.Value as string;
                if(field.Key=="exports" || field.Key=="custom_script" ||
                   (field.Key=="type" && (text=="export" || text=="autoexport" ||
                    (text!=null && text.StartsWith("website:",StringComparison.Ordinal)))))
                    throw new InvalidDataException("Only local graphs with built-in export profiles are supported");
                CheckGraph(field.Value);
            }
        }
        else if(value is System.Collections.IList)
            foreach(var item in (System.Collections.IList)value) CheckGraph(item);
    }

    static void Render(string exe,string source,string output,string profile,string driver,int size,string job,Map row)
    {
        string args="--export-material --target \""+profile+"\" --output-dir \""+output.Replace('\\','/')+
            "\" --output-file \"%f\" --size "+size+" \""+source.Replace('\\','/')+"\" --rendering-driver "+driver+
            " --log-file \""+Path.Combine(job,"engine.log")+"\"";
        var info=new ProcessStartInfo(exe,args) { UseShellExecute=false, CreateNoWindow=true,
            WorkingDirectory=Path.GetDirectoryName(exe), RedirectStandardOutput=true, RedirectStandardError=true,
            StandardOutputEncoding=Encoding.UTF8, StandardErrorEncoding=Encoding.UTF8 };
        WorkerEnvironment.Apply(info);
        using(var p=Process.Start(info))
        {
            row["pid"]=p.Id;
            var stdout=p.StandardOutput.ReadToEndAsync();
            var stderr=p.StandardError.ReadToEndAsync();
            var watch=Stopwatch.StartNew();
            while(!p.WaitForExit(250))
            {
                if(!File.Exists(Path.Combine(job,"cancel"))) continue;
                if(!p.HasExited) p.Kill();
                p.WaitForExit();
                row["cancelRequested"]=true;
                break;
            }
            row["elapsedMs"]=watch.ElapsedMilliseconds;
            row["exitCode"]=p.ExitCode;
            Save(Path.Combine(job,"stdout.txt"),stdout.Result);
            Save(Path.Combine(job,"stderr.txt"),stderr.Result);
            if(row.ContainsKey("cancelRequested")) throw new OperationCanceledException("Inspect partial output");
            if(p.ExitCode!=0) throw new InvalidDataException("Material Maker exited with 0x"+p.ExitCode.ToString("X8"));
            if(!stdout.Result.Contains("MM18: RenderingDevice ready") || !Regex.IsMatch(stdout.Result,@"(?m)^Done\r?$") ||
                Regex.IsMatch(stdout.Result+"\n"+stderr.Result,
                    "Using target |Could not export|errors encountered|ERROR:|shader error|invalid shader|LOADER: data not supported",
                    RegexOptions.IgnoreCase|RegexOptions.CultureInvariant))
                throw new InvalidDataException("Incomplete export or shader failure. See job logs");
        }
    }

    static void Verify(string folder,string prefix,bool godot,int size,Map row,BoundTask.LocalFiles guard)
    {
        var files=new List<object>();
        var textures=new HashSet<string>(StringComparer.Ordinal);
        string material=null;
        foreach(string path in Directory.GetFiles(folder))
        {
            guard.Bind(path,false);
            string name=Path.GetFileName(path);
            if(godot && name==prefix+".tres") material=File.ReadAllText(path,Utf);
            else
            {
                if(!name.StartsWith(prefix+"_",StringComparison.Ordinal)) throw new InvalidDataException("Wrong output prefix");
                if(Path.GetExtension(name)==".png")
                {
                    using(var image=new Bitmap(path))
                        if(image.Width!=size || image.Height!=size) throw new InvalidDataException("Wrong PNG size");
                }
                else if(!godot && Path.GetExtension(name)==".exr")
                {
                    using(var r=new BinaryReader(File.OpenRead(path)))
                        if(r.ReadUInt32()!=20000630 || r.BaseStream.Length<64) throw new InvalidDataException("Invalid EXR");
                }
                else throw new InvalidDataException("Unexpected artifact");
                textures.Add(name);
            }
            files.Add(new {name,sha256=Digest(path),bytes=new FileInfo(path).Length});
        }
        if(textures.Count==0) throw new InvalidDataException("No connected textures");
        if(godot)
        {
            if(material==null || !material.Contains("StandardMaterial3D")) throw new InvalidDataException("Missing Godot material");
            var references=new HashSet<string>(StringComparer.Ordinal);
            foreach(Match m in Regex.Matches(material,"path=\"([^\"]+)\"")) references.Add(m.Groups[1].Value);
            if(!references.SetEquals(textures)) throw new InvalidDataException("Godot texture reference mismatch");
        }
        row["files"]=files;
        row["verified"]=files.Count;
        row["output"]=folder;
        row["status"]="VERIFIED";
    }

    internal static Map Export(string source,string sha256,string target,string resolution,string driver)
    {
        int size;
        if(!Int32.TryParse(resolution,out size) || size<=0 ||
           (driver!="vulkan" && driver!="d3d12") || (target!="godot" && target!="blender") ||
           !Regex.IsMatch(sha256,@"\A[0-9a-fA-F]{64}\z") ||
           !String.Equals(Path.GetExtension(source),".ptex",StringComparison.OrdinalIgnoreCase) ||
           source.IndexOfAny(new[]{'"','%','*','?'})>=0) throw new ArgumentException();
        string id=Guid.NewGuid().ToString("N");
        string job=Path.Combine(Jobs,id);
        string output=Path.Combine(job,"textures");
        var row=new Map {{"status","FAILED"},{"job",id},{"logs",job},{"target",target},
            {"driver",driver},{"size",size},{"sourceSha256",sha256},{"backend","MATERIAL_MAKER_18"}};
        Directory.CreateDirectory(job);
        try
        {
            using(var guard=new BoundTask.LocalFiles())
            {
                guard.Bind(source,false);
                if(!String.Equals(Digest(source),sha256,StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Input digest mismatch");
                var graph=new JavaScriptSerializer { MaxJsonLength=Int32.MaxValue }.Deserialize<Map>(File.ReadAllText(source,Utf));
                if(graph==null || !graph.ContainsKey("nodes")) throw new InvalidDataException("Invalid material graph");
                CheckGraph(graph);
                Directory.CreateDirectory(output);
                using(var lease=new FileStream(Path.Combine(Root,"engine.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
                    Render(Runtime(guard),source,output,target=="godot"?"Godot/Godot 4 Standard":"Blender",driver,size,job,row);
                Verify(output,Path.GetFileNameWithoutExtension(source),target=="godot",size,row,guard);
            }
        }
        catch(Exception error)
        {
            row["status"]="FAILED";
            row["error"]=error.Message;
        }
        Save(Path.Combine(job,"result.json"),Zenny.Json(row));
        return row;
    }
}
