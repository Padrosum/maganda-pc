"""Miting Alanı -> assets/rally.glb (ve web/assets/rally.glb)

Şehrin kuzeybatı parkında (Park 0, RALLY_C = (-270, 245)) barışçıl, neşeli
Başkan Adrian Padros & Motoriçe miting alanı: taş meydan, yükseltilmiş sahne,
çelik truss + dev 3B kabartma pankart ("HER ŞEY MOTORİÇE İÇİN / BAŞKAN ADRIAN
PADROS"), hoparlör kuleleri, konuşma kürsüsü, flama direkleri ve kürsüde
hareketli Başkan Adrian Padros figürü.

Kök Rally_Root: orijin meydan merkezinde zeminde (oyunda CURB+0.06 üstüne konur).
Sahne +Y tarafında kurulur, -Y (Three.js +Z, şehir yönü) yönüne bakar.
Canlı düğümler: Adrian, Adrian_Head, Adrian_Shoulder_L, Adrian_Shoulder_R.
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
STONE = mat("Rally_Stone", (0.34, 0.33, 0.32), rough=0.88)
STAGE_WOOD = mat("Rally_Wood", (0.26, 0.16, 0.09), rough=0.72)
STEEL = mat("Rally_Steel", (0.11, 0.12, 0.14), metal=0.82, rough=0.40)
CABINET = mat("Rally_Speaker", (0.04, 0.04, 0.05), rough=0.55)
CONE = mat("Rally_Cone", (0.14, 0.14, 0.16), metal=0.35, rough=0.45)
BANNER_BG = mat("Rally_Banner", (0.12, 0.018, 0.04), rough=0.55, emit=(0.18, 0.025, 0.05), strength=0.55)
GOLD = mat("Rally_Gold", (0.95, 0.68, 0.14), metal=0.85, rough=0.28)
GOLD_E = mat("Rally_Gold_Glow", (1.0, 0.78, 0.24), emit=(1.0, 0.72, 0.18), strength=2.4)
WHITE_E = mat("Rally_White_Glow", (1.0, 0.96, 0.90), emit=(1.0, 0.94, 0.86), strength=2.1)
NEON_CYAN = mat("Rally_Neon_Cyan", (0.1, 0.85, 1.0), emit=(0.1, 0.85, 1.0), strength=2.6)
NEON_PINK = mat("Rally_Neon_Pink", (1.0, 0.14, 0.52), emit=(1.0, 0.14, 0.52), strength=2.6)
RED_CLOTH = mat("Rally_Red", (0.82, 0.05, 0.06), rough=0.65)
WHITE_CLOTH = mat("Rally_White", (0.94, 0.93, 0.90), rough=0.65)
SPOT = mat("Rally_Spot", (1.0, 0.95, 0.82), emit=(1.0, 0.92, 0.72), strength=4.5)

# Adrian malzemeleri (cutscene_intro.py ile uyumlu)
SUIT = mat("Adrian_Suit", (0.03, 0.04, 0.09), rough=0.6)
SHIRT = mat("Adrian_Shirt", (0.9, 0.9, 0.9), rough=0.6)
TIE = mat("Adrian_Tie", (0.6, 0.02, 0.03), rough=0.5)
SKIN = mat("Adrian_Skin", (0.75, 0.5, 0.36), rough=0.6)
HAIR = mat("Adrian_Hair", (0.02, 0.015, 0.012), rough=0.7)
SHADES = mat("Adrian_Shades", (0.01, 0.01, 0.012), metal=0.6, rough=0.1)
SHOE = mat("Adrian_Shoe", (0.015, 0.012, 0.01), metal=0.2, rough=0.3)
SASH = mat("Mayor_Sash", (0.9, 0.04, 0.05), rough=0.5)


def text_mesh(b, text, size, M, m, extrude=0.04):
    """3B kabartma metin: yerel +X boyunca, ön yüz -Y yönüne bakar."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = text
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = extrude
    cu.resolution_u = 4
    if os.path.exists(FONT):
        cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    ob = bpy.data.objects.new("txt_tmp", cu)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    b._add_bm(bm, m, smooth=False, M=M)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)


root = empty("Rally_Root", (0, 0, 0), size=0.8)

# 1. Meydan zemin plakası ve sahne platformu
plaza = Builder()
plaza.rbox((0, -2.5, 0.02), (24.0, 22.0, 0.04), STONE, bevel=0.02)
# Ön güvenli sınır şeridi
plaza.box((0, -13.3, 0.045), (23.6, 0.24, 0.015), GOLD)
# Sahne platformu (y = 2.6 .. 7.0, z = 0 .. 1.05)
STAGE_Y = 4.8
STAGE_Z = 1.05
plaza.rbox((0, STAGE_Y, STAGE_Z * 0.5), (10.2, 4.4, STAGE_Z), STEEL, bevel=0.04)
plaza.rbox((0, STAGE_Y, STAGE_Z + 0.03), (10.0, 4.2, 0.06), STAGE_WOOD, bevel=0.02)
# Yan basamaklar
for sx in (-1, 1):
    for step in range(4):
        z_s = (step + 0.5) * (STAGE_Z / 4.0)
        plaza.box((sx * (5.3 + (3 - step) * 0.35), STAGE_Y + 0.8, z_s * 0.5), (0.38, 1.4, z_s), STEEL)
