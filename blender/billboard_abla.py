"""Özel reklam panosu -> assets/billboard_abla.glb

Alihan'ın isteği: Blender'da modellenmiş büyük, çift yüzlü ışıklı bulvar
reklam panosu. Üzerinde 3B kabartma harflerle "ABLASI DA ADRIAN'I / ÇOK SEVİYOR"
yazar; çelik kafes direkler, bakım iskelesi, altın çerçeve, 3B kalp amblemi
ve üstten aydınlatma projektörleriyle.

Kök Billboard_Abla: orijin taban ortasında yerde, +Y ön yüz (three'de -Z).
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
CONCRETE = mat("AB_Concrete", (0.28, 0.27, 0.26), rough=0.92)
STEEL = mat("AB_Steel", (0.10, 0.11, 0.13), metal=0.82, rough=0.42)
STEEL_L = mat("AB_Steel_Light", (0.36, 0.38, 0.40), metal=0.85, rough=0.35)
CABINET = mat("AB_Cabinet", (0.04, 0.04, 0.05), metal=0.6, rough=0.45)
PANEL_BG = mat("AB_Panel", (0.14, 0.018, 0.042), rough=0.55, emit=(0.18, 0.025, 0.055), strength=0.45)
PANEL_IN = mat("AB_Panel_Inner", (0.09, 0.012, 0.032), rough=0.6, emit=(0.12, 0.018, 0.042), strength=0.35)
GOLD = mat("AB_Gold", (0.94, 0.68, 0.16), metal=0.88, rough=0.28)
GOLD_E = mat("AB_Gold_Glow", (1.0, 0.78, 0.28), emit=(1.0, 0.74, 0.22), strength=2.6)
WHITE_E = mat("AB_White_Glow", (1.0, 0.96, 0.90), emit=(1.0, 0.94, 0.86), strength=2.3)
HEART_E = mat("AB_Heart", (0.88, 0.015, 0.04), coat=1.0, coat_rough=0.05, emit=(0.95, 0.02, 0.06), strength=1.5)
FLOOD = mat("AB_Flood", (1.0, 0.95, 0.82), emit=(1.0, 0.92, 0.74), strength=5.0)


def slab2d(b, pts, y0, thick, m, M=None):
    """pts: (u, v) çokgeni -> X, Z düzleminde +Y yönüne kalın levha."""
    t = bmesh.new()
    vs = [t.verts.new((u, y0, v)) for u, v in pts]
    f = t.faces.new(vs)
    f.normal_update()
    if f.normal.y < 0:
        f.normal_flip()
    ext = bmesh.ops.extrude_face_region(t, geom=[f])
    nv = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(t, verts=nv, vec=(0, thick, 0))
    bmesh.ops.triangulate(t, faces=list(t.faces))
    bmesh.ops.recalc_face_normals(t, faces=list(t.faces))
    b._add_bm(t, m, smooth=False, M=M)


def heart_pts(scale=1.0, n=36):
    """Klasik kalp eğrisi (parametrik), (u, v) noktaları."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * (math.sin(t) ** 3)
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 17.0 * scale, (y + 2.2) / 17.0 * scale))
    return pts


