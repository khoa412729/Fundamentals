using System;
using System.Drawing;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using Map = System.Collections.Generic.Dictionary<string,object>;

sealed class ArtDialog : ViewportForm
{
    readonly ComboBox backend = new ComboBox { DropDownStyle=ComboBoxStyle.DropDownList };
    readonly Label title = new Label(), detail = new Label();
    readonly PictureBox view = new PictureBox { SizeMode=PictureBoxSizeMode.Zoom, BackColor=Color.FromArgb(19,30,44) };
    readonly Button choose = new Button {Text="Open plan..."}, run = new Button {Text="Run",Enabled=false};
    readonly Timer timer = new Timer {Interval=1100};
    string id, last;

    internal ArtDialog()
    {
        Dashboard.StartLayout(this);
        Text="Zenny Harness  /  Art Studio";
        Font=new Font("Segoe UI",10);
        ClientSize=new Size(820,626);
        MinimumSize=Size;
        backend.Items.AddRange(new[]{"KRITA_NATIVE","BLENDER_NATIVE","PHYSICAL_PAINT","GODOT_PROJECT","MS_PAINT_NATIVE"});
        backend.SelectedIndex=0;
        backend.SetBounds(16,16,218,34);
        choose.SetBounds(242,14,124,36);
        run.SetBounds(374,14,72,36);
        title.SetBounds(16,60,788,48);
        view.SetBounds(16,110,788,366);
        detail.SetBounds(16,488,788,124);
        Controls.AddRange(new Control[]{backend,choose,run,title,view,detail});
        int x=454;
        foreach (var op in new[]{"pause","resume","cancel","export"})
        {
            string action=op;
            var button=new Button { Text=action=="export" ? "Verify" : char.ToUpper(action[0])+action.Substring(1) };
            button.SetBounds(x,14,82,36);
            x+=88;
            Controls.Add(button);
            button.Click+=delegate {
                try { detail.Text=Zenny.Json(Art.Command(action,id)); }
                catch(Exception e) { detail.Text=e.GetType().Name+"  •  Check job state before continuing."; }
            };
        }
        backend.SelectedIndexChanged+=delegate {run.Enabled=false;};
        Shown+=async delegate {
            string engines=await Task.Run(()=>Zenny.Json(Art.Capabilities()));
            if (!IsDisposed && id==null) title.Text=engines;
        };
        choose.Click+=delegate {
            using(var picker=new OpenFileDialog {Filter="Studio plan|*.json",RestoreDirectory=true})
            {
                if (picker.ShowDialog(this)!=DialogResult.OK) return;
                try
                {
                    string hash;
                    using(var stream=File.OpenRead(picker.FileName)) hash=Zenny.Hash(stream);
                    var next=Art.Plan(picker.FileName,hash);
                    var intent=new JavaScriptSerializer().Deserialize<Map>(File.ReadAllText(Path.Combine(Art.Folder(next),"intent.json")));
                    if ((string)intent["backend"]!=(string)backend.SelectedItem) throw new InvalidDataException();
                    id=next;
                    title.Text=backend.Text+"   /   "+id+Environment.NewLine+Art.Folder(id);
                    run.Enabled=true;
                    detail.Text="Ready. Run creates a fresh document.";
                    ShowImage(null);
                }
                catch(Exception e) { run.Enabled=false; detail.Text=e.GetType().Name+"  •  Check plan and selected engine."; }
            }
        };
        timer.Tick+=delegate { RefreshJob(); };
        run.Click+=async delegate {
            run.Enabled=choose.Enabled=backend.Enabled=false;
            timer.Start();
            string result;
            try { result=Zenny.Json((await Task.Run(()=>Art.Run(id)))["resources"]); }
            catch(Exception e) { result=e.GetType().Name+"  •  Inspect artifacts before any new run."; }
            if (IsDisposed) return;
            timer.Stop();
            RefreshJob();
            detail.Text+=Environment.NewLine+result;
            choose.Enabled=backend.Enabled=true;
        };
        FormClosed+=delegate { timer.Dispose(); ShowImage(null); };
        ResumeLayout(true);
    }

    void ShowImage(string path)
    {
        if (path==last) return;
        var old=view.Image;
        if (path==null) view.Image=null;
        else using(var image=Image.FromFile(path)) view.Image=new Bitmap(image);
        last=path;
        if (old!=null) old.Dispose();
    }

    void RefreshJob()
    {
        try
        {
            var row=Art.Command("status",id) as Map;
            if (row==null) { detail.Text="Starting worker..."; return; }
            string info="";
            foreach(string k in new[]{"status","method","document","strokes","total","checkpoint","frame","elapsedMs","error"})
                if(row.ContainsKey(k)) info+=k+" "+row[k]+"    ";
            detail.Text=info;
            string file=(string)row["status"]=="EXPORTED" ? "final.png" : row.ContainsKey("preview") ? (string)row["preview"] : "";
            if(System.Text.RegularExpressions.Regex.IsMatch(file,@"\A(step-[0-9]{4,}|final|side|front|rear)\.png\z"))
                ShowImage(Path.Combine(Art.Folder(id),file));
        }
        catch(Exception e) { detail.Text="Inspect job  /  "+e.GetType().Name; }
    }
}
