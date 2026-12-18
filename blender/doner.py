"""Maviş Döner -> assets/doner.glb

Mahalle dönercisi: mavi-beyaz cephe, ışıklı "MAVİŞ DÖNER" tabelası (3B yazı,
döner rozeti), mavi-beyaz çizgili tente. İçeride dama karo zemin, mavi
çini kuşaklı duvarlar, kömür kızılı döner ocağı ve dönen şiş, davlumbaz,
camlı salata vitrini (domates, soğan, maydanoz, turşu), lavaş yığını,
ayran makinesi ve bakır tas, ışıklı menü panosu, ayran dolabı, iki masa ve
sandalyeler, asma lambalar. Tezgâhın arkasında Döner Ustası: beyaz ceket,
mavi önlük, aşçı şapkası, bıyık, sağ elinde uzun döner bıçağı. Dışarıda
masa, A-pano ve tabelaya adını veren mavi gözlü beyaz kedi Maviş.

Kök Doner_Root: orijin cephe ortasında yerde, +Y cephenin baktığı yön (three'de
-Z). Oyunda canlandırılan düğümler: Usta, Usta_Head, Usta_ArmR, Usta_ArmL,
Doner_Spit (dikey eksende döner), Mavis_Tail.
Çarpışma: blender/city.py DONER_WALLS bu yerleşimi izler.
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
BLUE = mat("MD_Blue", (0.04, 0.22, 0.62), rough=0.45, coat=0.4)
BLUE_D = mat("MD_Blue_Dark", (0.02, 0.08, 0.25), rough=0.5)
BLUE_E = mat("MD_Blue_Glow", (0.2, 0.55, 1.0), emit=(0.25, 0.6, 1.0), strength=4.0)
WHITE_E = mat("MD_White_Glow", (1, 1, 1), emit=(1, 0.98, 0.95), strength=3.0)
ORANGE_E = mat("MD_Orange_Glow", (1, 0.45, 0.08), emit=(1, 0.42, 0.06), strength=4.5)
SIGN_BG = mat("MD_Sign", (0.92, 0.94, 0.97), rough=0.35, emit=(0.9, 0.95, 1.0), strength=0.5)
WALL = mat("Doner_Wall", (0.93, 0.92, 0.88), rough=0.85)
WALL_IN = mat("Doner_Interior", (0.95, 0.93, 0.86), rough=0.8, emit=(1.0, 0.94, 0.8), strength=0.35)
TILE_B = mat("Doner_Tile_Blue", (0.08, 0.3, 0.7), rough=0.2, emit=(0.3, 0.5, 1.0), strength=0.08)
TILE_W = mat("Doner_Tile_White", (0.92, 0.93, 0.95), rough=0.2, emit=(1.0, 0.97, 0.9), strength=0.1)
FRAME = mat("Doner_Frame", (0.05, 0.06, 0.08), metal=0.6, rough=0.4)
GLASS = mat("Doner_Glass", (0.25, 0.3, 0.34), rough=0.05, alpha=0.22)
CEIL = mat("Doner_Ceiling_Light", (1, 0.97, 0.9), emit=(1, 0.95, 0.85), strength=5)
STEEL = mat("Doner_Steel", (0.75, 0.76, 0.78), metal=0.9, rough=0.25)
STEEL_D = mat("Doner_Steel_Dark", (0.3, 0.31, 0.33), metal=0.85, rough=0.35)
COPPER = mat("Doner_Copper", (0.85, 0.42, 0.2), metal=0.95, rough=0.25)
COUNTER = mat("Doner_Counter", (0.06, 0.18, 0.45), rough=0.4)
COUNTER_TOP = mat("Doner_Counter_Top", (0.85, 0.84, 0.8), rough=0.2)
WOOD = mat("Doner_Wood", (0.45, 0.28, 0.15), rough=0.6)
HEAT = mat("Doner_Heater", (1.0, 0.35, 0.05), emit=(1.0, 0.32, 0.04), strength=6.0)
MEAT = mat("Doner_Meat", (0.45, 0.2, 0.08), rough=0.75)
MEAT_C = mat("Doner_Meat_Crisp", (0.3, 0.12, 0.04), rough=0.85)
FAT = mat("Doner_Fat", (0.85, 0.75, 0.55), rough=0.5)
TOMATO = mat("Doner_Tomato", (0.8, 0.08, 0.05), rough=0.35)
ONION = mat("Doner_Onion", (0.92, 0.85, 0.9), rough=0.4)
PARSLEY = mat("Doner_Parsley", (0.12, 0.5, 0.1), rough=0.6)
PICKLE = mat("Doner_Pickle", (0.5, 0.6, 0.15), rough=0.4)
PEPPER = mat("Doner_Pepper", (0.35, 0.65, 0.12), rough=0.35)
LAVAS = mat("Doner_Lavas", (0.93, 0.85, 0.65), rough=0.85)
AYRAN = mat("Doner_Ayran", (0.97, 0.97, 0.94), rough=0.35)
PLASTIC = mat("Doner_Plastic", (0.95, 0.95, 0.93), rough=0.5)
NAPKIN = mat("Doner_Napkin", (0.98, 0.98, 0.98), rough=0.9)
RED = mat("Doner_Red", (0.75, 0.06, 0.05), rough=0.45)
SKIN = mat("Usta_Skin", (0.72, 0.5, 0.36), rough=0.6)
HAIR = mat("Usta_Hair", (0.05, 0.04, 0.035), rough=0.7)
JACKET = mat("Usta_Jacket", (0.95, 0.95, 0.93), rough=0.7)
APRON = mat("Usta_Apron", (0.05, 0.2, 0.55), rough=0.75)
PANTS = mat("Usta_Pants", (0.1, 0.1, 0.12), rough=0.8)
EYE_D = mat("Usta_Eye", (0.03, 0.02, 0.02), rough=0.3)
CAT_W = mat("Mavis_Fur", (0.95, 0.95, 0.94), rough=0.7)
CAT_P = mat("Mavis_Pink", (0.95, 0.6, 0.65), rough=0.6)
CAT_EYE = mat("Mavis_Eye", (0.2, 0.55, 1.0), emit=(0.2, 0.55, 1.0), strength=1.5)
BLACK = mat("MD_Black", (0.01, 0.01, 0.012), rough=0.6)

W, D, H = 12.0, 9.0, 4.2  # dükkân gövdesi (en, derinlik, yükseklik): tekel ile aynı parsel
DOOR_X, DOOR_W = 3.2, 1.9


def text_mesh(b, body, size, M, m, extrude=0.02, align="CENTER"):
    """Barlow Condensed yazısı -> ağ. Yazı yerel XZ düzleminde, yüzü +Y."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.resolution_u = 3  # harf eğrileri kaba: yüz sayısı ~4 kat azalır
    cu.align_x = align
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    t = bmesh.new()
    t.from_mesh(me)
    bmesh.ops.triangulate(t, faces=list(t.faces))
    R = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    b._add_bm(t, m, smooth=False, M=M @ R)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


