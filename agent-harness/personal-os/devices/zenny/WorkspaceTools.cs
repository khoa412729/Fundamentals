using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Microsoft.Win32;
using Map = System.Collections.Generic.Dictionary<string, object>;

partial class Workspace
{
    int activeTools;

    FrameworkElement ToolsPage()
    {
        var page = new StackPanel();
        var search = new TextBox { Margin = new Thickness(0,0,0,8) };
        var label = T("Find a tool", "Tìm công cụ");
        AutomationProperties.SetName(search, label);
        page.Children.Add(Txt(label,13,"Muted"));
        page.Children.Add(search);
        var list = new StackPanel();
        page.Children.Add(list);

        Action render = delegate {
            list.Children.Clear();
            var group = "";
            StackPanel rows = null;
            Action<string,string,string,string,string> item = (category,id,icon,title,description) => {
                if ((category+" "+title+" "+description+" "+id).IndexOf(search.Text.Trim(),
                    StringComparison.CurrentCultureIgnoreCase)<0) return;
                if (group!=category)
                {
                    var heading=Txt(category,15,"Ink",true);
                    heading.Margin=new Thickness(0,14,0,8);
                    list.Children.Add(heading);
                    rows=new StackPanel();
                    list.Children.Add(Card(rows,4));
                    group=category;
                }
                if (rows.Children.Count>0)
                    rows.Children.Add(new Border { Background=B("Line"), Height=1, Margin=new Thickness(48,0,10,0) });
                var line=new DockPanel();
                var mark=Glyph(icon,21);
                mark.Margin=new Thickness(0,0,16,0);
                mark.VerticalAlignment=VerticalAlignment.Center;
                line.Children.Add(mark);
                var arrow=Glyph("\uE8A7",14,"Muted");
                arrow.VerticalAlignment=VerticalAlignment.Center;
                DockPanel.SetDock(arrow,Dock.Right);
                line.Children.Add(arrow);
                var body=new StackPanel { Margin=new Thickness(0,0,12,0) };
                body.Children.Add(Txt(title,15,"Ink",true));
                body.Children.Add(Txt(description,13,"Muted"));
                line.Children.Add(body);
                var button=Btn(title,()=>LaunchTool(id));
                AutomationProperties.SetName(button,title);
                AutomationProperties.SetHelpText(button,description);
                button.HorizontalContentAlignment=HorizontalAlignment.Stretch;
                button.HorizontalAlignment=HorizontalAlignment.Stretch;
                button.Content=line;
                button.Height=Double.NaN;
                button.BorderThickness=new Thickness(0);
                button.Background=Brushes.Transparent;
                button.Padding=new Thickness(12,10,12,10);
                rows.Children.Add(button);
            };
            string files=T("Files & documents","Tệp và tài liệu");
            item(files,"report","\uE9F9",T("Export reports","Xuất báo cáo"),
                T("Create or inspect a PDF, Word and Excel bundle from text.","Tạo hoặc kiểm tra bộ PDF, Word và Excel từ văn bản."));
            item(files,"copy","\uE8C8",T("Copy file","Sao chép tệp"),
                T("Match both files by SHA-256. Keep existing files intact.","So sánh SHA-256 của hai tệp. Giữ nguyên tệp đã có."));
            item(files,"plan","\uE9D5",T("Copy plan","Kế hoạch sao chép"),
                T("Inspect destinations, run or resume a batch with two workers.","Kiểm tra đích, chạy hoặc tiếp tục sao chép với hai tiến trình song song."));
            item(files,"word","\uE8A5",T("Word document","Tài liệu Word"),
                T("Convert UTF-8 text to DOCX without Office.","Chuyển văn bản UTF-8 sang DOCX mà không cần Office."));
            item(files,"excel","\uE9F9",T("Excel workbook","Sổ làm việc Excel"),
                T("Turn tab-separated rows into an XLSX file without Office.","Chuyển bảng phân tách bằng tab sang XLSX mà không cần Office."));
            string apps=T("Creative & desktop","Sáng tạo và màn hình");
            item(apps,"art","\uE790","Art Studio",T("Paint with Krita or the dry simulator, or render a 3D model in Blender.",
                "Vẽ với Krita hoặc bộ mô phỏng màu khô, dựng hình 3D trong Blender."));
            item(apps,"window","\uE7B3",T("Window preview","Xem trước cửa sổ"),
                T("Capture just the selected app’s client area in memory.","Chỉ chụp vùng nội dung của ứng dụng đã chọn vào bộ nhớ."));
            string web=T("Browser & automation","Trình duyệt và tự động hóa");
            item(web,"browser","\uE774",T("Headless Edge","Edge không giao diện"),
                T("Inspect a web page or save it to PDF in a fresh profile.","Kiểm tra trang web hoặc lưu PDF bằng hồ sơ mới."));
            item(web,"batch","\uE8A9",T("Browser batch","Chuỗi thao tác web"),
                T("Start an existing Edge plan on a separate desktop.","Chạy kế hoạch Edge có sẵn trên màn hình nền riêng."));
            item(web,"receipts","\uE81C",T("Detached job recovery","Khôi phục tác vụ chạy nền"),
                T("Check an interrupted browser action against its saved witness.","Đối chiếu thao tác web bị gián đoạn với điều kiện đã lưu."));
            item(web,"guide","\uE943",T("Agent reference","Tài liệu cho tác tử"),
                T("Browse the embedded interaction guide, controls and app cards.","Xem hướng dẫn tương tác, điều khiển và thẻ ứng dụng tích hợp."));
            if (rows==null) list.Children.Add(Txt(T("No matching tools.","Không tìm thấy công cụ phù hợp."),14,"Muted"));
        };
        search.TextChanged+=delegate {render();};
        render();
        return new ScrollViewer { Content=page, VerticalScrollBarVisibility=ScrollBarVisibility.Auto };
    }

