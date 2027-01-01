"""Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P art_surface.py -- NEW --color BASE ..."""
import argparse
import json
import struct
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def surface(args):
    material = bpy.data.materials.new('Studio · layered finish')
    material.use_nodes = True
    tree = material.node_tree
    bsdf = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    size = None
    for row, (key, socket) in enumerate([('color', 'Base Color'), ('roughness', 'Roughness'),
                                         ('metallic', 'Metallic'), ('normal', 'Normal')]):
        path = getattr(args, key)
        if not path:
            continue
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.location = (-800, 470 - row * 320)
        tex.label = socket
        tex.image = bpy.data.images.load(str(path.resolve()))
        current = tuple(tex.image.size)
        if not all(current) or (size and current != size):
            raise ValueError('Expected readable PBR maps at the same resolution')
        size = current
        if key != 'color':
            tex.image.colorspace_settings.name = 'Non-Color'
        out = tex.outputs['Color']
        if key == 'normal':
            if args.normal_format == 'dx':
                # Convert in the packed copy so both the shader and glTF use +Y.
                import numpy as np
                converted = tex.image
                values = np.empty(len(converted.pixels), dtype=np.float32)
                converted.pixels.foreach_get(values)
                values[1::4] = 1-values[1::4]
                converted.pixels.foreach_set(values)
                converted.update()
                converted.pack()
            tangent = tree.nodes.new('ShaderNodeNormalMap')
            tangent.location = (-380, -500)
            tree.links.new(out, tangent.inputs['Color'])
            out = tangent.outputs['Normal']
        tree.links.new(out, bsdf.inputs[socket])
    return material


def embedded_glb(path):
    # glTF resources can refer to adjacent files. Only the bound input may be read.
    with path.open('rb') as stream:
        magic,version,size,length,kind=struct.unpack('<4sIII4s',stream.read(20))
        if (magic,version,size,kind)!=(b'glTF',2,path.stat().st_size,b'JSON') or length>size-20:
            raise ValueError('Expected GLB 2.0')
        doc=json.loads(stream.read(length))
    for key in ('buffers','images'):
        for entry in doc.get(key,[]):
            if 'uri' in entry and not entry['uri'].startswith('data:'):
                raise ValueError('Pack external GLB resources before import')

    return doc


def assign(meshes, mat, name=None, slot=None):
    chosen=[]
    for obj in meshes:
        if name is not None and obj.name!=name:
            continue
        if not obj.data.uv_layers:
            raise ValueError("Unwrap the selected mesh first")
        if slot is not None and not 0<=slot<len(obj.material_slots):
            raise ValueError('Unknown material slot')
        if obj.data.users>1:
            obj.data=obj.data.copy()
        if not obj.material_slots:
            obj.data.materials.append(mat)
        else:
            for i,existing in enumerate(obj.material_slots):
                if slot is None or i==slot:
                    existing.material=mat
        chosen.append(obj.name)
    if not chosen:
        raise ValueError('No matching mesh')
    return chosen


def hull(mesh):
    """Convex collision proxy from the original local-space silhouette."""
    import bmesh
    work = bmesh.new()
    try:
        for v in mesh.vertices:
            work.verts.new(v.co)
        if len(work.verts) < 4:
            return None
        bmesh.ops.remove_doubles(work, verts=list(work.verts), dist=0)
        if len(work.verts) < 4:
            return None
        bmesh.ops.convex_hull(work, input=list(work.verts))
        loose = [v for v in work.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(work, geom=loose, context='VERTS')
        if (not work.faces or not all(e.is_manifold for e in work.edges)
                or not work.calc_volume()):
            return None
        result = bpy.data.meshes.new(mesh.name + ' hull')
        work.to_mesh(result)
        return result
    finally:
        work.free()


def reduce_mesh(obj, ratio):
    mesh = obj.data
    before = len(mesh.loop_triangles)
    if not before:
        raise ValueError('Expected a surface mesh on ' + obj.name)
    needs_uv = not mesh.uv_layers
    if needs_uv:
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode='EDIT')
        try:
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.smart_project(island_margin=0.01)
        finally:
            bpy.ops.object.mode_set(mode='OBJECT')
    modifier = obj.modifiers.new('Game silhouette', 'DECIMATE')
    modifier.ratio = ratio
    try:
        deps = bpy.context.evaluated_depsgraph_get()
        low = bpy.data.meshes.new_from_object(obj.evaluated_get(deps), depsgraph=deps)
    finally:
        obj.modifiers.remove(modifier)
    # Keep the original if a small component would disappear or lose a material.
    def surfaces(data):
        return {p.material_index for p in data.polygons}

    if len(low.loop_triangles) < before and surfaces(low) == surfaces(mesh):
        obj.data = low
    else:
        bpy.data.meshes.remove(low)
    if not obj.data.uv_layers:
        raise ValueError('UV generation failed on ' + obj.name)
    return dict(source=before, triangles=len(obj.data.loop_triangles), generatedUV=needs_uv)


