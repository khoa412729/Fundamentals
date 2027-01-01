using System;
using System.IO;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Map = System.Collections.Generic.Dictionary<string, object>;

partial class Workspace
{
    // Keep the studio's canonical plan, lock and receipts. Embedded examples
    // take the same binding path as the user's own selected plan.
    internal static string PrepareStudy(string resource,string path,string plate,string parent)
    {
        bool temporary=false;
        try
        {
            if(resource!=null)
            {
                path=Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString("N")+".json");
                using(var bytes=Asset(resource))
                using(var dest=new FileStream(path,FileMode.CreateNew,FileAccess.Write))
                {
                    temporary=true;
                    bytes.CopyTo(dest);
                }
            }
            using(var stream=File.OpenRead(path))
            {
                string sha=Zenny.Hash(stream);
                if (String.IsNullOrEmpty(plate)) return Art.Plan(path,sha,parent);
                using(var png=File.OpenRead(plate)) return Art.Plan(path,sha,null,0,null,plate,Zenny.Hash(png));
            }
        }
        finally
        {
            if(temporary) File.Delete(path);
        }
    }

    static BitmapImage StudioPreview(string id,string file)
    {
        if(file==null || !Regex.IsMatch(file,@"\A(step-[0-9]{4,}|final|side|front|rear)\.png\z")) return null;
        using(var guard=new BoundTask.LocalFiles())
        {
            string path=Path.Combine(Art.Folder(id),file);
            guard.Bind(path,false);
            using(var data=File.OpenRead(path)) return ToolImage(data);
        }
    }

    static Map RunStudy(string id)
    {
        try
        {
            var result=Art.Run(id);
            return new Map {{"status","VERIFIED"},{"job",id},{"receipt",result}};
        }
        catch(Exception ex)
        {
            var result=new Map {{"status","RECONCILE"},{"job",id},{"error",ex.Message}};
            try
            {
                var observed=ToolRow(Art.Command("status",id));
                result["observation"]=observed;
                if("CANCELLED".Equals(observed["status"]) || "PLANNED".Equals(observed["status"]))
                    result["status"]=observed["status"];
            }
            catch(Exception observation) { result["observation"]=observation.Message; }
            return result;
        }
    }

    void AssetTool()
    {
        var v=new ToolView(this,T("Art assets","Tài nguyên mỹ thuật"),T(
            "Search sends your query to the provider. List variants by ID before downloading. Check the license in the receipt.",
            "Tìm kiếm gửi từ khóa đến nhà cung cấp. Xem các phiên bản theo ID trước khi tải. Kiểm tra giấy phép trong biên nhận."));
        var catalog=ToolChoice(v,T("Catalog","Nguồn"),"Poly Haven","ambientCG","Google Fonts","Blender Extensions","Kenney","Quaternius","OpenGameArt","Krita Artists","Material Maker");
        v.Fields.Children.Add(Txt(T("Search or ID","Từ khóa hoặc ID"),13,"Muted"));
        var key=new TextBox { Margin=new Thickness(0,4,0,8) };
        v.Fields.Children.Add(key);
        v.Fields.Children.Add(Txt(T("Variant from listing","Phiên bản trong danh sách"),13,"Muted"));
        var variant=new TextBox { Margin=new Thickness(0,4,0,8) };
        v.Fields.Children.Add(variant);
        foreach (string action in new[]{"find","list","get","reuse"})
        {
            string op=action;
            ToolButton(v.Actions,op=="find"?T("Search","Tìm"):op=="list"?T("List variants","Xem phiên bản"):
                op=="reuse"?T("Recheck cache","Kiểm tra kho"):T("Download","Tải xuống"),async delegate {
                string source=new[]{"poly","ambient","font","extension","kenney","quaternius","opengameart","krita","material"}[catalog.SelectedIndex];
                string id=key.Text.Trim(), choice=variant.Text.Trim();
                if (id=="" && op!="reuse") { v.Validation(key,T("Enter a query or ID.","Nhập từ khóa hoặc ID.")); return; }
                if (op=="get" && choice=="") { v.Validation(variant,T("Choose a variant.","Chọn phiên bản.")); return; }
                await Perform(v,"Art assets",source,()=>Art.Assets(op,source,id,choice));
                if (v.Details!=null) v.Details.IsExpanded=true;
            });
        }
        v.View.Show();
    }

    void ProductionResult(ToolView v,Map result)
    {
        if(result==null || !result.ContainsKey("summary")) return;
        var file=(string)result["summary"];
        v.Status.Text=file;
        if(!result.ContainsKey("main") || !Equals(result["main"],"board.png")) return;
        try
        {
            var preview=new Image {Stretch=Stretch.Uniform};
            using(var guard=new BoundTask.LocalFiles())
            {
                guard.Bind(file,false);
                using(var f=File.OpenRead(file))
                {
                    if(!Equals(Zenny.Hash(f),result["sha256"])) throw new InvalidDataException();
                    f.Position=0;
                    preview.Source=ToolImage(f);
                }
            }
            var area=new ScrollViewer {Content=preview,HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled,
                VerticalScrollBarVisibility=ScrollBarVisibility.Auto};
            var controls=new WrapPanel();
            ToolButton(controls,T("Fit width","Vừa chiều ngang"),delegate {
                preview.Width=Double.NaN;
                area.HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled;
            });
            ToolButton(controls,T("Actual pixels","Điểm ảnh thật"),delegate {
                var source=PresentationSource.FromVisual(preview);
                if(source==null) return;
                area.HorizontalScrollBarVisibility=ScrollBarVisibility.Auto;
                preview.Width=((BitmapSource)preview.Source).PixelWidth/source.CompositionTarget.TransformToDevice.M11;
            });
            var panel=new DockPanel();
            DockPanel.SetDock(controls,Dock.Top);
            panel.Children.Add(controls);
            panel.Children.Add(area);
            var window=new Window {Owner=v.View,Content=panel,Icon=Icon,
                Title=T("Compare images","So sánh ảnh"),Width=Math.Min(1100,SystemParameters.WorkArea.Width),
                Height=Math.Min(800,SystemParameters.WorkArea.Height),WindowStartupLocation=WindowStartupLocation.CenterOwner};
            window.SetResourceReference(Window.BackgroundProperty,"Canvas");
            window.Show();
        }
        catch(Exception e) { v.Status.Text=file+" · "+e.Message; }
    }

    void ProductionTool()
    {
        var v=new ToolView(this,T("Production","Sản xuất"),T(
            "Choose a production recipe or branch from an editable paint revision. Open the production guide for fields.",
            "Chọn công thức sản xuất hoặc tạo nhánh từ bản vẽ đã sửa. Xem hướng dẫn production để biết các trường."));
        var path=ToolPath(v,T("Recipe or revision","Công thức hoặc bản sửa"),"JSON, ORA|*.json;*.ora",delegate {});
        foreach(var hint in new[]{T("Paint job ID for ORA","Mã tác vụ vẽ cho ORA")})
            v.Fields.Children.Add(Txt(hint,13,"Muted"));
        var job=new TextBox();
        v.Fields.Children.Add(job);
        var layer=new TextBox {Text="0"};
        var opacity=new TextBox {Text="1"};
        v.Fields.Children.Add(Txt(T("Layer index and opacity (0 to 1)","Chỉ số lớp và độ đục (0 đến 1)"),13,"Muted"));
        v.Fields.Children.Add(layer);
        v.Fields.Children.Add(opacity);
        ToolButton(v.Actions,T("Create revision","Tạo bản mới"),async delegate {
            string source=path.Text,id=job.Text.Trim(),n=layer.Text,a=opacity.Text;
            var result=await Perform(v,"Art Studio",source,()=>{
                using(var f=File.OpenRead(source))
                {
                    var sha=Zenny.Hash(f);
                    return source.EndsWith(".ora",StringComparison.OrdinalIgnoreCase)?
                        Art.Edit(id,"layers",n,a,source,sha):Art.Produce(source,sha);
                }
            });
            ProductionResult(v,result);
        });
        ToolButton(v.Actions,T("Compare images","So sánh ảnh"),()=>SelectedProduction(v,"compare"));
        ToolButton(v.Actions,T("Archive files","Đóng gói tệp"),()=>SelectedProduction(v,"archive"));
        ToolButton(v.Actions,T("Restore project","Mở gói dự án"),()=>SelectedProduction(v,"restore"));
        ToolButton(v.Actions,T("Game copy from GLB","Tạo bản game từ GLB"),()=>SelectedProduction(v,"derive"));
        ToolButton(v.Actions,T("Guides","Hướng dẫn"),GuideTool);
        v.View.Show();
    }

    async void SelectedProduction(ToolView v,string op)
    {
        try
        {
            if(v.Busy) return;
            var picker=new Microsoft.Win32.OpenFileDialog {RestoreDirectory=true,
                Multiselect=op=="archive" || op=="compare",Filter=op=="compare"?"PNG|*.png":op=="derive"?"GLB|*.glb":op=="restore"?"ZIP|*.zip":"*.*|*.*",
                Title=op=="compare"?T("Select PNG alternatives","Chọn các phương án PNG"):
                    op=="archive"?T("Select only the files to archive","Chọn các tệp cần đóng gói"):
                    op=="derive"?T("Select embedded GLB for a half-detail copy","Chọn GLB để tạo bản giảm khoảng nửa số tam giác"):
                        T("Restore a Studio archive into a new folder","Khôi phục gói Studio vào thư mục mới")};
            if(picker.ShowDialog(v.View)!=true) return;
            string[] files=picker.FileNames;
            var result=await Perform(v,"Art Studio",op,()=>Art.Selection(op,files));
            ProductionResult(v,result);
        }
        catch(Exception ex) { v.Status.Text=ex.Message; }
    }

    void StudioTool()
    {
        var v=new ToolView(this,"Art Studio",T(
            "Prepare a study or a custom plan. Run starts a new document. Close Krita and Blender before starting.",
            "Chuẩn bị bản nghiên cứu hoặc kế hoạch riêng. Mỗi lần chạy tạo tài liệu mới. Đóng Krita và Blender trước khi chạy."));
        v.View.Height=Math.Min(680,SystemParameters.WorkArea.Height);
        var choices=ToolChoice(v,T("Study","Bản nghiên cứu"),
            T("Dry paint  ·  Ink & hatching","Màu khô  ·  Nét mực và gạch bóng"),
            T("Krita  ·  Orbit","Krita  ·  Quỹ đạo"),
            T("Blender  ·  Mechanical arm","Blender  ·  Cánh tay cơ khí"),
            T("Custom plan","Kế hoạch riêng"),
            T("Godot  ·  Flight project and level map","Godot  ·  Dự án bay và sơ đồ màn chơi"),
            T("OpenCV  ·  Value and contrast study","OpenCV  ·  Mảng sáng tối và tương phản"),
            T("Blender  ·  Pilot","Blender  ·  Phi công"),
            T("Blender  ·  Animated gantry","Blender  ·  Cổng trục động"),
            T("Blender  ·  Alloy study","Blender  ·  Hợp kim"),
            T("Blender  ·  Quay","Blender  ·  Bến cảng"),
            T("Krita  ·  Expressive strokes","Krita  ·  Nét cọ biểu cảm"),
            T("Three.js  ·  Viewer for a Blender job","Three.js  ·  Xem mô hình từ tác vụ Blender"),
            T("Wet paint  ·  Pigment and paper","Màu ướt  ·  Sắc tố và giấy"),
            T("Krita  ·  Glaze layers","Krita  ·  Lớp màu phủ"),
            T("OpenCV  ·  Inspect central focus","OpenCV  ·  Phân tích tâm ảnh"),
            T("OpenCV  ·  Local grade example","OpenCV  ·  Ví dụ sửa màu cục bộ"),
            T("Blender  ·  Courier","Blender  ·  Người đưa thư"),
            T("Blender  ·  Damper","Blender  ·  Bộ giảm chấn"),
            T("Godot  ·  Signal","Godot  ·  Tín hiệu"),T("Godot  ·  Harbor","Godot  ·  Cảng biển"));
        string id=null, previewFile=null;
        Button run=null;
        var preview=new Image { MaxHeight=300, Stretch=Stretch.Uniform };
        v.Body.Children.Insert(v.Body.Children.IndexOf(v.Receipt),preview);
        Action reset=null;
        var path=ToolPath(v,T("Choose plan","Chọn kế hoạch"),"JSON|*.json",delegate { reset(); });
        var picker=(DockPanel)path.Parent;
        var plate=ToolPath(v,T("Choose PNG","Chọn ảnh PNG"),"PNG|*.png",delegate { reset(); });
        var platePicker=(DockPanel)plate.Parent;
        var customPlate=new CheckBox {Content=T("Use PNG for Krita, OpenCV or a Godot sprite","Dùng PNG cho Krita, OpenCV hoặc sprite Godot")};
        customPlate.SetResourceReference(Control.ForegroundProperty,"Ink");
        v.Fields.Children.Add(customPlate);
        customPlate.Click+=delegate { reset(); };
        var parentLabel=Txt(T("Parent job ID (viewer requires Blender GLB)","Mã tác vụ gốc (trình xem cần Blender GLB)"),13,"Muted");
        var parentJob=new TextBox();
        parentJob.TextChanged+=delegate { reset(); };
        v.Fields.Children.Add(parentLabel);
        v.Fields.Children.Add(parentJob);
        var health=Txt(T("Checking engines…","Đang kiểm tra công cụ…"),13,"Muted");
        v.Fields.Children.Add(health);
        ToolButton(v.Actions,T("Production","Sản xuất"),ProductionTool);
        ToolButton(v.Actions,"Material Maker",MaterialTool);
        ToolButton(v.Actions,T("Assets","Tài nguyên"),AssetTool);
        ToolButton(v.Actions,T("Guides","Hướng dẫn"),GuideTool);
        var controls=new WrapPanel();
        v.Body.Children.Insert(v.Body.Children.IndexOf(v.Status),controls);
        controls.Visibility=Visibility.Collapsed;
        reset=delegate {
            id=null;
            run.IsEnabled=false;
            preview.Source=null;
            previewFile=null;
            v.Receipt.Visibility=Visibility.Collapsed;
            v.Status.Text="";
            parentLabel.Visibility=parentJob.Visibility=choices.SelectedIndex==11 || choices.SelectedIndex==3?Visibility.Visible:Visibility.Collapsed;
            picker.Visibility=customPlate.Visibility=choices.SelectedIndex==3?Visibility.Visible:Visibility.Collapsed;
            platePicker.Visibility=choices.SelectedIndex==5 || choices.SelectedIndex==14 || choices.SelectedIndex==15 || (choices.SelectedIndex==3 && customPlate.IsChecked==true)
                ? Visibility.Visible:Visibility.Collapsed;
        };
        var timer=new DispatcherTimer {Interval=TimeSpan.FromSeconds(1)};
        bool polling=false;
        timer.Tick+=async delegate {
            if(polling || id==null) return;
            polling=true;
            try
            {
                var current=id;
                var row=await Task.Run(()=>ToolRow(Art.Command("status",current)));
                if(!timer.IsEnabled || current!=id) return;
                string text=Convert.ToString(row["status"]);
                foreach(string key in new[]{"strokes","checkpoint","frame","elapsedMs"})
                    if(row.ContainsKey(key)) text+="   ·   "+key+" "+row[key];
                v.Status.Text=text;
                string file=row.ContainsKey("preview")?row["preview"] as string:null;
                if(file!=null && file!=previewFile)
                {
                    var image=await Task.Run(()=>StudioPreview(current,file));
                    if(timer.IsEnabled && current==id) { preview.Source=image; previewFile=file; }
                }
            }
            catch(Exception e) { if(timer.IsEnabled) v.Status.Text=e.Message; }
            finally { polling=false; }
        };
        var prepare=ToolButton(v.Actions,T("Prepare","Chuẩn bị"),async delegate {
            reset();
            string source=path.Text;
            string resource=new[]{"physical_paint.json","01.json","arm.json",null,"flight.json","values.json",
                "pilot.json","gantry.json","alloy.json","quay.json","brush.json","viewer.json",
                "wet.json","glaze.json","focus.json","grade.json","courier.json","damper.json","signal.json","harbor.json"}[choices.SelectedIndex];
            string parent=(choices.SelectedIndex==11 || choices.SelectedIndex==3 && customPlate.IsChecked!=true && parentJob.Text.Trim()!="") ? parentJob.Text.Trim() : null;
            string image=platePicker.Visibility==Visibility.Visible ? plate.Text : null;
            if(image=="") { v.Status.Text=T("Choose a PNG.","Chọn ảnh PNG."); return; }
            if(resource==null && source=="") { v.Status.Text=T("Choose a plan.","Chọn kế hoạch."); return; }
            v.Busy=true;
            ++activeTools;
            v.Actions.IsEnabled=v.Fields.IsEnabled=false;
            try
            {
                id=await Task.Run(()=>PrepareStudy(resource,source,image,parent));
                var intent=ToolData(File.ReadAllText(Path.Combine(Art.Folder(id),"intent.json")));
                v.Status.Text=T("Ready to run","Sẵn sàng chạy")+"  ·  "+intent["backend"]+"\n"+id;
                run.IsEnabled=true;
                RefreshJobs();
            }
            catch(Exception e) { v.Status.Text=T("Check the plan.","Kiểm tra kế hoạch.")+"  ·  "+e.Message; }
            finally
            {
                --activeTools;
                v.Busy=false;
                v.Actions.IsEnabled=v.Fields.IsEnabled=true;
            }
        });
        run=ToolButton(v.Actions,T("Run","Chạy"),async delegate {
            string current=id;
            if(current==null || v.Busy) return;
            var job=BeginJob("Art Studio",Convert.ToString(choices.SelectedItem),current);
            ++activeTools;
            v.Busy=true;
            prepare.IsEnabled=run.IsEnabled=v.Fields.IsEnabled=false;
            controls.Visibility=Visibility.Visible;
            v.Status.Text=T("Starting…","Đang khởi động…");
            timer.Start();
            Map result;
            string state;
            try
            {
                result=await Task.Run(()=>RunStudy(current));
                state=(string)result["status"];
            }
            finally
            {
                timer.Stop();
                --activeTools;
                v.Busy=false;
                controls.Visibility=Visibility.Collapsed;
                prepare.IsEnabled=v.Fields.IsEnabled=true;
            }
            var receipt=result.ContainsKey("receipt")?result["receipt"] as Map:null;
            string kind=receipt!=null && receipt.ContainsKey("previewKind")?(string)receipt["previewKind"]:null;
            v.Status.Text=state=="VERIFIED"?
                (kind=="parent-render"?T("Viewer ready. Preview shows the Blender source.","Trình xem đã sẵn sàng. Ảnh từ Blender."):
                 kind=="level-layout"?T("Project created. Preview shows the level map.","Đã tạo dự án. Hình xem trước là sơ đồ màn chơi."):
                 T("Verified export","Đã xác minh bản xuất"))+"  ·  "+Art.Folder(current):
                state=="CANCELLED"?T("Cancelled","Đã hủy"):
                T("Inspect this job before proceeding.","Kiểm tra tác vụ trước khi tiếp tục.")+"  ·  "+(result.ContainsKey("error")?result["error"]:"");
            v.Receipt.Text=Zenny.Json(result);
            v.Receipt.Visibility=Visibility.Visible;
            EndJob(job,state,v.Receipt.Text);
            if(state=="VERIFIED")
            {
                try
                {
                    var final=await Task.Run(()=>StudioPreview(current,"final.png"));
                    if(current==id) preview.Source=final;
                }
                catch(Exception ex) { if(current==id) v.Status.Text+="  ·  "+ex.Message; }
            }
            else if(state=="PLANNED") run.IsEnabled=true;
        },true);
        ToolButton(v.Actions,T("Edit layers / audio","Sửa lớp / âm thanh"),async delegate {
            string current=id;
            if(current==null && !v.Busy)
            {
                await Perform(v,"Physical Paint","",()=>Art.Edit(null,"edit"));
                run.IsEnabled=false;
                return;
            }
            if(current==null || run.IsEnabled)
            {
                v.Status.Text=T("Run a paint or Godot study first.","Chạy một bài màu khô, màu ướt hoặc Godot trước.");
                return;
            }
            if(v.Busy) return;
            var result=await Perform(v,"Art Studio",current,()=>{
                string engine=(string)Art.Verify(current)["backend"];
                return Art.Edit(current,engine=="GODOT_PROJECT"?"soundtrack":"edit");
            });
            run.IsEnabled=false;
            if(result!=null && Equals(result["status"],"VERIFIED"))
                v.Status.Text=T("Open in Audacity 4","Mở trong Audacity 4")+"  ·  "+result["summary"];
        });
        ToolButton(v.Actions,T("Related studies","Bài tương tự"),async delegate {
            string current=id;
            if(current==null) { v.Status.Text=T("Run a study first.","Chạy một bài trước."); return; }
            if(v.Busy) return;
            bool canRun=run.IsEnabled;
            await Perform(v,"Art Studio",current,()=>new Map {{"status","OBSERVED"},{"history",Art.Related(current)}});
            run.IsEnabled=canRun;
            if(v.Details!=null) v.Details.IsExpanded=true;
        });
        ToolButton(v.Actions,T("View jobs","Xem tiến trình"),delegate {
            Go("jobs");
            v.View.WindowState=WindowState.Minimized;
            Activate();
        });
        foreach(var op in new[]{"pause","resume","cancel"})
        {
            string command=op;
            ToolButton(controls,op=="pause"?T("Pause","Tạm dừng"):op=="resume"?T("Resume","Tiếp tục"):T("Cancel","Hủy"),
                delegate {
                    try
                    {
                        Art.Command(command,id);
                        v.Status.Text=T("Requested","Đã yêu cầu")+"  ·  "+command;
                    }
                    catch(Exception ex) { v.Status.Text=T("Check job state.","Kiểm tra trạng thái.")+"  ·  "+ex.Message; }
                });
        }
        reset();
        choices.SelectionChanged+=delegate {reset();};
        v.View.Closed+=delegate {timer.Stop();};
        v.View.Loaded+=async delegate {
            try
            {
                var engines=await Task.Run(()=>ToolRow(Art.Capabilities()));
                Func<string,string> ready=key=>"PIN_MATCH".Equals(engines[key])?
                    T("matched","khớp"):T("unavailable","chưa khả dụng");
                health.Text=T("Files","Tệp")+"  ·  Krita "+ready("KRITA_NATIVE")+"  ·  Blender "+ready("BLENDER_NATIVE")+
                    "  ·  "+T("Dry paint ","Màu khô ")+ready("PHYSICAL_PAINT")+"  ·  Material Maker "+ready("MATERIAL_MAKER_18")+"\n"+
                    T("MS Paint input unavailable. Document identity is unverified.",
                      "Chưa thể điều khiển MS Paint do chưa xác minh được tài liệu.");
                health.ToolTip=Zenny.Json(engines);
            }
            catch(Exception ex) { health.Text=ex.Message; }
        };
        v.View.Show();
    }
}
