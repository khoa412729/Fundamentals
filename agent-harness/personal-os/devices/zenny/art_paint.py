"""Local Physical Paint. Edit copies of Zenny OpenRaster studies without a running host."""
import argparse
import hashlib
import json
import math
import random
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageChops

if "Wash" not in globals():  # installed worker already provides these
    from art_physical import Wash
    from art_plan import require, check_memory


MODES = {"normal":"svg:src-over","multiply":"svg:multiply",
         "screen":"svg:screen","overlay":"svg:overlay"}
MODES_BY_ORA = {code:key for key,code in MODES.items()}


@dataclass(eq=False)
class Layer:
    name: str
    pixels: Image.Image
    opacity: float = 1.
    visible: bool = True
    blend: str = "normal"
    x: int = 0
    y: int = 0

    def __post_init__(self):
        require(self.blend in MODES, "Unsupported blend mode")
        require(type(self.x) is type(self.y) is int, "Expected integer offsets")
        require(math.isfinite(self.opacity) and 0 <= self.opacity <= 1, "Opacity outside 0..1")


def load(path):
    """Read the flat full-canvas ORA subset authored by the two workers."""
    raw = path.read_bytes()
    with ZipFile(BytesIO(raw)) as z:
        require(z.read("mimetype") == b"image/openraster", "Expected ORA")
        require(len(z.namelist()) == len(set(z.namelist())), "Duplicate archive entries")
        root = ET.fromstring(z.read("stack.xml"))
        size = (int(root.attrib["w"]), int(root.attrib["h"]))
        require(root.tag == "image" and len(root) == 1 and root[0].tag == "stack"
                and not root[0].attrib, "Expected Zenny's flat ORA stack")
        require(min(size)>0, "Positive dimensions")
        check_memory(4 * size[0] * size[1] * (len(root[0])+2))
        layers = []
        for node in root[0]:
            a = node.attrib
            require(node.tag == "layer" and not len(node) and
                    a.get("composite-op", "svg:src-over") in MODES_BY_ORA and
                    a.get("visibility", "visible") in ("visible", "hidden"),
                    "Open groups, masks and other blend modes in Krita")
            with Image.open(BytesIO(z.read(a["src"])), formats=["PNG"]) as frame:
                require(frame.size == size, "Expected full size layer")
                layers.append(Layer(a["name"], frame.convert("RGBA"),
                                    float(a.get("opacity", 1)), a.get("visibility") != "hidden",
                                    MODES_BY_ORA[a.get("composite-op","svg:src-over")],
                                    int(a.get("x",0)), int(a.get("y",0))))
        require(layers and layers[-1].name == "Paper", "Expected a Paper layer")
    return layers, hashlib.sha256(raw).hexdigest()


def compose(layers):
    canvas = Image.new("RGBA", layers[-1].pixels.size)
    for layer in reversed(layers):
        if not layer.visible:
            continue
        tile = layer.pixels
        if layer.x or layer.y:
            tile = Image.new("RGBA",canvas.size)
            tile.paste(layer.pixels,(layer.x,layer.y))
        if layer.blend != "normal":
            # W3C source-over blend. Mix straight colors against the backdrop
            # only where it has coverage. Keep source alpha for compositing.
            src = tile.convert("RGB")
            blend = {"multiply":ImageChops.multiply, "screen":ImageChops.screen,
                     "overlay":ImageChops.overlay}[layer.blend]
            mixed = Image.composite(blend(canvas.convert("RGB"),src),src,canvas.getchannel("A"))
            mixed.putalpha(tile.getchannel("A"))
            tile = mixed
        if layer.opacity != 1:
            tile = tile.copy()
            tile.putalpha(tile.getchannel("A").point(lambda x: round(x * layer.opacity)))
        canvas.alpha_composite(tile)
    return canvas


