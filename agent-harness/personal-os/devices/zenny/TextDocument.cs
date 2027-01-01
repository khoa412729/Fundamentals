using System;
using System.IO;
using System.IO.Packaging;
using System.Text;
using System.Xml;

// Fresh plain reports only. Word still handles inspection, edits and printing.
internal static class TextDocument
{
    const string WordNs = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
    const string XmlNs = "http://www.w3.org/XML/1998/namespace";
    const string OfficePart = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument";
    const string ContentType = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml";
    static readonly Uri Body = new Uri("/word/document.xml", UriKind.Relative);

    static void Write(Stream output, string text)
    {
        using (var package = Package.Open(output, FileMode.Create, FileAccess.ReadWrite))
        {
            var part = package.CreatePart(Body, ContentType, CompressionOption.Normal);
            package.CreateRelationship(new Uri("word/document.xml", UriKind.Relative),
                TargetMode.Internal, OfficePart, "rId1");
            using (var xml = XmlWriter.Create(part.GetStream(FileMode.Create, FileAccess.Write),
                new XmlWriterSettings { Encoding = new UTF8Encoding(false, true), CloseOutput = true }))
            {
                xml.WriteStartElement("w", "document", WordNs);
                xml.WriteStartElement("w", "body", WordNs);
                // An empty input still has one paragraph. A trailing CR adds
                // a blank paragraph before Word's implicit final CR.
                foreach (string paragraph in text.Split('\r'))
                {
                    xml.WriteStartElement("w", "p", WordNs);
                    if (paragraph.Length != 0)
                    {
                        xml.WriteStartElement("w", "r", WordNs);
                        int start = 0;
                        for (int i = 0; i <= paragraph.Length; i++)
                        {
                            if (i < paragraph.Length && paragraph[i] != '\t') continue;
                            if (i > start)
                            {
                                xml.WriteStartElement("w", "t", WordNs);
                                xml.WriteAttributeString("xml", "space", XmlNs, "preserve");
                                xml.WriteString(paragraph.Substring(start, i - start));
                                xml.WriteEndElement();
                            }
                            if (i < paragraph.Length)
                            {
                                xml.WriteStartElement("w", "tab", WordNs);
                                xml.WriteEndElement();
                            }
                            start = i + 1;
                        }
                        xml.WriteEndElement();
                    }
                    xml.WriteEndElement();
                }
                xml.WriteEndElement();
                xml.WriteEndElement();
            }
        }
    }

    // Reconstruct the text from the actual package via its root relationship.
    // Accept only our plain paragraph structure, with no fields or active links.
    static void Verify(Stream input, string expected)
    {
        input.Position = 0;
        using (var package = Package.Open(input, FileMode.Open, FileAccess.Read))
        {
            var link = package.GetRelationship("rId1");
            if (link.TargetMode != TargetMode.Internal || link.RelationshipType != OfficePart ||
                PackUriHelper.ResolvePartUri(link.SourceUri, link.TargetUri) != Body)
                throw new InvalidDataException("Document relationship differs");
            var part = package.GetPart(Body);
            if (part.ContentType != ContentType) throw new InvalidDataException("Document type differs");
            var actual = new StringBuilder(expected.Length);
            bool first = true;
            using (var xml = XmlReader.Create(part.GetStream(FileMode.Open, FileAccess.Read),
                new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit, XmlResolver = null, CloseInput = true }))
            {
                xml.ReadStartElement("document", WordNs);
                xml.ReadStartElement("body", WordNs);
                while (xml.IsStartElement("p", WordNs))
                {
                    if (!first) actual.Append('\r');
                    first = false;
                    bool empty = xml.IsEmptyElement;
                    xml.ReadStartElement();
                    if (empty) continue;
                    xml.ReadStartElement("r", WordNs);
                    while (xml.IsStartElement())
                    {
                        if (xml.IsStartElement("tab", WordNs) && xml.IsEmptyElement)
                        {
                            actual.Append('\t');
                            xml.ReadStartElement();
                        }
                        else
                        {
                            if (xml.GetAttribute("space", XmlNs) != "preserve")
                                throw new InvalidDataException("Whitespace mode differs");
                            actual.Append(xml.ReadElementContentAsString("t", WordNs));
                        }
                    }
                    xml.ReadEndElement();
                    xml.ReadEndElement();
                }
                xml.ReadEndElement();
                xml.ReadEndElement();
            }
            if (first || actual.ToString() != expected) throw new InvalidDataException("Document text differs");
        }
    }

    internal static object Document(string source, string target)
    {
        target = Path.GetFullPath(target);
        if (!Office.IsReportSource(source) || !String.Equals(Path.GetExtension(target), ".docx",
            StringComparison.OrdinalIgnoreCase)) throw new ArgumentException();
        if (File.Exists(target)) throw new IOException("Destination exists");
        string stage = Path.Combine(Path.GetDirectoryName(target), ".zh-" + Guid.NewGuid().ToString("N") + ".docx");
        using (var lease = File.OpenRead(source))
        {
            // Decode the complete buffer to reject even a truncated final sequence.
            string text = new UTF8Encoding(false, true).GetString(File.ReadAllBytes(source));
            if (text.Length > 0 && text[0] == '\uFEFF') text = text.Substring(1);
            text = text.Replace("\r\n", "\n").Replace('\n', '\r');
            XmlConvert.VerifyXmlChars(text);
            string hash;
            bool ours = false;
            try
            {
                using (var output = new FileStream(stage, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None))
                {
                    ours = true;
                    Write(output, text);
                    output.Flush(true);
                    Verify(output, text);
                    hash = Zenny.Hash(output);
                }
                File.Move(stage, target);
                ours = false;
            }
            finally { if (ours) File.Delete(stage); }
            using (var file = File.OpenRead(target))
                if (Zenny.Hash(file) != hash) throw new InvalidDataException("Published document changed");
            return new { status = "VERIFIED", characters = text.Length, inspect = false,
                engine = "OpenXML", sha256 = hash };
        }
    }
}
