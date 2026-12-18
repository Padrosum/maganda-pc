"""Kara Panter Tekel -> assets/tekel.glb, web/assets/kara-panter.png

Köşe tekel bayii: camlı cephe, Kara Panter logolu ışıklı tabela (3B yazı ve
rozet), siyah-altın tente, içeride raflar dolusu şişe, buzdolapları, sigara
dolabı, tezgâh ve kasa. Tezgâhın arkasında satıcı Kara Panter: atlet, altın
zincir, kasket, elinde tespih. Yanında plastik masa ve sandalyeler, bira
kasaları.

Kök Tekel_Root: orijin cephe ortasında yerde, +Y cephenin baktığı yön (three'de
-Z). Panter düğümleri (oyunda canlandırılır): Panter, Panter_Head,
Panter_ArmR, Panter_ArmL, Panter_Tail.
Özel özellikler: width, depth (dükkân gövdesi).

Logo ayrıca 512x512 PNG olarak çizdirilir (harita simgesi, README):
`blender -b -P blender/tekel.py -- --logo`.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import lib  # noqa: E402
from lib import V, Builder, empty, mat  # noqa: E402

lib.reset()
FONT = os.path.join(lib.ROOT, "web", "fonts", "BarlowCondensed-SemiBold.ttf")

# ---------- Malzemeler ----------
GOLD = mat("KP_Gold", (0.95, 0.62, 0.08), metal=0.85, rough=0.35)
GOLD_E = mat("KP_Gold_Glow", (1.0, 0.68, 0.14), emit=(1.0, 0.62, 0.1), strength=3.0)
BLACK = mat("KP_Black", (0.006, 0.006, 0.008), rough=0.7)
SIGN_BG = mat("KP_Sign", (0.01, 0.01, 0.012), rough=0.4, coat=0.6)
EYE = mat("KP_Eye", (1.0, 0.8, 0.08), emit=(1.0, 0.78, 0.05), strength=1.8)  # sarı panter gözü
WHITE = mat("KP_White", (0.92, 0.92, 0.9), rough=0.6)
NOSE = mat("KP_Nose", (0.09, 0.07, 0.08), rough=0.5)
FUR = mat("KP_Fur", (0.03, 0.03, 0.036), rough=0.55, coat=0.25, coat_rough=0.3)
FUR_D = mat("KP_Fur_Dark", (0.06, 0.06, 0.065), rough=0.7)
ATLET = mat("KP_Atlet", (0.9, 0.9, 0.86), rough=0.8)
JEAN = mat("KP_Jean", (0.08, 0.1, 0.16), rough=0.8)
CAP = mat("KP_Kasket", (0.28, 0.27, 0.25), rough=0.85)
AMBER = mat("KP_Tespih", (0.75, 0.35, 0.05), rough=0.25, coat=0.8)
WALL = mat("Tekel_Wall", (0.78, 0.74, 0.66), rough=0.85)
WALL_IN = mat("Tekel_Interior", (0.9, 0.86, 0.76), rough=0.8, emit=(1.0, 0.92, 0.75), strength=0.35)
FLOOR = mat("Tekel_Floor", (0.55, 0.52, 0.48), rough=0.5, emit=(1.0, 0.92, 0.75), strength=0.12)
FRAME = mat("Tekel_Frame", (0.05, 0.05, 0.055), metal=0.6, rough=0.4)
GLASS = mat("Tekel_Glass", (0.25, 0.3, 0.32), metal=0.0, rough=0.05, alpha=0.22)
CEIL = mat("Tekel_Ceiling_Light", (1, 0.97, 0.9), emit=(1, 0.95, 0.85), strength=5)
SHELF = mat("Tekel_Shelf", (0.42, 0.3, 0.2), rough=0.6, emit=(1.0, 0.85, 0.6), strength=0.15)
FRIDGE_IN = mat("Tekel_Fridge_Light", (0.85, 0.95, 1.0), emit=(0.8, 0.92, 1.0), strength=1.6)
COUNTER = mat("Tekel_Counter", (0.2, 0.12, 0.07), rough=0.45)
COUNTER_TOP = mat("Tekel_Counter_Top", (0.82, 0.8, 0.76), rough=0.25)
REGISTER = mat("Tekel_Register", (0.15, 0.15, 0.17), rough=0.4)
SCREEN = mat("Tekel_Screen", (0.2, 0.6, 0.3), emit=(0.2, 0.9, 0.4), strength=2)
NEON_R = mat("Tekel_Neon_Red", (1, 0.1, 0.1), emit=(1, 0.1, 0.08), strength=5)
MAT_RUG = mat("Tekel_Rug", (0.08, 0.08, 0.08), rough=0.95)
TILE_D = mat("Tekel_Tile_Dark", (0.2, 0.19, 0.18), rough=0.35, emit=(1.0, 0.92, 0.75), strength=0.05)
TV = mat("Tekel_TV", (0.02, 0.02, 0.025), rough=0.3)
PITCH = mat("Tekel_TV_Pitch", (0.1, 0.6, 0.15), emit=(0.15, 0.75, 0.2), strength=1.6)
FREEZER = mat("Tekel_Freezer", (0.93, 0.93, 0.95), rough=0.4)
ICE = [mat(f"Ice_{i}", c, rough=0.5) for i, c in enumerate([(0.95, 0.4, 0.6), (0.5, 0.3, 0.15), (0.95, 0.9, 0.6), (0.4, 0.7, 0.95)])]
PAPER = mat("Tekel_Newspaper", (0.88, 0.87, 0.82), rough=0.9)
TEA = mat("Tekel_Tea", (0.6, 0.15, 0.02), rough=0.1, alpha=0.8)
PLASTIC = mat("Tekel_Plastic", (0.95, 0.95, 0.93), rough=0.5)
CRATE_Y = mat("Tekel_Crate_Y", (0.95, 0.72, 0.08), rough=0.55)
CRATE_G = mat("Tekel_Crate_G", (0.08, 0.45, 0.18), rough=0.55)
BOT_G = mat("Bottle_Green", (0.05, 0.3, 0.08), rough=0.15, emit=(0.1, 0.5, 0.12), strength=0.25)
BOT_B = mat("Bottle_Brown", (0.25, 0.1, 0.02), rough=0.15, emit=(0.5, 0.25, 0.05), strength=0.25)
BOT_C = mat("Bottle_Clear", (0.8, 0.85, 0.85), rough=0.1, emit=(0.8, 0.85, 0.85), strength=0.2)
BOT_R = mat("Bottle_Red", (0.4, 0.03, 0.05), rough=0.15, emit=(0.6, 0.05, 0.08), strength=0.25)
LABEL_R = mat("Label_Red", (0.75, 0.08, 0.06), rough=0.5)
LABEL_W = mat("Label_White", (0.95, 0.93, 0.85), rough=0.5)
CAN_COLS = [mat(f"Can_{i}", c, metal=0.7, rough=0.3) for i, c in enumerate(
    [(0.8, 0.1, 0.08), (0.9, 0.7, 0.15), (0.1, 0.4, 0.15), (0.15, 0.25, 0.7), (0.85, 0.85, 0.85)])]
PACKS = [mat(f"Pack_{i}", c, rough=0.6) for i, c in enumerate(
    [(0.85, 0.1, 0.1), (0.95, 0.95, 0.95), (0.15, 0.2, 0.6), (0.85, 0.75, 0.2), (0.15, 0.15, 0.15)])]
SNACK = [mat(f"Snack_{i}", c, rough=0.4) for i, c in enumerate(
    [(0.95, 0.6, 0.05), (0.9, 0.15, 0.2), (0.2, 0.55, 0.9), (0.3, 0.75, 0.2)])]

W, D, H = 12.0, 9.0, 4.2  # dükkân gövdesi (en, derinlik, yükseklik)
DOOR_X, DOOR_W = 3.2, 1.9


# ---------- 2B şekilden kalın levha (logo) ----------
def slab2d(b, pts, y0, thick, m, M=None):
    """pts: (u, v) çokgeni (saat yönü fark etmez); u -> x, v -> z, kalınlık +Y."""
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


def head_outline():
    """Panter başı önden: geniş elmacık, dar çene."""
    pts = []
    n = 48
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        x = 0.62 * math.copysign(abs(c) ** 0.75, c)
        y = 0.5 * math.copysign(abs(s) ** 0.9, s)
        if s < 0:  # alt yarı: çeneye doğru daralır
            x *= 1 - 0.38 * (-s) ** 1.4
            y *= 1.12
        pts.append((x, y + 0.02))
    return pts


def almond(cx, cy, w, h, tilt, n=10):
    pts = []
    for i in range(n + 1):
        u = -1 + 2 * i / n
        pts.append((u * w / 2, h / 2 * (1 - u * u) ** 0.8))
    for i in range(1, n):
        u = 1 - 2 * i / n
        pts.append((u * w / 2, -h / 2 * (1 - u * u) ** 0.8 * 0.7))
    c, s = math.cos(tilt), math.sin(tilt)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


def logo(b, M, depth=0.0, ring=True):
    """Rozet: siyah çerçeve, altın zemin, siyah panter başı, sarı gözler,
    beyaz dişler. Yarıçap 1, yüzü +Y."""
    y = depth
    if ring:
        slab2d(b, circle(0, 0, 1.0, 48), y, 0.06, BLACK, M)
        slab2d(b, circle(0, 0, 0.9, 48), y + 0.06, 0.012, GOLD, M)
        y += 0.072
    # kulaklar
    for sg in (-1, 1):  # küçük yuvarlak kulaklar (panter)
        slab2d(b, circle(sg * 0.4, 0.43, 0.17, 20), y, 0.02, BLACK, M)
        slab2d(b, circle(sg * 0.4, 0.45, 0.09, 16), y + 0.02, 0.006, NOSE, M)
    slab2d(b, head_outline(), y, 0.03, BLACK, M)
    yf = y + 0.03
    # alın çizgileri (altın ince kaşlar: öfkeli bakış)
    for sg in (-1, 1):
        brow = [(sg * 0.06, 0.13), (sg * 0.4, 0.24), (sg * 0.42, 0.2), (sg * 0.08, 0.09)]
        slab2d(b, brow, yf, 0.004, GOLD, M)
    for sg in (-1, 1):
        slab2d(b, almond(sg * 0.25, 0.04, 0.3, 0.14, sg * 0.3), yf, 0.006, EYE, M)
        slab2d(b, almond(sg * 0.25, 0.04, 0.12, 0.045, 1.5708), yf + 0.006, 0.004, BLACK, M)
    # ağız bölgesi, burun, dişler
    for sg in (-1, 1):
        slab2d(b, circle(sg * 0.1, -0.26, 0.13, 20), yf, 0.004, FUR_D, M)
    slab2d(b, [(-0.1, -0.1), (0.1, -0.1), (0.04, -0.2), (-0.04, -0.2)], yf + 0.004, 0.006, NOSE, M)
    for sg in (-1, 1):
        slab2d(b, [(sg * 0.05, -0.34), (sg * 0.12, -0.34), (sg * 0.085, -0.5)], yf + 0.004, 0.006, WHITE, M)
        for k in range(3):  # bıyıklar
            a = (k - 1) * 0.16
            x0, z0 = sg * 0.2, -0.27 + k * 0.035
            x1, z1 = sg * 0.62, -0.22 + k * 0.035 + a * 0.6
            dx, dz = x1 - x0, z1 - z0
            L = math.hypot(dx, dz)
            nx, nz = -dz / L * 0.006, dx / L * 0.006
            slab2d(b, [(x0 - nx, z0 - nz), (x1 - nx, z1 - nz), (x1 + nx, z1 + nz), (x0 + nx, z0 + nz)],
                   yf + 0.006, 0.003, GOLD, M)


def text_mesh(b, body, size, M, m, extrude=0.02):
    """Barlow Condensed yazısı -> ağ. Yazı yerel XZ düzleminde, yüzü +Y, ortalı."""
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
    # yazı XY'de yüzü +Z: önce X etrafında +90 (yüz -Y), sonra Z etrafında 180 (yüz +Y)
    R = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    b._add_bm(t, m, smooth=False, M=M @ R)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


# ---------- Dükkân ----------
root = empty("Tekel_Root")
root["width"], root["depth"] = W, D
shop = Builder()
props = Builder()
x0, x1, yb = -W / 2, W / 2, -D

shop.box((0, -D / 2, 0.05), (W, D, 0.1), FLOOR)
shop.box((0, yb + 0.1, H / 2), (W, 0.2, H), WALL)
for sg in (-1, 1):
    shop.box((sg * (W / 2 - 0.1), -D / 2, H / 2), (0.2, D, H), WALL)
shop.box((0, -D / 2, H + 0.12), (W + 0.3, D + 0.3, 0.24), WALL)
for sg in (-1, 1):  # çatı korkuluğu
    shop.box((sg * (W / 2 + 0.05), -D / 2, H + 0.45), (0.2, D + 0.3, 0.5), WALL)
shop.box((0, yb - 0.05, H + 0.45), (W + 0.3, 0.2, 0.5), WALL)
# iç yüzler (aydınlık iç mekân)
shop.box((0, yb + 0.21, H / 2), (W - 0.4, 0.02, H - 0.1), WALL_IN)
for sg in (-1, 1):
    shop.box((sg * (W / 2 - 0.21), -D / 2, H / 2), (0.02, D - 0.4, H - 0.1), WALL_IN)
shop.box((0, -D / 2, H - 0.01), (W - 0.4, D - 0.4, 0.02), WALL_IN)
for k in range(3):  # tavan ışıkları
    shop.box((-3 + k * 3, -D / 2, H - 0.04), (1.2, 0.5, 0.04), CEIL)

# cephe: kolonlar, alt kaide, vitrin camları, kapı
for xc in (x0 + 0.25, x1 - 0.25):
    shop.box((xc, -0.1, H / 2), (0.5, 0.3, H), WALL)
shop.box((0, -0.1, 3.05), (W, 0.3, 0.5), WALL)  # vitrin üstü
spans = [(x0 + 0.5, DOOR_X - DOOR_W / 2), (DOOR_X + DOOR_W / 2, x1 - 0.5)]
for a, c in spans:
    w_ = c - a
    mx = (a + c) / 2
    shop.box((mx, -0.1, 0.35), (w_, 0.3, 0.5), WALL)  # kaide
    shop.box((mx, -0.12, 1.7), (w_, 0.03, 2.2), GLASS)
    shop.box((mx, -0.1, 0.62), (w_, 0.12, 0.06), FRAME)
    shop.box((mx, -0.1, 2.78), (w_, 0.12, 0.06), FRAME)
    n = max(1, round(w_ / 2.2))
    for k in range(n + 1):
        shop.box((a + w_ * k / n, -0.1, 1.7), (0.06, 0.12, 2.2), FRAME)
# kapı: çerçeve ve cam
dx0, dx1 = DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2
# kapı açık (içeri girilir): sürgülü cam kanat sağdaki vitrinin arkasına çekilmiş
for xc in (dx0, dx1):
    shop.box((xc, -0.1, 1.4), (0.07, 0.12, 2.8), FRAME)
shop.box((DOOR_X, -0.1, 2.78), (DOOR_W, 0.12, 0.08), FRAME)
shop.box((dx1 + DOOR_W / 2 - 0.1, -0.24, 1.4), (DOOR_W - 0.1, 0.03, 2.7), GLASS)
for xc in (dx1 - 0.05 + 0.04, dx1 + DOOR_W - 0.15):
    shop.box((xc, -0.24, 1.4), (0.05, 0.05, 2.7), FRAME)
shop.box((dx1 + 0.2, -0.29, 1.1), (0.03, 0.06, 0.5), GOLD)  # kapı kolu
shop.box((DOOR_X, -0.6, 0.11), (DOOR_W - 0.2, 0.8, 0.02), MAT_RUG)  # paspas
# camda "7/24 AÇIK" neon
text_mesh(props, "7/24 AÇIK", 0.42, Matrix.Translation((-1.0, -0.07, 2.35)), NEON_R, 0.01)

# tabela: siyah kutu, altın kenar, 3B yazı ve rozet
SB_Y, SB_Z, SB_H = 0.25, 3.75, 1.3
shop.box((0, SB_Y, SB_Z), (W + 0.4, 0.5, SB_H), SIGN_BG)
for dz in (-SB_H / 2, SB_H / 2):
    shop.box((0, SB_Y + 0.26, SB_Z + dz), (W + 0.4, 0.04, 0.06), GOLD_E)
for sg in (-1, 1):
    shop.box((sg * (W / 2 + 0.2), SB_Y + 0.26, SB_Z), (0.06, 0.04, SB_H), GOLD_E)
LM = Matrix.Translation((x0 + 1.05, SB_Y + 0.25, SB_Z)) @ Matrix.Scale(0.6, 4)
logo(props, LM)
text_mesh(props, "KARA PANTER", 0.95, Matrix.Translation((0.55, SB_Y + 0.26, SB_Z + 0.12)), GOLD_E, 0.04)
text_mesh(props, "TEKEL BAYİ  •  7/24", 0.34, Matrix.Translation((0.55, SB_Y + 0.26, SB_Z - 0.44)), WHITE, 0.02)
# köşede çıkıntılı, iki yüzlü rozet tabela
BX = x1 + 0.05
shop.box((BX + 0.5, 0.35, 3.0), (1.0, 0.06, 0.06), FRAME)
for side in (1, -1):
    RM = Matrix.Translation((BX + 1.05, 0.35, 3.0)) @ Matrix.Rotation(math.pi / 2 * (1 - side), 4, "Z") \
        @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(0.42, 4)
    logo(props, RM, depth=0.0)

# tente: siyah-altın çizgili, eğik
AW_Y0, AW_Z0, AW_Y1, AW_Z1 = 0.05, 2.95, 1.35, 2.45
ang = math.atan2(AW_Z0 - AW_Z1, AW_Y1 - AW_Y0)
L = math.hypot(AW_Y1 - AW_Y0, AW_Z0 - AW_Z1)
nst = 14
aw_w = W - 1.2
for k in range(nst):
    xc = -aw_w / 2 + aw_w * (k + 0.5) / nst
    rot = Matrix.Rotation(-ang, 4, "X")
    shop.box((xc, (AW_Y0 + AW_Y1) / 2, (AW_Z0 + AW_Z1) / 2), (aw_w / nst, L, 0.03), GOLD if k % 2 else BLACK, rot=rot)
shop.box((0, AW_Y1, AW_Z1 - 0.12), (aw_w, 0.03, 0.25), BLACK)  # saçak
for k in range(nst):
    xc = -aw_w / 2 + aw_w * (k + 0.5) / nst
    shop.box((xc, AW_Y1 + 0.02, AW_Z1 - 0.12), (aw_w / nst * 0.8, 0.01, 0.2), GOLD if k % 2 else BLACK)

# ---------- İçerisi ----------
def bottle(b, x, y, z, kind):
    if kind == "raki":  # uzun, şeffaf, kırmızı etiket
        b.cyl((x, y, z), (x, y, z + 0.24), 0.04, m=BOT_C, seg=6)
        b.cyl((x, y, z + 0.24), (x, y, z + 0.34), 0.04, 0.014, m=BOT_C, seg=6)
        b.cyl((x, y, z + 0.08), (x, y, z + 0.16), 0.042, m=LABEL_R, seg=6)
    elif kind == "wine":
        b.cyl((x, y, z), (x, y, z + 0.2), 0.04, m=BOT_R, seg=6)
        b.cyl((x, y, z + 0.2), (x, y, z + 0.3), 0.04, 0.013, m=BOT_R, seg=6)
        b.cyl((x, y, z + 0.06), (x, y, z + 0.13), 0.042, m=LABEL_W, seg=6)
    else:  # bira
        m = BOT_G if kind == "green" else BOT_B
        b.cyl((x, y, z), (x, y, z + 0.15), 0.032, m=m, seg=6)
        b.cyl((x, y, z + 0.15), (x, y, z + 0.24), 0.032, 0.011, m=m, seg=6)


# arka duvar rafları
import random  # noqa: E402

rnd = random.Random(7)
RX0, RX1 = -2.2, 5.4
for lv in range(5):
    z = 0.35 + lv * 0.5
    props.box(((RX0 + RX1) / 2, yb + 0.45, z), (RX1 - RX0, 0.45, 0.04), SHELF)
    kind = ["raki", "wine", "green", "brown", "raki"][lv]
    x = RX0 + 0.1
    while x < RX1 - 0.1:
        bottle(props, x, yb + 0.42 + rnd.uniform(-0.06, 0.06), z + 0.02, kind if rnd.random() < 0.85 else "green")
        x += 0.11 if kind not in ("raki", "wine") else 0.13
for xs in (RX0, RX1):
    props.box((xs, yb + 0.45, 1.4), (0.05, 0.45, 2.6), SHELF)
# sağ duvar: buzdolapları (camlı, ışıklı, kutular)
for k in range(3):
    yc = -2.2 - k * 1.6
    fx = x1 - 0.65
    props.box((fx, yc, 1.05), (0.85, 1.5, 2.1), FRAME)
    props.box((fx - 0.3, yc, 1.1), (0.25, 1.35, 1.9), FRIDGE_IN)
    for lv in range(5):
        zz = 0.3 + lv * 0.38
        props.box((fx - 0.38, yc, zz - 0.02), (0.3, 1.35, 0.02), FRAME)
        for j in range(9):
            props.cyl((fx - 0.4, yc - 0.6 + j * 0.15, zz), (fx - 0.4, yc - 0.6 + j * 0.15, zz + 0.13), 0.035,
                      m=CAN_COLS[(lv + k) % 5] if lv % 2 == 0 else BOT_G if j % 2 else BOT_B, seg=6)
    props.box((fx - 0.44, yc, 1.1), (0.02, 1.4, 2.0), GLASS)
    props.box((fx - 0.45, yc + 0.6, 1.1), (0.04, 0.04, 0.5), GOLD)
# tezgâh (sol önde, L)
CX0, CX1, CY = -5.4, -1.6, -3.2
props.box(((CX0 + CX1) / 2, CY, 0.52), (CX1 - CX0, 0.65, 1.04), COUNTER)
props.box(((CX0 + CX1) / 2, CY + 0.02, 1.07), (CX1 - CX0 + 0.1, 0.75, 0.06), COUNTER_TOP)
props.box((CX1 - 0.3, CY - 1.1, 0.52), (0.6, 1.6, 1.04), COUNTER)
props.box((CX1 - 0.3, CY - 1.1, 1.07), (0.7, 1.7, 0.06), COUNTER_TOP)
# kasa, ekran, sakız standı
props.box((-2.6, CY - 0.05, 1.2), (0.4, 0.35, 0.2), REGISTER)
props.box((-2.6, CY - 0.18, 1.42), (0.32, 0.04, 0.24), REGISTER, rot=Matrix.Rotation(-0.3, 4, "X"))
props.box((-2.6, CY - 0.155, 1.42), (0.26, 0.01, 0.18), SCREEN, rot=Matrix.Rotation(-0.3, 4, "X"))
for j in range(4):
    for k in range(3):
        props.box((-4.6 + j * 0.16, CY + 0.15, 1.14 + k * 0.07), (0.13, 0.2, 0.06), SNACK[(j + k) % 4])
# sigara dolabı (tezgâhın arkasında, sol duvar)
props.box((x0 + 0.45, -5.5, 1.7), (0.5, 3.2, 1.6), FRAME)
for r_ in range(6):
    for c_ in range(16):
        props.box((x0 + 0.72, -6.95 + c_ * 0.19, 1.05 + r_ * 0.24), (0.04, 0.15, 0.2), PACKS[(r_ * 3 + c_) % 5])
# cips standı (kapının yanında)
for lv in range(4):
    props.box((1.4, -1.2, 0.3 + lv * 0.4), (1.2, 0.5, 0.03), FRAME)
    for j in range(5):
        props.box((0.95 + j * 0.22, -1.2, 0.45 + lv * 0.4), (0.18, 0.12, 0.26), SNACK[(j + lv) % 4])

# ---------- İçerisi (gezilebilir): yer karoları, ada reyonu, dondurma dolabı, TV, saat ----------
# Oyunda çarpışma: blender/city.py TEKEL_WALLS bu yerleşimi izler.
for i in range(-5, 6):
    for j in range(1, 9):
        if (i + j) % 2 == 0:
            shop.box((i + 0.0, -j + 0.5, 0.101), (1.0, 1.0, 0.002), TILE_D)
# ada reyonu: iki yüzlü, cips ve kuruyemiş
GX, GY = 1.8, -5.0
props.box((GX, GY, 0.7), (2.4, 0.7, 1.4), FRAME)
for lv in range(4):
    z = 0.25 + lv * 0.33
    for side in (-1, 1):
        props.box((GX, GY + side * 0.36, z), (2.3, 0.06, 0.02), SHELF)
        for j in range(11):
            props.box((GX - 1.05 + j * 0.21, GY + side * 0.34, z + 0.13), (0.16, 0.1, 0.24), SNACK[(j + lv + side) % 4])
text_mesh(props, "KURUYEMİŞ", 0.22, Matrix.Translation((GX, GY + 0.36, 1.55)), GOLD_E, 0.01)
props.box((GX, GY, 1.55), (2.4, 0.7, 0.3), BLACK)
# dondurma dolabı (arka sağ köşe): beyaz sandık, camlı üst, renkli kutular
IX, IY = 4.6, -7.4
props.box((IX, IY, 0.45), (1.4, 0.8, 0.9), FREEZER)
for j in range(6):
    for k in range(3):
        props.box((IX - 0.55 + j * 0.22, IY - 0.25 + k * 0.25, 0.9), (0.18, 0.2, 0.06), ICE[(j + k) % 4])
props.box((IX, IY, 0.96), (1.36, 0.76, 0.02), GLASS)
text_mesh(props, "DONDURMA", 0.16, Matrix.Translation((IX, IY + 0.41, 0.6)), ICE[3], 0.01)
# gazete standı (kapının solunda)
NX, NY = -0.8, -0.7
props.box((NX, NY, 0.45), (0.9, 0.35, 0.9), FRAME)
for k in range(3):
    props.box((NX, NY + 0.1 - k * 0.1, 0.55 + k * 0.18), (0.8, 0.06, 0.3), PAPER, rot=Matrix.Rotation(-0.35, 4, "X"))
# duvarda TV (tezgâhın üstünde, maç), saat, logo
props.box((-3.6, yb + 0.28, 3.2), (1.4, 0.08, 0.8), TV)
props.box((-3.6, yb + 0.33, 3.2), (1.28, 0.01, 0.68), PITCH)
props.box((-3.6, yb + 0.34, 3.2), (0.01, 0.005, 0.68), WHITE)
props.cyl((-3.6, yb + 0.335, 3.2), (-3.6, yb + 0.34, 3.2), 0.12, m=WHITE, seg=16)
props.cyl((-3.6, yb + 0.333, 3.2), (-3.6, yb + 0.341, 3.2), 0.11, m=PITCH, seg=16)
props.cyl((x1 - 0.25, -1.5, 3.3), (x1 - 0.2, -1.5, 3.3), 0.28, m=WHITE, seg=24)
props.box((x1 - 0.31, -1.5, 3.38), (0.01, 0.02, 0.16), BLACK)
props.box((x1 - 0.31, -1.44, 3.3), (0.01, 0.12, 0.02), BLACK)
logo(props, Matrix.Translation((1.6, yb + 0.25, 3.45)) @ Matrix.Scale(0.42, 4))
text_mesh(props, "KARA PANTER", 0.3, Matrix.Translation((3.6, yb + 0.25, 3.45)), GOLD_E, 0.015)
# tezgâhta çay bardağı
props.cyl((-2.0, CY + 0.15, 1.1), (-2.0, CY + 0.15, 1.2), 0.03, 0.035, m=TEA, seg=8)
props.cyl((-2.0, CY + 0.15, 1.1), (-2.0, CY + 0.15, 1.105), 0.05, m=WHITE, seg=10)

# ---------- Dışarısı: bira kasaları, plastik masa-sandalye ----------
def crate(b, x, y, z, m):
    b.box((x, y, z + 0.14), (0.4, 0.3, 0.28), m)
    for i in range(4):
        for j in range(3):
            b.cyl((x - 0.14 + i * 0.095, y - 0.09 + j * 0.09, z + 0.2), (x - 0.14 + i * 0.095, y - 0.09 + j * 0.09,
                                                                           z + 0.34), 0.025, m=BOT_B, seg=5)


for i, (cx, cy) in enumerate([(x0 + 0.9, 0.35), (x0 + 1.35, 0.35), (x0 + 0.9, 0.7)]):
    for lv in range(3 - i % 2):
        crate(props, cx, cy, lv * 0.3, CRATE_Y if (i + lv) % 2 else CRATE_G)


def chair(b, x, y, a):
    R = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, "Z")
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.cyl(R @ V((sx * 0.2, sy * 0.2, 0)), R @ V((sx * 0.21, sy * 0.21, 0.45)), 0.02, m=PLASTIC, seg=5)
    b.box(R @ V((0, 0, 0.46)), (0.46, 0.46, 0.04), PLASTIC, rot=Matrix.Rotation(a, 4, "Z"))
    b.box(R @ V((0, -0.22, 0.72)), (0.44, 0.04, 0.5), PLASTIC,
          rot=Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(-0.15, 4, "X"))


for tx, ty in ((x1 + 2.6, -1.6), (x1 + 2.6, -4.6)):
    props.cyl((tx, ty, 0), (tx, ty, 0.7), 0.04, m=PLASTIC, seg=6)
    props.cyl((tx, ty, 0.7), (tx, ty, 0.74), 0.45, m=PLASTIC, seg=16)
    for k in range(4):
        a = k * math.pi / 2
        chair(props, tx + 0.75 * math.sin(a), ty - 0.75 * math.cos(a), a)
    bottle(props, tx + 0.1, ty, 0.74, "green")
    bottle(props, tx - 0.12, ty + 0.1, 0.74, "brown")
    props.cyl((tx, ty - 0.15, 0.74), (tx, ty - 0.15, 0.8), 0.07, m=FRAME, seg=10)  # kül tablası

shop.build("Tekel_Shop", parent=root, weighted=False)
props.build("Tekel_Props", parent=root, weighted=False)

# ---------- Kara Panter (satıcı) ----------
PX, PY = -3.6, -4.15  # tezgâhın arkasında, müşteriye bakar (+Y)
pan = empty("Panter", (PX, PY, 0.1), parent=root)
body = Builder()
P = V((PX, PY, 0.1))
for sg in (-1, 1):
    body.cyl(P + V((sg * 0.12, 0, 0.05)), P + V((sg * 0.13, 0, 0.88)), 0.085, 0.1, m=JEAN, seg=10)
    body.sphere(P + V((sg * 0.12, 0.08, 0.04)), 0.09, FUR, sc=(0.9, 1.6, 0.6))
body.sphere(P + V((0, 0, 0.95)), 0.24, JEAN, sc=(1.05, 0.85, 0.6))
body.sphere(P + V((0, 0, 1.22)), 0.27, ATLET, sc=(1.0, 0.78, 1.15))
for sg in (-1, 1):  # omuzlar (kürk), atlet askıları
    body.sphere(P + V((sg * 0.25, -0.01, 1.43)), 0.1, FUR)
    body.box(P + V((sg * 0.13, 0.0, 1.44)), (0.05, 0.3, 0.06), ATLET)
body.sphere(P + V((0, 0.06, 1.38)), 0.14, FUR, sc=(1.2, 0.8, 0.6))  # göğüs açıklığı
body.cyl(P + V((0, 0, 1.4)), P + V((0, 0.01, 1.62)), 0.09, m=FUR, seg=10)
chain = [P + V((0.12 * math.sin(a), 0.1 * math.cos(a) + 0.01, 1.52 - 0.12 * max(0, math.cos(a)) ** 2))
         for a in [i * 2 * math.pi / 20 for i in range(21)]]
body.sweep(chain, 0.012, GOLD, seg=5)
body.sphere(P + V((0, 0.12, 1.37)), 0.03, GOLD, sc=(1, 0.4, 1.2))  # madalyon
body.build("Panter_Body", parent=pan, weighted=False)

# baş
HP = P + V((0, 0.01, 1.6))
headn = empty("Panter_Head", HP, parent=pan)
hb = Builder()
hb.sphere(HP + V((0, 0, 0.15)), 0.17, FUR, sc=(1.05, 0.95, 0.92), seg=16, rings=10)
hb.sphere(HP + V((0, 0.13, 0.09)), 0.085, FUR_D, sc=(1.15, 1.0, 0.75))
hb.sphere(HP + V((0, 0.21, 0.12)), 0.03, NOSE, sc=(1.2, 0.8, 0.8))
for sg in (-1, 1):
    hb.sphere(HP + V((sg * 0.065, 0.135, 0.19)), 0.03, EYE, sc=(1.25, 0.6, 0.8))
    hb.sphere(HP + V((sg * 0.065, 0.152, 0.19)), 0.012, BLACK, sc=(0.45, 0.5, 1.6))
    hb.cyl(HP + V((sg * 0.12, 0.0, 0.26)), HP + V((sg * 0.19, -0.01, 0.37)), 0.055, 0.008, m=FUR, seg=6)
    for k in range(3):
        hb.cyl(HP + V((sg * 0.07, 0.17, 0.08 + k * 0.02)), HP + V((sg * 0.24, 0.15, 0.06 + k * 0.04)), 0.003,
               m=WHITE, seg=4)
    hb.cyl(HP + V((sg * 0.025, 0.19, 0.04)), HP + V((sg * 0.027, 0.19, 0.0)), 0.009, 0.001, m=WHITE, seg=5)  # diş
hb.sphere(HP + V((0, -0.01, 0.27)), 0.17, CAP, sc=(1.05, 1.12, 0.38))  # kasket
hb.sphere(HP + V((0, 0.14, 0.25)), 0.11, CAP, sc=(1.1, 0.85, 0.15))  # siper
hb.build("Panter_HeadMesh", parent=headn, weighted=False)

# kollar: omuzdan; sağ kol el sallar, sol elde tespih
for sg, nm in ((1, "Panter_ArmR"), (-1, "Panter_ArmL")):
    SP = P + V((sg * 0.3, 0, 1.42))
    an = empty(nm, SP, parent=pan)
    ab = Builder()
    EL = SP + V((sg * 0.06, 0.08, -0.28))
    HD = EL + V((-sg * 0.04, 0.3, -0.08))
    ab.cyl(SP, EL, 0.065, 0.055, m=FUR, seg=8)
    ab.sphere(EL, 0.055, FUR)
    ab.cyl(EL, HD, 0.055, 0.05, m=FUR, seg=8)
    ab.sphere(HD + V((0, 0.03, 0)), 0.065, FUR, sc=(1.0, 1.2, 0.8))
    if sg < 0:  # tespih: el altından sarkan boncuk halkası ve püskül
        c = HD + V((0, 0.05, -0.12))
        for i in range(17):
            a = 2 * math.pi * i / 17
            ab.sphere(c + V((0.045 * math.sin(a), 0, 0.09 * math.cos(a))), 0.013, AMBER, seg=6, rings=4)
        ab.cyl(c + V((0, 0, -0.09)), c + V((0, 0, -0.16)), 0.008, 0.02, m=GOLD, seg=6)
    ab.build(nm + "Mesh", parent=an, weighted=False)

# kuyruk
TP = P + V((0, -0.2, 0.95))
tn = empty("Panter_Tail", TP, parent=pan)
tb = Builder()
tb.sweep(lib.smooth_path([TP, TP + V((0.05, -0.25, -0.3)), TP + V((0.15, -0.4, -0.5)), TP + V((0.25, -0.42, -0.3)),
                          TP + V((0.3, -0.35, -0.05))], 4), 0.035, FUR, seg=8)
tb.build("Panter_TailMesh", parent=tn, weighted=False)

lib.export_glb(root, os.path.join(lib.ASSETS, "tekel.glb"), draco=True)
print("TEKEL", sum(len(o.data.polygons) for o in lib.descendants(root) if o.type == "MESH"), "yüz")

# ---------- Logo görseli (512x512, saydam) ----------
if "--logo" in sys.argv:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    lb = Builder()
    logo(lb, Matrix.Identity(4))
    lo = lb.build("Logo", weighted=False)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = -0.35
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 512
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.color = (0.05, 0.04, 0.025)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.08
    cam.location = (0, 5, 0)
    cam.rotation_euler = (math.pi / 2, 0, math.pi)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.4
    sun.rotation_euler = (-math.pi / 2 + 0.5, 0.3, 0)
    sc.collection.objects.link(sun)
    sc.render.filepath = os.path.join(lib.ROOT, "web", "assets", "kara-panter.png")
    bpy.ops.render.render(write_still=True)
    print("LOGO", sc.render.filepath)