def clips(gltf):
    spans = []
    for clip in gltf.get('animations', []):
        inputs = [gltf['accessors'][s['input']] for s in clip['samplers']]
        spans.append(max(v['max'][0] for v in inputs) - min(v['min'][0] for v in inputs))
    return sorted(spans)


def derivative(scene, meshes, source, out, ratio):
    import math
    if not meshes or any(o.type == 'ARMATURE' for o in scene.objects) or any(
            o.data.shape_keys or o.modifiers for o in meshes):
        raise ValueError('Use rigid meshes. Keep deformation and morph topology intact.')
    if source.get('animations'):
        scene.frame_end = max(1, 1 + math.ceil(max(clips(source)) * scene.render.fps / scene.render.fps_base))
    scene.frame_set(scene.frame_start)
    proxies, rows = {}, {}
    for obj in meshes:
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        proxy = hull(obj.data)
        rows[obj.name] = reduce_mesh(obj, ratio)
        rows[obj.name]['hullTriangles'] = len(proxy.loop_triangles) if proxy else 0
        if proxy:
            proxies[obj] = proxy
    if not proxies:
        raise ValueError('No closed collision volume. Add depth or model a proxy.')
    bpy.ops.object.select_all(action='DESELECT')

    def total(name):
        return sum(v[name] for v in rows.values())

    report = dict(ratio=ratio, sourceTriangles=total('source'), gameTriangles=total('triangles'),
                  collisionTriangles=total('hullTriangles'), objects=rows)
    if report['gameTriangles'] >= report['sourceTriangles']:
        raise ValueError('No reduction possible without losing surfaces at this ratio')

    def export(name, count, expected_triangles, expected_uv):
        path = out / (name + '.glb')
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_anim_slide_to_zero=True)
        data = embedded_glb(path)
        nodes = [n for n in data['nodes'] if 'mesh' in n]
        if len(nodes) != count:
            raise ValueError('Mesh count changed during ' + name + ' export')
        triangles = 0
        for node in nodes:
            for part in data['meshes'][node['mesh']]['primitives']:
                vertices = data['accessors'][part['attributes']['POSITION']]['count']
                corners = data['accessors'][part['indices']]['count'] if 'indices' in part else vertices
                if part.get('mode', 4) != 4 or not corners or corners % 3:
                    raise ValueError('Expected triangulated surfaces in ' + name)
                triangles += corners // 3
                if expected_uv and 'TEXCOORD_0' not in part['attributes']:
                    raise ValueError('UV missing from ' + name)
        if triangles != expected_triangles:
            raise ValueError('GLB geometry changed during ' + name + ' export')
        durations = clips(data)
        expected = clips(source)
        if len(expected) != len(durations) or any(not math.isclose(a, b, abs_tol=1 / scene.render.fps)
                                                  for a,b in zip(expected, durations)):
            raise ValueError('Animation length changed during ' + name + ' export')
        report[name + 'Seconds'] = durations

    export('game', len(meshes), report['gameTriangles'], True)
    visible = {o:o.data for o in meshes}
    try:
        for obj in meshes:
            obj.data = proxies.get(obj) or bpy.data.meshes.new('Empty proxy')
        export('collision', len(proxies), report['collisionTriangles'], False)
    finally:
        for obj, data in visible.items():
            obj.data = data
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out', type=Path)
    for option in ('color', 'roughness', 'metallic', 'normal', 'hdri', 'model'):
        p.add_argument('--' + option, type=Path)
    p.add_argument('--derive',action='store_true')
    p.add_argument('--ratio',type=float)
    p.add_argument('--object')
    p.add_argument('--slot',type=int)
    p.add_argument('--normal-format',choices=('dx','gl'),default='gl')
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.derive:
        if not args.model or any((args.color,args.normal,args.roughness,args.metallic,args.hdri,
                                  args.object is not None,args.slot is not None)):
            p.error('Derivation takes only a model and reduction ratio')
        if args.ratio is None:
            args.ratio = 0.5
        if not 0 < args.ratio < 1:
            p.error('Expected a reduction ratio between zero and one, exclusive')
    elif not args.color or args.ratio is not None:
        p.error('Surface expects --color and no --ratio')
    out = args.out.resolve()
    out.mkdir()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    if args.model:
        source = embedded_glb(args.model)
        if args.derive and (source.get('skins') or any(
                part.get('targets') for m in source['meshes'] for part in m['primitives'])):
            raise ValueError('Preserve skinning and morph targets in a dedicated character workflow')
        bpy.ops.import_scene.gltf(filepath=str(args.model.resolve()))
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48)
        bpy.ops.object.shade_smooth()
    meshes = [o for o in scene.objects if o.type == 'MESH']
    if args.derive:
        report = derivative(scene, meshes, source, out, args.ratio)
    else:
        selected = assign(meshes, surface(args), args.object, args.slot)
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
    center = sum(points, Vector()) / len(points)
    radius = max((v-center).length for v in points)
    world = scene.world = bpy.data.worlds.new('Studio')
    world.use_nodes = True
    graph = world.node_tree
    bg = next(n for n in graph.nodes if n.type == 'BACKGROUND')
    if args.hdri:
        env = graph.nodes.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(str(args.hdri.resolve()))
        env.location = (-520, 180)
        graph.links.new(env.outputs['Color'], bg.inputs['Color'])
        bg.inputs['Strength'].default_value = .21
    else:
        bg.inputs['Color'].default_value = (.17, .19, .25, 1)
    if args.hdri or args.derive:
        ray = graph.nodes.new('ShaderNodeLightPath')
        background = graph.nodes.new('ShaderNodeBackground')
        background.inputs['Color'].default_value = (.019, .026, .039, 1)
        mix = graph.nodes.new('ShaderNodeMixShader')
        graph.links.new(ray.outputs['Is Camera Ray'], mix.inputs[0])
        graph.links.new(bg.outputs[0], mix.inputs[1])
        graph.links.new(background.outputs[0], mix.inputs[2])
        graph.links.new(mix.outputs[0], next(n for n in graph.nodes if n.type == 'OUTPUT_WORLD').inputs[0])
        ray.location, background.location, mix.location = (-320, 550), (-320, -40), (0, 190)
    for position, power, tint in [((-1.6, -1.6, 1.9), 510, (1., .93, .8)),
                                  ((1., 1., .9), 185, (.61, .79, 1.))]:
        bpy.ops.object.light_add(type='AREA', location=center + Vector(position) * radius)
        lamp = bpy.context.object
        lamp.data.energy = power * radius**2
        lamp.data.color = tint
        lamp.data.size = radius * 1.1
        lamp.rotation_euler = (center - lamp.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.camera_add(location=center + Vector((.85, -2.9, .93)) * radius)
    cam = scene.camera = bpy.context.object
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 46 if args.model else 78
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 64 if args.derive else 32
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    name = 'game' if args.derive else 'surface'
    scene.render.filepath = str(out / (name+'.png'))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out / (name+'.blend')))
    if not args.derive:
        bpy.ops.export_scene.gltf(filepath=str(out / 'surface.glb'), export_format='GLB')
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.open_mainfile(filepath=str(out/(name+'.blend')),use_scripts=False)
    if args.derive:
        for obj_name, row in report['objects'].items():
            mesh = bpy.data.objects[obj_name].data
            if not mesh.uv_layers or len(mesh.loop_triangles) != row['triangles']:
                raise ValueError('LOD changed on reopen')
        (out/'game.json').write_text(json.dumps(report, indent=2),encoding='utf-8')
        return
    for name in selected:
        slots=bpy.data.objects[name].material_slots
        if not all(s.material and s.material.name.startswith('Studio · layered finish')
                   for i,s in enumerate(slots) if args.slot is None or args.slot==i):
            raise ValueError('Material assignment changed')
    (out/'surface.json').write_text(json.dumps(dict(objects=selected,slot=args.slot,
        convention=args.normal_format)),encoding='utf-8')


if __name__ == '__main__':
    main()
