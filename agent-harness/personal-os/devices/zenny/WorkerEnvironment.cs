using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text;

// Only project OS settings needed by owned workers. Do not forward caller
// tokens, tool configuration, interpreter flags, profilers or arbitrary PATH.
internal static class WorkerEnvironment
{
    static readonly string[] Names = {
        "ALLUSERSPROFILE", "APPDATA", "CommonProgramFiles", "CommonProgramFiles(x86)",
        "CommonProgramW6432", "COMPUTERNAME", "HOMEDRIVE", "HOMEPATH", "LOCALAPPDATA",
        "NUMBER_OF_PROCESSORS", "OS", "PATHEXT", "PROCESSOR_ARCHITECTURE", "PROCESSOR_ARCHITEW6432",
        "PROCESSOR_IDENTIFIER", "ProgramData", "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432",
        "PUBLIC", "SESSIONNAME", "SystemDrive", "SystemRoot", "TEMP", "TMP", "USERDOMAIN",
        "USERNAME", "USERPROFILE", "windir"
    };

    static SortedDictionary<string, string> Values()
    {
        var values = new SortedDictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (string name in Names)
        {
            string value = Environment.GetEnvironmentVariable(name);
            if (!String.IsNullOrEmpty(value)) values.Add(name, value);
        }
        string system = Environment.SystemDirectory;
        values["ProgramFiles"] = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
        values["ProgramFiles(x86)"] = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);
        values["ComSpec"] = system + @"\cmd.exe";
        values["PATH"] = system + ";" + Environment.GetFolderPath(Environment.SpecialFolder.Windows) +
                         ";" + system + @"\WindowsPowerShell\v1.0";
        return values;
    }

    internal static void Apply(ProcessStartInfo start)
    {
        start.EnvironmentVariables.Clear();
        foreach (var entry in Values()) start.EnvironmentVariables[entry.Key] = entry.Value;
    }

    // CreateProcessW requires a sorted, double-NUL-terminated UTF-16 block.
    internal const uint Unicode = 0x400;
    internal static byte[] Block(string art = null, string desktop = null)
    {
        var block = new StringBuilder();
        var values = Values();
        if (art != null) { values["ZENNY_ART"] = art; values["ZENNY_DESKTOP"] = desktop; }
        foreach (var entry in values)
            block.Append(entry.Key).Append('=').Append(entry.Value).Append('\0');
        return Encoding.Unicode.GetBytes(block.Append('\0').ToString());
    }
}