# Sahne ön yüz süs şeridi
plaza.box((0, 2.58, STAGE_Z - 0.12), (9.8, 0.04, 0.12), NEON_CYAN)
plaza.box((0, 2.58, 0.25), (9.8, 0.04, 0.08), NEON_PINK)

# 2. Çelik truss kuleleri ve üst kiriş
BACK_Y = 6.75
TOP_Z = 5.45
for sx in (-1, 1):
    plaza.cyl((sx * 4.7, BACK_Y, STAGE_Z), (sx * 4.7, BACK_Y, TOP_Z), 0.12, m=STEEL, seg=10)
    plaza.cyl((sx * 4.7, BACK_Y - 1.2, STAGE_Z), (sx * 4.7, BACK_Y - 1.2, TOP_Z), 0.08, m=STEEL, seg=8)
    plaza.box((sx * 4.7, BACK_Y - 0.6, (STAGE_Z + TOP_Z) * 0.5), (0.14, 1.2, 0.14), STEEL)
plaza.box((0, BACK_Y - 0.3, TOP_Z), (9.8, 0.9, 0.26), STEEL)
# Üst spotlar
for i in range(4):
    lx = -3.0 + i * 2.0
    plaza.rbox((lx, BACK_Y - 0.85, TOP_Z - 0.2), (0.36, 0.32, 0.24), STEEL, bevel=0.03)
    plaza.box((lx, BACK_Y - 1.02, TOP_Z - 0.22), (0.28, 0.04, 0.16), SPOT)

# 3. Arka dev pankart panosu + 3B yazılar
PANEL_Z = 3.45
plaza.rbox((0, BACK_Y - 0.18, PANEL_Z), (7.6, 0.16, 2.55), BANNER_BG, bevel=0.04)
plaza.box((0, BACK_Y - 0.27, PANEL_Z + 1.24), (7.64, 0.04, 0.08), GOLD)
plaza.box((0, BACK_Y - 0.27, PANEL_Z - 1.24), (7.64, 0.04, 0.08), GOLD)

# Yazı: font düzlemi XY'de (+Z bakar). X etrafında +90° döndürünce -Y'ye (meydana) bakar.
M_TXT1 = Matrix.Translation((0, BACK_Y - 0.28, PANEL_Z + 0.45)) @ Matrix.Rotation(math.radians(90), 4, "X")
text_mesh(plaza, "HER ŞEY MOTORİÇE İÇİN", 0.66, M_TXT1, WHITE_E, extrude=0.03)
M_TXT2 = Matrix.Translation((0, BACK_Y - 0.28, PANEL_Z - 0.42)) @ Matrix.Rotation(math.radians(90), 4, "X")
text_mesh(plaza, "BAŞKAN ADRIAN PADROS", 0.54, M_TXT2, GOLD_E, extrude=0.03)

# 4. İki yanda dev hoparlör kuleleri
for sx in (-1, 1):
    kx = sx * 4.25
    ky = 3.6
    plaza.rbox((kx, ky, STAGE_Z + 0.65), (1.05, 0.95, 1.3), CABINET, bevel=0.04)
    plaza.rbox((kx, ky, STAGE_Z + 1.85), (0.92, 0.85, 1.05), CABINET, bevel=0.04)
    plaza.cyl((kx, ky - 0.46, STAGE_Z + 0.65), (kx, ky - 0.50, STAGE_Z + 0.65), 0.34, m=CONE, seg=14)
    plaza.cyl((kx, ky - 0.41, STAGE_Z + 1.85), (kx, ky - 0.45, STAGE_Z + 1.85), 0.26, m=CONE, seg=14)
    plaza.box((kx, ky - 0.47, STAGE_Z + 1.3), (0.86, 0.03, 0.06), GOLD_E)