def T(x, y, z):
    return Matrix.Translation((x, y, z))


# ---------- Dükkân gövdesi ----------
root = empty("Doner_Root")
root["width"], root["depth"] = W, D
shop = Builder()
props = Builder()
x0, x1, yb = -W / 2, W / 2, -D

# dama karo zemin (mavi-beyaz)
N_T = 0.75
for i in range(int(W / N_T)):
    for j in range(int(D / N_T)):
        shop.box((x0 + N_T * (i + 0.5), -N_T * (j + 0.5), 0.05), (N_T, N_T, 0.1), TILE_B if (i + j) % 2 else TILE_W)
shop.box((0, yb + 0.1, H / 2), (W, 0.2, H), WALL)
for sg in (-1, 1):
    shop.box((sg * (W / 2 - 0.1), -D / 2, H / 2), (0.2, D, H), WALL)
shop.box((0, -D / 2, H + 0.12), (W + 0.3, D + 0.3, 0.24), WALL)
for sg in (-1, 1):
    shop.box((sg * (W / 2 + 0.05), -D / 2, H + 0.45), (0.2, D + 0.3, 0.5), BLUE)
shop.box((0, yb - 0.05, H + 0.45), (W + 0.3, 0.2, 0.5), BLUE)
# iç yüzler: üstte krem sıva, altta mavi çini kuşak (iki sıra), aralarında beyaz bordür
shop.box((0, yb + 0.21, H / 2 + 0.6), (W - 0.4, 0.02, H - 1.3), WALL_IN)
for sg in (-1, 1):
    shop.box((sg * (W / 2 - 0.21), -D / 2, H / 2 + 0.6), (0.02, D - 0.4, H - 1.3), WALL_IN)
shop.box((0, -D / 2, H - 0.01), (W - 0.4, D - 0.4, 0.02), WALL_IN)
CH = 0.3  # çini boyu
for row in range(4):
    z = 0.1 + CH * (row + 0.5)
    for k in range(int((W - 0.4) / CH)):
        xa = x0 + 0.2 + CH * (k + 0.5)
        shop.box((xa, yb + 0.225, z), (CH - 0.02, 0.02, CH - 0.02), TILE_B if (k + row) % 2 else TILE_W)
    for sg in (-1, 1):
        for k in range(int((D - 0.4) / CH)):
            ya = yb + 0.2 + CH * (k + 0.5)
            if ya > -0.4:
                continue
            shop.box((sg * (W / 2 - 0.225), ya, z), (0.02, CH - 0.02, CH - 0.02), TILE_B if (k + row) % 2 else TILE_W)
