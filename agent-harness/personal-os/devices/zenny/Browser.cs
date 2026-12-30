using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;
using System.Threading;

static class Browser
{
    public static int Run()
    {
        string node = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
                                   @"nodejs\node.exe");
        if (!File.Exists(node))
        {
            using (var output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)))
                output.WriteLine("{\"status\":\"NODE_UNAVAILABLE\"}");
            return 1;
        }
        string code;
        using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("Browser.js"))
        using (var reader = new StreamReader(stream)) code = reader.ReadToEnd();
        // Only the embedded program goes on the command line. All requests stay on stdin.
        var start = new ProcessStartInfo(node, "-e \"" + code.Replace("\"", "\\\"") + "\"") {
            UseShellExecute = false, CreateNoWindow = true, RedirectStandardInput = true,
            RedirectStandardOutput = true, WorkingDirectory = Path.GetDirectoryName(node)
        };
        using (var child = Process.Start(start))
        using (var output = Console.OpenStandardOutput())
        {
            var pump = new Thread(delegate() {
                try
                {
                    using (var input = Console.OpenStandardInput())
                    using (var pipe = child.StandardInput.BaseStream)
                    {
                        var buffer = new byte[8192];
                        int n;
                        while ((n = input.Read(buffer, 0, buffer.Length)) > 0)
                        {
                            pipe.Write(buffer, 0, n);
                            pipe.Flush();
                        }
                    }
                }
                catch (IOException) {}
                catch (InvalidOperationException) {}
            });
            pump.IsBackground = true;
            pump.Start();
            try { child.StandardOutput.BaseStream.CopyTo(output); }
            catch (IOException) { return 1; }
            child.WaitForExit();
            return child.ExitCode;
        }
    }
}
