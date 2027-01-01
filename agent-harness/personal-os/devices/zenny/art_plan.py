"""Zenny Art v1. Pure plan expansion, independent of the painting host."""
import json
import math
import random
import re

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


def expand(raw):
    require(len(raw) <= 262144, 'payload')
    p = json.loads(raw, object_pairs_hook=unique)
    require(type(p) is dict and set(p)-{'through'} == {'version','backend','seed','canvas','space','batch','ops'}
            and integer(p['version'], 1, 1) and p['space'] == 'normalized', 'schema')
    require(p['backend'] in (NATIVE, PHYSICAL), 'unavailable backend')
    require(type(p['canvas']) is list and len(p['canvas'])==2,'dimensions')
    w, h = p['canvas']
    integer(w, 64, 2048)
    integer(h, 64, 2048)
    integer(p['batch'], 1, 5000)
    integer(p['seed'], 0, 2147483647)
    require(type(p['ops']) is list and 1 <= len(p['ops']) <= 256, 'operation count')
    strokes, layers, cost, samples = [], set(), 0, 0
    for index,op in enumerate(p['ops']):
        # Keep the rest of the plan stable when a single operation is revised.
        rng = random.Random((p['seed'] << 16) + index)
        name, layer = op['op'], op['layer']
        require(re.fullmatch('[A-Za-z][A-Za-z0-9 _-]{0,31}', layer), 'layer')
        layers.add(layer)
        require(len(layers) <= 24, 'layer count')
        colors = op['colors']
        require(type(colors) is list and 1 <= len(colors) <= 12 and
                all(re.fullmatch('[a-fA-F0-9]{6}', c) for c in colors), 'palette')
        x, y, dx, dy = [number(n) for n in op.get('box', [0, 0, 1, 1])]
        require(dx*dy > 0 and x+dx <= 1 and y+dy <= 1, 'transform')
        size = number(op['width'], .5, 256)
        opacity = number(op.get('opacity', 1), .01)
        count = integer(op.get('count', 1), 1, 5000)
        extra = {'path','curve'} if name == 'stroke' else {'count'}
        require(set(op) <= {'op','layer','colors','box','width','opacity'} | extra, 'unsupported field')

        def add(pts, color, width=size, alpha=opacity):
            nonlocal cost, samples
            path = []
            for u, v, force, flow in pts:
                path.append([round((x+u*dx)*(w-1), 2), round((y+v*dy)*(h-1), 2),
                             round(min(1, max(.01, force)), 3), round(min(1, max(.01, flow*alpha)), 3)])
            width = round(max(.5, min(256, width)), 2)
            samples += len(path)
            require(samples <= 40000,'path budget')
            cost += sum(math.dist(a[:2], b[:2]) + width for a, b in zip(path, path[1:]))
            require(len(strokes) < 5000 and cost < 2000000, 'expanded work')
            strokes.append(dict(layer=layer, color=color, width=width, path=path))

        def line(a,b,c,d,color,width,alpha=opacity):
            add([(a,b,1,1),(c,d,1,1)],color,width,alpha)

        rand = rng.uniform
        if name == 'stroke':
            require(len(colors) == 1 and 2 <= len(op['path']) <= 64, 'path')
            points = []
            for point in op['path']:
                require(type(point) is list and 2 <= len(point) <= 4, 'point')
                points.append([number(n) for n in point] + [1]*(4-len(point)))
            add(curve(points, op.get('curve','line')), colors[0])
        elif name == 'wash':
            require(len(colors) >= 2 and count >= 2, 'gradient')
            for i in range(count):
                t = i/(count-1)
                pos = t*(len(colors)-1)
                k = min(len(colors)-2, int(pos))
                line(0,t,1,t,mix(colors[k],colors[k+1],pos-k),size)
        elif name in ('ripples','haze','rain','hatch'):
            for i in range(count):
                u, v = rng.random(), rng.random()
                depth = .16 + v*.84
                length = rand(.01,.16)*depth
                a,b = {'rain':(-.02,length), 'ripples':(length,rand(-.006,.006)),
                       'hatch':(-length,length), 'haze':(length*3,rand(-.02,.02))}[name]
                line(u-a/2,v-b/2,u+a/2,v+b/2,rng.choice(colors),size*rand(.3,1)*depth,opacity*rand(.25,1))
        elif name == 'treeline':
            # Distant shapes share a wind vector. Branches shorten towards the crown.
            for i in range(count):
                u = (i+rng.random())/count
                height = rand(.22,.88)+.1*math.sin(u*26)
                lean = rand(-.04,.015)
                col = rng.choice(colors)
                line(u,1,u+lean,1-height,col,size*.4)
                for j in range(1,9):
                    t = j/9
                    mid = u+lean*(1-t)
                    z = 1-height*(1-t)
                    r = height*t*rand(.06,.20)*h*dy/(w*dx)
                    add([(mid-r,z+.06*height,.4,1),(mid,z,1,1),
                         (mid+r*rand(.6,1.5),z+.09*height,.4,1)],col,size)
        elif name == 'pines':
            for i in range(count):
                u, height = rng.random(), rand(.28,1)
                lean = rand(-.05,.05)
                line(u,1,u+lean,1-height,colors[0],size*.55)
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
                        add(tips,rng.choice(colors),size*rand(.42,1.1)*(.38+t))
                        t += rand(.025,.065)
        elif name == 'ridge':
            phases = [rand(0,6.28) for _ in range(5)]
            for i in range(count):
                u = i/max(1,count-1)
                z = .45 + sum(.21*math.sin(u*9*2**n+phase)/1.8**n for n,phase in enumerate(phases))
                edge = (u**3 if x==0 else (1-u)**3) if dx < .98 else 0
                z = min(.998,z+(1-z)*edge+rand(-.018,.018))
                line(u,z,u,1,colors[0],size)
                fall = min(1-z,rand(.035,.28))
                line(u,z+.01,u+fall*rand(-.18,.05),z+fall,rng.choice(colors),
                     size*rand(.24,.82),opacity*.48)
        else:
            raise ValueError('unknown operation')
    limit = integer(p.get('through',len(strokes)),1,len(strokes))
    require(math.ceil(limit/p['batch']) <= 100, 'checkpoint budget')
    return p, strokes[:limit]
