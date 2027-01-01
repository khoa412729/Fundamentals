using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Data;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Web.Script.Serialization;
using Forms = System.Windows.Forms;
using Map = System.Collections.Generic.Dictionary<string,object>;
using System.Windows.Controls.Primitives;

partial class Workspace
{
    readonly List<WorkItem> sessionJobs = new List<WorkItem>();
    WorkIndex index;
    event Action WorkChanged;
    bool scanningJobs, scanAgain;
    string jobTarget, fileTarget;

    IEnumerable<WorkItem> WorkHistory
    {
        get
        {
            if (index==null) return sessionJobs;
            // An in-process Art launch and its on-disk progress represent one job.
            var linked=new HashSet<string>(index.Rows.Where(j=>j.Source=="Art" && j.State!="PLANNED").Select(j=>j.Id));
            var starting=new HashSet<string>(sessionJobs.Where(j=>j.Active).Select(j=>j.Id));
            return sessionJobs.Where(j=>!linked.Contains(j.Id))
                .Concat(index.Rows.Where(j=>j.State!="PLANNED" || !starting.Contains(j.Id)))
                .OrderByDescending(j=>j.Updated);
        }
    }
    int RunningCount { get { return WorkHistory.Count(j=>j.Active); } }

    void InvalidateHistory()
    {
        if (WorkChanged != null) WorkChanged();
        JobsChanged();
    }

    WorkItem BeginJob(string title,string environment,string artId=null)
    {
        var job = new WorkItem { Id=artId ?? Guid.NewGuid().ToString("N"), Name=title, State="RUNNING",
            Source="Session", Place=environment, Updated=DateTime.Now, Started=DateTime.Now };
        sessionJobs.Insert(0,job);
        InvalidateHistory();
        return job;
    }

    void EndJob(WorkItem job, string state, string details, params string[] outputs)
    {
        job.State=state;
        job.Updated=DateTime.Now;
        job.Details=details;
        if (outputs!=null)
            foreach (var file in outputs)
                if (!String.IsNullOrWhiteSpace(file)) job.Files.Add(file);
        InvalidateHistory();
        RefreshJobs();
    }

    void RecordJob(string name, string state, string details, string path=null)
    {
        var job = new WorkItem { Id=Guid.NewGuid().ToString("N"), Name=name, Source="Session" };
        sessionJobs.Insert(0,job);
        EndJob(job,state,details,path);
    }

    string[] JobFolders()
    {
        return Pref("JobFolders").Split(new[]{'|'},StringSplitOptions.RemoveEmptyEntries);
    }

    void TrackFolder(string dir)
    {
        if (String.IsNullOrWhiteSpace(dir)) return;
        var paths=JobFolders().ToList();
        if (!paths.Contains(dir,StringComparer.OrdinalIgnoreCase))
        {
            paths.Add(dir);
            Save("JobFolders",String.Join("|",paths));
        }
        RefreshJobs();
    }

    async void RefreshJobs()
    {
        if (closed || testing) return;
        if (scanningJobs) { scanAgain=true; return; }
        scanningJobs=true;
        try
        {
            var folders=JobFolders();
            var next=await Task.Run(()=>new WorkIndex(folders));
            if (closed) return;
            var prior=index;
            index=next;
            if (prior!=null && Pref("Alerts","1")=="1")
            {
                var transitions=prior.Rows.Where(j=>j.Active && j.Source=="Detached")
                    .Join(next.Rows.Where(j=>!j.Active),j=>j.Key,j=>j.Key,(a,b)=>b).ToList();
                if (transitions.Count>0)
                    Notify(String.Join(" · ",transitions.Select(j=>WorkName(j)+"  "+WorkStatus(j.State))));
            }
            // Preserve text selection, scroll and preview when a scan found no changes.
            if (prior==null || !prior.Errors.SequenceEqual(next.Errors) || prior.Rows.Count!=next.Rows.Count ||
                prior.Rows.Where((j,i)=> {
                    var current=next.Rows[i];
                    return j.Key!=current.Key || j.Updated!=current.Updated || j.State!=current.State ||
                        j.Details!=current.Details || !j.Files.SequenceEqual(current.Files);
                }).Any()) InvalidateHistory();
        }
        catch(Exception e) { Notify(e.Message); }
        finally { scanningJobs=false; }
        if (scanAgain) { scanAgain=false; RefreshJobs(); }
    }

