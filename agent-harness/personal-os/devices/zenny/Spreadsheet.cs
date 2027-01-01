using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Packaging;
using System.Text;
using System.Text.RegularExpressions;
using System.Xml;

// Only creates fresh, single-sheet workbooks from reviewed UTF-8 tables.
// Existing workbook inspection and edits use the separate Excel adapter.
internal static class Spreadsheet
{
    const string SheetNs = "http://schemas.openxmlformats.org/spreadsheetml/2006/main";
    const string RelNs = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
    const string Mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.";
    static readonly Uri Book = new Uri("/xl/workbook.xml", UriKind.Relative);
    static readonly Uri Sheet = new Uri("/xl/worksheets/sheet1.xml", UriKind.Relative);
    static readonly Uri Strings = new Uri("/xl/sharedStrings.xml", UriKind.Relative);

    // SpreadsheetML reserves _xHHHH_. Escape the leading underscore of a
    // literal token and encode controls forbidden in XML 1.0 in one pass.
    static readonly Regex Special = new Regex(@"_(?=x[0-9A-Fa-f]{4}_)|[\x00-\x08\x0B\x0C\x0E-\x1F\uFFFE\uFFFF]");
    static readonly Regex Escape = new Regex(@"_x([0-9A-Fa-f]{4})_");

    static string Number(int n) { return n.ToString(CultureInfo.InvariantCulture); }

    static XmlWriter Writer(PackagePart part)
    {
        return XmlWriter.Create(part.GetStream(FileMode.Create, FileAccess.Write),
            new XmlWriterSettings { Encoding = new UTF8Encoding(false, true), CloseOutput = true });
    }

    static void Write(Stream output, string[][] rows)
    {
        using (var package = Package.Open(output, FileMode.Create, FileAccess.ReadWrite))
        {
            var book = package.CreatePart(Book, Mime + "sheet.main+xml", CompressionOption.Normal);
            var sheet = package.CreatePart(Sheet, Mime + "worksheet+xml", CompressionOption.Normal);
            var strings = package.CreatePart(Strings, Mime + "sharedStrings+xml", CompressionOption.Normal);
            package.CreateRelationship(new Uri("xl/workbook.xml", UriKind.Relative),
                TargetMode.Internal, RelNs + "/officeDocument", "rId1");
            book.CreateRelationship(new Uri("worksheets/sheet1.xml", UriKind.Relative),
                TargetMode.Internal, RelNs + "/worksheet", "rId1");
            book.CreateRelationship(new Uri("sharedStrings.xml", UriKind.Relative),
                TargetMode.Internal, RelNs + "/sharedStrings", "rId2");
            using (var xml = Writer(book))
            {
                xml.WriteStartElement("workbook", SheetNs);
                xml.WriteStartElement("sheets", SheetNs);
                xml.WriteStartElement("sheet", SheetNs);
                xml.WriteAttributeString("name", "Sheet1");
                xml.WriteAttributeString("sheetId", "1");
                xml.WriteAttributeString("r", "id", RelNs, "rId1");
                xml.WriteEndElement();
                xml.WriteEndElement();
                xml.WriteEndElement();
            }

            var indices = new Dictionary<string, int>(StringComparer.Ordinal);
            var values = new List<string>();
            int count = 0;
            using (var xml = Writer(sheet))
            {
                xml.WriteStartElement("worksheet", SheetNs);
                xml.WriteStartElement("sheetData", SheetNs);
                for (int i = 0; i < rows.Length; i++)
                {
                    bool started = false;
                    for (int j = 0; j < rows[i].Length; j++)
                    {
                        string text = rows[i][j];
                        if (text.Length == 0) continue;
                        if (!started)
                        {
                            xml.WriteStartElement("row", SheetNs);
                            xml.WriteAttributeString("r", Number(i + 1));
                            started = true;
                        }
                        int index;
                        if (!indices.TryGetValue(text, out index))
                        {
                            index = values.Count;
                            values.Add(text);
                            indices.Add(text, index);
                        }
                        xml.WriteStartElement("c", SheetNs);
                        xml.WriteAttributeString("r", Excel.Column(j + 1) + Number(i + 1));
                        xml.WriteAttributeString("t", "s");
                        xml.WriteElementString("v", SheetNs, Number(index));
                        xml.WriteEndElement();
                        count++;
                    }
                    if (started) xml.WriteEndElement();
                }
                xml.WriteFullEndElement();
                xml.WriteEndElement();
            }
            using (var xml = Writer(strings))
            {
                xml.WriteStartElement("sst", SheetNs);
                xml.WriteAttributeString("count", Number(count));
                xml.WriteAttributeString("uniqueCount", Number(values.Count));
                foreach (string value in values)
                {
                    xml.WriteStartElement("si", SheetNs);
                    xml.WriteStartElement("t", SheetNs);
                    xml.WriteAttributeString("xml", "space", "http://www.w3.org/XML/1998/namespace", "preserve");
                    xml.WriteString(Special.Replace(value, match =>
                        "_x" + ((int)match.Value[0]).ToString("X4", CultureInfo.InvariantCulture) + "_"));
                    xml.WriteEndElement();
                    xml.WriteEndElement();
                }
                xml.WriteFullEndElement();
            }
        }
    }

