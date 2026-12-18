"""Mahalle dükkânları için ortak kit (Kırmızı Hamburger, Urfa Çiğköfte).

Yerleşim Maviş Döner ile aynıdır, böylece blender/city.py çarpışma kutuları
(DONER_WALLS) her dükkâna uyar: 12x9 m gövde, kapı x=3.2 (1.9 m), tezgâh sol
arkada (x -5.6..-0.4, y -5.2..-4.4), sağ duvarda dolap (x 4.85..5.6,
y -6.2..-3.2), iki masa (1.0, -7.4) ve (3.4, -7.4), dışarıda yan masa.

Kök <Ad>_Root: orijin cephe ortasında yerde, +Y cephenin baktığı yön.
Canlı düğümler: Usta, Usta_Head, Usta_ArmR, Usta_ArmL (isteğe bağlı Doner_Spit).
"""

import math
import os

import bmesh
import bpy
from mathutils import Matrix

import lib
from lib import V, Builder, empty, mat

FONT = os.path.join(lib.ROOT, "web", "fonts", "BarlowCondensed-SemiBold.ttf")
W, D, H = 12.0, 9.0, 4.2
DOOR_X, DOOR_W = 3.2, 1.9
x0, x1, yb = -W / 2, W / 2, -D
UX, UY = -2.6, -6.0  # Usta'nın yeri (tezgâh arkası)
TABLES = [(1.0, -7.4), (3.4, -7.4)]


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def text_mesh(b, body, size, M, m, extrude=0.02, align="CENTER"):
    """Barlow Condensed yazısı -> ağ. Yüzü +Y; içeriden bakana +X soldadır."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.resolution_u = 3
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


class Theme:
    """pre: malzeme adı öneki; main/dark/glow/accent: renkler (0..1)."""

    def __init__(self, pre, main, dark, glow, accent, tile_a, tile_b):
        self.pre = pre
        self.MAIN = mat(f"{pre}_Main", main, rough=0.45, coat=0.4)
        self.DARK = mat(f"{pre}_Dark", dark, rough=0.5)
        self.GLOW = mat(f"{pre}_Glow", glow, emit=glow, strength=4.0)
        self.ACCENT = mat(f"{pre}_Accent", accent, emit=accent, strength=4.5)
        self.WHITE_E = mat(f"{pre}_White_Glow", (1, 1, 1), emit=(1, 0.98, 0.95), strength=3.0)
        self.SIGN = mat(f"{pre}_Sign", (0.95, 0.94, 0.92), rough=0.35, emit=(1, 0.97, 0.92), strength=0.5)
        self.WALL = mat(f"{pre}_Wall", (0.93, 0.92, 0.88), rough=0.85)
        self.WALL_IN = mat(f"{pre}_Interior", (0.95, 0.93, 0.86), rough=0.8, emit=(1.0, 0.94, 0.8), strength=0.35)
        self.TILE_A = mat(f"{pre}_Tile_A", tile_a, rough=0.2, emit=tile_a, strength=0.06)
        self.TILE_B = mat(f"{pre}_Tile_B", tile_b, rough=0.2, emit=(1.0, 0.97, 0.9), strength=0.08)
        self.FRAME = mat(f"{pre}_Frame", (0.05, 0.05, 0.06), metal=0.6, rough=0.4)
        self.GLASS = mat(f"{pre}_Glass", (0.25, 0.3, 0.34), rough=0.05, alpha=0.22)
        self.CEIL = mat(f"{pre}_Ceiling_Light", (1, 0.97, 0.9), emit=(1, 0.95, 0.85), strength=5)
        self.STEEL = mat(f"{pre}_Steel", (0.75, 0.76, 0.78), metal=0.9, rough=0.25)
        self.STEEL_D = mat(f"{pre}_Steel_Dark", (0.3, 0.31, 0.33), metal=0.85, rough=0.35)
        self.WOOD = mat(f"{pre}_Wood", (0.45, 0.28, 0.15), rough=0.6)
        self.TOP = mat(f"{pre}_Counter_Top", (0.85, 0.84, 0.8), rough=0.2)
        self.PLASTIC = mat(f"{pre}_Plastic", (0.95, 0.95, 0.93), rough=0.5)
        self.NAPKIN = mat(f"{pre}_Napkin", (0.98, 0.98, 0.98), rough=0.9)
        self.BLACK = mat(f"{pre}_Black", (0.01, 0.01, 0.012), rough=0.6)


def shell(root, th, name, sub, window_big, window_small):
    """Gövde, iç yüzler, dama zemin, çini kuşak, cephe, tabela, tente. (shop, props) döner."""
    shop, props = Builder(), Builder()
    N_T = 0.75
    for i in range(int(W / N_T)):
        for j in range(int(D / N_T)):
            shop.box((x0 + N_T * (i + 0.5), -N_T * (j + 0.5), 0.05), (N_T, N_T, 0.1), th.TILE_A if (i + j) % 2 else th.TILE_B)
    shop.box((0, yb + 0.1, H / 2), (W, 0.2, H), th.WALL)
    for sg in (-1, 1):
        shop.box((sg * (W / 2 - 0.1), -D / 2, H / 2), (0.2, D, H), th.WALL)
    shop.box((0, -D / 2, H + 0.12), (W + 0.3, D + 0.3, 0.24), th.WALL)
    for sg in (-1, 1):
        shop.box((sg * (W / 2 + 0.05), -D / 2, H + 0.45), (0.2, D + 0.3, 0.5), th.MAIN)
    shop.box((0, yb - 0.05, H + 0.45), (W + 0.3, 0.2, 0.5), th.MAIN)
    shop.box((0, yb + 0.21, H / 2 + 0.6), (W - 0.4, 0.02, H - 1.3), th.WALL_IN)
    for sg in (-1, 1):
        shop.box((sg * (W / 2 - 0.21), -D / 2, H / 2 + 0.6), (0.02, D - 0.4, H - 1.3), th.WALL_IN)
    shop.box((0, -D / 2, H - 0.01), (W - 0.4, D - 0.4, 0.02), th.WALL_IN)
    CH = 0.3
    for row in range(4):
        z = 0.1 + CH * (row + 0.5)
        for k in range(int((W - 0.4) / CH)):
            shop.box((x0 + 0.2 + CH * (k + 0.5), yb + 0.225, z), (CH - 0.02, 0.02, CH - 0.02),
                     th.TILE_A if (k + row) % 2 else th.TILE_B)
        for sg in (-1, 1):
            for k in range(int((D - 0.4) / CH)):
                ya = yb + 0.2 + CH * (k + 0.5)
                if ya > -0.4:
                    continue
                shop.box((sg * (W / 2 - 0.225), ya, z), (0.02, CH - 0.02, CH - 0.02),
                         th.TILE_A if (k + row) % 2 else th.TILE_B)
    shop.box((0, yb + 0.235, 0.1 + 4 * CH + 0.04), (W - 0.4, 0.03, 0.06), th.MAIN)
    for sg in (-1, 1):
        shop.box((sg * (W / 2 - 0.235), -D / 2, 0.1 + 4 * CH + 0.04), (0.03, D - 0.4, 0.06), th.MAIN)
    for k in range(3):
        shop.box((-3 + k * 3, -2.0, H - 0.04), (1.2, 0.5, 0.04), th.CEIL)

    # cephe
    for xc in (x0 + 0.25, x1 - 0.25):
        shop.box((xc, -0.1, H / 2), (0.5, 0.3, H), th.MAIN)
    shop.box((0, -0.1, 3.05), (W, 0.3, 0.5), th.MAIN)
    for a, c in [(x0 + 0.5, DOOR_X - DOOR_W / 2), (DOOR_X + DOOR_W / 2, x1 - 0.5)]:
        w_, mx = c - a, (a + c) / 2
        shop.box((mx, -0.1, 0.35), (w_, 0.3, 0.5), th.DARK)
        shop.box((mx, -0.12, 1.7), (w_, 0.03, 2.2), th.GLASS)
        shop.box((mx, -0.1, 0.62), (w_, 0.12, 0.06), th.FRAME)
        shop.box((mx, -0.1, 2.78), (w_, 0.12, 0.06), th.FRAME)
        n = max(1, round(w_ / 2.2))
        for k in range(n + 1):
            shop.box((a + w_ * k / n, -0.1, 1.7), (0.06, 0.12, 2.2), th.FRAME)
    dx0, dx1 = DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2
    for xc in (dx0, dx1):
        shop.box((xc, -0.1, 1.4), (0.07, 0.12, 2.8), th.FRAME)
    shop.box((DOOR_X, -0.1, 2.78), (DOOR_W, 0.12, 0.08), th.FRAME)
    shop.box((dx1 + DOOR_W / 2 - 0.1, -0.24, 1.4), (DOOR_W - 0.1, 0.03, 2.7), th.GLASS)
    shop.box((dx1 + 0.2, -0.29, 1.1), (0.03, 0.06, 0.5), th.STEEL)
    shop.box((DOOR_X, -0.6, 0.11), (DOOR_W - 0.2, 0.8, 0.02), th.DARK)
    text_mesh(props, window_big, 0.4, T(-2.6, -0.07, 2.35), th.ACCENT, 0.01)
    text_mesh(props, window_small, 0.2, T(-2.6, -0.07, 1.95), th.WHITE_E, 0.008)

    # tabela
    SB_Y, SB_Z, SB_H = 0.25, 3.75, 1.3
    shop.box((0, SB_Y, SB_Z), (W + 0.4, 0.5, SB_H), th.SIGN)
    for dz in (-SB_H / 2, SB_H / 2):
        shop.box((0, SB_Y + 0.26, SB_Z + dz), (W + 0.4, 0.05, 0.08), th.GLOW)
    for sg in (-1, 1):
        shop.box((sg * (W / 2 + 0.2), SB_Y + 0.26, SB_Z), (0.08, 0.05, SB_H), th.GLOW)
    text_mesh(props, name, 0.95, T(0.7, SB_Y + 0.27, SB_Z + 0.12), th.MAIN, 0.05)
    text_mesh(props, sub, 0.3, T(0.7, SB_Y + 0.27, SB_Z - 0.44), th.DARK, 0.02)

    # tente
    AW_Y0, AW_Z0, AW_Y1, AW_Z1 = 0.05, 2.95, 1.35, 2.45
    ang = math.atan2(AW_Z0 - AW_Z1, AW_Y1 - AW_Y0)
    L = math.hypot(AW_Y1 - AW_Y0, AW_Z0 - AW_Z1)
    nst, aw_w = 14, W - 1.2
    for k in range(nst):
        xc = -aw_w / 2 + aw_w * (k + 0.5) / nst
        shop.box((xc, (AW_Y0 + AW_Y1) / 2, (AW_Z0 + AW_Z1) / 2), (aw_w / nst, L, 0.03), th.MAIN if k % 2 else th.WALL,
                 rot=Matrix.Rotation(-ang, 4, "X"))
        shop.box((xc, AW_Y1 + 0.02, AW_Z1 - 0.12), (aw_w / nst * 0.8, 0.01, 0.2), th.MAIN if k % 2 else th.WALL)
    return shop, props


def blade_sign(shop, props, th, top, bottom):
    """Köşede cadde boyunca görünen iki yüzlü bıçak tabela."""
    BX = x1 + 0.05
    shop.box((BX + 0.5, 0.35, 3.0), (1.0, 0.06, 0.06), th.FRAME)
    shop.box((BX + 1.05, 0.35, 3.0), (0.06, 0.95, 0.95), th.MAIN)
    for sg in (-1, 1):
        shop.box((BX + 1.05 + sg * 0.035, 0.35, 3.0), (0.01, 0.85, 0.85), th.SIGN)
        RZ = Matrix.Rotation(-sg * math.pi / 2, 4, "Z")
        text_mesh(props, top, 0.22, T(BX + 1.05 + sg * 0.045, 0.35, 3.12) @ RZ, th.MAIN, 0.01)
        text_mesh(props, bottom, 0.16, T(BX + 1.05 + sg * 0.045, 0.35, 2.84) @ RZ, th.ACCENT, 0.01)


def counter_body(shop, th, front_mat):
    """Tezgâh (sol arka): gövde, üst tabla, ön çini."""
    CX0, CX1, CY0, CY1 = -5.6, -0.4, -5.2, -4.4
    cw, cmx = CX1 - CX0, (CX0 + CX1) / 2
    shop.box((cmx, (CY0 + CY1) / 2, 0.52), (cw, CY1 - CY0, 1.04), front_mat)
    shop.box((cmx, (CY0 + CY1) / 2, 1.07), (cw + 0.1, CY1 - CY0 + 0.1, 0.06), th.TOP)
    for k in range(9):
        shop.box((CX0 + cw * (k + 0.5) / 9, CY1 + 0.01, 0.55), (cw / 9 - 0.04, 0.02, 0.8), th.TILE_B if k % 2 else th.TILE_A)
    # tezgâh arkası dolap
    shop.box((-1.5, -6.1, 0.42), (1.6, 0.55, 0.84), front_mat)
    shop.box((-1.5, -6.1, 0.86), (1.62, 0.57, 0.04), th.TOP)


def menu_board(shop, props, th, items):
    MBX, MBZ = 2.2, 3.0
    shop.box((MBX, yb + 0.26, MBZ), (4.4, 0.08, 1.4), th.DARK)
    shop.box((MBX, yb + 0.31, MBZ), (4.2, 0.02, 1.25), th.MAIN)
    text_mesh(props, "MENÜ", 0.3, T(MBX, yb + 0.33, MBZ + 0.45), th.WHITE_E, 0.01)
    for i, (nm, pr) in enumerate(items):
        z = MBZ + 0.12 - i * 0.24
        text_mesh(props, nm, 0.2, T(MBX + 1.95, yb + 0.33, z), th.WHITE_E, 0.008, align="LEFT")
        text_mesh(props, pr, 0.2, T(MBX - 1.95, yb + 0.33, z), th.ACCENT, 0.008, align="RIGHT")


def fridge(shop, props, th, bottle_mats, label):
    FX0, FX1, FY0, FY1 = 4.85, 5.6, -6.2, -3.2
    fmx, fmy = (FX0 + FX1) / 2, (FY0 + FY1) / 2
    shop.box((fmx, fmy, 1.05), (FX1 - FX0, FY1 - FY0, 2.1), th.STEEL)
    shop.box((FX0 - 0.01, fmy, 1.1), (0.02, FY1 - FY0 - 0.15, 1.85), th.GLASS)
    shop.box((FX0 + 0.05, fmy, 2.0), (0.04, FY1 - FY0 - 0.1, 0.12), th.GLOW)
    for lv in range(4):
        z = 0.35 + lv * 0.45
        props.box((fmx, fmy, z - 0.03), (0.6, FY1 - FY0 - 0.2, 0.02), th.STEEL_D)
        for k in range(10):
            yy = FY0 + 0.25 + k * 0.27
            m = bottle_mats[(lv + k) % len(bottle_mats)]
            props.cyl((fmx - 0.12, yy, z), (fmx - 0.12, yy, z + 0.2), 0.045, m=m, seg=8)
    del label


def chair(b, th, x, y, a, m):
    R = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, "Z")
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.cyl(R @ V((sx * 0.18, sy * 0.18, 0.1)), R @ V((sx * 0.19, sy * 0.19, 0.5)), 0.02, m=th.STEEL, seg=5)
    b.box(R @ V((0, 0, 0.51)), (0.42, 0.42, 0.04), m, rot=Matrix.Rotation(a, 4, "Z"))
    b.box(R @ V((0, -0.2, 0.78)), (0.4, 0.04, 0.5), m, rot=Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(-0.12, 4, "X"))


def tables(props, th, chair_mat, on_table):
    """İçeride iki masa + asma lamba, dışarıda bir masa. on_table(props, x, y, z) masa üstünü süsler."""
    for tx, ty in TABLES:
        props.box((tx, ty, 0.76), (1.1, 0.7, 0.04), th.WOOD)
        props.cyl((tx, ty, 0.1), (tx, ty, 0.74), 0.04, m=th.STEEL, seg=8)
        props.cyl((tx, ty, 0.1), (tx, ty, 0.12), 0.25, m=th.STEEL, seg=12)
        chair(props, th, tx, ty + 0.62, math.pi, chair_mat)
        chair(props, th, tx, ty - 0.62, 0.0, chair_mat)
        props.box((tx - 0.3, ty, 0.84), (0.14, 0.08, 0.12), th.STEEL)
        props.box((tx - 0.3, ty, 0.86), (0.1, 0.06, 0.08), th.NAPKIN)
        on_table(props, tx, ty, 0.78)
        props.cyl((tx, ty, H - 0.02), (tx, ty, 2.75), 0.008, m=th.FRAME, seg=4)
        props.cyl((tx, ty, 2.75), (tx, ty, 2.5), 0.06, 0.28, m=th.MAIN, seg=16, caps=False)
        props.sphere((tx, ty, 2.55), 0.08, th.CEIL)
    tx, ty = x1 + 2.6, -2.6
    props.cyl((tx, ty, 0), (tx, ty, 0.7), 0.04, m=th.PLASTIC, seg=6)
    props.cyl((tx, ty, 0.7), (tx, ty, 0.74), 0.45, m=th.PLASTIC, seg=16)
    for k in range(4):
        a = k * math.pi / 2
        chair(props, th, tx + 0.75 * math.sin(a), ty - 0.75 * math.cos(a), a, th.PLASTIC)
    on_table(props, tx, ty, 0.74)


def a_board(props, th, line1, line2):
    AX, AY = x0 + 1.4, 0.55
    for sg in (-1, 1):
        props.box((AX, AY + sg * 0.18, 0.55), (0.7, 0.03, 1.1), th.DARK, rot=Matrix.Rotation(sg * 0.18, 4, "X"))
    text_mesh(props, line1, 0.15, T(AX, AY + 0.3, 0.8) @ Matrix.Rotation(-0.18, 4, "X"), th.WHITE_E, 0.005)
    text_mesh(props, line2, 0.15, T(AX, AY + 0.3, 0.55) @ Matrix.Rotation(-0.18, 4, "X"), th.ACCENT, 0.005)


def vendor(root, th, *, skin, hair, shirt, apron, pants, hat=None, hat_mat=None, mustache=1.0,
           vest=None, scarf=None, tool="knife"):
    """Tezgâh arkasındaki esnaf. mustache: bıyık büyüklüğü (0 yok), hat: chef|cap|None,
    vest: yelek malzemesi, scarf: (m1, m2) iki renkli puşi, tool: knife|spatula|none."""
    usta = empty("Usta", (UX, UY, 0.1), parent=root)
    body = Builder()
    P = V((UX, UY, 0.1))
    for sg in (-1, 1):
        body.cyl(P + V((sg * 0.12, 0, 0.05)), P + V((sg * 0.13, 0, 0.88)), 0.085, 0.1, m=pants, seg=10)
        body.box(P + V((sg * 0.12, 0.06, 0.05)), (0.12, 0.26, 0.1), th.BLACK)
    body.sphere(P + V((0, 0, 0.98)), 0.24, shirt, sc=(1.05, 0.85, 0.65))
    body.sphere(P + V((0, 0, 1.25)), 0.27, shirt, sc=(1.0, 0.78, 1.15))
    for sg in (-1, 1):
        body.sphere(P + V((sg * 0.25, -0.01, 1.43)), 0.1, shirt)
    if vest is not None:  # açık önlü yelek: iki yan panel
        for sg in (-1, 1):
            body.box(P + V((sg * 0.16, 0.19, 1.18)), (0.14, 0.03, 0.5), vest)
        body.sphere(P + V((0, -0.03, 1.25)), 0.275, vest, sc=(1.0, 0.7, 1.1))
    if apron is not None:
        body.box(P + V((0, 0.215, 0.95)), (0.38, 0.02, 0.75), apron)
        body.box(P + V((0, 0.2, 1.36)), (0.26, 0.02, 0.12), apron)
    if scarf is not None:  # boynuna dolanmış kırmızı-beyaz damalı puşi, iki ucu göğüste
        n = 18
        for row in range(2):
            z = 1.47 + row * 0.055
            for k in range(n):
                a = k * 2 * math.pi / n
                body.box(P + V((0.2 * math.sin(a), 0.16 * math.cos(a), z)), (0.075, 0.075, 0.055), scarf[(k + row) % 2],
                         rot=Matrix.Rotation(-a, 4, "Z"))
        for sg, ln in ((-1, 6), (1, 4)):
            for j in range(ln):
                for i in range(2):
                    body.box(P + V((sg * 0.07 + (i - 0.5) * 0.045, 0.215, 1.42 - j * 0.045)), (0.045, 0.02, 0.045),
                             scarf[(i + j) % 2])
    body.cyl(P + V((0, 0, 1.4)), P + V((0, 0.01, 1.62)), 0.075, m=skin, seg=10)
    body.build("Usta_Body", parent=usta, weighted=False)

    HP = P + V((0, 0.01, 1.62))
    headn = empty("Usta_Head", HP, parent=usta)
    hb = Builder()
    hb.sphere(HP + V((0, 0, 0.13)), 0.14, skin, sc=(0.95, 1.0, 1.15), seg=16, rings=10)
    hb.sphere(HP + V((0, 0.13, 0.12)), 0.032, skin, sc=(0.9, 1.0, 1.2))
    for sg in (-1, 1):
        hb.sphere(HP + V((sg * 0.05, 0.12, 0.17)), 0.017, th.BLACK, seg=8, rings=5)
        hb.box(HP + V((sg * 0.05, 0.125, 0.205)), (0.065, 0.012, 0.014), hair)
        hb.sphere(HP + V((sg * 0.14, 0.0, 0.13)), 0.03, skin, sc=(0.5, 1, 1.2))
    if mustache > 0:  # pala bıyık: ortası kalın, uçları aşağı kıvrık
        s = mustache
        hb.sphere(HP + V((0, 0.138, 0.078)), 0.05 * s, hair, sc=(1.5, 0.5, 0.42))
        for sg in (-1, 1):
            hb.cyl(HP + V((sg * 0.06 * s, 0.13, 0.075)), HP + V((sg * 0.09 * s, 0.12, 0.03)), 0.018 * s, 0.006, m=hair, seg=6)
    hb.sphere(HP + V((0, -0.015, 0.19)), 0.148, hair, sc=(1.0, 1.02, 0.62))
    if hat == "chef":
        hb.cyl(HP + V((0, 0, 0.24)), HP + V((0, 0, 0.32)), 0.15, m=hat_mat, seg=16)
        hb.sphere(HP + V((0, 0, 0.4)), 0.17, hat_mat, sc=(1.0, 1.0, 0.65), seg=16, rings=8)
    elif hat == "cap":
        hb.sphere(HP + V((0, -0.01, 0.24)), 0.15, hat_mat, sc=(1.02, 1.05, 0.45), seg=16, rings=8)
        hb.box(HP + V((0, 0.16, 0.22)), (0.2, 0.14, 0.02), hat_mat, rot=Matrix.Rotation(-0.15, 4, "X"))
    hb.build("Usta_HeadMesh", parent=headn, weighted=False)

    for sg, nm in ((1, "Usta_ArmR"), (-1, "Usta_ArmL")):
        SP = P + V((sg * 0.3, 0, 1.42))
        an = empty(nm, SP, parent=usta)
        ab = Builder()
        EL = SP + V((sg * 0.06, 0.08, -0.28))
        HD = EL + V((-sg * 0.04, 0.3, -0.06))
        ab.cyl(SP, EL, 0.065, 0.055, m=shirt, seg=8)
        ab.sphere(EL, 0.055, skin if vest is not None else shirt)
        ab.cyl(EL, HD, 0.05, 0.045, m=skin, seg=8)
        ab.sphere(HD + V((0, 0.03, 0)), 0.05, skin, sc=(1.0, 1.2, 0.8))
        if sg > 0 and tool == "knife":
            ab.cyl(HD + V((0, 0.04, -0.02)), HD + V((0, 0.04, 0.1)), 0.018, m=th.BLACK, seg=6)
            ab.box(HD + V((0, 0.04, 0.3)), (0.012, 0.05, 0.36), th.STEEL)
        elif sg > 0 and tool == "spatula":
            ab.cyl(HD + V((0, 0.04, -0.02)), HD + V((0, 0.16, 0.0)), 0.015, m=th.BLACK, seg=6)
            ab.box(HD + V((0, 0.26, 0.0)), (0.12, 0.14, 0.01), th.STEEL)
        ab.build(nm + "Mesh", parent=an, weighted=False)
    return usta


def finish(root, shop, props, name):
    shop.build(f"{name}_Shop", parent=root, weighted=False)
    props.build(f"{name}_Props", parent=root, weighted=False)


def preview(root, path_base, view):
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    eye, at, lens = {"in": ((4.8, -0.8, 2.3), (-3.0, -7.0, 1.2), 16),
                     "usta": ((-2.3, -3.6, 1.95), (-2.6, -6.0, 1.7), 30),
                     "out": ((9.5, 13.0, 3.2), (0, -3, 1.8), 26)}[view]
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
    sc.render.filepath = f"{path_base}_{view}.png"
    os.makedirs(os.path.dirname(sc.render.filepath), exist_ok=True)
    bpy.ops.render.render(write_still=True)
