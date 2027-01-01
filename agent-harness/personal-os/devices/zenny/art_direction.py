"""Read value, edge and local contrast at delivery scale. No automatic quality score."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def rect(box, w, h):
    if (not isinstance(box, list) or len(box) != 4
            or any(type(v) not in (int, float) or not 0 <= v <= 1 for v in box)
            or box[0] >= box[2] or box[1] >= box[3]):
        raise ValueError("Use normalized left, top, right, bottom")
    return (int(box[0]*w), int(box[1]*h), int(np.ceil(box[2]*w)), int(np.ceil(box[3]*h)))


def attention(light, focus):
    # Reflect the image before the transform to avoid a wrap seam across opposite edges.
    h, w = light.shape
    centered = light - light.mean()
    padded = cv2.copyMakeBorder(centered, h//2, h//2, w//2, w//2, cv2.BORDER_REFLECT)
    spectrum = np.fft.fft2(padded)
    amplitude = np.log1p(abs(spectrum))
    residual = amplitude - cv2.blur(amplitude, (3, 3))
    energy = abs(np.fft.ifft2(np.expm1(residual) * np.exp(1j*np.angle(spectrum))))**2
    heat = cv2.GaussianBlur(energy, (0, 0), max(1., w/60))[h//2:h//2+h, w//2:w//2+w]
    total = float(heat.sum())
    if total:
        heat /= total
    data = dict(method='log-spectrum residual energy', peak=None)
    if total:
        y, x = np.unravel_index(heat.argmax(), heat.shape)
        data['peak'] = [int(x), int(y)]
    if focus is not None:
        x, y, r, b = rect(focus, w, h)
        inside = np.zeros((h, w), bool)
        inside[y:b, x:r] = True
        other = light[~inside]
        data.update(focusPixels=[x, y, r, b], area=float(inside.mean()),
                    energyShare=float(heat[inside].sum()) if total else None,
                    separationL=float(light[inside].mean()-other.mean()) if other.size else None)
        if total and other.size:
            v, u = np.unravel_index(np.where(inside, -1, heat).argmax(), heat.shape)
            data['outsidePeak'] = [int(u), int(v)] if heat[v, u] else None
    display = cv2.applyColorMap(cv2.normalize(heat, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U),
                                cv2.COLORMAP_INFERNO)
    if focus is not None:
        cv2.rectangle(display, (x, y), (r-1, b-1), (255, 255, 255))
    return data, display


def revise(root, options):
    """Apply a local Lab grade. The artist chooses the region and intent."""
    options = dict(options)
    edit = options.pop('revision')
    if set(edit) - {'lightness', 'chroma', 'feather', 'preserve', 'polygon'}:
        raise ValueError('Unknown revision parameter')
    lift, chroma, feather = [edit.get(k, default) for k, default in
                             [('lightness', 0), ('chroma', 1), ('feather', 0)]]
    if (not all(type(n) in (int, float) and np.isfinite(n) for n in (lift, chroma, feather))
            or chroma < 0 or feather < 0):
        raise ValueError('Invalid lightness, chroma or inward feather')
    original = root / 'render.png'
    before, sheet = analyze(original, **options)
    raw = cv2.imdecode(np.frombuffer(original.read_bytes(), np.uint8), cv2.IMREAD_UNCHANGED)
    if raw.ndim != 3:
        raise ValueError('Use RGB or RGBA for grading')
    h, w = raw.shape[:2]
    x, y, r, b = rect(options['focus'], w, h)
    mask = np.zeros((h, w), np.uint8)
    mask[y:b, x:r] = 1
    if 'polygon' in edit:
        points = edit['polygon']
        if (not isinstance(points, list) or len(points) < 3
                or any(not isinstance(pt, list) or len(pt) != 2
                       or any(type(n) not in (float, int) or not 0 <= n <= 1 for n in pt)
                       for pt in points)):
            raise ValueError('Expected normalized vertices in image coordinates')
        ring = np.minimum(np.array(points) * [w, h], [w-1, h-1]).astype(np.int32)
        if not cv2.contourArea(ring):
            raise ValueError('Empty polygon')
        mask &= cv2.fillPoly(np.zeros_like(mask), [ring], 1)
    for box in edit.get('preserve', []):
        i, j, k, l = rect(box, w, h)
        mask[j:l, i:k] = 0
    if raw.shape[2] == 4:
        mask[raw[:, :, 3] == 0] = 0
    amount = mask.astype(np.float32)
    if feather:
        distance = cv2.distanceTransform(np.pad(mask, 1), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)[1:-1, 1:-1]
        t = np.minimum(distance / feather, 1)
        amount = t*t*(3-2*t)
    weight = np.rint(amount*255).astype(np.uint8)
    amount = weight.astype(np.float32) / 255
    color = raw[y:b, x:r, :3]
    lab = cv2.cvtColor(color.astype(np.float32)/255, cv2.COLOR_BGR2Lab)
    mix = amount[y:b, x:r]
    lab[..., 0] = np.clip(lab[..., 0] + lift*mix, 0, 100)
    lab[..., 1:] *= (1 + (chroma-1)*mix[..., None])
    graded = np.rint(cv2.cvtColor(lab, cv2.COLOR_Lab2BGR)*255).astype(np.uint8)
    result = raw.copy()
    if lift or chroma != 1:
        result[y:b, x:r, :3][mix>0] = graded[mix>0]
    changed = np.any(raw != result, axis=2)
    view = root / 'mask.png'
    with view.open('xb') as f:
        f.write(cv2.imencode('.png', weight)[1].tobytes())
    data = cv2.imencode('.png', result)[1].tobytes()
    after, updated = analyze(data, **options)
    # Compare at the same delivery scale. Both images are already encoded PNG.
    panels = [cv2.imdecode(np.frombuffer(s, np.uint8), cv2.IMREAD_COLOR) for s in (sheet, updated)]
    with (root/'review.png').open('xb') as f:
        f.write(cv2.imencode('.png', np.vstack(panels))[1].tobytes())
    return dict(before=before, after=after, changed=int(changed.sum()),
                outsideChanged=int(changed[weight==0].sum())), data


def analyze(source, width, ground="808080", focus=None):
    # Reading via bytes also handles non-ASCII paths on Windows.
    data = source if isinstance(source, bytes) else Path(source).read_bytes()
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if img is None or img.dtype != np.uint8:
        raise ValueError("Expected an 8-bit image")
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    if img.shape[2] == 4:
        alpha = img[:, :, 3:4].astype(float) / 255
        bg = np.frombuffer(bytes.fromhex(ground), np.uint8)[::-1].reshape(1, 1, 3)
        img = np.rint(alpha * img[:, :, :3] + (1 - alpha) * bg).astype(np.uint8)
    h, w = img.shape[:2]
    if type(width) != int or not 1 <= width <= w:
        raise ValueError("Choose a positive thumbnail width within the source")
    thumb = cv2.resize(img, (width, max(1, round(h * width / w))), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(thumb.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
    light = lab[:, :, 0]
    values = np.minimum((light * 3 / 100).astype(int), 2)
    edges = cv2.magnitude(cv2.Sobel(light, cv2.CV_32F, 1, 0), cv2.Sobel(light, cv2.CV_32F, 0, 1))
    # Difference from a neighborhood in Lab. Peaks are candidates for visual inspection.
    broad = cv2.GaussianBlur(lab, (0, 0), max(1., width / 24))
    contrast = np.linalg.norm(lab - broad, axis=2)
    field = cv2.GaussianBlur(contrast, (0, 0), max(1., width / 60))
    peak = float(field.max())
    y, x = np.unravel_index(field.argmax(), field.shape)
    groups = []
    for i in range(3):
        pixels = thumb[values == i]
        rgb = bytes(np.rint(np.median(pixels, axis=0)).astype('uint8')[::-1]).hex() if len(pixels) else None
        groups.append(dict(area=round(len(pixels) / light.size, 4), medianRGB=rgb))
    tiles = [[round(float(c.mean()), 2) if c.size else None for c in np.array_split(r, 3, axis=1)]
             for r in np.array_split(edges, 3)]
    report = dict(source=[w, h], display=[width, len(thumb)], ground=ground, darkMidLight=groups,
                  peakNeighborhood=[int(x), int(y)] if peak > 1e-4 else None, edgeEnergy=tiles)
    heat = cv2.applyColorMap(np.rint(field * (255 / max(peak, 1e-4))).clip(0, 255).astype(np.uint8),
                             cv2.COLORMAP_INFERNO)
    masses = np.array([38, 132, 225], np.uint8)[values]
    sheet = np.hstack([thumb, cv2.cvtColor(masses, cv2.COLOR_GRAY2BGR), heat])
    if focus is not None:
        report['attention'], overlay = attention(light, focus)
        sheet = np.hstack([sheet, overlay])
    return report, cv2.imencode('.png', sheet)[1].tobytes()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('sheet', type=Path)
    ap.add_argument('--width', type=int, required=True)
    ap.add_argument('--ground', default='808080')
    args = ap.parse_args()
    report, sheet = analyze(args.source, args.width, args.ground)
    with args.sheet.open('xb') as output:
        output.write(sheet)
    print(json.dumps(report))


def proofs(recipe, paths, out):
    """Compare equal-scale alternatives or a time-ordered set of motion samples."""
    width = recipe['width']
    order = recipe['order']
    if not isinstance(order, list) or set(order) != set(paths) or len(order) != len(paths) or not paths:
        raise ValueError('List each input label once in viewing order')
    previous, pages, evidence = None, [], []
    for key in order:
        path = paths[key]
        with path.open('rb') as source:
            magic = source.read(8)
        if path.suffix.lower() != '.png' or magic != b'\x89PNG\r\n\x1a\n':
            raise ValueError('Expected PNG proofs')
        record, sheet = analyze(path, width, recipe.get('ground','808080'), recipe.get('focus'))
        panel = cv2.imdecode(np.frombuffer(sheet, np.uint8), cv2.IMREAD_COLOR)
        gray = cv2.cvtColor(panel[:,:width], cv2.COLOR_BGR2GRAY)
        gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0)
        gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1)
        magnitude, angle = cv2.cartToPolar(gx,gy,angleInDegrees=True)
        counts = np.histogram((angle+90)%180, range=(0,180), bins=12, weights=magnitude)[0]
        record['edgeTangent15Degrees'] = (counts / max(1,float(counts.sum()))).tolist()
        record['label'] = key
        moments = cv2.moments(magnitude)
        if moments['m00']:
            record['edgeCenter'] = [moments['m10']/moments['m00']/width,
                                    moments['m01']/moments['m00']/len(gray)]
        if previous is not None and recipe.get('motion'):
            if gray.shape != previous.shape:
                raise ValueError('Match the aspect ratio for motion')
            flow = cv2.calcOpticalFlowFarneback(previous, gray, None, .5, 3, 15, 3, 5, 1.2, 0)
            record['flowFromPrevious'] = dict(
                magnitudePx=np.percentile(np.linalg.norm(flow,axis=2), [50,90,99]).tolist(),
                medianXY=[np.median(cell,axis=(0,1)).tolist() for line in np.array_split(flow,3)
                          for cell in np.array_split(line,3,axis=1) if cell.size])
        previous = gray
        evidence.append(record)
        pages.append(panel)
    page = np.vstack(pages)
    with (out/'proofs.png').open('xb') as f:
        f.write(cv2.imencode('.png',page)[1])
    return dict(main='proofs.png', measurements=evidence)
