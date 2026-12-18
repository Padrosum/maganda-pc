"""Ara sahne: Başkan Adrian makam odasında Motoriçe'si için ağlar.
-> assets/cutscene_office.glb (tek sahne animasyonu "Aglama", kamera "CutCam")

Oyuncu beş yaya ezince oynar. Kapalı bir oda: oyun kökü şehrin çok uzağına
koyar (dış dünya görünmez), oda kendi tavan ışığıyla aydınlanır.

Yerel çerçeve: oda zemini z=0, Başkan masanın arkasında oturur ve +Y'ye
(kapıya, kameraya) bakar. Arka duvar y=-2.6: üstünde altın çerçeveli Atatürk
posteri, solunda direkte Türk bayrağı. Masada "BAŞKAN ADRIAN PADROS"
isimliği, kalp çerçevede "Motoriçe'm" fotoğrafı, mendil kutusu.
Süre 16 sn, 30 kare/sn.

  0–3 sn    geniş açı: oda, poster, bayrak; Başkan başı önde, omuzları sarsılır
  3–8 sn    yakın: başını kaldırır, çerçeveye bakar, gözyaşları, mendil
  8–11 sn   çerçeve: "Motoriçe'm"
  11–16 sn  yüzünü ellerine gömer; kamera yavaşça geri çekilir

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
FPS, END = 30, 16 * 30
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, END
FONT = os.path.join(lib.ROOT, "web", "fonts", "BarlowCondensed-SemiBold.ttf")

# ---------- Malzemeler ----------
SUIT = mat("Adrian_Suit", (0.03, 0.04, 0.09), rough=0.6)
SHIRT = mat("Adrian_Shirt", (0.9, 0.9, 0.9), rough=0.6)
TIE = mat("Adrian_Tie", (0.6, 0.02, 0.03), rough=0.5)
SKIN = mat("Adrian_Skin", (0.75, 0.5, 0.36), rough=0.6)
HAIR = mat("Adrian_Hair", (0.02, 0.015, 0.012), rough=0.7)
SHOE = mat("Adrian_Shoe", (0.015, 0.012, 0.01), metal=0.2, rough=0.3)
SASH = mat("Mayor_Sash", (0.9, 0.04, 0.05), rough=0.5)
NOSE_R = mat("Adrian_Nose_Red", (0.85, 0.32, 0.28), rough=0.5)
TEAR = mat("Tear", (0.55, 0.8, 1.0), rough=0.05, emit=(0.4, 0.7, 1.0), strength=0.6)
TISSUE = mat("Tissue", (0.97, 0.97, 0.95), rough=0.9)

WALL = mat("Office_Wall", (0.62, 0.55, 0.42), rough=0.85)
PANEL = mat("Office_Panel", (0.28, 0.15, 0.07), rough=0.45, coat=0.4)
FLOOR = mat("Office_Parquet", (0.36, 0.2, 0.09), rough=0.4, coat=0.3)
FLOOR2 = mat("Office_Parquet_Dark", (0.27, 0.14, 0.06), rough=0.4, coat=0.3)
CARPET = mat("Office_Carpet", (0.45, 0.05, 0.06), rough=0.95)
CARPET_B = mat("Office_Carpet_Border", (0.8, 0.6, 0.2), rough=0.9)
CEIL = mat("Office_Ceiling", (0.92, 0.9, 0.85), rough=0.9)
LAMP = mat("Office_Lamp", (1, 0.96, 0.85), emit=(1, 0.93, 0.8), strength=2.5)
DESK = mat("Office_Desk", (0.2, 0.1, 0.04), rough=0.35, coat=0.6)
LEATHER_G = mat("Office_Desk_Leather", (0.05, 0.22, 0.1), rough=0.6)
LEATHER = mat("Office_Chair", (0.06, 0.03, 0.02), rough=0.35, coat=0.3)
GOLD = mat("Office_Gold", (0.95, 0.68, 0.18), metal=0.9, rough=0.3)
BLACK = mat("Office_Black", (0.01, 0.01, 0.012), rough=0.5)
WHITE = mat("Office_White", (0.95, 0.95, 0.93), rough=0.6)
RED = mat("Flag_Red", (0.78, 0.02, 0.06), rough=0.7, double=True)
SEPIA = mat("Poster_Sepia", (0.78, 0.66, 0.46), rough=0.9)
SEPIA_D = mat("Poster_Ink", (0.12, 0.08, 0.05), rough=0.9)
GLASS_W = mat("Office_Window", (0.75, 0.85, 1.0), emit=(0.7, 0.82, 1.0), strength=2.2)
BLIND = mat("Office_Blind", (0.9, 0.88, 0.82), rough=0.7)
PLANT = mat("Office_Plant", (0.1, 0.38, 0.12), rough=0.7)
POT = mat("Office_Pot", (0.55, 0.25, 0.12), rough=0.8)
BOOKS = [mat(f"Office_Book{i}", c, rough=0.7) for i, c in enumerate(
    [(0.5, 0.05, 0.05), (0.05, 0.15, 0.4), (0.1, 0.3, 0.12), (0.6, 0.45, 0.1), (0.2, 0.2, 0.22)])]
PINK = mat("Frame_Pink", (1.0, 0.35, 0.6), rough=0.4, emit=(1.0, 0.3, 0.55), strength=0.4)
PHOTO = mat("Frame_Photo", (1.0, 0.85, 0.9), rough=0.8)

root = empty("Office", size=1)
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


# ---------- 2B levha ve yazı (tekel.py'deki yardımcıların genelleşmiş hali) ----------
def slab2d(b, pts, y0, thick, m, M=None):
    """pts: (u, v) çokgeni; u -> x, v -> z, kalınlık +Y."""
    t = bmesh.new()
    vs = [t.verts.new((u, y0, v)) for u, v in pts]
    f = t.faces.new(vs)
    f.normal_update()
    if f.normal.y < 0:
        f.normal_flip()
    ext = bmesh.ops.extrude_face_region(t, geom=[f])
    nv = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(t, verts=nv, vec=(0, thick, 0))
    bmesh.ops.recalc_face_normals(t, faces=list(t.faces))
    b._add_bm(t, m, smooth=False, M=M)


def circle(cx, cy, r, n=32, a0=0.0, a1=2 * math.pi):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n)]


def text_mesh(b, body, size, M, m, extrude=0.01):
    """Yazı yerel XZ düzleminde, yüzü +Y, ortalı."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    t = bmesh.new()
    t.from_mesh(me)
    bmesh.ops.triangulate(t, faces=list(t.faces))
    Rx = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    b._add_bm(t, m, smooth=False, M=M @ Rx)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