    void LaunchTool(string id)
    {
        try
        {
            switch (id)
            {
                case "plan": PlanTool(); break;
                case "report": case "batch": BundleTool(id=="batch"); break;
                case "receipts": Legacy(new Dashboard.DetachedDialog()); break;
                case "art": StudioTool(); break;
                case "browser": WebTool(); break;
                case "window": ObserveTool(); break;
                case "guide": GuideTool(); break;
                case "copy": case "word": case "excel": FileTool(id); break;
                default: Go("tools"); break;
            }
        }
        catch(Exception ex) { Notify(ex.Message); }
    }

    // A modeless view per operation keeps the workspace available while
    // a foreground tool is working. Detached workers outlive this view.
    sealed class ToolView
    {
        internal readonly Window View;
        internal readonly StackPanel Fields=new StackPanel(), Body=new StackPanel();
        internal readonly WrapPanel Actions=new WrapPanel();
        internal readonly TextBlock Status;
        internal readonly TextBox Receipt;
        internal bool Busy;
        internal ToolView(Workspace app,string title,string hint)
        {
            View=new Window { Owner=app, Title=title+"  ·  Zenny Harness", WindowStartupLocation=WindowStartupLocation.CenterOwner,
                Icon=app.Icon, FontFamily=app.FontFamily, FontSize=14, UseLayoutRounding=true,
                Width=640,Height=570,MinWidth=360,MinHeight=280, ShowInTaskbar=true };
            View.Height=Math.Min(View.Height,SystemParameters.WorkArea.Height);
            View.SetResourceReference(Window.BackgroundProperty,"Canvas");
            View.SetResourceReference(Window.ForegroundProperty,"Ink");
            View.Closing+=delegate(object sender,System.ComponentModel.CancelEventArgs e) {
                if (Busy) {
                    e.Cancel=true;
                    Status.Text=app.T("Still working. Minimize this window to continue in the background.",
                        "Đang xử lý. Thu nhỏ cửa sổ này để tiếp tục chạy nền.");
                }
            };
            Body.Margin=new Thickness(24);
            Body.Children.Add(app.Txt(title,22,"Ink",true));
            var detail=app.Txt(hint,14,"Muted");
            detail.Margin=new Thickness(0,5,0,18);
            Body.Children.Add(detail);
            Body.Children.Add(app.Card(Fields,14));
            Actions.Margin=new Thickness(0,12,0,6);
            Body.Children.Add(Actions);
            Status=app.Txt("",14,"Muted",true);
            Status.Margin=new Thickness(0,4,0,8);
            Body.Children.Add(Status);
            Receipt=new TextBox { IsReadOnly=true, TextWrapping=TextWrapping.Wrap, MaxHeight=180,
                VerticalScrollBarVisibility=ScrollBarVisibility.Auto, Visibility=Visibility.Collapsed };
            AutomationProperties.SetName(Receipt,app.T("Receipt","Biên nhận"));
            Body.Children.Add(Receipt);
            View.Content=new ScrollViewer {Content=Body, VerticalScrollBarVisibility=ScrollBarVisibility.Auto};
        }
    }

