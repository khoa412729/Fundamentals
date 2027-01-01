"""Appended to the embedded art_play or art_direction module by the Art worker."""
import hashlib
import sys
import time
import zlib


def checkpoint(root):
    while (root / 'pause').exists() and not (root / 'cancel').exists():
        time.sleep(.1)
    if (root / 'cancel').exists():
        (root / 'done.json').write_text('{"status":"CANCELLED"}')
        sys.exit()


def layout(data):
    """Show the designed level, including obstacles. This is not an engine screenshot."""
    w, h = 960, 270
    if data.get("mode") == "harbor":
        # Grid map only, with embarkation and destination distinguished.
        route = route_cells(data["levels"][0]["route"])
        min_y = min(y for x, y in route)
        scale = (h - 40) / max(1, max(y for x, y in route) - min_y)
        docks = [[x, 2 * (20 + scale * (y - min_y))] for x, y in route]
        data = dict(data, relays=docks[:-1], mines=docks[-1:])
    points = data['relays'] + data['mines']
    left = min(0, *(x for x, y in points))
    right = max(1, *(x for x, y in points))
    rows = []
    for i in range(h):
        t = i / (h-1)
        color = bytes(round(a*(1-t)+b*t) for a, b in zip(bytes.fromhex(data['zenith']),
                                                       bytes.fromhex(data['horizon'])))
        rows.append(bytearray(color * w))
    for kind, tint in [('mines', 'danger'), ('relays', 'signal')]:
        for x, y in data[kind]:
            cx = round(20 + (w-40) * ((x-left)/(right-left)))
            cy = round(y / 2)
            for dy in range(-9, 10):
                for dx in range(-9, 10):
                    u, v = cx + dx, cy + dy
                    mark = abs(dx) + abs(dy) <= 9 if kind == 'mines' else 35 <= dx*dx + dy*dy <= 81
                    if mark and 0 <= u < w and 0 <= v < h:
                        rows[v][3*u:3*u+3] = bytes.fromhex(data[tint])

    def chunk(tag, payload):
        return struct.pack('>I', len(payload)) + tag + payload + struct.pack('>I', zlib.crc32(tag+payload))

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b''.join(b'\0' + row for row in rows))) + chunk(b'IEND', b''))


def project(root):
    raw = (root / 'plan.json').read_bytes()
    spec = json.loads(raw)
    if set(spec) != {'version', 'backend', 'settings'} or spec['version'] != 1 or type(spec['version']) != int:
        raise ValueError('Expected a v1 project')
    options = spec['settings']
    receipt = dict(job=root.name, backend=spec['backend'], plan=hashlib.sha256(raw).hexdigest(),
                   status='EXPORTED', preview='final.png')
    checkpoint(root)
    if spec['backend'] == 'GODOT_PROJECT':
        data = settings(options)
        sprite = root / 'render.png'
        game(root / 'project', data, sprite if sprite.exists() else None)
        image = layout(data)
        receipt.update(method='godot-source', previewKind='level-layout')
    elif spec['backend'] == 'THREE_VIEWER' and options == {}:
        viewer(root / 'project', root / 'model.glb', root / 'three', portable=True)
        image = (root / 'render.png').read_bytes()
        receipt.update(method='three-viewer', previewKind='parent-render')
    elif spec['backend'] == 'ART_DIRECTION':
        if 'revision' in options:
            report, image = revise(root, options)
            receipt.update(mask=hashlib.sha256((root/'mask.png').read_bytes()).hexdigest(),
                           review=hashlib.sha256((root/'review.png').read_bytes()).hexdigest())
        else:
            report, image = analyze(root / 'render.png', **options)
        receipt.update(method='opencv-study', observation=report, previewKind='local-grade' if 'revision' in options else 'thumbnail-values-contrast')
    else:
        raise ValueError('Unexpected backend')
    if (root / 'project').exists():
        files = {}
        for p in (root / 'project').rglob('*'):
            checkpoint(root)
            if p.is_file():
                files[p.relative_to(root / 'project').as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
        receipt.update(files=files)
    checkpoint(root)
    with (root / 'final.png').open('xb') as f:
        f.write(image)
    receipt['png'] = hashlib.sha256(image).hexdigest()
    with (root / 'done.json').open('x') as f:
        json.dump(receipt, f)


project(Path(sys.argv[-1]))
