using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;

// Late-bound Office automation. Word.Application is a SingleUse COM server.
// Never attach to a running object or use Selection, focus or the clipboard.
internal static class Word
{
    static object Invoke(object owner, string name, BindingFlags flags, params object[] args)
    {
        return owner.GetType().InvokeMember(name, flags | BindingFlags.OptionalParamBinding,
            null, owner, args);
    }

    static void Close(object owner, string method)
    {
        if (owner == null) return;
        try { Invoke(owner, method, BindingFlags.InvokeMethod, 0); } // wdDoNotSaveChanges
        finally { Marshal.FinalReleaseComObject(owner); }
    }

    static void Write(object docs, string path, string text)
    {
        object doc = Invoke(docs, "Add", BindingFlags.InvokeMethod,
            Type.Missing, false, 0, false);
        try
        {
            object range = Invoke(doc, "Range", BindingFlags.InvokeMethod, 0, 0);
            try { Invoke(range, "Text", BindingFlags.SetProperty, text); }
            finally { Marshal.FinalReleaseComObject(range); }
            // wdFormatXMLDocument, no recent-file entry.
            Invoke(doc, "SaveAs2", BindingFlags.InvokeMethod,
                path, 12, false, Type.Missing, false);
        }
        finally { Close(doc, "Close"); }
    }

    static void Verify(object docs, string path, string text)
    {
        // Read-only, hidden, no conversion prompt or recent-file entry.
        object doc = Invoke(docs, "Open", BindingFlags.InvokeMethod,
            path, false, true, false, "", Type.Missing, false, "", Type.Missing,
            Type.Missing, Type.Missing, false);
        try
        {
            object range = Invoke(doc, "Content", BindingFlags.GetProperty);
            try
            {
                string actual = (string)Invoke(range, "Text", BindingFlags.GetProperty);
                if (!String.Equals(actual, text + "\r", StringComparison.Ordinal))
                    throw new InvalidDataException("Document text differs");
            }
            finally { Marshal.FinalReleaseComObject(range); }
        }
        finally { Close(doc, "Close"); }
    }

    internal static object Document(string source, string target, bool inspect)
    {
        target = Path.GetFullPath(target);
        if (!String.Equals(Path.GetExtension(target), ".docx", StringComparison.OrdinalIgnoreCase) ||
            !String.Equals(Path.GetExtension(source), ".txt", StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("Expected .txt and .docx");
        if (!inspect && File.Exists(target)) throw new IOException("Destination exists");
        if (inspect && !File.Exists(target)) throw new FileNotFoundException();
        string text = new UTF8Encoding(false, true).GetString(File.ReadAllBytes(source));
        if (text.Length > 0 && text[0] == '\uFEFF') text = text.Substring(1);
        text = text.Replace("\r\n", "\n").Replace('\n', '\r');
        string stage = Path.Combine(Path.GetDirectoryName(target),
            ".zh-" + Guid.NewGuid().ToString("N") + ".docx");
        object app = Activator.CreateInstance(Type.GetTypeFromProgID("Word.Application", true));
        try
        {
            Invoke(app, "Visible", BindingFlags.SetProperty, false);
            Invoke(app, "DisplayAlerts", BindingFlags.SetProperty, 0);
            Invoke(app, "AutomationSecurity", BindingFlags.SetProperty, 3);
            object docs = Invoke(app, "Documents", BindingFlags.GetProperty);
            try
            {
                if (!inspect)
                {
                    try
                    {
                        Write(docs, stage, text);
                        Verify(docs, stage, text);
                        File.Move(stage, target);
                    }
                    finally { if (File.Exists(stage)) File.Delete(stage); }
                }
                Verify(docs, target, text);
                return new { status = "VERIFIED", characters = text.Length, inspect };
            }
            finally { Marshal.FinalReleaseComObject(docs); }
        }
        finally { Close(app, "Quit"); }
    }
}
