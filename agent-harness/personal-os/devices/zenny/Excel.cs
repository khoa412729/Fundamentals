using System;
using System.IO;
using System.IO.Packaging;
using System.Xml;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Diagnostics;
using Phase = Office.ExcelPhase;

internal static class Excel
{
    const BindingFlags Get = BindingFlags.GetProperty;
    const BindingFlags Set = BindingFlags.SetProperty;
    const BindingFlags Call = BindingFlags.InvokeMethod;

    static object Invoke(object owner, string name, BindingFlags flags, params object[] args)
    {
        try
        {
            return owner.GetType().InvokeMember(name, flags | BindingFlags.OptionalParamBinding,
                null, owner, args, System.Globalization.CultureInfo.GetCultureInfo("en-US"));
        }
        catch (Exception error)
        {
            // Preserve the original HRESULT without letting a detected prompt
            // trigger a new read session or another cleanup call.
            if (filter != null && filter.HasDialog(IntPtr.Zero))
                throw new InvalidOperationException("Excel dialog pending", error);
            throw;
        }
    }

    static void Release(object obj)
    {
        if (obj != null) Marshal.ReleaseComObject(obj);
    }

    const int MaxRows = 1048576, MaxColumns = 16384, MaxCell = 32767;

    // Input has LF line endings. Ignore one UTF-8 signature and one final
    // newline, exactly as in Read. No cell arrays needed for bundle preflight.
    internal static string CheckTable(string text, out int columns)
    {
        int rows = 1, width = 1, length = 0;
        columns = 1;
        for (int i = text.Length > 0 && text[0] == '\uFEFF' ? 1 : 0; i < text.Length; ++i)
        {
            char ch = text[i];
            if (ch == '\n')
            {
                if (i + 1 < text.Length && ++rows > MaxRows) return "ExcelRowLimit";
                width = 1;
                length = 0;
            }
            else if (ch == '\t')
            {
                if (++width > MaxColumns) return "ExcelColumnLimit";
                columns = Math.Max(columns, width);
                length = 0;
            }
            else if (ch == '\0') return "InvalidCell";
            else if (++length > MaxCell) return "ExcelCellLimit";
        }
        return null;
    }

    internal static string[][] Read(string source, out int columns)
    {
        string text = new UTF8Encoding(false, true).GetString(File.ReadAllBytes(source));
        text = text.Replace("\r\n", "\n").Replace('\r', '\n');
        string error = CheckTable(text, out columns);
        if (error != null) throw new InvalidDataException(error);
        if (text.Length > 0 && text[0] == '\uFEFF') text = text.Substring(1);
        if (text.EndsWith("\n", StringComparison.Ordinal)) text = text.Substring(0, text.Length - 1);
        string[] lines = text.Split('\n');
        string[][] rows = new string[lines.Length][];
        for (int i = 0; i < lines.Length; i++) rows[i] = lines[i].Split('\t');
        return rows;
    }

    internal static string Column(int number)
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
                    // Leave empty fields VT_EMPTY, just like ragged-row padding.
                    // An empty BSTR counts as evidence in Excel's COUNTIFS.
                    for (int i = 0; i < count; i++)
                    {
                        string[] row = rows[start + i];
                        for (int j = 0; j < row.Length; j++)
                            if (row[j].Length != 0) values[i, j] = row[j];
                    }
                    if (count * columns == 1 && values[0, 0] == null)
                        Invoke(range, "ClearContents", Call);
                    else Invoke(range, "Value2", Set, count * columns == 1 ? values[0, 0] : values);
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
                    int firstRow = matrix == null ? 0 : matrix.GetLowerBound(0);
                    int firstColumn = matrix == null ? 0 : matrix.GetLowerBound(1);
                    for (int i = 0; i < count; i++)
                    {
                        string[] row = rows[start + i];
                        for (int j = 0; j < columns; j++)
                        {
                            object actual = matrix == null ? data :
                                matrix.GetValue(i + firstRow, j + firstColumn);
                            string expected = j < row.Length && row[j].Length != 0 ? row[j] : null;
                            if (!Object.Equals(actual, expected))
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
            Finish(book, "Close", false);
        }
    }

