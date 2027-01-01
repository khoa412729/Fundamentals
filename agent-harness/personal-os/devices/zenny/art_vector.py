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
    path = out/'editable.svg'
    ET.ElementTree(root).write(path,encoding='utf8')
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
    return dict(main='editable.svg',bounds=bounds,proofs=proofs,booleans=performed)