shop.box((0, yb + 0.235, 0.1 + 4 * CH + 0.04), (W - 0.4, 0.03, 0.06), BLUE)
for sg in (-1, 1):
    shop.box((sg * (W / 2 - 0.235), -D / 2, 0.1 + 4 * CH + 0.04), (0.03, D - 0.4, 0.06), BLUE)
for k in range(3):  # tavan ışıkları
    shop.box((-3 + k * 3, -2.0, H - 0.04), (1.2, 0.5, 0.04), CEIL)

# ---------- Cephe: kolonlar, kaide, vitrin, açık kapı ----------
for xc in (x0 + 0.25, x1 - 0.25):
    shop.box((xc, -0.1, H / 2), (0.5, 0.3, H), BLUE)
shop.box((0, -0.1, 3.05), (W, 0.3, 0.5), BLUE)
spans = [(x0 + 0.5, DOOR_X - DOOR_W / 2), (DOOR_X + DOOR_W / 2, x1 - 0.5)]
for a, c in spans:
    w_ = c - a
    mx = (a + c) / 2
    shop.box((mx, -0.1, 0.35), (w_, 0.3, 0.5), BLUE_D)
    shop.box((mx, -0.12, 1.7), (w_, 0.03, 2.2), GLASS)
    shop.box((mx, -0.1, 0.62), (w_, 0.12, 0.06), FRAME)
    shop.box((mx, -0.1, 2.78), (w_, 0.12, 0.06), FRAME)
    n = max(1, round(w_ / 2.2))
    for k in range(n + 1):
        shop.box((a + w_ * k / n, -0.1, 1.7), (0.06, 0.12, 2.2), FRAME)
dx0, dx1 = DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2
for xc in (dx0, dx1):
    shop.box((xc, -0.1, 1.4), (0.07, 0.12, 2.8), FRAME)
shop.box((DOOR_X, -0.1, 2.78), (DOOR_W, 0.12, 0.08), FRAME)
shop.box((dx1 + DOOR_W / 2 - 0.1, -0.24, 1.4), (DOOR_W - 0.1, 0.03, 2.7), GLASS)  # sürgülü kanat açık
shop.box((dx1 + 0.2, -0.29, 1.1), (0.03, 0.06, 0.5), STEEL)
shop.box((DOOR_X, -0.6, 0.11), (DOOR_W - 0.2, 0.8, 0.02), BLUE_D)  # paspas
# camda neon yazılar
text_mesh(props, "SICAK DÖNER", 0.4, T(-2.6, -0.07, 2.35), ORANGE_E, 0.01)
text_mesh(props, "AYRAN • DÜRÜM • İSKENDER", 0.2, T(-2.6, -0.07, 1.95), WHITE_E, 0.008)

# tabela: beyaz ışıklı kutu, mavi kenar, 3B yazı ve döner rozeti
SB_Y, SB_Z, SB_H = 0.25, 3.75, 1.3
shop.box((0, SB_Y, SB_Z), (W + 0.4, 0.5, SB_H), SIGN_BG)
for dz in (-SB_H / 2, SB_H / 2):
    shop.box((0, SB_Y + 0.26, SB_Z + dz), (W + 0.4, 0.05, 0.08), BLUE_E)
for sg in (-1, 1):
    shop.box((sg * (W / 2 + 0.2), SB_Y + 0.26, SB_Z), (0.08, 0.05, SB_H), BLUE_E)
text_mesh(props, "MAVİŞ DÖNER", 0.95, T(0.7, SB_Y + 0.27, SB_Z + 0.12), BLUE, 0.05)
text_mesh(props, "ODUN KÖZÜNDE YAPRAK DÖNER  •  7/24", 0.3, T(0.7, SB_Y + 0.27, SB_Z - 0.44), BLUE_D, 0.02)


def badge(b, cx, cy, cz, s=1.0):
    """Döner rozeti (yüzü +Y): mavi daire, kızarmış döner konisi, şiş ve bıçak."""
    b.cyl((cx, cy, cz), (cx, cy + 0.06 * s, cz), 0.55 * s, m=BLUE, seg=32)
    b.cyl((cx, cy + 0.06 * s, cz), (cx, cy + 0.08 * s, cz), 0.47 * s, m=SIGN_BG, seg=32)
    b.cyl((cx, cy + 0.1 * s, cz - 0.38 * s), (cx, cy + 0.1 * s, cz + 0.4 * s), 0.02 * s, m=STEEL, seg=6)
    b.cyl((cx, cy + 0.12 * s, cz - 0.26 * s), (cx, cy + 0.12 * s, cz + 0.28 * s), 0.2 * s, 0.12 * s, m=MEAT, seg=12)
    b.box((cx + 0.27 * s, cy + 0.2 * s, cz), (0.05 * s, 0.02 * s, 0.42 * s), STEEL,
          rot=Matrix.Rotation(0.4, 4, "Y"))