    string WorkStatus(string value)
    {
        switch(value)
        {
            case "RUNNING": return T("Running","Đang chạy");
            case "QUEUED": return T("Queued","Đang xếp hàng");
            case "WAITING": return T("Waiting","Đang chờ");
            case "PAUSED": return T("Paused","Tạm dừng");
            case "PAUSE_REQUESTED": return T("Pause requested","Đã yêu cầu tạm dừng");
            case "STOP_REQUESTED": return T("Stopping","Đang dừng");
            case "STOPPED": case "CANCELLED": return T("Stopped","Đã dừng");
            case "INTERRUPTED": return T("Interrupted","Gián đoạn");
            case "RECONCILE": return T("Needs review","Cần kiểm tra");
            case "VERIFIED": return T("Verified","Đã xác minh");
            case "VERIFYING": return T("Verifying","Đang xác minh");
            case "UNVERIFIED": return T("Unverified","Chưa xác minh");
            case "COMPLETED": return T("Completed","Hoàn thành");
            case "FAILED": return T("Failed","Thất bại");
            case "RECEIPT_ONLY": return T("Receipt only","Chỉ có biên nhận");
            case "OBSERVED": return T("Inspected","Đã kiểm tra");
            case "PLANNED": return T("Planned","Đã lập kế hoạch");
            case "EXPORTED": return T("Export recorded","Đã ghi nhận xuất tệp");
            case "STARTED": return T("Submitted","Đã gửi");
            case null: case "UNKNOWN": return T("Unknown","Chưa rõ");
            default: return value.Replace('_',' ');
        }
    }

    string WorkName(WorkItem job)
    {
        if (job.Source=="Session") return job.Name;
        if (job.Source=="Archive") return T("Archive","Lưu trữ")+" · "+(job.Place ?? job.Id).Replace('_',' ');
        string title=job.Name;
        if (title=="Report") title=T("Report","Báo cáo");
        if (title=="Detached") title=T("Background job","Tác vụ nền");
        if (title=="Child") title=T("Child session","Phiên con");
        if (title=="Workflow") title=T("Workflow","Quy trình");
        if (job.Source=="Report") return title+" · "+Path.GetFileName(job.Folder);
        return title+" · "+job.Id.Substring(job.Id.Length-7);
    }

    string WorkTone(WorkItem job)
    {
        return job.State=="FAILED" ? "Bad" : job.Active ? "Accent" :
            job.Group==2 ? "Good" : job.Group==3 ? "Warn" : "Muted";
    }

    sealed class Listing
    {
        public string Title {get;set;}
        public string Caption {get;set;}
        public Brush Tone {get;set;}
        internal WorkItem Job;
        internal string File;
        internal string Key { get { return File ?? Job.Key; } }
        public override string ToString() { return Title+", "+Caption; }
    }

    IEnumerable<Listing> Listings(bool outputs)
    {
        var known=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach(var job in WorkHistory)
        {
            var stamp=job.Updated.ToString(job.Updated.Date==DateTime.Today ? "HH:mm" : "dd MMM HH:mm");
            if (!outputs)
            {
                yield return new Listing { Job=job, Title=WorkName(job),
                    Caption=(job.Source=="Archive" && job.State=="STOPPED"?T("Stopped · unconfirmed","Đã dừng · chưa xác minh"):WorkStatus(job.State))+"   ·   "+stamp, Tone=B(WorkTone(job)) };
                continue;
            }
            foreach(var file in job.Files)
                if (known.Add(file)) yield return new Listing { Job=job, File=file, Title=Path.GetFileName(file),
                    Caption=WorkName(job)+"   ·   "+stamp, Tone=B("Muted") };
        }
    }

