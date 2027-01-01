"""Editable local SVG, silhouette extraction and delivery-size proofs."""
import math
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET


def curve(points, tension=1.0):
    """Uniform Catmull-Rom tangents shared by adjoining cubic segments."""
    if len(points) < 2 or not math.isfinite(tension):
        raise ValueError('Specify at least two knots')
    def point(p):
        x, y = map(float, p)
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError('Non-finite point')
        return f'{x:.6f},{y:.6f}'
    knots = [points[0], *points, points[-1]]
    path = ['M'+point(points[0])]
    for a,b,c,d in zip(knots, knots[1:], knots[2:], knots[3:]):
        h = [y + tension*(z-x)/6 for x,y,z in zip(a,b,c)]
        k = [z - tension*(w-y)/6 for y,z,w in zip(b,c,d)]
        path.append('C'+' '.join(map(point, (h,k,c))))
    return ' '.join(path)


def silhouette(path, tolerance):
    import cv2
    import numpy as np
    src = cv2.imdecode(np.frombuffer(path.read_bytes(),np.uint8), cv2.IMREAD_UNCHANGED)
    if src is None or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError('Check tracing input')
    h,w = src.shape[:2]
    if src.ndim == 3 and src.shape[2] == 4 and src[:,:,3].min() < 255:
        mask = src[:,:,3]
    else:
        gray = src if src.ndim == 2 else cv2.cvtColor(src, cv2.COLOR_BGR2GRAY)
        mask = cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]
    contours,_ = cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    shape = []
    for part in contours:
        points = cv2.approxPolyDP(part,tolerance,True).reshape(-1,2)
        if len(points) >= 3:
            shape.append('M'+' '.join(f'{x},{y}' for x,y in points)+'Z')
    if not shape:
        raise ValueError('No closed silhouette')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><path fill-rule="evenodd" d="{" ".join(shape)}"/></svg>'


def _vector_palette(root, colors):
    # Simultaneous replacement leaves references, text and IDs alone.
    if not all(isinstance(c, str) and re.fullmatch('#[0-9a-fA-F]{6}', c)
               for pair in colors.items() for c in pair):
        raise ValueError('Palette entries must use #RRGGBB')
    replacements = {a.lower(): b for a, b in colors.items()}
    if len(replacements) != len(colors):
        raise ValueError('Ambiguous palette entry')
    for element in root.iter():
        for paint in ('fill', 'stroke', 'stop-color'):
            key = element.get(paint, '').lower()
            if key in replacements:
                element.set(paint, replacements[key])


