using System.Threading;
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;

static partial class Realtime
{
    // Compare exact BGR rows, ignoring alignment padding. Both addresses
    // remain valid only while LockBits and the pinned prior are held.
    [DllImport("msvcrt.dll", CallingConvention = CallingConvention.Cdecl)]
    static extern int memcmp(IntPtr left, IntPtr right, UIntPtr size);

    sealed class History
    {
        internal const int Edge = 128;
        byte[] prior;
        int width, height;

        public List<Rectangle> Compare(Bitmap image, bool tiles, out bool reset)
        {
            int w = image.Width, h = image.Height, row = checked(w * 3);
            reset = prior == null || w != width || h != height;
            var dirty = new List<Rectangle>();
            if (reset)
            {
                prior = new byte[checked(row * h)];
                width = w;
                height = h;
            }
            var bounds = new Rectangle(0, 0, w, h);
            var data = image.LockBits(bounds, ImageLockMode.ReadOnly, PixelFormat.Format24bppRgb);
            try
            {
                var pin = GCHandle.Alloc(prior, GCHandleType.Pinned);
                try
                {
                    IntPtr addr = pin.AddrOfPinnedObject();
                    bool changed = reset;
                    var marked = new bool[(w + Edge - 1) / Edge];
                    for (int y = 0; y < h; ++y)
                    {
                        if (y % Edge == 0) Array.Clear(marked, 0, marked.Length);
                        var src = IntPtr.Add(data.Scan0, checked(y * data.Stride));
                        var old = IntPtr.Add(addr, y * row);
                        if (!reset && memcmp(src, old, (UIntPtr)(uint)row) == 0) continue;
                        changed = true;
                        if (!reset && tiles)
                        {
                            for (int x = 0; x < w; x += Edge)
                            {
                                int n = Math.Min(Edge, w - x);
                                if (marked[x / Edge] || memcmp(IntPtr.Add(src, x * 3),
                                    IntPtr.Add(old, x * 3), (UIntPtr)(uint)(n * 3)) == 0) continue;
                                marked[x / Edge] = true;
                                int top = y - y % Edge;
                                dirty.Add(new Rectangle(x, top, n, Math.Min(Edge, h - top)));
                            }
                        }
                        Marshal.Copy(src, prior, y * row, row);
                    }
                    return changed ? dirty : null;
                }
                finally { pin.Free(); }
            }
            finally { image.UnlockBits(data); }
        }
    }

    static string Encode(Bitmap image)
    {
        using (var buffer = new MemoryStream())
        {
            image.Save(buffer, ImageFormat.Png);
            return Convert.ToBase64String(buffer.GetBuffer(), 0, (int)buffer.Length);
        }
    }

    sealed partial class Session
    {
        internal bool tiles;
        readonly History history = new History();
        void Publish(Bitmap image, long start)
        {
            bool reset;
            var dirty = history.Compare(image, tiles, out reset);
            bool key;
            lock (gate)
            {
                samples++;
                if (dirty == null || reason != null) return;
                // Only the capture thread publishes. If a predecessor might
                // be dropped, send an independent frame even if the slot drains.
                key = reset || latest != null || !tiles ||
                    dirty.Count == ((image.Width + History.Edge - 1) / History.Edge) *
                                   ((image.Height + History.Edge - 1) / History.Edge);
            }
            var frame = new Frame { width = image.Width, height = image.Height, tick = start };
            if (tiles && !key)
            {
                var patches = new List<object>();
                foreach (var rect in dirty)
                {
                    using (var crop = image.Clone(rect, PixelFormat.Format24bppRgb))
                        patches.Add(new { x = rect.X, y = rect.Y, png = Encode(crop) });
                }
                frame.patches = patches;
            }
            else if (pixels) frame.png = Encode(image);
            if (!Bound()) { End("TARGET_LOST"); return; }
            lock (gate)
            {
                if (reason != null) return;
                if (latest != null) replaced++;
                frame.sequence = ++changes;
                latest = frame;
                Monitor.PulseAll(gate);
            }
        }
    }
}