    Button ToolButton(Panel panel,string text,Action click,bool primary=false)
    {
        var b=Btn(text,delegate {
            try { click(); }
            catch (Exception ex) { Notify(ex.Message); }
        },primary);
        b.Margin=new Thickness(0,0,8,6);
        panel.Children.Add(b);
        return b;
    }

    ComboBox ToolChoice(ToolView v,string label,params string[] choices)
    {
        v.Fields.Children.Add(Txt(label,13,"Muted"));
        var box=new ComboBox { Margin=new Thickness(0,4,0,8) };
        AutomationProperties.SetName(box,label);
        foreach(string option in choices) box.Items.Add(option);
        if (choices.Length!=0) box.SelectedIndex=0;
        v.Fields.Children.Add(box);
        return box;
    }

    TextBlock ToolPath(ToolView v,string caption,string filter,Action reset=null)
    {
        var line=new DockPanel {Margin=new Thickness(0,3,0,4)};
        var value=Txt("",13,"Muted");
        value.VerticalAlignment=VerticalAlignment.Center;
        ToolButton(line,caption,delegate {
            string path;
            if (filter==null)
            {
                using (var picker=new System.Windows.Forms.FolderBrowserDialog {Description=caption})
                {
                    if (picker.ShowDialog(new OwnerHandle {Handle=new System.Windows.Interop.WindowInteropHelper(v.View).Handle})!=System.Windows.Forms.DialogResult.OK) return;
                    path=picker.SelectedPath;
                }
            }
            else
            {
                var picker=new OpenFileDialog {Title=caption,Filter=filter,RestoreDirectory=true};
                if (picker.ShowDialog(v.View)!=true) return;
                path=picker.FileName;
            }
            value.Text=path;
            v.Status.Text="";
            v.Receipt.Visibility=Visibility.Collapsed;
            if (reset!=null) reset();
        });
        line.Children.Add(value);
        v.Fields.Children.Add(line);
        return value;
    }

    static Map ToolData(string json)
    {
        return new JavaScriptSerializer { MaxJsonLength=int.MaxValue }.Deserialize<Map>(json);
    }
    static Map ToolRow(object data) { return data as Map ?? ToolData(Zenny.Json(data)); }

    async Task<Map> Perform(ToolView v,string name,string env,Func<Map> run,string target=null,Button stop=null)
    {
        if (v.Busy) return null;
        var job=BeginJob(name,env);
        ++activeTools;
        v.Busy=true;
        v.Fields.IsEnabled=false;
        foreach (UIElement button in v.Actions.Children) button.IsEnabled=false;
        v.Status.SetResourceReference(TextBlock.ForegroundProperty,"Muted");
        v.Status.Text=T("Working…","Đang xử lý…");
        v.Receipt.Visibility=Visibility.Collapsed;
        Map row;
        try { row=await Task.Run(run); if(row==null || !row.ContainsKey("status")) throw new InvalidDataException(); }
        catch(Exception e) { row=new Map {{"status","UNVERIFIED"},{"error",e.Message}}; }
        finally
        {
            --activeTools;
            v.Busy=false;
            v.Fields.IsEnabled=true;
            foreach (UIElement button in v.Actions.Children) button.IsEnabled=button!=stop;
        }
        string state=Convert.ToString(row["status"]);
        bool ok=state=="VERIFIED";
        string message=ok ? T("Verified","Đã xác minh") : state=="STARTED" ?
            T("Submitted. Check Jobs for progress.","Đã gửi. Theo dõi trong Tiến trình.") :
            state=="STOPPED" ? T("Stopped","Đã dừng") :
            state=="OBSERVED" ? T("Inspected","Đã kiểm tra") :
            T("Review the result before trying again.","Kiểm tra kết quả trước khi thử lại.")+"  ·  "+state;
        if (row.ContainsKey("summary")) message+="  ·  "+row["summary"];
        if (row.ContainsKey("error")) message+="  ·  "+row["error"];
        if (ok && target!=null) message+="\n"+target;
        v.Status.SetResourceReference(TextBlock.ForegroundProperty,ok?"Good":state=="STARTED" || state=="OBSERVED"?"Accent":"Warn");
        v.Status.Text=message;
        v.Receipt.Text=Zenny.Json(row);
        v.Receipt.Visibility=Visibility.Visible;
        EndJob(job,state,v.Receipt.Text,ok && target!=null ? new[]{target}:new string[0]);
        return row;
    }