def _vector_type(inkscape, config, root, ids, ns, out):
    """Fit live text using ink bearings from the same renderer as the proofs."""
    import tempfile
    import unicodedata

    def numbers(values, count):
        if (not isinstance(values, list) or len(values) != count
                or any(type(x) not in (int, float) or not math.isfinite(x) for x in values)):
            raise ValueError('Expected finite typography dimensions')
        return values

    def alignment(kind, choices):
        if kind not in choices:
            raise ValueError('Choose ' + ', '.join(choices))
        return choices.index(kind) / 2

    sheet = ET.Element(ns+'svg')
    jobs, scales = [], {}
    for block in config['blocks']:
        name, role = block['id'], block['style']
        if (not isinstance(name, str) or not re.fullmatch(r'[\w.-]+', name)
                or name in ids or role not in config['styles']):
            raise ValueError('Specify a new block id and a declared style')
        ids.add(name)
        style = config['styles'][role]
        family, fill = style['family'], style['fill']
        size, tracking, word, leading = numbers([style['size'], style.get('tracking', 0),
                                                style.get('wordSpacing', 0), style.get('leading', 1.2)], 4)
        weight, italic = style.get('weight', 400), style.get('italic', False)
        if (not re.fullmatch(r'[\w .-]+', family) or not family.strip()
                or not re.fullmatch('#[0-9a-fA-F]{6}', fill)
                or type(weight) is not int or weight not in range(100, 901, 100)
                or type(italic) is not bool or size <= 0 or leading <= 0):
            raise ValueError('Check font family, color, weight, italic, size and leading')
        x, y, w, h = numbers(block['box'], 4)
        dx, dy = numbers(block.get('nudge', [0, 0]), 2)
        ax = alignment(block.get('align', 'left'), ['left', 'center', 'right'])
        ay = alignment(block.get('vertical', 'top'), ['top', 'middle', 'bottom'])
        baseline = numbers([block['baseline']], 1)[0] + dy if 'baseline' in block else None
        copy = unicodedata.normalize('NFC', block['text']).splitlines()
        if not copy or not all(line.strip() for line in copy) or min(w, h) <= 0:
            raise ValueError('Use nonempty text lines and a positive box')
        lines = []
        for line in copy:
            attrs = {'font-family': family, 'font-size': str(size), 'font-weight': str(weight),
                     'font-style': 'italic' if italic else 'normal', 'letter-spacing': str(size*tracking),
                     'word-spacing': str(size*word), 'text-anchor': 'start', 'stroke': 'none', 'fill': fill}
            node = ET.SubElement(sheet, ns+'text', attrs, id=f'ink{len(sheet)}', x='0', y='0')
            node.text = line
            lines.append(node)
        jobs.append(dict(name=name, role=role, lines=lines, size=size, step=size*leading,
                         x=x+dx, y=y+dy, w=w, h=h, ax=ax, ay=ay, baseline=baseline))
    if not jobs:
        raise ValueError('Specify text blocks')
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        probe = Path(tmp)/'type.svg'
        ET.ElementTree(sheet).write(probe, encoding='utf-8')
        query = subprocess.run([inkscape, str(probe), '--query-all'], check=True,
                               stdin=subprocess.DEVNULL, capture_output=True).stdout
    ink = {}
    for row in query.decode('utf8').splitlines():
        key, *values = row.split(',')
        if key.startswith('ink'):
            ink[key] = numbers(list(map(float, values)), 4)
    for job in jobs:
        name, role, lines, step = job['name'], job['role'], job['lines'], job['step']
        if any(t.get('id') not in ink for t in lines):
            raise ValueError('Missing text in Inkscape query for ' + name)
        bounds = [ink[t.get('id')] for t in lines]
        width = max(b[2] for b in bounds)
        top = min(b[1]+i*step for i,b in enumerate(bounds))
        height = max(b[1]+b[3]+i*step for i,b in enumerate(bounds)) - top
        if min(width, height) <= 0:
            raise ValueError('No measurable type in ' + name)
        scales[role] = min(scales.get(role, 1), job['w']/width, job['h']/height)
        job.update(bounds=bounds, width=width, top=top, height=height)

    evidence = []
    for job in jobs:
        name, role, lines, step = job['name'], job['role'], job['lines'], job['step']
        bounds, width, top, height = job['bounds'], job['width'], job['top'], job['height']
        scale, ax = scales[role], job['ax']
        left = job['x'] + (job['w']-scale*width)*ax
        upper = job['y'] + (job['h']-scale*height)*job['ay']
        if job['baseline'] is not None:
            upper = job['baseline'] + scale*top
        group = ET.SubElement(root, ns+'g', id=name, transform=f'translate({left} {upper}) scale({scale})')
        for i, (node, (bearing, _, span, _)) in enumerate(zip(lines, bounds)):
            del node.attrib['id']
            node.set('x', str((width-span)*ax-bearing))
            node.set('y', str(i*step-top))
            group.append(node)
        gaps = [step+b[1]-a[1]-a[3] for a,b in zip(bounds, bounds[1:])]
        evidence.append(dict(id=name, style=role, size=job['size']*scale, baseline=upper-scale*top,
                             ink=[left, upper, scale*width, scale*height],
                             lineGaps=[gap*scale for gap in gaps]))
    return evidence