def star(cx, cy, r, rot=0.0):
    pts = []
    for i in range(10):
        a = rot + math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.382
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def crescent(cx, cy, r1, dx, r2, n=48):
    """Dış daire (cx, cy, r1) eksi iç daire (cx+dx, cy, r2): ay."""
    # iki dairenin kesişim açıları
    x = (dx * dx + r1 * r1 - r2 * r2) / (2 * dx)
    h = math.sqrt(max(0.0, r1 * r1 - x * x))
    a1 = math.atan2(h, x)
    b1 = math.atan2(h, x - dx)
    pts = []
    for i in range(n + 1):  # dış yay: kesişimden kesişime, sol taraftan dolanır
        a = a1 + (2 * math.pi - 2 * a1) * i / n
        pts.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a)))
    for i in range(1, n):  # iç yay geri: alt kesişimden hoist tarafından üst kesişime
        a = (2 * math.pi - b1) - (2 * math.pi - 2 * b1) * i / n
        pts.append((cx + dx + r2 * math.cos(a), cy + r2 * math.sin(a)))
    return pts


# ============ Oda ============
RX0, RX1, RY0, RY1, RH = -3.6, 3.6, -2.6, 4.6, 3.2
room = Builder()
deco = Builder()
# parke: iki tonlu şeritler
n = 18
for k in range(n):
    x = RX0 + (RX1 - RX0) * (k + 0.5) / n
    room.box((x, (RY0 + RY1) / 2, -0.02), ((RX1 - RX0) / n, RY1 - RY0, 0.04), FLOOR if k % 2 else FLOOR2)
