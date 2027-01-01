"""Run in a fresh Blender background process, with the study folder after --."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

folder = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
scene = json.loads((folder / 'scene.json').read_text())
if any((folder / name).exists() for name in ('study.blend', 'light.png')):
    raise FileExistsError('Use a new study folder')
bpy.ops.wm.read_factory_settings(use_empty=True)
world = bpy.context.scene
world.world = bpy.data.worlds.new('Night')
world.world.color = (.025, .04, .075)
world.render.engine = 'CYCLES'
world.cycles.samples = 6
world.render.resolution_x, world.render.resolution_y = 640, 512
world.render.resolution_percentage = 100
world.render.image_settings.file_format = 'PNG'
mats = {}


def block(name, xyz, size, paint):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bevel = obj.modifiers.new('Machined edge', 'BEVEL')
    bevel.width = min(size) * .12
    bevel.segments = 3
    if paint not in mats:
        mat = bpy.data.materials.new(paint)
        if bpy.app.version < (5, 0, 0):
            mat.use_nodes = True
        shader = mat.node_tree.nodes.get('Principled BSDF')
        rgb = tuple((v / 255) ** 2.2 for v in bytes.fromhex(paint[1:])) + (1,)
        shader.inputs['Base Color'].default_value = rgb
        shader.inputs['Metallic'].default_value = .4
        shader.inputs['Roughness'].default_value = .32
        if paint == scene['palette'][-1]:
            shader.inputs['Emission Color'].default_value = rgb
            shader.inputs['Emission Strength'].default_value = 3
        mats[paint] = mat
    obj.data.materials.append(mats[paint])


parts = scene['parts']
floor = max(p['y'] + p['h']/2 for p in parts)
top = min(p['y'] - p['h']/2 for p in parts)
unit = 3 / (floor - top)
for p in parts:
    block(p['id'], (unit*p['x'], 0, unit*(floor-p['y'])),
          tuple(unit*p[k] for k in ('w', 'd', 'h')), p['color'])
block('Deck', (0, 0, -.1), (80, 80, .2), '#293649')


def aim(obj):
    obj.rotation_euler = (Vector((0, 0, 1.5)) - obj.location).to_track_quat('-Z', 'Y').to_euler()


bpy.ops.object.camera_add(location=(4, -10, 4))
world.camera = bpy.context.object
world.camera.data.lens = 70
aim(world.camera)
for name, pos, watts, color in [
    ('Key', (-4, -4, 6), 850, (1, .75, .52)),
    ('Fill', (4, -3, 3), 320, (.45, .7, 1)),
    ('Rim', (1, 3, 4), 1100, (.25, .8, 1))
]:
    bpy.ops.object.light_add(type='AREA', location=pos)
    light = bpy.context.object
    light.name = name
    light.data.energy, light.data.color, light.data.size = watts, color, 3
    aim(light)
world.render.filepath = '//light.png'
bpy.ops.wm.save_as_mainfile(filepath=str(folder / 'study.blend'))
bpy.ops.render.render(write_still=True)
