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


def _type_words(text, keep):
    """Split only at ordinary spaces. Retain explicit glue and protected spans."""
    import unicodedata

    def compact(s):
        return re.sub(r'[ \t]+', ' ', s).strip(' ')

    text = compact(text)
    protected = set()
    for phrase in keep:
        phrase = compact(unicodedata.normalize('NFC', phrase))
        spaces = [i for i,c in enumerate(phrase) if c == ' ']
        if not spaces:
            continue
        start = text.find(phrase)
        while start != -1:
            end = start + len(phrase)
            if not ((start and text[start-1].isalnum() and phrase[0].isalnum()) or
                    (end < len(text) and phrase[-1].isalnum() and text[end].isalnum())):
                protected.update(start+i for i in spaces)
            start = text.find(phrase, start+1)
    words = []
    start = 0
    for i, ch in enumerate(text):
        if (ch == ' ' and i not in protected and text[i-1] not in '([{“‘«\u2060\u200d'
                and text[i+1] not in ')]}”’»,.!?:;\u2060\u200d'
                and not unicodedata.category(text[i+1]).startswith('M')):
            words.append(text[start:i])
            start = i+1
    return [*words, text[start:]]


def _type_balance(words, metrics, width):
    """Fewest lines at nominal size, then least squared slack including the last."""
    # Infer advances including a space from repeated ink. Track both edges
    # because italic bearings and accents change the first and last glyph.
    spans = [metrics[word] for word in words]
    width = max(width, max(w for _, w, _ in spans))
    count = len(words)
    best = [None]*(count+1)
    best[0] = (0, 0, 0)
    for start in range(count):
        lines, slack, _ = best[start]
        cursor, left, right = 0, math.inf, -math.inf
        for i in range(start, count):
            offset, ink, advance = spans[i]
            left = min(left, cursor+offset)
            right = max(right, cursor+offset+ink)
            remaining = width-(right-left)
            if remaining < 0 and i > start:
                break
            cost = (lines+1, slack + remaining*remaining, start)
            if best[i+1] is None or cost < best[i+1]:
                best[i+1] = cost
            cursor += advance
        if best[count] and best[count][0] == 1:
            return [' '.join(words)]
    rows = []
    end = count
    while end:
        start = best[end][2]
        rows.append(' '.join(words[start:end]))
        end = start
    return rows[::-1]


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

    def label(sheet, attrs, text):
        node = ET.SubElement(sheet, ns+'text', attrs, id=f'ink{len(sheet)}', x='0', y='0')
        node.text = text
        return node

    def measure(sheet):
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
        if any(node.get('id') not in ink for node in sheet):
            raise ValueError('Missing text in Inkscape query')
        return ink

    sheet = ET.Element(ns+'svg')
    jobs, scales, units = [], {}, {}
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
        wrap, keep = block.get('wrap', 'manual'), block.get('keep', [])
        if (wrap not in ('manual', 'balanced') or not isinstance(keep, list)
                or any(not isinstance(t, str) or not t.strip() or t.splitlines() != [t] for t in keep)):
            raise ValueError('Use manual or balanced wrap and a list of nonempty single-line phrases')
        attrs = {'font-family': family, 'font-size': str(size), 'font-weight': str(weight),
                 'font-style': 'italic' if italic else 'normal', 'letter-spacing': str(size*tracking),
                 'word-spacing': str(size*word), 'text-anchor': 'start', 'stroke': 'none', 'fill': fill}
        if wrap == 'balanced':
            copy = [_type_words(line, keep) for line in copy]
            for paragraph in copy:
                for unit in paragraph:
                    if (role, unit) not in units:
                        units[role, unit] = label(sheet, attrs, unit), label(sheet, attrs, unit+' '+unit)
        jobs.append(dict(name=name, role=role, copy=copy, attrs=attrs, balanced=wrap == 'balanced',
                         size=size, step=size*leading,
                         x=x+dx, y=y+dy, w=w, h=h, ax=ax, ay=ay, baseline=baseline))
    if not jobs:
        raise ValueError('Specify text blocks')
    if units:
        metrics = {}
        ink = measure(sheet)
        for (role, word), (single, pair) in units.items():
            left, _, span, _ = ink[single.get('id')]
            advance = ink[pair.get('id')][2] - span
            metrics.setdefault(role, {})[word] = (left, span, advance)
    # Re-shape selected full lines to account for contextual kerning, then
    # apply the existing uniform role fit to these measured bounds.
    sheet = ET.Element(ns+'svg')
    for job in jobs:
        copy = job['copy']
        if job['balanced']:
            copy = [row for words in copy for row in _type_balance(words, metrics[job['role']], job['w'])]
        job['lines'] = [label(sheet, job['attrs'], line) for line in copy]
    ink = measure(sheet)
    for job in jobs:
        name, role, lines, step = job['name'], job['role'], job['lines'], job['step']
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
        if job['balanced']:
            evidence[-1].update(lines=[node.text for node in lines], lineWidths=[b[2]*scale for b in bounds])
    return evidence