    void FollowWork(bool output,string key)
    {
        if (output) fileTarget=key; else jobTarget=key;
        Go(output?"outputs":"jobs");
    }

    void BindHistory(FrameworkElement element,Action action)
    {
        element.Loaded+=delegate { WorkChanged+=action; action(); };
        element.Unloaded+=delegate { WorkChanged-=action; };
    }

    FrameworkElement Recent(bool outputs)
    {
        var panel=new StackPanel();
        BindHistory(panel,delegate {
            panel.Children.Clear();
            var entries=Listings(outputs);
            if (!outputs) entries=entries.OrderByDescending(e=>e.Job.Active);
            foreach(var entry in entries.Take(3))
            {
                var button=Btn(entry.Title,()=>FollowWork(outputs,entry.Key));
                button.HorizontalContentAlignment=HorizontalAlignment.Stretch;
                button.Background=Brushes.Transparent;
                button.BorderThickness=new Thickness(0);
                button.Padding=new Thickness(3,7,3,7);
                button.ToolTip=entry.ToString();
                var line=new DockPanel();
                var icon=Glyph(outputs ? "\uE8A5" : "\uE9D9",17,outputs?"Muted":WorkTone(entry.Job));
                icon.Margin=new Thickness(0,0,12,0);
                icon.VerticalAlignment=VerticalAlignment.Center;
                line.Children.Add(icon);
                var text=new StackPanel();
                var name=Txt(entry.Title,14,"Ink",true);
                var caption=Txt(entry.Caption,12,"Muted");
                caption.Foreground=entry.Tone;
                foreach(var label in new[]{name,caption})
                {
                    label.TextWrapping=TextWrapping.NoWrap;
                    label.TextTrimming=TextTrimming.CharacterEllipsis;
                    text.Children.Add(label);
                }
                line.Children.Add(text);
                button.Content=line;
                button.Height=Double.NaN;
                panel.Children.Add(button);
            }
            if (panel.Children.Count==0)
                panel.Children.Add(Txt(index==null ? T("Reading history…","Đang đọc lịch sử…") :
                    outputs ? T("No saved files yet.","Chưa có tệp đã lưu.") :
                    T("No activity yet.","Chưa có hoạt động."),14,"Muted"));
        });
        return panel;
    }

    // Bind strings and brushes, not UI elements, so long histories remain virtualized.
    DataTemplate WorkTemplate()
    {
        var stack=new FrameworkElementFactory(typeof(StackPanel));
        stack.SetValue(FrameworkElement.MarginProperty,new Thickness(8,6,8,6));
        foreach(var field in new[]{"Title","Caption"})
        {
            var label=new FrameworkElementFactory(typeof(TextBlock));
            label.SetBinding(TextBlock.TextProperty,new Binding(field));
            label.SetValue(TextBlock.TextTrimmingProperty,TextTrimming.CharacterEllipsis);
            label.SetValue(TextBlock.FontSizeProperty,field=="Title"?14d:12d);
            if (field=="Title")
            {
                label.SetValue(TextBlock.FontWeightProperty,FontWeights.SemiBold);
                label.SetValue(TextBlock.ForegroundProperty,B("Ink"));
            }
            else label.SetBinding(TextBlock.ForegroundProperty,new Binding("Tone"));
            stack.AppendChild(label);
        }
        return new DataTemplate{VisualTree=stack};
    }

    void PickHistory()
    {
        using (var dialog=new Forms.FolderBrowserDialog {
            Description=T("Select a trusted job or history folder. Includes direct subfolders.",
                "Chọn thư mục tác vụ hoặc lịch sử tin cậy. Bao gồm thư mục con trực tiếp."),
            ShowNewFolderButton=false })
        {
            var owner=new OwnerHandle { Handle=new System.Windows.Interop.WindowInteropHelper(this).Handle };
            if (dialog.ShowDialog(owner)==Forms.DialogResult.OK) TrackFolder(dialog.SelectedPath);
        }
    }

