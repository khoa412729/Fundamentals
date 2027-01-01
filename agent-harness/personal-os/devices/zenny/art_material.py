"""Embedded material preparation. Pure data only. Rendering stays in the bound Material Maker host."""
import hashlib
import json
import math
import re


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _unit(value):
    if not (_number(value) and 0 <= value <= 1):
        raise ValueError('Expected a channel in 0..1')
    return value


def _pack_orm(recipe, paths, out):
    from PIL import Image
    names = ('ao', 'roughness', 'metallic')
    defaults = recipe.get('defaults', {})
    channels = recipe.get('channels', {})
    if (not paths or set(paths) | set(defaults) != set(names) or set(paths) & set(defaults)
            or not set(channels) <= set(paths)):
        raise ValueError('Supply each ORM map or a numeric default, plus at least one map')
    maps = {}
    size = None
    for key, path in paths.items():
        with Image.open(path, formats=['PNG']) as image:
            if size is not None and image.size != size:
                raise ValueError('Match map resolutions before packing')
            size = image.size
            channel = channels.get(key)
            if channel is not None:
                if channel not in ('R', 'G', 'B', 'A') or channel not in image.getbands():
                    raise ValueError('Choose an existing source channel')
                maps[key] = image.getchannel(channel)
            elif image.mode == 'L':
                maps[key] = image.copy()
            elif image.mode in ('RGB', 'RGBA'):
                r, g, b = image.split()[:3]
                if r.tobytes() != g.tobytes() or g.tobytes() != b.tobytes():
                    raise ValueError('Select a source channel for ' + key)
                maps[key] = r
            elif image.mode.startswith('I;16'):
                maps[key] = image.convert('I').point(lambda i: i / 257).convert('L')
            else:
                raise ValueError('Use grayscale or RGB PNG maps')
    for key, value in defaults.items():
        maps[key] = Image.new('L', size, round(_unit(value) * 255))
    filename = 'orm.png'
    with (out / filename).open('xb') as stream:
        Image.merge('RGB', tuple(maps[key] for key in names)).save(stream, 'PNG')
    with Image.open(out / filename, formats=['PNG']) as readback:
        for channel, key in zip('RGB', names):
            if readback.getchannel(channel).tobytes() != maps[key].tobytes():
                raise ValueError('ORM readback mismatch')
    return dict(main=filename, resolution=size, channels=dict(zip('RGB', names)),
                ranges={k: maps[k].getextrema() for k in names}, data='Non-Color, 8 bits per channel')


def _new_material(recipe):
    def rgb(text):
        if not isinstance(text, str) or not re.fullmatch('[a-fA-F0-9]{6}', text):
            raise ValueError('Use six hexadecimal color digits')
        return [c / 255 for c in bytes.fromhex(text)]

    def node(name, kind, x, y, **parameters):
        return dict(name=name, type=kind, node_position=dict(x=x, y=y), parameters=parameters)

    def uniform(name, y, values):
        return node(name, 'uniform', 400, y, color=dict(type='Color', a=1, **dict(zip('rgb', values))))

    base = rgb(recipe.get('color', '187678'))
    metal = _unit(recipe.get('metallic', 0))
    rough = _unit(recipe.get('roughness', .45))
    nodes = [uniform('Metal', 240, [metal]*3), uniform('Roughness', 440, [rough]*3),
             node('Material', 'material', 740, 0, albedo_color=dict(type='Color', r=1, g=1, b=1, a=1),
                  ao=1, depth_scale=0, emission_energy=1, flags_transparent=False,
                  metallic=1, normal=1, roughness=1, size=10, sss=0)]
    edges = [{'from': name, 'from_port': 0, 'to': 'Material', 'to_port': port}
             for port, name in enumerate(('Pigment', 'Metal', 'Roughness'))]
    if 'accent' in recipe:
        points = [dict(pos=i, a=1, **dict(zip('rgb', values)))
                  for i, values in enumerate((base, rgb(recipe['accent'])))]
        nodes.append(node('Grain', 'perlin', 0, 0, scale_x=9, scale_y=3, persistence=.6, iterations=4))
        nodes.append(node('Pigment', 'colorize', 400, 0,
                          gradient=dict(type='Gradient', interpolation=1, points=points)))
        edges.append({'from': 'Grain', 'from_port': 0, 'to': 'Pigment', 'to_port': 0})
    else:
        nodes.append(uniform('Pigment', 0, base))
    graph = node('Surface', 'graph', 0, 0)
    graph.update(nodes=nodes, connections=edges, label='Surface')
    return graph