badge(props, x0 + 1.0, SB_Y + 0.25, SB_Z, 1.0)
# köşede çıkıntılı, iki yüzlü bıçak tabela (cadde boyunca görünür)
BX = x1 + 0.05
shop.box((BX + 0.5, 0.35, 3.0), (1.0, 0.06, 0.06), FRAME)
shop.box((BX + 1.05, 0.35, 3.0), (0.06, 0.95, 0.95), BLUE)
for sg in (-1, 1):
    shop.box((BX + 1.05 + sg * 0.035, 0.35, 3.0), (0.01, 0.85, 0.85), SIGN_BG)
    RZ = Matrix.Rotation(-sg * math.pi / 2, 4, "Z")
    text_mesh(props, "DÖNER", 0.26, T(BX + 1.05 + sg * 0.045, 0.35, 3.12) @ RZ, BLUE, 0.01)
    text_mesh(props, "AYRAN", 0.18, T(BX + 1.05 + sg * 0.045, 0.35, 2.84) @ RZ, ORANGE_E, 0.01)

# tente: mavi-beyaz çizgili, eğik + saçak
AW_Y0, AW_Z0, AW_Y1, AW_Z1 = 0.05, 2.95, 1.35, 2.45
ang = math.atan2(AW_Z0 - AW_Z1, AW_Y1 - AW_Y0)
L = math.hypot(AW_Y1 - AW_Y0, AW_Z0 - AW_Z1)
nst = 14
aw_w = W - 1.2
for k in range(nst):
    xc = -aw_w / 2 + aw_w * (k + 0.5) / nst
    shop.box((xc, (AW_Y0 + AW_Y1) / 2, (AW_Z0 + AW_Z1) / 2), (aw_w / nst, L, 0.03), BLUE if k % 2 else WALL,
             rot=Matrix.Rotation(-ang, 4, "X"))
for k in range(nst):
    xc = -aw_w / 2 + aw_w * (k + 0.5) / nst
    shop.box((xc, AW_Y1 + 0.02, AW_Z1 - 0.12), (aw_w / nst * 0.8, 0.01, 0.2), BLUE if k % 2 else WALL)

# ---------- İçerisi: döner ocağı, davlumbaz, şiş ----------
GX, GY = -4.0, -7.45  # şiş ekseni
shop.box((GX, yb + 0.35, 1.25), (1.5, 0.3, 2.3), STEEL_D)  # ocak gövdesi
for k in range(5):  # kızıl ısıtıcı ızgaraları
    shop.box((GX, yb + 0.52, 0.6 + k * 0.38), (1.2, 0.04, 0.26), HEAT)
shop.box((GX, GY, 0.55), (1.0, 1.0, 0.1), STEEL)  # yağ tepsisi
shop.box((GX, GY, 0.25), (0.9, 0.9, 0.5), STEEL_D)
# davlumbaz (eğik paslanmaz)
shop.cyl((GX, yb + 0.9, 3.05), (GX, yb + 0.9, 3.5), 1.15, 0.6, m=STEEL, seg=4)
shop.cyl((GX, yb + 0.9, 3.5), (GX, yb + 0.9, H), 0.35, m=STEEL, seg=8)

spit = empty("Doner_Spit", (GX, GY, 0.6), parent=root)
sb = Builder()
sb.cyl((GX, GY, 0.6), (GX, GY, 2.5), 0.025, m=STEEL, seg=8)
# yaprak döner: alt geniş, üste incelen; katmanlı (yağ çizgili) ve bir yanı kesilmiş
layers = 14
for k in range(layers):
    z0 = 0.75 + k * 0.095
    r0 = 0.36 - 0.012 * k
    sb.cyl((GX, GY, z0), (GX, GY, z0 + 0.088), r0, r0 - 0.012, m=MEAT_C if k % 3 == 0 else MEAT, seg=16)
    sb.cyl((GX, GY, z0 + 0.088), (GX, GY, z0 + 0.095), r0 - 0.01, r0 - 0.014, m=FAT, seg=16)
