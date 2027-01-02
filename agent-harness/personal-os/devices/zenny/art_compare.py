"""Delivery proofs for visual judgment, with independent source-pixel evidence."""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import zlib

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


if __name__ != 'studio':
    from art_critique import critique_spec, inspect_read, critique_delta


def _rectangle(box, w, h, pixels=False):
    if (not isinstance(box, list) or len(box) != 4 or
            any(type(v) not in ((int,) if pixels else (int, float)) for v in box)):
        raise ValueError('Expected [left, top, right, bottom]')
    l, t, r, b = box
    if pixels:
        if not (0 <= l < r <= w and 0 <= t < b <= h):
            raise ValueError('Protected pixels must fit the original canvas')
        return box
    if not (0 <= l < r <= 1 and 0 <= t < b <= 1):
        raise ValueError('Use normalized focus coordinates')
    # Snap multiplication round-off at exact grid lines, e.g. .14 * 100.
    def span(start, end, length):
        left = min(length-1, int(np.nextafter(start*length, np.inf)))
        right = max(left+1, int(np.ceil(np.nextafter(end*length, -np.inf))))
        return left, right
    x0,x1 = span(l,r,w)
    y0,y1 = span(t,b,h)
    return [x0,y0,x1,y1]


def _size(path):
    with path.open('rb') as f:
        head = f.read(24)
    if (path.suffix.lower() != '.png' or len(head) != 24 or
            head[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'):
        raise ValueError('Expected PNG')
    return struct.unpack('>II', head[16:])


def _letter(number):
    value = ''
    while number:
        number, index = divmod(number-1, 26)
        value = chr(65+index)+value
    return value


def _layout(recipe, paths):
    order = recipe['order']
    width = recipe['width']
    ref = recipe.get('reference')
    if (not isinstance(order, list) or not order or not all(isinstance(k, str) and k.strip() for k in order)
            or len(order) != len(paths) or set(order) != set(paths)):
        raise ValueError('Order must name every PNG exactly once')
    if type(width) is not int or width <= 0:
        raise ValueError('Choose a positive delivery width')
    if ref is not None and (ref not in order or len(paths) == 1):
        raise ValueError('Include a style reference and work to compare')
    if type(recipe.get('blind', False)) is not bool:
        raise ValueError('Choose true or false for blind review')
    if type(recipe.get('changes', False)) is not bool:
        raise ValueError('Choose true or false for delivery changes')
    if recipe.get('changes') and len(paths)-int(ref is not None) < 2:
        raise ValueError('Select a baseline and an alternative for change inspection')
    regions = recipe.get('regions', {})
    if not isinstance(regions, dict) or any(not isinstance(k, str) or not k.strip() for k in regions):
        raise ValueError('Name each region and provide a normalized rectangle')
    ground = recipe.get('ground', '808080')
    if not isinstance(ground, str) or not re.fullmatch(r'[0-9a-fA-F]{6}', ground):
        raise ValueError('Use six RGB hex digits for the ground')
    if not isinstance(recipe.get('intent', ''), str):
        raise ValueError('Expected artistic intent as text')
    base = next(k for k in order if k != ref)
    layout = {}
    for key in order:
        w, h = _size(paths[key])
        if not h or width > w:
            raise ValueError('Delivery width must fit every source')
        size = [width, max(1, round(width*h/w))]
        row = dict(label=key, source=[w, h], display=size,
                   role='reference' if key == ref else 'baseline' if key == base else 'alternative')
        if recipe.get('changes') and row['role']=='alternative' and layout[base]['display'] != size:
            raise ValueError('Changes require matching delivery dimensions')
        if regions:
            row['regions'] = {name: dict(boxPx=_rectangle(box, *size)) for name, box in regions.items()}
        if recipe.get('focus') is not None:
            row['focusPx'] = _rectangle(recipe['focus'], *size)
        if recipe.get('protected') is not None and key != ref:
            if key != base and layout[base]['source'] != row['source']:
                raise ValueError('Protected comparisons require matching candidate canvases')
            row['protectedPx'] = _rectangle(recipe['protected'], w, h, pixels=True)
        layout[key] = row
    return layout, base


def _source(recipe, path, row):
    data = path.read_bytes()
    row['sha256'] = hashlib.sha256(data).hexdigest()
    if 'inputs' in recipe and recipe['inputs'][row['label']]['sha256'] != row['sha256']:
        raise ValueError('Changed PNG')
    raw = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED)
    if (raw is None or raw.dtype not in (np.uint8, np.uint16) or
            list(raw.shape[:2][::-1]) != row['source']):
        raise ValueError('Invalid or changed PNG')
    row['decodedBits'] = raw.dtype.itemsize*8
    if raw.ndim == 2:
        return cv2.cvtColor(raw, cv2.COLOR_GRAY2RGBA)
    return cv2.cvtColor(raw, cv2.COLOR_BGRA2RGBA if raw.shape[2] == 4 else cv2.COLOR_BGR2RGBA)


def _verify_crop(rgba, row, original):
    if 'protectedPx' not in row:
        return original
    l, t, r, b = row['protectedPx']
    crop = rgba[t:b, l:r].astype('<u2')
    if rgba.dtype == np.uint8:
        crop *= 257
    row['protectedSha256'] = hashlib.sha256(crop.tobytes()).hexdigest()
    if original is None:
        original = crop
    changed = np.any(crop != original, axis=2)
    row['protectedChanged'] = int(changed.sum())
    row['changedBoundsPx'] = None
    if row['protectedChanged']:
        xs, ys = np.flatnonzero(changed.any(axis=0)), np.flatnonzero(changed.any(axis=1))
        row['changedBoundsPx'] = [l+int(xs[0]), t+int(ys[0]), l+int(xs[-1])+1, t+int(ys[-1])+1]
    return original


def _composite(rgba, row, ground):
    # Composite before scaling so invisible RGB cannot bleed into thin contours.
    if rgba.dtype == np.uint16:
        rgba = np.rint(rgba.astype(np.float32)/257).astype(np.uint8)
    im = Image.fromarray(rgba)
    plate = Image.new('RGB', im.size, '#' + ground)
    plate.paste(im, mask=im.getchannel('A'))
    thumb = cv2.resize(np.asarray(plate), tuple(row['display']), interpolation=cv2.INTER_AREA)
    alpha = cv2.resize(rgba[:, :, 3], tuple(row['display']), interpolation=cv2.INTER_AREA)
    return plate, thumb, alpha


def _shape(light, alpha):
    if np.min(alpha) < 128:
        cut, mask = 'alpha', alpha >= 128
    else:
        field = np.rint(light*2.55).astype(np.uint8)
        level, high = cv2.threshold(field, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
        bright = high != 0
        border = np.concatenate([bright[0], bright[-1], bright[:, 0], bright[:, -1]])
        dark = border.mean() >= 0.5
        mask = ~bright if dark else bright
        cut = ('dark' if dark else 'light') + ' against border'
    moments = cv2.moments(mask.astype(np.uint8), binaryImage=True)
    area = moments['m00']
    center = ([round((moments['m10']/area+.5)/mask.shape[1], 5),
               round((moments['m01']/area+.5)/mask.shape[0], 5)] if area else None)
    report = dict(mode=cut, fraction=round(area/mask.size, 6), centerXY=center)
    if cut != 'alpha':
        report['splitL'] = round(level/2.55, 2)
    return report, Image.fromarray(np.where(mask, 28, 232).astype(np.uint8))


def _edge(lab):
    # Euclidean Lab contrast responds to hue boundaries of equal lightness.
    dx = cv2.Sobel(lab, cv2.CV_32F, 1, 0, scale=.25, borderType=cv2.BORDER_REPLICATE)
    dy = cv2.Sobel(lab, cv2.CV_32F, 0, 1, scale=.25, borderType=cv2.BORDER_REPLICATE)
    return np.sqrt((dx*dx+dy*dy).sum(axis=2))


def _texture(light):
    # Contrast of adjacent 16-level L* pairs. No matrix allocation or edge wrap.
    q = np.minimum(15, (light*.16).astype(np.int16))
    def contrast(axis):
        if q.shape[axis] < 2:
            return None
        return round(float(np.mean(np.diff(q, axis=axis)**2)), 5)
    return dict(horizontal=contrast(1), vertical=contrast(0))


def _region_delta(current, other):
    def difference(a,b):
        return None if a is None or b is None else round(a-b, 5)
    return dict(meanLab=[difference(a,b) for a,b in zip(current['meanLab'],other['meanLab'])],
                texture={k:difference(v,other['texture'][k]) for k,v in current['texture'].items()})


def _changes(thumb, baseline, row, flip):
    """Count exact 8-bit delivery changes separately from perceptual error."""
    mask = np.any(thumb != baseline, axis=2)
    bounds = None
    if mask.any():
        x,y,w,h = cv2.boundingRect(mask.astype(np.uint8))
        bounds = [x,y,x+w,y+h]
    if flip is not None:
        error = np.asarray(flip(baseline, thumb))
        if (error.shape != mask.shape or error.dtype.kind != 'f' or not np.isfinite(error).all()
                or error.min() < 0 or error.max() > 1):
            raise ValueError('Expected a finite FLIP map of the delivery size in [0,1]')
        intensity = error
    else:
        def lab(rgb):
            return cv2.cvtColor(rgb.astype(np.float32)/255, cv2.COLOR_RGB2Lab)
        error = np.linalg.norm(lab(thumb) - lab(baseline), axis=2)
        # Use the same scale across candidates. Do not amplify a tiny maximum to white.
        intensity = 1 - np.exp(-error/20)
    def highest(field, left=0, top=0):
        y,x = np.unravel_index(field.argmax(), field.shape)
        peak = float(field[y,x])
        return dict(peak=peak, peakXY=[left+int(x),top+int(y)] if peak else None)

    row['changes'] = dict(pixels=int(mask.sum()), boundsPx=bounds,
                          metric='FLIP' if flip is not None else 'Lab76', **highest(error))
    for region in row.get('regions', {}).values():
        l,t,r,b = region['boxPx']
        field = error[t:b,l:r]
        region.update(changedPixels=int(mask[t:b,l:r].sum()),
                      meanDifference=float(field.mean(dtype=np.float64)), **highest(field,l,t))
    color = cv2.applyColorMap(np.rint(intensity*255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    return Image.fromarray(cv2.cvtColor(color, cv2.COLOR_BGR2RGB))


def _panels(thumb, alpha, row):
    lab = cv2.cvtColor(thumb.astype(np.float32)/255, cv2.COLOR_RGB2Lab)
    light = lab[:, :, 0]
    row['texture'] = _texture(light)
    for region in row.get('regions', {}).values():
        l,t,r,b = region['boxPx']
        means = lab[t:b,l:r].mean(axis=(0,1), dtype=np.float64)
        region.update(texture=_texture(light[t:b,l:r]), meanLab=np.round(means,3).tolist())
    bands = np.digitize(light, [100/3, 200/3])
    values = Image.fromarray(np.array([34, 127, 227], np.uint8)[bands])
    row['darkMidLight'] = [round(float((bands == n).mean()), 6) for n in range(3)]
    row['meanLab'] = [round(float(x), 3) for x in lab.mean(axis=(0, 1), dtype=np.float64)]
    row['lightnessP10P50P90'] = np.round(np.percentile(light, [10, 50, 90]), 2).tolist()
    row['meanChroma'] = round(float(np.hypot(lab[:, :, 1], lab[:, :, 2]).mean()), 3)
    row['shape'], shape = _shape(light, alpha)
    edges = _edge(lab)
    sigma = max(1., min(edges.shape)/80)
    broad = _edge(cv2.GaussianBlur(lab, (0, 0), sigma))
    fine = np.maximum(edges - broad, 0)
    row['edges'] = dict(blurSigmaPx=round(sigma, 3), mean=round(float(edges.mean()), 4),
                        broadMean=round(float(broad.mean()), 4), fineMean=round(float(fine.mean()), 4))
    # One transfer function across all images, including the reference.
    color = np.full_like(lab, (13, 28, 34))
    color += (1-np.exp(-broad/12))[:, :, None] * (43, 166, 169)
    color += (1-np.exp(-fine/27))[:, :, None] * (238, 159, 64)
    edge_panel = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8))
    if 'focusPx' in row:
        l, t, r, b = row['focusPx']
        share = float(edges[t:b,l:r].sum()/edges.sum()) if edges.sum() else None
        row['focus'] = dict(fraction=round((r-l)*(b-t)/edges.size, 6), edgeShare=share,
                            meanL=round(float(light[t:b,l:r].mean()), 3))
        ImageDraw.Draw(edge_panel).rectangle((l, t, r-1, b-1), outline='#ffffff')
    delivered = Image.fromarray(thumb)
    chips = delivered.quantize(colors=8, method=Image.Quantize.MAXCOVERAGE, kmeans=1).convert('RGB')
    row['palette'] = [dict(rgb=bytes(rgb).hex(), fraction=round(count/light.size, 6))
                      for count, rgb in sorted(chips.getcolors(), reverse=True)]
    return [delivered, values, shape, edge_panel]


def _font(size, bold=False):
    if os.name == 'nt':
        path = Path(os.environ['SystemRoot']) / 'Fonts' / ('segoeuib.ttf' if bold else 'segoeui.ttf')
    else:
        path = Path('/usr/share/fonts/truetype/dejavu') / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    if path.is_file():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def _label(draw, xy, text, font, color, width):
    text = ' '.join(text.split())
    if font.getlength(text) > width:
        a, b = 0, len(text)
        while b-a > 1:
            m = (a+b)//2
            if font.getlength(text[:m]+'...') > width:
                b = m
            else:
                a = m
        text = text[:a]+'...'
    draw.text(xy, text, font=font, fill=color)


class _Board:
    ink = '#152a31'
    paper = '#f5f2eb'
    teal = '#126c6e'

    def __init__(self, recipe, layout):
        self.width = recipe['width']
        self.blind = recipe.get('blind', False)
        self.columns = ['Delivery', 'Value groups', 'Shape', 'Edges']
        if (not self.blind and recipe.get('protected') is not None) or recipe.get('focus') is not None:
            self.columns.append('Detail')
        self.show_changes = recipe.get('changes', False) and not self.blind
        if self.show_changes:
            self.columns.append('Change vs baseline')
        self.views = [] if self.blind else recipe.get('critique',{}).get('proofs',[])
        self.crop = not self.blind and 'cropAspect' in recipe.get('critique',{})
        self.columns.extend('Proof / '+key for key in self.views)
        if self.crop:
            self.columns.append('Crop study')
        self.cell = max(self.width, 192)
        self.gap = max(14, self.cell//22)
        self.margin = 2*self.gap
        self.step = self.cell + self.gap
        self.span = self.margin*2 + self.step*len(self.columns) - self.gap
        self.head = 124
        self.height = self.head + sum(self.row_height(row) for row in layout.values())
        self.title = _font(24, True)
        self.strong = _font(16, True)
        self.small = _font(13)

    def x(self, index):
        return self.margin + self.step*index

    def row_height(self, row):
        strips = (len(row.get('regions', {}))+len(self.columns)-1)//len(self.columns)
        return row['display'][1]+99+strips*94

    def header(self, recipe):
        page = Image.new('RGB', (self.span, self.head), self.ink)
        draw = ImageDraw.Draw(page)
        x = self.margin
        title = 'Blind comparison' if self.blind else recipe.get('intent') or 'Visual comparison'
        _label(draw, (x, 16), title, self.title, self.paper,
               self.span-2*x)
        legend = f"At {self.width} px    /    Ground #{recipe.get('ground', '808080').upper()}"
        draw.text((x, 57), legend, fill='#adcacc', font=self.small)
        if recipe.get('regions'):
            draw.text((self.x(1),57),'H / V   local contrast',font=self.small,fill='#adcacc')
        if self.show_changes:
            start = self.x(self.columns.index("Change vs baseline"))
            draw.text((start,57),'Low',font=self.small,fill=self.paper)
            draw.text((start+145,57),'High',font=self.small,fill=self.paper)
            gradient = np.tile(np.linspace(0,255,100,dtype=np.uint8),(10,1))
            colors = cv2.applyColorMap(gradient,cv2.COLORMAP_INFERNO)
            page.paste(Image.fromarray(cv2.cvtColor(colors,cv2.COLOR_BGR2RGB)),(start+36,61))
        for col, text in enumerate(self.columns):
            draw.text((self.x(col), 91), text, fill='#ffcb86', font=self.strong)
        draw.text((self.x(2), 57), 'Teal   broad edges', font=self.small, fill='#79e1d4')
        draw.text((self.x(3), 57), 'Amber   fine edges', font=self.small, fill='#ffcb86')
        return page

    def region_strip(self, page, draw, row, delivered):
        # Match the same relative rectangles across canvases. A crop is an observation,
        # not a detected object and not a claim about the cause of a texture change.
        for i,(name,region) in enumerate(row.get('regions', {}).items()):
            line, col = divmod(i,len(self.columns))
            x = self.x(col)
            y = row['display'][1]+88+94*line
            detail = delivered.crop(region['boxPx'])
            factor = 70/max(detail.size)
            size = tuple(max(1, round(value*factor)) for value in detail.size)
            crop = detail.resize(size, Image.Resampling.NEAREST if factor>1 else Image.Resampling.LANCZOS)
            page.paste(crop,(x+(70-size[0])//2, y+(70-size[1])//2))
            label = 'Region '+str(i+1) if self.blind else name
            _label(draw,(x+80,y),label,self.strong,self.teal,self.cell-80)
            def reading(v):
                return '-' if v is None else f'{v:.2f}'
            texture = region['texture']
            text = 'H '+reading(texture['horizontal'])+'   V '+reading(texture['vertical'])
            _label(draw,(x+80,y+26),text,self.small,self.ink,self.cell-80)
            caption = f"Mean L*   {region['meanLab'][0]:.1f}"
            if self.show_changes and 'changedPixels' in region:
                changed = f"{region['changedPixels']} changed px"
                caption += '   /   '+changed
                if self.small.getlength(caption) > self.cell-80:
                    caption = changed
            _label(draw,(x+80,y+48),caption,self.small,self.ink,self.cell-80)

    def row(self, number, row, panels, plate, difference, probes):
        width, h = row['display']
        page = Image.new('RGB', (self.span, self.row_height(row)), self.paper)
        draw = ImageDraw.Draw(page)
        x = self.margin
        label = 'STUDY   '+_letter(number) if self.blind else f"{number:02}    {row['role'].upper()}"
        draw.text((x, 14), label, font=self.strong, fill=self.teal)
        if not self.blind:
            _label(draw, (self.x(1), 14), row['label'], self.strong, self.ink, self.cell)
        # Give minority hues a visible chip. The JSON preserves actual area fractions.
        start, end = self.x(2), self.span-self.margin
        colors = row['palette']
        for i, chip in enumerate(colors):
            a = start+round((end-start)*i/len(colors))
            b = start+round((end-start)*(i+1)/len(colors))
            draw.rectangle((a, 12, b-2, 36), fill='#'+chip['rgb'])
        for col, panel in enumerate(panels):
            page.paste(panel, (self.x(col)+(self.cell-width)//2, 47))
        source = '' if self.blind else f"{row['source'][0]} x {row['source'][1]} to "
        captions = [source+f'{width} x {h}',
                    '   /   '.join(f'{v:.0%}' for v in row['darkMidLight']),
                    f"{row['shape']['mode']}   {row['shape']['fraction']:.0%}"]
        if 'focus' in row and row['focus']['edgeShare'] is not None:
            f = row['focus']
            captions.append(f"{f['edgeShare']:.0%} edge in {f['fraction']:.0%} area")
        else:
            captions.append('No edge contrast' if not row['edges']['mean'] else 'Lab contrast')
        if 'Detail' in self.columns:
            detail = None
            if not self.blind and 'protectedPx' in row:
                detail = plate.crop(row['protectedPx'])
                captions.append('Original pixels' if row['role']=='baseline' else
                                f"{row['protectedChanged']} changed pixels")
            elif 'focusPx' in row:
                detail = panels[0].crop(row['focusPx'])
                captions.append('Focus at delivery scale')
            else:
                captions.append('Reference only')
            if detail is not None:
                factor = min(self.cell/detail.width, h/detail.height)
                size = (max(1, round(detail.width*factor)), max(1, round(detail.height*factor)))
                display = detail.resize(size, Image.Resampling.NEAREST if factor > 1 else Image.Resampling.LANCZOS)
                page.paste(display, (self.x(4)+(self.cell-size[0])//2, 47+(h-size[1])//2))
        if self.show_changes:
            if difference is None:
                difference = panels[0].convert('L')
                captions.append('Baseline' if row['role']=='baseline' else 'Reference only')
            else:
                c = row['changes']
                captions.append(f"{c['metric']}   /   {c['pixels']} changed px")
            page.paste(difference, (self.x(len(captions)-1)+(self.cell-width)//2,47))
        for key,preview in zip(self.views,probes):
            page.paste(Image.fromarray(preview),(self.x(len(captions))+(self.cell-width)//2,47))
            captions.append('Linear luminance' if key=='gray' else 'Machado simulation')
        if self.crop:
            crop = row['cropStudy']
            image = panels[0].crop(crop['boxPx'])
            page.paste(image,(self.x(len(captions))+(self.cell-image.width)//2,47+(h-image.height)//2))
            captions.append(f"{crop['subjectFraction']:.0%} of subject box")
        self.region_strip(page,draw,row,panels[0])
        for col, text in enumerate(captions):
            _label(draw, (self.x(col), h+56), text, self.small, self.ink, self.cell)
        draw.line((x, page.height-1, self.span-x, page.height-1), fill='#b7c6c3')
        return page


def _write_board(stream, board, pages):
    # Incremental PNG scanlines keep working memory independent of row count.
    def chunk(tag, data):
        stream.write(struct.pack('>I', len(data)))
        stream.write(tag)
        stream.write(data)
        stream.write(struct.pack('>I', zlib.crc32(data, zlib.crc32(tag))))
    stream.write(b'\x89PNG\r\n\x1a\n')
    chunk(b'IHDR', struct.pack('>IIBBBBB', board.span, board.height, 8, 2, 0, 0, 0))
    compressor = zlib.compressobj()
    for page in pages:
        for y in range(page.height):
            line = page.crop((0, y, page.width, y+1)).tobytes()
            data = compressor.compress(b'\0'+line)
            if data:
                chunk(b'IDAT', data)
    chunk(b'IDAT', compressor.flush())
    chunk(b'IEND', b'')


def _panorama(recipe, paths, board, rows, flip):
    yield board.header(recipe)
    original = baseline = None
    for number, row in enumerate(rows, 1):
        rgba = _source(recipe, paths[row['label']], row)
        original = _verify_crop(rgba, row, original)
        plate, thumb, alpha = _composite(rgba, row, recipe.get('ground', '808080'))
        del rgba
        difference = None
        if recipe.get('changes'):
            if row['role']=='baseline':
                baseline = thumb
            elif row['role']=='alternative':
                difference = _changes(thumb, baseline, row, flip)
                if 'flipPpd' in recipe:
                    row['changes']['flipPpd'] = recipe['flipPpd']
        panels = _panels(thumb, alpha, row)
        probes = []
        if 'critique' in recipe:
            probes = inspect_read(recipe['critique'], row, thumb,
                                  lambda name,w,h: _rectangle(recipe['regions'][name],w,h))
        yield board.row(number, row, panels, plate, difference, probes)
        del panels,probes
        del plate, thumb, alpha, difference


def _style(row, ref):
    return dict(meanLab=[round(a-b, 3) for a,b in zip(row['meanLab'], ref['meanLab'])],
                meanChroma=round(row['meanChroma']-ref['meanChroma'], 3),
                lightnessP10P50P90=[round(a-b, 2) for a,b in zip(row['lightnessP10P50P90'],
                                                                   ref['lightnessP10P50P90'])],
                valueFractions=[round(a-b, 6) for a,b in zip(row['darkMidLight'],ref['darkMidLight'])],
                meanEdge=round(row['edges']['mean']-ref['edges']['mean'], 4))


def compare(recipe, paths, out, flip=None):
    """Write the viewing board and source-linked observations without ranking images."""
    recipe = dict(recipe)
    recipe.setdefault('order', list(paths))
    if 'width' not in recipe:
        recipe['width'] = min([320] + [_size(path)[0] for path in paths.values()])
    if 'flipPpd' in recipe and flip is None:
        raise ValueError('A FLIP adapter is required when flipPpd is specified')
    if flip is not None:
        if not callable(flip):
            raise ValueError('Expected a FLIP adapter')
        if type(recipe.get('changes', True)) is not bool:
            raise ValueError('Choose true or false for delivery changes')
        recipe['changes'] = True
    layout, base = _layout(recipe, paths)
    if 'critique' in recipe:
        critique_spec(recipe)
    board = _Board(recipe, layout)
    ref = recipe.get('reference')
    rows = list(layout.values())
    target = out/'board.png'
    evidence = out/'observations.json'
    if target.exists() or evidence.exists():
        raise FileExistsError('Choose a fresh output')
    with target.open('xb') as stream:
        try:
            _write_board(stream, board, _panorama(recipe, paths, board, rows, flip))
        except Exception:
            stream.close()
            target.unlink()
            raise
    with target.open('rb') as stream:
        board_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
    if ref is not None:
        for key, row in layout.items():
            if key != ref:
                row['minusReference'] = _style(row, layout[ref])
    for key, row in layout.items():
        for name,region in row.get('regions', {}).items():
            if row['role']=='alternative':
                region['minusBaseline'] = _region_delta(region,layout[base]['regions'][name])
            if ref is not None and key != ref:
                region['minusReference'] = _region_delta(region,layout[ref]['regions'][name])
    if 'critique' in recipe:
        for row in rows:
            critique_delta(row,layout[base],layout.get(ref))
    changed = {k: row['protectedChanged'] for k,row in layout.items()
               if k != base and 'protectedChanged' in row}
    doc = dict(version=1, boardSha256=board_hash, baseline=base, reference=ref,
               intent=recipe.get('intent', ''), width=recipe['width'], ground=recipe.get('ground', '808080'),
               rows=rows, protectedChanged=changed)
    if board.blind:
        doc['answerKey'] = {_letter(i): key for i, key in enumerate(layout, 1)}
    with evidence.open('x', encoding='utf8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, allow_nan=False)
    with evidence.open('rb') as f:
        pin = hashlib.file_digest(f, 'sha256').hexdigest()
    result = dict(main='board.png', observationsSha256=pin, rows=len(rows))
    if not board.blind:
        result.update(baseline=base, reference=ref, protectedChanged=changed)
        if 'critique' in recipe:
            result['critique'] = {k: {name: value for name,value in row['critique'].items()
                                      if name != 'samples'} for k,row in layout.items()}
    return result