    // Excel can calculate on open, before a cell can be inspected via COM.
    // Check the trusted data workbook first, including sheets other than the
    // one being edited. Do not use Excel as a sanitizer for active documents.
    static void CheckPackage(Stream input)
    {
        using (var package = Package.Open(input, FileMode.Open, FileAccess.Read))
        {
            bool workbook = false;
            foreach (PackagePart part in package.GetParts())
            {
                string name = part.Uri.ToString().ToLowerInvariant();
                if (name == "/xl/workbook.xml" &&
                    part.ContentType == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml")
                    workbook = true;
                if (name.StartsWith("/xl/") && !name.StartsWith("/xl/media/") &&
                    (!name.EndsWith(".xml") && !name.EndsWith(".rels") ||
                     name.StartsWith("/xl/externallinks/") || name.StartsWith("/xl/macrosheets/") ||
                     name.StartsWith("/xl/querytables/") || name == "/xl/connections.xml"))
                    throw new InvalidDataException("Unsupported active workbook part");
                if (!name.EndsWith(".xml") && !name.EndsWith(".rels")) continue;
                using (var stream = part.GetStream(FileMode.Open, FileAccess.Read))
                using (var xml = XmlReader.Create(stream, new XmlReaderSettings {
                    DtdProcessing = DtdProcessing.Prohibit, XmlResolver = null }))
                {
                    while (xml.Read())
                    {
                        if (xml.NodeType != XmlNodeType.Element) continue;
                        string tag = xml.LocalName;
                        if (tag == "f" || tag == "definedName" || tag == "externalReference" ||
                            tag.IndexOf("formula", StringComparison.OrdinalIgnoreCase) >= 0 ||
                            (tag == "Relationship" && xml.GetAttribute("TargetMode") == "External"))
                            throw new InvalidDataException("Expected literal workbook without links");
                    }
                }
            }
            if (!workbook) throw new InvalidDataException("Expected .xlsx workbook");
        }
    }

    static void CheckCell(object cell, string value, bool original)
    {
        if (!Object.Equals(Invoke(cell, "HasFormula", Get), false))
            throw new InvalidDataException("Unexpected formula");
        object actual = Invoke(cell, "Value2", Get);
        // Accept legacy empty text as an edit precondition. A newly cleared
        // cell must be genuinely blank, both before saving and on reopen.
        if (original && value.Length == 0 && "".Equals(actual)) return;
        if (!Object.Equals(actual, value.Length == 0 ? null : value))
            throw new InvalidDataException("Literal cell differs");
    }

    static void EditCell(object books, string path, string address, string expected,
                         string desired, string saveTo)
    {
        object book = Invoke(books, "Open", Call, path, 0, true, Type.Missing, "", "", true,
            Type.Missing, Type.Missing, false, false, Type.Missing, false);
        object sheets = null, sheet = null, cell = null;
        try
        {
            sheets = Invoke(book, "Worksheets", Get);
            sheet = Invoke(sheets, "Item", Get, 1);
            cell = Invoke(sheet, "Range", Get, address);
            CheckCell(cell, expected, saveTo != null);
            if (saveTo != null)
            {
                if (desired.Length == 0) Invoke(cell, "ClearContents", Call);
                else
                {
                    Invoke(cell, "NumberFormat", Set, "@");
                    Invoke(cell, "Value2", Set, desired);
                }
                CheckCell(cell, desired, false);
                Invoke(book, "SaveCopyAs", Call, saveTo);
            }
        }
        finally
        {
            Release(cell);
            Release(sheet);
            Release(sheets);
            Finish(book, "Close", false);
        }
    }

    // Office can reject a call while busy. Do not treat generic Excel
    // errors, transport loss or a semantic mismatch as a transient refusal.
    static int? BusyCode(Exception error)
    {
        while (error is TargetInvocationException && error.InnerException != null)
            error = error.InnerException;
        var com = error as COMException;
        if (com == null) return null;
        switch (unchecked((uint)com.ErrorCode))
        {
            case 0x80010001: // RPC_E_CALL_REJECTED
            case 0x8001010A: // RPC_E_SERVERCALL_RETRYLATER
            case 0x800AC472: // Excel VBA_E_IGNORE
                return com.ErrorCode;
            default: return null;
        }
    }

    // OLE calls this only for an RPC refusal, before the server accepts
    // the call. No successful or ambiguous application operation is replayed.
    static int RetryDelay(int rejection, int elapsedMs, int retries, bool modal)
    {
        if (modal || (rejection != 1 && rejection != 2) || elapsedMs < 0 ||
            elapsedMs >= 2000 || retries >= 40) return -1;
        return 100; // values below 100 request an immediate retry
    }

    [ComImport, Guid("00000016-0000-0000-C000-000000000046")]
    [InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMessageFilter
    {
        [PreserveSig] int HandleInComingCall(int type, IntPtr caller, int elapsed, IntPtr info);
        [PreserveSig] int RetryRejectedCall(IntPtr callee, int elapsed, int rejection);
        [PreserveSig] int MessagePending(IntPtr callee, int elapsed, int type);
    }

    [ThreadStatic] static ExcelFilter filter;

    [ComVisible(true), ClassInterface(ClassInterfaceType.None)]
    sealed class ExcelFilter : IMessageFilter, IDisposable
    {
        [DllImport("ole32.dll")]
        static extern int CoRegisterMessageFilter(IMessageFilter next, out IMessageFilter previous);
        [DllImport("ole32.dll")]
        static extern int CoInitializeEx(IntPtr reserved, uint model);
        [DllImport("ole32.dll")]
        static extern void CoUninitialize();
        delegate bool Visit(IntPtr window, IntPtr data);
        [DllImport("user32.dll")]
        static extern bool EnumWindows(Visit callback, IntPtr data);
        [DllImport("user32.dll")]
        static extern uint GetWindowThreadProcessId(IntPtr window, out uint process);
        [DllImport("user32.dll")]
        static extern bool IsWindowVisible(IntPtr window);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)]
        static extern int GetClassName(IntPtr window, StringBuilder name, int size);

        readonly Readback result;
        readonly ExcelFilter outer;
        readonly IMessageFilter previous;
        uint pid;
        internal bool blocked;

        internal ExcelFilter(Readback run)
        {
            result = run;
            outer = filter;
            Marshal.ThrowExceptionForHR(CoInitializeEx(IntPtr.Zero, 2)); // STA
            try
            {
                Marshal.ThrowExceptionForHR(CoRegisterMessageFilter(this, out previous));
                filter = this;
            }
            catch { CoUninitialize(); throw; }
        }

        public void Dispose()
        {
            filter = outer;
            IMessageFilter removed;
            try { Marshal.ThrowExceptionForHR(CoRegisterMessageFilter(previous, out removed)); }
            finally { CoUninitialize(); }
        }

        internal void Bind(object app)
        {
            var window = new IntPtr((int)Invoke(app, "Hwnd", Get));
            GetWindowThreadProcessId(window, out pid);
            if (HasDialog(IntPtr.Zero)) throw new InvalidOperationException("Excel dialog pending");
        }

        internal bool HasDialog(IntPtr callee)
        {
            if (blocked) return true;
            // During startup the server's rejecting thread may be known
            // before Application.Hwnd is available. Read only window classes.
            uint thread = unchecked((uint)callee.ToInt64());
            if (pid == 0 && thread == 0) return false;
            EnumWindows(delegate(IntPtr window, IntPtr unused) {
                uint process;
                uint tid = GetWindowThreadProcessId(window, out process);
                if ((pid != 0 ? process != pid : tid != thread) || !IsWindowVisible(window)) return true;
                var name = new StringBuilder(64);
                GetClassName(window, name, name.Capacity);
                if (!String.Equals(name.ToString(), "NUIDialog", StringComparison.OrdinalIgnoreCase)) return true;
                result.modal = blocked = true;
                return false;
            }, IntPtr.Zero);
            return blocked;
        }

        public int HandleInComingCall(int type, IntPtr caller, int elapsed, IntPtr info) { return 0; }
        public int MessagePending(IntPtr callee, int elapsed, int type) { return 2; }
        public int RetryRejectedCall(IntPtr callee, int elapsed, int rejection)
        {
            int delay = RetryDelay(rejection, elapsed, result.comRetries, HasDialog(callee));
            if (delay >= 0) result.comRetries++;
            return delay;
        }
    }