sb.cyl((GX, GY, 2.08), (GX, GY, 2.2), 0.2, 0.08, m=MEAT_C, seg=12)  # tepe
sb.sphere((GX, GY, 2.26), 0.06, TOMATO)  # tepedeki domates
sb.sphere((GX, GY, 2.36), 0.045, PEPPER, sc=(0.6, 0.6, 1.8))  # sivri biber
sb.build("Doner_SpitMesh", parent=spit, weighted=False)

# ---------- Tezgâh, salata vitrini, lavaş, ayran makinesi ----------
CX0, CX1, CY0, CY1 = -5.6, -0.4, -5.2, -4.4
cw, cmx = CX1 - CX0, (CX0 + CX1) / 2
shop.box((cmx, (CY0 + CY1) / 2, 0.52), (cw, CY1 - CY0, 1.04), COUNTER)
shop.box((cmx, (CY0 + CY1) / 2, 1.07), (cw + 0.1, CY1 - CY0 + 0.1, 0.06), COUNTER_TOP)
for k in range(9):  # tezgâh önü çini
    shop.box((CX0 + cw * (k + 0.5) / 9, CY1 + 0.01, 0.55), (cw / 9 - 0.04, 0.02, 0.8), TILE_W if k % 2 else TILE_B)
# camlı salata vitrini
VX0, VX1 = -5.3, -2.0
shop.box(((VX0 + VX1) / 2, -4.8, 1.12), (VX1 - VX0, 0.6, 0.04), STEEL)
shop.box(((VX0 + VX1) / 2, -4.48, 1.42), (VX1 - VX0, 0.02, 0.6), GLASS,
         rot=Matrix.Rotation(-0.25, 4, "X"))
shop.box(((VX0 + VX1) / 2, -4.8, 1.73), (VX1 - VX0, 0.62, 0.02), GLASS)
for k, m in enumerate([TOMATO, ONION, PARSLEY, PICKLE, PEPPER, TOMATO]):
    tx = VX0 + (VX1 - VX0) * (k + 0.5) / 6
    props.box((tx, -4.8, 1.17), (0.48, 0.48, 0.06), STEEL)
    for i in range(6):
        for j in range(3):
            props.sphere((tx - 0.15 + i * 0.06, -4.95 + j * 0.15, 1.22), 0.035, m, seg=6, rings=4)
# lavaş yığını ve kesme tahtası
for k in range(9):
    props.cyl((-1.4, -4.8, 1.1 + k * 0.012), (-1.4, -4.8, 1.11 + k * 0.012), 0.27, m=LAVAS, seg=16)
props.box((-0.85, -4.85, 1.12), (0.45, 0.35, 0.04), WOOD)
# kasa ve ekran
props.box((-0.75, -4.6, 1.25), (0.35, 0.3, 0.22), STEEL_D)
props.box((-0.75, -4.45, 1.38), (0.28, 0.02, 0.16), BLUE_E)
# ayran makinesi (tezgâh arkası, köpüklü ayran), yanında bakır taslar
AM = (-1.4, -6.1)
shop.box((AM[0], AM[1], 1.2), (0.55, 0.45, 0.7), STEEL)
shop.cyl((AM[0], AM[1], 1.55), (AM[0], AM[1], 1.95), 0.2, m=AYRAN, seg=14)
shop.cyl((AM[0], AM[1], 1.95), (AM[0], AM[1], 2.0), 0.21, m=STEEL, seg=14)
shop.box((AM[0], AM[1] + 0.24, 1.05), (0.12, 0.08, 0.1), BLUE)
shop.box((AM[0] - 0.1, -6.1, 0.42), (1.6, 0.55, 0.84), COUNTER)  # tezgâh arkası dolap
shop.box((AM[0] - 0.1, -6.1, 0.86), (1.62, 0.57, 0.04), COUNTER_TOP)
for k in range(4):
    props.cyl((-2.0 + k * 0.14, -6.05, 0.88), (-2.0 + k * 0.14, -6.05, 0.98), 0.055, 0.065, m=COPPER, seg=10)
text_mesh(props, "AYRAN", 0.14, T(AM[0], AM[1] + 0.23, 1.45), BLUE, 0.01)

# ---------- Arka duvarda ışıklı menü panosu ----------
MBX, MBZ = 2.2, 3.0
shop.box((MBX, yb + 0.26, MBZ), (4.4, 0.08, 1.4), BLUE_D)
shop.box((MBX, yb + 0.31, MBZ), (4.2, 0.02, 1.25), BLUE)
text_mesh(props, "MENÜ", 0.3, T(MBX, yb + 0.33, MBZ + 0.45), WHITE_E, 0.01)
MENU = [("DÖNER DÜRÜM", "70 ₺"), ("İSKENDER", "140 ₺"), ("MAVİŞ MENÜ", "85 ₺"), ("AYRAN", "20 ₺")]
for i, (nm, pr) in enumerate(MENU):
    z = MBZ + 0.12 - i * 0.24
    text_mesh(props, nm, 0.2, T(MBX + 1.95, yb + 0.33, z), WHITE_E, 0.008, align="LEFT")  # içeriden bakana +X soldadır
    text_mesh(props, pr, 0.2, T(MBX - 1.95, yb + 0.33, z), ORANGE_E, 0.008, align="RIGHT")