def star_pts(r_out=0.22, r_in=0.09, n=5):
    pts = []
    for i in range(n * 2):
        a = math.pi / 2 + i * math.pi / n
        r = r_out if i % 2 == 0 else r_in
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def text_mesh(b, text, size, M, m, extrude=0.04):
    """3B Türkçe metin: BarlowCondensed-SemiBold."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = text
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.resolution_u = 3
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    t = bmesh.new()
    t.from_mesh(me)
    bmesh.ops.triangulate(t, faces=list(t.faces))
    # Yazı XY'de yüzü +Z -> X +90 ve Z +180 ile yüzü +Y
    R = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    b._add_bm(t, m, smooth=False, M=M @ R)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


# ---------- Ölçüler ----------
PW, PH, PD = 9.4, 4.1, 0.56  # pano gövdesi (en, boy, derinlik)
CZ = 5.85                    # pano merkezi yüksekliği (altı 3.80 m, üstü 7.90 m)
BOT_Z = CZ - PH / 2
TOP_Z = CZ + PH / 2
COL_X = 2.15                 # çift çelik kolon yarı açıklığı

root = empty("Billboard_Abla")
root["width"], root["height"] = PW, TOP_Z + 0.8

struct = Builder()
face = Builder()

# 1) Beton kaide ve taban plakaları
struct.rbox((0, 0, 0.24), (5.4, 1.55, 0.48), CONCRETE, bevel=0.06, segs=2)
struct.rbox((0, 0, 0.50), (5.1, 1.35, 0.08), STEEL, bevel=0.02, segs=1)
for sx in (-1, 1):
    cx = sx * COL_X
    # Çelik taban flanşı + 4 ankraj cıvatası
    struct.rbox((cx, 0, 0.58), (0.68, 0.68, 0.08), STEEL_L, bevel=0.015, segs=1)
    for bx in (-0.24, 0.24):
        for by in (-0.24, 0.24):
            struct.cyl((cx + bx, by, 0.60), (cx + bx, by, 0.68), 0.028, m=STEEL_L, seg=6)
    # Ana yuvarlak çelik kolon (zeminden pano gövdesinin içine)
    struct.cyl((cx, 0, 0.60), (cx, 0, CZ + 0.8), 0.21, m=STEEL, seg=16)
    # Kolon üst destek konsolu (panoya bağlanan çelik kol)
    struct.rbox((cx, 0, BOT_Z - 0.14), (0.46, 0.86, 0.24), STEEL_L, bevel=0.02, segs=1)

# 2) Kolonlar arası çapraz çelik kafes (truss)
for z0, z1 in ((0.85, 2.25), (2.25, 3.60)):
    struct.cyl((-COL_X, 0, z0), (COL_X, 0, z0), 0.065, m=STEEL, seg=10)
    struct.cyl((-COL_X, 0, z0), (COL_X, 0, z1), 0.052, m=STEEL_L, seg=8)
    struct.cyl((COL_X, 0, z0), (-COL_X, 0, z1), 0.052, m=STEEL_L, seg=8)
struct.cyl((-COL_X, 0, 3.60), (COL_X, 0, 3.60), 0.075, m=STEEL, seg=10)

# 3) Pano gövdesi ve çerçeve
struct.rbox((0, 0, CZ), (PW + 0.34, PD, PH + 0.34), CABINET, bevel=0.05, segs=2)
# Altın dış çerçeve çıtaları (ön + arka)
for sy in (-1, 1):
    fy = sy * (PD / 2 + 0.03)
    struct.rbox((0, fy, TOP_Z + 0.13), (PW + 0.36, 0.08, 0.12), GOLD, bevel=0.02, segs=1)
    struct.rbox((0, fy, BOT_Z - 0.13), (PW + 0.36, 0.08, 0.12), GOLD, bevel=0.02, segs=1)
    for sx in (-1, 1):
        struct.rbox((sx * (PW / 2 + 0.13), fy, CZ), (0.12, 0.08, PH + 0.36), GOLD, bevel=0.02, segs=1)
    # İnce ışıklı altın şerit
    struct.box((0, sy * (PD / 2 + 0.055), TOP_Z - 0.14), (PW - 0.32, 0.025, 0.045), GOLD_E)
    struct.box((0, sy * (PD / 2 + 0.055), BOT_Z + 0.14), (PW - 0.32, 0.025, 0.045), GOLD_E)
    for sx in (-1, 1):
        struct.box((sx * (PW / 2 - 0.16), sy * (PD / 2 + 0.055), CZ), (0.045, 0.025, PH - 0.24), GOLD_E)

# 4) Bakım iskelesi ve korkuluk (iki yüzde, pano altında — yazıyı kapatmaz)
WALK_Z = BOT_Z - 0.44
for sy in (-1, 1):
    wy = sy * (PD / 2 + 0.42)
    struct.box((0, wy, WALK_Z), (PW - 0.4, 0.52, 0.05), STEEL)
    # Konsol destekleri
    for kx in (-3.8, -1.9, 0.0, 1.9, 3.8):
        struct.box((kx, sy * (PD / 2 + 0.30), WALK_Z - 0.06), (0.06, 0.72, 0.08), STEEL_L)
        struct.cyl((kx, sy * (PD / 2 + 0.66), WALK_Z), (kx, sy * (PD / 2 + 0.66), WALK_Z + 0.52), 0.022, m=STEEL_L, seg=8)
    # Korkuluk üst borusu
    struct.cyl((-(PW / 2 - 0.2), sy * (PD / 2 + 0.66), WALK_Z + 0.52),
               (PW / 2 - 0.2, sy * (PD / 2 + 0.66), WALK_Z + 0.52), 0.024, m=STEEL_L, seg=8)

# 5) Üst projektörler (her iki yüzde 4 adet)
for sy in (-1, 1):
    for lx in (-3.2, -1.1, 1.1, 3.2):
        p0 = V((lx, sy * (PD / 2 - 0.05), TOP_Z + 0.14))
        p1 = V((lx, sy * (PD / 2 + 0.95), TOP_Z + 0.44))
        p2 = V((lx, sy * (PD / 2 + 1.05), TOP_Z + 0.28))
        struct.sweep(lib.smooth_path([p0, p1, p2], 3), 0.028, STEEL_L, seg=8)
        rot = Matrix.Rotation(math.radians(sy * 35), 4, "X")
        struct.rbox(p2, (0.34, 0.18, 0.12), CABINET, rot=rot, bevel=0.02, segs=1)
        struct.box(p2 + V((0, -sy * 0.05, -0.055)), (0.28, 0.11, 0.02), FLOOD, rot=rot)

# 6) Çift yüzlü ışıklı panel + 3B yazı + 3B kalp ve yıldızlar
HPTS = heart_pts(0.46)
SPTS = star_pts(0.14, 0.058)
for sy in (1, -1):
    # sy = +1: ön yüz (+Y'ye bakar); sy = -1: arka yüz (-Y'ye bakar, Z 180° dönük)
    Rside = Matrix.Identity(4) if sy > 0 else Matrix.Rotation(math.pi, 4, "Z")
    y_surf = PD / 2 + 0.015

    # Panel zemini + iç dekoratif pano
    face.box((0, sy * y_surf, CZ), (PW, 0.03, PH), PANEL_BG)
    face.box((0, sy * (y_surf + 0.014), CZ), (PW - 0.64, 0.016, PH - 0.56), PANEL_IN)

    # Üstte ortada 3B kalp + iki yanında küçük altın yıldızlar + ince altın çizgiler
    M_top = Rside @ Matrix.Translation((0, y_surf + 0.024, CZ + 1.28))
    slab2d(face, HPTS, 0.0, 0.075, HEART_E, M=M_top)
    for sx in (-1, 1):
        M_st = Rside @ Matrix.Translation((sx * 0.95, y_surf + 0.024, CZ + 1.28))
        slab2d(face, SPTS, 0.0, 0.045, GOLD_E, M=M_st)
        face.box((sx * 2.55, sy * (y_surf + 0.032), CZ + 1.28), (2.7, 0.025, 0.04), GOLD_E)

    # 3B Metin: iki satır, net ve uzaktan okunaklı
    M_l1 = Rside @ Matrix.Translation((0, y_surf + 0.045, CZ + 0.24))
    text_mesh(face, "ABLASI DA ADRIAN'I", 1.12, M_l1, WHITE_E, extrude=0.045)

    M_l2 = Rside @ Matrix.Translation((0, y_surf + 0.052, CZ - 0.96))
    text_mesh(face, "ÇOK SEVİYOR", 1.38, M_l2, GOLD_E, extrude=0.055)

    # Alt köşelerde ince süs kalpleri
    for sx in (-1, 1):
        M_sh = Rside @ Matrix.Translation((sx * 3.75, y_surf + 0.024, CZ - 0.96))
        slab2d(face, heart_pts(0.24, 24), 0.0, 0.045, HEART_E, M=M_sh)

struct.build("Billboard_Frame", parent=root)
face.build("Billboard_Face", parent=root)

out = os.path.join(lib.ASSETS, "billboard_abla.glb")
lib.export_glb(root, out, animations=False, draco=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "billboard_abla.blend"))
tris = sum(len(p.vertices) - 2 for o in lib.descendants(root) if o.type == "MESH" for p in o.data.polygons)
print("UCGEN billboard_abla", tris)
