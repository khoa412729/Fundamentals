using System;
using System.Collections.Generic;
using System.IO;
using System.Globalization;
using System.Text;
using System.Linq;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Forms = System.Windows.Forms;

partial class Workspace : Window
{
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr hwnd,int attribute,ref int value,int size);
    static readonly string[] routes={"overview","jobs","tools","agents","environments","outputs","diagnostics","settings"};
    static readonly string[] icons={"\uE80F","\uE8FD","\uE821","\uE716","\uE7F4","\uE8B7","\uE9D9","\uE713"};
    static readonly string[] english={"Overview","Jobs","Toolbox","AI agents","Environments","Outputs","Diagnostics","Settings"};
    static readonly string[] vietnam={"Tổng quan","Tiến trình","Công cụ","Tác nhân AI","Môi trường","Kết quả","Chẩn đoán","Cài đặt"};
    string LabelAt(int i) { return vietnamese?vietnam[i]:english[i]; }
    readonly bool testing;
    string route="overview";
    bool compact,shortRail,closed,exitRequested;
    readonly ContentControl body=new ContentControl {HorizontalContentAlignment=HorizontalAlignment.Stretch, VerticalContentAlignment=VerticalAlignment.Stretch};
    readonly DispatcherTimer pulse=new DispatcherTimer {Interval=TimeSpan.FromSeconds(15)};
    readonly DispatcherTimer notice=new DispatcherTimer {Interval=TimeSpan.FromSeconds(6)};
    Forms.NotifyIcon tray;
    Button running,refresh;
    TextBlock heading,healthLine,noticeText;
    Border toast;
    Grid shell;
    StackPanel nav,foot;
    ColumnDefinition rail;
    readonly List<Button> links=new List<Button>();

    static Application Boot()
    {
        var app=new Application {ShutdownMode=ShutdownMode.OnMainWindowClose};
        using(var stream=Asset("Workspace.xaml"))
            app.Resources=(ResourceDictionary)XamlReader.Load(stream);
        return app;
    }
    internal static void Start(bool hidden)
    {
        var app=Boot();
        var main=new Workspace(false);
        app.MainWindow=main;
        if(hidden) main.HideToTray(); else main.Show();
        app.Run();
    }
    internal static object RenderCheck()
    {
        var app=Boot();
        var main=new Workspace(true);
        var handle=new WindowInteropHelper(main).EnsureHandle();
        var size=new Size(1060,720);
        main.shell.Measure(size);
        main.shell.Arrange(new Rect(size));
        main.shell.UpdateLayout();
        var bmp=new RenderTargetBitmap(1060,720,96,96,PixelFormats.Pbgra32);
        bmp.Render(main.shell);
        foreach(string page in routes.Skip(1))
        {
            main.Go(page);
            main.shell.Measure(new Size(710,470));
            main.shell.Arrange(new Rect(0,0,710,470));
            main.shell.UpdateLayout();
            bmp.Render(main.shell);
        }
        main.MaterialTool();
        var result=new { status="RENDERED", pages=routes.Length, controls=main.links.Count, dpi=Dashboard.WindowDpi(handle),perMonitorV2=Dashboard.NativeDpi(handle) };
        main.Close();
        app.Shutdown();
        return result;
    }

    Workspace(bool check)
    {
        testing=check;
        Title="Zenny Harness";
        FontFamily=new FontFamily("Segoe UI Variable Text, Segoe UI");
        FontSize=14;
        UseLayoutRounding=true;
        TextOptions.SetTextFormattingMode(this,TextFormattingMode.Display);
        using(var stream=Asset("Pearl.ico"))
            pearl=BitmapDecoder.Create(stream,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad).Frames.OrderByDescending(x=>x.PixelWidth).First();
        Icon=pearl;
        var area=SystemParameters.WorkArea;
        MinWidth=Math.Min(660,area.Width); MinHeight=Math.Min(465,area.Height);
        Width=Math.Min(area.Width,ReadDimension("Width",1120));
        Height=Math.Min(area.Height,ReadDimension("Height",760));
        WindowStartupLocation=WindowStartupLocation.CenterScreen;
        if(Pref("Max")=="1") WindowState=WindowState.Maximized;
        Theme(); BuildShell();
        if(check) return;
        pulse.Tick+=delegate { Poll(); };
        notice.Tick+=delegate { notice.Stop(); toast.Visibility=Visibility.Collapsed; };
        Loaded+=delegate { Theme(); Monitor(); };
        IsVisibleChanged+=delegate { Monitor(); };
        StateChanged+=delegate { Monitor(); };
        SizeChanged+=delegate {
            if(compact!=Compact() || shortRail!=ShortRail()) LayoutRail();
        };
        Activated+=delegate {
            if(Pref("Theme","system")=="system" && SystemDark()!=dark) Rebuild();
        };
        PreviewKeyDown+=Shortcuts;
        Closing+=delegate(object sender,System.ComponentModel.CancelEventArgs e) {
            if(!exitRequested && Pref("CloseTray")=="1") { e.Cancel=true; HideToTray(); return; }
            if(activeTools>0)
            {
                e.Cancel=true; exitRequested=false;
                Restore();
                Notify(T("A tool is busy. Hide to tray or wait for it to finish.","Công cụ đang chạy. Hãy ẩn xuống khay hoặc chờ hoàn tất."));
                return;
            }
            if(WindowState!=WindowState.Minimized)
            {
                Save("Max",WindowState==WindowState.Maximized?"1":"0");
                if(RestoreBounds.Width>0) { Save("Width",((int)RestoreBounds.Width).ToString()); Save("Height",((int)RestoreBounds.Height).ToString()); }
            }
        };
        Closed+=delegate {
            closed=true; pulse.Stop(); notice.Stop(); StopObservation();
            if(tray!=null) { tray.Visible=false; tray.ContextMenuStrip.Dispose(); tray.Dispose(); }
        };
    }
    double ReadDimension(string key,int fallback)
    {
        int n; return int.TryParse(Pref(key),out n) && n>0?n:fallback;
    }
    void Rebuild()
    {
        Theme(); BuildShell(); UpdateTray();
    }
    void BuildShell()
    {
        body.Content=null;
        var old=body.Parent as DockPanel;
        if(old!=null) old.Children.Remove(body);
        shell=new Grid();
        Content=shell;
        rail=new ColumnDefinition();
        shell.ColumnDefinitions.Add(rail); shell.ColumnDefinitions.Add(new ColumnDefinition());
        var side=new DockPanel { Background=B("Rail"), Margin=new Thickness(0) };
        shell.Children.Add(side);
        foot=Stack(); DockPanel.SetDock(foot,Dock.Bottom);
        nav=Stack(); side.Children.Add(foot); side.Children.Add(Scroll(nav));
        var panel=new DockPanel {Margin=new Thickness(24,14,24,20)};
        Grid.SetColumn(panel,1); shell.Children.Add(panel);
        var top=new DockPanel {Margin=new Thickness(0,0,0,14)};
        DockPanel.SetDock(top,Dock.Top); panel.Children.Add(top);
        var actions=new StackPanel {Orientation=Orientation.Horizontal,VerticalAlignment=VerticalAlignment.Center};
        DockPanel.SetDock(actions,Dock.Right); top.Children.Add(actions);
        var palette=Btn("Ctrl + K",Palette,false,"\uE721");
        palette.ToolTip=T("Find a page or action","Tìm trang hoặc thao tác");
        AutomationProperties.SetName(palette,(string)palette.ToolTip);
        palette.Margin=new Thickness(0,0,8,0); actions.Children.Add(palette);
        refresh=Plain(T("Refresh · F5","Làm mới · F5"),"\uE72C",Poll);
        actions.Children.Add(refresh);
        actions.Children.Add(Plain(T("Hide to tray","Ẩn xuống khay hệ thống"),"\uE921",HideToTray));
        heading=Txt("",26,"Ink",true); top.Children.Add(heading);
        running=Btn("",()=>Go("jobs"));
        running.Margin=new Thickness(0,0,0,12); running.Background=B("Tint");
        DockPanel.SetDock(running,Dock.Top); panel.Children.Add(running);
        panel.Children.Add(body);
        noticeText=Txt("",14,"OnAccent",true);
        toast=new Border {Background=B("Accent"),CornerRadius=new CornerRadius(8),Padding=new Thickness(18,12,18,12),
            VerticalAlignment=VerticalAlignment.Bottom,HorizontalAlignment=HorizontalAlignment.Center, Margin=new Thickness(16),
            Visibility=Visibility.Collapsed,Child=noticeText,IsHitTestVisible=false};
        Grid.SetColumn(toast,1); shell.Children.Add(toast);
        LayoutRail(); Go(route); JobsChanged();
    }
    bool Compact() { return (ActualWidth>0?ActualWidth:Width)<960 || Pref("Compact")=="1"; }
    bool ShortRail() { return (ActualHeight>0?ActualHeight:Height)<600; }
    void LayoutRail()
    {
        compact=Compact(); shortRail=ShortRail();
        nav.Children.Clear(); foot.Children.Clear(); links.Clear();
        rail.Width=new GridLength(compact?68:211);
        var brand=new StackPanel { Orientation=Orientation.Horizontal, Margin=new Thickness(compact?16:20,shortRail?8:19,0,shortRail?9:23)};
        brand.Children.Add(Pearl(35));
        if(!compact)
        {
            var title=Txt("Zenny Harness",18,"Ink",true); title.Margin=new Thickness(9,0,0,0); brand.Children.Add(Stack(title, new TextBlock {Text="v"+Zenny.Version, Margin=new Thickness(10,1,0,0), FontSize=12, Foreground=B("Muted")}));
        }
        nav.Children.Add(brand);
        for(int i=0;i<routes.Length;i++)
        {
            int index=i;
            var b=Btn(LabelAt(i),()=>Go(routes[index]));
            var hint=new ToolTip {Content=LabelAt(i)+"   Alt+"+(i+1), PlacementTarget=b,
                Placement=System.Windows.Controls.Primitives.PlacementMode.Right};
            b.ToolTip=hint;
            b.GotKeyboardFocus+=delegate { if(compact && !b.IsMouseOver) hint.IsOpen=true; };
            b.LostKeyboardFocus+=delegate { hint.IsOpen=false; };
            b.Unloaded+=delegate { hint.IsOpen=false; };
            b.Margin=new Thickness(compact?6:10,1,compact?6:10,1);
            b.Padding=new Thickness(0); b.MinHeight=shortRail?36:44;
            b.HorizontalContentAlignment=HorizontalAlignment.Stretch;
            links.Add(b); (i>=6?foot:nav).Children.Add(b);
        }
        healthLine=Txt("",12,"Muted",true);
        bool narrow=(ActualWidth>0?ActualWidth:Width)<960;
        var status=Ends(healthLine,Plain(narrow?T("Choose page","Chọn trang"):T("Collapse or expand navigation","Thu gọn hoặc mở rộng thanh điều hướng"),"\uE700",delegate {
            if(narrow) { Palette(); return; }
            Save("Compact",Pref("Compact")=="1"?"0":"1"); LayoutRail();
        }));
        status.Margin=new Thickness(compact?14:21,shortRail?2:7,10,shortRail?2:10); foot.Children.Add(status);
        Highlight(); UpdateHealth();
    }
    void Highlight()
    {
        for(int i=0;i<links.Count;i++)
        {
            var b=links[i]; bool selected=routes[i]==route;
            b.Background=selected?B("Tint"):Brushes.Transparent;
            b.BorderThickness=new Thickness(0);
            var s=new DockPanel();
            s.Children.Add(new Border {Width=3,Height=21,Background=selected?B("Accent"):Brushes.Transparent,CornerRadius=new CornerRadius(2)});
            var icon=Glyph(icons[i],18,selected?"Accent":"Muted");
            icon.Margin=compact?new Thickness(0,0,3,0):new Thickness(11,0,12,0);
            if(compact) icon.HorizontalAlignment=HorizontalAlignment.Center;
            s.Children.Add(icon);
            if(!compact) s.Children.Add(Txt(LabelAt(i),14,selected?"Accent":"Ink",selected));
            b.Content=s;
            AutomationProperties.SetItemStatus(b,selected?T("Selected","Đang chọn"):"");
        }
    }
    void Go(string page)
    {
        if(!routes.Contains(page)) return;
        route=page; heading.Text=LabelAt(Array.IndexOf(routes,page));
        Highlight();
        switch(page)
        {
            case "overview": body.Content=Overview(); break;
            case "jobs": case "outputs": body.Content=JobsPage(page=="outputs"); break;
            case "tools": body.Content=ToolsPage(); break;
            case "settings": body.Content=Settings(); break;
            default: body.Content=Inspector(page); break;
        }
        UpdateHealth(); JobsChanged();
    }
    void Notify(string message)
    {
        if(closed) return;
        noticeText.Text=message; toast.Visibility=Visibility.Visible;
        notice.Stop(); notice.Start();
        if(!IsVisible && tray!=null && Pref("Alerts","1")=="1")
            tray.ShowBalloonTip(4000,Title,message,Forms.ToolTipIcon.Info);
    }
    void JobsChanged()
    {
        if(closed) return;
        if(!monitoring && RunningCount>0 && !testing) pulse.Start();
        string text=RunningCount+T(" active · View jobs"," đang hoạt động · Xem tiến trình");
        running.Content=text;
        AutomationProperties.SetName(running,text);
        running.Visibility=RunningCount>0 && route!="jobs"?Visibility.Visible:Visibility.Collapsed;
        UpdateTray();
    }
    void Shortcuts(object sender,KeyEventArgs e)
    {
        int index=(int)e.SystemKey-(int)Key.D1;
        if(Keyboard.Modifiers==ModifierKeys.Alt && index>=0 && index<routes.Length) Go(routes[index]);
        else if(e.Key==Key.K && Keyboard.Modifiers==ModifierKeys.Control) Palette();
        else if(e.Key==Key.F5) Poll();
        else return;
        e.Handled=true;
    }
    static string FoldSearch(string text)
    {
        var value=new StringBuilder();
        foreach(char c in (text??"").Normalize(NormalizationForm.FormD))
        {
            if(CharUnicodeInfo.GetUnicodeCategory(c)==UnicodeCategory.NonSpacingMark) continue;
            value.Append(c=='Đ'||c=='đ'?'d':Char.ToLowerInvariant(c));
        }
        return value.ToString();
    }
    static bool Matches(string haystack,string query)
    {
        if(String.IsNullOrWhiteSpace(query)) return true;
        string folded=FoldSearch(haystack);
        return FoldSearch(query).Split((char[])null,StringSplitOptions.RemoveEmptyEntries)
            .All(part=>folded.IndexOf(part,StringComparison.Ordinal)>=0);
    }

    void Palette()
    {
        var dialog=new Window { Owner=this,WindowStartupLocation=WindowStartupLocation.CenterOwner,ShowInTaskbar=false,
            Title=T("Commands","Lệnh"),Width=530,Height=Math.Min(498,SystemParameters.WorkArea.Height),
            MinWidth=335,MinHeight=255,Background=B("Canvas"),FontFamily=FontFamily,FontSize=14};
        var search=new TextBox();
        AutomationProperties.SetName(search,T("Search commands","Tìm lệnh"));
        var list=new ListBox { Margin=new Thickness(0,10,0,0) };
        AutomationProperties.SetName(list,T("Pages and tools","Trang và công cụ"));
        var commands=new List<Tuple<string,string,string,Action>>();
        for(int i=0;i<routes.Length;i++)
        {
            int j=i;
            commands.Add(Tuple.Create(LabelAt(i),"Alt+"+(i+1),english[i]+" "+vietnam[i]+" Alt+"+(i+1),(Action)(()=>Go(routes[j]))));
        }
        foreach(var tool in ToolCatalog())
            commands.Add(Tuple.Create(tool.Title,tool.Category,tool.Keywords,(Action)(()=>LaunchTool(tool.Id))));
        commands.Add(Tuple.Create(T("Hide to tray","Ẩn xuống khay"),"","Hide to tray Ẩn xuống khay",(Action)HideToTray));
        var empty=Stack(Space(Txt(T("No matching page or tool","Không tìm thấy trang hoặc công cụ"),16,"Ink",true),24,6),
            Txt(T("Try a shorter name, such as Excel or PDF.","Thử tên ngắn hơn như Excel hoặc PDF."),14,"Muted"),
            Space(Btn(T("Browse all tools","Xem tất cả công cụ"),delegate { dialog.Close(); toolQuery=""; Go("tools"); }),18));
        Action filter=delegate {
            list.Items.Clear();
            string query=search.Text.Trim();
            foreach(var cmd in commands.Where(c=>Matches(c.Item3,query))
                .OrderBy(c=>query.Length==0 || Matches(c.Item1,query)?0:1))
            {
                var row=new ListBoxItem {Content=Ends(Txt(cmd.Item1),Txt(cmd.Item2,12,"Muted")),Tag=cmd.Item4,
                    Padding=new Thickness(12,9,12,9)};
                AutomationProperties.SetName(row,cmd.Item1);
                row.MouseLeftButtonUp+=(o,e)=>{ e.Handled=true; dialog.Close(); cmd.Item4(); };
                list.Items.Add(row);
            }
            bool any=list.Items.Count>0;
            empty.Visibility=any?Visibility.Collapsed:Visibility.Visible;
            list.Visibility=any?Visibility.Visible:Visibility.Collapsed;
            if(any) { list.SelectedIndex=0; list.ScrollIntoView(list.SelectedItem); }
        };
        search.TextChanged+=delegate { filter(); };
        dialog.PreviewKeyDown+=(o,e)=>{
            if(e.Key==Key.Enter)
            {
                var item=list.SelectedItem as ListBoxItem;
                if(item==null) return;
                dialog.Close(); ((Action)item.Tag)();
            }
            else if(e.Key==Key.Escape) dialog.Close();
            else if(e.Key==Key.Down || e.Key==Key.Up)
            {
                if(list.Items.Count>0)
                {
                    list.SelectedIndex=Math.Max(0,Math.Min(list.Items.Count-1,list.SelectedIndex+(e.Key==Key.Down?1:-1)));
                    list.ScrollIntoView(list.SelectedItem);
                }
            }
            else return;
            e.Handled=true;
        };
        var panel=new DockPanel {Margin=new Thickness(16)};
        var top=Stack(Txt(T("Find a page or tool","Tìm trang hoặc công cụ"),16,"Ink",true),Space(search,9));
        var help=Space(Txt(T("↑ ↓  Select     Enter  Open     Esc  Close","↑ ↓  Chọn     Enter  Mở     Esc  Đóng"),13,"Muted"),10);
        DockPanel.SetDock(top,Dock.Top); panel.Children.Add(top);
        DockPanel.SetDock(help,Dock.Bottom); panel.Children.Add(help);
        DockPanel.SetDock(empty,Dock.Top); panel.Children.Add(empty); panel.Children.Add(list);
        dialog.Content=panel;
        dialog.Loaded+=delegate { search.Focus(); };
        filter(); dialog.ShowDialog();
    }
    void HideToTray()
    {
        if(tray==null)
        {
            tray=new Forms.NotifyIcon {Icon=System.Drawing.Icon.ExtractAssociatedIcon(Forms.Application.ExecutablePath),
                ContextMenuStrip=new Forms.ContextMenuStrip()};
            tray.DoubleClick+=delegate { Restore(); };
        }
        tray.Visible=true; Hide();
        if(!IsLoaded) RefreshJobs();
        UpdateTray();
    }
    void Restore()
    {
        Show();
        if(WindowState==WindowState.Minimized) WindowState=WindowState.Normal;
        Activate();
        if(tray!=null) tray.Visible=false;
    }
    void UpdateTray()
    {
        if(tray==null || closed || tray.ContextMenuStrip.Visible) return;
        string text="Zenny · "+(monitoring?WorkerTitle():T("In tray","Đang ẩn"))+" · "+RunningCount+T(" active"," hoạt động");
        tray.Text=text.Substring(0,Math.Min(text.Length,63));
        var items=tray.ContextMenuStrip.Items;
        while(items.Count>0) { var item=items[0]; items.RemoveAt(0); item.Dispose(); }
        items.Add(T("Show dashboard","Mở bảng điều khiển"),null,delegate { Restore(); });
        items.Add(LabelAt(1)+" ("+RunningCount+")",null,delegate { Restore(); Go("jobs"); });
        items.Add(LabelAt(5),null,delegate { Restore(); Go("outputs"); });
        items.Add(new Forms.ToolStripSeparator());
        items.Add(T("Exit dashboard","Thoát bảng điều khiển"),null,delegate { exitRequested=true; Close(); });
    }
    sealed class OwnerHandle:Forms.IWin32Window { public IntPtr Handle {get;set;} }
    void Legacy(Forms.Form form)
    {
        using(form)
            form.ShowDialog(new OwnerHandle {Handle=new WindowInteropHelper(this).Handle});
        RefreshJobs();
    }
}