# halı: masanın önünde, altın kenarlı
deco.box((0, 1.6, 0.005), (3.6, 2.6, 0.01), CARPET_B)
deco.box((0, 1.6, 0.012), (3.3, 2.3, 0.01), CARPET)
# duvarlar (içe bakan), alt ahşap lambri, tavan
room.box((0, RY0 - 0.1, RH / 2), (RX1 - RX0 + 0.4, 0.2, RH), WALL)
room.box((0, RY1 + 0.1, RH / 2), (RX1 - RX0 + 0.4, 0.2, RH), WALL)
for sx, xw in ((-1, RX0), (1, RX1)):
    room.box((xw + sx * 0.1, (RY0 + RY1) / 2, RH / 2), (0.2, RY1 - RY0, RH), WALL)
room.box((0, (RY0 + RY1) / 2, RH + 0.05), (RX1 - RX0, RY1 - RY0, 0.1), CEIL)
room.box((0, RY0 + 0.03, 0.55), (RX1 - RX0, 0.06, 1.1), PANEL)
room.box((0, RY0 + 0.07, 1.12), (RX1 - RX0, 0.1, 0.06), PANEL)
room.box((0, RY1 - 0.03, 0.55), (RX1 - RX0, 0.06, 1.1), PANEL)
for xw, s in ((RX0, 1), (RX1, -1)):
    room.box((xw + s * 0.03, (RY0 + RY1) / 2, 0.55), (0.06, RY1 - RY0, 1.1), PANEL)
    room.box((xw + s * 0.07, (RY0 + RY1) / 2, 1.12), (0.1, RY1 - RY0, 0.06), PANEL)
# tavan lambaları ve süs kartonpiyer
for y in (-0.6, 2.4):
    deco.box((0, y, RH - 0.03), (1.6, 0.5, 0.05), LAMP)
deco.box((0, RY0 + 0.08, RH - 0.1), (RX1 - RX0, 0.16, 0.16), CEIL)
# pencere (sağ duvar): gün ışığı ve jaluzi
deco.box((RX1 - 0.02, 0.6, 1.9), (0.02, 2.2, 1.5), GLASS_W)
for k in range(12):
    deco.box((RX1 - 0.08, 0.6, 1.2 + k * 0.125), (0.02, 2.2, 0.05), BLIND, rot=Matrix.Rotation(0.5, 4, "Y"))
for z in (1.13, 2.67):
    deco.box((RX1 - 0.05, 0.6, z), (0.1, 2.36, 0.08), PANEL)

# ---------- Atatürk posteri (arka duvar, masanın tam arkası) ----------
PX, PZ, PW, PH = 0.0, 2.15, 1.1, 1.4
PY = RY0 + 0.02
poster = Builder()
poster.box((PX, PY + 0.03, PZ), (PW + 0.16, 0.05, PH + 0.16), GOLD)  # altın çerçeve
poster.box((PX, PY + 0.06, PZ), (PW, 0.02, PH), SEPIA)
PM = Matrix.Translation((PX, PY + 0.07, PZ))
# siyah takım elbiseli büst silueti, beyaz gömlek yakası, kravat
shoulders = [(-0.48, -0.7), (0.48, -0.7), (0.46, -0.42), (0.3, -0.24), (0.12, -0.18), (-0.12, -0.18), (-0.3, -0.24), (-0.46, -0.42)]
slab2d(poster, shoulders, 0, 0.005, SEPIA_D, PM)
slab2d(poster, [(-0.1, -0.19), (0.1, -0.19), (0.0, -0.42)], 0.005, 0.003, WHITE, PM)  # yaka
slab2d(poster, [(-0.025, -0.22), (0.025, -0.22), (0.04, -0.4), (0.0, -0.46), (-0.04, -0.4)], 0.008, 0.003, SEPIA_D, PM)
slab2d(poster, circle(0, -0.12, 0.075, 16), 0, 0.005, SEPIA_D, PM)  # boyun
# baş: hafif yan dönük oval, geriye taranmış saç çizgisi
head = [(0.17 * math.cos(a) * (1 - 0.12 * math.sin(a)), 0.07 + 0.23 * math.sin(a)) for a in [i * 2 * math.pi / 40 for i in range(40)]]
slab2d(poster, head, 0, 0.005, SEPIA_D, PM)
slab2d(poster, [(-0.12, 0.2), (0.13, 0.22), (0.16, 0.12), (0.17, 0.17), (0.1, 0.27), (-0.08, 0.27), (-0.15, 0.17)],
       0.005, 0.002, BLACK, PM)
