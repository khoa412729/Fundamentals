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
    static void CheckSubmissions(Type index, object durable,string dir,string id)
    {
        var type=durable.GetType();
        var session=Array.CreateInstance(type,1);
        var saved=Array.CreateInstance(type,1);
        var pending=Activator.CreateInstance(type,true);
        type.GetField("Source",Flags).SetValue(pending,"Session");
        type.GetField("State",Flags).SetValue(pending,"STARTED");
        session.SetValue(pending,0);
        saved.SetValue(durable,0);
        var bind=index.GetMethod("BindSubmission",BindingFlags.Static|BindingFlags.NonPublic);
        var merge=index.GetMethod("Merge",BindingFlags.Static|BindingFlags.NonPublic);
        Action<string,string> submit=(path,identifier)=>bind.Invoke(null,new object[] {
            pending,path,new Dictionary<string,object>{{"job",identifier}}
        });
        Func<Array,List<object>> history=rows=>{
            var results=new List<object>();
            foreach (var row in (IEnumerable)merge.Invoke(null,new object[]{session,rows})) results.Add(row);
            return results;
        };
        submit(dir,id);
        var empty=Array.CreateInstance(type,0);
        if (!history(empty).Contains(pending)) throw new Exception("Lost submitted job");
        var visible=history(saved);
        if (visible.Count!=1 || visible[0]!=durable) throw new Exception("Submission duplicated");
        submit(dir,Guid.NewGuid().ToString("N"));
        if (history(saved).Count!=2) throw new Exception("Dropped another job in the same folder");
        submit(dir+"2",id);
        if (history(saved).Count!=2) throw new Exception("Dropped another job in a different folder");
        type.GetField("State",Flags).SetValue(pending,"RECONCILE");
        if (!history(empty).Contains(pending)) throw new Exception("Dropped unconfirmed start");
    }
    static void Main(string[] args)
    {
        var type=Assembly.LoadFrom(Path.GetFullPath(args[0])).GetType("Workspace+WorkIndex",true);
        var match=type.DeclaringType.GetMethod("Matches",BindingFlags.NonPublic|BindingFlags.Static);
        foreach(string query in new[]{"ket qua", "KẾT QUẢ", "kết quả", "KET    QUA"})
            if(!(bool)match.Invoke(null,new object[]{"Kết quả",query})) throw new Exception("Search failed: "+query);
        if(!(bool)match.Invoke(null,new object[]{"Chẩn đoán","chan doan"}) ||
            (bool)match.Invoke(null,new object[]{"Kết quả","missing"})) throw new Exception("Invalid matching");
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
            var completed=Row(type,dir,id);
            CheckSubmissions(type,completed,dir,id);
            var products=(IList)Get(completed,"Files");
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