    void FileTool(string id)
    {
        bool copy=id=="copy";
        string ext=id=="excel"?".xlsx":".docx";
        var title=copy ? T("Copy file","Sao chép tệp") : T("Create ","Tạo ")+ext.Substring(1).ToUpperInvariant();
        var v=new ToolView(this,title,copy ? T("Choose a file or drop one here. A matching destination is reused. Different files are never overwritten.",
            "Chọn hoặc thả tệp vào đây. Tệp đích giống hệt sẽ được giữ lại. Không ghi đè tệp khác.") :
            T("Select a UTF-8 text or tab-separated file and a new destination.","Chọn tệp UTF-8 dạng văn bản hoặc phân tách bằng tab và một đích mới."));
        var source=ToolPath(v,T("Choose file","Chọn tệp"),copy?"*.*|*.*":"UTF-8|*.txt;*.tsv");
        if(copy)
        {
            v.View.AllowDrop=true;
            v.View.Drop+=delegate(object sender,DragEventArgs e){
                var files=e.Data.GetData(DataFormats.FileDrop) as string[];
                if (!v.Busy && files!=null && files.Length==1 && File.Exists(files[0]))
                {
                    source.Text=files[0];
                    v.Status.Text="";
                    v.Receipt.Visibility=Visibility.Collapsed;
                }
            };
        }
        ToolButton(v.Actions,T("Choose destination…","Chọn đích…"),async delegate {
            string src=source.Text;
            if (src=="") { v.Status.Text=T("Choose a source file first.","Chọn tệp nguồn trước."); return; }
            var picker=new SaveFileDialog {FileName=copy?Path.GetFileName(src):Path.ChangeExtension(Path.GetFileName(src),ext),
                Filter=copy?"*.*|*.*":ext+"|*"+ext,OverwritePrompt=false,RestoreDirectory=true};
            if (picker.ShowDialog(v.View)!=true) return;
            string dest=picker.FileName;
            if(!copy && !ext.Equals(Path.GetExtension(dest),StringComparison.OrdinalIgnoreCase))
            { v.Status.Text=T("Expected extension ","Phần mở rộng yêu cầu ")+ext; return; }
            await Perform(v,title,"Windows",delegate {
                var row=ToolRow(copy ? Zenny.Copy(src,dest) : Office.Document(src,dest,false));
                if(copy) { row["result"]=row["status"]; row["status"]="VERIFIED"; }
                return row;
            },dest);
        },true);
        v.View.Show();
    }