    static XmlReader Reader(Package package, Uri uri)
    {
        return XmlReader.Create(package.GetPart(uri).GetStream(FileMode.Open, FileAccess.Read),
            new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit, XmlResolver = null, CloseInput = true });
    }

    static void CheckLink(PackageRelationship link, string kind, Uri expected)
    {
        if (link.TargetMode != TargetMode.Internal ||
            link.RelationshipType != "http://schemas.openxmlformats.org/officeDocument/2006/relationships/" + kind ||
            PackUriHelper.ResolvePartUri(link.SourceUri, link.TargetUri) != expected)
            throw new InvalidDataException("Workbook relationship differs");
    }

    // Reopen the actual package and resolve each stored index independently.
    // The strict element sequence rejects formulas, extra cells and missing rows.
    static void Verify(Stream input, string[][] rows)
    {
        input.Position = 0;
        using (var package = Package.Open(input, FileMode.Open, FileAccess.Read))
        {
            CheckLink(package.GetRelationship("rId1"), "officeDocument", Book);
            var book = package.GetPart(Book);
            CheckLink(book.GetRelationship("rId1"), "worksheet", Sheet);
            CheckLink(book.GetRelationship("rId2"), "sharedStrings", Strings);
            var values = new List<string>();
            using (var xml = Reader(package, Strings))
            {
                xml.ReadStartElement("sst", SheetNs);
                while (xml.IsStartElement("si", SheetNs))
                {
                    xml.ReadStartElement();
                    string text = xml.ReadElementContentAsString("t", SheetNs);
                    values.Add(Escape.Replace(text, match => ((char)Convert.ToInt32(match.Groups[1].Value, 16)).ToString()));
                    xml.ReadEndElement();
                }
                xml.ReadEndElement();
            }
            using (var xml = Reader(package, Sheet))
            {
                xml.ReadStartElement("worksheet", SheetNs);
                xml.ReadStartElement("sheetData", SheetNs);
                for (int i = 0; i < rows.Length; i++)
                {
                    bool started = false;
                    for (int j = 0; j < rows[i].Length; j++)
                    {
                        string value = rows[i][j];
                        if (value.Length == 0) continue;
                        if (!started)
                        {
                            if (xml.GetAttribute("r") != Number(i + 1)) throw new InvalidDataException("Row differs");
                            xml.ReadStartElement("row", SheetNs);
                            started = true;
                        }
                        if (xml.GetAttribute("r") != Excel.Column(j + 1) + Number(i + 1) || xml.GetAttribute("t") != "s")
                            throw new InvalidDataException("Cell differs");
                        xml.ReadStartElement("c", SheetNs);
                        int index = xml.ReadElementContentAsInt("v", SheetNs);
                        if (index < 0 || index >= values.Count || values[index] != value)
                            throw new InvalidDataException("Text differs");
                        xml.ReadEndElement();
                    }
                    if (started) xml.ReadEndElement();
                }
                xml.ReadEndElement();
                xml.ReadEndElement();
            }
        }
    }

    internal static object Document(string source, string target)
    {
        target = Path.GetFullPath(target);
        if (!Office.IsReportSource(source) || !String.Equals(Path.GetExtension(target), ".xlsx",
            StringComparison.OrdinalIgnoreCase)) throw new ArgumentException();
        if (File.Exists(target)) throw new IOException("Destination exists");
        string stage = Path.Combine(Path.GetDirectoryName(target), ".zh-" + Guid.NewGuid().ToString("N") + ".xlsx");
        using (var lease = File.OpenRead(source))
        {
            int columns;
            string[][] rows = Excel.Read(source, out columns);
            string hash;
            bool ours = false;
            try
            {
                using (var output = new FileStream(stage, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None))
                {
                    ours = true;
                    Write(output, rows);
                    output.Flush(true);
                    Verify(output, rows);
                    hash = Zenny.Hash(output);
                }
                File.Move(stage, target);
                ours = false;
            }
            finally { if (ours) File.Delete(stage); }
            using (var file = File.OpenRead(target))
                if (Zenny.Hash(file) != hash) throw new InvalidDataException("Published workbook changed");
            return new { status = "VERIFIED", rows = rows.Length, columns, inspect = false,
                         engine = "OpenXML", sha256 = hash };
        }
    }
}
