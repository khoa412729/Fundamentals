using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Controls.Primitives;
using System.Windows.Threading;
using Map = System.Collections.Generic.Dictionary<string,object>;

partial class Workspace
{
    Map observation, snapshot;
    string issue;
    bool healthy, checking, monitoring;
    int revision;
    DateTime? observed;
    readonly Dictionary<string,int[]> clients=new Dictionary<string,int[]>();
    static readonly string[] clientNames={"ChatGPT","Codex","Claude","Desktop Commander"};
    TextBlock headline,subline,leaseLine,clientLine,checkedLine,resourceLine;
    TextBox technical;
    ContentControl inspectLive;
    Image stone;
    TimeSpan lastCpu;
    readonly Stopwatch interval=new Stopwatch();

    string WorkerTitle()
    {
        if(!observed.HasValue) return T("Checking worker…","Đang kiểm tra worker…");
        if(snapshot==null) return Device.Pins()==null?T("Local mode","Chế độ cục bộ"):T("Worker unverified","Chưa xác minh worker");
        var state=Dashboard.Value(Dashboard.Value(snapshot,"health") as Map,"state") as string;
        if(false.Equals(Dashboard.Value(snapshot,"live"))) return state=="STOPPED"?T("Worker stopped","Worker đã dừng"):T("Worker offline","Worker ngoại tuyến");
        if(Dashboard.Seconds(Dashboard.Value(snapshot,"lease_remaining"))<=0) return T("Session expired","Phiên đã hết hạn");
        if(!healthy) return T("Check child session","Cần kiểm tra phiên con");
        return state=="BUSY"?T("Worker busy","Worker đang làm việc"):T("Zenny is ready","Zenny sẵn sàng");
    }
    bool Stopped()
    {
        return false.Equals(Dashboard.Value(snapshot,"live")) &&
            "STOPPED".Equals(Dashboard.Value(Dashboard.Value(snapshot,"health") as Map,"state"));
    }
    string SessionAdvice()
    {
        if(Stopped())
        {
            string reason=Dashboard.Value(Dashboard.Value(snapshot,"health") as Map,"stop_reason") as string;
            return (reason=="FINISH_FLAG"?
                T("The worker received a request to finish.","Worker đã nhận yêu cầu kết thúc."):
                T("The worker has stopped. See details for its last recorded state.","Worker đã dừng. Xem trạng thái cuối trong Chi tiết worker."))+
                T(" Local tools still work. For child tasks, start the Windows child session and press F5.",
                  " Vẫn dùng được công cụ cục bộ. Để chạy tác vụ trong phiên con, hãy mở lại phiên Windows con rồi nhấn F5.");
        }
        if(healthy) return T("The session passed its last check.","Phiên đã qua lần kiểm tra gần nhất.");
        if(!observed.HasValue) return ObservedAt();
        return T("Local tools still work. Check the child session and press F5 before sending it work.",
            "Vẫn dùng được công cụ cục bộ. Kiểm tra phiên con rồi nhấn F5 trước khi giao việc cho phiên này.");
    }
    string CountLabel(string key)
    {
        var n=Dashboard.Value(snapshot,key);
        return n is int && (int)n>=0?n.ToString():"—";
    }
    string ObservedAt()
    {
        return observed.HasValue?T("Checked at ","Đã kiểm tra lúc ")+observed.Value.ToString("HH:mm:ss"):T("Checking…","Đang kiểm tra…");
    }
    void StopObservation()
    {
        monitoring=false; healthy=false; observed=null; snapshot=observation=null;
        revision++; pulse.Stop();
    }
    void Monitor()
    {
        if(closed || testing || !IsLoaded) return;
        bool visible=IsVisible && WindowState!=WindowState.Minimized;
        if(visible==monitoring) return;
        if(visible) { monitoring=true; Poll(); }
        else
        {
            StopObservation();
            if(stone!=null) stone.BeginAnimation(OpacityProperty,null);
            if(RunningCount>0) pulse.Start();
        }
    }
    static int[] FindClients(string name)
    {
        var ids=new List<int>();
        try {
            foreach(var p in Process.GetProcessesByName(name))
                using(p) ids.Add(p.Id);
        } catch(Exception) { return null; }
        return ids.ToArray();
    }
    async void Poll()
    {
        if(closed || testing) return;
        if(!monitoring)
        {
            if(RunningCount>0) RefreshJobs(); else pulse.Stop();
            return;
        }
        if(checking) return;
        checking=true; pulse.Stop(); refresh.IsEnabled=false;
        int token=revision;
        RefreshJobs(); UpdateHealth();
        try
        {
            var runningClients=await Task.Run(()=>clientNames.ToDictionary(n=>n,n=>FindClients(n)));
            if(token!=revision) return;
            clients.Clear();
            foreach(var pair in runningClients) clients[pair.Key]=pair.Value;
            Map next=null;
            string error=null;
            try { next=await Task.Run(()=>Dashboard.ReadAgent(false)); }
            catch(Exception e) { error=e.GetType().Name+" · "+e.Message; }
            if(token!=revision) return;
            observation=next; issue=error;
            snapshot=Dashboard.Value(next,"snapshot") as Map;
            Dashboard.Reliability(next,out healthy);
            observed=DateTime.Now;
        }
        finally
        {
            checking=false; refresh.IsEnabled=true;
            if(monitoring)
            {
                if(token!=revision) Poll();
                else { UpdateHealth(); UpdateTray(); pulse.Start(); }
            }
        }
    }
    void UpdateHealth()
    {
        string title=WorkerTitle();
        if(healthLine!=null) healthLine.Text=compact?"":title;
        if(route=="overview" && headline!=null)
        {
            headline.Text=title;
            headline.Foreground=B(healthy || !observed.HasValue?"Ivory":"Gold");
            subline.Text=snapshot==null?
                T("Native file tools are available.","Có thể dùng các công cụ tệp cục bộ."):
                T("Child session","Phiên con")+"   ·   "+CountLabel("pending_jobs")+T(" pending"," đang chờ")+"   ·   "+
                CountLabel("unresolved_current_jobs")+T(" unresolved"," cần xử lý");
            var lease=Dashboard.Seconds(Dashboard.Value(snapshot,"lease_remaining"));
            leaseLine.Text=lease>0?T("Lease remaining   ","Thời hạn còn lại   ")+Dashboard.Duration(lease):"";
            checkedLine.Text=ObservedAt();
            if(snapshot!=null && !healthy)
                subline.Text=Stopped()?T("Local tools still work. Only child tasks need this session.",
                    "Vẫn dùng được công cụ cục bộ. Chỉ tác vụ trong phiên con cần worker."):T("Review the session in Diagnostics. Local tools remain available.",
                    "Xem phiên trong Chẩn đoán. Vẫn dùng được công cụ cục bộ.");
            clientLine.Text=ClientSummary();
            bool moving=monitoring && SystemParameters.ClientAreaAnimation && (checking || (healthy && "BUSY".Equals(Dashboard.Value(Dashboard.Value(snapshot,"health") as Map,"state"))));
            stone.BeginAnimation(OpacityProperty,moving?new DoubleAnimation(.68,1,TimeSpan.FromSeconds(1.2)) {
                AutoReverse=true,RepeatBehavior=RepeatBehavior.Forever }:null);
        }
        if(inspectLive!=null && (route=="agents" || route=="environments" || route=="diagnostics"))
        {
            if(route=="agents") UpdateClients();
            else inspectLive.Content=LiveInfo(route);
            if(route=="diagnostics" && technical!=null)
            {
                string details=issue ?? (observation==null?T("No worker snapshot","Không có dữ liệu worker"):Zenny.Json(observation));
                if(technical.Text!=details && !technical.IsKeyboardFocusWithin) technical.Text=details;
                Sample();
            }
        }
    }
    string ClientSummary()
    {
        if(clients.Count==0) return T("Checking Windows processes…","Đang kiểm tra tiến trình Windows…");
        string names=String.Join(", ",clients.Where(p=>p.Value!=null && p.Value.Length>0).Select(p=>p.Key));
        return names.Length==0?T("No client processes detected","Chưa thấy tiến trình ứng dụng AI"):names;
    }
    Button Row(string glyph,string title,string detail,Action click=null)
    {
        var b=Btn(title,click??delegate{});
        var line=new DockPanel();
        var symbol=Glyph(glyph,21); symbol.Margin=new Thickness(0,0,15,0);
        line.Children.Add(symbol);
        if(click!=null)
        {
            var arrow=Glyph("\uE76C",13,"Muted"); DockPanel.SetDock(arrow,Dock.Right);
            arrow.Margin=new Thickness(14,0,0,0); line.Children.Add(arrow);
        }
        else { b.Focusable=false; b.IsHitTestVisible=false; }
        line.Children.Add(Stack(Txt(title,15,"Ink",true),Space(Txt(detail,13,"Muted"),3)));
        b.Content=line; b.HorizontalContentAlignment=HorizontalAlignment.Stretch;
        b.BorderThickness=new Thickness(0); b.Background=Brushes.Transparent;
        b.Padding=new Thickness(14,11,14,11);
        System.Windows.Automation.AutomationProperties.SetHelpText(b,detail);
        return b;
    }
    FrameworkElement Section(string label,FrameworkElement child,string link=null)
    {
        var title=Txt(label,17,"Ink",true);
        FrameworkElement header=title;
        if(link!=null)
        {
            var button=Btn(T("View all","Xem tất cả"),()=>Go(link));
            System.Windows.Automation.AutomationProperties.SetName(button,T("View all ","Xem tất cả ")+label);
            button.BorderThickness=new Thickness(0); button.Background=Brushes.Transparent;
            button.Foreground=B("Accent"); button.Padding=new Thickness(9,3,9,3); button.MinHeight=30;
            header=Ends(title,button);
        }
        return Stack(Space(header,17,8),child);
    }
    FrameworkElement Overview()
    {
        headline=Txt("",24,"Ivory",true); subline=Txt("",14,"Mint"); leaseLine=Txt("",13,"Mint");
        checkedLine=Txt("",12,"Mint"); clientLine=Txt("",14,"Muted");
        var hero=new DockPanel();
        var orb=new Grid {Width=116,Height=116,Margin=new Thickness(0,0,20,0)};
        foreach(int diameter in new[]{114,98})
            orb.Children.Add(new System.Windows.Shapes.Ellipse {Width=diameter,Height=diameter,Stroke=B("Crystal"),Opacity=.28});
        stone=Pearl(82); orb.Children.Add(stone); hero.Children.Add(orb);
        var more=Plain(T("Worker diagnostics","Chẩn đoán worker"),"\uE76C",()=>Go("diagnostics"));
        more.Content=Glyph("\uE76C",16,"Ivory"); more.VerticalAlignment=VerticalAlignment.Center;
        DockPanel.SetDock(more,Dock.Right); hero.Children.Add(more);
        var metrics=Stack(leaseLine,Space(checkedLine,6));
        metrics.VerticalAlignment=VerticalAlignment.Center;
        metrics.Margin=new Thickness(12,0,12,0); DockPanel.SetDock(metrics,Dock.Right); hero.Children.Add(metrics);
        var description=Stack(Txt(T("WINDOWS  /  LOCAL WORKER","WINDOWS  /  WORKER CỤC BỘ"),12,"Crystal",true),
            Space(headline,4,6),subline);
        description.VerticalAlignment=VerticalAlignment.Center;
        hero.Children.Add(description);
        var banner=Card(hero,0);
        banner.Background=B("Jade"); banner.BorderThickness=new Thickness(0);
        banner.Padding=new Thickness(21,13,11,13);
        var quick=new UniformGrid {Columns=4, Margin=new Thickness(-5,0,-5,0)};
        string[] names={T("Export reports","Xuất báo cáo"),T("Copy file","Sao chép tệp"),T("Browser","Trình duyệt"),"Art Studio"};
        string[] symbols={"\uE9F9","\uE8C8","\uE774","\uE790"};
        string[] ids={"report","copy","browser","art"};
        for(int i=0;i<ids.Length;i++)
        {
            string id=ids[i];
            var b=Btn(names[i],()=>LaunchTool(id),false,symbols[i]);
            b.MinHeight=54; b.Margin=new Thickness(5,0,5,0); quick.Children.Add(b);
        }
        var recent=new UniformGrid {Columns=2,Rows=1,Margin=new Thickness(-6,0,-6,0)};
        foreach(bool outputs in new[]{false,true})
        {
            var content=Card(Recent(outputs),7); content.MinHeight=96;
            var group=Section(outputs?T("Recent outputs","Kết quả gần đây"):T("Recent activity","Hoạt động gần đây"),content,outputs?"outputs":"jobs");
            group.Margin=new Thickness(6,0,6,0); recent.Children.Add(group);
        }
        var clientButton=Btn(T("Inspect detected apps","Xem ứng dụng đã phát hiện"),()=>Go("agents"));
        clientButton.HorizontalContentAlignment=HorizontalAlignment.Stretch;
        var clientsRow=new DockPanel();
        var label=Txt(T("Detected apps","Ứng dụng đã phát hiện"),14,"Ink",true);
        label.Margin=new Thickness(0,0,18,0); clientsRow.Children.Add(label);
        clientsRow.Children.Add(Ends(clientLine,Glyph("\uE76C",13,"Muted")));
        clientButton.Content=clientsRow; clientButton.Padding=new Thickness(16,12,16,12);
        var page=Stack(banner,Section(T("Quick actions","Thao tác nhanh"),quick,"tools"),recent,Space(clientButton,18));
        page.SizeChanged+=delegate {
            bool narrow=page.ActualWidth<720;
            quick.Columns=narrow?2:4;
            foreach(Button b in quick.Children) b.Margin=new Thickness(5,narrow?4:0,5,narrow?4:0);
            recent.Rows=narrow?2:1; recent.Columns=narrow?1:2;
            if(narrow && metrics.Parent==hero) { hero.Children.Remove(metrics); metrics.Margin=new Thickness(0,7,0,0); description.Children.Add(metrics); }
            if(!narrow && metrics.Parent==description) { description.Children.Remove(metrics); metrics.Margin=new Thickness(12,0,12,0); hero.Children.Insert(2,metrics); }
        };
        return Scroll(page);
    }
    void Sample()
    {
        using(var p=Process.GetCurrentProcess())
        {
            var cpu=p.TotalProcessorTime;
            string value=interval.ElapsedMilliseconds==0?"…":((cpu-lastCpu).TotalMilliseconds/(interval.Elapsed.TotalMilliseconds*Environment.ProcessorCount)).ToString("P1");
            resourceLine.Text=String.Format("Zenny Harness  {0}     ·     PID  {1}     ·     CPU  {2}     ·     {3:N1} MiB",Zenny.Version,p.Id,value,p.WorkingSet64/1048576.0);
            if(interval.ElapsedMilliseconds>=1000 || !interval.IsRunning) { lastCpu=cpu; interval.Restart(); }
        }
    }
    readonly Dictionary<string,TextBlock> appLabels=new Dictionary<string,TextBlock>();
    TextBlock pidText;
    void UpdateClients()
    {
        var details=new List<string>();
        foreach(var pair in appLabels)
        {
            int[] ids;
            bool known=clients.TryGetValue(pair.Key,out ids) && ids!=null;
            pair.Value.Text=!known?T("Unverified","Chưa xác minh"):ids.Length==0?T("No process seen","Chưa thấy tiến trình"):
                T("Open","Đang mở")+"  ·  "+ids.Length+T(ids.Length==1?" process":" processes"," tiến trình");
            if(known && ids.Length>0) details.Add(pair.Key+"  ·  PID "+String.Join(", ",ids));
        }
        if(pidText!=null) pidText.Text=details.Count==0?ClientSummary():String.Join("\n",details);
    }