    void PlanTool()
    {
        var title=T("Copy plan","Kế hoạch sao chép");
        var v=new ToolView(this,title,T("Inspect destinations before running. Stop skips pending items. Active copies can finish.",
            "Kiểm tra đích trước khi chạy. Khi dừng, các tệp đang sao chép sẽ được xử lý xong."));
        string hash=null;
        Button launch=null;
        var path=ToolPath(v,T("Choose plan","Chọn kế hoạch"),"JSON|*.json",delegate { hash=null; launch.IsEnabled=false; });
        Button stop=null;
        Action<bool> execute=async inspect=>{
            string file=path.Text;
            if(file=="") { v.Status.Text=T("Choose a plan first.","Chọn kế hoạch trước."); return; }
            string pin=hash;
            hash=null;
            var result=await Perform(v,inspect?T("Inspect plan","Kiểm tra kế hoạch"):title,"Windows",delegate {
                using(var input=File.OpenRead(file))
                {
                    string digest=Zenny.Hash(input);
                    if(!inspect)
                    {
                        if(pin!=digest) throw new IOException(T("Plan changed. Inspect again.","Kế hoạch đã đổi. Kiểm tra lại."));
                        string marker=file+".stop";
                        if(File.Exists(marker))
                        {
                            if(new FileInfo(marker).Length>128 || File.ReadAllText(marker)!=PlanStop)
                                throw new IOException(T("Review the external .stop file.","Kiểm tra tệp .stop bên ngoài."));
                            File.Delete(marker);
                        }
                    }
                    var start=new ProcessStartInfo(typeof(Zenny).Assembly.Location,
                        (inspect?"inspect-plan":"copy-plan")+" \""+file+"\" 2") {
                        UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true, StandardOutputEncoding=Encoding.UTF8 };
                    WorkerEnvironment.Apply(start);
                    using(var p=Process.Start(start))
                    {
                        // A new stop cannot race the removal of the previous marker.
                        if(!inspect) Dispatcher.Invoke(new Action(delegate { stop.IsEnabled=true; }));
                        var row=ToolData(p.StandardOutput.ReadToEnd());
                        p.WaitForExit();
                        var entries=row["results"] as System.Collections.IList;
                        int count=(int)row["verified"];
                        row["summary"]=count+" / "+entries.Count+T(" verified"," đã xác minh");
                        row["status"]=count==entries.Count?"VERIFIED":inspect?"OBSERVED":
                            entries.Cast<Map>().Any(r=>"STOPPED".Equals(r["status"]))?"STOPPED":"UNVERIFIED";
                        row["digest"]=digest;
                        return row;
                    }
                }
            },null,inspect?null:stop);
            if(result!=null && result.ContainsKey("digest")) hash=(string)result["digest"];
            launch.IsEnabled=hash!=null;
            stop.IsEnabled=false;
        };
        ToolButton(v.Actions,T("Inspect","Kiểm tra"),()=>execute(true));
        launch=ToolButton(v.Actions,T("Run / Resume","Chạy / Tiếp tục"),()=>execute(false),true);
        stop=ToolButton(v.Actions,T("Stop","Dừng"),delegate {
            using(var stream=new FileStream(path.Text+".stop",FileMode.CreateNew,FileAccess.Write))
            using(var writer=new StreamWriter(stream)) writer.Write(PlanStop);
            stop.IsEnabled=false;
            v.Status.Text=T("Stop requested.","Đã yêu cầu dừng.");
        });
        launch.IsEnabled=stop.IsEnabled=false;
        v.View.Show();
    }
    const string PlanStop="Zenny Harness dashboard stop";

    void BundleTool(bool batch)
    {
        var title=batch ? T("Browser batch","Chuỗi thao tác web") : T("Export reports","Xuất báo cáo");
        var v=new ToolView(this,title,batch ?
            T("Choose a trusted Edge plan and a dedicated local folder. Steps may submit data. Check any previous effects before running.",
              "Chọn kế hoạch Edge tin cậy và thư mục cục bộ riêng. Các bước có thể gửi dữ liệu. Kiểm tra kết quả lần trước trước khi chạy.") :
            T("Choose a UTF-8 source and a dedicated local folder. For recovery, inspect the original source, folder and format together.",
              "Chọn tệp UTF-8 và thư mục cục bộ riêng. Để khôi phục, kiểm tra cùng tệp nguồn, thư mục và định dạng ban đầu."));
        var source=ToolPath(v,batch?T("Choose plan","Chọn kế hoạch"):T("Choose source","Chọn nguồn"),batch?"JSON|*.json":"UTF-8|*.txt;*.tsv");
        var destination=ToolPath(v,T("Job folder","Thư mục tác vụ"),null);
        var format=batch ? null : ToolChoice(v,T("Format","Định dạng"),"PDF","PDF + Word","PDF + Word + Excel",
            T("PDF on a separate desktop","PDF trên màn hình nền riêng"));
        v.Fields.Children.Add(Txt(T("Background work continues after closing. A separate desktop still shares this user session.",
            "Tác vụ nền tiếp tục sau khi đóng. Màn hình nền riêng vẫn dùng chung phiên người dùng."),13,"Muted"));
        Action<bool> execute=async inspect=>{
            string file=source.Text,dir=destination.Text;
            if(file=="" || dir=="" || dir==Path.GetPathRoot(dir))
            { v.Status.Text=T("Select a source and a dedicated subfolder.","Chọn nguồn và một thư mục con riêng."); return; }
            bool separate=batch || format.SelectedIndex==3;
            string mode=batch ? "browser" : new[]{"pdf","both","office","pdf"}[format.SelectedIndex];
            var row=await Perform(v,inspect?T("Inspect report","Kiểm tra báo cáo"):title,
                inspect?"Windows":separate?T("Separate desktop","Màn hình nền riêng"):T("Background","Chạy nền"),delegate {
                using(var input=File.OpenRead(file))
                {
                    string pin=Zenny.Hash(input);
                    var result=inspect ? Bundle.Run(file,dir,pin,mode,true) : ToolRow(Bundle.Start(file,dir,pin,mode,separate));
                    result["sha256"]=pin;
                    return result;
                }
            });
            if(row!=null && (row.ContainsKey("job") || inspect)) TrackFolder(dir);
        };
        ToolButton(v.Actions,batch?T("Start batch","Chạy chuỗi"):T("Run / Resume","Chạy / Tiếp tục"),()=>execute(false),true);
        if(!batch) ToolButton(v.Actions,T("Inspect","Kiểm tra"),()=>execute(true));
        ToolButton(v.Actions,T("View jobs","Xem tiến trình"),delegate {Go("jobs"); v.View.Close(); Activate();});
        if(!batch) ToolButton(v.Actions,T("Legacy recovery","Khôi phục báo cáo cũ"),()=>Legacy(new Dashboard.ReportDialog()));
        v.View.Show();
    }

