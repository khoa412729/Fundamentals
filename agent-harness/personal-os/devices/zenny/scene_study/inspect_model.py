"""Inspect projected part bounds and deck contact in the open Blender study."""
import json

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

scene = bpy.context.scene
deck = scene.objects["Deck"]
surface = max((deck.matrix_world @ Vector(p)).z for p in deck.bound_box)
report = {"outside_frame": [], "below_deck": [], "contact": [], "parts": 0}
for obj in scene.objects:
    if obj.type != "MESH" or obj == deck:
        continue
    report["parts"] += 1
    corners = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    gap = min(p.z for p in corners) - surface
    if gap < -1e-5:
        report["below_deck"].append(obj.name)
    if abs(gap) <= 1e-5:
        report["contact"].append(obj.name)
    for p in corners:
        u, v, z = world_to_camera_view(scene, scene.camera, p)
        if z <= 0 or not (0 <= u <= 1 and 0 <= v <= 1):
            report["outside_frame"].append(obj.name)
            break
print("MODEL_REVIEW", json.dumps(report))
