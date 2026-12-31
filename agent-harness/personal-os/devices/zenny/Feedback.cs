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

        delegate void EventProc(IntPtr hook, uint kind, IntPtr hwnd, int obj, int child, uint tid, uint time);
        [DllImport("user32.dll")]
        static extern IntPtr SetWinEventHook(uint first, uint last, IntPtr module, EventProc callback,
            uint process, uint threadId, uint flags);
        [DllImport("user32.dll")] static extern bool UnhookWinEvent(IntPtr hook);
        [DllImport("user32.dll")]
        static extern uint MsgWaitForMultipleObjectsEx(uint count, IntPtr handles, uint timeout, uint mask, uint flags);
        [StructLayout(LayoutKind.Sequential)]
        struct Message
        {
            public IntPtr hwnd;
            public uint id;
            public UIntPtr wParam;
            public IntPtr lParam;
            public uint time;
            public int x, y;
            public uint extra;
        }
        [DllImport("user32.dll", EntryPoint = "PeekMessageW")]
        static extern bool PeekMessage(out Message message, IntPtr hwnd, uint first, uint last, uint flags);

        internal Dictionary<string, object> WaitForToggle(long id, string desired, int budget)
        {
            if (budget < 0 || (desired != "On" && desired != "Off")) throw new ArgumentException();
            var clock = Stopwatch.StartNew();
            var json = new System.Web.Script.Serialization.JavaScriptSerializer();
            var target = new IntPtr(id);
            int reads = 0, events = 0;
            IntPtr hook = IntPtr.Zero;
            // Out-of-context callbacks run on this worker. They only invalidate the
            // observation; every success still requires a fresh bound UIA read.
            EventProc notify = delegate(IntPtr source, uint kind, IntPtr hwnd, int obj, int child, uint tid, uint time) {
                if (hwnd == target) events++;
            };
            try
            {
                while (true)
                {
                    int prior = events;
                    var row = json.Deserialize<Dictionary<string, object>>(Zenny.Json(Execute("read " + id)));
                    row["reads"] = ++reads;
                    row["waitElapsedMs"] = clock.ElapsedMilliseconds;
                    row["stateEvents"] = events;
                    row["hookActive"] = hook != IntPtr.Zero;
                    if (!"OBSERVED".Equals(row["status"]) || desired.Equals(row["after"])) return row;
                    long remaining = budget - clock.ElapsedMilliseconds;
                    if (remaining <= 0)
                    {
                        row["status"] = "TIMEOUT";
                        return row;
                    }
                    if (reads == 1 && pid != 0 && Bound(target))
                    {
                        // EVENT_OBJECT_STATECHANGE, process-scoped, WINEVENT_OUTOFCONTEXT.
                        hook = SetWinEventHook(0x800A, 0x800A, IntPtr.Zero, notify, pid, 0, 0);
                        if (hook != IntPtr.Zero) continue; // close read/subscribe race
                    }
                    if (hook == IntPtr.Zero)
                    {
                        Thread.Sleep((int)Math.Min(16L, remaining));
                        continue;
                    }
                    // Drain pending callbacks without consuming application messages.
                    // A periodic read covers providers that omit state notifications.
                    long next = Math.Min(budget, clock.ElapsedMilliseconds + 64);
                    while (events == prior)
                    {
                        Message message;
                        PeekMessage(out message, IntPtr.Zero, 0, 0, 0);
                        long delay = next - clock.ElapsedMilliseconds;
                        if (events != prior || delay <= 0) break;
                        if (MsgWaitForMultipleObjectsEx(0, IntPtr.Zero, (uint)delay, 0x04FF, 0) == uint.MaxValue)
                        {
                            Thread.Sleep((int)Math.Min(16L, delay));
                            break;
                        }
                    }
                }
            }
            finally
            {
                if (hook != IntPtr.Zero) UnhookWinEvent(hook);
                GC.KeepAlive(notify);
            }
        }

        [DllImport("user32.dll")] static extern bool IsWindowEnabled(IntPtr hwnd);

        const uint GetCount = 0x18B, GetSelection = 0x188, GetTop = 0x18E;
        const uint SetSelection = 0x186, SetTop = 0x197;

        int ListMessage(IntPtr hwnd, uint message, int index = 0)
        {
            UIntPtr result;
            if (!Bound(hwnd) || SendMessageTimeout(hwnd, message, new IntPtr(index),
                IntPtr.Zero, 0x22, 1000, out result) == IntPtr.Zero)
                throw new InvalidOperationException();
            return unchecked((int)result.ToUInt64());
        }

        // LB_SETCURSEL changes control state but does not send LBN_SELCHANGE.
        // Verify the control only. No interaction with the parent's command handler.
        object ListCommand(string[] args)
        {
            var clock = Stopwatch.StartNew();
            var fg = GetForegroundWindow();
            uint clipboard = GetClipboardSequenceNumber();
            int? count = null, selected = null, top = null;
            bool attempted = false;
            Func<string, object> report = status => new {
                status, count, selected, top, attempted, elapsedMs = clock.ElapsedMilliseconds,
                foregroundEndpointsEqual = fg == GetForegroundWindow(),
                clipboardSequenceEqual = clipboard == GetClipboardSequenceNumber()
            };
            try
            {
                bool read = args[0] == "list", select = args[0] == "select";
                long id;
                int expected = 0, desired = 0;
                if (args.Length != (read ? 2 : 4) || !long.TryParse(args[1], out id) ||
                    (!read && (!int.TryParse(args[2], out expected) || !int.TryParse(args[3], out desired)
                        || expected < (select ? -1 : 0) || desired < 0)))
                    return report("INVALID_REQUEST");
                var hwnd = new IntPtr(id);
                if (!Bound(hwnd)) return report("TARGET_MISMATCH");
                var name = new StringBuilder(256);
                GetClassName(hwnd, name, name.Capacity);
                var cls = name.ToString();
                const int unsupported = 0x8 | 0x800 | 0x4000; // MULTIPLESEL, EXTENDEDSEL, NOSEL
                if ((!cls.Equals("ListBox", StringComparison.OrdinalIgnoreCase) &&
                    !cls.StartsWith("WindowsForms10.LISTBOX.", StringComparison.OrdinalIgnoreCase)) ||
                    (Style(hwnd, -16) & unsupported) != 0)
                    return report("UNSUPPORTED");
                Action observe = delegate {
                    count = ListMessage(hwnd, GetCount);
                    selected = ListMessage(hwnd, GetSelection);
                    top = ListMessage(hwnd, GetTop);
                    if (count < 0 || selected < -1 || selected >= count || top < 0 || !Bound(hwnd))
                        throw new InvalidOperationException();
                };
                observe();
                if (read) return report("OBSERVED");
                if ((select ? selected : top) != expected) return report("STALE");
                if (desired >= count) return report("INVALID_REQUEST");
                if (desired == expected) return report("ALREADY_MATCHES");
                if (!IsWindowEnabled(hwnd)) return report("DISABLED");
                if (ListMessage(hwnd, GetCount) != count ||
                    ListMessage(hwnd, select ? GetSelection : GetTop) != expected)
                    return report("STALE");
                int? initialCount = count;
                count = selected = top = null;
                attempted = true;
                int result = ListMessage(hwnd, select ? SetSelection : SetTop, desired);
                observe();
                return report(result != -1 && count == initialCount &&
                    (select ? selected : top) == desired ? "VERIFIED" : "RECONCILE");
            }
            catch (Exception) { return report(attempted ? "RECONCILE" : "UNVERIFIED"); }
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
                if (a.Length > 0 && (a[0] == "list" || a[0] == "select" || a[0] == "scroll"))
                    return ListCommand(a);
                if (a.Length > 0 && (a[0] == "text" || a[0] == "matches")) return TextCommand(a);
                long id;
                int wait = 0;
                if (a.Length == 4 && a[0] == "wait" && long.TryParse(a[1], out id) &&
                    (a[2] == "On" || a[2] == "Off") && int.TryParse(a[3], out wait) && wait >= 0)
                    return WaitForToggle(id, a[2], wait);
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