    FrameworkElement AgentPanel()
    {
        appLabels.Clear();
        var apps=Stack();
        foreach(var name in clientNames)
        {
            var label=Txt("",13,"Muted");
            appLabels[name]=label;
            apps.Children.Add(Space(Ends(Txt(name,14,"Ink",true),label),5,5));
        }
        pidText=Txt("",13,"Muted");
        apps.Children.Add(Space(new Expander {Header=T("Process details","Chi tiết tiến trình"),
            Foreground=B("Ink"),Content=Space(pidText,8)},7));
        var tasks=Stack();
        BindHistory(tasks,delegate {
            tasks.Children.Clear();
            var jobs=WorkHistory.ToList();
            var linked=jobs.Where(j=>j.Client!=null).OrderByDescending(j=>j.Active).ToList();
            if(linked.Count==0)
                tasks.Children.Add(Space(Txt(T("No tracked job has an MCP client label. An open app alone does not identify who started a job.",
                    "Chưa có tác vụ nào ghi nhận tên ứng dụng gửi qua MCP. Chỉ biết ứng dụng đang mở thì chưa đủ để xác định ai giao việc."),14,"Muted"),5,8));
            foreach(var job in linked)
                tasks.Children.Add(Row("\uE716",job.Client+"  ·  "+WorkName(job),
                    WorkStatus(job.State)+T("  ·  MCP client name (self-reported)","  ·  Tên ứng dụng do máy khách MCP khai báo"),
                    ()=>FollowWork(false,job.Key)));
            var other=jobs.Where(j=>j.Client==null && j.Active).ToList();
            if(other.Count>0)
            {
                tasks.Children.Add(Space(Txt(T("Active jobs without a client label","Đang chạy, chưa rõ ứng dụng gửi"),14,"Ink",true),6));
                foreach(var job in other)
                    tasks.Children.Add(Row("\uE823",WorkName(job),WorkStatus(job.State),()=>FollowWork(false,job.Key)));
            }
            else if(!jobs.Any(j=>j.Active))
                tasks.Children.Add(Txt(index==null?T("Checking jobs…","Đang kiểm tra tác vụ…"):
                    T("No active job observed in the tracked folders.","Chưa thấy tác vụ đang chạy trong các thư mục theo dõi."),13,"Muted"));
        });
        var panel=Stack(Ends(Txt(T("Tracked jobs","Tác vụ theo dõi"),16,"Ink",true),
                Btn(T("View jobs","Xem tiến trình"),ShowAllJobs,false,"\uE8FD")),
            Space(Card(tasks,14),10),Section(T("Windows apps","Ứng dụng trên Windows"),Card(apps,15)),
            Space(Txt(T("Process counts do not verify sign-in or a connection to Harness.",
                "Số tiến trình không xác nhận đăng nhập hoặc kết nối với Harness."),13,"Muted"),9),
            Space(Row("\uE968","MCP · Zenny Harness",T("Open the agent guide","Mở tài liệu tác nhân"),()=>LaunchTool("guide")),10));
        UpdateClients();
        return panel;
    }
    FrameworkElement LiveInfo(string page)
    {
        var rows=Stack();
        {
            rows.Children.Add(Row("\uE7F4",page=="diagnostics"?T("Recheck child session","Kiểm tra lại phiên con"):T("Windows child session","Phiên Windows con"),
                WorkerTitle()+"   ·   "+ObservedAt()+"\n"+SessionAdvice(),
                page=="diagnostics"?(Action)Poll:()=>Go("diagnostics")));
            if(page=="diagnostics" && snapshot!=null)
            {
                double age=Dashboard.Seconds(Dashboard.Value(snapshot,"heartbeat_age"));
                double lease=Dashboard.Seconds(Dashboard.Value(snapshot,"lease_remaining"));
                rows.Children.Add(Row("\uE9D9",T("Current child queue","Hàng đợi phiên con hiện tại"),
                    (Stopped()?"":T("Heartbeat age ","Tuổi tín hiệu ")+(age>=0?Dashboard.Duration(age):"—")+
                    T("   ·   Lease ","   ·   Thời hạn ")+(lease>=0?Dashboard.Duration(lease):"—")+"\n")+
                    CountLabel("pending_jobs")+T(" pending"," đang chờ")+"   ·   "+CountLabel("unresolved_current_jobs")+T(" unresolved"," cần xử lý")));
            }
            if(page=="environments")
            {
                rows.Children.Add(Row("\uE770",T("Current desktop","Màn hình nền hiện tại"),T("Observe an app window in this session.","Quan sát cửa sổ trong phiên này."),()=>LaunchTool("window")));
                rows.Children.Add(Row("\uE774",T("Headless Edge","Edge không giao diện"),T("Separate browser profile. Uses the current Windows account.","Hồ sơ trình duyệt riêng. Dùng chung tài khoản Windows."),()=>LaunchTool("browser")));
                rows.Children.Add(Row("\uE8B9",T("Separate desktop","Màn hình nền riêng"),T("Separate windows on this account. Files and permissions are shared.","Cửa sổ riêng trên cùng tài khoản. Dùng chung tệp và quyền."),()=>LaunchTool("batch")));
                rows.Children.Add(Row("\uE823",T("Background work","Tác vụ chạy nền"),T("Inspect jobs and their recorded execution environments.","Xem tác vụ và môi trường thực thi đã ghi nhận."),ShowAllJobs));
            }
        }
        return Card(rows,5);
    }
    FrameworkElement Inspector(string page)
    {
        inspectLive=new ContentControl {HorizontalContentAlignment=HorizontalAlignment.Stretch};
        var list=Stack(inspectLive);
        if(page=="agents") inspectLive.Content=AgentPanel();
        if(page=="diagnostics")
        {
            resourceLine=Txt("",14,"Muted");
            list.Children.Add(Space(resourceLine,14));
            technical=new TextBox {IsReadOnly=true,TextWrapping=TextWrapping.Wrap,MaxHeight=245,VerticalScrollBarVisibility=ScrollBarVisibility.Auto};
            System.Windows.Automation.AutomationProperties.SetName(technical,T("Worker details","Chi tiết worker"));
            list.Children.Add(Space(new Expander {Header=T("Worker details","Chi tiết worker"), Foreground=B("Ink"), Content=Space(technical,8)},14));
            var read=Btn(T("Check archived receipts","Kiểm tra biên nhận lưu trữ"),ReadArchive,false,"\uE8A5");
            archiveResult=Stack(); archiveButton=read;
            list.Children.Add(Section(T("Archived work","Lịch sử lưu trữ"),Stack(read,archiveResult)));
            if(archiveLoaded) ShowArchive();
            list.Children.Add(Space(Txt(T("An absent receipt needs review. Check the destination before repeating a write.",
                "Nếu thiếu biên nhận, hãy kiểm tra đích trước khi ghi lại."),13,"Muted"),9));
            list.Children.Add(Space(Btn(T("Inspect background jobs","Kiểm tra tác vụ nền"),()=>LaunchTool("receipts")),12));
        }
        return Scroll(list);
    }
    Button archiveButton;
    StackPanel archiveResult;
    Map archiveData;
    bool archiveLoaded,archiveChecking;
    string ArchiveLabel(string key)
    {
        switch(key)
        {
            case "STOPPED_UNCONFIRMED_NO_RETRY": return T("Stopped, unconfirmed. Do not retry.","Đã dừng, chưa xác minh. Không chạy lại.");
            case "COPY_MATCHES_RECEIPT": return T("Archived copy matches its receipt","Bản sao lưu trữ khớp biên nhận");
            case "RECEIPT_ONLY": return T("Receipt only","Chỉ có biên nhận");
            case "REQUEST_ONLY": return T("Missing receipt","Thiếu biên nhận");
            case "UNAVAILABLE": return T("Archived data unavailable","Không đọc được dữ liệu lưu trữ");
            case "MISMATCH": return T("Mismatched evidence","Dữ liệu không khớp");
            default: return T("Needs review","Cần kiểm tra thêm");
        }
    }
    void ShowArchive()
    {
        archiveButton.IsEnabled=!archiveChecking;
        var panel=archiveResult;
        panel.Children.Clear();
        var counts=Dashboard.Value(archiveData,"counts") as Map;
        if(archiveChecking || counts==null || counts.Count==0)
        {
            panel.Children.Add(Space(Txt(archiveChecking?T("Checking…","Đang kiểm tra…"):
                counts==null?T("Archive unavailable","Kho lưu trữ không khả dụng"):
                T("No archived jobs","Chưa có tác vụ lưu trữ")),10));
            return;
        }
        foreach(var pair in counts.OrderByDescending(x=>x.Key=="STOPPED_UNCONFIRMED_NO_RETRY"))
        {
            string label=pair.Value+"  ·  "+ArchiveLabel(pair.Key);
            if(pair.Key=="STOPPED_UNCONFIRMED_NO_RETRY" && !0.Equals(pair.Value))
                panel.Children.Add(Space(Row("\uE7BA",T("View stopped jobs","Xem tác vụ đã dừng"),label,ShowStoppedArchive),5));
            else panel.Children.Add(Space(Txt(label),7));
        }
        panel.Children.Add(Space(new Expander {Header=T("Receipt details","Chi tiết biên nhận"),Foreground=B("Ink"),
            Content=Space(Txt(Zenny.Json(archiveData),13,"Muted"),8)},10));
    }
    async void ReadArchive()
    {
        if(archiveChecking) return;
        archiveLoaded=archiveChecking=true;
        ShowArchive();
        try { archiveData=await Task.Run(()=>Dashboard.ReadAgent(true)); }
        catch(Exception) { archiveData=null; }
        finally
        {
            archiveChecking=false;
            if(!closed && route=="diagnostics") ShowArchive();
        }
    }

