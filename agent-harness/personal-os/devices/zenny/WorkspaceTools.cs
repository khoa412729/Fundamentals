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

    string toolQuery="";
    sealed class ToolEntry
    {
        internal readonly string Id, Icon, Title, Description, Category, Keywords;
        internal ToolEntry(string category,string id,string icon,string title,string description,string aliases)
        {
            Category=category; Id=id; Icon=icon; Title=title; Description=description;
            Keywords=String.Join(" ",category,title,description,id,aliases);
        }
    }

    IEnumerable<ToolEntry> ToolCatalog()
    {
        string files=T("Files & documents","Tệp và tài liệu");
        yield return new ToolEntry(files,"report","\uE9F9",T("Export reports","Xuất báo cáo"),
            T("Create or inspect a PDF, Word and Excel bundle from text.","Tạo hoặc kiểm tra bộ PDF, Word và Excel từ văn bản."), "pdf docx xlsx report export bao cao");
        yield return new ToolEntry(files,"copy","\uE8C8",T("Copy file","Sao chép tệp"),
            T("Match both files by SHA-256. Keep existing files intact.","So sánh SHA-256 của hai tệp. Giữ nguyên tệp đã có."), "file sao chep tep");
        yield return new ToolEntry(files,"plan","\uE9D5",T("Copy plan","Kế hoạch sao chép"),
            T("Inspect destinations, run or resume a batch with two workers.","Kiểm tra đích, chạy hoặc tiếp tục sao chép với hai tiến trình song song."), "manifest ke hoach");
        yield return new ToolEntry(files,"word","\uE8A5",T("Word document","Tài liệu Word"),
            T("Convert UTF-8 text to DOCX without Office.","Chuyển văn bản UTF-8 sang DOCX mà không cần Office."), "docx tai lieu");
        yield return new ToolEntry(files,"excel","\uE9F9",T("Excel workbook","Sổ làm việc Excel"),
            T("Turn tab-separated rows into an XLSX file without Office.","Chuyển bảng phân tách bằng tab sang XLSX mà không cần Office."), "xlsx tsv spreadsheet so lam viec");
        string apps=T("Creative & desktop","Sáng tạo và màn hình");
        yield return new ToolEntry(apps,"material","\uE91B","Material Maker",T("Export .ptex textures for Godot or Blender.",
            "Xuất texture từ tệp .ptex cho Godot hoặc Blender."),"texture material ptex vat lieu godot blender");
        yield return new ToolEntry(apps,"art","\uE790","Art Studio",T("Paint, render, inspect value groups or create a Godot project.",
            "Vẽ, kết xuất, xem mảng sáng tối hoặc tạo dự án Godot."), "Krita Blender 3D ve OpenCV Godot game art");
        yield return new ToolEntry(apps,"window","\uE7B3",T("Window preview","Xem trước cửa sổ"),
            T("Capture just the selected app’s client area in memory.","Chỉ chụp vùng nội dung của ứng dụng đã chọn vào bộ nhớ."), "UIA screenshot chup cua so");
        string web=T("Browser & automation","Trình duyệt và tự động hóa");
        yield return new ToolEntry(web,"browser","\uE774",T("Headless Edge","Edge không giao diện"),
            T("Inspect a web page or save it to PDF in a fresh profile.","Kiểm tra trang web hoặc lưu PDF bằng hồ sơ mới."), "web URL Edge trinh duyet");
        yield return new ToolEntry(web,"batch","\uE8A9",T("Browser batch","Chuỗi thao tác web"),
            T("Start an existing Edge plan on a separate desktop.","Chạy kế hoạch Edge có sẵn trên màn hình nền riêng."), "Edge automation tu dong hoa");
        yield return new ToolEntry(web,"receipts","\uE81C",T("Detached job recovery","Khôi phục tác vụ chạy nền"),
            T("Check an interrupted browser action against its saved witness.","Đối chiếu thao tác web bị gián đoạn với điều kiện đã lưu."), "recovery bien nhan");
        yield return new ToolEntry(web,"guide","\uE943",T("Agent reference","Tài liệu cho tác tử"),
            T("Browse the embedded interaction guide, controls and app cards.","Xem hướng dẫn tương tác, điều khiển và thẻ ứng dụng tích hợp."), "agent reference huong dan");
    }

    FrameworkElement ToolsPage()
    {
        var page = new StackPanel();
        var search = new TextBox { Text=toolQuery, Margin = new Thickness(0,0,0,8) };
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
            toolQuery=search.Text;
            foreach(var tool in ToolCatalog())
            {
                if (!Matches(tool.Keywords,toolQuery.Trim())) continue;
                string category=tool.Category, id=tool.Id, icon=tool.Icon, title=tool.Title, description=tool.Description;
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
            }
            if (rows==null) list.Children.Add(Txt(T("No matching tools.","Không tìm thấy công cụ phù hợp."),14,"Muted"));
        };
        search.TextChanged+=delegate {render();};
        search.KeyDown+=(sender,e)=>{
            if(e.Key==System.Windows.Input.Key.Escape) {search.Clear();e.Handled=true;}
        };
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
                case "material": MaterialTool(); break;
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
        internal Expander Details;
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

        internal void Validation(Control field,string message)
        {
            Status.Text=message;
            Status.SetResourceReference(TextBlock.ForegroundProperty,"Warn");
            Receipt.Visibility=Visibility.Collapsed;
            AutomationProperties.SetHelpText(field,message);
            field.Focus();
            field.BringIntoView();
        }

        // Keep the technical response copyable without expanding it on each run.
        internal void ShowReceipt(string label,string text)
        {
            if (Details==null)
            {
                int index=Body.Children.IndexOf(Receipt);
                Body.Children.Remove(Receipt);
                Details=new Expander { Header=label, Content=Receipt };
                Details.SetResourceReference(Control.ForegroundProperty,"Ink");
                Details.SetBinding(UIElement.VisibilityProperty,
                    new System.Windows.Data.Binding("Visibility") {Source=Receipt});
                Body.Children.Insert(index,Details);
            }
            Details.IsExpanded=false;
            Receipt.Text=text;
            Receipt.Visibility=Visibility.Visible;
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
        var choose=ToolButton(line,caption,delegate {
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
        value.Tag=choose;
        line.Children.Add(value);
        v.Fields.Children.Add(line);
        return value;
    }

    static Map ToolData(string json)
    {
        return new JavaScriptSerializer { MaxJsonLength=int.MaxValue }.Deserialize<Map>(json);
    }
    static Map ToolRow(object data) { return data as Map ?? ToolData(Zenny.Json(data)); }

    async Task<Map> Perform(ToolView v,string name,string env,Func<Map> run,string target=null,Button stop=null,
        string detachedDir=null)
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
            T("Check the result and details before trying again.","Kiểm tra kết quả và chi tiết trước khi thử lại.");
        if (row.ContainsKey("summary")) message+="  ·  "+row["summary"];
        if (row.ContainsKey("error") && detachedDir==null) message+="  ·  "+row["error"];
        if (ok && target!=null) message+="\n"+target;
        v.Status.SetResourceReference(TextBlock.ForegroundProperty,ok?"Good":state=="STARTED" || state=="OBSERVED"?"Accent":"Warn");
        v.Status.Text=message;
        v.ShowReceipt(T("Technical details","Chi tiết kỹ thuật"),Zenny.Json(row));
        if (detachedDir!=null) BindSubmission(job,detachedDir,row);
        if (name=="Material Maker" && row.ContainsKey("job")) job.Id=(string)row["job"];
        EndJob(job,state,v.Receipt.Text,ok && target!=null ? new[]{target}:new string[0]);
        return row;
    }

    void MaterialTool()
    {
        var v=new ToolView(this,"Material Maker 1.8",T(
            "Choose a trusted local .ptex file. Each export creates a new folder.",
            "Chọn tệp .ptex cục bộ tin cậy. Mỗi lần xuất sẽ tạo một thư mục mới."));
        v.View.Height=Math.Min(670,SystemParameters.WorkArea.Height);
        string output=null;
        Action reset=null;
        var source=ToolPath(v,T("Choose material","Chọn vật liệu"),"Material Maker|*.ptex",delegate { reset(); });
        var format=ToolChoice(v,T("Target","Định dạng"),"Godot 4 Standard","Blender");
        var size=ToolChoice(v,T("Texture size (px)","Kích thước texture (px)"),"1024","2048","4096","512","256","8192");
        size.IsEditable=true;
        var driver=ToolChoice(v,T("Driver","Trình điều khiển"),"Vulkan","D3D12");
        Button open=null;
        reset=delegate { output=null; open.IsEnabled=false; v.Status.Text=""; v.Receipt.Visibility=Visibility.Collapsed; };
        ToolButton(v.Actions,T("Export textures","Xuất texture"),async delegate {
            if(v.Busy) return;
            reset();
            string path=source.Text;
            if(String.IsNullOrEmpty(path)) { v.Status.Text=T("Choose a material.","Chọn một vật liệu."); return; }
            string profile=format.SelectedIndex==0?"godot":"blender";
            string pixels=size.Text.Trim();
            string backend=driver.SelectedIndex==0?"vulkan":"d3d12";
            var receipt=await Perform(v,"Material Maker",profile,delegate {
                return MaterialMaker.Export(path,MaterialMaker.Digest(path),profile,pixels,backend);
            });
            if(receipt!=null && "VERIFIED".Equals(receipt["status"]))
            {
                output=(string)receipt["output"];
                v.Status.Text+="  ·  "+receipt["verified"]+T(" files"," tệp")+"\n"+output;
            }
            open.IsEnabled=output!=null;
        },true);
        open=ToolButton(v.Actions,T("Open folder","Mở thư mục"),delegate {
            if(output!=null && Directory.Exists(output)) Process.Start(new ProcessStartInfo(output) { UseShellExecute=true });
        });
        reset();
        format.SelectionChanged+=delegate { reset(); };
        driver.SelectionChanged+=delegate { reset(); };
        size.SelectionChanged+=delegate { reset(); };
        if(testing)
        {
            v.Body.Measure(new Size(580,620));
            v.Body.Arrange(new Rect(0,0,580,620));
            v.Body.UpdateLayout();
            v.View.Close();
        }
        else v.View.Show();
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
            if (src=="") { v.Validation((Button)source.Tag,T("Choose a source file first.","Chọn tệp nguồn trước.")); return; }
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
            if(file=="") { v.Validation((Button)path.Tag,T("Choose a plan first.","Chọn kế hoạch trước.")); return; }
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
            T("Choose a trusted Edge plan and a dedicated local folder. Steps may submit data. Check previous effects before starting.",
              "Chọn kế hoạch Edge tin cậy và thư mục cục bộ riêng. Các bước có thể gửi dữ liệu. Kiểm tra kết quả lần trước trước khi chạy.") :
            T("Start with a UTF-8 text file (.txt or .tsv). Use a separate folder to keep the report and its verification files together.",
              "Chọn tệp văn bản UTF-8 (.txt hoặc .tsv). Dùng thư mục riêng để lưu báo cáo cùng các tệp xác minh."));
        Action update=null;
        var source=ToolPath(v,batch?T("Choose plan","Chọn kế hoạch"):T("Choose text file","Chọn tệp văn bản"),
            batch?"JSON|*.json":"UTF-8|*.txt;*.tsv",delegate { update(); });
        var destination=ToolPath(v,batch?T("Job folder","Thư mục tác vụ"):T("Choose empty folder","Chọn thư mục trống"),
            null,delegate { update(); });
        var format=batch ? null : ToolChoice(v,T("Format","Định dạng"),"PDF","PDF + Word","PDF + Word + Excel",
            T("PDF on a separate desktop","PDF trên màn hình nền riêng"));
        var expected=Txt("",13,"Muted");
        var context=Txt("",13,"Muted");
        v.Fields.Children.Add(expected);
        v.Fields.Children.Add(context);
        string key=null;
        Button submit=null, inspect=null, recovery=null;
        var follow=ToolButton(v.Actions,T("View jobs","Xem tiến trình"),delegate {
            FollowWork(false,key);
            v.View.Close();
            Activate();
        },true);
        var open=ToolButton(v.Actions,T("Open PDF","Mở PDF"),delegate {
            try
            {
                string pdf=Path.Combine(destination.Text,"report.pdf");
                if(!WorkIndex.Ordinary(pdf)) throw new FileNotFoundException();
                Process.Start(new ProcessStartInfo(pdf){UseShellExecute=true});
            }
            catch(Exception ex)
            {
                v.Status.Text=T("Could not open the PDF. Check the output folder.",
                    "Không mở được PDF. Kiểm tra thư mục xuất.");
                v.Status.ToolTip=ex.Message;
            }
        },true);
        var watch=new System.Windows.Threading.DispatcherTimer { Interval=TimeSpan.FromSeconds(2) };
        watch.Tick+=delegate { RefreshJobs(); };
        v.View.Closed+=delegate { watch.Stop(); };
        Action progress=delegate {
            if(key==null || v.Busy) return;
            var job=WorkHistory.FirstOrDefault(j=>j.Key==key);
            if(job==null || job.State=="STARTED") return;
            bool done=job.State=="VERIFIED";
            if(!job.Active) watch.Stop();
            if(!String.IsNullOrEmpty(job.Details)) v.Receipt.Text=job.Details;
            v.Status.SetResourceReference(TextBlock.ForegroundProperty,done?"Good":job.Active?"Accent":"Warn");
            v.Status.Text=done ?
                (batch ? T("Browser batch verified.","Đã xác minh chuỗi thao tác web.") :
                    T("Report verified.","Đã xác minh báo cáo.")+"\n"+Path.Combine(destination.Text,"report.pdf")) :
                job.Active ? WorkStatus(job.State)+T(" in the background. You can close this window.",
                    " trong nền. Bạn có thể đóng cửa sổ này.") :
                T("Open Jobs to check the result before trying again.",
                  "Mở Tiến trình để kiểm tra kết quả trước khi thử lại.");
            open.Visibility=done && !batch ? Visibility.Visible:Visibility.Collapsed;
            if(!job.Active && !done)
            {
                recovery.Visibility=batch ? Visibility.Collapsed:Visibility.Visible;
                inspect.Visibility=batch ? Visibility.Collapsed:Visibility.Visible;
            }
        };
        BindHistory(v.View,progress);
        Action<bool> execute=async inspectOnly=>{
            string file=source.Text,dir=destination.Text;
            if(!File.Exists(file))
            {
                v.Validation((Button)source.Tag,batch ? T("Choose a plan to start.","Chọn kế hoạch để bắt đầu.") :
                    T("Choose a .txt or .tsv file first.","Chọn tệp .txt hoặc .tsv trước."));
                return;
            }
            if(!Directory.Exists(dir) || dir==Path.GetPathRoot(dir))
            {
                v.Validation((Button)destination.Tag,T("Choose a dedicated subfolder for the output.",
                    "Chọn thư mục con riêng để lưu kết quả."));
                return;
            }
            bool separate=batch || format.SelectedIndex==3;
            string mode=batch ? "browser" : new[]{"pdf","both","office","pdf"}[format.SelectedIndex];
            var row=await Perform(v,inspectOnly?T("Inspect report","Kiểm tra báo cáo"):title,
                inspectOnly?"Windows":separate?T("Separate desktop","Màn hình nền riêng"):T("Background","Chạy nền"),delegate {
                using(var input=File.OpenRead(file))
                {
                    string pin=Zenny.Hash(input);
                    var result=inspectOnly ? Bundle.Run(file,dir,pin,mode,true) : ToolRow(Bundle.Start(file,dir,pin,mode,separate));
                    result["sha256"]=pin;
                    return result;
                }
            },detachedDir:inspectOnly?null:dir);
            if(row==null) return;
            if(!row.ContainsKey("job"))
            {
                if(inspectOnly) TrackFolder(dir);
                return;
            }
            key=dir+"|"+row["job"];
            submit.Visibility=inspect.Visibility=recovery.Visibility=Visibility.Collapsed;
            follow.Visibility=Visibility.Visible;
            follow.Focus();
            watch.Start();
            TrackFolder(dir);
            progress();
        };
        submit=ToolButton(v.Actions,"",()=>execute(false));
        inspect=ToolButton(v.Actions,T("Inspect","Kiểm tra"),()=>execute(true));
        recovery=ToolButton(v.Actions,T("Recover report…","Khôi phục báo cáo…"),()=>Legacy(new Dashboard.ReportDialog()));
        update=delegate {
            key=null;
            watch.Stop();
            open.Visibility=follow.Visibility=Visibility.Collapsed;
            submit.Visibility=Visibility.Visible;
            v.Status.Text="";
            v.Receipt.Visibility=Visibility.Collapsed;
            AutomationProperties.SetHelpText((Button)source.Tag,"");
            AutomationProperties.SetHelpText((Button)destination.Tag,"");
            bool selected=destination.Text!="";
            bool ready=selected && source.Text!="";
            bool existing=!batch && selected && File.Exists(Path.Combine(destination.Text,"intent.txt"));
            recovery.Visibility=inspect.Visibility=existing?Visibility.Visible:Visibility.Collapsed;
            int index=batch || format.SelectedIndex==3?0:format.SelectedIndex;
            string label=batch ? T("Start batch","Chạy chuỗi") :
                (existing ? T("Resume ","Tiếp tục xuất ") : T("Export ","Xuất "))+format.Items[index];
            submit.Content=label;
            AutomationProperties.SetName(submit,label);
            submit.SetResourceReference(BackgroundProperty,ready?"Accent":"Surface");
            submit.SetResourceReference(BorderBrushProperty,ready?"Accent":"Line");
            submit.SetResourceReference(ForegroundProperty,ready?"OnAccent":"Ink");
            expected.Text=batch ? "" : existing ?
                T("Existing report. Inspect it with the original source and format before resuming.",
                  "Đã có báo cáo. Kiểm tra với tệp nguồn và định dạng ban đầu trước khi tiếp tục.") :
                T("Saved in the selected folder","Lưu trong thư mục đã chọn")+"  ·  report.pdf"+
                (index>0?"  ·  report.docx":"")+(index>1?"  ·  report.xlsx":"")+"  ·  report.html";
            context.Text=batch || format.SelectedIndex==3 ?
                T("A separate desktop shares the Windows user session.",
                  "Màn hình nền riêng vẫn dùng chung phiên Windows.") : "";
        };
        if(!batch) format.SelectionChanged+=delegate { update(); };
        update();
        v.View.Show();
        ((Button)source.Tag).Focus();
    }

    void WebTool()
    {
        string title=T("Headless Edge","Edge không giao diện");
        var v=new ToolView(this,title,T("Inspect control metadata or print one page. Each request starts a fresh profile without your sign-in.",
            "Kiểm tra thông tin điều khiển hoặc in một trang. Mỗi yêu cầu dùng hồ sơ mới chưa đăng nhập."));
        var url=new TextBox { Margin=new Thickness(0,4,0,8) };
        AutomationProperties.SetName(url,"URL");
        v.Fields.Children.Add(Txt(T("Page URL","Địa chỉ trang web"),13,"Muted"));
        v.Fields.Children.Add(url);
        v.Fields.Children.Add(Txt(T("Example  ·  https://example.org","Ví dụ  ·  https://example.org"),13,"Muted"));
        url.TextChanged+=delegate {
            v.Receipt.Visibility=Visibility.Collapsed;
            v.Status.Text="";
            AutomationProperties.SetHelpText(url,"");
        };
        Action<bool> open=async pdf=>{
            Uri address;
            if(!Uri.TryCreate(url.Text.Trim(),UriKind.Absolute,out address) ||
                (address.Scheme!="https" && address.Scheme!="http"))
            {
                v.Validation(url,T("Enter a full address such as https://example.org.",
                    "Nhập địa chỉ đầy đủ, ví dụ https://example.org."));
                url.SelectAll();
                return;
            }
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
        var choice=ToolChoice(v,T("Document","Tài liệu"),"interaction-guide.md","interaction.md","app-cards.md",
            "guide-direction","guide-painting","guide-form","guide-play","guide-assets",
            "guide-layout","guide-landscape","guide-figures","guide-materials","guide-production","guide-critique","guide-archive","guide-cuts","guide-derivatives","guide-comparison","guide-taste");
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