text_mesh(poster, "ATATÜRK", 0.16, PM @ Matrix.Translation((0, 0.006, 0.47)), BLACK, 0.004)
text_mesh(poster, "Ne mutlu Türküm diyene", 0.075, PM @ Matrix.Translation((0, 0.006, -0.6)), BLACK, 0.003)

# ---------- Türk bayrağı (direkte, sol arka köşe) ----------
FX, FY = -2.1, RY0 + 0.55
flag = Builder()
flag.cyl((FX, FY, 0), (FX, FY, 0.06), 0.28, m=GOLD, seg=20)  # ayak
flag.cyl((FX, FY, 0.06), (FX, FY, 2.75), 0.025, m=GOLD, seg=10)
flag.sphere((FX, FY, 2.8), 0.06, GOLD, seg=10, rings=8)
# bez: direkten düz açılmış, kameraya hafif dönük; ay-yıldız resmî oranlarla (G = en)
FW, G = 1.35, 0.9
FZ = 2.6 - G / 2
FA = math.radians(-18)
FR_ = Matrix.Translation((FX + 0.03, FY, FZ)) @ Matrix.Rotation(FA, 4, "Z")
slab2d(flag, [(0, -G / 2), (FW, -G / 2), (FW, G / 2), (0, G / 2)], -0.006, 0.012, RED, FR_)
M = FR_ @ Matrix.Translation((0.5 * G, 0.006, 0))  # ön yüz (kameraya bakan)
slab2d(flag, crescent(0, 0, 0.25 * G, 0.0625 * G, 0.2 * G), 0.0, 0.004, WHITE, M)
slab2d(flag, star(0.198 * G, 0, 0.125 * G, rot=math.pi / 2), 0.0, 0.004, WHITE, M)

# ---------- Masa, koltuk, isimlik, eşyalar ----------
DY = 0.25
furn = Builder()
furn.rbox((0, DY, 0.76), (2.3, 1.05, 0.06), DESK, bevel=0.02)
furn.rbox((0, DY + 0.0, 0.775), (1.4, 0.6, 0.01), LEATHER_G, bevel=0.005)
for sx in (-1, 1):
    furn.rbox((sx * 0.85, DY, 0.37), (0.55, 0.95, 0.74), DESK, bevel=0.02)
    for k in range(3):
        furn.box((sx * 0.85, DY + 0.48, 0.15 + k * 0.22), (0.4, 0.01, 0.015), GOLD)
furn.box((0, DY + 0.46, 0.45), (1.15, 0.04, 0.6), DESK)  # ön panel
# isimlik: altın levha, siyah yazı
furn.rbox((0, DY + 0.38, 0.84), (0.9, 0.08, 0.1), GOLD, bevel=0.01, rot=Matrix.Rotation(-0.35, 4, "X"))
text_mesh(furn, "BAŞKAN ADRIAN PADROS", 0.06, Matrix.Translation((0, DY + 0.425, 0.845)) @ Matrix.Rotation(-0.35, 4, "X"),
          BLACK, 0.004)
# masa üstü: mendil kutusu, buruşuk mendiller, dosyalar, kalemlik, minik bayrak
furn.box((0.75, DY - 0.1, 0.86), (0.24, 0.13, 0.13), PINK)
furn.sphere((0.75, DY - 0.1, 0.95), 0.05, TISSUE, sc=(1, 0.6, 1.2))
for k, (x, y) in enumerate(((0.35, DY + 0.25), (-0.55, DY + 0.3), (0.5, DY + 0.33), (-0.3, DY - 0.25), (0.95, DY + 0.2))):
    furn.sphere((x, y, 0.82), 0.045, TISSUE, sc=(1.1, 0.9, 0.7), seg=8, rings=6)
