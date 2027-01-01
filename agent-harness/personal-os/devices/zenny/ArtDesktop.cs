using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

internal static partial class Desktop
{
    internal static object PaintDocument(string file, string folder)
    {
        var name = "ZennyArt" + Guid.NewGuid().ToString("N");
        var desk = Create(name);
        var job = CreateJobObject(IntPtr.Zero, null);
        var child = new Child();
        var clock = Stopwatch.StartNew();
        var before = GetForegroundWindow();
        uint clipboard = GetClipboardSequenceNumber();
        int changes = 0;
        try
        {
            var limits = new JobLimits { flags = 0x2000 };
            var si = new Startup { size = Marshal.SizeOf(typeof(Startup)), desktop = name };
            var args = new StringBuilder("\"" + file + "\" --nosplash");
            if (job == IntPtr.Zero || !SetInformationJobObject(job, 9, ref limits, Marshal.SizeOf(typeof(JobLimits))) ||
                !CreateProcess(file, args, IntPtr.Zero, IntPtr.Zero, false, WorkerEnvironment.Unicode | 4u,
                    WorkerEnvironment.Block(folder, name), Path.GetDirectoryName(file), ref si, out child))
                throw new Win32Exception();
            if (!AssignProcessToJobObject(job, child.process) ||
                ResumeThread(child.thread) == uint.MaxValue) throw new Win32Exception();
            using (var p = Process.GetProcessById((int)child.pid))
            {
                Art.TrackWorker(folder,p);
                while (WaitForSingleObject(child.process, 125) == 258)
                {
                    var now = GetForegroundWindow();
                    if (before != now) { before = now; changes++; }
                    if (File.Exists(Path.Combine(folder,"abort"))) throw new OperationCanceledException();
                    if (File.Exists(Path.Combine(folder, "done.json")))
                    {
                        p.Refresh();
                        return new { child.pid, desktop = name, session = p.SessionId,
                            elapsedMs = clock.ElapsedMilliseconds, peakBytes = p.PeakWorkingSet64,
                            cpuMs = (long)p.TotalProcessorTime.TotalMilliseconds, foregroundChanges = changes,
                            clipboardChanged = clipboard != GetClipboardSequenceNumber() };
                    }
                }
                throw new IOException("Krita exited before receipt");
            }
        }
        finally
        {
            if (child.process != IntPtr.Zero) TerminateProcess(child.process, 0);
            if (job != IntPtr.Zero) CloseHandle(job);
            if (child.thread != IntPtr.Zero) CloseHandle(child.thread);
            if (child.process != IntPtr.Zero)
            {
                WaitForSingleObject(child.process, 3000);
                CloseHandle(child.process);
            }
            Release(desk);
        }
    }
}
