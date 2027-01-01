using System;
using System.IO;
using System.Reflection;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Automation;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Microsoft.Win32;

partial class Workspace
{
    bool dark, vietnamese;
    readonly BitmapFrame pearl;
    static Stream Asset(string file) { return Assembly.GetExecutingAssembly().GetManifestResourceStream(file); }
    string T(string en, string vi) { return vietnamese ? vi : en; }

    const string Preferences = @"Software\ZennyHarness\Workspace";
    string Pref(string key, string fallback="")
    {
        if (testing) return fallback;
        try { return Registry.GetValue(@"HKEY_CURRENT_USER\" + Preferences,key,fallback) as string ?? fallback; }
        catch (Exception) { return fallback; }
    }
    void Save(string key,string value)
    {
        if (testing) return;
        try { Registry.SetValue(@"HKEY_CURRENT_USER\" + Preferences,key,value); }
        catch (Exception e) { Notify(e.Message); }
    }
    static bool SystemDark()
    {
        try { return 0.Equals(Registry.GetValue(@"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize","AppsUseLightTheme",1)); }
        catch (Exception) { return false; }
    }
    Brush B(string key) { return (Brush)Application.Current.Resources[key]; }
    static SolidColorBrush Paint(string hex)
    {
        var brush = new SolidColorBrush((Color)ColorConverter.ConvertFromString("#" + hex));
        brush.Freeze();
        return brush;
    }
    void Token(string key,string day,string night,Brush contrast)
    {
        Application.Current.Resources[key] = SystemParameters.HighContrast ? contrast : Paint(dark ? night : day);
    }
    void Theme()
    {
        string mode=Pref("Theme","system");
        dark=mode=="dark" || (mode=="system" && SystemDark());
        vietnamese=Pref("Language","vi")=="vi";
        var ink=SystemColors.WindowTextBrush;
        var paper=SystemColors.WindowBrush;
        Token("Ink","152F29","F6F6EE",ink);
        Token("Muted","506962","AEC7BE",ink);
        Token("Surface","FFFFFF","153C32",paper);
        Token("Canvas","F5F8F7","092B23",paper);
        Token("Line","D8E4DF","31584D",ink);
        Token("Tint","D9EEE6","205844",SystemColors.ControlBrush);
        Token("Accent","07674E","99EAD1",ink);
        Token("Good","117253","95E6BD",ink);
        Token("Bad","AF333A","FFB4AE",ink);
        Token("Warn","925505","FFD27A",ink);
        Token("Rail","EAF2EF","08251F",paper);
        Token("Hover","18076D53","20D9F6E8",SystemColors.ControlBrush);
        Token("Focus","3080AC","FFD27A",SystemColors.HighlightBrush);
        Token("OnAccent","FFFFFF","072D21",paper);
        Token("Jade","074735","0B4636",paper);
        Token("Ivory","FFF9EF","FFF9EF",ink);
        Token("Mint","C4E9DA","C4E9DA",ink);
        Token("Gold","FFD27A","FFD27A",ink);
        Token("Crystal","A8F2D9","A8F2D9",ink);
        Background=B("Canvas"); Foreground=B("Ink");
        int caption=dark?1:0;
        if (IsLoaded) DwmSetWindowAttribute(new System.Windows.Interop.WindowInteropHelper(this).Handle,20,ref caption,4);
    }

    TextBlock Txt(string text,double size=14,string color="Ink",bool bold=false)
    {
        var t=new TextBlock {Text=text,FontSize=size,TextWrapping=TextWrapping.Wrap,
            FontWeight=bold?FontWeights.SemiBold:FontWeights.Normal, VerticalAlignment=VerticalAlignment.Center};
        t.SetResourceReference(TextBlock.ForegroundProperty,color);
        return t;
    }
    TextBlock Glyph(string glyph,double size=18,string color="Accent")
    {
        var t=Txt(glyph,size,color);
        t.FontFamily=new FontFamily("Segoe Fluent Icons, Segoe MDL2 Assets");
        t.TextWrapping=TextWrapping.NoWrap;
        return t;
    }
    Button Btn(string text,Action click,bool primary=false,string glyph=null)
    {
        var b=new Button();
        if (glyph==null) b.Content=text;
        else
        {
            var s=new DockPanel();
            var symbol=Glyph(glyph,16,primary?"OnAccent":"Accent");
            s.Children.Add(symbol);
            if (text.Length>0) { symbol.Margin=new Thickness(0,0,9,0); s.Children.Add(Txt(text,14,primary?"OnAccent":"Ink",true)); }
            b.Content=s;
        }
        if (primary)
        {
            b.SetResourceReference(BackgroundProperty,"Accent");
            b.SetResourceReference(BorderBrushProperty,"Accent");
            b.SetResourceReference(ForegroundProperty,"OnAccent");
        }
        AutomationProperties.SetName(b,text);
        b.Click+=delegate { click(); };
        return b;
    }
    Button Plain(string name,string glyph,Action click)
    {
        var b=Btn("",click,false,glyph);
        b.Background=Brushes.Transparent; b.BorderThickness=new Thickness(0); b.Padding=new Thickness(10);
        b.ToolTip=name;
        AutomationProperties.SetName(b,name);
        return b;
    }
    Border Card(UIElement child,double padding=18)
    {
        var card=new Border { Child=child, Padding=new Thickness(padding), BorderThickness=new Thickness(1), CornerRadius=new CornerRadius(11) };
        card.SetResourceReference(BackgroundProperty,"Surface");
        card.SetResourceReference(BorderBrushProperty,"Line");
        return card;
    }
    static StackPanel Stack(params UIElement[] elements)
    {
        var s=new StackPanel();
        foreach(var e in elements) if(e!=null) s.Children.Add(e);
        return s;
    }
    static DockPanel Ends(UIElement left,UIElement right)
    {
        var d=new DockPanel();
        DockPanel.SetDock(right,Dock.Right); d.Children.Add(right); d.Children.Add(left);
        return d;
    }
    static ScrollViewer Scroll(UIElement child)
    {
        return new ScrollViewer {Content=child, HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled,VerticalScrollBarVisibility=ScrollBarVisibility.Auto};
    }
    static TElement Space<TElement>(TElement element,double top,double bottom=0) where TElement:FrameworkElement
    {
        element.Margin=new Thickness(0,top,0,bottom);
        return element;
    }
    Image Pearl(double diameter) { return new Image {Source=pearl,Width=diameter,Height=diameter}; }
}