    void WebTool()
    {
        string title=T("Headless Edge","Edge không giao diện");
        var v=new ToolView(this,title,T("Inspect control metadata or print one page. Each request starts a fresh profile without your sign-in.",
            "Kiểm tra thông tin điều khiển hoặc in một trang. Mỗi yêu cầu dùng hồ sơ mới chưa đăng nhập."));
        var url=new TextBox { Margin=new Thickness(0,4,0,8) };
        AutomationProperties.SetName(url,"URL");
        v.Fields.Children.Add(Txt("URL  ·  https://",13,"Muted"));
        v.Fields.Children.Add(url);
        Action<bool> open=async pdf=>{
            Uri address;
            if(!Uri.TryCreate(url.Text.Trim(),UriKind.Absolute,out address) ||
                (address.Scheme!="https" && address.Scheme!="http"))
            { v.Status.Text=T("Enter an HTTP or HTTPS URL.","Nhập URL HTTP hoặc HTTPS."); return; }
            string dest=null;
            if(pdf)
            {
                var picker=new SaveFileDialog{Filter="PDF|*.pdf",FileName="page.pdf",OverwritePrompt=false,RestoreDirectory=true};
                if(picker.ShowDialog(v.View)!=true) return;
                dest=picker.FileName;
                if(File.Exists(dest)) { v.Status.Text=T("Choose a new file.","Chọn một tệp mới."); return; }
            }
            await Perform(v,pdf?"Edge PDF":title,title,delegate {
                using(var child=Browser.Start())
                {
                    if(child==null) throw new FileNotFoundException("Node.js");
                    var steps=new object[]{new {op="open",url=address.AbsoluteUri},
                        pdf?(object)new {op="pdf",target=dest}:new {op="snapshot"}};
                    byte[] bytes=Encoding.UTF8.GetBytes(Zenny.Json(steps)+"\n");
                    var pipe=child.StandardInput.BaseStream;
                    pipe.Write(bytes,0,bytes.Length);
                    pipe.Flush();
                    string line=child.StandardOutput.ReadLine();
                    child.StandardInput.Close();
                    child.WaitForExit();
                    if(line==null || child.ExitCode!=0) throw new IOException(T("Check Edge and Node.js.","Kiểm tra Edge và Node.js."));
                    var row=ToolData(line);
                    if(!pdf && "VERIFIED".Equals(row["status"]))
                    {
                        var snapshot=(Map)((System.Collections.IList)row["results"])[1];
                        row["summary"]=((System.Collections.IList)snapshot["controls"]).Count+
                            ((bool)snapshot["truncated"]?"+":"")+T(" controls"," điều khiển");
                    }
                    return row;
                }
            },dest);
        };
        ToolButton(v.Actions,T("Inspect page","Kiểm tra trang"),()=>open(false),true);
        ToolButton(v.Actions,T("Save PDF…","Lưu PDF…"),()=>open(true));
        v.View.Show();
        url.Focus();
    }

