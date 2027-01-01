using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;
using Map = System.Collections.Generic.Dictionary<string,object>;

internal static partial class Art
{
    // Use the same embedded plans, intent digest and parent binding as the workspace.
    internal static object Study(string name,string parent)
    {
        if (name=="flight_mix" || !Regex.IsMatch(name,@"\A[a-z0-9_]+\z") ||
            Assembly.GetExecutingAssembly().GetManifestResourceInfo(name+".json")==null)
            throw new ArgumentException("Unknown study");
        return Prepared(Workspace.PrepareStudy(name+".json",null,null,String.IsNullOrEmpty(parent)?null:parent));
    }

    internal static string EditFile(string path,string hash)
    {
        using(var g=new BoundTask.LocalFiles())
        {
            g.Bind(path,false);
            if(Path.GetExtension(path)!=".json" || Digest(path)!=hash) throw new InvalidDataException();
            return File.ReadAllText(path,Utf);
        }
    }

    internal static Map Edit(string id,string action,string setting="",string opacity="",string revision=null,string expected=null)
    {
        bool audio=action=="soundtrack";
        if(!audio && action!="layers" && action!="edit") throw new ArgumentException();
        if(action=="layers")
        {
            int index;
            double value;
            if(!int.TryParse(setting,NumberStyles.None,CultureInfo.InvariantCulture,out index) ||
                !double.TryParse(opacity,NumberStyles.AllowDecimalPoint,CultureInfo.InvariantCulture,out value) ||
                !(value>=0 && value<=1)) throw new ArgumentException("Layer number and opacity 0..1 required");
        }
        bool blank=id==null && action=="edit";
        var receipt=blank ? null : Verify(id);
        string src=blank ? null : Path.Combine(Folder(id),audio?"project":"editable.ora");
        string parent=Path.Combine(Root,"edits");
        string output=Path.Combine(parent,Guid.NewGuid().ToString("N"));
        using(var guard=new BoundTask.LocalFiles())
        {
            if(revision!=null)
            {
                if(blank || audio || Path.GetExtension(revision).ToLowerInvariant()!=".ora" ||
                    !"PHYSICAL_PAINT".Equals(receipt["backend"])) throw new ArgumentException("Select a paint job and ORA revision");
                guard.Bind(revision,false);
                if(Digest(revision)!=expected) throw new InvalidDataException("Changed revision");
                src=revision;
            }
            else if(audio)
            {
                if(!Equals(receipt["backend"],"GODOT_PROJECT")) throw new ArgumentException("Choose a Godot job");
                foreach(var name in new[]{"impact.wav","relay.wav"})
                {
                    string p=Path.Combine(src,name);
                    guard.Bind(p,false);
                    if(!Equals(Digest(p),((Map)receipt["files"])[name])) throw new InvalidDataException();
                }
            }
            else if(!blank)
            {
                if(!Equals(receipt["backend"],"PHYSICAL_PAINT") || !receipt.ContainsKey("ora"))
                    throw new ArgumentException("Choose a paint job with editable.ora");
                guard.Bind(src,false);
                if(!Equals(Digest(src),receipt["ora"])) throw new InvalidDataException();
            }
            Directory.CreateDirectory(parent);
            guard.Bind(Path.Combine(parent,"probe"),true);
            string py=Device.Interpreter(guard,Device.Pins());
            var info=new ProcessStartInfo(py,"-I -B -S -X utf8 -") {
                UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=Path.GetDirectoryName(py),
                RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,
                StandardOutputEncoding=Utf,StandardErrorEncoding=Utf
            };
            WorkerEnvironment.Apply(info);
            var data=new {action,src,output,setting,opacity,recipe=audio?Resource("flight_mix.json"):null};
            string payload=Convert.ToBase64String(Utf.GetBytes(Zenny.Json(data)));
            string code="__name__='studio'\n"+(audio ?
                Resource("art_media.py")+"\n"+Resource("art_audacity.py") :
                "import sys, sysconfig\nsys.path.append(sysconfig.get_path('platlib'))\n"+
                Resource("art_plan.py")+"\n"+Resource("art_physical.py")+"\n"+Resource("art_paint.py"));
            // Only packaged modules are executed. Settings are data even when they contain quotes.
            code+="\n"+Resource("art_edit.py")+"\nfinish('"+payload+"')\n";
            using(var child=Process.Start(info))
            {
                var stdout=child.StandardOutput.ReadToEndAsync();
                var stderr=child.StandardError.ReadToEndAsync();
                var bytes=Utf.GetBytes(code);
                child.StandardInput.BaseStream.Write(bytes,0,bytes.Length);
                child.StandardInput.Close();
                child.WaitForExit();
                if(child.ExitCode!=0)
                {
                    var lines=stderr.Result.Trim().Split('\n');
                    throw new InvalidDataException(lines[lines.Length-1]);
                }
                var result=new JavaScriptSerializer {MaxJsonLength=int.MaxValue}.Deserialize<Map>(stdout.Result);
                result["job"]=id;
                if(action=="edit") return result;
                string main=Path.Combine(output,audio?"soundtrack.aup4":"editable.ora");
                guard.Bind(main,false);
                if(!audio && !Equals(result["ora"],Digest(main))) throw new InvalidDataException();
                result["revision"]=Path.GetFileName(output);
                result["baseFile"]=src;
                result["baseSha256"]=revision==null ? (audio?null:receipt["ora"]) : expected;
                result["sha256"]=Digest(main);
                result["summary"]=main;
                result["status"]="VERIFIED";
                New(Path.Combine(output,"handoff.json"),Zenny.Json(result));
                return result;
            }
        }
    }
}
