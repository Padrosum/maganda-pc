"""Giriş sahnesi: Adrian Padros, Motoriçe'sine (ablasına) aldığı kırmızı scooter'ın yanında.
-> assets/cutscene_intro.glb (tek sahne animasyonu "Giris", kamera "CutCam")

Oyun kökü şehrin uzağına koyar (makam odasından ayrı köşe). Yerel çerçeve:
zemin z=0, Adrian orijinde +Y'ye (kameraya) bakar, scooter sağında (+X).
Süre 13 sn, 30 kare/sn.

  0–7.5 sn  ikisi birden, yüz, sonra omuzdan scooter'a:
            "Ablam sonunda bu kırmızı motora sahip oldu."
  7.5–13 sn yeniden yüze: "Onu kutluyorum, Hayırlı uğurlu olsun!"
  (Altyazı zamanlaması web/src/main.js GIRIS_LINES'ta.)

Adrian Padros, Ablası için canını bile verir.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

import lib  # noqa: E402
from lib import V, Builder, empty, mat  # noqa: E402

lib.reset()
FPS, END = 30, 13 * 30
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, END

SUIT = mat("Adrian_Suit", (0.03, 0.04, 0.09), rough=0.6)
SHIRT = mat("Adrian_Shirt", (0.9, 0.9, 0.9), rough=0.6)
TIE = mat("Adrian_Tie", (0.6, 0.02, 0.03), rough=0.5)
SKIN = mat("Adrian_Skin", (0.75, 0.5, 0.36), rough=0.6)
HAIR = mat("Adrian_Hair", (0.02, 0.015, 0.012), rough=0.7)
SHADES = mat("Adrian_Shades", (0.01, 0.01, 0.012), metal=0.6, rough=0.1)
SHOE = mat("Adrian_Shoe", (0.015, 0.012, 0.01), metal=0.2, rough=0.3)
SASH = mat("Mayor_Sash", (0.9, 0.04, 0.05), rough=0.5)
BOW = mat("Gift_Bow", (0.96, 0.93, 0.86), rough=0.35)
KNOT = mat("Gift_Knot", (0.82, 0.62, 0.16), metal=0.55, rough=0.28)
ASPHALT = mat("Intro_Asphalt", (0.045, 0.046, 0.05), rough=0.92)
CURB = mat("Intro_Curb", (0.22, 0.21, 0.19), rough=0.8)
FACADE = mat("Intro_Facade", (0.16, 0.13, 0.12), rough=0.85)
FACADE2 = mat("Intro_Facade_Warm", (0.22, 0.14, 0.1), rough=0.8)
WIN = mat("Intro_Window", (1, 0.78, 0.42), rough=0.3, emit=(1, 0.7, 0.35), strength=2.4)
POLE = mat("Intro_Pole", (0.08, 0.08, 0.09), metal=0.6, rough=0.35)
LAMP = mat("Intro_Lamp", (1, 0.9, 0.7), rough=0.3, emit=(1, 0.85, 0.55), strength=4)

root = empty("Cutscene", size=1)
R = lambda x, y, z: Euler((math.radians(x), math.radians(y), math.radians(z)))  # noqa: E731


def key(ob, frame, loc=None, rot=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert("location", frame=frame)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert("rotation_euler", frame=frame)


# ============ Sokak (alçak, logosuz; gökyüzünü oyun verir) ============
st = Builder()
st.box((0, -1, -0.12), (70, 70, 0.24), ASPHALT)
st.box((0, -1.2, 0.04), (7.5, 9, 0.08), CURB)
st.box((0, -7.2, 2.1), (14, 0.45, 4.2), FACADE)
st.box((-7.4, -4.6, 1.7), (4.2, 3.4, 3.4), FACADE2)
st.box((7.2, -4.2, 1.35), (3.6, 3.2, 2.7), FACADE)
for x, y, z in ((-2.2, -6.9, 2.5), (0.2, -6.9, 2.5), (2.4, -6.9, 2.5),
                (-2.2, -6.9, 1.3), (2.4, -6.9, 1.3), (-7.4, -2.8, 2.1), (7.2, -2.5, 1.6)):
    st.box((x, y, z), (0.7, 0.06, 0.9), WIN)
st.cyl((-3.4, 2.6, 0), (-3.4, 2.6, 3.35), 0.045, m=POLE, seg=8)
st.cyl((-3.4, 2.6, 3.35), (-2.3, 2.6, 3.35), 0.03, m=POLE, seg=8)
st.sphere((-2.25, 2.6, 3.22), 0.16, LAMP, seg=12, rings=8)
st.build("Set", pivot=Matrix.Identity(4), parent=root, weighted=False)

# ============ Başkan Adrian (cutscene.py ile aynı blok figür) ============
adrian = empty("Adrian", (0, 0, 0), parent=root, size=0.3)
bb = Builder()
for sx in (-1, 1):
    bb.cyl((sx * 0.11, 0, 0.08), (sx * 0.11, 0, 0.92), 0.085, 0.075, m=SUIT, seg=10)
    bb.rbox((sx * 0.11, 0.05, 0.05), (0.11, 0.27, 0.1), SHOE, bevel=0.03)
bb.rbox((0, 0, 1.22), (0.46, 0.26, 0.62), SUIT, bevel=0.08, segs=3)
bb.rbox((0, 0.125, 1.33), (0.16, 0.02, 0.34), SHIRT, bevel=0.01)
bb.rbox((0, 0.14, 1.3), (0.06, 0.02, 0.3), TIE, bevel=0.01)
bb.rbox((0, 0.0, 1.0), (0.44, 0.26, 0.12), SUIT, bevel=0.04)
bb.rbox((0, 0.0, 1.25), (0.08, 0.28, 0.75), SASH, rot=Matrix.Rotation(math.radians(38), 4, "Y"), bevel=0.01)
bb.cyl((0, 0, 1.52), (0, 0, 1.6), 0.06, m=SKIN, seg=10)
bb.build("Adrian_Body", pivot=Matrix.Identity(4), parent=adrian, weighted=False)

HP = V((0, 0, 1.62))
head = empty("Adrian_Head", HP, parent=adrian, size=0.1)
hm = Builder()
hm.sphere(HP + V((0, 0.0, 0.14)), 0.15, SKIN, seg=16, rings=10, sc=(1, 1.05, 1.15))
hm.sphere(HP + V((0, -0.02, 0.2)), 0.155, HAIR, seg=16, rings=8, sc=(1.02, 1.0, 0.7))
hm.rbox(HP + V((0, 0.14, 0.17)), (0.25, 0.03, 0.06), SHADES, bevel=0.015)
hm.rbox(HP + V((0, 0.15, 0.06)), (0.1, 0.02, 0.02), HAIR, bevel=0.005)
hm.rbox(HP + V((0, 0.145, 0.025)), (0.07, 0.01, 0.012), TIE, bevel=0.003)
hm.build("Adrian_HeadMesh", pivot=Matrix.Translation(HP), parent=head, weighted=False)

ARMS = {}
for sx, s in ((-1, "L"), (1, "R")):
    SH = V((sx * 0.28, 0, 1.46))
    EL = SH + V((0, 0, -0.32))
    sh = empty(f"Adrian_Shoulder_{s}", SH, parent=adrian, size=0.08)
    ab = Builder()
    ab.cyl(SH, EL, 0.07, 0.06, m=SUIT, seg=10)
    ab.build(f"Adrian_Upper_{s}", pivot=Matrix.Translation(SH), parent=sh, weighted=False)
    el = empty(f"Adrian_Elbow_{s}", EL, parent=sh, size=0.06)
    fb = Builder()
    fb.cyl(EL, EL + V((0, 0, -0.28)), 0.058, 0.05, m=SUIT, seg=10)
    fb.sphere(EL + V((0, 0, -0.33)), 0.055, SKIN, seg=10, rings=6)
    fb.build(f"Adrian_Fore_{s}", pivot=Matrix.Translation(EL), parent=el, weighted=False)
    ARMS[s] = (sh, el)

shR, elR = ARMS["R"]
shL, elL = ARMS["L"]
# +X kolu ileri kaldırır, -Y sağ kolu sağa (+X) açar, -Z gövdeyi motora döndürür
key(adrian, 0, rot=R(0, 0, 0))
key(adrian, 100, rot=R(0, 0, 0))
key(adrian, 150, rot=R(0, 0, -28))
key(adrian, 210, rot=R(0, 0, -28))
key(adrian, 250, rot=R(0, 0, 0))
key(adrian, END, rot=R(0, 0, 0))
key(head, 0, rot=R(0, 0, 0))
key(shL, 0, rot=R(8, 0, 6))
key(elL, 0, rot=R(8, 0, 0))
key(shR, 0, rot=R(8, 0, -6))
key(elR, 0, rot=R(8, 0, 0))
for i, f in enumerate(range(16, 110, 18)):
    key(head, f, rot=R(5 if i % 2 else -3, 0, 3 if i % 2 else -3))
    key(shR, f, rot=R(28 + 8 * (i % 2), 0, -8))
    key(elR, f, rot=R(36 - 10 * (i % 2), 0, 0))
    key(shL, f, rot=R(18 - 6 * (i % 2), 0, 8))
    key(elL, f, rot=R(24 + 8 * (i % 2), 0, 0))
key(head, 140, rot=R(8, 0, -6))
key(shL, 140, rot=R(6, 0, 4))
key(elL, 140, rot=R(6, 0, 0))
key(shR, 145, rot=R(62, -50, 0))
key(elR, 145, rot=R(18, 0, 0))
key(shR, 210, rot=R(62, -50, 0))
key(elR, 210, rot=R(18, 0, 0))
key(head, 250, rot=R(-2, 0, 0))
key(shR, 270, rot=R(58, 32, 0))
key(elR, 270, rot=R(36, 0, 0))
key(shL, 270, rot=R(52, -28, 0))
key(elL, 270, rot=R(30, 0, 0))
key(head, 300, rot=R(6, 0, 0))
key(head, 340, rot=R(-2, 0, 0))
key(head, END, rot=R(2, 0, 0))
key(shR, END, rot=R(58, 32, 0))
key(elR, END, rot=R(36, 0, 0))
key(shL, END, rot=R(52, -28, 0))
key(elL, END, rot=R(30, 0, 0))

# ============ Scooter (oyundaki Bl*ebird, sürücüsüz) + kurdele ============
acts_before = set(bpy.data.actions)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(lib.ASSETS, "bluebird.glb"))
imported = [o for o in bpy.data.objects if o not in before]
for o in imported:
    if o.animation_data:
        o.animation_data_clear()
for act in list(bpy.data.actions):
    if act not in acts_before:
        bpy.data.actions.remove(act)
sc.frame_start, sc.frame_end = 0, END
sc.render.fps = FPS

KEEP = {"Body", "Wheel_Rear", "Wheel_Front", "Steer"}
keep = [o for o in imported if o.type == "MESH" and o.name.split(".")[0] in KEEP]
if len(keep) < 4:
    raise SystemExit(f"scooter parçası eksik: {[o.name for o in keep]}")
# Ablanın motoru kırmızı: oyundaki mavi boyayı (bluebird_Paint) bu sahnede parlak kırmızıya çevir
RED = (0.62, 0.012, 0.018, 1.0)  # doğrusal ≈ #d01a22
painted = 0
for o in keep:
    for slot in o.material_slots:
        m = slot.material
        if m and m.name.split(".")[0] == "bluebird_Paint":
            if not m.name.startswith("Intro_"):
                m.name = "Intro_Red_Paint"
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = RED
            painted += 1
if not painted:
    raise SystemExit("scooter boyası (bluebird_Paint) bulunamadı")
motor = empty("Motor", (0, 0, 0), parent=root, size=0.4)
bpy.context.view_layer.update()
for o in keep:
    lib.parent_keep(o, motor)
drop = [o for o in imported if o not in keep]
for o in drop:
    if o.name in bpy.data.objects:
        o.parent = None
for o in drop:
    if o.name in bpy.data.objects:
        bpy.data.objects.remove(o, do_unlink=True)
motor.location = V((1.45, 0.05, 0))
motor.rotation_euler = R(0, 0, 28)
bpy.context.view_layer.update()
zmin = min((o.matrix_world @ V(c)).z for o in keep for c in o.bound_box)
motor.location.z -= zmin
bpy.context.view_layer.update()

# Fiyonk kendi yerel orijininde kurulur, sonra selenin üstüne (scooter uzayı) konur.
bw = Builder()
bw.box((0, 0, 0.02), (0.28, 0.04, 0.016), BOW)
bw.box((0, 0, 0.02), (0.04, 0.22, 0.016), BOW)
for sx in (-1, 1):
    bw.sphere((sx * 0.06, 0, 0.07), 0.05, BOW, seg=10, rings=6, sc=(1.2, 0.5, 0.8))
bw.sphere((0, 0, 0.06), 0.028, KNOT, seg=8, rings=5)
bow = bw.build("Bow", pivot=Matrix.Identity(4), parent=None, weighted=False)
bpy.context.view_layer.update()
# Sele loft tepesi y≈-0.4 için z≈0.81. Kurdelenin altı (yerel z 0.012) deriye otursun.
bow.matrix_world = motor.matrix_world @ Matrix.Translation(V((0.0, -0.36, 0.798)))
lib.parent_keep(bow, motor)
bpy.context.view_layer.update()
print("FIYONK local", [round(x, 3) for x in bow.location],
      "world", [round(x, 2) for x in bow.matrix_world.translation])
print("MOTOR", [o.name for o in keep], "z", round(motor.location.z, 3))

# ============ Kamera ============
cam_data = bpy.data.cameras.new("CutCam")
cam_data.lens = 34
cam = bpy.data.objects.new("CutCam", cam_data)
bpy.context.scene.collection.objects.link(cam)
cam.parent = root
target = empty("CamTarget", (0, 0, 1.6), parent=root, size=0.1)
tc = cam.constraints.new("TRACK_TO")
tc.target = target
tc.track_axis = "TRACK_NEGATIVE_Z"
tc.up_axis = "UP_Y"
for f, p, t in (
    (0, (-1.6, 8.6, 2.15), (0.7, 0.2, 1.15)),
    (50, (-0.35, 4.4, 1.78), (0.05, 0.0, 1.7)),
    (110, (-0.15, 2.7, 1.72), (0.0, 0.0, 1.72)),
    (130, (2.3, 2.4, 1.55), (1.15, -0.05, 0.7)),
    (200, (2.7, 1.55, 1.4), (1.25, -0.15, 0.72)),
    (240, (0.25, 2.55, 1.7), (0.02, 0.0, 1.7)),
    (END, (0.1, 2.15, 1.66), (0.0, 0.0, 1.68)),
):
    key(cam, f, loc=V(p))
    key(target, f, loc=V(t))

bpy.ops.object.select_all(action="DESELECT")
cam.select_set(True)
bpy.context.view_layer.objects.active = cam
bpy.ops.nla.bake(frame_start=0, frame_end=END, step=1, only_selected=True, visual_keying=True,
                 clear_constraints=True, bake_types={"OBJECT"})
bpy.data.objects.remove(target, do_unlink=True)

for o in lib.descendants(root):
    if o.animation_data and o.animation_data.action:
        o.animation_data.action.name = f"Giris_{o.name}"
bpy.ops.object.select_all(action="DESELECT")
for o in lib.descendants(root):
    o.select_set(True)
root.select_set(True)
out = os.path.join(lib.ASSETS, "cutscene_intro.glb")
bpy.ops.export_scene.gltf(
    filepath=out, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
    export_lights=False, export_cameras=True, export_extras=True, export_animations=True,
    export_animation_mode="SCENE", export_force_sampling=True, export_frame_range=True,
    export_optimize_animation_size=True, export_draco_mesh_compression_enable=False)
print("YAZILDI", out, os.path.getsize(out) // 1024, "KB")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "cutscene_intro.blend"))
