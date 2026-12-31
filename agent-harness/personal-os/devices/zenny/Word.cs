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

    static object Open(object docs, string path)
    {
        // Read-only, hidden, no conversion prompt or recent-file entry.
        return Invoke(docs, "Open", BindingFlags.InvokeMethod,
            path, false, true, false, "", Type.Missing, false, "", Type.Missing,
            Type.Missing, Type.Missing, false);
    }

    static string Body(object doc)
    {
        object range = Invoke(doc, "Content", BindingFlags.GetProperty);
        try { return (string)Invoke(range, "Text", BindingFlags.GetProperty); }
        finally { Marshal.FinalReleaseComObject(range); }
    }

    static void Verify(object docs, string path, string text)
    {
        object doc = Open(docs, path);
        try
        {
            if (!String.Equals(Body(doc), text + "\r", StringComparison.Ordinal))
                throw new InvalidDataException("Document text differs");
        }
        finally { Close(doc, "Close"); }
    }

    static string Edit(object docs, string source, string stage, string expected, string desired)
    {
        object doc = Open(docs, source);
        try
        {
            string body = Body(doc);
            if (!body.EndsWith("\r", StringComparison.Ordinal))
                throw new InvalidDataException("Missing final paragraph");
            body = body.Substring(0, body.Length - 1);
            int start = body.IndexOf(expected, StringComparison.Ordinal);
            if (start < 0 || body.IndexOf(expected, start + 1, StringComparison.Ordinal) >= 0)
                throw new InvalidDataException("Expected one literal match");
            string after = body.Substring(0, start) + desired + body.Substring(start + expected.Length);
            // Fields and other Word story structures can shift character offsets.
            // Check the actual range before editing and the full body afterwards.
            object range = Invoke(doc, "Range", BindingFlags.InvokeMethod, start, start + expected.Length);
            try
            {
                if (!Object.Equals(Invoke(range, "Text", BindingFlags.GetProperty), expected))
                    throw new InvalidDataException("Range differs");
                Invoke(range, "Text", BindingFlags.SetProperty, desired);
            }
            finally { Marshal.FinalReleaseComObject(range); }
            if (!String.Equals(Body(doc), after + "\r", StringComparison.Ordinal))
                throw new InvalidDataException("Unexpected edit");
            Invoke(doc, "SaveAs2", BindingFlags.InvokeMethod, stage, 12, false, Type.Missing, false);
            return after;
        }
        finally { Close(doc, "Close"); }
    }

    static void PdfPaths(string source, string target, string hash)
    {
        Dialog.Validate(source, hash);
        Dialog.Validate(target, hash);
        if (!String.Equals(Path.GetExtension(source), ".docx", StringComparison.OrdinalIgnoreCase) ||
            !String.Equals(Path.GetExtension(target), ".pdf", StringComparison.OrdinalIgnoreCase) ||
            source.IndexOf(':', 2) >= 0 || target.IndexOf(':', 2) >= 0)
            throw new ArgumentException();
        if (File.Exists(target) || Directory.Exists(target)) throw new IOException("Destination exists");
    }

    // Publish only after the bounded worker, Word and the Windows PDF reader
    // have released the stage. A late export on timeout cannot publish itself.
    internal static object Pdf(string source, string target, string hash)
    {
        PdfPaths(source, target, hash);
        string stage = Path.Combine(Path.GetDirectoryName(target), ".zh-" + Guid.NewGuid().ToString("N") + ".pdf");
        using (var input = File.OpenRead(source))
        {
            if (!hash.Equals(Zenny.Hash(input), StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Source changed");
            try
            {
                var result = (System.Collections.Generic.Dictionary<string, object>)
                    Office.Document(source, stage, false, 90000, Zenny.Json(new { sha256 = hash }));
                using (var pdf = File.OpenRead(stage))
                    if (!Zenny.Hash(pdf).Equals(result["sha256"])) throw new InvalidDataException();
                File.Move(stage, target);
                using (var pdf = File.OpenRead(target))
                    if (!Zenny.Hash(pdf).Equals(result["sha256"])) throw new InvalidDataException();
                return result;
            }
            finally { if (File.Exists(stage)) File.Delete(stage); }
        }
    }

    // Use the system WinRT projections without requiring an SDK at build time.
    static object AwaitResult(object operation, Type result)
    {
        var api = Type.GetType("System.WindowsRuntimeSystemExtensions, System.Runtime.WindowsRuntime, " +
            "Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089", true);
        foreach (var method in api.GetMethods())
            if (method.Name == "AsTask" && method.IsGenericMethodDefinition &&
                method.GetGenericArguments().Length == 1 && method.GetParameters().Length == 1 &&
                method.GetParameters()[0].ParameterType.Name == "IAsyncOperation`1")
            {
                var task = method.MakeGenericMethod(result).Invoke(null, new object[] { operation });
                return task.GetType().GetProperty("Result").GetValue(task, null);
            }
        throw new MissingMethodException();
    }

    static int PdfPages(string path)
    {
        var fileType = Type.GetType("Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime", true);
        var pdfType = Type.GetType("Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType=WindowsRuntime", true);
        var file = AwaitResult(fileType.GetMethod("GetFileFromPathAsync").Invoke(null, new object[] { path }), fileType);
        var load = pdfType.GetMethod("LoadFromFileAsync", new[] {
            Type.GetType("Windows.Storage.IStorageFile, Windows.Storage, ContentType=WindowsRuntime", true) });
        var document = AwaitResult(load.Invoke(null, new[] { file }), pdfType);
        return Convert.ToInt32(pdfType.GetProperty("PageCount").GetValue(document, null));
    }

    internal static object PdfWorker(string source, string stage, string hash)
    {
        PdfPaths(source, stage, hash);
        using (var input = File.OpenRead(source))
        {
            if (!hash.Equals(Zenny.Hash(input), StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Source changed");
            int pages;
            object app = Activator.CreateInstance(Type.GetTypeFromProgID("Word.Application", true));
            try
            {
                Invoke(app, "Visible", BindingFlags.SetProperty, false);
                Invoke(app, "DisplayAlerts", BindingFlags.SetProperty, 0);
                Invoke(app, "AutomationSecurity", BindingFlags.SetProperty, 3);
                object docs = Invoke(app, "Documents", BindingFlags.GetProperty);
                try
                {
                    object doc = Open(docs, source);
                    try
                    {
                        Invoke(doc, "Repaginate", BindingFlags.InvokeMethod);
                        pages = (int)Invoke(doc, "ComputeStatistics", BindingFlags.InvokeMethod, 2);
                        // wdExportFormatPDF, no viewer, all pages, document content, no document properties.
                        Invoke(doc, "ExportAsFixedFormat", BindingFlags.InvokeMethod,
                            stage, 17, false, 0, 0, 1, 1, 0, false);
                    }
                    finally { Close(doc, "Close"); }
                }
                finally { Marshal.FinalReleaseComObject(docs); }
            }
            finally { Close(app, "Quit"); }
            using (var pdf = File.OpenRead(stage))
            {
                if (pages < 1 || PdfPages(stage) != pages) throw new InvalidDataException("PDF page count differs");
                return new { status = "VERIFIED", pages, bytes = pdf.Length, sha256 = Zenny.Hash(pdf) };
            }
        }
    }

    internal static object Replace(string source, string target, string expected, string desired)
    {
        source = Path.GetFullPath(source);
        target = Path.GetFullPath(target);
        if (!String.Equals(Path.GetExtension(source), ".docx", StringComparison.OrdinalIgnoreCase) ||
            !String.Equals(Path.GetExtension(target), ".docx", StringComparison.OrdinalIgnoreCase) ||
            String.IsNullOrEmpty(expected) || desired == null)
            throw new ArgumentException("Expected two .docx paths and literal text");
        if (File.Exists(target)) throw new IOException("Destination exists");
        if (!File.Exists(source)) throw new FileNotFoundException();
        expected = expected.Replace("\r\n", "\n").Replace('\n', '\r');
        desired = desired.Replace("\r\n", "\n").Replace('\n', '\r');
        return ProcessDocument(source, target, false, null, expected, desired);
    }

    internal static object Document(string source, string target, bool inspect)
    {
        target = Path.GetFullPath(target);
        if (!String.Equals(Path.GetExtension(target), ".docx", StringComparison.OrdinalIgnoreCase) ||
            !Office.IsReportSource(source))
            throw new ArgumentException("Expected .txt or .tsv input and .docx");
        if (!inspect && File.Exists(target)) throw new IOException("Destination exists");
        if (inspect && !File.Exists(target)) throw new FileNotFoundException();
        string text = new UTF8Encoding(false, true).GetString(File.ReadAllBytes(source));
        if (text.Length > 0 && text[0] == '\uFEFF') text = text.Substring(1);
        text = text.Replace("\r\n", "\n").Replace('\n', '\r');
        return ProcessDocument(source, target, inspect, text, null, null);
    }

    static object ProcessDocument(string source, string target, bool inspect, string text,
        string expected, string desired)
    {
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
                        if (expected == null) Write(docs, stage, text);
                        else text = Edit(docs, source, stage, expected, desired);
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
