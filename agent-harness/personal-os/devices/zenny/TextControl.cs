using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Automation;

static partial class Feedback
{
    sealed partial class Session
    {
        [DllImport("user32.dll", EntryPoint = "SendMessageTimeoutW", CharSet = CharSet.Unicode)]
        static extern IntPtr SendText(IntPtr hwnd, uint msg, IntPtr w, string text,
            uint flags, uint timeout, out UIntPtr result);

        [DllImport("user32.dll", EntryPoint = "SendMessageTimeoutW", CharSet = CharSet.Unicode)]
        static extern IntPtr GetText(IntPtr hwnd, uint msg, IntPtr w, StringBuilder text,
            uint flags, uint timeout, out UIntPtr result);
        [DllImport("user32.dll", EntryPoint = "GetWindowLongW")]
        static extern int Style(IntPtr hwnd, int index);

        static string ReadValue(IntPtr hwnd, ValuePattern value, int wait)
        {
            if (value != null) return value.Current.Value;
            // Multiline EDIT often exposes TextPattern but not ValuePattern.
            UIntPtr length, copied;
            if ((Style(hwnd, -16) & 0x20) != 0 ||
                SendMessageTimeout(hwnd, 14, IntPtr.Zero, IntPtr.Zero, 0x22, (uint)wait, out length) == IntPtr.Zero)
                throw new InvalidOperationException();
            int size = checked((int)length.ToUInt64() + 2);
            var buffer = new StringBuilder(size);
            if (GetText(hwnd, 13, new IntPtr(size), buffer, 0x22, (uint)wait, out copied) == IntPtr.Zero ||
                copied != length || (ulong)buffer.Length != copied.ToUInt64())
                throw new InvalidOperationException();
            return buffer.ToString();
        }

        static string DecodeText(string token)
        {
            if (token == "-") return "";
            var text = new UTF8Encoding(false, true).GetString(Convert.FromBase64String(token));
            if (text.IndexOf('\0') >= 0) throw new FormatException();
            return text;
        }

        static ValuePattern Value(AutomationElement e)
        {
            object value;
            if (e.Current.IsPassword || !e.TryGetCurrentPattern(ValuePattern.Pattern, out value))
                return null;
            return (ValuePattern)value;
        }

        internal object TextCommand(string[] args)
        {
            var clock = Stopwatch.StartNew();
            var fg = GetForegroundWindow();
            uint clipboard = GetClipboardSequenceNumber();
            bool attempted = false;
            Func<string, object> report = status => new {
                status, attempted, elapsedMs = clock.ElapsedMilliseconds,
                foregroundEndpointsEqual = fg == GetForegroundWindow(),
                clipboardSequenceEqual = clipboard == GetClipboardSequenceNumber()
            };
            try
            {
                bool match = args[0] == "matches";
                int wait = 5000;
                long id;
                if (match ? args.Length != 3 && args.Length != 4 :
                            args.Length != 4 && args.Length != 5) return report("INVALID_REQUEST");
                if (!long.TryParse(args[1], out id)) return report("INVALID_REQUEST");
                if (args.Length >= 4 && (!int.TryParse(args[3], out wait) || wait < 0))
                    return report("INVALID_REQUEST");
                var hwnd = new IntPtr(id);
                string wanted = DecodeText(args[2]);
                string expected = args.Length == 5 ? DecodeText(args[4]) : null;
                if (!Bound(hwnd)) return report("TARGET_MISMATCH");
                var e = AutomationElement.FromHandle(hwnd);
                if (e.Current.ProcessId != pid) return report("TARGET_MISMATCH");
                if (e.Current.IsPassword) return report("PASSWORD_FIELD");
                var cls = new StringBuilder(256);
                GetClassName(hwnd, cls, cls.Capacity);
                bool native = cls.ToString().Equals("Edit", StringComparison.OrdinalIgnoreCase);
                var pattern = Value(e);
                if (!native && pattern == null) return report("UNSUPPORTED");
                string before = ReadValue(hwnd, pattern, wait);
                if (match) return report(before == wanted ? "MATCH" : "DIFFERENT");
                if (expected != null && expected != before) return report("STALE");
                if (before == wanted) return report("ALREADY_MATCHES");
                if (!e.Current.IsEnabled) return report("DISABLED");
                if ((pattern != null && pattern.Current.IsReadOnly) || (native && (Style(hwnd, -16) & 0x800) != 0)) return report("READ_ONLY");
                var current = AutomationElement.FromHandle(hwnd);
                if (!Bound(hwnd) || !Automation.Compare(e, current)) return report("STALE");
                var live = Value(current);
                if (current.Current.IsPassword || (live == null && !native) || (live != null && live.Current.IsReadOnly) ||
                    ReadValue(hwnd, live, wait) != before) return report("STALE");
                if (!current.Current.IsEnabled || current.Current.IsPassword || !Bound(hwnd)) return report("STALE");
                attempted = true;
                if (native)
                {
                    UIntPtr result;
                    SendText(hwnd, 0x000C, IntPtr.Zero, wanted, 0x22, (uint)wait, out result);
                }
                else live.SetValue(wanted);
                var elapsed = Stopwatch.StartNew();
                while (true)
                {
                    if (!Bound(hwnd)) return report("RECONCILE");
                    var fresh = AutomationElement.FromHandle(hwnd);
                    if (!Automation.Compare(e, fresh)) return report("RECONCILE");
                    var readback = Value(fresh);
                    if (fresh.Current.IsPassword || (!native && readback == null)) return report("RECONCILE");
                    if (ReadValue(hwnd, readback, wait) == wanted && Bound(hwnd)) return report("VERIFIED");
                    if (elapsed.ElapsedMilliseconds >= wait) return report("RECONCILE");
                    Thread.Sleep(1);
                }
            }
            catch (Exception ex)
            {
                if (attempted) return report("RECONCILE");
                return report(ex is FormatException || ex is DecoderFallbackException ?
                    "INVALID_REQUEST" : "UNVERIFIED");
            }
        }
    }
}
