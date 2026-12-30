using System;
using System.Diagnostics;
using System.IO;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Automation;

static partial class Feedback
{
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] static extern bool IsChild(IntPtr parent, IntPtr child);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint GetClipboardSequenceNumber();

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int GetClassName(IntPtr hwnd, StringBuilder name, int size);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr SendMessageTimeout(IntPtr hwnd, uint message, IntPtr w, IntPtr l,
        uint flags, uint timeout, out UIntPtr result);

    static bool NativeCheckBox(IntPtr hwnd, AutomationElement element)
    {
        if (element.Current.ControlType != ControlType.CheckBox) return false;
        var name = new StringBuilder(256);
        GetClassName(hwnd, name, name.Capacity);
        string cls = name.ToString();
        return cls.Equals("Button", StringComparison.OrdinalIgnoreCase) ||
            cls.StartsWith("WindowsForms10.BUTTON.", StringComparison.OrdinalIgnoreCase);
    }

    delegate bool Visit(IntPtr hwnd, IntPtr context);
    [DllImport("user32.dll")]
    static extern bool EnumChildWindows(IntPtr root, Visit visit, IntPtr context);

    internal sealed partial class Session
    {
        internal IntPtr root;
        internal uint pid, thread;

        bool Bound(IntPtr child)
        {
            uint owner, target;
            return thread != 0 && GetWindowThreadProcessId(root, out owner) == thread &&
                owner == pid && (child == root || IsChild(root, child)) &&
                GetWindowThreadProcessId(child, out target) != 0 && target == pid;
        }

        static TogglePattern Pattern(AutomationElement element)
        {
            object pattern;
            return element.TryGetCurrentPattern(TogglePattern.Pattern, out pattern)
                ? (TogglePattern)pattern : null;
        }

        object Controls()
        {
            if (!Bound(root)) return new { status = "TARGET_MISMATCH" };
            var handles = new List<IntPtr>();
            EnumChildWindows(root, delegate(IntPtr child, IntPtr unused) {
                handles.Add(child);
                return true;
            }, IntPtr.Zero);
            var rows = new List<object>();
            int missing = 0;
            foreach (var h in handles)
            {
                if (!Bound(h)) { missing++; continue; }
                try
                {
                    var e = AutomationElement.FromHandle(h);
                    var toggle = Pattern(e);
                    var role = e.Current.ControlType.ProgrammaticName;
                    var enabled = e.Current.IsEnabled;
                    var state = toggle == null ? null : toggle.Current.ToggleState.ToString();
                    if (e.Current.ProcessId != pid || !Bound(h)) { missing++; continue; }
                    rows.Add(new { hwnd = h.ToInt64(), role, enabled, state });
                }
                catch (ElementNotAvailableException) { missing++; }
            }
            if (!Bound(root)) return new { status = "TARGET_MISMATCH" };
            return new { status = "OBSERVED", controls = rows, missing };
        }

        internal object Execute(string line)
        {
            var clock = Stopwatch.StartNew();
            var foreground = GetForegroundWindow();
            uint clipboard = GetClipboardSequenceNumber();
            bool attempted = false;
            string method = null, error = null, before = null, after = null, role = null;
            Func<string, object> report = status => new {
                status, method, error, role, before, after, attempted,
                elapsedMs = clock.ElapsedMilliseconds,
                foregroundEndpointsEqual = foreground == GetForegroundWindow(),
                clipboardSequenceEqual = clipboard == GetClipboardSequenceNumber()
            };
            try
            {
                string[] a = line.Split(new char[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
                if (a.Length == 1 && a[0] == "controls") return Controls();
                if (a.Length > 0 && (a[0] == "text" || a[0] == "matches")) return TextCommand(a);
                long id;
                int wait = 0;
                bool read = a.Length == 2 && a[0] == "read";
                if (!read && !((a.Length == 4 || a.Length == 5) && a[0] == "ensure" &&
                    (a[2] == "On" || a[2] == "Off") && int.TryParse(a[3], out wait) && wait >= 0))
                    return report("INVALID_REQUEST");
                if (!long.TryParse(a[1], out id)) return report("INVALID_REQUEST");
                var hwnd = new IntPtr(id);
                if (!Bound(hwnd)) return report("TARGET_MISMATCH");
                var element = AutomationElement.FromHandle(hwnd);
                if (element.Current.ProcessId != pid) return report("TARGET_MISMATCH");
                role = element.Current.ControlType.ProgrammaticName;
                var toggle = Pattern(element);
                if (toggle == null) return report(read ? "OBSERVED" : "UNSUPPORTED");
                before = after = toggle.Current.ToggleState.ToString();
                if (read) return report("OBSERVED");
                if (a.Length == 5 && a[4] != before) return report("STALE");
                if (before == a[2]) return report("ALREADY_MATCHES");
                if (!element.Current.IsEnabled) return report("DISABLED");
                var current = AutomationElement.FromHandle(hwnd);
                if (!Bound(hwnd) || !Automation.Compare(element, current) ||
                    toggle.Current.ToggleState.ToString() != before)
                    return report("STALE");
                bool native = NativeCheckBox(hwnd, current);
                if (!Bound(hwnd)) return report("STALE");
                method = native ? "BM_CLICK" : "UIA_TOGGLE";
                attempted = true;
                after = null;
                if (native)
                {
                    UIntPtr result;
                    // Standard button notification on the target thread, no global input.
                    if (SendMessageTimeout(hwnd, 0x00F5, IntPtr.Zero, IntPtr.Zero,
                        0x22, (uint)wait, out result) == IntPtr.Zero) error = "SEND_UNCONFIRMED";
                }
                else toggle.Toggle();
                var elapsed = Stopwatch.StartNew();
                while (true)
                {
                    if (!Bound(hwnd)) return report("RECONCILE");
                    var fresh = AutomationElement.FromHandle(hwnd);
                    if (!Automation.Compare(element, fresh)) return report("RECONCILE");
                    var state = Pattern(fresh);
                    if (state == null) return report("RECONCILE");
                    after = state.Current.ToggleState.ToString();
                    if (after == a[2]) return report("VERIFIED");
                    if (elapsed.ElapsedMilliseconds >= wait) return report("RECONCILE");
                    Thread.Sleep(1);
                }
            }
            catch (Exception ex) { error = ex.GetType().Name; return report(attempted ? "RECONCILE" : "UNVERIFIED"); }
        }
    }

    internal static Session Bind(long root, uint pid)
    {
        var session = new Session { root = new IntPtr(root), pid = pid };
        uint owner;
        session.thread = GetWindowThreadProcessId(session.root, out owner);
        if (owner != session.pid) session.thread = 0;
        return session;
    }

    internal static int Run(string[] args)
    {
        if (args.Length != 3) throw new ArgumentException();
        var session = Bind(long.Parse(args[1]), uint.Parse(args[2]));
        int code = 0;
        var worker = new Thread(delegate() {
            try
            {
                using (var input = new StreamReader(Console.OpenStandardInput()))
                using (var output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false)))
                {
                    output.AutoFlush = true;
                    string line;
                    while ((line = input.ReadLine()) != null && line != "stop")
                        output.WriteLine(Zenny.Json(session.Execute(line)));
                }
            }
            catch (IOException) { code = 1; }
        });
        worker.SetApartmentState(ApartmentState.MTA);
        worker.Start();
        worker.Join();
        return code;
    }
}
