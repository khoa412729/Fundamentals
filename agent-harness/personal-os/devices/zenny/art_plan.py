"""Zenny Art v1. Pure plan expansion, independent of the painting host."""
import json
import math
import random
import re
import os
import sys
from itertools import islice

NATIVE = 'KRITA_NATIVE'
PHYSICAL = 'PHYSICAL_PAINT'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    obj = dict(pairs)
    require(len(pairs) == len(obj), 'duplicate field')
    return obj


def number(v, low=0, high=1):
    require(type(v) in (int, float) and low <= v <= high, 'out of range')
    return v


def integer(v, low, high):
    require(type(v) is int, 'integer required')
    return number(v, low, high)


def degrees(value):
    require(type(value) in (int, float) and math.isfinite(value % 360), 'angle')
    return value % 360


def mix(a, b, t):
    return ''.join('%02x' % round(x + (y-x)*t)
                   for x, y in zip(bytes.fromhex(a), bytes.fromhex(b)))


def curve(points, kind):
    if kind == 'line':
        return points
    if kind == 'bezier':
        require(len(points) == 4, 'cubic requires four points')
        spans = [points]
    else:
        require(kind == 'spline', 'unknown interpolation')
        padded = [points[0], *points, points[-1]]
        spans = [padded[i:i+4] for i in range(len(points)-1)]
    out = []
    for span in spans:
        for i in range(12):
            t = i / 12
            if kind == 'bezier':
                weights = [(1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3]
            else:
                weights = [(-t+2*t*t-t**3)/2, 1-2.5*t*t+1.5*t**3,
                           (t+4*t*t-3*t**3)/2, (t**3-t*t)/2]
            out.append([sum(x*w for x, w in zip(axis, weights)) for axis in zip(*span)])
    return out + [points[-1]]


def selection_bytes(vertices, w, h):
    """Even-odd polygon coverage, pixel centres. Canvas edges are 0 and 1."""
    require(type(vertices) is list and len(vertices) >= 3, 'selection')
    require(all(type(p) is list and len(p) == 2 for p in vertices), 'selection point')
    points = [(number(x)*w, number(y)*h) for x, y in vertices]
    edges = [(a, b, x, y) for (a, b), (x, y) in zip(points, points[1:]+points[:1]) if b != y]
    out = bytearray(w*h)
    for row in range(h):
        v = row+.5
        cuts = [math.ceil(a + (x-a)*((v-b)/(y-b)) - .5)
                for a, b, x, y in edges if (b > v) != (y > v)]
        cuts.sort()
        for left, right in zip(cuts[::2], cuts[1::2]):
            out[row*w+left:row*w+right] = b'\xff'*(right-left)
    require(any(out), 'empty selection')
    return bytes(out)


def available_memory():
    """Current physical headroom. Unknown hosts keep the allocator's own checks."""
    if os.name == "nt":
        import ctypes
        # MEMORYSTATUSEX: length and load (DWORD), followed by seven DWORDLONGs.
        state = (ctypes.c_uint64 * 8)()
        state[0] = ctypes.sizeof(state)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state)):
            return state[2]
    elif hasattr(os, "sysconf"):
        try:
            free = os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
            try:
                with open("/sys/fs/cgroup/memory.max") as limit, open("/sys/fs/cgroup/memory.current") as used:
                    free = min(free, int(limit.read())-int(used.read()))
            except (OSError, ValueError):
                pass
            return free
        except (OSError, ValueError):
            pass
    return None


def check_memory(size):
    free = available_memory()
    require(free is None or size <= free,
            "Painting requires an estimated %s bytes of RAM, %s available" % (size,free))