    static void Finish(object owner, string operation, params object[] args)
    {
        try
        {
            if (filter != null && filter.blocked) return;
            try { Invoke(owner, operation, Call, args); }
            catch (Exception error)
            {
                if (!BusyCode(error).HasValue) throw;
                System.Threading.Thread.Sleep(150);
                Invoke(owner, operation, Call, args);
            }
        }
        catch (Exception error)
        {
            // A failing finally must never turn a cell mismatch into a
            // retryable read, or let another session hide failed cleanup.
            throw new InvalidOperationException("Excel cleanup failed", error);
        }
        finally { Release(owner); }
    }

    static void WithBooks(Readback result, Action<object> action)
    {
        using (var scope = new ExcelFilter(result))
        {
            object app = Activator.CreateInstance(Type.GetTypeFromProgID("Excel.Application", true));
            object books = null;
            try
            {
                scope.Bind(app);
                Invoke(app, "Visible", Set, false);
                Invoke(app, "DisplayAlerts", Set, false);
                Invoke(app, "ScreenUpdating", Set, false);
                Invoke(app, "EnableEvents", Set, false);
                Invoke(app, "AutomationSecurity", Set, 3);
                books = Invoke(app, "Workbooks", Get);
                action(books);
            }
            finally
            {
                Release(books);
                Finish(app, "Quit");
            }
        }
    }

