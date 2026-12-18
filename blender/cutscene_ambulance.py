"""Ambulans ara sahnesi -> assets/cutscene_ambulance.glb

Kaza yeri, akşam sokağı: motorcu yolda yatıyor, devrilmiş motor yanında. 112
ambulansı (ambulance.py ile aynı model) tepe lambalarıyla gelir, iki sağlıkçı
(Elif ve Mert) iner, arka kapıları açar, sedyeyi çıkarır, boyunluk takıp
yaralıyı sedyeye alır, ambulansa yükler; ambulans uzaklaşır.

Oyun (main.js CUTS.ambulans) sahneyi şehrin uzağına koyar, kendi ışıklarını
ekler ve tepe lambası malzemelerini (Amb_LightRed/Blue) yakıp söndürür.
Kamera "CutCam" (NLA bake), eylemler "Ambulans_<nesne>".

Adrian Padros, Ablası için canını bile verir.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix  # noqa: E402

import ambulance  # noqa: E402
import lib  # noqa: E402
from lib import V, Builder, empty, mat  # noqa: E402

lib.reset()
FPS, END = 30, 17 * 30
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, END

R = lambda x, y, z: Euler((math.radians(x), math.radians(y), math.radians(z)))  # noqa: E731


def key(ob, frame, loc=None, rot=None, scale=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert("location", frame=frame)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        ob.scale = (scale, scale, scale)
        ob.keyframe_insert("scale", frame=frame)


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


# ---------- malzemeler ----------
ASPH = mat("AmbSet_Asphalt", (0.07, 0.07, 0.075), rough=0.85)
LINE = mat("AmbSet_Line", (0.85, 0.85, 0.8), rough=0.6)
CURB = mat("AmbSet_Curb", (0.45, 0.44, 0.42), rough=0.8)
WALKM = mat("AmbSet_Pavement", (0.32, 0.3, 0.29), rough=0.9)
WALLS = [mat(f"AmbSet_Wall{i}", c, rough=0.85) for i, c in
         enumerate(((0.62, 0.5, 0.36), (0.55, 0.42, 0.38), (0.7, 0.66, 0.58), (0.42, 0.4, 0.45)))]
WIN = mat("AmbSet_Window", (0.25, 0.2, 0.12), emit=(1.0, 0.72, 0.4), strength=1.4)
WIN_D = mat("AmbSet_WindowDark", (0.03, 0.035, 0.045), metal=0.3, rough=0.2)
POLE = mat("AmbSet_Pole", (0.12, 0.12, 0.13), metal=0.7, rough=0.4)
LAMPM = mat("AmbSet_Lamp", (1, 0.85, 0.6), emit=(1, 0.8, 0.5), strength=6)
CONE = mat("AmbSet_Cone", (0.9, 0.25, 0.02), rough=0.6)
GLASS_SHARD = mat("AmbSet_Shard", (0.6, 0.65, 0.7), metal=0.5, rough=0.1)
# insanlar
SKIN = mat("Person_Skin", (0.72, 0.5, 0.37), rough=0.6)
SKIN2 = mat("Person_Skin2", (0.6, 0.4, 0.28), rough=0.6)
HAIR = mat("Person_Hair", (0.03, 0.02, 0.015), rough=0.7)
HAIR2 = mat("Person_Hair_Brown", (0.15, 0.07, 0.03), rough=0.7)
NAVY = mat("Medic_Navy", (0.02, 0.03, 0.08), rough=0.7)
MRED = mat("Medic_Red", (0.6, 0.03, 0.03), rough=0.6)
REFL = mat("Medic_Reflective", (0.8, 0.82, 0.8), metal=0.6, rough=0.25, emit=(0.3, 0.3, 0.3), strength=0.4)
GLOVE = mat("Medic_Glove", (0.2, 0.35, 0.8), rough=0.5)
SHOE = mat("Person_Shoe", (0.015, 0.012, 0.01), rough=0.4)
JACKET = mat("Rider_Jacket", (0.03, 0.03, 0.035), rough=0.45, coat=0.3)
JEANS = mat("Rider_Jeans", (0.08, 0.12, 0.22), rough=0.8)
HELMET = mat("Rider_Helmet", (0.75, 0.04, 0.05), metal=0.2, rough=0.25, coat=1.0)
VISOR = mat("Rider_Visor", (0.02, 0.02, 0.025), metal=0.4, rough=0.08)
COLLAR = mat("Medic_Collar", (0.9, 0.55, 0.1), rough=0.6)
BAG = mat("Medic_Bag", (0.7, 0.05, 0.05), rough=0.6)

root = empty("AmbulansSet", size=1)

# ============ Sokak ============
st = Builder()
st.box((0, 0, -0.05), (9.0, 200, 0.1), ASPH)
for y in range(-96, 100, 8):
    st.box((0, y, 0.002), (0.14, 3.5, 0.004), LINE)
for sx in (-1, 1):
    st.box((sx * 4.65, 0, 0.07), (0.3, 200, 0.16), CURB)
    st.box((sx * 6.8, 0, 0.06), (4.0, 200, 0.12), WALKM)
st.build("AmbSet_Street", pivot=Matrix.Identity(4), parent=root, weighted=False)

bl = Builder()
k = 0
for sx in (-1, 1):
    y = -70.0
    while y < 70:
        w = 9 + (k * 7 % 5) * 1.5
        h = 9 + (k * 5 % 4) * 3.2
        m = WALLS[k % len(WALLS)]
        cx = sx * (8.8 + 3.0)
        bl.box((cx, y + w / 2, h / 2), (6.0, w - 0.2, h), m)
        # pencereler: yola bakan yüz, bazıları ışıklı
        fx = sx * 8.78
        for fl in range(int(h // 3.2)):
            for j in range(int((w - 1) // 2.2)):
                lit = (k * 3 + fl * 5 + j * 7) % 5 < 2
                bl.box((fx, y + 1.3 + j * 2.2, 1.9 + fl * 3.2), (0.06, 1.1, 1.5), WIN if lit else WIN_D)
        y += w
        k += 1
bl.build("AmbSet_Buildings", pivot=Matrix.Identity(4), parent=root, weighted=False)

lp = Builder()
LAMPS = []
for sx in (-1, 1):
    for y in (-30, -6, 18, 42):
        x = sx * 5.1
        lp.cyl((x, y, 0.1), (x, y, 6.0), 0.07, 0.05, m=POLE, seg=8)
        lp.cyl((x, y, 6.0), (x - sx * 1.4, y, 6.3), 0.04, m=POLE, seg=6)
        lp.rbox((x - sx * 1.5, y, 6.22), (0.55, 0.26, 0.12), POLE, bevel=0.03)
        lp.box((x - sx * 1.5, y, 6.15), (0.42, 0.18, 0.02), LAMPM)
        LAMPS.append((x - sx * 1.5, y, 6.0))
# kaza izleri: devrik koni, cam kırıkları
lp.cyl((2.6, -2.2, 0.0), (2.6, -2.2, 0.08), 0.18, m=CONE, seg=10)
for i in range(14):
    a = i * 2.39
    r = 0.4 + (i % 5) * 0.25
    lp.box((2.4 + r * math.cos(a), -1.0 + r * math.sin(a), 0.006), (0.06, 0.04, 0.006), GLASS_SHARD,
           rot=Matrix.Rotation(a, 4, "Z"))
lp.build("AmbSet_Props", pivot=Matrix.Identity(4), parent=root, weighted=False)

# ============ Devrik motor (oyundaki ZX-6R, sürücüsüz) ============
acts_before = set(bpy.data.actions)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(lib.ASSETS, "zx6r.glb"))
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
moto = empty("Crashed_Bike", (0, 0, 0), parent=root, size=0.4)
bpy.context.view_layer.update()
for o in keep:
    lib.parent_keep(o, moto)
for o in imported:
    if o not in keep and o.name in bpy.data.objects:
        o.parent = None
for o in imported:
    if o not in keep and o.name in bpy.data.objects:
        bpy.data.objects.remove(o, do_unlink=True)
print("MOTOR parcalari", len(keep))
# yan yatmış, yolun ortasına doğru kaymış
moto.rotation_euler = R(0, 82, 35)
moto.location = V((2.9, -3.6, 0.0))
bpy.context.view_layer.update()
if keep:
    zmin = min((o.matrix_world @ V(c)).z for o in keep for c in o.bound_box)
    moto.location.z -= zmin


# ============ İnsanlar: basit eklemli figürler ============
def person(name, top, top2, pants, skin, hair, female=False, medic=True):
    """Kök ayak tabanında, yüz +Y. Eklemler: Hip_L/R (uyluk), Knee_L/R, Torso,
    Head, Shoulder_L/R, Elbow_L/R. Döndürür: dict."""
    P = {"root": empty(name, (0, 0, 0), parent=root, size=0.3)}
    torso = P["Torso"] = empty(f"{name}_Torso", (0, 0, 0.94), parent=P["root"], size=0.15)
    for s, sx in (("L", -1), ("R", 1)):
        hip = P[f"Hip_{s}"] = empty(f"{name}_Hip_{s}", (sx * 0.1, 0, 0.92), parent=P["root"], size=0.08)
        b = Builder()
        b.cyl((sx * 0.1, 0, 0.94), (sx * 0.1, 0, 0.48), 0.085, 0.065, m=pants, seg=10)
        b.build(f"{name}_Thigh_{s}", pivot=Matrix.Translation((sx * 0.1, 0, 0.92)), parent=hip, weighted=False)
        knee = P[f"Knee_{s}"] = empty(f"{name}_Knee_{s}", (sx * 0.1, 0, 0.48), parent=hip, size=0.06)
        b = Builder()
        b.cyl((sx * 0.1, 0, 0.5), (sx * 0.1, 0, 0.08), 0.064, 0.05, m=pants, seg=10)
        if medic:
            b.cyl((sx * 0.1, 0, 0.3), (sx * 0.1, 0, 0.25), 0.066, m=REFL, seg=10)
        b.rbox((sx * 0.1, 0.05, 0.045), (0.1, 0.26, 0.09), SHOE, bevel=0.03)
        b.build(f"{name}_Shin_{s}", pivot=Matrix.Translation((sx * 0.1, 0, 0.48)), parent=knee, weighted=False)
    b = Builder()
    b.rbox((0, 0, 0.98), (0.36, 0.22, 0.16), pants, bevel=0.05)
    b.rbox((0, 0, 1.22), (0.42 if not female else 0.38, 0.24, 0.5), top, bevel=0.08, segs=3)
    if medic:
        b.rbox((0, 0, 1.42), (0.44 if not female else 0.4, 0.25, 0.12), top2, bevel=0.04)  # kırmızı omuz
        for z in (1.08, 1.18):
            b.box((0, 0, z), (0.43 if not female else 0.39, 0.25, 0.035), REFL)
    else:
        b.box((0, 0.12, 1.25), (0.02, 0.012, 0.4), REFL)  # fermuar
    b.cyl((0, 0, 1.46), (0, 0, 1.55), 0.055, m=skin, seg=10)
    b.build(f"{name}_Body", pivot=Matrix.Translation((0, 0, 0.94)), parent=torso, weighted=False)
    head = P["Head"] = empty(f"{name}_Head", (0, 0, 1.55), parent=torso, size=0.08)
    b = Builder()
    if medic:
        b.sphere((0, 0, 1.67), 0.12, skin, seg=14, rings=9, sc=(0.95, 1.0, 1.15))
        b.sphere((0, -0.015, 1.72), 0.125, hair, seg=14, rings=8, sc=(1.0, 1.02, 0.75))
        if female:
            b.sphere((0, -0.13, 1.66), 0.07, hair, seg=10, rings=6, sc=(1, 0.8, 1.2))  # topuz
        for sx in (-1, 1):
            b.sphere((sx * 0.042, 0.11, 1.69), 0.013, HAIR, seg=6, rings=4)
    else:
        # kask ve vizör
        b.sphere((0, 0, 1.68), 0.155, HELMET, seg=16, rings=10, sc=(0.95, 1.05, 1.05))
        b.sphere((0, 0.06, 1.68), 0.135, VISOR, seg=14, rings=8, sc=(0.9, 1.0, 0.55))
    b.build(f"{name}_HeadMesh", pivot=Matrix.Translation((0, 0, 1.55)), parent=head, weighted=False)
    for s, sx in (("L", -1), ("R", 1)):
        SH = V((sx * 0.25, 0, 1.42))
        sh = P[f"Shoulder_{s}"] = empty(f"{name}_Shoulder_{s}", SH, parent=torso, size=0.06)
        b = Builder()
        b.cyl(SH, SH + V((0, 0, -0.3)), 0.058, 0.05, m=top, seg=10)
        b.build(f"{name}_Upper_{s}", pivot=Matrix.Translation(SH), parent=sh, weighted=False)
        EL = SH + V((0, 0, -0.3))
        el = P[f"Elbow_{s}"] = empty(f"{name}_Elbow_{s}", EL, parent=sh, size=0.05)
        b = Builder()
        b.cyl(EL, EL + V((0, 0, -0.26)), 0.05, 0.042, m=top, seg=10)
        b.sphere(EL + V((0, 0, -0.3)), 0.048, GLOVE if medic else skin, seg=10, rings=6)
        if medic and s == "R" and not female:
            b.rbox(EL + V((0, 0.0, -0.42)), (0.12, 0.3, 0.22), BAG, bevel=0.03)  # acil çantası
        b.build(f"{name}_Fore_{s}", pivot=Matrix.Translation(EL), parent=el, weighted=False)
    return P


ELIF = person("Elif", NAVY, MRED, NAVY, SKIN, HAIR2, female=True)
MERT = person("Mert", NAVY, MRED, NAVY, SKIN2, HAIR)
RIDER = person("Rider", JACKET, JACKET, JEANS, SKIN, HAIR, medic=False)
# boyunluk: kaskın altına, başa bağlı; 270. kareye kadar görünmez
cb = Builder()
cb.cyl((0, 0, 1.47), (0, 0, 1.56), 0.085, m=COLLAR, seg=12)
collar = cb.build("Rider_Collar", pivot=Matrix.Translation((0, 0, 1.5)), parent=RIDER["Torso"], weighted=False)

# ============ Ambulans ============
AMB = ambulance.build(root)
amb = AMB["root"]
AX = -1.6
AY_STOP = 5.5
WR = ambulance.WR


def amb_y(f):
    if f <= 110:
        u = f / 110
        return AY_STOP - 50.5 * (1 - u) ** 2
    if f <= 420:
        return AY_STOP
    v = (f - 420) / 90
    return AY_STOP + 65 * v * v


for f in range(0, END + 1, 2):
    if 116 < f < 418 and f % 30:
        continue
    y = amb_y(f)
    key(amb, f, loc=V((AX, y, 0)), rot=R(0, 0, 0))
    for n in ("FL", "FR", "RL", "RR"):
        w = AMB[f"Wheel_{n}"]
        key(w, f, rot=R(-math.degrees((y - AY_STOP) / WR), 0, 0))
# frenle burnu hafif dalar
for f, p in ((0, 0), (90, -1.2), (112, 1.0), (122, 0)):
    amb.rotation_euler = R(p, 0, 0)
    amb.keyframe_insert("rotation_euler", frame=f)

# arka kapılar: 175–200 açılır, 392–412 kapanır
for nm, sgn in (("Door_RL", -1), ("Door_RR", 1)):
    d = AMB[nm]
    for f, a in ((0, 0), (175, 0), (200, 100), (392, 100), (412, 0)):
        key(d, f, rot=R(0, 0, sgn * a))

# sedye (ambulans yerel): içeride -> dışarı -> yaralının yanına -> geri
STR = AMB["Stretcher"]
SL_IN = V((0, -1.25, ambulance.FLOOR))
SL_OUT = V((0, -4.4, ambulance.FLOOR))
SL_DOWN = V((0, -4.4, 0))
SL_SIDE = V((1.75, -5.5, 0))
for f, p in ((0, SL_IN), (210, SL_IN), (235, SL_OUT), (245, SL_DOWN), (272, SL_SIDE), (308, SL_SIDE),
             (335, SL_DOWN), (345, SL_OUT), (370, SL_IN)):
    key(STR, f, loc=p)


def str_world(f):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    return root.matrix_world.inverted() @ STR.matrix_world.translation


# ============ Yaralı (yatıyor) ============
rr = RIDER["root"]
LIE_G = V((1.3, -0.9, 0.13))  # ayaklar -Y, baş +Y (yaklaşık y=0.8)
for f in (0, 280):
    key(rr, f, loc=LIE_G, rot=R(90, 0, 180), scale=1.0)
# kollar ve bacaklar hafif açık
key(RIDER["Shoulder_L"], 0, rot=R(0, 25, 0))
key(RIDER["Shoulder_R"], 0, rot=R(0, -15, 0))
key(RIDER["Hip_L"], 0, rot=R(0, 8, 0))
key(RIDER["Knee_R"], 0, rot=R(-20, 0, 0))
key(RIDER["Head"], 0, rot=R(0, 0, 25))
key(RIDER["Head"], 260, rot=R(0, 0, 25))
key(RIDER["Head"], 275, rot=R(0, 0, 0))  # boyunluk takılırken düzeltilir
for f in (0, 280):
    key(RIDER["Shoulder_L"], f, rot=R(0, 25, 0))
    key(RIDER["Shoulder_R"], f, rot=R(0, -15, 0))
    key(RIDER["Knee_R"], f, rot=R(-20, 0, 0))
for f in (300,):
    key(RIDER["Shoulder_L"], f, rot=R(0, 5, 0))
    key(RIDER["Shoulder_R"], f, rot=R(0, -5, 0))
    key(RIDER["Knee_R"], f, rot=R(0, 0, 0))
key(collar, 0, scale=0.0)
key(collar, 262, scale=0.0)
key(collar, 268, scale=1.0)
# kaldırılır (280–305), sonra sedyeyle birlikte gider, kapılar kapanınca gizlenir
ON = V((0, -0.85, 0.56))
for f in range(305, 392, 3):
    key(rr, f, loc=str_world(f) + ON, rot=R(90, 0, 180))
key(rr, 292, loc=(LIE_G + str_world(305) + ON) / 2 + V((0, 0, 0.35)), rot=R(90, 0, 180))
key(rr, 392, loc=str_world(392) + ON, scale=1.0)
key(rr, 393, scale=0.0)
sc.frame_set(0)


# ============ Sağlıkçılar ============
def walk_cycle(P, f0, f1, period=16, amp=28):
    f = f0
    i = 0
    while f <= f1:
        s = 1 if i % 2 else -1
        key(P["Hip_L"], f, rot=R(s * amp, 0, 0))
        key(P["Hip_R"], f, rot=R(-s * amp, 0, 0))
        key(P["Knee_L"], f, rot=R(-12 if s < 0 else -30, 0, 0))
        key(P["Knee_R"], f, rot=R(-30 if s < 0 else -12, 0, 0))
        key(P["Shoulder_L"], f, rot=R(-s * amp * 0.7, 0, 0))
        key(P["Shoulder_R"], f, rot=R(s * amp * 0.7, 0, 0))
        f += period // 2
        i += 1


def stand(P, f):
    for j in ("Hip_L", "Hip_R", "Knee_L", "Knee_R", "Shoulder_L", "Shoulder_R", "Elbow_L", "Elbow_R"):
        key(P[j], f, rot=R(0, 0, 0))
    key(P["Torso"], f, rot=R(0, 0, 0))


def kneel(P, f, reach=60):
    key(P["Hip_L"], f, rot=R(85, 0, 0))
    key(P["Knee_L"], f, rot=R(-88, 0, 0))
    key(P["Hip_R"], f, rot=R(5, 0, 0))
    key(P["Knee_R"], f, rot=R(-95, 0, 0))
    key(P["Torso"], f, rot=R(-25, 0, 0))
    key(P["Shoulder_L"], f, rot=R(reach, 0, 8))
    key(P["Shoulder_R"], f, rot=R(reach, 0, -8))
    key(P["Elbow_L"], f, rot=R(25, 0, 0))
    key(P["Elbow_R"], f, rot=R(25, 0, 0))


def path(P, pts):
    """pts: (kare, (x, y), yön derecesi, z)"""
    for f, (x, y), yaw, *z in pts:
        key(P["root"], f, loc=V((x, y, z[0] if z else 0)), rot=R(0, 0, yaw))


for P in (ELIF, MERT):
    key(P["root"], 0, scale=0.0)
    key(P["root"], 111, scale=0.0)
    key(P["root"], 113, scale=1.0)
    stand(P, 0)
# Elif: sağ kabin kapısından iner, arkaya yürür, kapıyı açar, sedyeyi çeker,
# yaralının ayak ucunda diz çöker; sedyeyi iter, ambulansa biner.
path(ELIF, [(112, (-0.35, 6.6), 180), (118, (-0.3, 6.0), 180), (166, (-0.3, 1.7), 180), (176, (-1.6, 1.3), 0),
            (200, (-1.6, 1.3), 0), (212, (-1.6, 1.0), 0), (235, (-1.5, -0.5), 0), (245, (-1.5, -0.55), 0),
            (272, (0.15, -1.55), 0), (276, (0.15, -1.6), 0), (282, (1.4, -1.65), 0, -0.45),
            (300, (1.4, -1.65), 0, -0.45), (306, (0.15, -1.5), 0), (335, (-1.5, -0.35), 0),
            (345, (-1.5, -0.35), 0), (370, (-1.55, 2.0), 0), (380, (-1.55, 2.7), 0, 0.62), (390, (-1.4, 3.3), 0, 0.62)])
key(ELIF["root"], 390, scale=1.0)
key(ELIF["root"], 391, scale=0.0)
walk_cycle(ELIF, 118, 166)
stand(ELIF, 172)
key(ELIF["Shoulder_R"], 182, rot=R(80, 0, 0))
key(ELIF["Shoulder_R"], 196, rot=R(60, 0, -40))
stand(ELIF, 206)
walk_cycle(ELIF, 212, 268, period=14, amp=20)
stand(ELIF, 274)
kneel(ELIF, 282, 55)
kneel(ELIF, 298, 70)
stand(ELIF, 306)
walk_cycle(ELIF, 310, 372, period=18, amp=18)
for f in (310, 372):
    key(ELIF["Shoulder_L"], f, rot=R(65, 0, 0))
    key(ELIF["Shoulder_R"], f, rot=R(65, 0, 0))
stand(ELIF, 386)

# Mert: sol kabin kapısından (sürücü) iner, çantayla yaralıya koşar, başında
# diz çöker (boyunluk), kaldırır, sedyenin yanında yürür, ambulansa biner.
path(MERT, [(112, (-2.85, 6.6), 180), (118, (-2.95, 6.0), 180), (150, (-2.85, 1.9), 180), (175, (0.2, 1.6), 270),
            (186, (1.3, 1.6), 180), (196, (1.3, 1.6), 180, -0.45), (276, (1.3, 1.6), 180, -0.45),
            (282, (1.35, 1.5), 180, -0.45), (300, (1.35, 1.5), 180, -0.45), (306, (1.2, 1.3), 180),
            (335, (-0.6, 1.1), 90), (345, (-0.6, 1.5), 0), (360, (-0.55, 2.0), 0), (372, (-1.1, 2.2), 0),
            (380, (-1.2, 2.8), 0, 0.62), (390, (-1.4, 3.6), 0, 0.62)])
key(MERT["root"], 390, scale=1.0)
key(MERT["root"], 391, scale=0.0)
walk_cycle(MERT, 118, 186, period=12, amp=34)
kneel(MERT, 194, 50)
for i, f in enumerate(range(204, 262, 10)):  # nabız, solunum kontrolü
    key(MERT["Shoulder_R"], f, rot=R(55 + (12 if i % 2 else 0), 0, -10))
kneel(MERT, 268, 70)
kneel(MERT, 298, 75)
stand(MERT, 306)
walk_cycle(MERT, 310, 340, period=16, amp=22)
stand(MERT, 348)
walk_cycle(MERT, 352, 372, period=14, amp=22)
stand(MERT, 386)

# ============ Kamera ============
cam_data = bpy.data.cameras.new("CutCam")
cam_data.lens = 30
cam = bpy.data.objects.new("CutCam", cam_data)
bpy.context.scene.collection.objects.link(cam)
cam.parent = root
target = empty("CamTarget", (0, 0, 1.5), parent=root, size=0.1)
tc = cam.constraints.new("TRACK_TO")
tc.target = target
tc.track_axis = "TRACK_NEGATIVE_Z"
tc.up_axis = "UP_Y"
# 0–3.7 sn: yerde yatan motorcunun arkasından yaklaşan ambulansa
for f in range(0, 111, 10):
    key(cam, f, loc=V((3.4 - f * 0.004, 8.6, 0.55 + f * 0.002)))
    key(target, f, loc=V((AX * 0.5 + 0.4, min(amb_y(f), 2.0), 1.3)))
CAMS = [
    (118, (4.6, 0.6, 1.7), (-1.2, 4.0, 1.3)), (165, (4.2, 0.0, 1.8), (-1.0, 2.6, 1.3)),
    (172, (2.6, -4.6, 1.9), (-1.2, 2.0, 1.2)), (240, (2.2, -5.4, 1.7), (-0.6, -0.5, 0.8)),
    (250, (3.3, -1.3, 1.25), (1.1, 0.6, 0.35)), (300, (3.0, -1.5, 1.4), (0.9, 0.2, 0.5)),
    (312, (3.8, -5.6, 2.3), (-0.6, 1.0, 0.9)), (388, (3.2, -4.0, 2.1), (-1.4, 2.6, 1.3)),
    (414, (3.4, -4.2, 2.2), (-1.5, 3.0, 1.4)),
]
for f, p, t in CAMS:
    key(cam, f, loc=V(p))
    key(target, f, loc=V(t))
for f in range(420, END + 1, 10):  # uzaklaşan ambulans: yüksek, geniş
    u = (f - 420) / 90
    key(cam, f, loc=V((3.6 + u * 1.2, -4.5 - u * 2, 2.4 + u * 2.6)))
    key(target, f, loc=V((AX, amb_y(f) - 1.0, 1.4)))
bpy.ops.object.select_all(action="DESELECT")
cam.select_set(True)
bpy.context.view_layer.objects.active = cam
bpy.ops.nla.bake(frame_start=0, frame_end=END, step=1, only_selected=True, visual_keying=True,
                 clear_constraints=True, bake_types={"OBJECT"})
bpy.data.objects.remove(target, do_unlink=True)

# ============ Dışa aktar ============
for o in lib.descendants(root):
    if o.animation_data and o.animation_data.action:
        o.animation_data.action.name = f"Ambulans_{o.name}"
bpy.ops.object.select_all(action="DESELECT")
for o in lib.descendants(root):
    o.select_set(True)
out = os.path.join(lib.ASSETS, "cutscene_ambulance.glb")
bpy.ops.export_scene.gltf(
    filepath=out, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
    export_lights=False, export_cameras=True, export_extras=True, export_animations=True,
    export_animation_mode="SCENE", export_force_sampling=True, export_frame_range=True,
    export_optimize_animation_size=True, export_draco_mesh_compression_enable=True)
print("YAZILDI", out, os.path.getsize(out) // 1024, "KB")
if "--save" in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "cutscene_ambulance.blend"))