def vector_set(inkscape, recipe, inputs, out):
    from PIL import Image, ImageStat
    svg = (inputs['svg'].read_text(encoding='utf-8-sig') if 'svg' in inputs else
           silhouette(inputs['trace'],recipe.get('simplify',1.0)))
    if '<!' in svg or '<?' in svg.lstrip().removeprefix('<?xml'):
        raise ValueError('Use self-contained SVG markup')
    ns = '{http://www.w3.org/2000/svg}'
    ET.register_namespace('',ns[1:-1])
    root = ET.fromstring(svg)
    if root.tag != ns+'svg':
        raise ValueError('Expected SVG')
    for item in recipe.get('curves',[]):
        ET.SubElement(root,ns+'path',id=item['name'],d=curve(item['points'],item.get('tension',1)),
                      fill='none',stroke=item['stroke'],attrib={'stroke-width':str(item['width'])})
    ids = set()
    for el in root.iter():
        if el.tag not in {ns+t for t in ('svg','title','desc','defs','g','path','circle','rect','line',
                'ellipse','polygon','polyline','text','tspan','use','clipPath','mask','pattern','symbol',
                'linearGradient','radialGradient','stop')}:
            raise ValueError('Export plain SVG with local shapes and text')
        if 'id' in el.attrib:
            if el.get('id') in ids:
                raise ValueError('Duplicate id')
            ids.add(el.get('id'))
        for k,v in el.attrib.items():
            name = k.split('}')[-1].lower()
            clean = re.sub(r'url\(#[\w.-]+\)','',v,flags=re.I)
            if (name.startswith('on') or name in ('base','style') or
                name=='href' and not re.fullmatch(r'#[\w.-]+',v) or
                re.search(r'url|[\\:@]|/\*',clean,re.I)):
                raise ValueError('Use presentation attributes and local fragment references')
    typography = (_vector_type(inkscape, recipe['typography'], root, ids, ns, out)
                  if 'typography' in recipe else [])
    _vector_palette(root, recipe.get('palette', {}))
    path = out/'editable.svg'
    ET.ElementTree(root).write(path,encoding='utf-8')
    def invoke(*args):
        return subprocess.run([inkscape,str(path),*args],check=True,stdin=subprocess.DEVNULL,
                              capture_output=True).stdout
    def operands(tree):
        # Do not select a reference shape inside a mask, symbol or clip definition.
        shapes = {}
        for element in tree:
            if element.tag in (ns+'svg', ns+'g'):
                shapes.update(operands(element))
            elif element.get('id') and element.tag in {
                    ns+t for t in ('path','circle','rect','ellipse','line','polyline','polygon')}:
                shapes[element.get('id')] = element
        return shapes

    shapes = operands(root)
    performed = []
    for boolean in recipe.get('booleans',[]):
        op = boolean['op']
        names = boolean['ids']
        if (op not in ('union','intersection','difference','exclusion')
                or not isinstance(names, list) or len(names) < 2
                or not all(isinstance(n, str) and n in shapes and re.fullmatch(r'[\w.-]+', n)
                           for n in names) or len(set(names)) != len(names)):
            raise ValueError('Choose distinct existing shapes and a Boolean operation')
        result = out/'boolean.svg'
        invoke('--actions=select-by-id:'+','.join(names)+';path-'+op,
               '--export-filename='+str(result))
        # Inkscape may exit successfully even if no Boolean was performed.
        # Require one nonempty result path and re-resolve names for the next edit.
        updated = operands(ET.parse(result).getroot())
        survivors = set(names).intersection(updated)
        if len(survivors) != 1:
            raise ValueError(f'{op} did not produce one named path. Check selection and overlap.')
        remaining = survivors.pop()
        shape = updated[remaining]
        if shape.tag != ns+'path' or not shape.get('d','').strip():
            raise ValueError(f'{op} did not produce an editable path')
        performed.append(dict(op=op, ids=names, result=remaining))
        shapes = updated
        result.replace(path)
    bounds = invoke('--query-all').decode('utf8',errors='replace').splitlines()
    proofs=[]
    for width in recipe['widths']:
        if type(width)!=int or width<=0:
            raise ValueError('Use a positive integer output width')
        png = out/f'{width}.png'
        invoke('--export-width='+str(width),'--export-filename='+str(png))
        with Image.open(png) as src:
            if src.width!=width or not src.convert('RGBA').getbbox():
                raise ValueError('Missing artwork')
            rgba = src.convert('RGBA')
            for bg in recipe.get('grounds',['ffffff','141924']):
                if not re.fullmatch('[a-fA-F0-9]{6}',bg):
                    raise ValueError('Expected RGB background')
                flat = Image.new('RGBA',src.size,'#'+bg)
                flat.alpha_composite(rgba)
                name=f'{width}-{bg}.png'
                flat.convert('RGB').save(out/name)
                proofs.append(dict(file=name, size=list(src.size), inkBox=rgba.getbbox(),
                                   lumaDeviation=ImageStat.Stat(flat.convert('L')).stddev[0]))
    if not proofs:
        raise ValueError('Choose delivery sizes and backgrounds')
    return dict(main='editable.svg',bounds=bounds,proofs=proofs,booleans=performed,typography=typography)