# ---------- Sağ duvarda ayran dolabı ----------
FX0, FX1, FY0, FY1 = 4.85, 5.6, -6.2, -3.2
fmx, fmy = (FX0 + FX1) / 2, (FY0 + FY1) / 2
shop.box((fmx, fmy, 1.05), (FX1 - FX0, FY1 - FY0, 2.1), STEEL)
shop.box((FX0 - 0.01, fmy, 1.1), (0.02, FY1 - FY0 - 0.15, 1.85), GLASS)
shop.box((FX0 + 0.05, fmy, 2.0), (0.04, FY1 - FY0 - 0.1, 0.12), BLUE_E)
for lv in range(4):
    z = 0.35 + lv * 0.45
    props.box((fmx, fmy, z - 0.03), (0.6, FY1 - FY0 - 0.2, 0.02), STEEL_D)
    for k in range(10):
        yy = FY0 + 0.25 + k * 0.27
        props.cyl((fmx - 0.12, yy, z), (fmx - 0.12, yy, z + 0.16), 0.05, m=AYRAN, seg=8)
        props.cyl((fmx - 0.12, yy, z + 0.16), (fmx - 0.12, yy, z + 0.18), 0.052, m=BLUE if lv % 2 else RED, seg=8)

# ---------- Masalar, sandalyeler, asma lambalar ----------


def chair(b, x, y, a, m=PLASTIC):
    R = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, "Z")
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.cyl(R @ V((sx * 0.18, sy * 0.18, 0.1)), R @ V((sx * 0.19, sy * 0.19, 0.5)), 0.02, m=STEEL, seg=5)
    b.box(R @ V((0, 0, 0.51)), (0.42, 0.42, 0.04), m, rot=Matrix.Rotation(a, 4, "Z"))
    b.box(R @ V((0, -0.2, 0.78)), (0.4, 0.04, 0.5), m, rot=Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(-0.12, 4, "X"))


TABLES = [(1.0, -7.4), (3.4, -7.4)]
for tx, ty in TABLES:
    props.box((tx, ty, 0.76), (1.1, 0.7, 0.04), WOOD)
    props.cyl((tx, ty, 0.1), (tx, ty, 0.74), 0.04, m=STEEL, seg=8)
    props.cyl((tx, ty, 0.1), (tx, ty, 0.12), 0.25, m=STEEL, seg=12)
    chair(props, tx, ty + 0.62, math.pi, BLUE)
    chair(props, tx, ty - 0.62, 0.0, BLUE)
    # masada: peçetelik, tuzluk, ayran ve dürüm
    props.box((tx - 0.3, ty, 0.84), (0.14, 0.08, 0.12), STEEL)
    props.box((tx - 0.3, ty, 0.86), (0.1, 0.06, 0.08), NAPKIN)
    props.cyl((tx - 0.12, ty + 0.05, 0.78), (tx - 0.12, ty + 0.05, 0.86), 0.02, m=AYRAN, seg=6)
    props.cyl((tx - 0.06, ty + 0.05, 0.78), (tx - 0.06, ty + 0.05, 0.86), 0.02, m=RED, seg=6)
    props.cyl((tx + 0.2, ty + 0.15, 0.78), (tx + 0.2, ty + 0.15, 0.92), 0.045, m=AYRAN, seg=8)
    props.cyl((tx + 0.15, ty - 0.15, 0.82), (tx + 0.4, ty - 0.12, 0.82), 0.045, m=LAVAS, seg=8)
    # asma lamba
    props.cyl((tx, ty, H - 0.02), (tx, ty, 2.75), 0.008, m=FRAME, seg=4)
    props.cyl((tx, ty, 2.75), (tx, ty, 2.5), 0.06, 0.28, m=BLUE, seg=16, caps=False)
    props.sphere((tx, ty, 2.55), 0.08, CEIL)