    FrameworkElement JobsPage(bool outputs)
    {
        var page=new DockPanel();
        var actions=new WrapPanel();
        var search=new TextBox{Width=175,VerticalContentAlignment=VerticalAlignment.Center,MinHeight=34};
        var hint=Txt(T("Search…","Tìm kiếm…"),14,"Muted");
        hint.IsHitTestVisible=false;
        hint.Margin=new Thickness(10,0,0,0);
        hint.VerticalAlignment=VerticalAlignment.Center;
        AutomationProperties.SetName(search,T("Search history","Tìm trong lịch sử"));
        var find=new Grid();
        find.Children.Add(search);
        find.Children.Add(hint);
        var filter=new ComboBox { ItemsSource=outputs ?
            new[]{T("All files","Tất cả tệp"),T("Images","Hình ảnh"),T("Documents & media","Tài liệu và media"),T("Receipts","Biên nhận")} :
            new[]{T("All states","Mọi trạng thái"),T("Active","Đang xử lý"),T("Finished","Đã xong"),T("Review","Cần kiểm tra")},
            SelectedIndex=0, MinHeight=34 };
        var sort=new ComboBox{ItemsSource=new[]{T("Newest","Mới nhất"),T("Oldest","Cũ nhất"),T("Name","Tên")},SelectedIndex=0,MinHeight=34};
        AutomationProperties.SetName(filter,T("Filter","Lọc"));
        AutomationProperties.SetName(sort,T("Sort","Sắp xếp"));
        var add=Btn(T("Link folder","Thêm thư mục"),PickHistory,true,"\uE8F4");
        var folders=Btn(T("Folders","Thư mục"),delegate{});
        folders.Click+=delegate {
            var menu=new ContextMenu { PlacementTarget=folders };
            var link=new MenuItem { Header=T("Link a folder…","Thêm thư mục…") };
            link.Click+=delegate{PickHistory();};
            menu.Items.Add(link);
            foreach(var path in JobFolders())
            {
                var item=new MenuItem {Header=T("Unlink  ","Bỏ liên kết  ")+path};
                item.Click+=delegate{
                    Save("JobFolders",String.Join("|",JobFolders().Where(p=>p!=path)));
                    RefreshJobs();
                };
                menu.Items.Add(item);
            }
            menu.IsOpen=true;
        };
        foreach(var control in new FrameworkElement[]{find,filter,sort,add,folders})
        {
            control.Margin=new Thickness(0,0,8,10);
            actions.Children.Add(control);
        }
        DockPanel.SetDock(actions,Dock.Top);
        page.Children.Add(actions);
        var note=Txt("",12,"Muted");
        note.Margin=new Thickness(0,0,0,10);
        DockPanel.SetDock(note,Dock.Top);
        page.Children.Add(note);
        var columns=new Grid();
        columns.ColumnDefinitions.Add(new ColumnDefinition {Width=new GridLength(4,GridUnitType.Star),MinWidth=145});
        columns.ColumnDefinitions.Add(new ColumnDefinition {Width=new GridLength(10)});
        columns.ColumnDefinitions.Add(new ColumnDefinition {Width=new GridLength(6,GridUnitType.Star),MinWidth=185});
        var list=new ListBox { ItemTemplate=WorkTemplate(), BorderThickness=new Thickness(0), Background=B("Surface"),
            HorizontalContentAlignment=HorizontalAlignment.Stretch, Foreground=B("Ink") };
        AutomationProperties.SetName(list,outputs?T("Outputs","Kết quả"):T("Jobs","Tiến trình"));
        ScrollViewer.SetHorizontalScrollBarVisibility(list,ScrollBarVisibility.Disabled);
        VirtualizingPanel.SetVirtualizationMode(list,VirtualizationMode.Recycling);
        columns.Children.Add(Card(list,4));
        var split=new GridSplitter { Width=6,HorizontalAlignment=HorizontalAlignment.Center,
            Background=Brushes.Transparent,ResizeBehavior=GridResizeBehavior.PreviousAndNext };
        Grid.SetColumn(split,1);
        columns.Children.Add(split);
        var view=new ScrollViewer {VerticalScrollBarVisibility=ScrollBarVisibility.Auto};
        var detail=Card(view,14);
        Grid.SetColumn(detail,2);
        columns.Children.Add(detail);
        page.Children.Add(columns);
        list.SelectionChanged+=delegate{
            var selected=list.SelectedItem as Listing;
            if (selected==null) return;
            view.Content=WorkDetails(selected);
            view.ScrollToTop();
        };
        Action display=delegate {
            hint.Visibility=search.Text.Length==0 ? Visibility.Visible : Visibility.Collapsed;
            var old=list.SelectedItem as Listing;
            string requested=outputs ? fileTarget : jobTarget;
            string key=requested ?? (old==null ? null : old.Key);
            var entries=Listings(outputs).Where(row=>{
                int group=!outputs ? row.Job.Group : WorkIndex.ImageType.IsMatch(row.File) ? 1 :
                    Path.GetExtension(row.File).Equals(".json",StringComparison.OrdinalIgnoreCase) ? 3 : 2;
                return (filter.SelectedIndex==0 || group==filter.SelectedIndex) &&
                    (row+" "+row.Job.Id+" "+row.Job.State+" "+row.File+" "+row.Job.Folder+" "+row.Job.Place)
                    .IndexOf(search.Text.Trim(),StringComparison.CurrentCultureIgnoreCase)>=0;
            }).ToList();
            if (sort.SelectedIndex==1) entries.Reverse();
            if (sort.SelectedIndex==2) entries.Sort((a,b)=>String.Compare(a.Title,b.Title,StringComparison.CurrentCultureIgnoreCase));
            list.ItemsSource=entries;
            note.Text=entries.Count+T(" shown   ·   Session, worker, Art Studio and linked folders"," mục   ·   Phiên, worker, Art Studio và thư mục đã thêm");
            if (index!=null && index.Errors.Count>0)
            {
                note.Text+="   ·   "+index.Errors.Count+T(" read errors"," lỗi đọc");
                note.ToolTip=String.Join("\n",index.Errors);
                note.Foreground=B("Warn");
            }
            else { note.ToolTip=null; note.Foreground=B("Muted"); }
            if (entries.Count==0)
            {
                view.Content=Txt(index==null ? T("Reading history…","Đang đọc lịch sử…") :
                    filter.SelectedIndex!=0 || search.Text.Length>0 ?
                    T("No matches. Try a different filter.","Không có kết quả. Hãy thử bộ lọc khác.") :
                    T("Link a job folder to see reports, browser activity and saved files here.",
                      "Thêm thư mục tác vụ để xem báo cáo, hoạt động trình duyệt và các tệp đã lưu."),14,"Muted");
                return;
            }
            list.SelectedItem=entries.Find(e=>e.Key==key) ?? entries[0];
            if (requested!=null)
            {
                list.ScrollIntoView(list.SelectedItem);
                if (outputs) fileTarget=null; else jobTarget=null;
            }
        };
        page.PreviewKeyDown+=(s,e)=>{
            if (e.Key==Key.F && Keyboard.Modifiers==ModifierKeys.Control)
            {
                search.Focus(); search.SelectAll(); e.Handled=true;
            }
        };
        search.TextChanged+=delegate{display();};
        search.KeyDown+=(s,e)=>{if(e.Key==Key.Escape) {search.Clear(); e.Handled=true;}};
        sort.SelectionChanged+=delegate{display();};
        filter.SelectionChanged+=delegate{display();};
        // Watch the active view between normal shell polls. A fresh launch
        // can be acknowledged before the worker creates its first marker.
        var watch=new System.Windows.Threading.DispatcherTimer { Interval=TimeSpan.FromSeconds(2) };
        watch.Tick+=delegate{
            if (!IsVisible || WindowState==WindowState.Minimized || scanningJobs) return;
            if (RunningCount>0 || sessionJobs.Any(j=>j.State=="STARTED" &&
                (DateTime.Now-j.Updated)<pulse.Interval)) RefreshJobs();
        };
        page.Loaded+=delegate{ watch.Start(); RefreshJobs(); };
        page.Unloaded+=delegate{ watch.Stop(); };
        BindHistory(page,display);
        return page;
    }