def _ink_beziers(edge, error):
    """Chord parameters and tangent-constrained least squares (Schneider, 1990).
    Split iteratively so long pen records don't exhaust Python's call stack.
    """
    def unit(i):
        a, b = edge[max(i-1,0)], edge[min(i+1,len(edge)-1)]
        d = math.dist(a,b)
        return ((b[0]-a[0])/d, (b[1]-a[1])/d) if d else (0,0)

    def handle(p, v, length):
        return p[0]+v[0]*length, p[1]+v[1]*length

    spans = [(0,len(edge)-1)]
    while spans:
        i,j = spans.pop()
        a,b = edge[i],edge[j]
        u,v = unit(i),unit(j)
        s = [0.]
        for k in range(i,j):
            s.append(s[-1]+math.dist(edge[k],edge[k+1]))
        if not s[-1]:
            continue
        if j == i+1:
            yield handle(a,u,s[-1]/3),handle(b,v,-s[-1]/3),b
            continue
        rows = []
        aa = bb = ab = ax = bx = 0.
        for k in range(i+1,j):
            t = s[k-i]/s[-1]
            f,g = 3*t*(1-t)**2, -3*t*t*(1-t)
            mix = t*t*(3-2*t)
            x,y = (edge[k][q]-a[q]-(b[q]-a[q])*mix for q in (0,1))
            rows.append((x,y,f,g))
            aa += f*f
            bb += g*g
            ab += f*g*(u[0]*v[0]+u[1]*v[1])
            ax += f*(x*u[0]+y*u[1])
            bx += g*(x*v[0]+y*v[1])
        det = aa*bb-ab*ab
        l,r = ((bb*ax-ab*bx)/det, (aa*bx-ab*ax)/det) if det>0 else (0,0)
        if not (0 < l <= s[-1] and 0 < r <= s[-1]):
            l = r = s[-1]/3
        miss,split = max((math.hypot(x-f*l*u[0]-g*r*v[0],y-f*l*u[1]-g*r*v[1]),k)
                         for k,(x,y,f,g) in enumerate(rows,i+1))
        if miss <= error:
            yield handle(a,u,l),handle(b,v,-r),b
        else:
            spans.extend([(split,j),(i,split)])


def _ink_damp(samples, distance):
    """Symmetric pressure response in SVG units, preserving the recorded path.

    Integrate the first-order exponential response exactly over each linear
    pressure interval. This makes subdivision of a segment immaterial. The
    complementary pass removes directional lag, with endpoint weights chosen
    to reproduce linear ramps. A pen lift is a boundary in both directions.
    """
    def sweep(indices):
        result = []
        for i in indices:
            point, pressure = samples[i]
            if not result or pressure == 0:
                filtered, reach = pressure, 0.
            else:
                step = math.dist(previous, point) / distance
                decay = math.exp(-step)
                gain = -math.expm1(-step)
                mean = gain/step if step else 1.
                filtered = decay*filtered + (mean-decay)*prior + (1-mean)*pressure
                reach = gain + decay*reach
            result.append((filtered, reach))
            previous, prior = point, pressure
        return result

    indices = range(len(samples))
    forward, backward = sweep(indices), sweep(reversed(indices))
    output = []
    for (point, pressure), (a, left), (b, right) in zip(samples, forward, reversed(backward)):
        if left and right:
            pressure = min(1., max(0., (right*a + left*b)/(left+right)))
        output.append((point, pressure))
    return output


