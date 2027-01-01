using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Collections.Generic;

internal static class ArtReview
{
    static Bitmap Load(string job)
    {
        var receipt=Art.Verify(job);
        string path=Path.Combine(Art.Folder(job),"final.png");
        using(var f=File.OpenRead(path))
        {
            if (Zenny.Hash(f)!=(string)receipt["png"]) throw new InvalidDataException();
            f.Position=0;
            using (var im=Image.FromStream(f)) return new Bitmap(im);
        }
    }

    static object Save(Bitmap image,string job,string kind)
    {
        string name=kind+"-"+Guid.NewGuid().ToString("N")+".png";
        string path=Path.Combine(Art.Folder(job),name);
        using(var file=new FileStream(path,FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None))
        {
            image.Save(file,ImageFormat.Png);
            return new {job,name,image.Width,image.Height,sha256=Zenny.Hash(file)};
        }
    }

    internal static object Review(string[] args)
    {
        string id=args[2];
        using(var first=Load(id))
        {
            int i=args[1]=="compare"?4:3;
            var region=new Rectangle(int.Parse(args[i]),int.Parse(args[i+1]),int.Parse(args[i+2]),int.Parse(args[i+3]));
            if (region.X<0 || region.Y<0 || region.Width<1 || region.Height<1 ||
                region.Width>first.Width-region.X || region.Height>first.Height-region.Y)
                throw new ArgumentException();
            if (args[1]=="detail")
            {
                using(var crop=first.Clone(region,PixelFormat.Format32bppArgb)) return Save(crop,id,"detail");
            }
            using(var second=Load(args[3]))
            {
                if (second.Size!=first.Size) throw new ArgumentException();
                int inside=0,outside=0,delta=0;
                for(int y=0;y<first.Height;y++)
                for(int x=0;x<first.Width;x++)
                {
                    Color a=first.GetPixel(x,y),b=second.GetPixel(x,y);
                    int diff=Math.Max(Math.Abs(a.A-b.A),Math.Max(Math.Abs(a.R-b.R),
                        Math.Max(Math.Abs(a.G-b.G),Math.Abs(a.B-b.B))));
                    if (diff==0) continue;
                    if(region.Contains(x,y)) inside++;
                    else outside++;
                    delta=Math.Max(delta,diff);
                }
                return new {job=id,other=args[3],inside,outside,maximumChannelChange=delta};
            }
        }
    }

    internal static object Sheet(string id)
    {
        var result=Art.Verify(id);
        if ((string)result["backend"]!="BLENDER_NATIVE") throw new ArgumentException();
        var views=(Dictionary<string,object>)result["views"];
        using (var sheet=new Bitmap(views.Count==1?480:960,views.Count<=2?360:720))
        using (var g=Graphics.FromImage(sheet))
        {
            int n=0;
            foreach(string face in new[]{"hero","front","side","rear"})
            {
                if(!views.ContainsKey(face)) continue;
                var view=(Dictionary<string,object>)views[face];
                using(var f=File.OpenRead(Path.Combine(Art.Folder(id),face=="hero"?"final.png":face+".png")))
                {
                    if (Zenny.Hash(f)!=(string)view["sha256"]) throw new InvalidDataException();
                    f.Position=0;
                    using(var im=Image.FromStream(f))
                    {
                        float scale=Math.Min(480f/im.Width,360f/im.Height);
                        float w=im.Width*scale,h=im.Height*scale;
                        g.DrawImage(im,n%2*480+(480-w)/2,n/2*360+(360-h)/2,w,h);
                    }
                }
                n++;
            }
            return Save(sheet,id,"views");
        }
    }
}