    void FileAction(Action action)
    {
        try { action(); }
        catch (Exception e) { Notify(e.Message); }
    }

    async void WorkCommand(WorkItem item,string operation,WrapPanel bar)
    {
        bar.IsEnabled=false;
        try
        {
            var message=await Task.Run(delegate {
                if (item.Source=="Detached")
                {
                    var state=Bundle.Status(item.Folder,item.Id,true);
                    return Convert.ToString(state["status"]);
                }
                if (operation=="export") { Art.Verify(item.Id); return "VERIFIED"; }
                Art.Command(operation,item.Id);
                return "REQUESTED";
            });
            Notify(message=="REQUESTED" ? T("Request sent.","Đã gửi yêu cầu.") : WorkStatus(message));
        }
        catch (Exception e) { Notify(T("Check the latest result. ","Kiểm tra kết quả mới nhất. ")+e.Message); }
        finally { bar.IsEnabled=true; RefreshJobs(); }
    }

    async void PreviewAsset(Image image,TextBlock feedback,string file)
    {
        try
        {
            image.Source=await Task.Run(delegate {
                var bitmap=new BitmapImage();
                if (!WorkIndex.Ordinary(file)) throw new FileNotFoundException();
                using (var stream=File.Open(file,FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete))
                {
                    bitmap.BeginInit();
                    bitmap.StreamSource=stream;
                    bitmap.CacheOption=BitmapCacheOption.OnLoad;
                    bitmap.DecodePixelWidth=700;
                    bitmap.EndInit();
                }
                bitmap.Freeze();
                return bitmap;
            });
            feedback.Visibility=Visibility.Collapsed;
        }
        catch(Exception e) { feedback.Text=T("Preview unavailable.","Không thể xem trước."); feedback.ToolTip=e.Message; }
    }