# 5. Konuşma kürsüsü (x=0, y=3.05) + mikrofonlar
POD_Y = 3.05
plaza.rbox((0, POD_Y, STAGE_Z + 0.58), (1.15, 0.65, 1.16), STAGE_WOOD, bevel=0.04)
plaza.rbox((0, POD_Y - 0.05, STAGE_Z + 1.18), (1.28, 0.76, 0.08), GOLD, bevel=0.02)
plaza.box((0, POD_Y - 0.34, STAGE_Z + 0.72), (0.95, 0.03, 0.42), BANNER_BG)
M_POD = Matrix.Translation((0, POD_Y - 0.37, STAGE_Z + 0.72)) @ Matrix.Rotation(math.radians(90), 4, "X")
text_mesh(plaza, "PADROS", 0.26, M_POD, GOLD_E, extrude=0.02)
for sx in (-0.18, 0.18):
    plaza.cyl((sx, POD_Y - 0.15, STAGE_Z + 1.20), (sx * 0.6, POD_Y + 0.12, STAGE_Z + 1.46), 0.014, m=STEEL, seg=6)
    plaza.sphere((sx * 0.6, POD_Y + 0.12, STAGE_Z + 1.48), 0.035, CABINET, seg=8, rings=6)

# 6. Sahne önü kalabalık bariyeri + yan flama direkleri
for i in range(-4, 5):
    bx = i * 1.15
    plaza.cyl((bx, 1.55, 0.04), (bx, 1.55, 0.98), 0.04, m=STEEL, seg=8)
plaza.box((0, 1.55, 0.88), (9.6, 0.06, 0.12), RED_CLOTH)
plaza.box((0, 1.55, 0.52), (9.6, 0.04, 0.08), STEEL)

for sx in (-1, 1):
    for fy in (-2.0, -7.0):
        px = sx * 9.5
        plaza.cyl((px, fy, 0.04), (px, fy, 4.6), 0.055, m=STEEL, seg=8)
        plaza.box((px - sx * 0.55, fy, 3.9), (1.05, 0.04, 0.65), RED_CLOTH if fy < -4 else WHITE_CLOTH)
        plaza.box((px - sx * 0.55, fy, 3.9), (0.36, 0.05, 0.32), GOLD_E if fy < -4 else NEON_PINK)

plaza.build("Rally_Stage", pivot=Matrix.Identity(4), parent=root, weighted=False)

# 7. Kürsüde Başkan Adrian Padros (-Y yönüne yani meydana bakar -> Z etrafında 180° döndür)
# Gövde, baş ve kollar Adrian düğümünün YEREL koordinatlarında kurulur; attach() onları
# yerel dönüşümle bağlar. (Önceden parent_keep dünya konumunu koruduğu için Başkan kürsü
# yerine meydanın ortasında, yerde duruyordu.)
ADR_POS = (0.0, POD_Y + 0.62, STAGE_Z + 0.06)
adrian = empty("Adrian", ADR_POS, rot=Matrix.Rotation(math.pi, 4, "Z"), parent=root, size=0.3)


def attach(ob, parent, local=None):
    """ob'yi parent'a yerel matrisle bağla (dünya konumunu korumadan)."""
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = local if local is not None else Matrix.Identity(4)
    return ob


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
attach(bb.build("Adrian_Body", weighted=False), adrian)

HP = V((0, 0, 1.62))
head = attach(empty("Adrian_Head", size=0.1), adrian, Matrix.Translation(HP))
hm = Builder()
hm.sphere(HP + V((0, 0.0, 0.14)), 0.15, SKIN, seg=16, rings=10, sc=(1, 1.05, 1.15))
hm.sphere(HP + V((0, -0.02, 0.2)), 0.155, HAIR, seg=16, rings=8, sc=(1.02, 1.0, 0.7))
hm.rbox(HP + V((0, 0.14, 0.17)), (0.25, 0.03, 0.06), SHADES, bevel=0.015)
hm.rbox(HP + V((0, 0.15, 0.06)), (0.1, 0.02, 0.02), HAIR, bevel=0.005)
attach(hm.build("Adrian_HeadMesh", pivot=Matrix.Translation(HP), weighted=False), head)

for sx, s in ((-1, "L"), (1, "R")):
    SH = V((sx * 0.28, 0, 1.46))
    EL = SH + V((0, 0.16, -0.26))
    sh = attach(empty(f"Adrian_Shoulder_{s}", size=0.08), adrian, Matrix.Translation(SH))
    ab = Builder()
    ab.cyl(SH, EL, 0.07, 0.06, m=SUIT, seg=10)
    ab.cyl(EL, EL + V((0, 0.24, 0.10)), 0.058, 0.05, m=SUIT, seg=10)
    ab.sphere(EL + V((0, 0.28, 0.12)), 0.055, SKIN, seg=10, rings=6)
    attach(ab.build(f"Adrian_Arm_{s}", pivot=Matrix.Translation(SH), weighted=False), sh)

out = os.path.join(lib.ASSETS, "rally.glb")
lib.export_glb(root, out, animations=False, draco=True)
web_out = os.path.join(lib.ROOT, "web", "assets", "rally.glb")
os.makedirs(os.path.dirname(web_out), exist_ok=True)
import shutil
shutil.copy2(out, web_out)
print("OK:", out)