for k in range(3):
    furn.box((-0.7, DY - 0.15, 0.81 + k * 0.025), (0.34, 0.25, 0.02), WHITE if k % 2 else BOOKS[1])
furn.cyl((-0.95, DY + 0.05, 0.79), (-0.95, DY + 0.05, 0.92), 0.04, m=BLACK, seg=10)
for k in range(3):
    furn.cyl((-0.95 + (k - 1) * 0.015, DY + 0.05, 0.85), (-0.95 + (k - 1) * 0.03, DY + 0.06, 1.0), 0.005, m=GOLD, seg=4)
furn.cyl((0.98, DY + 0.32, 0.79), (0.98, DY + 0.32, 1.02), 0.004, m=GOLD, seg=4)
furn.box((1.03, DY + 0.32, 0.98), (0.1, 0.004, 0.065), RED)
# koltuk: yüksek arkalıklı deri makam koltuğu
CY_ = -0.75
furn.cyl((0, CY_, 0.05), (0, CY_, 0.42), 0.04, m=GOLD, seg=8)
for k in range(5):
    a = k * 2 * math.pi / 5
    furn.cyl((0, CY_, 0.06), (0.3 * math.cos(a), CY_ + 0.3 * math.sin(a), 0.04), 0.02, m=BLACK, seg=6)
furn.rbox((0, CY_, 0.47), (0.62, 0.58, 0.12), LEATHER, bevel=0.05, segs=3)
furn.rbox((0, CY_ - 0.3, 1.05), (0.64, 0.14, 1.15), LEATHER, bevel=0.07, segs=3)
for sx in (-1, 1):
    furn.rbox((sx * 0.34, CY_, 0.68), (0.08, 0.5, 0.08), LEATHER, bevel=0.03)
    furn.cyl((sx * 0.34, CY_ + 0.1, 0.5), (sx * 0.34, CY_ + 0.1, 0.65), 0.025, m=GOLD, seg=6)
# misafir koltukları (masanın önü), kitaplık, saksı
for sx in (-1, 1):
    gx, gy = sx * 0.85, 1.75
    furn.rbox((gx, gy, 0.45), (0.62, 0.6, 0.12), LEATHER, bevel=0.05)
    furn.rbox((gx, gy + 0.28, 0.82), (0.62, 0.12, 0.7), LEATHER, bevel=0.05)
    for dx in (-0.25, 0.25):
        for dy in (-0.22, 0.22):
            furn.cyl((gx + dx, gy + dy, 0), (gx + dx, gy + dy, 0.4), 0.025, m=GOLD, seg=6)
BX = RX0 + 0.25
furn.box((BX, 0.8, 1.1), (0.4, 1.8, 2.2), PANEL)
for lv in range(5):
    z = 0.2 + lv * 0.42
    furn.box((BX + 0.02, 0.8, z), (0.38, 1.7, 0.03), DESK)
    y = 0.0
    k = 0
    while y < 1.55:
        h = 0.26 + 0.08 * ((k * 7 + lv * 3) % 4) / 3
        w = 0.04 + 0.02 * ((k * 5 + lv) % 3)
        furn.box((BX + 0.05, 0.0 + y + w / 2, z + 0.015 + h / 2), (0.28, w, h), BOOKS[(k + lv) % 5])
        y += w + 0.005
        k += 1
furn.cyl((RX1 - 0.5, RY0 + 0.5, 0), (RX1 - 0.5, RY0 + 0.5, 0.45), 0.22, 0.17, m=POT, seg=14)
for k in range(9):
    a = k * 2 * math.pi / 9
    furn.sphere((RX1 - 0.5 + 0.18 * math.cos(a), RY0 + 0.5 + 0.18 * math.sin(a), 0.75 + 0.25 * (k % 3) / 2), 0.22,
                PLANT, seg=8, rings=6, sc=(0.6, 0.6, 1.4))

for b, nm in ((room, "Office_Room"), (deco, "Office_Deco"), (poster, "Office_Poster"), (flag, "Office_Flag"),
              (furn, "Office_Furniture")):
    b.build(nm, pivot=Matrix.Identity(4), parent=root, weighted=False)

