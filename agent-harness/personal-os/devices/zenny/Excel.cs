using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;

internal static class Excel
{
    const BindingFlags Get = BindingFlags.GetProperty;
    const BindingFlags Set = BindingFlags.SetProperty;
    const BindingFlags Call = BindingFlags.InvokeMethod;

    static object Invoke(object owner, string name, BindingFlags flags, params object[] args)
    {
        return owner.GetType().InvokeMember(name, flags | BindingFlags.OptionalParamBinding,
            null, owner, args, System.Globalization.CultureInfo.GetCultureInfo("en-US"));
    }

    static void Release(object obj)
    {
        if (obj != null) Marshal.ReleaseComObject(obj);
    }

    static string[][] Read(string source, out int columns)
    {
        string text = new UTF8Encoding(false, true).GetString(File.ReadAllBytes(source));
        if (text.Length > 0 && text[0] == '\uFEFF') text = text.Substring(1);
        text = text.Replace("\r\n", "\n").Replace('\r', '\n');
        if (text.EndsWith("\n", StringComparison.Ordinal)) text = text.Substring(0, text.Length - 1);
        string[] lines = text.Split('\n');
        if (lines.Length > 1048576) throw new InvalidDataException("Too many rows");
        string[][] rows = new string[lines.Length][];
        columns = 1;
        for (int i = 0; i < lines.Length; i++)
        {
            rows[i] = lines[i].Split('\t');
            columns = Math.Max(columns, rows[i].Length);
            if (columns > 16384) throw new InvalidDataException("Too many columns");
            foreach (string value in rows[i])
                if (value.Length > 32767 || value.IndexOf('\0') >= 0)
                    throw new InvalidDataException("Invalid cell");
        }
        return rows;
    }

    static string Column(int number)
    {
        string result = "";
        while (number > 0)
        {
            number--;
            result = (char)('A' + number % 26) + result;
            number /= 26;
        }
        return result;
    }

    static void Cells(object sheet, string[][] rows, int columns, bool write)
    {
        // Bound each COM array independently of the size of the worksheet.
        for (int start = 0; start < rows.Length; )
        {
            int count = Math.Min(rows.Length - start, 65536 / columns);
            object range = Invoke(sheet, "Range", Get, "A" + (start + 1), Column(columns) + (start + count));
            try
            {
                if (write)
                {
                    // Format as text before assigning Value2. Never assign Formula.
                    Invoke(range, "NumberFormat", Set, "@");
                    object[,] values = new object[count, columns];
                    for (int i = 0; i < count; i++)
                        for (int j = 0; j < rows[start + i].Length; j++)
                            values[i, j] = rows[start + i][j];
                    Invoke(range, "Value2", Set, count * columns == 1 ? values[0, 0] : values);
                }
                else
                {
                    // Mixed formula/nonformula ranges return DBNull, also a failure.
                    if (!Object.Equals(Invoke(range, "HasFormula", Get), false))
                        throw new InvalidDataException("Unexpected formula");
                    object data = Invoke(range, "Value2", Get);
                    Array matrix = data as Array;
                    if (matrix == null && count * columns != 1)
                        throw new InvalidDataException("Expected range");
                    for (int i = 0; i < count; i++)
                    {
                        string[] row = rows[start + i];
                        for (int j = 0; j < columns; j++)
                        {
                            object actual = matrix == null ? data :
                                matrix.GetValue(i + matrix.GetLowerBound(0), j + matrix.GetLowerBound(1));
                            if (!Object.Equals(actual ?? "", j < row.Length ? row[j] : ""))
                                throw new InvalidDataException("Cell differs");
                        }
                    }
                }
            }
            finally { Release(range); }
            start += count;
        }
    }

    static void Workbook(object books, string path, string[][] rows, int columns, bool write)
    {
        // xlWBATWorksheet creates one sheet. Open without links, passwords,
        // write access or MRU updates.
        object book = write ? Invoke(books, "Add", Call, -4167) :
            Invoke(books, "Open", Call, path, 0, true, Type.Missing, "", "", true,
                Type.Missing, Type.Missing, false, false, Type.Missing, false);
        object sheets = null, sheet = null;
        try
        {
            sheets = Invoke(book, "Sheets", Get);
            if ((int)Invoke(sheets, "Count", Get) != 1) throw new InvalidDataException("Unexpected sheets");
            sheet = Invoke(sheets, "Item", Get, 1);
            if (!write)
            {
                object used = Invoke(sheet, "UsedRange", Get);
                object usedRows = null, usedColumns = null;
                try
                {
                    usedRows = Invoke(used, "Rows", Get);
                    usedColumns = Invoke(used, "Columns", Get);
                    if ((int)Invoke(used, "Row", Get) + (int)Invoke(usedRows, "Count", Get) - 1 > rows.Length ||
                        (int)Invoke(used, "Column", Get) + (int)Invoke(usedColumns, "Count", Get) - 1 > columns)
                        throw new InvalidDataException("Unexpected extra cells");
                }
                finally
                {
                    Release(usedColumns);
                    Release(usedRows);
                    Release(used);
                }
            }
            Cells(sheet, rows, columns, write);
            if (write) Invoke(book, "SaveAs", Call, path, 51); // xlOpenXMLWorkbook
        }
        finally
        {
            Release(sheet);
            Release(sheets);
            try { Invoke(book, "Close", Call, false); }
            finally { Release(book); }
        }
    }

    internal static object Document(string source, string target, bool inspect)
    {
        target = Path.GetFullPath(target);
        if (!String.Equals(Path.GetExtension(target), ".xlsx", StringComparison.OrdinalIgnoreCase) ||
            !String.Equals(Path.GetExtension(source), ".txt", StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("Expected .txt and .xlsx");
        if (!inspect && File.Exists(target)) throw new IOException("Destination exists");
        if (inspect && !File.Exists(target)) throw new FileNotFoundException();
        int columns;
        string[][] rows = Read(source, out columns);
        string stage = Path.Combine(Path.GetDirectoryName(target),
            ".zh-" + Guid.NewGuid().ToString("N") + ".xlsx");
        object app = Activator.CreateInstance(Type.GetTypeFromProgID("Excel.Application", true));
        object books = null;
        try
        {
            Invoke(app, "Visible", Set, false);
            Invoke(app, "DisplayAlerts", Set, false);
            Invoke(app, "EnableEvents", Set, false);
            Invoke(app, "AutomationSecurity", Set, 3);
            books = Invoke(app, "Workbooks", Get);
            if (!inspect)
            {
                try
                {
                    Workbook(books, stage, rows, columns, true);
                    Workbook(books, stage, rows, columns, false);
                    File.Move(stage, target);
                }
                finally { if (File.Exists(stage)) File.Delete(stage); }
            }
            Workbook(books, target, rows, columns, false);
            return new { status = "VERIFIED", rows = rows.Length, columns, inspect };
        }
        finally
        {
            Release(books);
            try { Invoke(app, "Quit", Call); }
            finally { Release(app); }
        }
    }
}