    FrameworkElement Settings()
    {
        var list=Stack();
        var mode=Pref("Theme","system");
        var themes=new WrapPanel();
        foreach(string key in new[]{"system","light","dark"})
        {
            var b=Btn(key=="dark"?T("Dark","Tối"):key=="light"?T("Light","Sáng"):T("System","Hệ thống"),
                delegate { Save("Theme",key); Rebuild(); },mode==key);
            b.Margin=new Thickness(0,3,8,3); themes.Children.Add(b);
        }
        var langs=new WrapPanel();
        foreach(string key in new[]{"vi","en"})
        {
            var b=Btn(key=="vi"?"Tiếng Việt":"English",delegate { Save("Language",key); Rebuild(); },vietnamese==(key=="vi"));
            b.Margin=new Thickness(0,3,8,3); langs.Children.Add(b);
        }
        list.Children.Add(Section(T("Appearance","Giao diện"),Card(Stack(themes,Space(langs,12)))));
        var close=new CheckBox {Content=T("Hide to tray when closing the window","Ẩn xuống khay khi đóng cửa sổ"), IsChecked=Pref("CloseTray")=="1"};
        close.Click+=delegate { Save("CloseTray",close.IsChecked==true?"1":"0"); };
        var alerts=new CheckBox {Content=T("Show notifications in the tray","Hiện thông báo trong khay hệ thống"),IsChecked=Pref("Alerts","1")=="1"};
        alerts.Click+=delegate { Save("Alerts",alerts.IsChecked==true?"1":"0"); };
        list.Children.Add(Section(T("Background","Chạy nền"),Card(Stack(close,Space(alerts,14),
            Space(Txt(T("Exiting closes the dashboard and tool windows. Detached workers continue independently.",
                "Thoát sẽ đóng bảng điều khiển và cửa sổ công cụ. Worker độc lập vẫn tiếp tục chạy."),13,"Muted"),12)))));
        list.Children.Add(Section(T("Keyboard","Bàn phím"),Card(Txt(T("Ctrl + K   Commands     ·     F5   Refresh     ·     Alt + 1–8   Navigate",
            "Ctrl + K   Mở bảng lệnh     ·     F5   Làm mới     ·     Alt + 1–8   Chuyển trang")))));
        list.Children.Add(Space(Txt("Zenny Harness  "+Zenny.Version+"   ·   Windows   ·   Personal AI OS",13,"Muted"),22));
        return Scroll(list);
    }
}