def ink_outline(item):
    """An editable perimeter from explicit pressure, taper lengths and nib angle."""
    def number(v):
        if type(v) not in (int,float) or not math.isfinite(v):
            raise ValueError('Use finite pen measurements')
        return v

    width = number(item['width'])
    error = number(item.get('fit',width/32))
    ratio = number(item.get('aspect',1))
    angle = math.radians(number(item.get('angle',0)))
    start,end = map(number,item.get('taper',[0,0]))
    points,pressure = item['points'],item['pressure']
    if (width<=0 or error<0 or min(start,end)<0 or not 0<ratio<=1 or
            not isinstance(pressure,list) or len(points)!=len(pressure)):
        raise ValueError('Check width, fit, aspect, taper lengths and one pressure per point')
    samples = []
    for (x,y),p in zip(points,pressure):
        if not 0<=number(p)<=1:
            raise ValueError('Pressure must be in [0,1]')
        xy = (number(x),number(y))
        if samples and samples[-1][0]==xy:
            samples.pop()
        samples.append((xy,p))
    if len(samples)<2 or not any(p for _,p in samples):
        raise ValueError('Use a moving pen with nonzero pressure')
    damping = number(item.get('pressureDamping', 0))
    if damping < 0:
        raise ValueError('Use a nonnegative pressure damping distance')
    if damping:
        samples = _ink_damp(samples, damping)
    # Insert exact taper breaks, including the crossing of overlapping ramps.
    length = [0.]
    for a,b in zip(samples,samples[1:]):
        length.append(length[-1]+math.dist(a[0],b[0]))
    total = length[-1]
    breaks = {start,total-end}
    if start+end>total:
        breaks.add(total*start/(start+end))
    dense = []
    for i,((a,p),(b,q)) in enumerate(zip(samples,samples[1:])):
        dense.append((a,p,length[i]))
        for s in sorted(breaks):
            if length[i]<s<length[i+1]:
                t = (s-length[i])/(length[i+1]-length[i])
                dense.append((tuple(x+t*(y-x) for x,y in zip(a,b)),p+t*(q-p),s))
    dense.append((*samples[-1],total))
    # Pressure and taper are separately linear. Sample their quadratic product
    # inside each interval so a two-sample pen lift still has visible ink.
    def ramp(s):
        return min(1,s/start if start else 1,(total-s)/end if end else 1)

    def intermediate():
        for (a,p,s),(b,q,t) in zip(dense,dense[1:]):
            yield a,p*ramp(s),s
            slope = (q-p)*(ramp(t)-ramp(s))
            if slope:
                peak = -((q-p)*ramp(s)+p*(ramp(t)-ramp(s)))/(2*slope)
                for k in sorted({.5,peak}):
                    if 0 < k < 1:
                        at = s+k*(t-s)
                        if s < at < t:
                            yield tuple(x+k*(y-x) for x,y in zip(a,b)),(p+k*(q-p))*ramp(at),at
        yield dense[-1][0],dense[-1][1]*ramp(total),total

    # Work in circular nib space. Split backtracking turns before fitting
    # either rail, with a round join at the shared pen sample.
    c,h = math.cos(angle),math.sin(angle)
    knots = []
    for (x,y),p,s in intermediate():
        pos = (c*x+h*y, (c*y-h*x)/ratio)
        if not knots or pos != knots[-1][0]:
            knots.append((pos,width*.5*p,s))
    if len(knots)<2 or not any(r for _,r,_ in knots):
        raise ValueError('No visible ink remains after tapering')
    normals = []
    for (a,_,_),(b,_,_) in zip(knots,knots[1:]):
        d = math.dist(a,b)
        normals.append(((a[1]-b[1])/d,(b[0]-a[0])/d))

    def dot(i):
        return sum(x*y for x,y in zip(normals[i-1],normals[i]))

    def fmt(p):
        if not all(map(math.isfinite,p)):
            raise ValueError('Invalid pen geometry')
        return f'{p[0]:.12g},{p[1]:.12g}'

    def world(x,y):
        return (c*x-h*y*ratio,h*x+c*y*ratio)

    def rail(edge, anchors):
        if error==0:
            return ['L'+fmt(pt) for pt in edge[1:]]
        return ['C'+' '.join(map(fmt,segment))
                for i,j in zip(anchors,anchors[1:])
                for segment in _ink_beziers(edge[i:j+1],error)]

    turns = [0]+[i for i in range(1,len(normals)) if dot(i)<=0]+[len(normals)]
    path = []
    for first,last in zip(turns,turns[1:]):
        left,right,anchors = [],[],[]
        for i in range(first,last+1):
            (x,y),r,s = knots[i]
            if i==first or i==last or not r or s in breaks:
                anchors.append(i-first)
            if i==first or i==last:
                u,v = normals[first if i==first else last-1]
            else:
                u,v = ((a+b)/(1+dot(i)) for a,b in zip(normals[i-1],normals[i]))
            left.append(world(x+r*u,y+r*v))
            right.append(world(x-r*u,y-r*v))
        path.append('M'+fmt(left[0]))
        path.extend(rail(left,anchors))
        radius = knots[last][1]
        join = (f'A{fmt((radius,radius*ratio))} {math.degrees(angle):.12g} 0 0 '
                if radius and last<len(normals) else 'L')
        path.append(join+fmt(right[-1]))
        path.extend(rail(right[::-1],[last-first-k for k in reversed(anchors)]))
        path.append('Z')
    return ' '.join(path)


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
    strokes = []
    for item in recipe.get('curves',[]):
        if 'pressure' in item:
            outline = ink_outline(item)
            ET.SubElement(root, ns+'path', id=item['name'], d=outline, fill=item['stroke'], stroke='none')
            strokes.append(dict(name=item['name'], samples=len(item['points']),
                                cubics=outline.count('C'), lines=outline.count('L')))
            if 'pressureDamping' in item:
                strokes[-1]['pressureDamping'] = item['pressureDamping']
            continue
        if 'pressureDamping' in item:
            raise ValueError('Pressure damping requires recorded pen pressure')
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
    return dict(main='editable.svg',bounds=bounds,proofs=proofs,booleans=performed,typography=typography,strokes=strokes)