def _unique_fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('Duplicate graph field')
    return dict(pairs)


def _inspect_graph(root):
    nodes, edges, references = {}, [], set()

    def walk(graph, prefix):
        if graph.get('type') != 'graph' or not isinstance(graph.get('nodes'), list):
            raise ValueError('Expected a Material Maker graph')
        for node in graph['nodes']:
            if not isinstance(node.get('name'), str) or not isinstance(node.get('type'), str):
                raise ValueError('Missing node name or type')
            address = prefix + (node['name'],)
            if address in nodes:
                raise ValueError('Duplicate node name')
            nodes[address] = node
            if node['type'] == 'graph':
                walk(node, address)
        for edge in graph.get('connections', []):
            for end in ('from', 'to'):
                port = edge[end+'_port']
                if prefix + (edge[end],) not in nodes or type(port) is not int or port < 0:
                    raise ValueError('Unresolved connection')
            edges.append(dict(graph=prefix, connection=edge))

    def visit(value):
        if isinstance(value, dict):
            for item in value.values():
                visit(item)
        elif isinstance(value, list):
            for item in value:
                visit(item)
        elif isinstance(value, str) and re.search(
                r'(^[a-z]+://|\.(?:png|jpe?g|exr|hdr|webp|svg|tga|tiff?|glb|obj|ptex|mmg|ttf|otf)$)', value, re.I):
            references.add(value)

    walk(root, ())
    visit(root)
    report = dict(nodes=[dict(node=address, type=node['type'], parameters=node.get('parameters', {}))
                         for address, node in nodes.items()], edges=edges, references=sorted(references))
    return nodes, report


def _revise(nodes, edits):
    if not isinstance(edits, list) or not edits:
        raise ValueError('Specify at least one numeric edit')
    changes = []
    for edit in edits:
        path, parameter, value = edit['node'], edit['parameter'], edit['value']
        if (not isinstance(path, list) or not all(isinstance(k, str) for k in path) or
                not isinstance(parameter, list) or not parameter or not _number(value)):
            raise ValueError('Expected node path, parameter path and finite numeric replacement')
        try:
            target = nodes[tuple(path)]['parameters']
            for key in parameter:
                if not ((isinstance(target, dict) and type(key) is str) or
                        (isinstance(target, list) and type(key) is int and key >= 0)):
                    raise ValueError('Invalid parameter component')
                parent, target = target, target[key]
        except (IndexError, KeyError) as exc:
            raise ValueError('Unknown node or parameter') from exc
        if not _number(target):
            raise ValueError('Can only revise numeric parameters')
        parent[parameter[-1]] = value
        changes.append(dict(node=path, parameter=parameter, before=target, after=value))
    return changes


def material_task(recipe, paths, out):
    mode = recipe['mode']
    if mode == 'orm':
        return _pack_orm(recipe, paths, out)
    if mode == 'create' and not paths:
        graph, filename = _new_material(recipe), 'material.ptex'
        source = None
    elif mode in ('inspect', 'revise') and set(paths) == {'graph'} and paths['graph'].suffix.lower() == '.ptex':
        raw = paths['graph'].read_bytes()
        source = hashlib.sha256(raw).hexdigest()
        graph = json.loads(raw, object_pairs_hook=_unique_fields)
        filename = 'graph.json' if mode == 'inspect' else 'revised.ptex'
    else:
        raise ValueError('Expected create, inspect, revise or orm with matching inputs')
    nodes, report = _inspect_graph(graph)
    changes = _revise(nodes, recipe['edits']) if mode == 'revise' else []
    payload = report if mode == 'inspect' else graph
    path = out / filename
    with path.open('x', encoding='utf-8') as stream:
        json.dump(payload, stream, ensure_ascii=False, allow_nan=False, indent=2)
    if mode != 'inspect' and json.loads(path.read_bytes()) != graph:
        raise ValueError('Graph readback mismatch')
    return dict(main=filename, sourceSha256=source, nodes=len(nodes), connections=len(report['edges']),
                references=report['references'], changes=changes, rendered=False)
