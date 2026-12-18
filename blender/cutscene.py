"""Ara sahne: Başkan Adrian, 10 kedi besleyen oyuncuyu tebrik eder ve İmpala verir.
-> assets/cutscene.glb (tek sahne animasyonu "Odul", kamera "CutCam")

Yer: şehir merkezindeki altın motor heykelinin meydanı. Yerel çerçeve: kaide
merkezde, uzun kenarı X boyunca, plaketli yüzler ±Y (oyun kökü heykelin
dönüşüyle yerleştirir). Süre 14 sn, 30 kare/sn.

  0–3 sn   geniş açı: heykel, Başkan el sallar
  3–8 sn   yakın: Başkan konuşur (baş, kollar)
  8–11 sn  kurdeleli İmpala yanaşır, Başkan gösterir
  11–14 sn kamera İmpala'nın çevresinde döner

Adrian Padros, Ablası için canını bile verir.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

import lib  # noqa: E402
from lib import V, Builder, empty, mat  # noqa: E402

lib.reset()
FPS, END = 30, 14 * 30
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
BOW = mat("Gift_Bow", (0.75, 0.02, 0.03), rough=0.45)
SASH = mat("Mayor_Sash", (0.9, 0.04, 0.05), rough=0.5)

root = empty("Cutscene", size=1)


def key(ob, frame, loc=None, rot=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert("location", frame=frame)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert("rotation_euler", frame=frame)


def part(name, build, pivot, parent):
    b = Builder()
    build(b)
    return b.build(name, pivot=Matrix.Translation(pivot), parent=parent, weighted=False)


# ============ Başkan Adrian (eklemler boş nesnelerde, keyframe ile) ============
# lib yardımcıları dünya koordinatıyla çalışır: figür orijinde kurulur, sonra
# kök nesne kaidenin önüne taşınır (çocuklar birlikte gelir).
AD0 = V((-1.2, 3.4, 0.0))  # kaidenin önü (plaket yüzü +Y)
adrian = empty("Adrian", (0, 0, 0), parent=root, size=0.3)

bb = Builder()
for sx in (-1, 1):
    bb.cyl((sx * 0.11, 0, 0.08), (sx * 0.11, 0, 0.92), 0.085, 0.075, m=SUIT, seg=10)
    bb.rbox((sx * 0.11, 0.05, 0.05), (0.11, 0.27, 0.1), SHOE, bevel=0.03)
bb.rbox((0, 0, 1.22), (0.46, 0.26, 0.62), SUIT, bevel=0.08, segs=3)
bb.rbox((0, 0.125, 1.33), (0.16, 0.02, 0.34), SHIRT, bevel=0.01)  # gömlek ön
bb.rbox((0, 0.14, 1.3), (0.06, 0.02, 0.3), TIE, bevel=0.01)  # kırmızı kravat
bb.rbox((0, 0.0, 1.0), (0.44, 0.26, 0.12), SUIT, bevel=0.04)
bb.rbox((0, 0.0, 1.25), (0.08, 0.28, 0.75), SASH, rot=Matrix.Rotation(math.radians(38), 4, "Y"), bevel=0.01)  # kuşak
bb.cyl((0, 0, 1.52), (0, 0, 1.6), 0.06, m=SKIN, seg=10)  # boyun
bb.build("Adrian_Body", pivot=Matrix.Identity(4), parent=adrian, weighted=False)

HP = V((0, 0, 1.62))
head = empty("Adrian_Head", HP, parent=adrian, size=0.1)
hm = Builder()
hm.sphere(HP + V((0, 0.0, 0.14)), 0.15, SKIN, seg=16, rings=10, sc=(1, 1.05, 1.15))
hm.sphere(HP + V((0, -0.02, 0.2)), 0.155, HAIR, seg=16, rings=8, sc=(1.02, 1.0, 0.7))  # saç
hm.rbox(HP + V((0, 0.14, 0.17)), (0.25, 0.03, 0.06), SHADES, bevel=0.015)  # güneş gözlüğü
hm.rbox(HP + V((0, 0.15, 0.06)), (0.1, 0.02, 0.02), HAIR, bevel=0.005)  # bıyık
hm.rbox(HP + V((0, 0.145, 0.025)), (0.07, 0.01, 0.012), TIE, bevel=0.003)  # gülümseme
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
bpy.context.view_layer.update()
adrian.location = AD0

# --- Başkanın hareketleri (yüz +Y; kol ileri = +X dönüşü, sağ kol yana-yukarı = -Y dönüşü) ---
R = lambda x, y, z: Euler((math.radians(x), math.radians(y), math.radians(z)))  # noqa: E731
key(adrian, 0, rot=R(0, 0, 0))
key(adrian, 60, rot=R(0, 0, 0))
key(adrian, 90, rot=R(0, 0, -8))  # kameraya döner
key(adrian, 240, rot=R(0, 0, -8))
key(adrian, 275, rot=R(0, 0, -55))  # İmpala'ya döner
key(adrian, END, rot=R(0, 0, -55))
shR, elR = ARMS["R"]
shL, elL = ARMS["L"]
for f in (0, 100):
    key(shL, f, rot=R(0, 0, 0))
    key(elL, f, rot=R(0, 0, 0))
# el sallama (0–3 sn): sağ kol yukarı, dirsek iki yana
key(shR, 0, rot=R(0, 0, 0))
key(elR, 0, rot=R(0, 0, 0))
key(shR, 15, rot=R(0, -150, 0))
for i, f in enumerate(range(20, 85, 10)):
    key(elR, f, rot=R(0, -35 if i % 2 else 15, 0))
key(shR, 90, rot=R(0, -150, 0))
key(shR, 105, rot=R(0, 0, 0))
key(elR, 105, rot=R(0, 0, 0))
# konuşma (3–8 sn): iki kol jest, baş sallama
for i, f in enumerate(range(110, 240, 20)):
    key(shR, f, rot=R(35 + 10 * (i % 2), 0, -10))
    key(elR, f, rot=R(50 - 15 * (i % 2), 0, 0))
    key(shL, f, rot=R(25 - 10 * (i % 2), 0, 10))
    key(elL, f, rot=R(40 + 15 * (i % 2), 0, 0))
    key(head, f, rot=R(6 if i % 2 else -4, 0, 4 if i % 3 else -4))
key(head, 250, rot=R(0, 0, 0))
key(shL, 250, rot=R(0, 0, 0))
key(elL, 250, rot=R(0, 0, 0))
# İmpala'yı gösterme (8–14 sn)
key(shR, 250, rot=R(20, 0, 0))
key(elR, 250, rot=R(30, 0, 0))
key(shR, 285, rot=R(85, 0, -10))
key(elR, 285, rot=R(5, 0, 0))
key(shR, END, rot=R(85, 0, -10))
key(elR, END, rot=R(5, 0, 0))

# ============ İmpala (oyundaki model, sürücüsüz) + kurdele ============
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(lib.ASSETS, "impala.glb"))
imp = [o for o in bpy.data.objects if o not in before]
bpy.context.view_layer.update()
car = empty("Impala", (0, 0, 0), parent=root, size=0.5)
keep = [o for o in imp if o.type == "MESH" and o.name.split(".")[0] in ("Body", "Wheel_Rear", "Wheel_FL", "Wheel_FR", "Steer")]
for o in keep:
    mw = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = mw
for o in imp:
    if o not in keep:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for o in keep:
    o.select_set(True)
bpy.context.view_layer.objects.active = keep[0]
bpy.ops.object.join()
cob = bpy.context.view_layer.objects.active
cob.name = "ImpalaGift"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
parent_keep_ = lib.parent_keep
parent_keep_(cob, car)
bw = Builder()  # tavanda kırmızı kurdele ve fiyonk
bw.box((0, 0, 1.34), (2.4, 0.12, 0.02), BOW)
bw.box((0, 0, 1.34), (0.12, 1.9, 0.02), BOW)
for sx in (-1, 1):
    bw.sphere((sx * 0.16, 0, 1.43), 0.14, BOW, seg=12, rings=8, sc=(1.4, 0.6, 0.9))
bw.sphere((0, 0, 1.42), 0.07, BOW, seg=10, rings=6)
bw.build("Bow", pivot=Matrix.Identity(4), parent=car, weighted=False)
# yanaşma: sol taraftan yavaşlayarak gelir, Başkanın yanında durur (burun +X'e bakar)
CAR_END = V((3.8, 5.2, 0))
key(car, 0, loc=CAR_END + V((-26, 0, 0)), rot=R(0, 0, -90))
key(car, 240, loc=CAR_END + V((-26, 0, 0)), rot=R(0, 0, -90))
key(car, 330, loc=CAR_END, rot=R(0, 0, -90))
key(car, END, loc=CAR_END, rot=R(0, 0, -90))

# ============ Kamera ============
cam_data = bpy.data.cameras.new("CutCam")
cam_data.lens = 32
cam = bpy.data.objects.new("CutCam", cam_data)
bpy.context.scene.collection.objects.link(cam)
cam.parent = root
target = empty("CamTarget", (0, 0, 1.5), parent=root, size=0.1)
tc = cam.constraints.new("TRACK_TO")
tc.target = target
tc.track_axis = "TRACK_NEGATIVE_Z"
tc.up_axis = "UP_Y"
for f, p, t in ((0, (-9, 14, 4.5), (0, 0, 2.2)), (85, (-6, 11, 3.2), (-1, 2, 2.0)),
                (100, (-1.4, 6.8, 1.75), (-1.2, 3.4, 1.65)), (235, (-0.6, 6.4, 1.7), (-1.2, 3.4, 1.7)),
                (260, (-4.5, 9.5, 2.6), (0.5, 4.2, 1.2)), (330, (-2.5, 9.0, 2.2), (2.5, 5.2, 0.9)),
                (380, (6.5, 10.5, 2.6), (3.8, 5.2, 0.9)), (END, (9.5, 6.0, 2.2), (3.6, 5.2, 0.9))):
    key(cam, f, loc=V(p))
    key(target, f, loc=V(t))

# kısıtlı kamerayı fırına ver: glTF dışa aktarımı kısıtları taşımaz
bpy.ops.object.select_all(action="DESELECT")
cam.select_set(True)
bpy.context.view_layer.objects.active = cam
bpy.ops.nla.bake(frame_start=0, frame_end=END, step=1, only_selected=True, visual_keying=True,
                 clear_constraints=True, bake_types={"OBJECT"})
bpy.data.objects.remove(target, do_unlink=True)

# ============ Dışa aktar: tek sahne animasyonu ============
for o in lib.descendants(root):
    if o.animation_data and o.animation_data.action:
        o.animation_data.action.name = f"Odul_{o.name}"
bpy.ops.object.select_all(action="DESELECT")
for o in lib.descendants(root):
    o.select_set(True)
root.select_set(True)
out = os.path.join(lib.ASSETS, "cutscene.glb")
bpy.ops.export_scene.gltf(
    filepath=out, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
    export_lights=False, export_cameras=True, export_extras=True, export_animations=True,
    export_animation_mode="SCENE", export_force_sampling=True, export_frame_range=True,
    export_optimize_animation_size=True, export_draco_mesh_compression_enable=False)
print("YAZILDI", out, os.path.getsize(out) // 1024, "KB")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "cutscene.blend"))