# ============ Başkan Adrian (oturuyor) ============
adrian = empty("Adrian", (0, 0, 0), parent=root, size=0.3)
torso = empty("Adrian_Torso", (0, 0, 0.55), parent=adrian, size=0.2)  # kalçadan eğilir
lb = Builder()
for sx in (-1, 1):
    lb.cyl((sx * 0.11, 0.0, 0.55), (sx * 0.11, 0.45, 0.55), 0.085, 0.075, m=SUIT, seg=10)  # uyluk
    lb.cyl((sx * 0.11, 0.45, 0.55), (sx * 0.11, 0.48, 0.1), 0.07, 0.06, m=SUIT, seg=10)  # baldır
    lb.rbox((sx * 0.11, 0.55, 0.05), (0.11, 0.27, 0.1), SHOE, bevel=0.03)
lb.build("Adrian_Legs", pivot=Matrix.Identity(4), parent=adrian, weighted=False)
bb = Builder()
bb.rbox((0, 0, 0.62), (0.44, 0.26, 0.14), SUIT, bevel=0.05)
bb.rbox((0, 0, 0.9), (0.46, 0.26, 0.62), SUIT, bevel=0.08, segs=3)
bb.rbox((0, 0.125, 1.0), (0.16, 0.02, 0.34), SHIRT, bevel=0.01)
bb.rbox((0, 0.14, 0.97), (0.06, 0.02, 0.3), TIE, bevel=0.01)
bb.rbox((0, 0.0, 0.92), (0.08, 0.28, 0.75), SASH, rot=Matrix.Rotation(math.radians(38), 4, "Y"), bevel=0.01)
bb.cyl((0, 0, 1.19), (0, 0, 1.28), 0.06, m=SKIN, seg=10)
bb.build("Adrian_Body", pivot=Matrix.Translation((0, 0, 0.55)), parent=torso, weighted=False)

HP = V((0, 0, 1.29))
headn = empty("Adrian_Head", HP, parent=torso, size=0.1)
hm = Builder()
hm.sphere(HP + V((0, 0, 0.14)), 0.15, SKIN, seg=16, rings=10, sc=(1, 1.05, 1.15))
hm.sphere(HP + V((0, -0.02, 0.2)), 0.155, HAIR, seg=16, rings=8, sc=(1.02, 1.0, 0.7))
for sx in (-1, 1):
    # kapalı, ağlayan gözler: aşağı kıvrık çizgi; üzgün kaşlar (içe doğru yukarı)
    hm.box(HP + V((sx * 0.055, 0.145, 0.165)), (0.05, 0.012, 0.01), HAIR, rot=Matrix.Rotation(sx * 0.35, 4, "Y"))
    hm.box(HP + V((sx * 0.06, 0.142, 0.215)), (0.06, 0.014, 0.014), HAIR, rot=Matrix.Rotation(-sx * 0.45, 4, "Y"))
hm.sphere(HP + V((0, 0.16, 0.11)), 0.03, NOSE_R, seg=10, rings=6)  # ağlamaktan kızarmış burun
hm.rbox(HP + V((0, 0.15, 0.07)), (0.1, 0.02, 0.02), HAIR, bevel=0.005)  # bıyık
for sx in (-1, 1):  # aşağı kıvrık dudak
    hm.box(HP + V((sx * 0.025, 0.146, 0.03)), (0.04, 0.01, 0.01), TIE, rot=Matrix.Rotation(-sx * 0.5, 4, "Y"))
hm.build("Adrian_HeadMesh", pivot=Matrix.Translation(HP), parent=headn, weighted=False)