    static BitmapImage ToolImage(Stream data)
    {
        var bitmap=new BitmapImage();
        bitmap.BeginInit();
        bitmap.CacheOption=BitmapCacheOption.OnLoad;
        bitmap.StreamSource=data;
        bitmap.EndInit();
        bitmap.Freeze();
        return bitmap;
    }

    void ObserveTool()
    {
        var title=T("Window preview","Xem trước cửa sổ");
        var v=new ToolView(this,title,T("Select an open window. Minimized or GPU-rendered windows may return a blank frame.",
            "Chọn cửa sổ đang mở. Cửa sổ thu nhỏ hoặc kết xuất bằng GPU có thể trả về ảnh trống."));
        var selector=ToolChoice(v,T("Application","Ứng dụng"));
        var preview=new Image {MaxHeight=400, Stretch=Stretch.Uniform};
        v.Body.Children.Add(preview);
        selector.SelectionChanged+=delegate { preview.Source=null; v.Receipt.Visibility=Visibility.Collapsed; v.Status.Text=""; };
        Action reload=delegate {
            selector.Items.Clear();
            int self;
            using(var proc=Process.GetCurrentProcess()) self=proc.Id;
            foreach(var p in Process.GetProcesses())
            using(p)
            {
                try
                {
                    if(p.MainWindowHandle==IntPtr.Zero || p.Id==self) continue;
                    selector.Items.Add(new ComboBoxItem { Content=p.ProcessName+" · "+p.MainWindowTitle,
                        Tag=Tuple.Create(p.MainWindowHandle.ToInt64(),(uint)p.Id,p.StartTime) });
                }
                catch(System.ComponentModel.Win32Exception) { }
                catch(InvalidOperationException) { }
            }
        };
        Action<bool> observe=async frame=>{
            var item=selector.SelectedItem as ComboBoxItem;
            if(item==null) { v.Status.Text=T("Select a window.","Chọn một cửa sổ."); return; }
            var target=(Tuple<long,uint,DateTime>)item.Tag;
            BitmapImage image=null;
            preview.Source=null;
            await Perform(v,frame?title:"UI Automation","Windows",delegate {
                using(var p=Process.GetProcessById((int)target.Item2))
                    if(p.StartTime!=target.Item3 || p.MainWindowHandle.ToInt64()!=target.Item1) throw new IOException("TARGET_LOST");
                if(!frame) return ToolRow(Feedback.Bind(target.Item1,target.Item2).Execute("controls"));
                var result=ToolRow(Realtime.Observe(target.Item1,target.Item2,null,0,0));
                var contents=(System.Collections.IList)result["content"];
                var meta=ToolData((string)((Map)contents[0])["text"]);
                if(contents.Count>1)
                {
                    using(var data=new MemoryStream(Convert.FromBase64String((string)((Map)contents[1])["data"])))
                        image=ToolImage(data);
                    meta["status"]="OBSERVED";
                    meta["summary"]=meta["width"]+" × "+meta["height"];
                }
                return meta;
            });
            preview.Source=image;
        };
        ToolButton(v.Actions,T("Capture","Chụp"),()=>observe(true),true);
        ToolButton(v.Actions,T("Read controls","Đọc điều khiển"),()=>observe(false));
        ToolButton(v.Actions,T("Refresh list","Tải lại danh sách"),reload);
        reload();
        v.View.Show();
    }

    void GuideTool()
    {
        var v=new ToolView(this,T("Agent reference","Tài liệu cho tác tử"),
            T("English reference included with this build.","Tài liệu tiếng Anh đi kèm bản dựng này."));
        var choice=ToolChoice(v,T("Document","Tài liệu"),"interaction-guide.md","interaction.md","app-cards.md");
        v.Receipt.MaxHeight=600;
        v.Receipt.Visibility=Visibility.Visible;
        Action show=delegate {
            using(var input=typeof(Zenny).Assembly.GetManifestResourceStream((string)choice.SelectedItem))
            using(var reader=new StreamReader(input)) v.Receipt.Text=reader.ReadToEnd();
            v.Receipt.ScrollToHome();
        };
        choice.SelectionChanged+=delegate { show(); };
        show();
        v.View.Show();
    }
}
