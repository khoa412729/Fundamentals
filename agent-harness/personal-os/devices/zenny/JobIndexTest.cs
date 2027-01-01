using System;
using System.IO;
using System.Text;
using System.Reflection;
using System.Collections;
using System.Collections.Generic;

static class JobIndexTest
{
    const BindingFlags Flags=BindingFlags.NonPublic|BindingFlags.Public|BindingFlags.Instance;
    static object Get(object target,string key)
    {
        return target.GetType().GetField(key,Flags).GetValue(target);
    }
    static object Row(Type type,string dir,string id)
    {
        var root=Path.GetDirectoryName(dir);
        var scan=Activator.CreateInstance(type,Flags,null,new object[]{new[]{root,dir}},null);
        object found=null;
        foreach(object job in (IEnumerable)Get(scan,"Rows"))
        {
            if (!dir.Equals(Get(job,"Folder")) || !id.Equals(Get(job,"Id"))) continue;
            if (found!=null) throw new Exception("Duplicate job");
            found=job;
        }
        if (found==null) throw new Exception("No job");
        return found;
    }
    static void State(Type type,string dir,string id,string state)
    {
        if (!state.Equals(Get(Row(type,dir,id),"State"))) throw new Exception("Expected "+state);
    }
    static void Main(string[] args)
    {
        var type=Assembly.LoadFrom(Path.GetFullPath(args[0])).GetType("Workspace+WorkIndex",true);
        string root=Path.Combine(Path.GetTempPath(),"ZennyIndex-"+Guid.NewGuid().ToString("N"));
        string dir=Path.Combine(root,"Reports");
        Directory.CreateDirectory(dir);
        string id=Guid.NewGuid().ToString("N");
        string prefix=Path.Combine(dir,"zh-"+id);
        try
        {
            using(var active=File.Open(prefix+".run",FileMode.CreateNew,FileAccess.Write,FileShare.None))
            {
                State(type,dir,id,"RUNNING");
                if(File.Exists(prefix+".stop")) throw new Exception("Passive scan wrote a stop");
                File.WriteAllText(prefix+".stop",id);
                State(type,dir,id,"STOP_REQUESTED");
            }
            State(type,dir,id,"RECONCILE");
            File.WriteAllText(prefix+".json","{\"status\":\"VERIFIED\",\"html\":\"MATCH\",\"pdf\":\"PUBLISHED\"}");
            string pdf=Path.Combine(dir,"report.pdf");
            File.WriteAllText(pdf,"check metadata only");
            State(type,dir,id,"VERIFIED");
            var products=(IList)Get(Row(type,dir,id),"Files");
            if(!products.Contains(pdf) || !products.Contains(prefix+".json")) throw new Exception("Missing file or receipt");
            var local=Path.Combine(root,"Manual");
            Directory.CreateDirectory(local);
            File.WriteAllText(Path.Combine(local,"intent.txt"),"v1 pdf "+new string('a',64));
            State(type,local,"report","UNVERIFIED");
            Console.WriteLine("PASS Jobs lifecycle, deduplication, saved report, outputs and missing verification");
        }
        finally { Directory.Delete(root,true); }
    }
}
