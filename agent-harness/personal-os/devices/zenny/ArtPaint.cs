// Observation only. No Paint enrollment or native input grant follows from this probe.
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows.Automation;
using System.IO;
using System.Text;
using System.Web.Script.Serialization;

internal static class ArtPaint
{
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern IntPtr GetLastActivePopup(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsWindowEnabled(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsHungAppWindow(IntPtr h);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr h);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)]
    static extern int GetClassName(IntPtr h, StringBuilder s, int length);
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr ctx);

    static uint Check(IntPtr hwnd, int pid, int session, long start)
    {
        uint owner;
        uint thread=GetWindowThreadProcessId(hwnd,out owner);
        var cls=new StringBuilder(96);
        GetClassName(hwnd,cls,96);
        if (thread==0 || owner!=pid || cls.ToString()!="MSPaintApp" ||
            GetForegroundWindow()!=hwnd || !IsWindowEnabled(hwnd) ||
            GetLastActivePopup(hwnd)!=hwnd || IsHungAppWindow(hwnd)) throw new InvalidOperationException();
        using(var p=Process.GetProcessById(pid))
        using(var current=Process.GetCurrentProcess())
            if (!p.ProcessName.Equals("mspaint",StringComparison.OrdinalIgnoreCase) ||
                p.SessionId!=session || current.SessionId!=session || p.StartTime.ToFileTimeUtc()!=start)
                throw new InvalidOperationException();
        return thread;
    }

    internal static object Probe(string[] args)
    {
        long handle=long.Parse(args[2]), start=long.Parse(args[5]);
        var hwnd=new IntPtr(handle);
        int pid=int.Parse(args[3]), session=int.Parse(args[4]);
        uint thread=Check(hwnd,pid,session,start);
        if (args[1]=="paint-worker")
        {
            using (var deadline=new System.Threading.Timer(delegate(object state){ Environment.Exit(2); },null,3000,-1))
            {
            if (SetThreadDpiAwarenessContext(new IntPtr(-4))==IntPtr.Zero) throw new InvalidOperationException();
            var root=AutomationElement.FromHandle(hwnd);
            // Limit discovery to the canvas. Never enumerate Edit Colors or press Escape.
            var canvas=root.FindFirst(TreeScope.Descendants,new AndCondition(
                new PropertyCondition(AutomationElement.ProcessIdProperty,pid),
                new PropertyCondition(AutomationElement.AutomationIdProperty,"image")));
            if (canvas==null || canvas.Current.IsOffscreen) throw new InvalidDataException();
            var bounds=canvas.Current.BoundingRectangle;
            if (bounds.IsEmpty || bounds.Width<=0 || bounds.Height<=0 ||
                Check(hwnd,pid,session,start)!=thread) throw new InvalidOperationException();
            return new {status="OBSERVED_ONLY",pid,session,handle,thread,dpi=GetDpiForWindow(hwnd),
                bounds=new[]{bounds.X,bounds.Y,bounds.Width,bounds.Height},input=false};
            }
        }
        var info=new ProcessStartInfo(System.Reflection.Assembly.GetExecutingAssembly().Location,
            "art paint-worker "+handle+" "+pid+" "+session+" "+start)
            { UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true };
        WorkerEnvironment.Apply(info);
        using(var p=Process.Start(info))
        {
            var output=p.StandardOutput.ReadToEndAsync();
            if(!p.WaitForExit(2500))
            {
                p.Kill();
                return new {status="UIA_TIMEOUT",input=false};
            }
            if (p.ExitCode!=0 || !output.Wait(500) || Check(hwnd,pid,session,start)!=thread)
                throw new InvalidOperationException();
            return new JavaScriptSerializer().DeserializeObject(output.Result);
        }
    }
}