    sealed class Readback
    {
        readonly Stopwatch clock = Stopwatch.StartNew();
        internal readonly System.Collections.Generic.Dictionary<string, long> times =
            new System.Collections.Generic.Dictionary<string, long>();
        Phase phase;
        internal Readback(Phase first = Phase.Writer) { phase = first; }
        long start;
        internal int? recoveredReadHresult;
        internal int? recoveredStageHresult;
        internal int sharingRetries, comRetries;
        internal bool modal;

        internal void Enter(Phase next)
        {
            long now = clock.ElapsedMilliseconds;
            if (phase != next) times[phase.ToString()] = now - start;
            phase = next;
            start = now;
        }

        internal void Complete()
        {
            long now = clock.ElapsedMilliseconds;
            times[phase.ToString()] = now - start;
            times["Total"] = now;
        }

        internal Office.ExcelFailure Failure(Exception error)
        {
            long now = clock.ElapsedMilliseconds;
            return new Office.ExcelFailure(phase, error.GetBaseException().HResult,
                (int)now, (int)(now - start), modal, comRetries);
        }
    }

    // A just-closed workbook can still have an incompatible open handle.
    // Retry only acquiring our read handle. Never retry a save or a move.
    static FileStream OpenRead(string path, Readback result)
    {
        for (int attempt = 0; ; attempt++)
        {
            try { return File.OpenRead(path); }
            catch (IOException error)
            {
                if (error.HResult != unchecked((int)0x80070020) || attempt == 3) throw;
                result.sharingRetries++;
                System.Threading.Thread.Sleep(20 << attempt);
            }
        }
    }

    // The first stage read reuses the writer. A refused read always gets
    // a new session. A normal published read also has its own fresh session.
    static string VerifyPinned(FileStream file, string expected, Action<bool> readOnly, out int? recovered)
    {
        string digest = Zenny.Hash(file);
        if (expected != null && digest != expected) throw new InvalidDataException("Workbook differs");
        recovered = null;
        try { readOnly(false); }
        catch (Exception error)
        {
            recovered = BusyCode(error);
            if (!recovered.HasValue) throw;
            System.Threading.Thread.Sleep(150);
            if (Zenny.Hash(file) != digest) throw new InvalidDataException("Workbook changed");
            readOnly(true);
        }
        if (Zenny.Hash(file) != digest) throw new InvalidDataException("Workbook changed");
        return digest;
    }

