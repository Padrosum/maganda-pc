"""Vitrin sahnesi: şehir + altı motor başlangıç ızgarasında, gün batımı, kameralar.

  blender -b -P blender/scene.py            # sahneyi kurar, kaydeder, görselleri çeker
  blender blender/pmg_sahne.blend           # Blender'da açıp incelemek için

Çıktılar: renders/kapak.png, renders/simge_ham.png; tools/icons.py bunlardan
web/icon-192.png, web/icon-512.png ve web/cover.jpg üretir.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

import lib  # noqa: E402

lib.reset()
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.view_settings.exposure = 0.7
try:
    sc.eevee.use_shadows = True
    sc.eevee.use_raytracing = True
except AttributeError:
    pass

bpy.ops.import_scene.gltf(filepath=os.path.join(lib.ASSETS, "city.glb"))
city = [o for o in bpy.context.selected_objects]
import json  # noqa: E402

tr = json.load(open(os.path.join(lib.ASSETS, "track.json")))
pts = [Vector((p[0], -p[1], 0)) for p in tr["points"]]
fwd = (pts[3] - pts[0]).normalized()
side = Vector((-fwd.y, fwd.x, 0))  # sol
yaw = math.atan2(fwd.y, fwd.x) - math.pi / 2

# Başlangıç ızgarası: altı motor, iki sıra, kademeli
GRID = ["panigale", "zx6r", "hayabusa", "zx4rr", "mt25", "chopper"]
grid0 = pts[0] - fwd * 6
bikes = {}
for k, bid in enumerate(GRID):
    before = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.join(lib.ASSETS, f"{bid}.glb"))
    objs = list(bpy.context.selected_objects)
    root = [o for o in objs if o.name.startswith("PMG_")][0]
    arm = [o for o in objs if o.name.startswith("Rider_Armature")][0]
    new = [a for a in bpy.data.actions if a not in before]
    ride = [a for a in new if a.name.startswith("Ride")][0]
    row, col = k // 2, k % 2
    root.location = grid0 - fwd * (row * 3.4 + col * 1.3) + side * (1.7 if col == 0 else -1.7) + Vector((0, 0, 0.02))
    root.rotation_mode = "XYZ"
    root.rotation_euler = Euler((0, 0, yaw))
    arm.animation_data_create()
    arm.animation_data.action = ride
    if getattr(arm.animation_data, "action_suitable_slots", None):
        arm.animation_data.action_slot = arm.animation_data.action_suitable_slots[0]
    bikes[bid] = (root, arm, objs)
sc.frame_set(1)
pos = bikes["panigale"][0].location.copy()

# Dünya: degrade gökyüzü (oyundakiyle aynı renkler)
world = bpy.data.worlds.new("PMG_Gok")
sc.world = world
nt = world.node_tree
bg = nt.nodes["Background"]
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], ramp.inputs[0])
nt.links.new(ramp.outputs[0], bg.inputs[0])
el = ramp.color_ramp.elements
# Generated Z, -1..1 (ufuk 0): rampa 0'ın altını kırpar.
el[0].position, el[0].color = 0.0, (0.95, 0.48, 0.28, 1)
el[1].position, el[1].color = 0.45, (0.05, 0.06, 0.18, 1)
m = el.new(0.1)
m.color = (0.42, 0.2, 0.42, 1)
bg.inputs[1].default_value = 1.0

sun_d = bpy.data.lights.new("Gunes", "SUN")
sun_d.energy = 4.5
sun_d.color = (1, 0.62, 0.4)
sun_d.angle = math.radians(2)
sun = bpy.data.objects.new("Gunes", sun_d)
sc.collection.objects.link(sun)
# oyundaki SUN_DIR (three: -0.55, 0.16, 0.82) -> Blender (x, -z, y)
d = Vector((-0.55, -0.82, 0.16)).normalized()
sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()

def cam(name, loc, target, lens):
    c = bpy.data.cameras.new(name)
    c.lens = lens
    c.clip_end = 3000
    o = bpy.data.objects.new(name, c)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


mid = grid0 - fwd * 4.2
c_cover = cam("Kamera_Kapak", grid0 + fwd * 3.2 + side * 3.4 + Vector((0, 0, 0.55)), mid + side * 0.6 + Vector((0, 0, 0.95)), 24)
c_icon = cam("Kamera_Simge", pos + fwd * 2.4 + side * 2.4 + Vector((0, 0, 0.8)), pos + Vector((0, 0, 0.72)), 36)
sc.camera = c_cover

out_web = os.path.join(lib.ROOT, "web")
renders = os.path.join(lib.ROOT, "renders")
os.makedirs(renders, exist_ok=True)


def shot(camera, path, w, h):
    sc.camera = camera
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RESIM", path)


if "--no-render" not in sys.argv:
    shot(c_cover, os.path.join(renders, "kapak.png"), 1920, 1080)
    shot(c_icon, os.path.join(renders, "simge_ham.png"), 768, 768)

sc.camera = c_cover
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "pmg_sahne.blend"))
print("KAYDEDILDI pmg_sahne.blend")