ARMS = {}
for sx, s in ((-1, "L"), (1, "R")):
    SH = V((sx * 0.28, 0, 1.13))
    EL = SH + V((0, 0, -0.32))
    sh = empty(f"Adrian_Shoulder_{s}", SH, parent=torso, size=0.08)
    ab = Builder()
    ab.cyl(SH, EL, 0.07, 0.06, m=SUIT, seg=10)
    ab.build(f"Adrian_Upper_{s}", pivot=Matrix.Translation(SH), parent=sh, weighted=False)
    el = empty(f"Adrian_Elbow_{s}", EL, parent=sh, size=0.06)
    fb = Builder()
    fb.cyl(EL, EL + V((0, 0, -0.28)), 0.058, 0.05, m=SUIT, seg=10)
    fb.sphere(EL + V((0, 0, -0.33)), 0.055, SKIN, seg=10, rings=6)
    if s == "R":  # sağ elde kalp çerçeveli "Motoriçe'm" fotoğrafı
        HM = Matrix.Translation(EL + V((0, 0.02, -0.4)))
        heart = []
        for i in range(48):
            t = 2 * math.pi * i / 48
            heart.append((0.012 * 16 * math.sin(t) ** 3, 0.012 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
        FM_ = HM @ Matrix.Rotation(-math.pi / 2, 4, "X")  # kol öne uzanınca yüz kameraya döner
        slab2d(fb, heart, 0.0, 0.025, PINK, FM_)
        slab2d(fb, [(x * 0.82, y * 0.82 + 0.005) for x, y in heart], 0.025, 0.004, PHOTO, FM_)
        text_mesh(fb, "Motoriçe'm", 0.05, FM_ @ Matrix.Translation((0, 0.031, -0.005)), TIE, 0.003)
    else:  # sol elde mendil
        fb.sphere(EL + V((0, 0.03, -0.38)), 0.07, TISSUE, seg=10, rings=6, sc=(1.0, 0.7, 1.3))
    fb.build(f"Adrian_Fore_{s}", pivot=Matrix.Translation(EL), parent=el, weighted=False)
    ARMS[s] = (sh, el)

# gözyaşları: başa bağlı küçük damlalar, gözden yanağa süzülüp düşer
TEARS = []
for sx in (-1, 1):
    for k in range(3):
        tb = Builder()
        tb.sphere((0, 0, 0), 0.016, TEAR, seg=8, rings=6, sc=(0.8, 0.8, 1.3))
        ob = tb.build(f"Tear_{'L' if sx < 0 else 'R'}{k}", pivot=Matrix.Identity(4), parent=headn, weighted=False)
        TEARS.append((ob, sx, k))
bpy.context.view_layer.update()
adrian.location = V((0, -0.72, 0))

# ---------- Başkanın ağlaması ----------
shR, elR = ARMS["R"]
shL, elL = ARMS["L"]
# kollar: başlangıçta masada, çerçeve sağ elde masaya yatık
for f in (0, 80):
    key(shR, f, rot=R(55, 0, -8))
    key(elR, f, rot=R(35, 0, 0))
    key(shL, f, rot=R(55, 0, 8))
    key(elL, f, rot=R(40, 0, 0))
# 0–3 sn: baş önde, omuzlar hıçkırıkla sarsılır
key(headn, 0, rot=R(-30, 0, 0))
key(headn, 80, rot=R(-28, 0, 4))
for i, f in enumerate(range(0, 95, 6)):
    key(torso, f, rot=R(-12 + (3 if i % 2 else 0), 0, 0))
# 3–8 sn: başını kaldırır, çerçeveyi yüzüne kaldırıp bakar, sol elle mendil gözlerine
key(headn, 100, rot=R(5, 0, 0))
key(shR, 110, rot=R(70, 0, -20))
key(elR, 110, rot=R(75, 0, 0))
key(shL, 120, rot=R(40, 0, 25))
key(elL, 120, rot=R(120, 0, 0))
for i, f in enumerate(range(125, 240, 14)):
    key(elL, f, rot=R(120 + (12 if i % 2 else -6), 0, 0))  # gözünü siler
    key(headn, f, rot=R(8 if i % 2 else 2, 0, -5 if i % 2 else 3))
    key(torso, f, rot=R(-2 if i % 2 else 2, 0, 0))
key(shR, 240, rot=R(72, 0, -18))
key(elR, 240, rot=R(78, 0, 0))
# 8–11 sn: çerçeveyi kameraya (öne) doğru tutar
key(shR, 260, rot=R(85, 0, -5))
key(elR, 260, rot=R(20, 0, 0))
key(shR, 330, rot=R(85, 0, -5))
key(elR, 330, rot=R(20, 0, 0))
key(headn, 330, rot=R(-10, 0, 0))
key(shL, 260, rot=R(55, 0, 8))
key(elL, 260, rot=R(40, 0, 0))
key(shL, 330, rot=R(55, 0, 8))
key(elL, 330, rot=R(40, 0, 0))
# 11–16 sn: yüzünü ellerine gömer, hıçkırır
key(shR, 350, rot=R(60, 0, -28))
key(elR, 350, rot=R(125, 0, 0))
key(shL, 350, rot=R(60, 0, 28))
key(elL, 350, rot=R(125, 0, 0))
key(headn, 350, rot=R(-25, 0, 0))
for i, f in enumerate(range(340, END + 1, 7)):
    key(torso, f, rot=R(-18 + (4 if i % 2 else 0), 0, 2 if i % 4 < 2 else -2))
key(shR, END, rot=R(60, 0, -28))
key(elR, END, rot=R(125, 0, 0))
key(shL, END, rot=R(60, 0, 28))
key(elL, END, rot=R(125, 0, 0))
key(headn, END, rot=R(-25, 0, 0))

# gözyaşı döngüleri (baş yerel koordinatında)
for ob, sx, k in TEARS:
    eye = V((sx * 0.06, 0.15, 0.16))
    cheek = V((sx * 0.085, 0.13, 0.04))
    drop = V((sx * 0.09, 0.16, -0.35))
    key(ob, 0, loc=eye, scale=0.0)
    f = 95 + k * 11 + (5 if sx > 0 else 0)
    while f + 26 < END:
        key(ob, f - 1, loc=eye, scale=0.0)
        key(ob, f, loc=eye, scale=0.6)
        key(ob, f + 14, loc=cheek, scale=1.0)
        key(ob, f + 24, loc=drop, scale=0.8)
        key(ob, f + 25, loc=drop, scale=0.0)
        f += 34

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
# çerçevenin 8–11 sn'deki gerçek konumu (kolun ucunda): yakın çekim ona bakar
sc.frame_set(295)
bpy.context.view_layer.update()
elw = bpy.data.objects["Adrian_Elbow_R"]
PF = root.matrix_world.inverted() @ (elw.matrix_world @ V((0, 0.02, -0.4)))
print("CERCEVE", tuple(round(c, 2) for c in PF))
sc.frame_set(0)
for f, p, t in ((0, (2.6, 4.2, 2.0), (-0.2, -1.2, 1.55)), (88, (1.9, 3.6, 1.8), (-0.2, -1.2, 1.4)),
                (100, (0.55, 1.15, 1.45), (0, -0.7, 1.45)), (240, (0.35, 0.95, 1.4), (0, -0.7, 1.45)),
                (255, tuple(PF + V((0.12, 0.75, 0.12))), tuple(PF)), (330, tuple(PF + V((0.05, 0.6, 0.08))), tuple(PF)),
                (345, (1.1, 1.8, 1.6), (0, -0.8, 1.3)), (END, (0.0, 4.3, 2.1), (0, -1.6, 1.6))):
    key(cam, f, loc=V(p))
    key(target, f, loc=V(t))

bpy.ops.object.select_all(action="DESELECT")
cam.select_set(True)
bpy.context.view_layer.objects.active = cam
bpy.ops.nla.bake(frame_start=0, frame_end=END, step=1, only_selected=True, visual_keying=True,
                 clear_constraints=True, bake_types={"OBJECT"})
bpy.data.objects.remove(target, do_unlink=True)

# ============ Dışa aktar ============
for o in lib.descendants(root):
    if o.animation_data and o.animation_data.action:
        o.animation_data.action.name = f"Aglama_{o.name}"
bpy.ops.object.select_all(action="DESELECT")
for o in lib.descendants(root):
    o.select_set(True)
root.select_set(True)
out = os.path.join(lib.ASSETS, "cutscene_office.glb")
bpy.ops.export_scene.gltf(
    filepath=out, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
    export_lights=False, export_cameras=True, export_extras=True, export_animations=True,
    export_animation_mode="SCENE", export_force_sampling=True, export_frame_range=True,
    export_optimize_animation_size=True, export_draco_mesh_compression_enable=False)
print("YAZILDI", out, os.path.getsize(out) // 1024, "KB")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "cutscene_office.blend"))