    static Readback Publish(string target, Action<object, string> write, Action<object, string> verify)
    {
        string stage = Path.Combine(Path.GetDirectoryName(target),
            ".zh-" + Guid.NewGuid().ToString("N") + ".xlsx");
        string digest = null;
        var result = new Readback();
        try
        {
            FileStream held = null;
            try
            {
                try
                {
                    WithBooks(result, delegate(object books) {
                        result.Enter(Phase.Write);
                        write(books, stage);
                        result.Enter(Phase.StageRead);
                        held = OpenRead(stage, result);
                        digest = VerifyPinned(held, null, delegate(bool fresh) {
                            if (!fresh) verify(books, stage);
                            else WithBooks(result, delegate(object other) { verify(other, stage); });
                        }, out result.recoveredStageHresult);
                        result.Enter(Phase.WriterClose);
                    });
                }
                finally { if (held != null) held.Dispose(); }
                result.Enter(Phase.Publish);
                File.Move(stage, target);
            }
            finally { if (File.Exists(stage)) File.Delete(stage); }
            result.Enter(Phase.PublishedRead);
            using (var file = OpenRead(target, result))
                VerifyPinned(file, digest, delegate {
                    WithBooks(result, delegate(object books) { verify(books, target); });
                }, out result.recoveredReadHresult);
            result.Complete();
            return result;
        }
        catch (Exception error) { throw result.Failure(error); }
    }

    internal static object Replace(string source, string target, int row, int column,
                                   string expected, string desired)
    {
        source = Path.GetFullPath(source);
        target = Path.GetFullPath(target);
        if (row < 1 || row > MaxRows || column < 1 || column > MaxColumns)
            throw new ArgumentOutOfRangeException();
        if (!String.Equals(Path.GetExtension(source), ".xlsx", StringComparison.OrdinalIgnoreCase) ||
            !String.Equals(Path.GetExtension(target), ".xlsx", StringComparison.OrdinalIgnoreCase) ||
            expected == null || desired == null || desired.Length > MaxCell || desired.IndexOf('\0') >= 0)
            throw new ArgumentException();
        if (File.Exists(target)) throw new IOException("Destination exists");
        string address = Column(column) + row.ToString(System.Globalization.CultureInfo.InvariantCulture);
        using (var input = File.OpenRead(source))
        {
            CheckPackage(input);
            var result = Publish(target,
                delegate(object books, string stage) { EditCell(books, source, address, expected, desired, stage); },
                delegate(object books, string path) {
                    // The published bytes must match this checked package.
                    if (path != target)
                        using (var copy = File.OpenRead(path)) CheckPackage(copy);
                    EditCell(books, path, address, desired, null, null);
                });
            return new { status = "VERIFIED", row, column, result.recoveredReadHresult,
                result.recoveredStageHresult, result.sharingRetries, result.comRetries, excelMs = result.times };
        }
    }

    internal static object Document(string source, string target, bool inspect)
    {
        target = Path.GetFullPath(target);
        if (!String.Equals(Path.GetExtension(target), ".xlsx", StringComparison.OrdinalIgnoreCase) ||
            !Office.IsReportSource(source))
            throw new ArgumentException("Expected .txt or .tsv input and .xlsx");
        if (!inspect && File.Exists(target)) throw new IOException("Destination exists");
        if (inspect && !File.Exists(target)) throw new FileNotFoundException();
        int columns;
        string[][] rows = Read(source, out columns);
        Readback result;
        if (inspect)
        {
            result = new Readback(Phase.Inspect);
            try
            {
                using (var file = OpenRead(target, result))
                    VerifyPinned(file, null, delegate {
                        WithBooks(result, delegate(object books) { Workbook(books, target, rows, columns, false); });
                    }, out result.recoveredReadHresult);
                result.Complete();
            }
            catch (Exception error) { throw result.Failure(error); }
        }
        else
            result = Publish(target,
                delegate(object books, string path) { Workbook(books, path, rows, columns, true); },
                delegate(object books, string path) { Workbook(books, path, rows, columns, false); });
        return new { status = "VERIFIED", rows = rows.Length, columns, inspect, result.recoveredReadHresult,
            result.recoveredStageHresult, result.sharingRetries, result.comRetries, excelMs = result.times };
    }
}