class MyPaintTip:
    """Read a data-only subset of v3 JSON. Zenny still owns spacing and transport."""
    def __init__(self, definition):
        require(type(definition) is dict and definition.get('version') == 3, 'MyPaint v3')
        entries = definition.get('settings')
        require(type(entries) is dict and 'radius_logarithmic' in entries, 'MyPaint radius')
        self.settings = {}
        for name,default in [('radius_logarithmic',0),('opaque',1),('opaque_multiply',1),
                             ('smudge',0),('hardness',.8),('elliptical_dab_ratio',1),
                             ('elliptical_dab_angle',0)]:
            setting = entries.get(name,{'base_value':default})
            require(type(setting) is dict and type(setting.get('inputs',{})) is dict, 'brush setting')
            base = number(setting.get('base_value'),-sys.maxsize,sys.maxsize)
            curve = setting.get('inputs',{}).get('pressure',[])
            require(type(curve) is list and len(curve) != 1, 'pressure curve')
            previous = -math.inf
            for pair in curve:
                require(type(pair) is list and len(pair) == 2, 'pressure knot')
                x,y = (number(v,-sys.maxsize,sys.maxsize) for v in pair)
                require(previous < x,'pressure order')
                previous = x
            self.settings[name] = base,curve
        self.width = self.diameter(1)

    def value(self, key, pressure):
        base,curve = self.settings[key]
        if not curve:
            return base
        if pressure <= curve[0][0]:
            return base+curve[0][1]
        for (x0,y0),(x1,y1) in zip(curve, curve[1:]):
            if pressure <= x1:
                return base+y0+(y1-y0)*((pressure-x0)/(x1-x0))
        return base+curve[-1][1]

    def diameter(self, pressure):
        exponent = self.value('radius_logarithmic',pressure)
        require(exponent <= math.log(sys.maxsize/2),'invalid brush diameter')
        return max(.5,2*math.exp(exponent))

    def apply(self, path, width):
        for point in path:
            pressure = point[2]
            point[2] = self.diameter(pressure)/self.width
            point[3] *= max(0,min(1,self.value('opaque',pressure)*max(0,self.value('opaque_multiply',pressure))))
        largest = max(p[2] for p in path)
        for point in path:
            point[2] /= largest
        return number(width*largest,0,sys.maxsize)

    def style(self):
        ratio = max(1,self.value('elliptical_dab_ratio',1))
        return dict(pickup=min(1,max(0,self.value('smudge',1))),
                    water=1-min(1,max(0,self.value('hardness',1))),
                    tilt=min(1,(1-1/ratio)/.83),
                    rotation=self.value('elliptical_dab_angle',1)%360)


def parse_paint(raw):
    p = json.loads(raw, object_pairs_hook=unique)
    require(type(p) is dict and set(p)-{'through','selection','wet','layerStyles','nativeSource','plateFit','brushes'} == {'version','backend','seed','canvas','space','batch','ops'}
            and integer(p['version'], 1, 1) and p['space'] == 'normalized', 'schema')
    require(p['backend'] in (NATIVE, PHYSICAL), 'unavailable backend')
    require(type(p['canvas']) is list and len(p['canvas'])==2,'dimensions')
    w, h = p['canvas']
    # PNG dimensions are positive signed 31-bit integers. Krita snapshots use Qt5 QByteArray.
    integer(w, 1, 2147483647)
    integer(h, 1, 2147483647)
    if p['backend'] == NATIVE:
        require(4*w*h < 2**31, 'projection exceeds Qt5 byte array')
        require(p.get('plateFit','exact') in ('exact','contain','cover','stretch'), 'plateFit')
        if 'nativeSource' in p:
            require(p['nativeSource'] is True and 'plateFit' not in p, 'nativeSource expects exact KRA')
    else:
        require(not {'plateFit','nativeSource'}.intersection(p), 'native ground only')
    # Paper, canvas, current pass, age, moisture, mask and full-resolution export buffers.
    check_memory(32*w*h)
    if 'wet' in p:
        wet = p['wet']
        require(p['backend'] == PHYSICAL and type(wet) is dict and
                set(wet) <= {'paper', 'grain', 'drying', 'diffusion'}, 'wet medium')
        require(re.fullmatch('[0-9a-fA-F]{6}', wet.get('paper', 'f3e8d4')), 'paper')
        for key in wet.keys() - {'paper'}:
            number(wet[key])
    if 'brushes' in p:
        require('wet' in p and type(p['brushes']) is dict,'MyPaint tips need wet layers')
    if 'layerStyles' in p:
        require(p['backend'] == NATIVE and type(p['layerStyles']) is dict, 'native layers')
        for style in p['layerStyles'].values():
            require(type(style) is dict and set(style) <= {'opacity','blend','mask','group'}, 'layer style')
            if 'mask' in style:
                selection_bytes(style['mask'], w, h)
            if 'group' in style:
                require(type(style['group']) is str and style['group'].strip()
                        and style['group'].isprintable(), 'group')
            number(style.get('opacity', 1))
            require(style.get('blend', 'normal') in ('normal','multiply','screen','overlay'),
                    'layer blend')
    if 'selection' in p:
        selection_bytes(p['selection'], w, h)
    integer(p['batch'], 1, sys.maxsize)
    integer(p['seed'], 0, 2147483647)
    require(type(p['ops']) is list and p['ops'], 'operation count')
    if 'through' in p:
        integer(p['through'], 1, sys.maxsize)
    return p


