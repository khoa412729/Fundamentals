"""Inspect a painting plan locally as an editable dry-brush OpenRaster study."""
import argparse
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_STORED

import numpy as np
from PIL import Image

from art_plan import NATIVE, expand, require, selection_bytes


def brush(stroke, tilt, grain, paper, rng):
    """Sweep a tilted elliptical tip. The hair loading stays coherent down a mark."""
    h, w = paper.shape
    path = np.asarray(stroke["path"], dtype=np.float32)
    radius = stroke["width"] / 2
    x0, y0 = np.maximum(0, np.floor(path[:, :2].min(0) - radius - 1).astype(int))
    x1, y1 = np.minimum([w, h], np.ceil(path[:, :2].max(0) + radius + 1).astype(int))
    if x1 <= x0 or y1 <= y0:
        return
    mask = np.zeros((y1-y0, x1-x0), np.float32)
    hairs = rng.uniform(.2, 1, max(2, round(radius * 2))).astype(np.float32)
    angle = np.arctan2(tilt[1], tilt[0]) + np.radians(stroke.get("rotation", 0))
    c, s = np.float32(np.cos(angle)), np.float32(np.sin(angle))
    squeeze = np.float32(1 / (1 - .75 * np.hypot(*tilt)))
    for a, b in zip(path, path[1:]):
        left, top = np.maximum([x0, y0], np.floor(np.minimum(a[:2], b[:2])-radius-1).astype(int))
        right, bottom = np.minimum([x1, y1], np.ceil(np.maximum(a[:2], b[:2])+radius+1).astype(int))
        if right <= left or bottom <= top:
            continue
        y, x = np.ogrid[top:bottom, left:right]
        x, y = x.astype(np.float32)-a[0], y.astype(np.float32)-a[1]
        dx, dy = b[:2] - a[:2]
        # Rotate to tip axes, then scale the minor axis for distance and pressure.
        u, v = (c*x+s*y)*squeeze, c*y-s*x
        du, dv = (c*dx+s*dy)*squeeze, c*dy-s*dx
        length = max(1.e-6, du*du+dv*dv)
        t = np.clip((u*du+v*dv)/length, 0, 1)
        width = radius * (a[2] + t*(b[2]-a[2]))
        coverage = np.clip(width+.5-np.hypot(u-t*du, v-t*dv), 0, 1)
        transverse = np.clip(.5 + .5*(u*dv-v*du)/(width*np.sqrt(length)), 0, 1)
        load = hairs[np.rint(transverse*(len(hairs)-1)).astype(int)]
        coverage *= a[3]+t*(b[3]-a[3])
        coverage *= 1-grain*(1-load*paper[top:bottom, left:right])
        area = mask[top-y0:bottom-y0, left-x0:right-x0]
        np.maximum(area, coverage, out=area)
    alpha = np.rint(mask.clip(0, 1) * (255*stroke.get("flow", 1))).astype(np.uint8)
    return (int(x0), int(y0)), Image.fromarray(alpha)


def png(image):
    stream = BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def render(raw, directory, *, ground=None, tilt=(0., 0.), grain=.4):
    plan, strokes = expand(raw)
    require(not plan.get("layerStyles"), "Use native Krita to preserve layer blend settings")
    require(plan["backend"] == NATIVE, "Use a Krita plan for a layered draft")
    require(0 <= grain <= 1 and np.hypot(*tilt) <= 1, "grain or tilt magnitude outside 0..1")
    w, h = plan["canvas"]
    mask = None
    if "selection" in plan:
        mask = Image.frombytes("L", (w, h), selection_bytes(plan["selection"], w, h))
    if ground:
        with Image.open(ground) as image:
            require(image.size == (w, h), "match ground size to canvas")
            canvas = image.convert("RGBA")
    else:
        canvas = Image.new("RGBA", (w, h), "white")
    rng = np.random.default_rng(plan["seed"])
    paper = rng.uniform(.65, 1.25, size=(h, w)).astype(np.float32)
    directory.mkdir()
    (directory/"plan.json").write_bytes(raw)
    doc = ET.Element("image", w=str(w), h=str(h), version="0.0.3")
    stack = ET.SubElement(doc, "stack")
    with ZipFile(directory/"editable.ora", "x") as archive:
        archive.writestr("mimetype", b"image/openraster", compress_type=ZIP_STORED)

        def store(layer, name):
            path = "data/layer%d.png" % len(stack)
            stack.insert(0, ET.Element("layer", name=name, src=path, x="0", y="0",
                                       opacity="1.0", visibility="visible"))
            archive.writestr(path, png(layer))

        store(canvas, "Ground")
        for name in dict.fromkeys(stroke["layer"] for stroke in strokes):
            layer = Image.new("RGBA", canvas.size)
            for stroke in strokes:
                if stroke["layer"] != name:
                    continue
                mark = brush(stroke, tilt, grain, paper, rng)
                if mark:
                    position, alpha = mark
                    ink = Image.new("RGBA", alpha.size, "#"+stroke["color"])
                    ink.putalpha(alpha)
                    layer.alpha_composite(ink, position)
            if mask is not None:
                layer.paste((0, 0, 0, 0), mask=mask.point(lambda x: 255-x))
            canvas.alpha_composite(layer)
            store(layer, name)
        archive.writestr("stack.xml", ET.tostring(doc, encoding="utf-8"))
        final = png(canvas)
        archive.writestr("mergedimage.png", final)
        (directory/"final.png").write_bytes(final)
        canvas.thumbnail((256, 256), Image.Resampling.LANCZOS)
        thumbnail = png(canvas)
        archive.writestr("Thumbnails/thumbnail.png", thumbnail)
        (directory/"thumbnail.png").write_bytes(thumbnail)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("directory", type=Path, help="new, local directory")
    parser.add_argument("--ground", type=Path, help="registered PNG render or prior study")
    parser.add_argument("--tilt", nargs=2, type=float, default=(0., 0.), metavar=("X", "Y"))
    parser.add_argument("--grain", type=float, default=.4)
    args = parser.parse_args()
    render(args.plan.read_bytes(), args.directory, ground=args.ground,
           tilt=args.tilt, grain=args.grain)
    print("Dry-brush draft. The installed Krita presets are only used by the native job.")