    async void CheckProduct(WorkItem item,string file,Button button)
    {
        button.IsEnabled=false;
        try
        {
            var match=await Task.Run(delegate {
                if (item.Source=="Art") { Art.Verify(item.Id); return true; }
                using(var stream=File.OpenRead(file))
                    return WorkIndex.Ordinary(file+".sha256") && Zenny.Hash(stream)==File.ReadAllText(file+".sha256");
            });
            Notify(match ? T("File hashes match the receipt.","Mã băm khớp với biên nhận.") :
                T("Receipt missing or file changed.","Thiếu biên nhận hoặc tệp đã thay đổi."));
        }
        catch(Exception e) { Notify(T("Could not verify. ","Không thể xác minh. ")+e.Message); }
        finally { button.IsEnabled=true; }
    }

    FrameworkElement WorkDetails(Listing row)
    {
        var item=row.Job;
        var body=new StackPanel();
        var bar=new WrapPanel();
        Func<string,Action,bool,Button> action=(title,click,primary)=>{
            var b=Btn(title,click,primary);
            b.Margin=new Thickness(0,0,6,7);
            bar.Children.Add(b);
            return b;
        };
        body.Children.Add(Txt(row.Title,19,"Ink",true));
        body.Children.Add(Space(Txt(WorkStatus(item.State)+"   ·   "+item.Updated.ToString("g"),14,WorkTone(item),true),5,12));
        if (row.File!=null)
        {
            string file=row.File;
            if (WorkIndex.ImageType.IsMatch(file))
            {
                var preview=new Image {MaxHeight=245,Stretch=Stretch.Uniform,StretchDirection=StretchDirection.DownOnly};
                var feedback=Txt(T("Loading preview…","Đang tải ảnh…"),13,"Muted");
                body.Children.Add(feedback);
                body.Children.Add(Space(preview,0,10));
                PreviewAsset(preview,feedback,file);
            }
            body.Children.Add(Space(Txt(file,13,"Muted"),0,12));
            if (WorkIndex.ImageType.IsMatch(file) || WorkIndex.DocumentType.IsMatch(file) ||
                Path.GetExtension(file).Equals(".json",StringComparison.OrdinalIgnoreCase))
                action(T("Open","Mở"),()=>FileAction(delegate {
                    if (!WorkIndex.Ordinary(file)) throw new FileNotFoundException();
                    Process.Start(new ProcessStartInfo(file){UseShellExecute=true});
                }),true);
            action(T("Show in folder","Vị trí tệp"),()=>FileAction(delegate{
                Process.Start(new ProcessStartInfo(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"explorer.exe"),
                    "/select,\""+file+"\""){ UseShellExecute=false });
            }),false);
            action(T("Copy path","Sao chép đường dẫn"),()=>FileAction(delegate{
                Clipboard.SetText(file);
                Notify(T("Path copied.","Đã sao chép đường dẫn."));
            }),false);
            action(T("Related job","Tác vụ liên quan"),()=>FollowWork(false,item.Key),false);
            var name=Path.GetFileName(file);
            if (name=="report.pdf" || name=="report.docx" || name=="report.xlsx")
            {
                Button verify=null;
                verify=action(T("Check hash","Đối chiếu mã băm"),()=>CheckProduct(item,file,verify),false);
            }
        }
        if (item.Source=="Art")
        {
            if (item.State=="RUNNING" || item.State=="PAUSED" || item.State=="PAUSE_REQUESTED")
            {
                var resume=item.State!="RUNNING";
                action(resume ? T("Resume","Tiếp tục") : T("Pause","Tạm dừng"),
                    ()=>WorkCommand(item,resume?"resume":"pause",bar),true);
                action(T("Cancel job","Hủy tác vụ"),()=>WorkCommand(item,"cancel",bar),false);
            }
            if (item.State=="EXPORTED")
                action(T("Verify export","Xác minh bản xuất"),()=>WorkCommand(item,"export",bar),true);
        }
        if (item.Source=="Detached" && item.State=="RUNNING")
        {
            body.Children.Add(Space(Txt(T("The current step may finish after a stop request.",
                "Bước hiện tại có thể hoàn tất sau khi yêu cầu dừng."),13,"Muted"),0,10));
            action(T("Request stop","Yêu cầu dừng"),()=>WorkCommand(item,"stop",bar),false);
        }
        if (row.File==null && item.Folder!=null)
        {
            action(T("Open folder","Mở thư mục"),()=>FileAction(delegate {
                if (!Directory.Exists(item.Folder)) throw new DirectoryNotFoundException();
                Process.Start(new ProcessStartInfo(item.Folder){UseShellExecute=true});
            }),false);
            if (item.Source=="Detached" && item.State=="RECONCILE" && item.Name=="Edge")
                action(T("Check receipt…","Đối chiếu biên nhận…"),()=>Legacy(new Dashboard.DetachedDialog()),false);
            if (item.Name=="Report")
                action(T("Inspect or resume…","Kiểm tra hoặc tiếp tục…"),()=>Legacy(new Dashboard.ReportDialog()),false);
        }
        if (bar.Children.Count>0) body.Children.Add(bar);
        string place=item.Place;
        if (String.IsNullOrEmpty(place))
            place=item.Source=="Session" ? T("This session","Phiên này") :
                item.Source=="Child" ? T("Child session","Phiên con") :
                item.Source=="Detached" ? T("Background job","Tác vụ nền") : "";
        if (!String.IsNullOrEmpty(place)) body.Children.Add(Space(Txt(place,14,"Ink",true),8,2));
        if (item.Started!=default(DateTime))
        {
            var elapsed=(item.Active ? DateTime.Now : item.Updated)-item.Started;
            body.Children.Add(Txt(T("Started  ","Bắt đầu  ")+item.Started.ToString("G")+
                (elapsed.TotalSeconds<0 ? "" : "   ·   "+Dashboard.Duration(elapsed.TotalSeconds)),13,"Muted"));
        }
        if (item.Source!="Session")
            body.Children.Add(Space(Txt(item.Folder+"\n"+item.Id,13,"Muted"),4,0));
        if (item.Source=="Detached" && !String.IsNullOrEmpty(item.Details))
        {
            var state=new JavaScriptSerializer().Deserialize<Map>(item.Details);
            foreach (var key in new[]{"phase","effect","error","cleanupCode"})
                if (state.ContainsKey(key))
                    body.Children.Add(Space(Txt(key+"   ·   "+state[key],14,key=="phase"?"Ink":"Warn"),5));
            if (state.ContainsKey("completed") && state.ContainsKey("steps"))
            {
                int n=Convert.ToInt32(state["completed"]), count=Convert.ToInt32(state["steps"]);
                body.Children.Add(Space(Txt(n+" / "+count+T(" steps"," bước"),14,"Ink",true),12,4));
                if (count>0 && n<=count)
                    body.Children.Add(new ProgressBar {Height=5,Minimum=0,Maximum=count,Value=n,Foreground=B("Accent")});
            }
        }
        if (item.Source=="Archive" && item.State=="STOPPED")
            body.Children.Add(Space(Txt(T("Unconfirmed effect. Do not replay.","Chưa xác minh tác động. Không chạy lại."),14,"Warn",true),10));
        if (item.Source=="Archive")
            body.Children.Add(Space(Txt(T("Historical record only. Use Diagnostics to check the archive.",
                "Dữ liệu lưu trữ. Dùng Chẩn đoán để kiểm tra bản lưu."),13,"Muted"),10));
        if (item.State=="RECONCILE" || item.State=="UNVERIFIED")
            body.Children.Add(Space(Txt(T("Check the destination before trying again.",
                "Kiểm tra đích trước khi thử lại."),13,"Warn"),10));
        if (item.Group==2 && item.Files.Count>0)
            body.Children.Add(Space(Txt(T("Status reflects the recorded job. Files may have changed.",
                "Trạng thái ghi nhận lúc chạy. Tệp có thể đã thay đổi."),13,"Muted"),10));
        if (row.File==null && item.Files.Count>0)
        {
            body.Children.Add(Space(Txt(T("Files","Tệp")+"   ·   "+item.Files.Count,14,"Ink",true),14,3));
            foreach(var file in item.Files)
            {
                var b=Btn(Path.GetFileName(file),()=>FollowWork(true,file));
                b.Content=Txt(Path.GetFileName(file),13,"Accent");
                b.HorizontalContentAlignment=HorizontalAlignment.Left;
                b.ToolTip=file;
                body.Children.Add(Space(b,4));
            }
        }
        if (!String.IsNullOrEmpty(item.Details))
        {
            var receipt=new TextBox { IsReadOnly=true,TextWrapping=TextWrapping.Wrap,
                Text=item.Details,FontFamily=new FontFamily("Consolas"),FontSize=13,
                VerticalScrollBarVisibility=ScrollBarVisibility.Auto, MaxHeight=250 };
            AutomationProperties.SetName(receipt,T("Job details","Chi tiết tác vụ"));
            var expand=new Expander { Header=T("Details","Chi tiết")+"   ·   "+item.State,
                Content=Space(receipt,8),IsExpanded=item.State=="FAILED" || item.State=="RECONCILE",
                Foreground=B("Ink") };
            body.Children.Add(Space(expand,14));
        }
        return body;
    }
}