# duvar süsü: nazar boncuğu ve çerçeveli Altay fotoğrafı
props.cyl((x1 - 0.22, -1.6, 2.4), (x1 - 0.25, -1.6, 2.4), 0.2, m=BLUE, seg=20)
props.cyl((x1 - 0.25, -1.6, 2.4), (x1 - 0.27, -1.6, 2.4), 0.14, m=WHITE_E, seg=20)
props.cyl((x1 - 0.27, -1.6, 2.4), (x1 - 0.29, -1.6, 2.4), 0.07, m=BLUE_E, seg=16)
props.box((x0 + 0.23, -2.2, 2.6), (0.03, 1.4, 0.9), WOOD)
props.box((x0 + 0.25, -2.2, 2.6), (0.02, 1.25, 0.75), BLUE_E)
text_mesh(props, "ALTAY", 0.2, T(x0 + 0.27, -2.2, 2.6) @ Matrix.Rotation(-math.pi / 2, 4, "Z"), WHITE_E, 0.005)

# ---------- Dışarısı: masa, A-pano ----------
for tx, ty in ((x1 + 2.6, -2.6),):
    props.cyl((tx, ty, 0), (tx, ty, 0.7), 0.04, m=PLASTIC, seg=6)
    props.cyl((tx, ty, 0.7), (tx, ty, 0.74), 0.45, m=PLASTIC, seg=16)
    for k in range(4):
        a = k * math.pi / 2
        chair(props, tx + 0.75 * math.sin(a), ty - 0.75 * math.cos(a), a, PLASTIC)
    props.cyl((tx + 0.1, ty, 0.74), (tx + 0.1, ty, 0.9), 0.045, m=AYRAN, seg=8)
# A-pano (kaldırım kenarında değil, cephenin dibinde: yayalar takılmasın)
AX, AY = x0 + 1.4, 0.55
for sg in (-1, 1):
    props.box((AX, AY + sg * 0.18, 0.55), (0.7, 0.03, 1.1), BLUE_D, rot=Matrix.Rotation(sg * 0.18, 4, "X"))
text_mesh(props, "DÜRÜM 70 ₺", 0.16, T(AX, AY + 0.3, 0.8) @ Matrix.Rotation(-0.18, 4, "X"), WHITE_E, 0.005)
text_mesh(props, "AYRAN 20 ₺", 0.16, T(AX, AY + 0.3, 0.55) @ Matrix.Rotation(-0.18, 4, "X"), ORANGE_E, 0.005)

shop.build("Doner_Shop", parent=root, weighted=False)
props.build("Doner_Props", parent=root, weighted=False)

# ---------- Maviş: dışarıdaki masada kıvrılmış mavi gözlü beyaz kedi ----------
CP = V((x1 + 2.6, -2.6, 0.74))
cat = empty("Mavis", CP, parent=root)
cb = Builder()
cb.sphere(CP + V((0, 0, 0.1)), 0.18, CAT_W, sc=(1.25, 0.9, 0.62))
cb.sphere(CP + V((0.17, 0.08, 0.15)), 0.1, CAT_W, seg=12, rings=8)
for sg in (-1, 1):
    cb.cyl(CP + V((0.17 + sg * 0.05, 0.07, 0.22)), CP + V((0.17 + sg * 0.07, 0.07, 0.3)), 0.035, 0.004, m=CAT_W, seg=5)
    cb.sphere(CP + V((0.17 + sg * 0.04, 0.17, 0.17)), 0.018, CAT_EYE, sc=(1.2, 0.6, 0.9), seg=8, rings=5)
cb.sphere(CP + V((0.17, 0.185, 0.13)), 0.012, CAT_P, seg=6, rings=4)
cb.build("Mavis_Body", parent=cat, weighted=False)
TP = CP + V((-0.2, 0, 0.08))
tn = empty("Mavis_Tail", TP, parent=cat)
tb = Builder()
tb.sweep(lib.smooth_path([TP, TP + V((-0.1, 0.12, -0.02)), TP + V((0.0, 0.25, -0.03)), TP + V((0.15, 0.27, -0.03))],
                         4), 0.028, CAT_W, seg=6)
tb.build("Mavis_TailMesh", parent=tn, weighted=False)

# ---------- Döner Ustası ----------
UX, UY = -2.6, -6.0
usta = empty("Usta", (UX, UY, 0.1), parent=root)
body = Builder()
P = V((UX, UY, 0.1))
for sg in (-1, 1):
    body.cyl(P + V((sg * 0.12, 0, 0.05)), P + V((sg * 0.13, 0, 0.88)), 0.085, 0.1, m=PANTS, seg=10)
    body.box(P + V((sg * 0.12, 0.06, 0.05)), (0.12, 0.26, 0.1), BLACK)
body.sphere(P + V((0, 0, 0.98)), 0.24, JACKET, sc=(1.05, 0.85, 0.65))
body.sphere(P + V((0, 0, 1.25)), 0.27, JACKET, sc=(1.0, 0.78, 1.15))
for sg in (-1, 1):
    body.sphere(P + V((sg * 0.25, -0.01, 1.43)), 0.1, JACKET)
    for k in range(3):  # aşçı ceketi çift sıra düğme
        body.sphere(P + V((sg * 0.07, 0.205, 1.2 + k * 0.1)), 0.015, BLUE, seg=6, rings=4)
