using System.IO;
﻿using System;
using System.Drawing;
using System.Threading.Tasks;
using System.Windows.Forms;

sealed class Dashboard : Form
{
    readonly NotifyIcon icon = new NotifyIcon();
    readonly Label health, result;
    readonly Button refresh, copy, jobs;
    readonly Color ink = Color.FromArgb(22, 45, 61);
    Label Line(string text, int y, int height, float size)
    {
        var x = new Label { Text = text, Location = new Point(28, y), Size = new Size(525, height),
            Font = new Font("Segoe UI", size), ForeColor = ink };
        Controls.Add(x);
        return x;
    }
    Button ActionButton(string text, int x, int width)
    {
        var b = new Button { Text = text, Location = new Point(x, 290), Size = new Size(width, 40),
            FlatStyle = FlatStyle.Flat, BackColor = Color.FromArgb(15, 102, 98), ForeColor = Color.White };
        b.FlatAppearance.BorderSize = 0;
        Controls.Add(b);
        return b;
    }
    public Dashboard()
    {
        Text = "Zenny Harness";
        Font = new Font("Segoe UI", 10);
        BackColor = Color.FromArgb(245, 248, 250);
        ClientSize = new Size(580, 359);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        Line("Zenny Harness", 20, 46, 22);
        Line("WINDOWS   /   0.3.0      " + Environment.ProcessorCount + " logical processors", 70, 26, 10);
        health = Line("Checking local agent...", 113, 84, 11);
        result = Line("Verified copy   /   Choose a source and destination.\nExisting files are preserved.", 207, 74, 10);
        copy = ActionButton("Copy file", 28, 121);
        refresh = ActionButton("Refresh", 161, 115);
        jobs = ActionButton("Receipts", 288, 116);
        jobs.Click += async delegate {
            jobs.Enabled = copy.Enabled = false;
            var data = await Task.Run(() => Zenny.Probe(true));
            if (IsDisposed) return;
            result.Text = data == null ? "Agent receipts unavailable" : Zenny.Json(data);
            jobs.Enabled = copy.Enabled = true;
        };
        var hide = ActionButton("Move to tray", 416, 136);
        copy.Click += delegate { Choose(); };
        refresh.Click += delegate { UpdateStatus(); };
        hide.Click += delegate { StartTray(); Hide(); };
        Shown += delegate { UpdateStatus(); };
        icon.Icon = SystemIcons.Application;
        icon.Text = Text;
        icon.DoubleClick += delegate { RestoreWindow(); };
        icon.ContextMenuStrip = new ContextMenuStrip();
        icon.ContextMenuStrip.Items.Add("Open", null, delegate { RestoreWindow(); });
        icon.ContextMenuStrip.Items.Add("Exit", null, delegate { Application.Exit(); });
        FormClosed += delegate { Application.ExitThread(); };
    }
    public void StartTray() { icon.Visible = true; }
    void RestoreWindow() { Show(); WindowState = FormWindowState.Normal; Activate(); }
    protected override void Dispose(bool disposing)
    {
        if (disposing && !IsDisposed) { icon.Visible = false; icon.Dispose(); }
        base.Dispose(disposing);
    }
    async void UpdateStatus()
    {
        refresh.Enabled = false;
        var a = await Task.Run(() => Zenny.Probe());
        if (IsDisposed) return;
        health.Text = "Native file copy   /   Available\n" + (a == null ? "Agent   /   Unverified" :
            "Parent pins   /   " + (true.Equals(a["parent_verified"]) ? a["pins"].ToString() : "Unverified")
            + "\nChild worker   /   " + a["worker"]);
        refresh.Enabled = true;
    }
    async void Choose()
    {
        using (var src = new OpenFileDialog())
        using (var dst = new SaveFileDialog { OverwritePrompt = false, Title = "Choose destination (existing files preserved)" })
        {
            if (src.ShowDialog(this) != DialogResult.OK) return;
            dst.FileName = Path.GetFileName(src.FileName);
            if (dst.ShowDialog(this) != DialogResult.OK) return;
            jobs.Enabled = copy.Enabled = false;
            result.Text = "Copying and verifying...";
            try
            {
                string source = src.FileName, target = dst.FileName;
                var receipt = await Task.Run(() => Zenny.Copy(source, target));
                if (!IsDisposed) result.Text = Zenny.Json(receipt);
            }
            catch (Exception e) { result.Text = e.Message; }
            finally { if (!IsDisposed) jobs.Enabled = copy.Enabled = true; }
        }
    }
}