def iter_strokes(p):
    layers = set()
    tips = {name:MyPaintTip(definition) for name,definition in p.get("brushes",{}).items()}
    w, h = p['canvas']
    for index,op in enumerate(p['ops']):
        # Keep the rest of the plan stable when a single operation is revised.
        rng = random.Random((p['seed'] << 16) + index)
        name, layer = op['op'], op['layer']
        require(type(layer) is str and layer.strip() and layer.isprintable() and
                '/' not in layer and chr(92) not in layer, 'layer')
        layers.add(layer)
        colors = op['colors']
        require(type(colors) is list and colors and
                all(re.fullmatch('[a-fA-F0-9]{6}', c) for c in colors), 'palette')
        x, y, dx, dy = [number(n) for n in op.get('box', [0, 0, 1, 1])]
        require(dx*dy > 0 and x+dx <= 1 and y+dy <= 1, 'transform')
        tip = None
        if 'brush' in op:
            require(op['brush'] in tips,'unknown brush')
            tip = tips[op['brush']]
        size = number(op.get('width',tip.width if tip else None), .5, sys.maxsize)
        opacity = number(op.get('opacity', 1), .01)
        count = integer(op.get('count', 1), 1, sys.maxsize)
        extra = {'stroke': {'path','curve'}, 'marks': {'paths','curve'}}.get(name, {'count'})
        extra |= {'rotate','taper'}
        style = {}
        if p['backend'] == NATIVE:
            extra |= {'preset','flow','rotation'}
            if 'preset' in op:
                preset = op['preset']
                require(type(preset) is str and preset.strip() and preset.isprintable(), 'preset')
                style['preset'] = preset
            if 'flow' in op:
                style['flow'] = number(op['flow'])
            if 'rotation' in op:
                style['rotation'] = degrees(op['rotation'])
        elif 'wet' in p:
            if tip:
                extra.add('brush')
                style.update(tip.style(),brush=op['brush'])
            for key in ('load', 'water', 'pickup', 'tilt'):
                extra.add(key)
                if key in op:
                    style[key] = number(op[key])
            extra.add('rotation')
            if 'rotation' in op:
                style['rotation'] = degrees(op['rotation'])
        else:
            extra |= {'load','grain','drag','split'}
            for key in ('load','grain','drag','split'):
                if key in op:
                    style[key] = number(op[key])
        angle = math.radians(degrees(op.get('rotate', 0)))
        taper = number(op.get('taper', 0))
        require(set(op) <= {'op','layer','colors','box','width','opacity'} | extra, 'unsupported field')

        def add(pts, color, width=size, alpha=opacity):
            path = []
            if taper and len(pts) == 2:
                pts = [pts[0], [(a+b)/2 for a,b in zip(*pts)], pts[1]]
            for i, (u, v, force, flow) in enumerate(pts):
                px, py = (x+u*dx)*(w-1), (y+v*dy)*(h-1)
                if angle:
                    cx, cy = (x+dx/2)*(w-1), (y+dy/2)*(h-1)
                    a, b = px-cx, py-cy
                    px = cx + a*math.cos(angle) - b*math.sin(angle)
                    py = cy + a*math.sin(angle) + b*math.cos(angle)
                if taper:
                    force *= 1-taper + taper*math.sin(math.pi*i/(len(pts)-1))
                path.append([round(px, 2), round(py, 2),
                             round(min(1, max(.01, force)), 3), round(min(1, max(.01, flow*alpha)), 3)])
            if tip:
                width = tip.apply(path,width)
            return dict(layer=layer, color=color, width=round(max(.5,width), 2), path=path, **style)

        def line(a,b,c,d,color,width,alpha=opacity):
            return add([(a,b,1,1),(c,d,1,1)],color,width,alpha)

        rand = rng.uniform
        if name in ('stroke', 'marks'):
            paths = [op['path']] if name == 'stroke' else op['paths']
            require(type(paths) is list and paths and (name == 'marks' or len(colors) == 1), 'paths')
            for path in paths:
                require(type(path) is list and 2 <= len(path), 'path')
                points = []
                for point in path:
                    require(type(point) is list and 2 <= len(point) <= 4, 'point')
                    points.append([number(n) for n in point] + [1]*(4-len(point)))
                yield add(curve(points, op.get('curve','line')), rng.choice(colors))
        elif name == 'wash':
            require(len(colors) >= 2 and count >= 2, 'gradient')
            for i in range(count):
                t = i/(count-1)
                pos = t*(len(colors)-1)
                k = min(len(colors)-2, int(pos))
                yield line(0,t,1,t,mix(colors[k],colors[k+1],pos-k),size)
        elif name in ('ripples','haze','rain','hatch'):
            for i in range(count):
                u, v = rng.random(), rng.random()
                depth = .16 + v*.84
                length = rand(.01,.16)*depth
                a,b = {'rain':(-.02,length), 'ripples':(length,rand(-.006,.006)),
                       'hatch':(-length,length), 'haze':(length*3,rand(-.02,.02))}[name]
                yield line(u-a/2,v-b/2,u+a/2,v+b/2,rng.choice(colors),size*rand(.3,1)*depth,opacity*rand(.25,1))
        elif name == 'treeline':
            # Distant shapes share a wind vector. Branches shorten towards the crown.
            for i in range(count):
                u = (i+rng.random())/count
                height = rand(.22,.88)+.1*math.sin(u*26)
                lean = rand(-.04,.015)
                col = rng.choice(colors)
                yield line(u,1,u+lean,1-height,col,size*.4)
                for j in range(1,9):
                    t = j/9
                    mid = u+lean*(1-t)
                    z = 1-height*(1-t)
                    r = height*t*rand(.06,.20)*h*dy/(w*dx)
                    yield add([(mid-r,z+.06*height,.4,1),(mid,z,1,1),
                         (mid+r*rand(.6,1.5),z+.09*height,.4,1)],col,size)
        elif name == 'pines':
            for i in range(count):
                u, height = rng.random(), rand(.28,1)
                lean = rand(-.05,.05)
                yield line(u,1,u+lean,1-height,colors[0],size*.55)
                for side in (-1,1):
                    t = .018
                    while t < .99:
                        base = u+lean*(1-t)
                        z = 1-height*(1-t)
                        reach = side*(t+.10)*height*rand(.085,.21)*h*dy/(w*dx)
                        end = z+height*rand(.02,.085)
                        tips = [(base,z,1,1)]
                        for j in range(1,8):
                            a = j/7
                            tips.append((base+reach*a,z+(end-z)*a+height*rand(-.02,.022),1,1))
                        yield add(tips,rng.choice(colors),size*rand(.42,1.1)*(.38+t))
                        t += rand(.025,.065)
        elif name == 'ridge':
            phases = [rand(0,6.28) for _ in range(5)]
            for i in range(count):
                u = i/max(1,count-1)
                z = .45 + sum(.21*math.sin(u*9*2**n+phase)/1.8**n for n,phase in enumerate(phases))
                edge = (u**3 if x==0 else (1-u)**3) if dx < .98 else 0
                z = min(.998,z+(1-z)*edge+rand(-.018,.018))
                yield line(u,z,u,1,colors[0],size)
                fall = min(1-z,rand(.035,.28))
                yield line(u,z+.01,u+fall*rand(-.18,.05),z+fall,rng.choice(colors),
                     size*rand(.24,.82),opacity*.48)
        else:
            raise ValueError('unknown operation')
    require(set(p.get('layerStyles', {})) <= layers, 'unknown layer style')


class StrokeStream:
    """Preflight all operations, then regenerate deterministically, one stroke at a time."""
    def __init__(self, plan, control):
        self.plan = plan
        self.presets = {}
        total = 0
        for stroke in iter_strokes(plan):
            if control:
                control()
            total += 1
            if total <= plan.get('through', total):
                self.presets[stroke.get('preset', 'b) Basic-5 Size')] = None
        self.total = integer(plan.get('through', total), 1, total)

    def __len__(self):
        return self.total

    def __iter__(self):
        return islice(iter_strokes(self.plan), self.total)


def stream_paint(raw, control=None):
    p = parse_paint(raw)
    return p, StrokeStream(p, control)


def expand(raw):
    # Legacy list API for tools that need indexing. Production workers use stream_paint.
    p, strokes = stream_paint(raw)
    return p, list(strokes)