# mavi önlük: göğüsten dize
body.box(P + V((0, 0.215, 0.95)), (0.38, 0.02, 0.75), APRON)
body.box(P + V((0, 0.2, 1.36)), (0.26, 0.02, 0.12), APRON)
body.cyl(P + V((0, 0, 1.4)), P + V((0, 0.01, 1.62)), 0.075, m=SKIN, seg=10)
body.build("Usta_Body", parent=usta, weighted=False)

HP = P + V((0, 0.01, 1.62))
headn = empty("Usta_Head", HP, parent=usta)
hb = Builder()
hb.sphere(HP + V((0, 0, 0.13)), 0.14, SKIN, sc=(0.95, 1.0, 1.15), seg=16, rings=10)
hb.sphere(HP + V((0, 0.13, 0.12)), 0.03, SKIN, sc=(0.9, 1.0, 1.2))  # burun
for sg in (-1, 1):
    hb.sphere(HP + V((sg * 0.05, 0.12, 0.17)), 0.017, EYE_D, seg=8, rings=5)
    hb.box(HP + V((sg * 0.05, 0.125, 0.205)), (0.06, 0.01, 0.012), HAIR)  # kaş
    hb.sphere(HP + V((sg * 0.14, 0.0, 0.13)), 0.03, SKIN, sc=(0.5, 1, 1.2))  # kulak
hb.sphere(HP + V((0, 0.135, 0.075)), 0.05, HAIR, sc=(1.5, 0.45, 0.35))  # pala bıyık
hb.sphere(HP + V((0, -0.01, 0.17)), 0.145, HAIR, sc=(1.0, 1.0, 0.5))  # saç
# aşçı şapkası
hb.cyl(HP + V((0, 0, 0.24)), HP + V((0, 0, 0.32)), 0.15, m=JACKET, seg=16)
hb.sphere(HP + V((0, 0, 0.4)), 0.17, JACKET, sc=(1.0, 1.0, 0.65), seg=16, rings=8)
hb.box(HP + V((0, 0.13, 0.28)), (0.18, 0.02, 0.04), BLUE)
hb.build("Usta_HeadMesh", parent=headn, weighted=False)

for sg, nm in ((1, "Usta_ArmR"), (-1, "Usta_ArmL")):
    SP = P + V((sg * 0.3, 0, 1.42))
    an = empty(nm, SP, parent=usta)
    ab = Builder()
    EL = SP + V((sg * 0.06, 0.08, -0.28))
    HD = EL + V((-sg * 0.04, 0.3, -0.06))
    ab.cyl(SP, EL, 0.065, 0.055, m=JACKET, seg=8)
    ab.sphere(EL, 0.055, JACKET)
    ab.cyl(EL, HD, 0.05, 0.045, m=SKIN, seg=8)
    ab.sphere(HD + V((0, 0.03, 0)), 0.05, SKIN, sc=(1.0, 1.2, 0.8))
    if sg > 0:  # uzun döner bıçağı
        ab.cyl(HD + V((0, 0.04, -0.02)), HD + V((0, 0.04, 0.1)), 0.018, m=BLACK, seg=6)
        ab.box(HD + V((0, 0.04, 0.33)), (0.012, 0.05, 0.42), STEEL)
    else:  # maşa
        ab.box(HD + V((0, 0.12, 0.0)), (0.02, 0.22, 0.015), STEEL)
    ab.build(nm + "Mesh", parent=an, weighted=False)

lib.export_glb(root, os.path.join(lib.ASSETS, "doner.glb"), draco=True)
print("DONER", sum(len(o.data.polygons) for o in lib.descendants(root) if o.type == "MESH"), "yüz")

if "--preview" in sys.argv:
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    view = sys.argv[sys.argv.index("--preview") + 1] if len(sys.argv) > sys.argv.index("--preview") + 1 else "out"
    eye, at, lens = ((4.8, -0.8, 2.3), (-3.0, -7.0, 1.2), 16) if view == "in" else ((9.5, 13.0, 3.2), (0, -3, 1.8), 26)
    cam.location = eye
    cam.rotation_euler = (V(at) - V(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.color = (0.35, 0.4, 0.5)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(200))
    sc.collection.objects.link(sun)
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.filepath = os.path.join(lib.ROOT, "renders", f"doner_{view}.png")
    os.makedirs(os.path.dirname(sc.render.filepath), exist_ok=True)
    bpy.ops.render.render(write_still=True)