def encode(image):
    out = BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def save(folder, layers, sources):
    folder.mkdir()
    canvas = compose(layers)
    png = encode(canvas)
    (folder/"final.png").write_bytes(png)
    root = ET.Element("image", w=str(canvas.width), h=str(canvas.height), version="0.0.3")
    stack = ET.SubElement(root, "stack")
    file = folder/"editable.ora"
    with ZipFile(file, "x") as z:
        z.writestr("mimetype", b"image/openraster")
        for index, layer in enumerate(layers):
            src = "data/%d.png" % index
            ET.SubElement(stack, "layer", name=layer.name, src=src, x=str(layer.x), y=str(layer.y),
                          opacity=str(layer.opacity), visibility="visible" if layer.visible else "hidden",
                          attrib={"composite-op": MODES[layer.blend]})
            z.writestr(src, encode(layer.pixels))
        z.writestr("stack.xml", ET.tostring(root, encoding="utf-8"))
        z.writestr("mergedimage.png", png)
        canvas.thumbnail((256, 256))
        z.writestr("Thumbnails/thumbnail.png", encode(canvas))
    reopened, digest = load(file)
    with Image.open(BytesIO(png)) as preview:
        require(compose(reopened).tobytes() == preview.tobytes(), "Projection mismatch")
    receipt = dict(sources=sources, ora=digest, png=hashlib.sha256(png).hexdigest(),
                   layers=[dict(name=l.name, opacity=l.opacity, visible=l.visible,
                                blend=l.blend,x=l.x,y=l.y) for l in reopened])
    (folder/"revision.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return receipt


def add(layers, sources, path):
    extra, digest = load(path)
    require(extra[-1].pixels.size == layers[-1].pixels.size, "Match canvas dimensions")
    layers[:0] = extra[:-1]
    sources.append(digest)


def project(source, additions):
    layers, digest = load(source)
    sources = [digest]
    for path in additions:
        add(layers, sources, path)
    return layers, sources


def revise(source, folder, *, opacity=(), hide=(), additions=(), blend=(), offset=()):
    layers, sources = project(source, additions)
    for index in hide:
        require(0 <= index < len(layers), "Layer index")
        layers[index].visible = False
    for index, value in opacity:
        require(0 <= index < len(layers) and 0 <= value <= 1, "Layer index or opacity")
        layers[index].opacity = value
    for index,mode in blend:
        require(0 <= index < len(layers) and mode in MODES, "Layer index or blend mode")
        layers[index].blend = mode
    for index,x,y in offset:
        require(0 <= index < len(layers) and type(x) is type(y) is int, "Layer index or offset")
        layers[index].x,layers[index].y = x,y
    return save(folder,layers,sources)


def edit(source=None, *, additions=(), size=(800, 600)):
    if source is not None:
        layers, sources = project(source, additions)
    else:
        require(min(size) > 0, "Positive canvas dimensions")
        layers, sources = [Layer("Paper", Image.new("RGBA", tuple(size), "#f4e8d0"))], []
        for path in additions:
            add(layers, sources, path)
    import tkinter as tk
    from tkinter import colorchooser, filedialog, messagebox, ttk
    from PIL import ImageTk

    win = tk.Tk()
    win.title("Zenny  /  Physical Paint")
    win.geometry("1020x700")
    win.minsize(640, 530)
    rail = ttk.Frame(win, padding=12)
    rail.pack(side="right", fill="y")
    canvas = tk.Canvas(win, background="#263441", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    ttk.Label(rail, text="LAYERS   /   top first").pack(anchor="w")
    names = tk.Listbox(rail, exportselection=False, height=9, width=32)
    names.pack(fill="both", expand=True, pady=5)
    controls = ttk.Frame(rail)
    controls.pack(fill="x")
    mode = tk.StringVar(value="normal")
    tilt = tk.DoubleVar(value=0.)
    rotation = tk.DoubleVar(value=0.)
    charge = tk.DoubleVar(value=1.)
    amount = tk.DoubleVar()
    size = tk.DoubleVar(value=14)
    water = tk.DoubleVar(value=.65)
    colour = tk.StringVar(value="#bf4626")
    position = 0
    view = None
    nib = ink = None
    path = []
    count = 0
    w, h = layers[-1].pixels.size

    def refresh(event=None):
        nonlocal view
        factor = min(canvas.winfo_width()/w, canvas.winfo_height()/h)
        width, height = max(1, round(w*factor)), max(1, round(h*factor))
        x, y = (canvas.winfo_width()-width)//2, (canvas.winfo_height()-height)//2
        img = ImageTk.PhotoImage(compose(layers).resize((width, height), Image.Resampling.LANCZOS))
        canvas.delete("all")
        canvas.create_image(x, y, image=img, anchor="nw")
        view = (x, y, width, height, img)

    def select(event):
        nonlocal position
        if names.curselection():
            position = names.curselection()[0]
            amount.set(layers[position].opacity)
            mode.set(layers[position].blend)

    def set_blend(event):
        layers[position].blend = mode.get()
        refresh()

    def new_pass():
        nonlocal nib,ink
        nib = ink = None
        path.clear()
        win.title("Physical Paint  /  Next mark starts a new layer")

    def rebuild(index):
        names.delete(0, "end")
        for layer in layers:
            names.insert("end", ("  " if layer.visible else "- ") + layer.name)
        names.selection_set(index)
        names.see(index)
        select(None)
        refresh()

    def change(delta):
        layer = layers[position]
        if not delta:
            layer.visible = not layer.visible
        elif 0 <= position+delta < len(layers)-1 and position != len(layers)-1:
            layers.insert(position+delta, layers.pop(position))
        rebuild(layers.index(layer))

    def opacity(_):
        layers[position].opacity = amount.get()
        refresh()

    def paint(event):
        x, y, width, height, _ = view
        point = ((event.x-x)*w/width, (event.y-y)*h/height, 1., 1.)
        if path:
            canvas.create_line(path[-1][0]*width/w+x, path[-1][1]*height/h+y,
                               event.x, event.y, fill=colour.get(), width=max(1,size.get()*width/w))
        path.append(point)

    def release(event):
        nonlocal nib, ink, count
        if not path:
            return
        paint(event)
        if nib is None:
            nib = Wash(dict(canvas=[w,h],wet={}), random.Random(0).randbytes(w*h), None)
            ink = Layer("Overpaint",Image.new("RGBA",(w,h)))
            layers.insert(0, ink)
        count += 1
        nib.deposit(dict(path=path, width=size.get(), color=colour.get()[1:],water=water.get(),
                         load=charge.get(),rotation=rotation.get(),tilt=tilt.get()),
                    count, lambda: None)
        path.clear()
        ink.visible = True
        ink.pixels = Image.frombytes("RGBA",(w,h),bytes(nib.rgba))
        rebuild(layers.index(ink))

    def choose():
        chosen = colorchooser.askcolor(colour.get(), parent=win)[1]
        if chosen:
            colour.set(chosen)

    def write():
        directory = filedialog.asksaveasfilename(title="New revision folder",confirmoverwrite=False)
        if directory:
            try:
                save(Path(directory), layers, sources)
                win.title("Physical Paint  /  Saved to "+directory)
            except Exception as exc:
                messagebox.showerror("Save as a new folder",str(exc))

    names.bind("<<ListboxSelect>>", select)
    for label, delta in (("Show/hide",0),("Up",-1),("Down",1)):
        ttk.Button(controls,text=label,command=lambda d=delta: change(d)).pack(side="left")
    blends = ttk.Combobox(rail,values=list(MODES),textvariable=mode,state="readonly")
    blends.pack(fill="x",pady=4)
    blends.bind("<<ComboboxSelected>>",set_blend)
    for label,var,lo,hi,cb in [("Layer opacity",amount,0,1,opacity),
                               ("Wet brush width",size,.5,max(w,h),None),("Water",water,0,1,None),
                               ("Load",charge,0,1,None),("Tilt",tilt,0,1,None),
                               ("Nib angle",rotation,0,360,None)]:
        ttk.Label(rail,text=label).pack(anchor="w",pady=(6,0))
        ttk.Scale(rail,from_=lo,to=hi,variable=var,command=cb).pack(fill="x")
    ttk.Button(rail,textvariable=colour,command=choose).pack(fill="x",pady=6)
    ttk.Button(rail,text="New paint layer",command=new_pass).pack(fill="x")
    ttk.Button(rail,text="Save as new folder",command=write).pack(fill="x")
    canvas.bind("<Configure>",refresh)
    def press(event):
        path.clear()
        x, y, width, height, _ = view
        if x <= event.x < x+width and y <= event.y < y+height:
            paint(event)

    canvas.bind("<ButtonPress-1>",press)
    canvas.bind("<B1-Motion>",lambda event: paint(event) if path else None)
    canvas.bind("<ButtonRelease-1>",release)
    rebuild(0)
    win.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    for name in ("edit","revise"):
        cmd = modes.add_parser(name)
        if name == "edit":
            cmd.add_argument("source", type=Path, nargs="?")
            cmd.add_argument("--size", nargs=2, type=int, default=(800,600), metavar=("WIDTH","HEIGHT"))
        else:
            cmd.add_argument("source", type=Path)
        cmd.add_argument("--add",type=Path,action="append",default=[])
    cmd.add_argument("folder",type=Path)
    cmd.add_argument("--hide",type=int,action="append",default=[])
    cmd.add_argument("--opacity",nargs=2,action="append",default=[])
    cmd.add_argument("--blend",nargs=2,action="append",default=[],metavar=("LAYER","MODE"))
    cmd.add_argument("--offset",nargs=3,type=int,action="append",default=[],metavar=("LAYER","X","Y"))
    args = parser.parse_args()
    if args.command == "edit":
        edit(args.source, additions=args.add, size=args.size)
        return
    opacity = [(int(k), float(v)) for k,v in args.opacity]
    print(json.dumps(revise(args.source, args.folder, opacity=opacity, hide=args.hide,
                            blend=[(int(k),mode) for k,mode in args.blend],offset=args.offset,
                            additions=args.add)))


if __name__ == "__main__":
    main()
