using System;
using System.Drawing;
using System.Threading;
using System.Windows.Forms;

// Offscreen tool window with no activation.
class Fixture : Form
{
    protected override bool ShowWithoutActivation { get { return true; } }
    // Fully paint the client in one pass. Avoid a separate gray background erase.
    protected override void OnPaintBackground(PaintEventArgs e) {}
    protected override void OnPaint(PaintEventArgs e) { PaintTest(e.Graphics); }
    readonly Bitmap pattern = MakePattern();
    static Bitmap MakePattern()
    {
        var bmp = new Bitmap(300, 170);
        using (var g = Graphics.FromImage(bmp))
            for (int i = 0; i < 2000; ++i)
                using (var b = new SolidBrush(Color.FromArgb((i * 9719) & 0xffffff)))
                    g.FillRectangle(b, i * 37 % 300, i * 59 % 170, 4, 4);
        return bmp;
    }
    void PaintTest(Graphics g)
    {
        if (gpu && value >= 100)
        {
            g.Clear(Color.Navy);
            g.DrawImageUnscaled(pattern, 0, 0);
            using (var brush = new SolidBrush(Color.FromArgb(value, 80, 100)))
                g.FillRectangle(brush, 0, 0, 32, 32);
            return;
        }
        if (patch)
        {
            g.Clear(Color.Navy);
            if (value >= 20) g.DrawImageUnscaled(pattern, 0, 0);
            using (var brush = new SolidBrush(Color.FromArgb(value, 80, 100)))
                g.FillRectangle(brush, value % 2 == 0 ? 1901 : 50, 1061, 19, 19);
            return;
        }
        g.Clear(Color.FromArgb(value, 80, 100));
        if (value > 10) g.DrawImageUnscaled(pattern, 0, 0);
    }
    int value;
    bool patch, gpu;
    protected override void WndProc(ref Message m)
    {
        if (m.Msg == 0x318 || m.Msg == 0x317)
        {
            using (var g = Graphics.FromHdc(m.WParam)) PaintTest(g);
            m.Result = new IntPtr(1);
            return;
        }
        base.WndProc(ref m);
        // The hosted desktop can be smaller than the synthetic surface.
        // WM_GETMINMAXINFO: ptMaxTrackSize follows four POINT structures.
        if (patch && m.Msg == 0x24)
        {
            System.Runtime.InteropServices.Marshal.WriteInt32(m.LParam, 32, 1920);
            System.Runtime.InteropServices.Marshal.WriteInt32(m.LParam, 36, 1080);
        }
    }

    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern void NotifyWinEvent(uint kind, IntPtr window, int obj, int child);
    [STAThread]
    static void Main(string[] args)
    {
        bool semantic = args.Length > 0 && args[0] == "uia";
        bool gpu = args.Length > 0 && args[0] == "gpu";
        bool lists = args.Length > 0 && args[0] == "list";
        bool hd = args.Length > 0 && !semantic && !gpu && !lists;
        if (hd || gpu) SetThreadDpiAwarenessContext(new IntPtr(-4));
        using (var hints = new System.Windows.Forms.Timer { Interval = 20 })
        using (var f = new Fixture())
        {
            f.patch = hd;
            f.gpu = gpu;
            // Present a complete patch atomically, not the intermediate navy clear.
            if (gpu) f.DoubleBuffered = true;
            f.ShowInTaskbar = false;
            f.StartPosition = FormStartPosition.Manual;
            f.Location = new Point(-30000, -30000);
            f.FormBorderStyle = FormBorderStyle.None;
            if (hd) f.MaximumSize = new Size(1920, 1080);
            f.ClientSize = hd ? new Size(1920, 1080) : new Size(320, 180);
            var box = new CheckBox { FlatStyle = FlatStyle.System, Location = new Point(50, 60),
                                     Text = "Synthetic", TabStop = false };
            ListBox list = null, multi = null;
            if (lists)
            {
                list = new ListBox { Size = new Size(140, 100), TabStop = false };
                multi = new ListBox { Left = 160, SelectionMode = SelectionMode.MultiExtended };
                for (int i = 0; i < 200; i++) list.Items.Add("Item " + i);
                f.Controls.Add(list);
                f.Controls.Add(multi);
            }
            int events = 0;
            if (semantic)
            {
                f.Controls.Add(box);
                // Deliberately emit hints without changing state. A notification
                // must trigger observation but can never prove the requested effect.
                hints.Tick += delegate { NotifyWinEvent(0x800A, box.Handle, -4, 0); };
                box.CheckedChanged += delegate {
                    events++;
                    f.value = box.Checked ? 220 : 0;
                    f.Invalidate();
                    f.Update();
                };
            }
            f.Show();
            if (lists) { list.SelectedIndex = -1; list.TopIndex = 0; }
            f.Update();
            Console.WriteLine(f.Handle.ToInt64());
            if (semantic) Console.WriteLine(box.Handle.ToInt64());
            if (lists)
            {
                Console.WriteLine(list.Handle.ToInt64());
                Console.WriteLine(multi.Handle.ToInt64());
            }
            var input = new Thread(delegate() {
                string line;
                while ((line = Console.ReadLine()) != null)
                {
                    if (lists)
                    {
                        f.Invoke((Action)delegate {
                            if (line == "disable") list.Enabled = false;
                            if (line == "enable") list.Enabled = true;
                            Console.WriteLine("[{0},{1}]", list.SelectedIndex, list.TopIndex);
                        });
                        continue;
                    }
                    if (semantic)
                    {
                        f.Invoke((Action)delegate {
                            if (line == "disable") box.Enabled = false;
                            if (line == "enable") box.Enabled = true;
                            if (line == "hints") hints.Start();
                            if (line == "silent") hints.Stop();
                            if (line == "hold") box.AutoCheck = false;
                            if (line == "release") box.AutoCheck = true;
                            Console.WriteLine(events);
                        });
                        continue;
                    }
                    int v = int.Parse(line);
                    f.Invoke((Action)delegate { f.value = v; if (f.patch && v == 50) f.ClientSize = new Size(641, 361); f.Invalidate(); f.Update(); });
                    Console.WriteLine(v);
                }
                f.BeginInvoke((Action)delegate { Application.ExitThread(); });
            });
            input.IsBackground = true;
            input.Start();
            Application.Run();
            f.pattern.Dispose();
        }
    }
}
