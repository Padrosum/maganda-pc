"""PMG şehri -> assets/city.glb + assets/city.json (+ assets/track.json)

Izgara sokak ağı: farklı aralıklı caddeler, iki dört şeritli refüjlü bulvar,
T kavşaklar (bazı sokak parçaları kaldırılıp adalar birleşir). Adalar 15 cm
yüksek, bordürlü kaldırım; içinde binalar, park ya da yol kenarında BOŞ
ARSA (kaldırımı kesen araç girişiyle, yol seviyesinde). Kavşaklarda yaya
geçidi, dur çizgisi, trafik ışığı direkleri; sokak lambaları, ağaçlar,
neon tabelalar. Tur rotası sokaklardan geçen kapalı bir döngüdür.

city.json (three.js koordinatları: x doğu, z = -kuzey; metre):
  solids    [[x0,z0,x1,z1]] motorun geçemediği bordürlü alanlar (ada, refüj)
  walls     [[x0,z0,x1,z1]] bina tabanları (kamera için)
  roads     [{a:[x,z], b:[x,z], hw, boulevard}] harita çizimi
  segs      trafik şeritleri ve kavşak bağlantıları:
            {pts:[[x,z]...], len, next:[dizin...], speed, node?, approach?, turn?}
            node/approach yalnız kavşağa varan şeritte (ışık için)
  nodes     [{id, p:[x,z], approaches:[0..3], lit, offset}]  0 K, 1 D, 2 G, 3 B
  signals   [{node, approach, p:[x,y,z], yaw}] ışık başlıkları
  lots      [{id, rect:[x0,z0,x1,z1], center:[x,z], entry:[x,z], yaw}] boş arsalar
track.json  tur rotası (eski biçim): points, length, spawn, half_width, asphalt, barrier
"""

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402

import lib  # noqa: E402
from lib import V, Builder, empty, mat  # noqa: E402

import korfez_layout as KL  # noqa: E402

# PMG_CITY=korfez: aynı ızgara üreticisiyle ikinci şehir (korfez.glb + korfez.json)
KORFEZ = os.environ.get("PMG_CITY") == "korfez"
lib.reset()
rng = random.Random(KL.SEED if KORFEZ else 11)

# ---------------- Yerleşim ----------------
XS = [-320, -220, -130, -40, 50, 150, 240, 330]  # kuzey-güney caddeleri (x)
YS = [-250, -160, -70, 20, 110, 200, 290]  # doğu-batı caddeleri (y)
BLVD_X, BLVD_Y = 50, 20  # bulvarlar
LANE = 3.6
ST_HW, BV_HW = 5.0, 9.4  # asfalt yarı genişliği (sokak, bulvar)
MEDIAN = 1.2  # bulvar refüjü yarı genişliği
SW = 4.0  # kaldırım genişliği
CROSS = 3.0  # yaya geçidi genişliği
STOP_GAP = 1.0  # yaya geçidi ile dur çizgisi arası
CURB = 0.15
# Kaldırılan parçalar: (eksen, sabit koordinat, uç1, uç2) -> T kavşaklar
REMOVED = {("ns", -130, -70, 20), ("ew", 200, -220, -130), ("ns", 240, 110, 200), ("ew", -160, 150, 240),
           ("ns", -220, -250, -160)}
ROUTE = [(-220, 20), (240, 20), (240, 110), (150, 110), (150, 290), (-40, 290), (-40, 110), (-220, 110)]
STREET_KMH, BLVD_KMH = 50, 70
TALL_C = (0.0, 60.0)  # yüksek binaların merkezi (bulvarların kesişimi)
if KORFEZ:
    XS, YS, BLVD_X, BLVD_Y = list(KL.XS), list(KL.YS), KL.BLVD_X, KL.BLVD_Y
    REMOVED, ROUTE, TALL_C = set(KL.REMOVED), list(KL.ROUTE), KL.CENTER


def hw_x(x):  # x'teki kuzey-güney caddesinin yarı genişliği
    return BV_HW if x == BLVD_X else ST_HW


def hw_y(y):
    return BV_HW if y == BLVD_Y else ST_HW


def is_blvd(ax, c):
    return (ax == "ns" and c == BLVD_X) or (ax == "ew" and c == BLVD_Y)


def lanes_of(ax, c):
    """Yön başına şerit merkez ofsetleri (içten dışa)."""
    if is_blvd(ax, c):
        return [MEDIAN + LANE / 2, MEDIAN + LANE * 1.5]
    return [LANE / 2]


# Kenarlar (komşu kavşaklar arası)
EDGES = []
for x in XS:
    for y0, y1 in zip(YS, YS[1:]):
        if ("ns", x, y0, y1) not in REMOVED:
            EDGES.append(("ns", x, y0, y1))
for y in YS:
    for x0, x1 in zip(XS, XS[1:]):
        if ("ew", y, x0, x1) not in REMOVED:
            EDGES.append(("ew", y, x0, x1))


def edge_nodes(e):
    ax, c, a, b = e
    return ((c, a), (c, b)) if ax == "ns" else ((a, c), (b, c))


# Kavşaklar ve bağlı yönler: 0 kuzey, 1 doğu, 2 güney, 3 batı
DIRS = [V((0, 1, 0)), V((1, 0, 0)), V((0, -1, 0)), V((-1, 0, 0))]


def dir_index(d):
    return DIRS.index(V((round(d.x), round(d.y), 0)))


NODES = {}
for e in EDGES:
    na, nb = edge_nodes(e)
    d = (V((*nb, 0)) - V((*na, 0))).normalized()
    NODES.setdefault(na, set()).add(dir_index(d))
    NODES.setdefault(nb, set()).add(dir_index(-d))


def box_half(node, d):
    """Kavşak kutusunun d yönündeki yarı uzunluğu (karşı caddenin genişliği)."""
    x, y = node
    return hw_x(x) if d in (1, 3) else hw_y(y)


def stop_dist(node, d):
    return box_half(node, d) + CROSS + STOP_GAP


def lane_line(node_a, node_b, k):
    """a'dan b'ye giden yöndeki k. şeridin (dur çizgisinden dur çizgisine) uçları."""
    a, b = V((*node_a, 0)), V((*node_b, 0))
    d = (b - a).normalized()
    di = dir_index(d)
    right = V((d.y, -d.x, 0))
    ax = "ns" if di in (0, 2) else "ew"
    c = node_a[0] if ax == "ns" else node_a[1]
    off = lanes_of(ax, c)[k]
    start = a + d * stop_dist(node_a, di) + right * off
    end = b - d * stop_dist(node_b, (di + 2) % 4) + right * off
    return start, end, d, di


def neighbor(node, di):
    """node'dan di yönündeki komşu kavşak (kenar varsa)."""
    if di not in NODES.get(node, ()):
        return None
    x, y = node
    if di in (0, 2):
        return (x, YS[YS.index(y) + (1 if di == 0 else -1)])
    return (XS[XS.index(x) + (1 if di == 1 else -1)], y)


# ---------------- Malzemeler ----------------
def noise_tex(name, size, base, var, seed):
    r = np.random.default_rng(seed)
    acc = r.random((size, size)).astype(np.float32) * 0.4
    for s in (4, 16, 64):
        small = r.random((size // s + 1, size // s + 1)).astype(np.float32)
        acc += np.kron(small, np.ones((s, s), np.float32))[:size, :size] * (0.6 / 3)
    img = np.zeros((size, size, 4), np.float32)
    for i in range(3):
        img[..., i] = base[i] * (1 - var + 2 * var * acc)
    img[..., 3] = 1
    im = bpy.data.images.new(name, size, size, alpha=False)
    im.pixels.foreach_set(img.ravel())
    im.pack()
    return im


def tex_mat(name, img, rough=0.9):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    return m


ASPHALT = tex_mat("Asphalt", noise_tex("asphalt_tex", 256, (0.05, 0.05, 0.055), 0.45, 1), 0.93)
PAVE = tex_mat("Sidewalk", noise_tex("pave_tex", 256, (0.36, 0.34, 0.31), 0.25, 2), 0.9)
LOT = tex_mat("Lot_Gravel", noise_tex("gravel_tex", 256, (0.27, 0.25, 0.22), 0.55, 3), 0.95)
PAINT_W = mat("Line_White", (0.8, 0.8, 0.77), rough=0.7)
CURB_M = mat("Curb", (0.5, 0.49, 0.46), rough=0.85)
GROUND = mat("City_Ground", (0.07, 0.07, 0.075), rough=0.95)
GRASS = mat("Grass", (0.06, 0.14, 0.045), rough=0.95)
ROOF = mat("Roof", (0.11, 0.11, 0.12), rough=0.9)
POLE = mat("Pole_Metal", (0.08, 0.085, 0.09), metal=0.7, rough=0.45)
LAMP = mat("Lamp_Street", (1, 0.85, 0.6), emit=(1, 0.78, 0.45), strength=1.8)
SHOP_GLASS_K = mat("Kiosk_Glass", (0.25, 0.32, 0.36), metal=0.3, rough=0.15)
KIOSKS = []  # Körfez kordon büfeleri
TRUNK = mat("Tree_Trunk", (0.1, 0.06, 0.035), rough=0.9)
LEAF = mat("Tree_Leaf", (0.06, 0.15, 0.05), rough=0.85)
CHECK_B = mat("Check_Black", (0.02, 0.02, 0.02), rough=0.7)
GANTRY = mat("Gantry", (0.05, 0.05, 0.055), metal=0.6, rough=0.4)
SIGN = mat("Sign_PMG", (1, 0.3, 0.05), emit=(1, 0.32, 0.06), strength=3)
FENCE = mat("Fence", (0.2, 0.21, 0.22), metal=0.6, rough=0.5)
SIGBOX = mat("Signal_Box", (0.03, 0.03, 0.03), rough=0.6)
from mathutils import noise as mnoise  # noqa: E402

PAD = mat("Wash_Pad", (0.42, 0.42, 0.4), rough=0.6)
CANOPY = mat("Wash_Canopy", (0.75, 0.76, 0.78), metal=0.3, rough=0.4)
WASH_SIGN = mat("Wash_Sign", (0.1, 0.5, 1.0), emit=(0.15, 0.55, 1.0), strength=1.4)
MACHINE = mat("Wash_Machine", (0.05, 0.25, 0.6), metal=0.2, rough=0.45, coat=0.6)
HOSE = mat("Wash_Hose", (0.03, 0.03, 0.03), rough=0.6)
BENCH = mat("Bench_Wood", (0.25, 0.14, 0.07), rough=0.8)
RAIL = mat("Railing", (0.12, 0.13, 0.14), metal=0.8, rough=0.35)
KIOSK = mat("Kiosk_Wall", (0.62, 0.48, 0.3), rough=0.7)
AWN_R = mat("Awning_Red", (0.6, 0.06, 0.05), rough=0.6)
AWN_W = mat("Awning_White", (0.8, 0.78, 0.74), rough=0.6)
SOIL = mat("Planter_Soil", (0.09, 0.05, 0.03), rough=0.95)
FLOWERS = [mat("Flower_Red", (0.7, 0.05, 0.08), rough=0.6), mat("Flower_Yellow", (0.85, 0.65, 0.05), rough=0.6),
           mat("Flower_Pink", (0.8, 0.25, 0.5), rough=0.6), mat("Flower_White", (0.85, 0.85, 0.82), rough=0.6)]
T_GRASS = mat("Terrain_Grass", (0.075, 0.13, 0.045), rough=0.95)
T_DRY = mat("Terrain_Dry", (0.19, 0.17, 0.09), rough=0.95)
T_ROCK = mat("Terrain_Rock", (0.17, 0.155, 0.14), rough=0.9)
T_SNOW = mat("Terrain_Snow", (0.78, 0.8, 0.84), rough=0.7)
T_SAND = mat("Terrain_Shore", (0.3, 0.27, 0.2), rough=0.95)
WATER = mat("Lake_Water", (0.015, 0.04, 0.06), metal=0.0, rough=0.05)
NEONS = [mat(f"Neon_{n}", c, emit=c, strength=2.2) for n, c in
         (("Pink", (1, 0.1, 0.5)), ("Cyan", (0.1, 0.8, 1)), ("Amber", (1, 0.6, 0.1)), ("Green", (0.2, 1, 0.4)))]
# Şehir camileri (her iki şehirde): açık renk kesme taş, kurşun kubbe, altın alem
CAMI_W = mat("Cami_Stone", (0.78, 0.74, 0.66), rough=0.75)
CAMI_DOME = mat("Cami_Lead", (0.3, 0.35, 0.4), metal=0.6, rough=0.38)
CAMI_GOLD = mat("Cami_Gold", (0.95, 0.68, 0.22), metal=1.0, rough=0.25)
CAMI_WIN = mat("Cami_Window", (0.05, 0.06, 0.08), rough=0.2)
CAMI_LIT = mat("Cami_Lit", (1, 0.85, 0.55), emit=(1, 0.75, 0.4), strength=2.0)
CAMI_FLOOR = mat("Cami_Marble", (0.62, 0.6, 0.56), rough=0.4)
CAMI_WATER = mat("Cami_Water", (0.05, 0.18, 0.22), rough=0.05)


# ---------------- Bina dokuları ----------------
def facade(name, wall, glass, win_w, win_h, lit_ratio, mullion=False, seed=0):
    """256 px = 4 pencere × 4 kat. Taban rengi + ışıma dokusu."""
    r = random.Random(seed)
    S = 256
    base = np.zeros((S, S, 4), np.float32)
    emis = np.zeros((S, S, 4), np.float32)
    base[..., :3] = wall
    base[..., 3] = emis[..., 3] = 1
    cell = S // 4
    for fy in range(4):
        for fx in range(4):
            x0 = fx * cell + (cell - int(cell * win_w)) // 2
            y0 = fy * cell + int(cell * 0.18)
            x1 = x0 + int(cell * win_w)
            y1 = y0 + int(cell * win_h)
            lit = r.random() < lit_ratio
            base[y0:y1, x0:x1, :3] = np.array(glass) * (0.8 + 0.4 * r.random())
            if lit:
                warm = np.array((1.0, 0.72 + 0.2 * r.random(), 0.38 + 0.2 * r.random()))
                level = 0.5 + 0.5 * r.random()
                base[y0:y1, x0:x1, :3] = warm * 0.6
                emis[y0:y1, x0:x1, :3] = warm * level
                emis[y0:y0 + (y1 - y0) // 4, x0:x1, :3] *= 0.55
            if mullion:
                mx = (x0 + x1) // 2
                base[y0:y1, mx:mx + 2, :3] = wall
                emis[y0:y1, mx:mx + 2, :3] = 0
            base[y0 - 2:y0, x0 - 2:x1 + 2, :3] = np.array(wall) * 0.7
    imgs = []
    for suffix, px in (("", base), ("_emit", emis)):
        im = bpy.data.images.new(name + suffix, S, S, alpha=False)
        im.pixels.foreach_set(px.ravel())
        im.file_format = "PNG"
        im.pack()
        imgs.append(im)
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t0 = nt.nodes.new("ShaderNodeTexImage")
    t0.image = imgs[0]
    t1 = nt.nodes.new("ShaderNodeTexImage")
    t1.image = imgs[1]
    nt.links.new(t0.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(t1.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.7
    return m


FACADES = [
    facade("Facade_Glass", (0.16, 0.18, 0.2), (0.05, 0.09, 0.13), 0.86, 0.66, 0.30, mullion=True, seed=1),
    facade("Facade_Brick", (0.30, 0.12, 0.08), (0.04, 0.05, 0.06), 0.42, 0.52, 0.38, seed=2),
    facade("Facade_Concrete", (0.48, 0.44, 0.38), (0.05, 0.06, 0.07), 0.58, 0.55, 0.34, seed=3),
    facade("Facade_Plaster", (0.55, 0.47, 0.36), (0.05, 0.05, 0.06), 0.40, 0.55, 0.42, seed=4),
]
TILE_U, TILE_V = 12.0, 12.8  # doku 4 pencere (12 m) × 4 kat (3,2 m)

root = empty("PMG_City", size=5)

# ---------------- Zemin ve asfalt ----------------
X0, X1 = XS[0] - ST_HW, XS[-1] + ST_HW
Y0, Y1 = YS[0] - ST_HW, YS[-1] + ST_HW
OUTER = 70  # dış halka ada derinliği


def uv_quad(b, pts, m, z, scale=8.0):
    """Düz dörtgen; dünya koordinatından UV (doku tekrarı)."""
    bm = b.bm
    uv = bm.loops.layers.uv.verify()
    vs = [bm.verts.new((x, y, z)) for x, y in pts]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    f.material_index = b._mi(m)
    for loop in f.loops:
        loop[uv].uv = (loop.vert.co.x / scale, loop.vert.co.y / scale)
    return f



road = Builder()
# Asfaltı ızgaraya böl (dev tek dörtgende doku/derinlik hassasiyeti bozulmasın)
for i in range(8):
    for j in range(8):
        ax0 = X0 - SW + (X1 - X0 + 2 * SW) * i / 8
        ax1 = X0 - SW + (X1 - X0 + 2 * SW) * (i + 1) / 8
        ay0 = Y0 - SW + (Y1 - Y0 + 2 * SW) * j / 8
        ay1 = Y0 - SW + (Y1 - Y0 + 2 * SW) * (j + 1) / 8
        uv_quad(road, [(ax0, ay0), (ax1, ay0), (ax1, ay1), (ax0, ay1)], ASPHALT, 0.0)
road.build("Road", parent=root, weighted=False)


# ---------------- Adalar (bloklar) ----------------
def rect_minus(R, L):
    """R dikdörtgeninden (x0,y0,x1,y1) L'yi çıkarır; en çok 4 dikdörtgen."""
    x0, y0, x1, y1 = R
    a0, b0, a1, b1 = max(L[0], x0), max(L[1], y0), min(L[2], x1), min(L[3], y1)
    if a0 >= a1 or b0 >= b1:
        return [R]
    out = []
    if b0 > y0:
        out.append((x0, y0, x1, b0))
    if b1 < y1:
        out.append((x0, b1, x1, y1))
    if a0 > x0:
        out.append((x0, b0, a0, b1))
    if a1 < x1:
        out.append((a1, b0, x1, b1))
    return [r for r in out if r[2] - r[0] > 0.01 and r[3] - r[1] > 0.01]


# Hücreleri birleştir: kaldırılan parça iki hücreyi tek adaya çevirir
cells = {(i, j): (i, j) for i in range(len(XS) - 1) for j in range(len(YS) - 1)}


def find(c):
    while cells[c] != c:
        cells[c] = cells[cells[c]]
        c = cells[c]
    return c


for ax, c, a, b in REMOVED:
    if ax == "ns":
        i, j = XS.index(c), YS.index(a)
        if 0 < i < len(XS) - 1:
            cells[find((i - 1, j))] = find((i, j))
    else:
        j, i = YS.index(c), XS.index(a)
        if 0 < j < len(YS) - 1:
            cells[find((i, j - 1))] = find((i, j))
groups = {}
for c in list(cells):
    groups.setdefault(find(c), []).append(c)

BLOCKS = []  # (x0, y0, x1, y1, kind)
for g in groups.values():
    i0, i1 = min(c[0] for c in g), max(c[0] for c in g)
    j0, j1 = min(c[1] for c in g), max(c[1] for c in g)
    BLOCKS.append([XS[i0] + hw_x(XS[i0]), YS[j0] + hw_y(YS[j0]), XS[i1 + 1] - hw_x(XS[i1 + 1]),
                   YS[j1 + 1] - hw_y(YS[j1 + 1]), "inner"])
# Kenar parçası kaldırılmış dış caddeler (ör. x=-220 güneyi): o boşluğu dış halka kapatır
BLOCKS += [[X0 - OUTER, Y0 - OUTER, X1 + OUTER, Y0, "outer_s"], [X0 - OUTER, Y1, X1 + OUTER, Y1 + OUTER, "outer_n"],
           [X0 - OUTER, Y0, X0, Y1, "outer_w"], [X1, Y0, X1 + OUTER, Y1, "outer_e"]]


# ---------------- Seyir terasları ----------------
# Kenardaki bir kavşaktan dışarı uzanan yol, dış halkayı keser ve şehrin
# kenarındaki (uçurum üstü) terasa varır. Trafik buraya girmez.
VIEW_DEFS = [((-40, 290), (0, 1), "Göl Terası"), ((330, 200), (1, 0), "Doğu Yamacı"),
             ((-130, -250), (0, -1), "Dağ Terası")]
if KORFEZ:
    VIEW_DEFS = []
PW, PD = 56.0, 30.0  # teras eni, derinliği
VIEWS = []
for (nx, ny), (dx, dy), name in VIEW_DEFS:
    assert (nx, ny) in NODES, (nx, ny)
    if dy == 1:
        corr = (nx - ST_HW, Y1, nx + ST_HW, Y1 + OUTER)
        plaza = (nx - PW / 2, Y1 + OUTER, nx + PW / 2, Y1 + OUTER + PD)
    elif dy == -1:
        corr = (nx - ST_HW, Y0 - OUTER, nx + ST_HW, Y0)
        plaza = (nx - PW / 2, Y0 - OUTER - PD, nx + PW / 2, Y0 - OUTER)
    else:
        corr = (X1, ny - ST_HW, X1 + OUTER, ny + ST_HW)
        plaza = (X1 + OUTER, ny - PW / 2, X1 + OUTER + PD, ny + PW / 2)
    VIEWS.append({"name": name, "node": (nx, ny), "dir": V((dx, dy, 0)), "corr": corr, "plaza": plaza})
    nb = []
    for bk in BLOCKS:
        if bk[4] == "inner":
            nb.append(bk)
            continue
        nb += [[*r, bk[4]] for r in rect_minus(tuple(bk[:4]), corr)]
    BLOCKS[:] = nb
PLAZAS = [v["plaza"] for v in VIEWS]

# ---------------- Dış yollar: koridorlar ----------------
# Göl kıyısı yolu (kordon) kuzeyde iki kavşaktan çıkar, tepe yolu güneyden.
rngX = random.Random(77)  # yeni eklemeler: eski yerleşimin rastgele dizisi bozulmasın
# dy: 1 kuzey, -1 güney, "e" doğu, "w" batı. Doğu çıkışı Körfez Yolu'na (dağ geçidi) bağlanır.
EXITS = [((240, 290), 1), ((-320, 290), 1), ((150, -250), -1), (KL.ALTAY_EXIT, "e"), ((-320, -70), "w")]  # batı: Yeşilova
if KORFEZ:
    EXITS = [(KL.EXIT, "w"), (KL.SOUTH_EXIT, -1)]  # güney: Kumburnu
EXIT_CORRS = []
for (nx, ny), dy in EXITS:
    assert (nx, ny) in NODES, (nx, ny)
    if dy == "e":
        corr = (X1, ny - ST_HW, X1 + OUTER, ny + ST_HW)
    elif dy == "w":
        corr = (X0 - OUTER, ny - ST_HW, X0, ny + ST_HW)
    else:
        corr = (nx - ST_HW, Y1, nx + ST_HW, Y1 + OUTER) if dy == 1 else (nx - ST_HW, Y0 - OUTER, nx + ST_HW, Y0)
    EXIT_CORRS.append((corr, dy))
# Not: koridorlar BLOCKS'u bölmez (eski şehrin rastgele dizisi ve trafik ışığı
# zamanlamaları aynı kalsın). Kaldırım/bordür parçaları koridordan ayrılır,
# koridora düşen binaların geometrisi atılır (rastgele çekilişleri yine yapılır).


def corr_hit(x0, y0, x1, y1, m=1.0):
    return any(x0 < c[2] + m and x1 > c[0] - m and y0 < c[3] + m and y1 > c[1] - m for c, _ in EXIT_CORRS)


class _Null(Builder):
    pass


# Kara Panter Tekel: başlangıç bulvarının (y=20) güney adasında, oyuncunun sağında
# Kara Panter Tekel'in çarpışma kutuları, dükkân yerel çerçevesinde (x: cephe boyunca,
# y: cepheden içeri negatif). Kapı x 2.25..4.15 açık kalır.
TEKEL_WALLS = [
    (-6.0, -9.0, 6.0, -8.3),     # arka duvar ve raflar
    (-6.0, -9.0, -5.6, 0.05),    # sol duvar
    (5.6, -9.0, 6.0, 0.05),      # sağ duvar
    (-6.0, -0.35, 2.25, 0.05),   # cephe, kapının solu
    (4.15, -0.35, 6.0, 0.05),    # cephe, kapının sağı
    (-5.6, -8.3, -1.55, -2.85),  # tezgâh ve arkası (Panter'in yeri)
    (4.85, -6.15, 5.6, -1.45),   # buzdolapları
    (0.75, -1.5, 2.05, -0.9),    # cips standı
    (0.55, -5.4, 3.05, -4.6),    # ada reyonu
    (3.9, -7.8, 5.6, -7.0),      # dondurma dolabı
    (-1.25, -0.9, -0.35, -0.5),  # gazete standı
]
TEKEL_AT = (-170.0, BLVD_Y - BV_HW - SW - 5.0)
TEKEL_SLOT = None
# Maviş Döner: Tekel'in karşısında, bulvarın kuzey adasında, güneye (bulvara) bakar.
# Çarpışma kutuları dükkân yerel çerçevesinde (blender/doner.py yerleşimi); kapı x 2.25..4.15.
DONER_WALLS = [
    (-6.0, -9.0, 6.0, -8.3),     # arka duvar, ocak
    (-6.0, -9.0, -5.6, 0.05),    # sol duvar
    (5.6, -9.0, 6.0, 0.05),      # sağ duvar
    (-6.0, -0.35, 2.25, 0.05),   # cephe, kapının solu
    (4.15, -0.35, 6.0, 0.05),    # cephe, kapının sağı
    (-5.6, -8.3, -0.4, -4.4),    # tezgâh, ocak ve Usta'nın yeri
    (4.85, -6.2, 5.6, -3.2),     # ayran dolabı
    (0.25, -8.3, 1.75, -6.6),    # masa 1 ve sandalyeleri
    (2.65, -8.3, 4.15, -6.6),    # masa 2 ve sandalyeleri
]
DONER_AT = (-157.0, BLVD_Y + BV_HW + SW + 5.0)
DONER_SLOT = None
# Bulvar yemek meydanı: Maviş Döner ile aynı yerleşimdeki (blender/shop_kit.py) dükkânlar.
# face=-1 güneye (bulvarın kuzey adası), face=1 kuzeye (güney adası) bakar. İkisinin
# parselinde de çatı panosu yok (city.json boards ile doğrulandı).
SITES = {
    "doner": {"at": DONER_AT, "face": -1},
    "burger": {"at": (-193.0, BLVD_Y + BV_HW + SW + 5.0), "face": -1},   # Kırmızı Hamburger
    "cigkofte": {"at": (-130.0, BLVD_Y - BV_HW - SW - 5.0), "face": 1},  # Urfa Çiğköfte
}
if KORFEZ:  # Körfez bulvarında aynı dükkânlar (korfez_layout.py)
    TEKEL_AT = KL.TEKEL_AT
    SITES = {k: dict(v) for k, v in KL.SITES.items()}
    DONER_AT = SITES["doner"]["at"]
for _s in SITES.values():
    _s["slot"] = None

# Altay Devlet Hastanesi: bulvara (y=20) bakan tam ada; binaları çekilişleri aynı kalacak
# şekilde atlanır, yerine blender/hospital.py konur (yerleşim sabitleri oradan gelir).
import hospital as HOSP  # noqa: E402
HOSP_BLOCK = (155.0, -65.0, 235.0, 10.6)
# Şehir camisi adası: binalar çekilir ama atılır (rng dizisi aynı kalsın), yerine cami külliyesi
# block: ada sınırı (x0, y0, x1, y1), front: avlu kapısının yönü, minarets/balc: minare ve şerefe sayısı
CAMI = ({"block": (1295.0, 75.0, 1375.0, 155.0), "front": (1, 0), "name": "Körfez Sahil Camii", "minarets": 2, "balc": 1}
        if KORFEZ else
        {"block": (-215.0, -155.0, -135.0, -75.0), "front": (0, 1), "name": "Altay Merkez Camii", "minarets": 4, "balc": 2})
HOSP_O = (195.0, 10.6 - 4.0)  # yerel orijin: adanın kuzey iç kenarı (kaldırım çizgisi), +y yola


def site_door(x, y):
    """Dükkân kapısının önü (ağaç dikilmez)."""
    for st in SITES.values():
        ax, ay = st["at"]
        if abs(x - ax) < 8.5 and (ay - 13 < y < ay - 4 if st["face"] < 0 else ay + 4 < y < ay + 13):
            return True
    return False

OUTER_RECTS = [tuple(bk[:4]) for bk in BLOCKS if bk[4] != "inner"]


def near_route(x0, y0, x1, y1):
    for (ax, ay), (bx, by) in zip(ROUTE, ROUTE[1:] + ROUTE[:1]):
        if ax == bx:
            if min(ay, by) < (y0 + y1) / 2 < max(ay, by) and min(abs(x0 - ax), abs(x1 - ax)) < 15:
                return True
        elif min(ax, bx) < (x0 + x1) / 2 < max(ax, bx) and min(abs(y0 - ay), abs(y1 - ay)) < 15:
            return True
    return False


slab = Builder()
grass = Builder()
lotb = Builder()
bld = Builder()
buv = bld.bm.loops.layers.uv.verify()
trees = Builder()
neon = Builder()
lamps = Builder()
SOLIDS, WALLS, LOTS = [], [], []
CURB_IDS = set()  # üstüne çıkılabilen bordürlü alanlar (ada kaldırımı, refüj): SOLIDS sırası
TREES = []  # (x, y, gövde yarıçapı, taban z): motor ağaca çarpar; web yeni ağaç modellerini buraya diker
BLDS = []  # (x0, y0, x1, y1, z0, h, cephe, ox): web Fransız balkonlarını pencere sütunlarına oturtur
PARKS = []  # park çimi dikdörtgenleri (zemin: çim)


CORNER_R = 5.0


def outline(r, radii, n=6):
    """Köşeleri yuvarlatılmış dikdörtgen çevresi (saat yönü tersine).
    radii: (sol-alt, sağ-alt, sağ-üst, sol-üst) Blender köşeleri."""
    x0, y0, x1, y1 = r
    pts = []
    for (cx, cy, sx, sy, a0), rc in zip(((x0, y0, 1, 1, 180), (x1, y0, -1, 1, 270), (x1, y1, -1, -1, 0),
                                         (x0, y1, 1, -1, 90)), radii):
        if rc <= 0:
            pts.append((cx, cy))
            continue
        ox, oy = cx + sx * rc, cy + sy * rc
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((ox + rc * math.cos(a), oy + rc * math.sin(a)))
    return pts


def corner_radii(r, pieces):
    """Parçanın yalnız dışa açık (dışbükey) köşeleri yuvarlanır; komşu
    parçaya değen köşede boşluk kalmasın."""
    x0, y0, x1, y1 = r
    out = []
    for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        inside = 0
        for dx in (-0.3, 0.3):
            for dy in (-0.3, 0.3):
                px, py = cx + dx, cy + dy
                if any(q[0] < px < q[2] and q[1] < py < q[3] for q in pieces):
                    inside += 1
        out.append(min(CORNER_R, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01) if inside == 1 else 0.0)
    return out


def slab_box(b, r, m_top, h=CURB, radii=(0, 0, 0, 0)):
    pts = outline(r, radii)
    uv_quad(b, pts, m_top, h, 4.0)
    bm = b.bm
    cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if abs(ax - bx) + abs(ay - by) < 1e-4:
            continue
        vs = [bm.verts.new(p) for p in ((ax, ay, 0), (bx, by, 0), (bx, by, h), (ax, ay, h))]
        f = bm.faces.new(vs)
        f.material_index = b._mi(CURB_M)
        f.normal_update()
        if f.normal.dot(V(((ax + bx) / 2 - cx, (ay + by) / 2 - cy, 0))) < 0:
            f.normal_flip()


def building(x0, y0, x1, y1, h, fm, z0=CURB):
    bm = bld.bm
    ox = rng.randrange(4) * 3.0
    if not isinstance(bld, _Null):
        BLDS.append((x0, y0, x1, y1, z0, h, fm.name, ox))
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    lo = [bm.verts.new((x, y, z0)) for x, y in corners]
    hi = [bm.verts.new((x, y, z0 + h)) for x, y in corners]
    run = 0.0
    fi = bld._mi(fm)
    for k in range(4):
        a, b = k, (k + 1) % 4
        w = (V(corners[b]) - V(corners[a])).length
        f = bm.faces.new((lo[a], lo[b], hi[b], hi[a]))
        f.material_index = fi
        for loop, (u, v) in zip(f.loops, ((run, 0), (run + w, 0), (run + w, h), (run, h))):
            loop[buv].uv = ((u + ox) / TILE_U, (v + 1.0) / TILE_V)
        run += w
    top = bm.faces.new(hi)
    top.material_index = bld._mi(ROOF)
    for loop in top.loops:
        loop[buv].uv = (0, 0)


# Şehir merkezindeki parkın ortası: altın motor heykeli meydanı (ağaç dikilmez)
GOLD_C = (-85.0, 67.2)
# Kuzeybatı parkı (Park 0): Başkan Adrian & Motoriçe Miting Alanı (ağaç dikilmez)
RALLY_C = (-270.0, 245.0)


def tree(x, y, s=1.0, z=CURB, r_=None):
    r_ = r_ or rng  # yeni bölgeler rngX verir; eski şehrin rng dizisi (ışık zamanlamaları) kaymasın
    door = site_door(x, y)  # dükkân cepheleri açık kalsın
    if door or math.hypot(x - GOLD_C[0], y - GOLD_C[1]) < 12.5 or math.hypot(x - RALLY_C[0], y - RALLY_C[1]) < 21.0:
        r_.uniform(-0.2, 0.2), r_.uniform(-0.2, 0.2)  # atlanan ağacın çekilişleri: dizi kaymasın
        return
    trees.cyl((x, y, z), (x, y, z + 2.4 * s), 0.14 * s, 0.1 * s, m=TRUNK, seg=6)
    TREES.append((x, y, 0.14 * s, z, s))
    for dz, r in ((3.0, 1.6), (4.1, 1.15)):
        res = bmesh.ops.create_icosphere(trees.bm, subdivisions=1, radius=r * s)
        trees._fin(res["verts"], LEAF, False, Matrix.Translation((x + r_.uniform(-0.2, 0.2), y, z + dz * s)))


def height_at(cx, cy):
    tall = max(0.0, 1 - math.hypot(cx - TALL_C[0], cy - TALL_C[1]) / 260)  # merkez: bulvarların kesişimi
    h = rng.uniform(9, 20) + tall * rng.uniform(20, 85)
    return round(h / 3.2) * 3.2


lot_budget = 8
ROOF_CAND = []
for x0, y0, x1, y1, kind in BLOCKS:
    R = (x0, y0, x1, y1)
    W, H = x1 - x0, y1 - y0
    inner = (x0 + SW, y0 + SW, x1 - SW, y1 - SW)
    outer = kind != "inner"
    lot = None
    hosp = (not outer) and all(abs(a - b_) < 0.5 for a, b_ in zip((x0, y0, x1, y1), HOSP_BLOCK))
    cami_blk = (not outer) and all(abs(a - b_) < 0.5 for a, b_ in zip((x0, y0, x1, y1), CAMI["block"]))
    if cami_blk:
        CAMI["hit"] = True
    if (not outer and len(LOTS) < lot_budget and W > 50 and H > 50
            and (near_route(*R) or rng.random() < 0.35) and rng.random() < 0.75):
        side = rng.choice(("s", "n", "w", "e"))
        lw = rng.uniform(26, 34)  # cepheye paralel
        ld = rng.uniform(22, 28)  # derinlik (kaldırım dahil)
        if side in ("s", "n"):
            cx = rng.uniform(x0 + lw / 2 + 8, x1 - lw / 2 - 8)
            lot = (cx - lw / 2, y0, cx + lw / 2, y0 + ld) if side == "s" else (cx - lw / 2, y1 - ld, cx + lw / 2, y1)
            entry = V((cx, y0 if side == "s" else y1, 0))
            ydir = V((0, -1 if side == "s" else 1, 0))
        else:
            cy = rng.uniform(y0 + lw / 2 + 8, y1 - lw / 2 - 8)
            lot = (x0, cy - lw / 2, x0 + ld, cy + lw / 2) if side == "w" else (x1 - ld, cy - lw / 2, x1, cy + lw / 2)
            entry = V((x0 if side == "w" else x1, cy, 0))
            ydir = V((-1 if side == "w" else 1, 0, 0))
    pieces = rect_minus(R, lot) if lot else [R]
    if outer:  # dış yol koridorları
        for corr, _ in EXIT_CORRS:
            pieces = [q for r in pieces for q in rect_minus(r, corr)]
    for r in pieces:
        rad = corner_radii(r, pieces + (OUTER_RECTS if outer else []))
        slab_box(slab, r, PAVE, radii=rad)
        CURB_IDS.add(len(SOLIDS))
        SOLIDS.append((r, rad))
    if KORFEZ and kind == "outer_e":
        # Sahil şeridi: binasız kordon (kaldırım + çim + iki sıra ağaç), doğusu kumsal ve deniz
        gx0, gx1 = x0 + SW + 8, x1 - 10
        if gx1 - gx0 > 6:
            grass.box(((gx0 + gx1) / 2, (y0 + y1) / 2, CURB + 0.03), (gx1 - gx0, y1 - y0 - 2 * SW, 0.06), GRASS)
            PARKS.append((gx0, y0 + SW, gx1, y1 - SW))
        rP = random.Random(KL.SEED + 7)
        for gx in (x0 + SW + 4, x1 - 5):
            yy = y0 + SW + 6
            while yy < y1 - SW - 4:
                tree(gx, yy, rP.uniform(0.95, 1.25), CURB, rP)
                yy += rP.uniform(11, 15)
        # Kordon büfeleri: mısır, dondurma, simit, balık-ekmek, çay (çimin ortasında, taş zeminli)
        pier_y = KL.BLVD_Y - 95
        bx = (gx0 + gx1) / 2
        BUFE = [("Mısır", (0.95, 0.75, 0.1)), ("Dondurma", (0.95, 0.45, 0.62)), ("Simit", (0.75, 0.45, 0.18)),
                ("Balık Ekmek", (0.12, 0.42, 0.72)), ("Çay Ocağı", (0.75, 0.12, 0.1))]
        ys = [y0 + SW + 20 + (y1 - y0 - 2 * SW - 40) * (k + 0.5) / len(BUFE) for k in range(len(BUFE))]
        for (bn, bc), by in zip(BUFE, ys):
            if abs(by - pier_y) < 10 or abs(by - BLVD_Y) < 14:
                by += 16
            bm = mat(f"Bufe_{bn}", bc, rough=0.5)
            bld.box((bx, by, CURB + 0.06), (7, 7, 0.1), PAVE)
            bld.box((bx, by, CURB + 1.4), (2.6, 2.2, 2.6), bm)  # gövde
            bld.box((bx + 1.32, by, CURB + 1.5), (0.06, 1.6, 0.9), SHOP_GLASS_K)  # deniz yönü vitrin
            bld.box((bx + 1.45, by, CURB + 1.0), (0.5, 2.2, 0.08), AWN_W)  # tezgâh
            for k in range(4):  # çizgili tente
                bld.box((bx + 1.7, by - 0.825 + k * 0.55, CURB + 2.45), (1.0, 0.55, 0.06), AWN_R if k % 2 else AWN_W,
                        rot=Matrix.Rotation(-0.3, 4, "Y"))
            bld.box((bx, by, CURB + 2.78), (2.8, 2.4, 0.16), AWN_W)  # çatı
            neon.box((bx, by, CURB + 3.2), (0.12, 2.0, 0.5), NEONS[len(bn) % len(NEONS)])  # tabela
            for k in (-1, 1):  # şemsiyeli iki masa
                tx_, ty_ = bx + 3.2, by + k * 2.2
                bld.cyl((tx_, ty_, CURB + 0.05), (tx_, ty_, CURB + 2.3), 0.04, m=POLE, seg=6)
                bld.cyl((tx_, ty_, CURB + 2.2), (tx_, ty_, CURB + 2.55), 1.3, 0.05, m=AWN_R if k > 0 else AWN_W, seg=10)
                bld.cyl((tx_, ty_, CURB + 0.72), (tx_, ty_, CURB + 0.76), 0.45, m=AWN_W, seg=10)
            WALLS.append((bx - 1.4, by - 1.2, bx + 1.4, by + 1.2))
            KIOSKS.append({"name": bn, "p": (bx, by)})
        # Deniz kenarı: fenerli lambalar ve denize bakan banklar
        lx = x1 - 2.0
        yy = y0 + SW + 4
        k = 0
        while yy < y1 - SW - 4:
            if abs(yy - pier_y) > 5 and abs(yy - BLVD_Y) > 12:
                if k % 2 == 0:
                    bld.cyl((lx, yy, CURB), (lx, yy, CURB + 4.2), 0.07, 0.05, m=POLE, seg=8)
                    bld.cyl((lx - 0.5, yy, CURB + 4.2), (lx + 0.5, yy, CURB + 4.2), 0.035, m=POLE, seg=6)
                    for sx in (-0.5, 0.5):
                        lamps.sphere(V((lx + sx, yy, CURB + 4.0)), 0.22, LAMP, seg=10, rings=6)
                else:  # bank: oturak + sırt (sırtı karaya)
                    bld.box((lx - 0.6, yy, CURB + 0.45), (0.45, 1.8, 0.06), BENCH)
                    bld.box((lx - 0.85, yy, CURB + 0.75), (0.06, 1.8, 0.45), BENCH)
                    for sy in (-0.75, 0.75):
                        bld.box((lx - 0.65, yy + sy, CURB + 0.22), (0.4, 0.06, 0.44), POLE)
            yy += 11
            k += 1
        continue
    if lot:
        lx0, ly0, lx1, ly1 = lot
        uv_quad(lotb, [(lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1)], LOT, 0.015, 6.0)
        c = V(((lx0 + lx1) / 2, (ly0 + ly1) / 2, 0))
        for (ax, ay), (bx, by) in (((lx0, ly0), (lx1, ly0)), ((lx1, ly0), (lx1, ly1)), ((lx1, ly1), (lx0, ly1)),
                                   ((lx0, ly1), (lx0, ly0))):
            mid = V(((ax + bx) / 2, (ay + by) / 2, 0))
            if (mid - c).normalized().dot(ydir) > 0.9:
                continue  # yola bakan kenar açık
            n = max(2, int((V((bx, by, 0)) - V((ax, ay, 0))).length / 2.5))
            for k in range(n + 1):
                p = V((ax, ay, 0)).lerp(V((bx, by, 0)), k / n)
                lotb.cyl(p + V((0, 0, CURB)), p + V((0, 0, CURB + 1.2)), 0.04, m=FENCE, seg=6)
            for z in (0.5, 1.1):
                lotb.cyl(V((ax, ay, CURB + z)), V((bx, by, CURB + z)), 0.025, m=FENCE, seg=6)
        # Yıkama yeri: beton zemin, tente, makine, tabela
        side = V((ydir.y, -ydir.x, 0))
        rot = Matrix.Rotation(math.atan2(ydir.y, ydir.x), 4, "Z")
        lotb.box(c + V((0, 0, 0.03)), (8.0, 5.6, 0.04), PAD, rot=rot)
        lotb.box(c + V((0, 0, 0.055)) - ydir * 1.5, (0.3, 4.0, 0.01), HOSE, rot=rot)  # gider ızgarası
        for a in (-1, 1):
            for b2 in (-1, 1):
                p = c + ydir * (3.6 * a) + side * (2.6 * b2)
                lotb.cyl(p + V((0, 0, 0.05)), p + V((0, 0, 3.6)), 0.08, m=CANOPY, seg=10)
        lotb.box(c + V((0, 0, 3.72)), (8.6, 6.2, 0.24), CANOPY, rot=rot)
        for b2 in (-1, 1):
            lotb.box(c + side * (3.12 * b2) + V((0, 0, 3.72)), (8.6, 0.04, 0.16), WASH_SIGN, rot=rot)
        mpos = c - side * 3.6 - ydir * 1.2
        lotb.box(mpos + V((0, 0, 0.75)), (0.7, 0.9, 1.4), MACHINE, rot=rot)
        lotb.box(mpos + V((0, 0, 1.1)) + side * 0.36, (0.4, 0.02, 0.3), WASH_SIGN, rot=rot)
        lotb.cyl(mpos + V((0, 0, 0.9)) + side * 0.4 - ydir * 0.25, mpos + V((0, 0, 0.9)) + side * 0.52 - ydir * 0.25,
                 0.22, m=HOSE, seg=14)
        sp_ = entry - ydir * 1.5 + side * 6
        lotb.cyl(sp_, sp_ + V((0, 0, 3.2)), 0.06, m=POLE, seg=8)
        lotb.box(sp_ + V((0, 0, 3.4)), (0.12, 1.6, 0.7), WASH_SIGN, rot=rot)
        LOTS.append({"rect": lot, "entry": entry, "dir": ydir, "machine": mpos})
    if (not outer) and not lot and rng.random() < 0.12:  # park
        PARKS.append(inner)
        grass.box(((inner[0] + inner[2]) / 2, (inner[1] + inner[3]) / 2, CURB + 0.03),
                  (inner[2] - inner[0], inner[3] - inner[1], 0.06), GRASS)
        for _ in range(int(W * H / 260)):
            tree(rng.uniform(inner[0] + 3, inner[2] - 3), rng.uniform(inner[1] + 3, inner[3] - 3),
                 rng.uniform(0.9, 1.4), CURB + 0.06)
        continue
    ix0, iy0, ix1, iy1 = inner
    if outer:  # dış halka: yalnız şehre bakan şerit
        depth = 26
        if kind == "outer_s":
            iy0, iy1 = y1 - SW - depth, y1 - SW
        elif kind == "outer_n":
            iy0, iy1 = y0 + SW, y0 + SW + depth
        elif kind == "outer_w":
            ix0, ix1 = x1 - SW - depth, x1 - SW
        else:
            ix0, ix1 = x0 + SW, x0 + SW + depth
    nx = max(1, round((ix1 - ix0) / rng.uniform(24, 34)))
    ny = max(1, round((iy1 - iy0) / rng.uniform(24, 34)))
    for i in range(nx):
        for j in range(ny):
            px0 = ix0 + i * (ix1 - ix0) / nx + 1.2
            py0 = iy0 + j * (iy1 - iy0) / ny + 1.2
            px1 = ix0 + (i + 1) * (ix1 - ix0) / nx - 1.2
            py1 = iy0 + (j + 1) * (iy1 - iy0) / ny - 1.2
            if lot and not (px1 < lot[0] - 2 or px0 > lot[2] + 2 or py1 < lot[1] - 2 or py0 > lot[3] + 2):
                continue
            if min(px0 - x0, x1 - px1, py0 - y0, y1 - py1) > 40:
                continue  # ada içinin derini avlu
            cx, cy = (px0 + px1) / 2, (py0 + py1) / 2
            h = max(6.4, round(height_at(cx, cy) * (0.6 if outer else 1.0) / 3.2) * 3.2)
            fm = rng.choice(FACADES) if h < 40 else (FACADES[0] if rng.random() < 0.7 else FACADES[2])
            tekel_hit = (not outer) and TEKEL_SLOT is None and px0 <= TEKEL_AT[0] <= px1 and py0 <= TEKEL_AT[1] <= py1
            site_hit = None if outer else next((k for k, st in SITES.items() if st["slot"] is None
                                                and px0 <= st["at"][0] <= px1 and py0 <= st["at"][1] <= py1), None)
            doner_hit = site_hit is not None
            skip = (outer and corr_hit(px0, py0, px1, py1)) or tekel_hit or doner_hit or hosp or cami_blk
            if skip:  # koridora veya tekel parseline düşen bina: çekilişler aynı, geometri çöpe
                _keep = (bld, buv, neon)
                bld = _Null()
                buv = bld.bm.loops.layers.uv.verify()
                neon = _Null()
            building(px0, py0, px1, py1, h, fm)
            if tekel_hit:
                tx = (px0 + px1) / 2 - 1.5
                ty = iy1
                TEKEL_SLOT = {
                    "p": V((tx, ty, 0)),
                    "n": V((0, 1, 0)),
                    "wall": (tx - 6.0, ty - 9.0, tx + 6.0, ty),
                    "rect": (tx - 9.0, ty - 9.0, tx + 11.0, y1 + 10.0),
                }
                # içine girilebilir: dış duvarlar kapı boşluğu bırakır, içerideki
                # tezgâh/raf/dolaplar ayrı engeller (blender/tekel.py yerleşimi)
                for r_ in TEKEL_WALLS:
                    WALLS.append((tx + r_[0], ty + r_[1], tx + r_[2], ty + r_[3]))
            if site_hit:  # face=-1: yerel x -> dünya -x, yerel y (içeri negatif) -> dünya +y; face=1: aynen
                st = SITES[site_hit]
                f = st["face"]
                tx = (px0 + px1) / 2 if site_hit == "doner" else st["at"][0]
                ty = iy0 if f < 0 else iy1
                st["slot"] = {
                    "p": V((tx, ty, 0)),
                    "n": V((0, f, 0)),
                    "rect": (tx - 11.0, y0 - 10.0, tx + 9.0, ty + 9.0) if f < 0 else (tx - 9.0, ty - 9.0, tx + 11.0, y1 + 10.0),
                    "parcel": (px0, py0, px1, py1, h),
                }
                for r_ in DONER_WALLS:
                    if f < 0:
                        WALLS.append((tx - r_[2], ty - r_[3], tx - r_[0], ty - r_[1]))
                    else:
                        WALLS.append((tx + r_[0], ty + r_[1], tx + r_[2], ty + r_[3]))
                if site_hit == "doner":
                    DONER_SLOT = st["slot"]
            if not skip:
                WALLS.append((px0, py0, px1, py1))
            # çatı panosu adayı: caddeye bakan bina. Döner parselindeki bina da aday sayılır ki
            # pano çekilişi (rng sırası) değişmesin; o adaya pano düşmediği city.json'da doğrulandı.
            if (not skip or doner_hit or hosp or cami_blk) and not outer and 9 < h < 32:
                sd = {(0, -1): py0 - y0, (0, 1): y1 - py1, (-1, 0): px0 - x0, (1, 0): x1 - px1}
                nrm = min(sd, key=sd.get)
                if sd[nrm] < 8:
                    ROOF_CAND.append(((px0 + px1) / 2 + nrm[0] * ((px1 - px0) / 2 - 2.5),
                                      (py0 + py1) / 2 + nrm[1] * ((py1 - py0) / 2 - 2.5), CURB + h, nrm))
            if h > 45 and rng.random() < 0.6:  # kademeli kule
                ins = min(px1 - px0, py1 - py0) * 0.18
                building(px0 + ins, py0 + ins, px1 - ins, py1 - ins, round(rng.uniform(10, 30) / 3.2) * 3.2, fm,
                         z0=CURB + h)
            if rng.random() < 0.35:  # neon tabela
                side = rng.choice(("s", "n", "w", "e"))
                if side in ("s", "n"):
                    y = py0 - 0.15 if side == "s" else py1 + 0.15
                    neon.box((rng.uniform(px0 + 3, px1 - 3), y, rng.uniform(4.5, 8)),
                             (rng.uniform(3, 6), 0.25, rng.uniform(0.8, 1.6)), rng.choice(NEONS))
                else:
                    x = px0 - 0.15 if side == "w" else px1 + 0.15
                    neon.box((x, rng.uniform(py0 + 3, py1 - 3), rng.uniform(4.5, 8)),
                             (0.25, rng.uniform(3, 6), rng.uniform(0.8, 1.6)), rng.choice(NEONS))
            if skip:
                bld, buv, neon = _keep
print("ADA", len(BLOCKS), "ARSA", len(LOTS), "BINA", len(WALLS))

# ---- Şehir camisi (külliye): avlu duvarı, şadırvan, son cemaat yeri, ana kubbe, minareler ----
camib = Builder()
Z = V((0, 0, 1))


def cami_build(CM):
    rngC = random.Random(1071)
    bx0, by0, bx1, by1 = CM["block"]
    C = V(((bx0 + bx1) / 2, (by0 + by1) / 2, 0))
    f = V((CM["front"][0], CM["front"][1], 0))
    t = V((f.y, -f.x, 0))
    rot = Matrix.Rotation(math.atan2(-f.x, f.y), 4, "Z")
    z0 = CURB

    def L(u, v, z=0.0):
        return C + t * u + f * v + Z * (z0 + z)

    def box(u, v, z, su, sv, sz, m):  # (u, v, z) merkez, ölçüler yerel
        camib.box(L(u, v, z), (su, sv, sz), m, rot=rot)

    def wrect(u0, v0, u1, v1):
        ps = [L(u, v) for u in (u0, u1) for v in (v0, v1)]
        WALLS.append((min(p.x for p in ps), min(p.y for p in ps), max(p.x for p in ps), max(p.y for p in ps)))

    HW = 35.0  # avlu duvarının yarı genişliği (ada kaldırımının içi)
    box(0, 0, 0.03, 2 * HW, 2 * HW, 0.06, CAMI_FLOOR)
    # avlu duvarı: önde ana kapı (6 m), iki yanda yan kapılar (4 m), arkası kapalı
    segs = [((-HW, HW), (-3, HW)), ((3, HW), (HW, HW)), ((-HW, -HW), (HW, -HW)),
            ((-HW, -HW), (-HW, 13)), ((-HW, 17), (-HW, HW)), ((HW, -HW), (HW, 13)), ((HW, 17), (HW, HW))]
    for (u0, v0), (u1, v1) in segs:
        lu, lv = abs(u1 - u0) or 0.7, abs(v1 - v0) or 0.7
        box((u0 + u1) / 2, (v0 + v1) / 2, 1.3, lu, lv, 2.6, CAMI_W)
        box((u0 + u1) / 2, (v0 + v1) / 2, 2.7, lu + 0.3, lv + 0.3 if lv > 1 else 1.0, 0.2, CAMI_DOME)
        wrect(min(u0, u1) - 0.35, min(v0, v1) - 0.35, max(u0, u1) + 0.35, max(v0, v1) + 0.35)
    # ana kapı: iki ayak ve sivri kemerli taç kapı
    for s_ in (-1, 1):
        box(s_ * 3.8, HW, 3.0, 1.6, 1.6, 6.0, CAMI_W)
    box(0, HW, 6.4, 9.2, 1.8, 1.4, CAMI_W)
    box(0, HW + 0.92, 5.2, 5.2, 0.06, 1.0, CAMI_GOLD)  # kitabe
    for s_ in (-1, 1):  # yan kapıların ayakları
        box(s_ * HW, 12.2, 2.0, 1.2, 1.2, 4.0, CAMI_W)
        box(s_ * HW, 17.8, 2.0, 1.2, 1.2, 4.0, CAMI_W)
    # harim: arka yarıda; dört cephede iki sıra pencere
    hv, hd, hwid, hh = -20.0, 26.0, 30.0, 12.0
    box(0, hv, hh / 2, hwid, hd, hh, CAMI_W)
    box(0, hv, hh + 0.2, hwid + 0.6, hd + 0.6, 0.4, CAMI_W)  # saçak
    wrect(-hwid / 2, hv - hd / 2, hwid / 2, hv + hd / 2)
    for side, (nu, nv, span) in enumerate(((0, 1, hwid), (0, -1, hwid), (1, 0, hd), (-1, 0, hd))):
        n = int(span // 4.5)
        for k in range(n):
            o = (k - (n - 1) / 2) * 4.5
            for zc, hgt in ((3.2, 2.0), (8.3, 2.6)):
                if nv:
                    u, v = o, hv + nv * (hd / 2 + 0.05)
                    box(u, v, zc, 1.5, 0.1, hgt, CAMI_LIT if rngC.random() < 0.3 else CAMI_WIN)
                else:
                    u, v = nu * (hwid / 2 + 0.05), hv + o
                    box(u, v, zc, 0.1, 1.5, hgt, CAMI_LIT if rngC.random() < 0.3 else CAMI_WIN)
    # ana kubbe: pencereli kasnak, kurşun kubbe, alem; dört ağırlık kulesi
    top = z0 + hh + 0.4
    D = L(0, hv)
    camib.cyl(D + Z * (hh + 0.4), D + Z * (hh + 2.6), 10.2, m=CAMI_W, seg=32)
    for k in range(20):
        a = 2 * math.pi * k / 20
        q = D + V((math.cos(a), math.sin(a), 0)) * 10.22
        camib.box(q + Z * (hh + 1.5), (0.7, 0.7, 1.3), CAMI_LIT if k % 2 else CAMI_WIN,
                  rot=Matrix.Rotation(a, 4, "Z"))
    camib.sphere(D + Z * (hh + 2.6), 10.0, CAMI_DOME, seg=32, rings=14, sc=(1, 1, 0.78))
    camib.cyl(D + Z * (hh + 10.2), D + Z * (hh + 12.0), 0.09, m=CAMI_GOLD, seg=6)
    camib.sphere(D + Z * (hh + 11.2), 0.32, CAMI_GOLD, seg=10, rings=6)
    for su in (-1, 1):
        for sv in (-1, 1):
            q = L(su * 9.5, hv + sv * 9.5)
            camib.cyl(q + Z * (hh + 0.4), q + Z * (hh + 4.2), 1.0, m=CAMI_W, seg=8)
            camib.sphere(q + Z * (hh + 4.2), 1.05, CAMI_DOME, seg=12, rings=6, sc=(1, 1, 0.9))
            camib.cyl(q + Z * (hh + 5.0), q + Z * (hh + 5.8), 0.05, m=CAMI_GOLD, seg=6)
    # son cemaat yeri: harimin önünde sütunlu revak, üstünde beş küçük kubbe
    pv = hv + hd / 2 + 2.7
    box(0, pv, 6.6, hwid, 5.4, 0.5, CAMI_W)
    for k in range(6):
        u = -hwid / 2 + 0.6 + k * (hwid - 1.2) / 5
        camib.cyl(L(u, pv + 2.2), L(u, pv + 2.2, 6.4), 0.32, m=CAMI_FLOOR, seg=12)
    for k in range(5):
        u = (k - 2) * hwid / 5
        q = L(u, pv)
        camib.cyl(q + Z * 6.85, q + Z * 7.3, 2.3, m=CAMI_W, seg=16)
        camib.sphere(q + Z * 7.3, 2.25, CAMI_DOME, seg=16, rings=8, sc=(1, 1, 0.75))
    # minareler: önde iki uzun (Altay'da arkada iki kısa daha)
    mins = [(-1, hv + hd / 2 + 1.6, 1), (1, hv + hd / 2 + 1.6, 1)]
    if CM["minarets"] == 4:
        mins += [(-1, hv - hd / 2 - 1.6, 0), (1, hv - hd / 2 - 1.6, 0)]
    for su, mv, tall in mins:
        mp = L(su * (hwid / 2 + 1.6), mv)
        H_ = 44.0 if tall else 37.0
        balc = CM["balc"] if tall else 1
        camib.box(mp + Z * 2.6, (3.0, 3.0, 5.2), CAMI_W, rot=rot)
        camib.cyl(mp + Z * 5.2, mp + Z * 6.2, 1.55, 1.2, m=CAMI_W, seg=12)
        camib.cyl(mp + Z * 6.2, mp + Z * H_, 1.15, 1.0, m=CAMI_W, seg=16)
        for b_ in range(balc):
            bz = H_ - 7.5 - b_ * 7.5 if balc > 1 else H_ - 6.5
            camib.cyl(mp + Z * (bz - 0.5), mp + Z * bz, 1.05, 1.75, m=CAMI_W, seg=16)
            camib.cyl(mp + Z * bz, mp + Z * (bz + 0.18), 1.8, m=CAMI_W, seg=16)
            camib.cyl(mp + Z * (bz + 0.95), mp + Z * (bz + 1.05), 1.82, m=CAMI_LIT, seg=16)  # şerefe kandili
            for k in range(14):
                a = 2 * math.pi * k / 14
                q = mp + V((math.cos(a), math.sin(a), 0)) * 1.72
                camib.cyl(q + Z * (bz + 0.18), q + Z * (bz + 0.95), 0.035, m=CAMI_GOLD, seg=4)
        camib.cyl(mp + Z * H_, mp + Z * (H_ + 7.0), 1.08, 0.03, m=CAMI_DOME, seg=16)  # külah
        camib.cyl(mp + Z * (H_ + 6.8), mp + Z * (H_ + 8.2), 0.06, m=CAMI_GOLD, seg=6)
        camib.sphere(mp + Z * (H_ + 7.6), 0.2, CAMI_GOLD, seg=8, rings=6)
        r_ = 1.6
        WALLS.append((mp.x - r_, mp.y - r_, mp.x + r_, mp.y + r_))
    # şadırvan: sekizgen havuz, sütunlar, kubbeli çatı
    S_ = L(0, 17)
    camib.cyl(S_, S_ + Z * 0.8, 3.0, m=CAMI_W, seg=8)
    camib.cyl(S_ + Z * 0.8, S_ + Z * 0.84, 2.75, m=CAMI_WATER, seg=8)
    camib.cyl(S_, S_ + Z * 2.0, 0.55, m=CAMI_FLOOR, seg=8)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        q = S_ + V((math.cos(a), math.sin(a), 0)) * 3.35
        camib.cyl(q, q + Z * 3.3, 0.14, m=CAMI_FLOOR, seg=8)
    camib.cyl(S_ + Z * 3.3, S_ + Z * 3.6, 3.9, m=CAMI_W, seg=8)
    camib.sphere(S_ + Z * 3.6, 3.3, CAMI_DOME, seg=16, rings=8, sc=(1, 1, 0.6))
    camib.cyl(S_ + Z * 5.4, S_ + Z * 6.2, 0.05, m=CAMI_GOLD, seg=6)
    WALLS.append((S_.x - 3.4, S_.y - 3.4, S_.x + 3.4, S_.y + 3.4))
    # avlu ağaçları (çınar) ve banklar
    for su in (-1, 1):
        for v in (6, 29):
            q = L(su * 26, v)
            tree(q.x, q.y, rngC.uniform(1.5, 1.8), z0 + 0.06, rngC)
        for v in (10, 24):
            box(su * 31, v, 0.45, 0.6, 2.2, 0.1, BENCH)
            box(su * 31.3, v, 0.75, 0.08, 2.2, 0.5, BENCH)
    CM["c"] = C
    print("CAMI", CM["name"], "ADA", CM.get("hit", False))


cami_build(CAMI)
for r_ in [] if KORFEZ else HOSP.WALLS:
    WALLS.append((HOSP_O[0] + r_[0], HOSP_O[1] + r_[1], HOSP_O[0] + r_[2], HOSP_O[1] + r_[3]))
for ax_, ay_ in [] if KORFEZ else HOSP.PARKED_AMB:  # park hâlindeki ambulanslar (uzunluk 6, en 2; burnu yola)
    WALLS.append((HOSP_O[0] + ax_ - 1.05, HOSP_O[1] + ay_ - 3.05, HOSP_O[0] + ax_ + 1.05, HOSP_O[1] + ay_ + 3.0))

# Döner parselinin kalanı: dükkânın iki yanında ve arkasında alçak binalar. Ayrı rng ile
# kurulur ki şehrin geri kalan çekilişleri (bina, pano, ağaç) değişmesin.
_rng_keep = rng
for _k, _st in SITES.items():
    if not _st["slot"]:
        continue
    rng = random.Random(53 if _k == "doner" else 53 + len(_k))
    qx0, qy0, qx1, qy1, qh = _st["slot"]["parcel"]
    dx_, dy_ = _st["slot"]["p"].x, _st["slot"]["p"].y
    back = (dx_ - 6.4, dy_ + 9.4, dx_ + 6.4, qy1) if _st["face"] < 0 else (dx_ - 6.4, qy0, dx_ + 6.4, dy_ - 9.4)
    for r_ in ((qx0, qy0, dx_ - 6.4, qy1), (dx_ + 6.4, qy0, qx1, qy1), back):
        if r_[2] - r_[0] > 3 and r_[3] - r_[1] > 3:
            building(*r_, max(6.4, min(qh, 12.8)), FACADES[1])
            WALLS.append(r_)
rng = _rng_keep

# Bulvar refüjü (kavşaklarda kesik), üstünde ağaçlar
for e in EDGES:
    ax, c, a, b = e
    if not is_blvd(ax, c):
        continue
    na, nb = edge_nodes(e)
    d = (V((*nb, 0)) - V((*na, 0))).normalized()
    di = dir_index(d)
    p0 = V((*na, 0)) + d * (stop_dist(na, di) + 1)
    p1 = V((*nb, 0)) - d * (stop_dist(nb, (di + 2) % 4) + 1)
    if ax == "ns":
        r = (c - MEDIAN, min(p0.y, p1.y), c + MEDIAN, max(p0.y, p1.y))
    else:
        r = (min(p0.x, p1.x), c - MEDIAN, max(p0.x, p1.x), c + MEDIAN)
    rad = [min(MEDIAN - 0.01, CORNER_R)] * 4
    slab_box(slab, r, PAVE, radii=rad)
    grass.box(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, CURB + 0.03), (r[2] - r[0] - 0.4, r[3] - r[1] - 0.4, 0.06), GRASS)
    CURB_IDS.add(len(SOLIDS))
    SOLIDS.append((r, rad))
    nt = int((p1 - p0).length / 14)
    for k in range(nt):
        p = p0.lerp(p1, (k + 0.5) / nt)
        tree(p.x, p.y, rng.uniform(0.75, 0.95), CURB + 0.06)

# ---------------- Yol çizgileri ----------------
marks = Builder()


def strip(p0, p1, w, m, z=0.012):
    d = p1 - p0
    if d.length < 1e-3:
        return
    n = V((-d.y, d.x, 0)).normalized() * (w / 2)
    uv_quad(marks, [(p0 - n).to_2d(), (p1 - n).to_2d(), (p1 + n).to_2d(), (p0 + n).to_2d()], m, z)


def dashed(p0, p1, w, dash, gap, m):
    L = (p1 - p0).length
    u = (p1 - p0) / L
    t = 0.0
    while t < L:
        strip(p0 + u * t, p0 + u * min(L, t + dash), w, m)
        t += dash + gap


for e in EDGES:
    ax, c, a, b = e
    na, nb = edge_nodes(e)
    d = (V((*nb, 0)) - V((*na, 0))).normalized()
    di = dir_index(d)
    right = V((d.y, -d.x, 0))
    ctr0 = V((*na, 0)) + d * stop_dist(na, di)
    ctr1 = V((*nb, 0)) - d * stop_dist(nb, (di + 2) % 4)
    blvd = is_blvd(ax, c)
    hw = BV_HW if blvd else ST_HW
    if blvd:
        for sgn in (-1, 1):
            dashed(ctr0 + right * sgn * (MEDIAN + LANE), ctr1 + right * sgn * (MEDIAN + LANE), 0.15, 3, 6, PAINT_W)
    else:
        dashed(ctr0, ctr1, 0.15, 3, 5, PAINT_W)
    for sgn in (-1, 1):
        strip(ctr0 + right * sgn * (hw - 0.6), ctr1 + right * sgn * (hw - 0.6), 0.12, PAINT_W)
    # Her uçta yaya geçidi (zebra) ve kavşağa varan şeritlerde dur çizgisi
    for node, out_dir in ((na, d), (nb, -d)):
        bh = box_half(node, dir_index(out_dir))
        base = V((*node, 0)) + out_dir * (bh + 0.2)
        r2 = V((out_dir.y, -out_dir.x, 0))
        o = -hw + 0.6
        while o < hw - 0.6:
            if not (blvd and abs(o + 0.25) < MEDIAN):
                strip(base + r2 * (o + 0.25), base + r2 * (o + 0.25) + out_dir * CROSS, 0.5, PAINT_W)
            o += 1.0
        sl = base + out_dir * (CROSS + STOP_GAP * 0.5)
        strip(sl - r2 * (MEDIAN if blvd else 0.0), sl - r2 * (hw - 0.6), 0.4, PAINT_W)
marks.build("Markings", parent=root, weighted=False)

# ---------------- Trafik şeritleri ----------------
SEGS = []


def add_seg(pts, speed, node=None, approach=None):
    pts = [V(p) for p in pts]
    L = sum((b - a).length for a, b in zip(pts, pts[1:]))
    SEGS.append({"pts": pts, "len": L, "next": [], "node": node, "approach": approach, "speed": speed})
    return len(SEGS) - 1


def resample(pts, step=3.0):
    out = [pts[0]]
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        L = (b - a).length
        if L < 1e-6:
            continue
        t = step - acc
        while t < L:
            out.append(a.lerp(b, t / L))
            t += step
        acc = (acc + L) % step
    if (out[-1] - pts[-1]).length > 0.3:
        out.append(pts[-1])
    else:
        out[-1] = pts[-1]
    return out


LANES = {}  # (node_a, node_b, k) -> seg dizini
NLANES = {}
for e in EDGES:
    ax, c, a, b = e
    na, nb = edge_nodes(e)
    spd = (BLVD_KMH if is_blvd(ax, c) else STREET_KMH) / 3.6
    for p, q in ((na, nb), (nb, na)):
        NLANES[(p, q)] = len(lanes_of(ax, c))
        for k in range(NLANES[(p, q)]):
            s, e_, d, di = lane_line(p, q, k)
            LANES[(p, q, k)] = add_seg(resample([s, e_]), spd, q, (di + 2) % 4)


def bezier(p0, p1, p2, p3, n=10):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append(p0 * u ** 3 + p1 * 3 * u * u * t + p2 * 3 * u * t * t + p3 * t ** 3)
    return out


CONN = {}  # (giriş şeridi, çıkış şeridi) -> bağlantı
for (p, q, k), sid in list(LANES.items()):
    d_in = (V((*q, 0)) - V((*p, 0))).normalized()
    di_in = dir_index(d_in)
    for di_out in NODES[q]:
        if di_out == (di_in + 2) % 4:
            continue  # U dönüşü yok
        r = neighbor(q, di_out)
        turn = (di_out - di_in) % 4  # 0 düz, 1 sağ, 3 sol
        nk_in, nk_out = NLANES[(p, q)], NLANES[(q, r)]
        if turn == 0:
            ko = min(k, nk_out - 1)
        elif turn == 1:
            if k != nk_in - 1:
                continue
            ko = nk_out - 1
        else:
            if k != 0:
                continue
            ko = 0
        tid = LANES[(q, r, ko)]
        P0, P3 = SEGS[sid]["pts"][-1], SEGS[tid]["pts"][0]
        Lc = (P3 - P0).length
        pts = bezier(P0, P0 + d_in * Lc * 0.45, P3 - DIRS[di_out] * Lc * 0.45, P3, max(4, int(Lc / 2.5)))
        spd = min(SEGS[sid]["speed"], 14 if turn == 0 else (6.5 if turn == 1 else 8.5))
        cid = add_seg(pts, spd)
        SEGS[cid]["next"] = [tid]
        SEGS[cid]["turn"] = turn
        SEGS[sid]["next"].append(cid)
        CONN[(sid, tid)] = cid
print("SERIT", len(LANES), "BAGLANTI", len(CONN))

# ---------------- Kavşak ışıkları, sokak lambaları ----------------
NODE_LIST = sorted(NODES)
NODE_ID = {n: i for i, n in enumerate(NODE_LIST)}
SIGNALS = []
poles = Builder()
for n in NODE_LIST:
    if len(NODES[n]) < 3:
        continue
    for di in NODES[n]:  # bu koldan kavşağa gelen trafik için ışık
        out_dir = DIRS[di]
        r2 = V((out_dir.y, -out_dir.x, 0))
        hw = hw_x(n[0]) if di in (0, 2) else hw_y(n[1])
        # Gelen trafiğin sağı = out_dir'e göre sol (-r2): direk kaldırım köşesinde
        base = V((*n, 0)) + out_dir * (stop_dist(n, di) + 0.6) - r2 * (hw + 1.0)
        top = base + V((0, 0, 4.6))
        poles.cyl(base + V((0, 0, CURB)), top, 0.09, 0.07, m=POLE, seg=8)
        arm_end = top + r2 * 2.6
        poles.cyl(top - V((0, 0, 0.2)), arm_end - V((0, 0, 0.2)), 0.05, m=POLE, seg=6)
        head = arm_end - V((0, 0, 0.75))
        poles.box(head, (0.36, 0.3, 1.05), SIGBOX,
                  rot=Matrix.Rotation(math.atan2(out_dir.y, out_dir.x) - math.pi / 2, 4, "Z"))
        SIGNALS.append({"node": NODE_ID[n], "approach": di, "p": head + out_dir * 0.16, "dir": out_dir})
for e in EDGES:
    ax, c, a, b = e
    na, nb = edge_nodes(e)
    A, B = V((*na, 0)), V((*nb, 0))
    d = (B - A).normalized()
    right = V((d.y, -d.x, 0))
    hw = BV_HW if is_blvd(ax, c) else ST_HW
    L = (B - A).length
    n = max(1, int((L - 30) / 32))
    for k in range(n):
        t = 15 + (L - 30) * (k + 0.5) / n
        side = 1 if k % 2 else -1
        base = A + d * t + right * side * (hw + 0.8)
        top = base + V((0, 0, 7.2))
        lamps.cyl(base + V((0, 0, CURB)), top, 0.11, 0.07, m=POLE, seg=8)
        arm_end = top - right * side * 2.2 + V((0, 0, 0.2))
        lamps.sweep(lib.smooth_path([top - V((0, 0, 0.3)), top + V((0, 0, 0.1)), arm_end], 3), 0.05, POLE, seg=6)
        rot = Matrix.Rotation(math.atan2(right.y, right.x), 4, "Z")
        lamps.box(arm_end - V((0, 0, 0.12)), (0.5, 0.5, 0.12), POLE, rot=rot)
        lamps.box(arm_end - V((0, 0, 0.2)), (0.4, 0.4, 0.04), LAMP, rot=rot)
        tp = A + d * (t + 16) + right * side * (hw + 2.2)
        if (tp - B).length > 20:
            tree(tp.x, tp.y, rng.uniform(0.8, 1.05))

# Seyir yolları ve teraslar
vroad = Builder()
vprop = Builder()
for v in VIEWS:
    x0, y0, x1, y1 = v["corr"]
    d = v["dir"]
    # ızgara asfaltının bittiği yerden başla (üst üste binmesin)
    if d.y == 1:
        y0 = Y1 + SW
    elif d.y == -1:
        y1 = Y0 - SW
    else:
        x0 = X1 + SW
    uv_quad(vroad, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], ASPHALT, 0.0)
    px0, py0, px1, py1 = v["plaza"]
    uv_quad(vroad, [(px0, py0), (px1, py0), (px1, py1), (px0, py1)], PAVE, 0.0, 4.0)
    c = V(((px0 + px1) / 2, (py0 + py1) / 2, 0))
    side = V((d.y, -d.x, 0))
    corners = [V((px0, py0, 0)), V((px1, py0, 0)), V((px1, py1, 0)), V((px0, py1, 0))]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        mid = (a + b) / 2
        if (mid - c).normalized().dot(d) < -0.9:
            continue  # şehre bakan kenar (giriş)
        # alçak duvar + korkuluk
        vprop.box(mid + V((0, 0, 0.14)), (abs(b.x - a.x) + 0.5, abs(b.y - a.y) + 0.5, 0.28), CURB_M)
        n = max(2, int((b - a).length / 2.2))
        for k in range(n + 1):
            p = a.lerp(b, k / n)
            vprop.cyl(p + V((0, 0, 0.28)), p + V((0, 0, 1.0)), 0.035, m=RAIL, seg=6)
        for z in (0.65, 1.0):
            vprop.cyl(a + V((0, 0, z)), b + V((0, 0, z)), 0.03, m=RAIL, seg=6)
        # çarpışma: kenar boyunca ince duvar (dışa 0,5, içe 0,3 m)
        o = (mid - c).normalized()
        if o.x < -0.5:
            r = (px0 - 0.5, py0, px0 + 0.3, py1)
        elif o.x > 0.5:
            r = (px1 - 0.3, py0, px1 + 0.5, py1)
        elif o.y < -0.5:
            r = (px0, py0 - 0.5, px1, py0 + 0.3)
        else:
            r = (px0, py1 - 0.3, px1, py1 + 0.5)
        SOLIDS.append((r, [0, 0, 0, 0]))
    # banklar, dürbün, lambalar, ağaçlar: manzaraya bakan kenar boyunca
    far = c + d * (PD / 2 - 2.5)
    for k in (-2, -1, 1, 2):
        bp = far + side * (k * 9.0)
        brot = Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
        vprop.box(bp + V((0, 0, 0.45)), (0.45, 1.9, 0.08), BENCH, rot=brot)
        vprop.box(bp + V((0, 0, 0.75)) - d * 0.22, (0.06, 1.9, 0.35), BENCH, rot=brot)
        for e2 in (-0.8, 0.8):
            vprop.box(bp + side * e2 + V((0, 0, 0.22)), (0.4, 0.06, 0.44), RAIL, rot=brot)
    tel = far + d * 1.0
    vprop.cyl(tel, tel + V((0, 0, 1.1)), 0.06, m=RAIL, seg=8)
    vprop.cyl(tel + V((0, 0, 1.25)) - d * 0.25, tel + V((0, 0, 1.3)) + d * 0.25, 0.11, 0.08, m=MACHINE, seg=12)
    for k in (-1, 1):
        lp = c + side * (k * (PW / 2 - 2)) - d * (PD / 2 - 3)
        lamps.cyl(lp, lp + V((0, 0, 4.5)), 0.08, 0.06, m=POLE, seg=8)
        lamps.sphere(lp + V((0, 0, 4.7)), 0.25, LAMP, seg=10, rings=6)
        tree(lp.x - d.x * 4, lp.y - d.y * 4, 1.1, 0.0)
    # Çay ocağı: girişin yanında, tenteli kulübe
    kc = c - d * (PD / 2 - 4.5) + side * (PW / 2 - 5)
    krot = Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
    vprop.box(kc + V((0, 0, 1.3)), (3.2, 3.6, 2.6), KIOSK, rot=krot)
    vprop.box(kc + V((0, 0, 2.7)), (3.8, 4.2, 0.18), CURB_M, rot=krot)
    vprop.box(kc + d * 1.7 + V((0, 0, 0.55)), (0.3, 3.0, 1.1), BENCH, rot=krot)  # tezgâh
    for k in range(8):  # kırmızı-beyaz tente, plazaya doğru
        o = (k - 3.5) * 0.45
        vprop.box(kc + d * 2.25 + side * o + V((0, 0, 2.35)), (1.0, 0.45, 0.06), AWN_R if k % 2 else AWN_W,
                  rot=krot @ Matrix.Rotation(-0.35, 4, "Y"))
    ka, kb = kc - V((2.0, 2.0, 0)), kc + V((2.0, 2.0, 0))
    SOLIDS.append(((ka.x, ka.y, kb.x, kb.y), [0, 0, 0, 0]))
    v["kiosk"] = kc + d * 1.0
    v["kiosk_yaw_dir"] = d
    # çay masaları: tabure + küçük masa
    for k in (-1, 1):
        tp = kc + d * 4.5 + side * (k * 2.2)
        vprop.cyl(tp, tp + V((0, 0, 0.7)), 0.05, m=RAIL, seg=6)
        vprop.cyl(tp + V((0, 0, 0.7)), tp + V((0, 0, 0.74)), 0.4, m=BENCH, seg=12)
        for e in (0, 2.1, 4.2):
            sp = tp + V((math.cos(e) * 0.75, math.sin(e) * 0.75, 0))
            vprop.cyl(sp, sp + V((0, 0, 0.42)), 0.17, 0.15, m=AWN_R, seg=8)
    # piknik masaları, karşı tarafta
    for k in (0, 1):
        pp = c - side * (PW / 2 - 6) + d * (k * 8 - 6)
        vprop.box(pp + V((0, 0, 0.74)), (0.85, 1.9, 0.06), BENCH, rot=krot)
        for e in (-0.75, 0.75):
            vprop.box(pp + side * 0 + d * e + V((0, 0, 0.44)), (0.3, 1.9, 0.05), BENCH, rot=krot)
            vprop.box(pp + d * e * 0.5 + V((0, 0, 0.36)), (0.06, 1.6, 0.72), RAIL, rot=krot)
        pa, pb = pp - V((1.3, 1.3, 0)), pp + V((1.3, 1.3, 0))
        SOLIDS.append(((pa.x, pa.y, pb.x, pb.y), [0, 0, 0, 0]))
    # çiçeklikler: yan kenarlar boyunca
    for k in (-1, 1):
        for j in range(3):
            fp = c + side * (k * (PW / 2 - 1.4)) + d * (j * 7 - 4)
            frot = Matrix.Rotation(math.atan2(side.y, side.x), 4, "Z")
            vprop.box(fp + V((0, 0, 0.25)), (0.9, 2.6, 0.5), CURB_M, rot=frot)
            vprop.box(fp + V((0, 0, 0.51)), (0.75, 2.45, 0.04), SOIL, rot=frot)
            for f in range(7):
                q = fp + d * ((f - 3) * 0.33) + side * (0.18 if f % 2 else -0.18) + V((0, 0, 0.62))
                vprop.sphere(q, 0.13, FLOWERS[(f + j + (k > 0)) % 4], seg=6, rings=4)
            fa, fb = fp - V((1.4, 1.4, 0)), fp + V((1.4, 1.4, 0))
            SOLIDS.append(((min(fa.x, fb.x), min(fa.y, fb.y), max(fa.x, fb.x), max(fa.y, fb.y)), [0, 0, 0, 0]))
    # daha çok ağaç: plazanın iki yanında
    for k in (-1, 1):
        for j in (0.25, 0.6):
            tp = c + side * (k * (PW / 2 + 3)) + d * (PD * (j - 0.5))
            tree(tp.x, tp.y, 1.25, 0.0)
    v["center"] = c
print("TERAS", len(VIEWS))
vroad.build("ViewRoads", parent=root, weighted=False)
vprop.build("ViewProps", parent=root, weighted=False)

# ---------------- Körfez: yalnız şehir (arazi, deniz ve Körfez Yolu Altay çalışmasında) ----------------
if KORFEZ:
    xroad = Builder()
    for (x0, y0, x1, y1), dy in EXIT_CORRS:  # batı ve güney çıkışı: dış halkadan geçen asfalt
        if dy == "w":
            x1 = X0 - SW
        else:
            y1 = Y0 - SW
        uv_quad(xroad, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], ASPHALT, 0.0)
    for b_, n_ in ((xroad, "OuterRoads"), (slab, "Sidewalk"), (grass, "Grass"), (lotb, "Lots"), (bld, "Buildings"),
                   (trees, "Trees"), (neon, "Neon"), (lamps, "Streetlights"), (poles, "Signals"), (camib, "Mosque")):
        b_.build(n_, parent=root, weighted=False)
    root.name = "PMG_Korfez"
    lib.export_glb(root, os.path.join(lib.ASSETS, "korfez.glb"), draco=True)

    def t3(v):
        return [round(v[0], 2), round(-v[1], 2)]

    def rect3(r):
        x0, y0, x1, y1 = r
        return [round(x0, 2), round(-y1, 2), round(x1, 2), round(-y0, 2)]

    def shop_json(sl):
        if not sl:
            return None
        return {"p": t3(sl["p"]), "yaw": round(math.atan2(-sl["n"].x, sl["n"].y), 4), "rect": rect3(sl["rect"])}

    print("KORFEZ DUKKAN", {k: bool(v) for k, v in (("tekel", TEKEL_SLOT), ("doner", DONER_SLOT),
                                                   ("burger", SITES["burger"]["slot"]), ("cigkofte", SITES["cigkofte"]["slot"]))})
    rngX.shuffle(ROOF_CAND)
    roofs = []
    for x, y, z, nrm in ROOF_CAND:
        if all(math.hypot(x - a, y - b) > 70 for a, b, *_ in roofs):
            roofs.append((x, y, z, nrm, 1.0))
        if len(roofs) >= 10:
            break
    segs_json = []
    for s_ in SEGS:
        e = {"pts": [t3(p) for p in s_["pts"]], "len": round(s_["len"], 2), "next": s_["next"],
             "speed": round(s_["speed"], 2)}
        if s_["node"] is not None:
            e["node"] = NODE_ID[s_["node"]]
            e["approach"] = s_["approach"]
        if "turn" in s_:
            e["turn"] = s_["turn"]
        segs_json.append(e)
    ex = KL.EXIT
    kj = {
        "name": KL.NAME,
        "solids": [rect3(r) + [round(rad[3], 2), round(rad[2], 2), round(rad[1], 2), round(rad[0], 2)] for r, rad in SOLIDS],
        "solid_curb": [1 if i in CURB_IDS else 0 for i in range(len(SOLIDS))],
        "parks": [rect3(r) for r in PARKS],
        "trees": [[round(x, 2), round(-y, 2), round(r, 2)] for x, y, r, *_ in TREES],
        "tree_spots": [[round(x, 2), round(-y, 2), round(z, 2), round(s_, 3)] for x, y, _r, z, s_ in TREES],
        "buildings": [[round(a, 2) for a in b[:6]] + [b[6], b[7]] for b in BLDS],
        "walls": [rect3(r) for r in WALLS],
        "roads": [{"a": t3(edge_nodes(e)[0]), "b": t3(edge_nodes(e)[1]),
                   "hw": BV_HW if is_blvd(e[0], e[1]) else ST_HW, "boulevard": is_blvd(e[0], e[1])} for e in EDGES]
        # batı çıkışı: kavşaktan Körfez Yolu'nun ucuna (yol bulucu iki şehri bağlasın)
        + [{"a": t3(ex), "b": t3((KL.KCR[0], ex[1])), "hw": ST_HW, "boulevard": False}]
        + [{"a": t3(KL.SOUTH_EXIT), "b": t3((KL.SOUTH_EXIT[0], KL.KCR[1])), "hw": ST_HW, "boulevard": False}],
        "segs": segs_json,
        "nodes": [{"id": NODE_ID[n], "p": t3(n), "approaches": sorted(NODES[n]), "lit": len(NODES[n]) >= 3,
                   "offset": round(rng.uniform(0, 40), 2)} for n in NODE_LIST],
        "signals": [{"node": s_["node"], "approach": s_["approach"],
                     "p": [round(s_["p"].x, 2), 3.85, round(-s_["p"].y, 2)],
                     "yaw": round(math.atan2(s_["dir"].x, -s_["dir"].y), 4)} for s_ in SIGNALS],
        "lots": [{"id": i, "rect": rect3(L["rect"]),
                  "center": t3(((L["rect"][0] + L["rect"][2]) / 2, (L["rect"][1] + L["rect"][3]) / 2)),
                  "entry": t3(L["entry"]), "yaw": round(math.atan2(L["dir"].x, -L["dir"].y), 4),
                  "machine": t3(L["machine"])} for i, L in enumerate(LOTS)],
        "boards": [{"p": t3((x, y)), "y": round(z, 2), "yaw": round(math.atan2(n[0], -n[1]), 4), "s": sc}
                   for x, y, z, n, sc in roofs],
        **{k: shop_json(sl) for k, sl in (("tekel", TEKEL_SLOT), ("doner", DONER_SLOT),
                                          ("burger", SITES["burger"]["slot"]), ("cigkofte", SITES["cigkofte"]["slot"]))},
        "places": [{"name": n_, "p": t3(p_)} for n_, p_ in KL.PLACES],
        "flat": rect3(KL.KCR),
        "bounds": [X0 - SW, -(Y1 + SW), X1 + SW, -(Y0 - SW)],
        "center": t3(KL.CENTER),
        "mosque": {"name": CAMI["name"], "p": t3(CAMI["c"]), "rect": rect3(CAMI["block"])},
        "kiosks": [{"name": k_["name"], "p": t3(k_["p"])} for k_ in KIOSKS],
    }
    with open(os.path.join(lib.ASSETS, "korfez.json"), "w") as f:
        json.dump(kj, f, separators=(",", ":"))
    tris = sum(len(p.vertices) - 2 for o in lib.descendants(root) if o.type == "MESH" for p in o.data.polygons)
    print("KORFEZ UCGEN", tris, "ADA", len(BLOCKS), "BINA", len(BLDS), "SERIT", len(SEGS), "ARSA", len(LOTS),
          "JSON KB", os.path.getsize(os.path.join(lib.ASSETS, "korfez.json")) // 1024)
    if "--preview" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "korfez.blend"))
    sys.exit(0)

# ---------------- Arazi: vadi, göl, dağlar ----------------
CR = (X0 - OUTER, Y0 - OUTER, X1 + OUTER, Y1 + OUTER)
LAKE = (-40.0, 600.0, 430.0, 205.0)  # merkez x, y, yarıçaplar
WATER_Z = -2.6


def rect_dist(x, y, r):
    return math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3]))


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


KCR = KL.KCR
# Körfez Yolu'nun kaba ekseni (dağları yararak geçit açar)
_KR = np.array([(CR[2], KL.ALTAY_EXIT[1])] + KL.ROAD_CTRL + [(KCR[0], KL.EXIT[1])], np.float64)


def pass_dist(x, y):
    a, b = _KR[:-1], _KR[1:]
    v = b - a
    t = np.clip(((x - a[:, 0]) * v[:, 0] + (y - a[:, 1]) * v[:, 1]) / (v ** 2).sum(1), 0, 1)
    return float(np.hypot(a[:, 0] + v[:, 0] * t - x, a[:, 1] + v[:, 1] * t - y).min())


def terrain_nat(x, y):
    d = rect_dist(x, y, CR)
    dk = rect_dist(x, y, KCR)
    if d <= 0.5 or dk <= 0.5 or any(rect_dist(x, y, P) <= 1.0 for P in PLAZAS):
        return -0.05
    h = terrain_altay(x, y, d)
    # Körfez çevresi alçalır; iki şehir arasında yolun geçtiği vadi (geçit)
    gap = smoothstep(CR[2] - 60, CR[2] + 40, x) * (1 - smoothstep(KCR[0] - 40, KCR[0] + 60, x))
    low = min(smoothstep(30, 380, dk), 1 - 0.82 * gap * (1 - smoothstep(30, 230, pass_dist(x, y))))
    base = 0.6 + 1.2 * smoothstep(0, 60, dk)
    h = base + (h - base) * low
    # deniz: kıyı çizgisinin doğusu (kumsal kıyıdan suya iner)
    # Körfez Koyu: düz kıyı yalnız şehrin önünde; kuzey ve güneyde burunlar koyu sarar
    k = smoothstep(KL.COAST - 30, KL.COAST + 70, x) * (1 - smoothstep(330, 560, abs(y - KL.BLVD_Y)))
    h = h * (1 - k) - 12.0 * k
    # Padrosia adası: kıyıya yaklaştıkça dağlar alçalır, kıyıdan sonra deniz
    s = island_s(x, y)
    if s > 700:
        return h
    h = min(h, 0.8 + 0.5 * max(s, 0.0))
    k = 1 - smoothstep(-70, 30, s)
    return h * (1 - k) + (-14.0 + 0.012 * min(0.0, s + 70)) * k


def island_s(x, y):
    """Padrosia kıyısına içeriden uzaklık (m, denizde negatif): gürültülü süperelips."""
    cx, cy = KL.ISLAND["c"]
    rx, ry = KL.ISLAND["r"]
    u, v = (x - cx) / rx, (y - cy) / ry
    rho = (u ** 4 + v ** 4) ** 0.25
    rho *= 1 + 0.06 * mnoise.noise(V((x / 420, y / 420, 5.1))) + 0.025 * mnoise.noise(V((x / 130, y / 130, 8.3)))
    return (1 - rho) * (rx if abs(u) > abs(v) else ry)


# ---- Padrosia kasabaları (yerleşim): çarşı caddesi kapıdan (gate) meydana (c) düz iner ----
# plat: (x, y, r) düzlenen kasaba zemini; z verilmezse doğal arazinin ortalaması
TOWN_DEFS = [
    {"name": "Yeşilova", "sub": "Ova kasabası", "start": (CR[0], -70.0), "ctrl": [(-418, -71), (-446, -80)],
     "gate": (-476, -92), "c": (-604, -114), "plat": (-565, -106, 110), "z": 2.4},
    {"name": "Çamlıca", "sub": "Dağ kasabası", "parent": "Körfez Yolu", "at": (650, -76),
     "ctrl": [(653, -24), (648, 50), (636, 122)], "gate": (630, 172), "c": (620, 302), "plat": (624, 250, 110), "z": 22.0},
    {"name": "Kumburnu", "sub": "Sahil kasabası", "start": (1380.0, KCR[1]),
     "ctrl": [(1384, -312), (1396, -348), (1416, -378)], "gate": (1438, -402), "c": (1500, -518),
     "plat": (1475, -470, 110), "z": 3.2},
]
TOWN_FADE = 70.0


def _town_z(T):
    if "z" in T:
        return T["z"]
    px, py, r = T["plat"]
    hs = [terrain_nat(px + dx, py + dy) for dx in range(-int(r), int(r) + 1, 20) for dy in range(-int(r), int(r) + 1, 20)
          if dx * dx + dy * dy <= r * r]
    return max(WATER_Z + 3.0, round(sum(hs) / len(hs), 1))




def town_plat(x, y, n):
    """Kasaba düzlüğü: içi pz, TOWN_FADE boyunca doğal araziye döner; şehir kenarında söner."""
    for T in TOWN_DEFS:
        px, py, r = T["plat"]
        d = math.hypot(x - px, y - py) - r
        if d >= TOWN_FADE:
            continue
        w = 1 - smoothstep(0, TOWN_FADE, d)
        w *= smoothstep(4, 60, rect_dist(x, y, CR)) * smoothstep(4, 60, rect_dist(x, y, KCR))
        n = n + (T["pz"] - n) * w
    return n


def in_town(x, y, m=0.0):
    return any(math.hypot(x - T["plat"][0], y - T["plat"][1]) < T["plat"][2] + m for T in TOWN_DEFS)


def terrain_altay(x, y, d):
    n = mnoise.fractal(V((x / 520, y / 520, 0.3)), 0.55, 2.1, 5)
    ridge = 1 - abs(mnoise.noise(V((x / 280, y / 280, 1.7))))
    mount = smoothstep(80, 560, d) * (70 + 160 * (n * 0.5 + 0.5) + 170 * ridge ** 3)
    e = ((x - LAKE[0]) / LAKE[2]) ** 2 + ((y - LAKE[1]) / LAKE[3]) ** 2
    mount *= 0.15 + 0.85 * smoothstep(1.2, 4.5, e)  # göl kıyısı alçak, dağlar geride
    h = -1.8 * smoothstep(0, 40, d) + mount + 3 * (n * 0.5 + 0.5)
    k = smoothstep(0.7, 1.25, e)
    return h * k - 12.0 * (1 - k)


def axis(lo, hi, step, far):
    a = [lo]
    while a[-1] < hi:
        a.append(min(hi, a[-1] + step))
    left, right = [], []
    st = step
    x = lo
    while x > -far:
        st *= 1.18
        x -= st
        left.append(x)
    st = step
    x = hi
    while x < far:
        st *= 1.18
        x += st
        right.append(x)
    return left[::-1] + a + right



# ---------------- Dış yollar: kordon, tepe yolu, toprak yol ----------------
# Şehir düz (z=0) kalır; dış yollar yükselti taşır. Arazi yolların çevresinde
# yol yüksekliğine oturur (omuz), ötesinde doğal araziye yumuşakça döner.
HILL_Y0, HILL_Y1, HILL_H = -325.0, -575.0, 50.0


def hill_h(x, y):
    """Güneydeki tepe: şehirden güneye doğru yükselen yamaç (Tepe Mahallesi)."""
    t = min(1.0, max(0.0, (HILL_Y0 - y) / (HILL_Y0 - HILL_Y1)))
    h = HILL_H * (0.6 * t + 0.4 * t * t * (3 - 2 * t))
    return h * smoothstep(-280, -190, x) * (1 - smoothstep(300, 400, x))


def ground_nat(x, y):
    return town_plat(x, y, _ground_nat0(x, y))


for _T in TOWN_DEFS:  # kasaba düzlük yükseklikleri (terrain_altay tanımlandıktan sonra)
    _T["pz"] = _town_z(_T)
    print("KASABA ZEMIN", _T["name"], _T["pz"])


def _ground_nat0(x, y):
    n = terrain_nat(x, y)
    if rect_dist(x, y, CR) <= 0.5 or any(rect_dist(x, y, P) <= 1.0 for P in PLAZAS):
        return n
    hh_ = hill_h(x, y)
    if hh_ > 0 and y < HILL_Y1:  # tepe adanın güney kıyısına doğru denize iner
        hh_ *= smoothstep(-60, 260, island_s(x, y))
        if hh_ <= 0.05:
            return n
    return max(n, hh_) if hh_ > 0 else n


def path_pts(ctrl, step=2.0):
    pts = lib.smooth_path([V((x, y, 0)) for x, y in ctrl], 10)
    return resample(pts, step)


def cum_len(pts):
    s = [0.0]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1] + (b - a).length)
    return s


def grade_limit(h, s, g, fix=(0, -1)):
    """Yükseltileri eğim sınırına çek (uçlar sabit)."""
    h = list(h)
    for _ in range(60):
        for i in range(1, len(h)):
            d = g * (s[i] - s[i - 1])
            h[i] = min(max(h[i], h[i - 1] - d), h[i - 1] + d)
        for i in range(len(h) - 2, -1, -1):
            d = g * (s[i + 1] - s[i])
            h[i] = min(max(h[i], h[i + 1] - d), h[i + 1] + d)
        for i in fix:
            pass
    return h


RIBBONS = []  # {name, pts:[V(x,y,z)], hw, surf:[...], cap:(bas, son), kind}
PADS = []  # {name, c:V, r, z, island}

# Kordon: göl kıyısı boyunca, iki kuzey çıkışı arasında. Terasın önünde suyun
# üstünden köprüyle geçer.
KORDON_Z = -0.6
# kıyı çizgisinin ~9 m gerisinden (doğal arazide su sınırı hesaplanarak seçildi)
lake_ctrl = [(240, CR[3]), (240, 398), (228, 418), (200, 413), (180, 406), (160, 401), (140, 397), (120, 392),
             (100, 390), (80, 387), (60, 384), (40, 382), (22, 386), (4, 398), (-20, 408), (-40, 410), (-62, 408),
             (-84, 397), (-102, 384), (-120, 383), (-140, 384), (-160, 386), (-180, 388), (-200, 391), (-220, 395),
             (-240, 400), (-260, 405), (-282, 411), (-302, 414), (-318, 402), (-320, 385), (-320, CR[3])]
lp = path_pts(lake_ctrl)
ls = cum_len(lp)
LL = ls[-1]
lh = [KORDON_Z * min(1.0, smoothstep(0, 48, s), smoothstep(0, 48, LL - s)) for s in ls]
# köprü: merkez çizgisinin altı su ise
# köprü: merkez çizgisinin altı su ise (Göl Terası'nın önü)
wet = [terrain_nat(p.x, p.y) < WATER_Z + 0.4 for p in lp]
for _ in range(2):  # küçük boşlukları kapat, uçları uzat
    wet = [any(wet[max(0, i - 3):i + 4]) for i in range(len(wet))]
lsurf = ["bridge" if w else "asphalt" for w in wet]
i = 0
while i < len(lp):
    if lsurf[i] == "bridge":
        j = i
        while j + 1 < len(lp) and lsurf[j + 1] == "bridge":
            j += 1
        for k in range(i, j + 1):
            lh[k] += 0.9 * math.sin(math.pi * (k - i) / max(1, j - i))
        i = j + 1
    else:
        i += 1
RIBBONS.append({"name": "Kordon", "pts": [V((p.x, p.y, z)) for p, z in zip(lp, lh)], "hw": ST_HW,
                "surf": lsurf, "cap": (0, 0), "kind": "lake", "shelf": 2.5, "fade": 9.0})

# İskele: kordondan göle uzanan ahşap iskele
pi_ = min(range(len(lp)), key=lambda k: abs(lp[k].x - 130) + (100 if lp[k].y < 380 else 0))
p0 = lp[pi_]
pier = [V((p0.x, p0.y + k * 2.0, 0)) for k in range(0, 33)]
pz = [lh[pi_] + (-1.0 - lh[pi_]) * min(1.0, k / 10) for k in range(len(pier))]
RIBBONS.append({"name": "İskele", "pts": [V((p.x, p.y, z)) for p, z in zip(pier, pz)], "hw": 2.4,
                "surf": ["wood"] * len(pier), "cap": (0, 1), "kind": "pier", "shelf": 0, "fade": 0, "from": 3})

# Tepe yolu: güney çıkışından virajlarla tepe meydanına
SUMMIT = V((62, -562, 0))
hill_ctrl = [(150, CR[1]), (150, -345), (138, -368), (90, -380), (0, -392), (-60, -402), (-86, -420),
             (-70, -440), (-20, -447), (80, -457), (168, -467), (201, -484), (188, -502), (140, -509), (60, -521),
             (32, -535), (30, -550), (44, -560)]
hp = path_pts(hill_ctrl)
hs = cum_len(hp)
HL = hs[-1]
hh = [hill_h(p.x, p.y) for p in hp]
hh[0] = 0.0
hh = grade_limit(hh, hs, 0.085)
hh[0] = 0.0
hh = grade_limit(hh, hs, 0.09)
hsurf = ["cobble" if 0.34 < s / HL < 0.74 else "asphalt" for s in hs]
RIBBONS.append({"name": "Tepe Yolu", "pts": [V((p.x, p.y, z)) for p, z in zip(hp, hh)], "hw": ST_HW,
                "surf": hsurf, "cap": (0, 0), "kind": "hill", "shelf": 10.0, "fade": 22.0})
SUMMIT.z = hh[-1]
PADS.append({"name": "Tepe Meydanı", "c": SUMMIT, "r": 26.0, "island": 6.5, "kind": "summit"})

# Toprak yol: meydandan batıdaki yaylaya (koyunlar)
PASTURE = V((-138, -606, 0))
spur_ctrl = [(SUMMIT.x - 24, SUMMIT.y - 3), (10, -572), (-30, -586), (-80, -598), (-114, -604)]
sp_ = path_pts(spur_ctrl)
ss_ = cum_len(sp_)
sz = [SUMMIT.z + 3.0 * smoothstep(0, ss_[-1], s) for s in ss_]
RIBBONS.append({"name": "Yayla Yolu", "pts": [V((p.x, p.y, z)) for p, z in zip(sp_, sz)], "hw": 3.6,
                "surf": ["dirt"] * len(sp_), "cap": (0, 0), "kind": "dirt", "shelf": 8.0, "fade": 18.0})
PASTURE.z = sz[-1]
PADS.append({"name": "Yayla", "c": PASTURE, "r": 30.0, "island": 0, "kind": "pasture"})
# ---- Köyler: üç köy yolu ve köy meydanları (Altay'ın köyleri) ----
# Not: eski şehrin rastgele dizisine (rng) dokunulmaz; köyler kendi rngV'sini kullanır.
rngV = random.Random(2026)
JUNCTIONS = []  # (nokta, yarıçap): ana yoldan ayrılan köy yolunun ağzı (korkuluk/lamba/ağaç yok)
VILLAGES = []


def village(name, parent, at, ctrl, center, r=22.0):
    P_ = RIBBONS[[R["name"] for R in RIBBONS].index(parent)]
    k = min(range(len(P_["pts"])), key=lambda i: (P_["pts"][i].x - at[0]) ** 2 + (P_["pts"][i].y - at[1]) ** 2)
    q = P_["pts"][k]
    pts = path_pts([(q.x, q.y)] + ctrl + [center])
    ss = cum_len(pts)
    cz = sum(ground_nat(center[0] + dx, center[1] + dy) for dx in (-12, 0, 12) for dy in (-12, 0, 12)) / 9
    cz = max(cz, WATER_Z + 2.5)
    zs = [q.z + (cz - q.z) * smoothstep(0, ss[-1], s_) for s_ in ss]
    # arazi izlemesi: düz çizgi ile doğal arazinin ortası, eğim sınırlı, uçlar sabit
    nat = [max(WATER_Z + 2.0, ground_nat(p_.x, p_.y)) for p_ in pts]
    zs = [a * 0.5 + b * 0.5 for a, b in zip(zs, nat)]
    zs[0], zs[-1] = q.z, cz
    zs = grade_limit(zs, ss, 0.08)
    zs[0], zs[-1] = q.z, cz
    zs = grade_limit(zs, ss, 0.085)
    zs[0] = q.z
    RIBBONS.append({"name": f"{name} Yolu", "pts": [V((p_.x, p_.y, z)) for p_, z in zip(pts, zs)], "hw": 4.0,
                    "surf": ["asphalt"] * len(pts), "cap": (0, 0), "kind": "village", "shelf": 8.0, "fade": 18.0})
    c = V((center[0], center[1], zs[-1]))
    # giriş tabelası: meydana r + 14 kala, gidiş yönünün sağında, gelen sürücüye bakar
    ks = max(1, min(range(len(pts)), key=lambda i: abs(ss[-1] - ss[i] - (r + 14))))
    tv = (pts[min(ks + 1, len(pts) - 1)] - pts[ks - 1]).normalized()
    rt = V((tv.y, -tv.x, 0))
    sp = pts[ks] + rt * (4.0 + 1.6)
    sign = [round(sp.x, 2), round(-sp.y, 2), round(zs[ks], 2), round(math.atan2(-tv.x, tv.y), 4)]
    PADS.append({"name": name, "c": c, "r": r, "island": 0, "kind": "village", "sign": sign})
    JUNCTIONS.append((V((q.x, q.y, 0)), P_["hw"] + 4.0 + 6.0))
    VILLAGES.append({"name": name, "c": c, "r": r})


# Gülbahçe: kordonun batı ucundan göl kıyısına
village("Gülbahçe", "Kordon", (-320, 392), [(-372, 398), (-428, 402)], (-490, 405))
# Pınarbaşı: kordonun doğu ucundan doğuya
village("Pınarbaşı", "Kordon", (240, 385), [(300, 390), (370, 392), (430, 394)], (488, 396))
# Kekliktepe: tepe yolunun batı virajından açık araziye
village("Kekliktepe", "Tepe Yolu", (-86, -420), [(-136, -426), (-196, -431)], (-262, -434))

# Körfez Yolu: Altay'ın doğu çıkışından dağ geçidiyle sahil şehri Körfez'e (korfez_layout.py)
_kc = [(CR[2], KL.ALTAY_EXIT[1])] + KL.ROAD_CTRL + [(KCR[0], KL.EXIT[1])]
kp = path_pts(_kc)
ks_ = cum_len(kp)
kz = [max(WATER_Z + 2.0, ground_nat(p_.x, p_.y)) for p_ in kp]
# kaba arazi izlemesi: yerel ortalama (yol dalgalanmasın), uçlar şehir düzleminde
kz = [sum(kz[max(0, i - 12):i + 13]) / len(kz[max(0, i - 12):i + 13]) for i in range(len(kz))]
# iki uç şehir düzleminde (0 m): yükseklik, iki uçtan %6,5 eğimle çıkan zarfı aşmaz
kz = [min(z, 0.065 * s_, 0.065 * (ks_[-1] - s_)) for z, s_ in zip(kz, ks_)]
kz[0] = kz[-1] = 0.0
kz = grade_limit(kz, ks_, 0.07)
kz[0] = kz[-1] = 0.0
RIBBONS.append({"name": "Körfez Yolu", "pts": [V((p_.x, p_.y, z)) for p_, z in zip(kp, kz)], "hw": 5.6,
                "surf": ["asphalt"] * len(kp), "cap": (0, 0), "kind": "hill", "shelf": 12.0, "fade": 26.0})
print("KORFEZ YOLU", round(ks_[-1]), "m, zirve", round(max(kz), 1), "m")

# ---- Kasabalar: şehirden (ya da Körfez Yolu'ndan) gelen yol, kapıdan meydana Arnavut kaldırımlı çarşı caddesi ----
TOWNS = []
TOWN_R = 26.0


def town_road(T):
    if "parent" in T:
        P_ = next(R for R in RIBBONS if R["name"] == T["parent"])
        k = min(range(len(P_["pts"])), key=lambda i: (P_["pts"][i].x - T["at"][0]) ** 2 + (P_["pts"][i].y - T["at"][1]) ** 2)
        q = P_["pts"][k]
        start, z0 = (q.x, q.y), q.z
        JUNCTIONS.append((V((q.x, q.y, 0)), P_["hw"] + 4.0 + 6.0))
    else:
        start, z0 = T["start"], 0.0
    G, C = V((*T["gate"], 0)), V((*T["c"], 0))
    L_ = (C - G).length
    e = (C - G).normalized()
    street = [(G + e * (L_ * k / 8)).to_tuple()[:2] for k in range(9)]
    pts = path_pts([start] + T["ctrl"] + street)
    ss = cum_len(pts)
    cz = T["pz"]
    zs = [z0 + (cz - z0) * smoothstep(0, ss[-1], s_) for s_ in ss]
    nat = [max(WATER_Z + 2.0, ground_nat(p_.x, p_.y)) for p_ in pts]
    zs = [a * 0.5 + b * 0.5 for a, b in zip(zs, nat)]
    zs[0], zs[-1] = z0, cz
    zs = grade_limit(zs, ss, 0.075)
    zs[0], zs[-1] = z0, cz
    zs = grade_limit(zs, ss, 0.08)
    zs[0] = z0
    s_gate = ss[-1] - L_
    surf = ["cobble" if s_ >= s_gate - 2 else "asphalt" for s_ in ss]
    R = {"name": f"{T['name']} Yolu", "pts": [V((p_.x, p_.y, z)) for p_, z in zip(pts, zs)], "hw": 5.0,
         "surf": surf, "cap": (0, 0), "kind": "town", "shelf": 8.0, "fade": 20.0}
    RIBBONS.append(R)
    c = V((C.x, C.y, zs[-1]))
    # giriş tabelası: kapıdan 10 m önce, gidiş yönünün sağında
    ks = max(1, min(range(len(pts)), key=lambda i: abs(ss[i] - (s_gate - 10))))
    tv = (pts[min(ks + 1, len(pts) - 1)] - pts[ks - 1]).normalized()
    rt = V((tv.y, -tv.x, 0))
    sp = pts[ks] + rt * (5.0 + 1.8)
    sign = [round(sp.x, 2), round(-sp.y, 2), round(zs[ks], 2), round(math.atan2(-tv.x, tv.y), 4)]
    PADS.append({"name": T["name"], "c": c, "r": TOWN_R, "island": 0, "kind": "town", "sign": sign})
    T.update({"ribbon": R, "s_gate": s_gate, "e": e, "G": G, "C": c, "len": L_})
    TOWNS.append(T)
    print("KASABA YOL", T["name"], round(ss[-1]), "m, meydan z", round(cz, 1))


for _T in TOWN_DEFS:
    town_road(_T)

# ---- Körfez sahili: kordondan denize uzanan ahşap iskele (motorla girilebilir) ----
BEACH_Y0, BEACH_Y1 = KL.BLVD_Y - 250.0, KL.BLVD_Y + 245.0  # kumsalın düz kıyı boyunca uzandığı aralık
KPIER_Y = KL.BLVD_Y - 95.0
_kp = [V((KCR[2] + k * 2.0, KPIER_Y, 0)) for k in range(0, 66)]
RIBBONS.append({"name": "Körfez İskelesi", "pts": [V((p.x, p.y, 0.15 * min(1.0, k / 6))) for k, p in enumerate(_kp)],
                "hw": 2.6, "surf": ["wood"] * len(_kp), "cap": (0, 1), "kind": "pier", "shelf": 0, "fade": 0, "from": 1})


def in_junction(p):
    return any((V((p.x, p.y, 0)) - j).length < r for j, r in JUNCTIONS)


print("DIS YOL", [(r["name"], len(r["pts"]), round(cum_len(r["pts"])[-1])) for r in RIBBONS],
      "TEPE", round(SUMMIT.z, 1), "KOPRU", sum(1 for x in lsurf if x == "bridge"))

# Arazi harmanı için örnekler (köprü ve iskele hariç: altları su)
_bx, _by, _bz, _bw, _bf = [], [], [], [], []
for R in RIBBONS:
    if R["kind"] == "pier":
        continue
    for p, sf in zip(R["pts"], R["surf"]):
        if sf == "bridge":
            continue
        _bx.append(p.x); _by.append(p.y); _bz.append(p.z)
        _bw.append(R["hw"] + R["shelf"]); _bf.append(R["fade"])
for P in PADS:
    _bx.append(P["c"].x); _by.append(P["c"].y); _bz.append(P["c"].z)
    _bw.append(P["r"] + 6); _bf.append(18.0)
BX, BY, BZ, BW, BF = (np.array(a, np.float64) for a in (_bx, _by, _bz, _bw, _bf))
_RX = np.array([p.x for R in RIBBONS for p in R["pts"]] + [P["c"].x for P in PADS])
_RY = np.array([p.y for R in RIBBONS for p in R["pts"]] + [P["c"].y for P in PADS])
_RW = np.array([R["hw"] for R in RIBBONS for p in R["pts"]] + [P["r"] for P in PADS])


def road_clear(x, y, m):
    """(x, y) her dış yoldan ve meydandan en az m uzakta mı"""
    return bool(np.all(np.hypot(_RX - x, _RY - y) - _RW > m))


def terrain_h(x, y):
    n = ground_nat(x, y)
    if rect_dist(x, y, CR) <= 0.5 or any(rect_dist(x, y, P) <= 1.0 for P in PLAZAS):
        return n
    d = np.hypot(BX - x, BY - y) - BW
    w = 1 - np.clip(d / BF, 0, 1)
    w = w * w * (3 - 2 * w)
    W = float(w.max())
    if W <= 0:
        return n
    k = w ** 6
    target = float((k * BZ).sum() / k.sum()) - 0.15
    return n + (target - n) * W

def axis_k():
    """Altay sık (10 m), geçit 16 m, Körfez ve kıyı 12 m; dışarı doğru seyrelir."""
    a = axis(CR[0] - 90, CR[2] + 90, 10.0, 2600)
    left = [x for x in a if x < CR[0] - 90]
    mid = [x for x in a if CR[0] - 90 <= x <= CR[2] + 90]
    x = mid[-1]
    while x < KCR[0] - 60:
        x = min(KCR[0] - 60, x + 16.0)
        mid.append(x)
    while x < KL.COAST + 160:
        x = min(KL.COAST + 160, x + 12.0)
        mid.append(x)
    st = 12.0
    while x < KL.COAST + 2600:
        st *= 1.18
        x += st
        mid.append(x)
    return left + mid


AX = axis_k()
AY = axis(CR[1] - 330, CR[3] + 150, 10.0, 2600)
terr = Builder()
tb = terr.bm
# Yol örtme sınırı: ızgara 10 m; düğümler arası üçgen yol kenarının üstüne
# taşmasın diye yola yakın düğümler yol yüzeyinin altında tutulur. Sınır
# yoldan uzaklaştıkça gevşer (eğimli yarma), virajın üst kolunun altı açılmaz.
_CAPS = []  # (xs, ys, zs, hw) her yol için; meydanlar tek noktalı
for R in RIBBONS:
    if R["kind"] == "pier":
        continue  # köprü dahil: köprü başlarındaki kıyı da altta kalsın
    _CAPS.append(tuple(np.array(a, np.float64) for a in
                       ([p.x for p in R["pts"]], [p.y for p in R["pts"]], [p.z for p in R["pts"]], [R["hw"]] * len(R["pts"]))))
for P in PADS:
    _CAPS.append(tuple(np.array([a], np.float64) for a in (P["c"].x, P["c"].y, P["c"].z, P["r"])))
CAP_R, CAP_DROP, CAP_SLOPE = 16.0, 0.35, 0.12


def road_cap(x, y, z):
    """Her yol kolunda yalnız en yakın noktanın yüksekliği sınır olur (yokuşta
    gerideki alçak örnekler kenarı çökertmesin); virajın iki kolu ayrı yerel
    en yakın noktalardır."""
    for xs, ys, zs, ws in _CAPS:
        d = np.hypot(xs - x, ys - y) - ws
        if d.min() >= CAP_R:
            continue
        if len(d) == 1:
            idx = [0]
        else:
            dl = np.concatenate(([np.inf], d[:-1]))
            dr = np.concatenate((d[1:], [np.inf]))
            idx = np.nonzero((d <= dl) & (d <= dr) & (d < CAP_R))[0]
        for k in idx:
            dm = d[k]
            # ilk 4 m sıkı, 10 m'ye kadar yumuşak, sonra hızla gevşer
            slack = CAP_SLOPE * min(max(dm - 4.0, 0), 6.0) + 0.6 * max(dm - 10.0, 0)
            z = min(z, zs[k] - CAP_DROP + slack)
    return z


H = [[road_cap(x, y, terrain_h(x, y)) for x in AX] for y in AY]
VG = [[tb.verts.new((x, y, H[j][i])) for i, x in enumerate(AX)] for j, y in enumerate(AY)]
tree_spots = []
for j in range(len(AY) - 1):
    for i in range(len(AX) - 1):
        xs, ys = (AX[i], AX[i + 1]), (AY[j], AY[j + 1])
        if xs[0] >= CR[0] + 1 and xs[1] <= CR[2] - 1 and ys[0] >= CR[1] + 1 and ys[1] <= CR[3] - 1:
            continue  # şehrin altı görünmez
        if xs[0] >= KCR[0] + 1 and xs[1] <= KCR[2] - 1 and ys[0] >= KCR[1] + 1 and ys[1] <= KCR[3] - 1:
            continue  # Körfez'in altı
        hs = (H[j][i], H[j][i + 1], H[j + 1][i + 1], H[j + 1][i])
        hm = sum(hs) / 4
        slope = (max(hs) - min(hs)) / max(xs[1] - xs[0], ys[1] - ys[0])
        cx, cy = (xs[0] + xs[1]) / 2, (ys[0] + ys[1]) / 2
        jit = mnoise.noise(V((cx / 90, cy / 90, 4.2))) * 40
        if (hm < WATER_Z + 1.2 and hm > -9) or (cx > KCR[2] - 2 and hm < 2.5):
            m = T_SAND  # göl kıyısı ve Körfez kumsalı
        elif hm > 235 + jit:
            m = T_SNOW
        elif slope > 0.85 or hm > 150 + jit:
            m = T_ROCK
        elif mnoise.noise(V((cx / 160, cy / 160, 8.0))) > 0.42:
            m = T_DRY
        else:
            m = T_GRASS
        f = tb.faces.new((VG[j][i], VG[j][i + 1], VG[j + 1][i + 1], VG[j + 1][i]))
        f.material_index = terr._mi(m)
        f.smooth = True
        d = rect_dist(cx, cy, CR)
        if (m is T_GRASS and 15 < d < 700 and slope < 0.6 and hm > WATER_Z + 2 and rect_dist(cx, cy, KCR) > 15
                and not any(rect_dist(cx, cy, P) < 6 for P in PLAZAS) and road_clear(cx, cy, 7) and not in_town(cx, cy, 12)):
            tree_spots.append((cx, cy, hm))
rng2 = random.Random(5)
rng2.shuffle(tree_spots)
for x, y, hm in tree_spots[:300]:
    x += rng2.uniform(-4, 4)
    y += rng2.uniform(-4, 4)
    if not road_clear(x, y, 5):
        rng.uniform(0, 1), rng.uniform(0, 1)  # atlanan ağacın rng çekimleri
        continue
    tree(x, y, rng2.uniform(1.1, 1.9), terrain_h(x, y) - 0.3)
terr.build("Terrain", parent=root, weighted=False)
wat = Builder()
# Tek su düzlemi: göl ve adayı çevreleyen deniz (karada arazinin altında kalır;
# web/src/sea.js gölgelendiricisi dalga, köpük ve derinliği çizer)
wat.poly([(-6500, -6500, WATER_Z), (6500, -6500, WATER_Z), (6500, 6500, WATER_Z), (-6500, 6500, WATER_Z)],
         [(0, 1, 2, 3)], WATER)
wat.build("Lake", parent=root, weighted=False)
# Ada sınırları (harita): karanın kapsadığı kutu
_land = [(AX[i], AY[j]) for j in range(len(AY)) for i in range(len(AX)) if H[j][i] > WATER_Z]
ISLE_BOX = (min(p[0] for p in _land), min(p[1] for p in _land), max(p[0] for p in _land), max(p[1] for p in _land))
print("ADA KUTUSU", [round(v) for v in ISLE_BOX])
print("ARAZI", len(AX), "x", len(AY), "AGAC", min(300, len(tree_spots)))


# ---------------- Dış yollar: gövde, korkuluk, köprü, meydanlar ----------------
def cobble_tex(name, size=256, seed=9):
    """Arnavut kaldırımı: şaşırtmalı sıralarda yuvarlak taşlar, koyu derz."""
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    cell = size // 8
    row = (yy // cell).astype(int)
    off = (row % 2) * (cell // 2)
    col = ((xx + off) // cell).astype(int) % 8
    fx = ((xx + off) % cell) / cell
    fy = (yy % cell) / cell
    ex, ey = np.abs(fx - 0.5) * 2, np.abs(fy - 0.5) * 2
    shape = 1 - np.clip(ex ** 3 + ey ** 3, 0, 1)
    tone = r.random((8, 8)).astype(np.float32)[row % 8, col]
    grain = r.random((size, size)).astype(np.float32)
    base = np.array([0.33, 0.30, 0.26], np.float32)
    stone = ((0.65 + 0.55 * tone) * (0.55 + 0.45 * np.sqrt(shape)) * (0.9 + 0.2 * grain))[..., None] * base
    mortar = np.array([0.07, 0.065, 0.06], np.float32) * (0.8 + 0.4 * grain[..., None])
    rgb = np.where((shape < 0.12)[..., None], mortar, stone)
    img = np.ones((size, size, 4), np.float32)
    img[..., :3] = rgb
    im = bpy.data.images.new(name, size, size, alpha=False)
    im.pixels.foreach_set(img.ravel())
    im.pack()
    return im


def plank_tex(name, size=128, seed=4):
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    pw = size // 8
    k = (xx // pw).astype(int)
    tone = r.random(8).astype(np.float32)[k]
    grain = (np.sin(yy * 0.35 + k * 3.1) * 0.5 + 0.5) * 0.15 + r.random((size, size)).astype(np.float32) * 0.1
    base = np.array([0.30, 0.19, 0.10], np.float32)
    rgb = ((0.75 + 0.4 * tone + grain)[..., None]) * base
    rgb = np.where(((xx % pw) < 1.5)[..., None], base * 0.25, rgb)
    img = np.ones((size, size, 4), np.float32)
    img[..., :3] = rgb
    im = bpy.data.images.new(name, size, size, alpha=False)
    im.pixels.foreach_set(img.ravel())
    im.pack()
    return im


COBBLE = tex_mat("Cobble", cobble_tex("cobble_tex"), 0.85)
DIRT_R = tex_mat("Dirt_Road", noise_tex("dirt_tex", 256, (0.25, 0.19, 0.12), 0.5, 7), 0.95)
WOOD = tex_mat("Pier_Wood", plank_tex("plank_tex"), 0.8)
STONE_W = mat("Stone_Wall", (0.46, 0.39, 0.29), rough=0.9)  # sarımsı Urfa taşı
GUARD = mat("Guardrail", (0.55, 0.56, 0.58), metal=0.8, rough=0.35)
CONC = mat("Bridge_Concrete", (0.36, 0.36, 0.35), rough=0.85)
BRONZE = mat("Bronze", (0.38, 0.24, 0.11), metal=0.9, rough=0.35)
BUMP_Y = mat("Bump_Yellow", (0.85, 0.62, 0.02), rough=0.6)
BUMP_K = mat("Bump_Black", (0.025, 0.025, 0.025), rough=0.6)
HOUSE_M = [mat(f"House_{i}", c, rough=0.85) for i, c in enumerate(
    [(0.74, 0.6, 0.36), (0.7, 0.47, 0.42), (0.5, 0.58, 0.66), (0.78, 0.76, 0.7), (0.6, 0.64, 0.43),
     (0.68, 0.52, 0.3)])]
WIN_D = mat("House_Window", (0.04, 0.05, 0.07), rough=0.2)
WIN_L = mat("House_Window_Lit", (1, 0.8, 0.5), emit=(1, 0.72, 0.38), strength=1.6)
TANK = mat("Water_Tank", (0.08, 0.1, 0.14), rough=0.5)
FLAG = mat("Flag_Yellow", (1, 0.8, 0.0), rough=0.7)
GOLD = mat("Gold", (0.95, 0.68, 0.22), metal=1.0, rough=0.22)
HAY = mat("Hay", (0.6, 0.47, 0.17), rough=0.95)
SURF_M = {"asphalt": ASPHALT, "bridge": ASPHALT, "cobble": COBBLE, "dirt": DIRT_R, "wood": WOOD}

xroad = Builder()
xprop = Builder()
houses = Builder()
Z = V((0, 0, 1))


def frames(pts):
    out = []
    for i in range(len(pts)):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        t = V((b.x - a.x, b.y - a.y, 0)).normalized()
        out.append((t, V((t.y, -t.x, 0))))  # (ileri, sağ)
    return out


def quad3(b, vs, m, scale=8.0, wall=False):
    bm = b.bm
    uv = bm.loops.layers.uv.verify()
    if wall:  # dik yüzey: iki yüzlü (göl tarafından da görünsün)
        quad3(b, vs[::-1], m, scale)
    f = bm.faces.new([bm.verts.new(v) for v in vs])
    f.normal_update()
    if not wall and f.normal.z < 0:
        f.normal_flip()
    f.material_index = b._mi(m)
    for loop in f.loops:
        loop[uv].uv = (loop.vert.co.x / scale, loop.vert.co.y / scale)


def ribbon_mesh(R):
    bm = xroad.bm
    uv = bm.loops.layers.uv.verify()
    pts, hw = R["pts"], R["hw"]
    F = frames(pts)
    s = cum_len(pts)
    i0 = R.get("from", 0)
    Lv, Rv = {}, {}
    for i in range(i0, len(pts)):
        p, (t, sd) = pts[i], F[i]
        Lv[i] = bm.verts.new((p.x - sd.x * hw, p.y - sd.y * hw, p.z + 0.03))
        Rv[i] = bm.verts.new((p.x + sd.x * hw, p.y + sd.y * hw, p.z + 0.03))
    for i in range(i0, len(pts) - 1):
        f = bm.faces.new((Lv[i], Rv[i], Rv[i + 1], Lv[i + 1]))
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
        sf = R["surf"][i]
        f.material_index = xroad._mi(SURF_M[sf])
        sc = {"wood": 3.0, "cobble": 4.0, "dirt": 6.0}.get(sf, 8.0)
        for loop in f.loops:
            v = loop.vert
            k = i if v in (Lv[i], Rv[i]) else i + 1
            u = 0.0 if v in (Lv[i], Lv[i + 1]) else 2 * hw
            loop[uv].uv = (u / sc, s[k] / sc)
    # kenar şevi: yol kenarından 2,5 m aşağı inen yüz; arazi yolun altında
    # alçaldığında (viraj kolları, yarma) yol havada asılı görünmesin
    for i in range(i0, len(pts) - 1):
        if R["surf"][i] in ("bridge", "wood"):
            continue
        sm = DIRT_R if R["surf"][i] == "dirt" else CONC
        for Ev, sg in ((Lv, -1), (Rv, 1)):
            a0, a1 = Ev[i].co, Ev[i + 1].co
            b0 = bm.verts.new((a0.x, a0.y, a0.z - 2.5))
            b1 = bm.verts.new((a1.x, a1.y, a1.z - 2.5))
            t0 = bm.verts.new(a0)
            t1 = bm.verts.new(a1)
            f = bm.faces.new((t0, t1, b1, b0))
            f.normal_update()
            sd = F[i][1] * sg
            if f.normal.x * sd.x + f.normal.y * sd.y < 0:
                f.normal_flip()
            f.material_index = xroad._mi(sm)
            for loop in f.loops:
                loop[uv].uv = (loop.vert.co.x / 4 + loop.vert.co.y / 4, loop.vert.co.z / 4)
    # orta kesik çizgi (asfaltta)
    for i in range(i0, len(pts) - 2, 4):
        if R["surf"][i] not in ("asphalt", "bridge") or R["hw"] < 4:
            continue
        a, b = pts[i], pts[i + 1] + (pts[i + 2] - pts[i + 1]) * 0.5
        t, sd = F[i]
        w = 0.08
        quad3(xroad, [(a.x - sd.x * w, a.y - sd.y * w, a.z + 0.045), (a.x + sd.x * w, a.y + sd.y * w, a.z + 0.045),
                      (b.x + sd.x * w, b.y + sd.y * w, b.z + 0.045), (b.x - sd.x * w, b.y - sd.y * w, b.z + 0.045)],
              PAINT_W)
    return F


def in_pad(p, m=0.0):
    return any(math.hypot(p.x - P["c"].x, p.y - P["c"].y) < P["r"] + m for P in PADS)


def lamp(p, z, toward=None):
    xprop.cyl((p.x, p.y, z), (p.x, p.y, z + 5.0), 0.08, 0.06, m=POLE, seg=8)
    q = V((p.x, p.y, z + 5.0)) + (toward * 0.9 if toward is not None else V((0, 0, 0)))
    xprop.cyl((p.x, p.y, z + 5.0), q, 0.04, m=POLE, seg=6)
    lamps.sphere(q - V((0, 0, 0.15)), 0.24, LAMP, seg=10, rings=6)


def posts_and_rails(R, F, sgn, off, kind, skip):
    """Yol kenarı: kind = rail (metal korkuluk), guard (bariyer), wall (taş duvar), fence (ahşap çit)"""
    pts = R["pts"]
    i0 = R.get("from", 0)
    step = 3
    for i in range(i0, len(pts) - 1, step):
        j = min(len(pts) - 1, i + step)
        a = pts[i] + F[i][1] * (sgn * off)
        b = pts[j] + F[j][1] * (sgn * off)
        if skip(pts[i]) or skip(pts[j]):
            continue
        if kind == "wall":
            xprop.cyl(a + Z * 0.3, b + Z * 0.3, 0.42, m=STONE_W, seg=4, caps=True, smooth=False)
            continue
        pm, ph, rm, rr, rz = {"rail": (RAIL, 1.05, RAIL, 0.03, (0.55, 1.0)),
                              "guard": (GUARD, 0.75, GUARD, 0.1, (0.6,)),
                              "fence": (BENCH, 1.1, BENCH, 0.05, (0.5, 0.95))}[kind]
        xprop.cyl(a, a + Z * ph, 0.05 if kind != "fence" else 0.07, m=pm, seg=6)
        for z in rz:
            xprop.cyl(a + Z * z, b + Z * z, rr, m=rm, seg=6)


# Koridorlar (dış halkadan geçen asfalt)
for (x0, y0, x1, y1), dy in EXIT_CORRS:
    if dy == "e":
        x0 = X1 + SW
    elif dy == "w":
        x1 = X0 - SW
    elif dy == 1:
        y0 = Y1 + SW
    else:
        y1 = Y0 - SW
    uv_quad(xroad, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], ASPHALT, 0.0)

LAKE_C = V((LAKE[0], LAKE[1], 0))
pier_root = RIBBONS[1]["pts"][0]
for R in RIBBONS:
    F = ribbon_mesh(R)
    pts, hw, kind = R["pts"], R["hw"], R["kind"]
    R["frames"] = F
    city_skip = lambda p: (rect_dist(p.x, p.y, CR) < 1.0 or rect_dist(p.x, p.y, KCR) < 1.0
                           or in_pad(p, 1.0) or in_junction(p))
    if kind == "lake":
        mid = len(pts) // 2
        lake_sgn = 1 if F[mid][1].dot(LAKE_C - pts[mid]) > 0 else -1
        R["lake_sgn"] = lake_sgn
        land = [k for k, sf in enumerate(R["surf"]) if sf != "bridge"]
        near_pier = lambda p: (V((p.x, p.y, 0)) - V((pier_root.x, pier_root.y, 0))).length < 4.0
        posts_and_rails(R, F, lake_sgn, hw + 0.35, "rail",
                        lambda p: city_skip(p) or near_pier(p) or R["surf"][pts.index(p)] == "bridge")
        for i in range(0, len(pts), 15):
            p = pts[i]
            if city_skip(p) or near_pier(p):
                continue
            if R["surf"][i] == "bridge":
                for sg in (-1, 1):
                    lamp(p + F[i][1] * (sg * (hw + 0.5)), p.z + 0.03, F[i][1] * (-sg))
            else:
                lamp(p + F[i][1] * (lake_sgn * (hw + 0.9)), p.z, F[i][1] * (-lake_sgn))
                if i % 30 == 0 and ls[i] > 60 and LL - ls[i] > 60:
                    q = p + F[i][1] * (-lake_sgn * (hw + 5))
                    tree(q.x, q.y, rngX.uniform(1.0, 1.4), p.z - 0.1, rngX)
        # rıhtım: göl yanında yoldan suya inen taş duvar
        for i in range(0, len(pts) - 1):
            p, q = pts[i], pts[i + 1]
            if R["surf"][i] == "bridge" or city_skip(p) or near_pier(p):
                continue
            a = p + F[i][1] * (lake_sgn * (hw + 0.55))
            b = q + F[i + 1][1] * (lake_sgn * (hw + 0.55))
            quad3(xprop, [(a.x, a.y, a.z + 0.25), (b.x, b.y, b.z + 0.25), (b.x, b.y, WATER_Z - 1.5),
                          (a.x, a.y, WATER_Z - 1.5)], STONE_W, 3.0, wall=True)
            quad3(xprop, [(p.x + F[i][1].x * lake_sgn * hw, p.y + F[i][1].y * lake_sgn * hw, p.z + 0.25),
                          (q.x + F[i + 1][1].x * lake_sgn * hw, q.y + F[i + 1][1].y * lake_sgn * hw, q.z + 0.25),
                          (b.x, b.y, b.z + 0.25), (a.x, a.y, a.z + 0.25)], STONE_W, 3.0)
        # köprü: tabliye, ayaklar, iki yanda korkuluk
        for i in range(len(pts) - 1):
            if R["surf"][i] != "bridge":
                continue
            a, b = pts[i], pts[i + 1]
            t = F[i][0]
            rot = Matrix.Rotation(math.atan2(t.y, t.x), 4, "Z")
            c = (a + b) / 2
            xprop.box(c - Z * 0.4, ((b - a).length + 0.05, 2 * hw + 0.8, 0.8), CONC, rot=rot)
            for sg in (-1, 1):
                q0, q1 = a + F[i][1] * (sg * (hw + 0.3)), b + F[i + 1][1] * (sg * (hw + 0.3))
                xprop.box((q0 + q1) / 2 + Z * 0.25, ((b - a).length + 0.05, 0.35, 0.5), CONC, rot=rot)
                for z in (0.75, 1.05):
                    xprop.cyl(q0 + Z * z, q1 + Z * z, 0.035, m=RAIL, seg=6)
                if i % 3 == 0:
                    xprop.cyl(q0 + Z * 0.5, q0 + Z * 1.05, 0.04, m=RAIL, seg=6)
            if i % 7 == 0:
                for sg in (-1, 1):
                    q = a + F[i][1] * (sg * (hw - 1.2))
                    xprop.cyl((q.x, q.y, WATER_Z - 5), (q.x, q.y, a.z - 0.7), 0.55, m=CONC, seg=12)
    elif kind == "pier":
        i0 = R["from"]
        for i in range(i0, len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            t = F[i][0]
            rot = Matrix.Rotation(math.atan2(t.y, t.x), 4, "Z")
            xprop.box((a + b) / 2 - Z * 0.12, ((b - a).length + 0.02, 2 * hw + 0.3, 0.25), BENCH, rot=rot)
            if i % 3 == 0:
                for sg in (-1, 1):
                    q = a + F[i][1] * (sg * (hw + 0.05))
                    xprop.cyl((q.x, q.y, WATER_Z - 3), (q.x, q.y, a.z - 0.1), 0.16, m=TRUNK, seg=8)
        posts_and_rails(R, F, 1, hw + 0.1, "rail", lambda p: pts.index(p) < i0 + 1)
        posts_and_rails(R, F, -1, hw + 0.1, "rail", lambda p: pts.index(p) < i0 + 1)
        e = pts[-1]
        t, sd = F[-1]
        for z in (0.55, 1.0):
            xprop.cyl(e + t * 0.1 - sd * hw + Z * z, e + t * 0.1 + sd * hw + Z * z, 0.03, m=RAIL, seg=6)
        for sg in (-1, 1):
            lamp(e + sd * (sg * (hw + 0.1)), e.z, sd * (-sg))
    elif kind == "town":
        for sg in (-1, 1):
            posts_and_rails(R, F, sg, hw + 0.4, "guard",
                            lambda p: city_skip(p) or R["surf"][pts.index(p)] == "cobble" or in_town(p.x, p.y, -8))
        for i in range(10, len(pts), 24):
            p = pts[i]
            if not city_skip(p) and R["surf"][i] != "cobble":
                sg = 1 if (i // 24) % 2 else -1
                lamp(p + F[i][1] * (sg * (hw + 1.0)), p.z, F[i][1] * (-sg))
    else:
        for sg in (-1, 1):
            if kind in ("dirt", "village"):
                posts_and_rails(R, F, sg, hw + 0.3, "fence", city_skip)
            else:
                posts_and_rails(R, F, sg, hw + 0.4, "guard",
                                lambda p: city_skip(p) or R["surf"][pts.index(p)] == "cobble")
                posts_and_rails(R, F, sg, hw + 0.5, "wall",
                                lambda p: city_skip(p) or R["surf"][pts.index(p)] != "cobble")
        if kind in ("hill", "village"):
            for i in range(10, len(pts), 22):
                p = pts[i]
                if not city_skip(p):
                    sg = 1 if (i // 22) % 2 else -1
                    lamp(p + F[i][1] * (sg * (hw + 1.0)), p.z, F[i][1] * (-sg))

# ---- Meydanlar: Tepe Meydanı (göbek + heykel) ve Yayla ----
def disc(b, c, r, z, m, n=48):
    bm = b.bm
    uv = bm.loops.layers.uv.verify()
    ring = [bm.verts.new((c.x + math.cos(2 * math.pi * k / n) * r, c.y + math.sin(2 * math.pi * k / n) * r, z))
            for k in range(n)]
    f = bm.faces.new(ring)
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    f.material_index = b._mi(m)
    for loop in f.loops:
        loop[uv].uv = (loop.vert.co.x / 4.0, loop.vert.co.y / 4.0)


def pad_openings(P):
    out = []
    cx, cy, r = P["c"].x, P["c"].y, P["r"]
    for R in RIBBONS:
        for pts in (R["pts"], R["pts"][::-1]):
            p = pts[0]
            if math.hypot(p.x - cx, p.y - cy) >= r + 4:
                continue
            # yol meydanın ortasında bitiyorsa (köy yolları) yön, yolun çemberi
            # kestiği yerden alınır; yoksa atan2(0, 0) = 0 yanlış yönü verir
            if math.hypot(p.x - cx, p.y - cy) < r * 0.5:
                p = next((q for q in pts if math.hypot(q.x - cx, q.y - cy) > r), pts[-1])
            out.append((math.atan2(p.y - cy, p.x - cx), math.asin(min(1, (R["hw"] + 1.2) / r))))
    return out


ROOF_T = mat("Roof_Tile", (0.5, 0.17, 0.08), rough=0.8)
MOSQUE = mat("Mosque_White", (0.82, 0.8, 0.74), rough=0.7)
DOME = mat("Dome_Lead", (0.32, 0.36, 0.4), metal=0.6, rough=0.4)


def village_square(P, avoid=None):
    """Köy meydanı: Arnavut kaldırımı, ortada çeşme, kahvehane, çevrede kiremit çatılı evler"""
    c, r, z = V((P["c"].x, P["c"].y, 0)), P["r"], P["c"].z
    disc(xroad, c, r, z + 0.03, COBBLE)
    opens = pad_openings(P)
    blocked = lambda a, m=0.0: any(abs(math.atan2(math.sin(a - oa), math.cos(a - oa))) < ow + m for oa, ow in opens)
    # çeşme: taş ayna, iki lüle, yalak
    xprop.box(c + Z * (z + 1.0), (1.6, 0.7, 2.0), STONE_W)
    xprop.box(c + V((0, 0, z + 2.1)), (1.9, 0.9, 0.22), STONE_W)
    xprop.box(c + V((0, -0.85, z + 0.3)), (1.8, 1.0, 0.6), STONE_W)
    for sx in (-0.4, 0.4):
        xprop.cyl(c + V((sx, -0.35, z + 1.0)), c + V((sx, -0.6, z + 0.95)), 0.03, m=RAIL, seg=6)
    SOLIDS.append(((c.x - 1.1, c.y - 1.5, c.x + 1.1, c.y + 0.5), [0, 0, 0, 0]))
    # kahvehane: meydan kenarında, tenteli; önünde masalar
    far = lambda a, b, m: b is None or abs(math.atan2(math.sin(a - b), math.cos(a - b))) > m
    ka = next(a for a in (math.radians(d_) for d_ in range(200, 560, 20)) if not blocked(a, 0.5) and far(a, avoid, 0.9))
    kd = V((math.cos(ka), math.sin(ka), 0))
    kc = c + kd * (r - 4.0)
    krot = Matrix.Rotation(ka + math.pi / 2, 4, "Z")
    xprop.box(kc + Z * (z + 1.4), (5.0, 3.6, 2.8), KIOSK, rot=krot)
    xprop.box(kc + Z * (z + 2.9), (5.6, 4.2, 0.2), ROOF_T, rot=krot)
    for k in range(10):
        o = (k - 4.5) * 0.52
        sd = V((-kd.y, kd.x, 0))
        xprop.box(kc - kd * 2.4 + sd * o + Z * (z + 2.5), (0.52, 1.2, 0.06), AWN_R if k % 2 else AWN_W,
                  rot=Matrix.Rotation(ka, 4, "Z") @ Matrix.Rotation(0.35, 4, "Y"))
    SOLIDS.append(((kc.x - 2.6, kc.y - 2.6, kc.x + 2.6, kc.y + 2.6), [0, 0, 0, 0]))
    for k in (-1, 1):
        tp = kc - kd * 5.0 + V((-kd.y, kd.x, 0)) * (k * 2.0)
        xprop.cyl(tp + Z * z, tp + Z * (z + 0.7), 0.05, m=RAIL, seg=6)
        xprop.cyl(tp + Z * (z + 0.7), tp + Z * (z + 0.74), 0.4, m=BENCH, seg=12)
    P["kiosk"] = kc - kd * 1.0
    P["kdir"] = -kd
    # evler: meydanın çevresinde, meydana bakar; yol ağızları boş
    n = 0
    for k in range(14):
        a = 2 * math.pi * k / 14 + rngV.uniform(-0.08, 0.08)
        if blocked(a, 0.25) or abs(math.atan2(math.sin(a - ka), math.cos(a - ka))) < 0.45 or not far(a, avoid, 0.75):
            continue
        d = V((math.cos(a), math.sin(a), 0))
        hc = c + d * (r + rngV.uniform(8.0, 11.0))
        if not road_clear(hc.x, hc.y, 6.5):
            continue
        w, dd = rngV.uniform(7, 9.5), rngV.uniform(6, 7.5)
        fl = rngV.choice((1, 1, 2))
        base, top = z - 3.0, z + 3.0 * fl + 0.2
        rot = Matrix.Rotation(a + math.pi / 2, 4, "Z")
        t = V((-d.y, d.x, 0))
        houses.box(V((hc.x, hc.y, (base + top) / 2)), (w, dd, top - base), rngV.choice(HOUSE_M), rot=rot)
        # kiremit çatı (kırma): dört eteği ve mahya
        ex = 0.45
        cs = [hc + t * (sx * (w / 2 + ex)) + d * (sy * (dd / 2 + ex)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        rh = 1.9
        m0, m1 = hc - t * (w / 2 - dd / 2), hc + t * (w / 2 - dd / 2)
        vs = [(q.x, q.y, top) for q in cs] + [(m0.x, m0.y, top + rh), (m1.x, m1.y, top + rh)]
        houses.poly(vs, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], ROOF_T)
        face = -d
        for f in range(fl):
            for u in (-w / 4, w / 4):
                q = hc + t * u + face * (dd / 2 + 0.03)
                houses.box(V((q.x, q.y, z + 3 * f + 1.6)), (1.0, 0.08, 1.1),
                           WIN_L if rngV.random() < 0.35 else WIN_D, rot=rot)
        q = hc + face * (dd / 2 + 0.03)
        houses.box(V((q.x, q.y, z + 1.05)), (0.95, 0.08, 2.1), TRUNK, rot=rot)
        rr = max(w, dd) / 2 + 0.4
        WALLS.append((hc.x - rr, hc.y - rr, hc.x + rr, hc.y + rr))
        n += 1
    # meydan ağaçları (çınar) ve dış halkada meyve ağaçları
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        if blocked(a, 0.3) or abs(math.atan2(math.sin(a - ka), math.cos(a - ka))) < 0.5:
            continue
        q = c + V((math.cos(a), math.sin(a), 0)) * (r - 3.0)
        tree(q.x, q.y, rngV.uniform(1.3, 1.7), z, rngV)
    for k in range(10):
        a = rngV.uniform(0, 2 * math.pi)
        q = c + V((math.cos(a), math.sin(a), 0)) * (r + rngV.uniform(22, 34))
        if road_clear(q.x, q.y, 5) and all(not (w_[0] - 2 < q.x < w_[2] + 2 and w_[1] - 2 < q.y < w_[3] + 2) for w_ in WALLS[-20:]):
            tree(q.x, q.y, rngV.uniform(0.9, 1.3), terrain_h(q.x, q.y) - 0.2, rngV)
    return n


def mosque(c, z, a):
    """Köy camisi: kare harim, kurşun kubbe, tek şerefeli minare (a: meydana bakış)"""
    d = V((math.cos(a), math.sin(a), 0))
    t = V((-d.y, d.x, 0))
    rot = Matrix.Rotation(a + math.pi / 2, 4, "Z")
    houses.box(V((c.x, c.y, z + 2.0)), (11, 11, 10), MOSQUE, rot=rot)
    houses.cyl(c + Z * (z + 7.0), c + Z * (z + 7.6), 4.6, m=MOSQUE, seg=24)
    houses.sphere(c + Z * (z + 7.6), 4.4, DOME, seg=24, rings=12, sc=(1, 1, 0.75))
    houses.cyl(c + Z * (z + 10.9), c + Z * (z + 12.0), 0.06, m=GOLD, seg=6)  # alem
    houses.sphere(c + Z * (z + 11.4), 0.18, GOLD, seg=8, rings=6)
    mp = c + t * 6.8 + d * 4.0
    houses.cyl(mp + Z * (z - 2), mp + Z * (z + 3), 1.1, m=MOSQUE, seg=8)  # kaide
    houses.cyl(mp + Z * (z + 3), mp + Z * (z + 19), 0.85, 0.8, m=MOSQUE, seg=16)  # gövde
    houses.cyl(mp + Z * (z + 15.5), mp + Z * (z + 15.9), 1.35, m=MOSQUE, seg=16)  # şerefe
    for k in range(16):
        aa = 2 * math.pi * k / 16
        q = mp + V((math.cos(aa), math.sin(aa), 0)) * 1.3
        houses.cyl(q + Z * (z + 15.9), q + Z * (z + 16.7), 0.03, m=RAIL, seg=4)
    houses.cyl(mp + Z * (z + 19), mp + Z * (z + 24), 0.82, 0.02, m=DOME, seg=16)  # külah
    houses.sphere(mp + Z * (z + 24.2), 0.15, GOLD, seg=8, rings=6)
    r_ = 6.2
    WALLS.append((c.x - r_, c.y - r_, c.x + r_, c.y + r_))
    WALLS.append((mp.x - 1.3, mp.y - 1.3, mp.x + 1.3, mp.y + 1.3))



# ---- Kasaba binaları: çarşı caddesinde dükkânlı evler, meydanda saat kulesi, cami, kahvehane ----
rngT = random.Random(1923)
CLOCK = mat("Clock_Face", (0.92, 0.9, 0.82), emit=(1, 0.95, 0.8), strength=0.6)
SHOP_GLASS = mat("Shop_Glass", (0.12, 0.16, 0.2), emit=(1, 0.8, 0.5), strength=0.35, rough=0.15)
AWN_C = [AWN_R, AWN_W, mat("Awning_Green", (0.08, 0.35, 0.16), rough=0.6), mat("Awning_Blue", (0.06, 0.2, 0.5), rough=0.6),
         mat("Awning_Yellow", (0.75, 0.55, 0.05), rough=0.6)]
TOWN_HOUSES = 0


def town_house(hc, face, w, dd, fl, z, shop=False):
    """Kırma çatılı ev; face: cephenin baktığı birim yön. shop: zemin katta vitrin + tente + tabela."""
    global TOWN_HOUSES
    d = -face
    t = V((-d.y, d.x, 0))
    rot = Matrix.Rotation(math.atan2(d.y, d.x) + math.pi / 2, 4, "Z")
    base, top = z - 3.0, z + 3.0 * fl + 0.3
    houses.box(V((hc.x, hc.y, (base + top) / 2)), (w, dd, top - base), rngT.choice(HOUSE_M), rot=rot)
    ex = 0.5
    cs = [hc + t * (sx * (w / 2 + ex)) + d * (sy * (dd / 2 + ex)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    rh = 2.0
    m0, m1 = hc - t * max(0.3, w / 2 - dd / 2), hc + t * max(0.3, w / 2 - dd / 2)
    vs = [(q.x, q.y, top) for q in cs] + [(m0.x, m0.y, top + rh), (m1.x, m1.y, top + rh)]
    houses.poly(vs, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], ROOF_T)
    f0 = 1 if shop else 0
    if shop:
        q = hc + face * (dd / 2 + 0.04)
        houses.box(V((q.x, q.y, z + 1.4)), (w - 1.6, 0.08, 2.5), SHOP_GLASS, rot=rot)
        aw = rngT.choice(AWN_C)
        a_ = hc + face * (dd / 2 + 0.9)
        houses.box(V((a_.x, a_.y, z + 3.0)), (w - 1.0, 1.8, 0.08), aw, rot=rot @ Matrix.Rotation(-0.3, 4, "X"))
        if rngT.random() < 0.6:
            s_ = hc + face * (dd / 2 + 0.12)
            houses.box(V((s_.x, s_.y, z + 3.75)), (min(4.5, w - 2), 0.12, 0.7), rngT.choice(NEONS), rot=rot)
    for f in range(f0, fl):
        for u in ((-w / 4, w / 4) if w > 7 else (0,)):
            q = hc + t * u + face * (dd / 2 + 0.03)
            houses.box(V((q.x, q.y, z + 3 * f + 1.6)), (1.1, 0.08, 1.3), WIN_L if rngT.random() < 0.35 else WIN_D, rot=rot)
        if f >= 1 and rngT.random() < 0.4:  # cumba / balkon
            q = hc + face * (dd / 2 + 0.6)
            houses.box(V((q.x, q.y, z + 3 * f + 0.2)), (w * 0.45, 1.2, 0.15), STONE_W, rot=rot)
    if not shop:
        q = hc + face * (dd / 2 + 0.03)
        houses.box(V((q.x, q.y, z + 1.05)), (0.95, 0.08, 2.1), TRUNK, rot=rot)
    # çarpışma: eksene yakın yönde tam kutu, çapraz yönde içteki kare
    if abs(d.x) > 0.93 or abs(d.y) > 0.93:
        hx, hy = (dd / 2, w / 2) if abs(d.x) > abs(d.y) else (w / 2, dd / 2)
    else:
        hx = hy = min(w, dd) * 0.35
    WALLS.append((hc.x - hx, hc.y - hy, hc.x + hx, hc.y + hy))
    TOWN_HOUSES += 1


def clock_tower(c, z, face_a):
    xprop.box(c + Z * (z + 0.4), (4.2, 4.2, 0.8), STONE_W)
    xprop.box(c + Z * (z + 7.0), (3.0, 3.0, 13.0), STONE_W)
    xprop.box(c + Z * (z + 13.7), (3.6, 3.6, 0.4), STONE_W)
    for k in range(4):
        a = face_a + k * math.pi / 2
        d = V((math.cos(a), math.sin(a), 0))
        q = c + d * 1.52 + Z * (z + 11.6)
        rot = Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
        xprop.cyl(q - d * 0.04, q + d * 0.06, 1.0, m=CLOCK, seg=20)
        sd = V((-d.y, d.x, 0))
        xprop.cyl(q + d * 0.08, q + d * 0.08 + Z * 0.75, 0.05, m=TRUNK, seg=4)  # yelkovan (12)
        xprop.cyl(q + d * 0.08, q + d * 0.08 + sd * 0.5 - Z * 0.1, 0.06, m=TRUNK, seg=4)  # akrep
    xprop.cyl(c + Z * (z + 13.9), c + Z * (z + 17.2), 2.5, 0.05, m=ROOF_T, seg=4)  # piramit çatı
    xprop.sphere(c + Z * (z + 17.25), 0.16, GOLD, seg=8, rings=6)
    WALLS.append((c.x - 2.2, c.y - 2.2, c.x + 2.2, c.y + 2.2))


def town_build(P):
    T = next(T_ for T_ in TOWNS if T_["name"] == P["name"])
    c, r, z = V((P["c"].x, P["c"].y, 0)), P["r"], P["c"].z
    e = T["e"]
    disc(xroad, c, r, z + 0.03, COBBLE)
    ma = math.atan2(e.y, e.x)  # meydanın caddeye karşı yanı: cami
    opens = pad_openings(P)
    blocked = lambda a, m=0.0: any(abs(math.atan2(math.sin(a - oa), math.cos(a - oa))) < ow + m for oa, ow in opens)
    ang = lambda a, b: abs(math.atan2(math.sin(a - b), math.cos(a - b)))
    clock_tower(c, z, ma)
    mosque(c + V((math.cos(ma), math.sin(ma), 0)) * (r + 17), z, ma + math.pi)
    # meydan ağaçları, banklar ve lambalar
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        if blocked(a, 0.25) or ang(a, ma) < 0.35:
            continue
        d = V((math.cos(a), math.sin(a), 0))
        if k % 2:
            q = c + d * (r - 4.0)
            tree(q.x, q.y, rngT.uniform(1.4, 1.8), z, rngT)
        else:
            lamp(c + d * (r - 1.0), z, -d)
            bp = c + d * (r - 6.0)
            brot = Matrix.Rotation(a, 4, "Z")
            xprop.box(bp + Z * (z + 0.45), (0.45, 2.0, 0.08), BENCH, rot=brot)
            xprop.box(bp + Z * (z + 0.75) + d * 0.22, (0.06, 2.0, 0.35), BENCH, rot=brot)
    # meydanı çevreleyen dükkânlı evler (cadde ve cami yanı boş)
    for k in range(16):
        a = 2 * math.pi * k / 16
        if blocked(a, 0.3) or ang(a, ma) < 0.55:
            continue
        d = V((math.cos(a), math.sin(a), 0))
        hc = c + d * (r + 8.5)
        town_house(hc, -d, rngT.uniform(8.5, 10), rngT.uniform(8, 9.5), rngT.choice((2, 2, 3)), z, shop=True)
    # çarşı caddesi: iki yanda dükkânlı evler, kaldırım ve lambalar
    R = T["ribbon"]
    pts, F = R["pts"], R["frames"]
    ss = cum_len(pts)
    s0, s1 = T["s_gate"] + 6, ss[-1] - r - 6
    hw = R["hw"]
    s_ = s0
    n_lamp = 0
    while s_ < s1:
        i = min(range(len(pts)), key=lambda k: abs(ss[k] - s_))
        p, (tv, sd) = pts[i], F[i]
        for sg in (-1, 1):
            side = sd * sg
            w = rngT.uniform(9.5, 11.0)
            dd = rngT.uniform(8.5, 10)
            hc = p + side * (hw + 2.8 + dd / 2)
            hc.z = 0
            town_house(hc, -side, w, dd, rngT.choice((2, 2, 3)), p.z, shop=rngT.random() < 0.8)
            # kaldırım şeridi (yol kenarından cepheye)
            k_ = p + side * (hw + 1.4)
            xprop.box(V((k_.x, k_.y, p.z + 0.08)), (12.0, 2.8, 0.16), PAVE,
                      rot=Matrix.Rotation(math.atan2(tv.y, tv.x), 4, "Z"))
            if n_lamp % 2 == 0:
                lamp(p + side * (hw + 0.7), p.z + 0.16, -side)
        n_lamp += 1
        s_ += 12.0
    # arka sokaklarda dağınık evler (kasaba düzlüğünün içinde)
    px, py, pr = T["plat"]
    placed = []
    for _ in range(90):
        if len(placed) >= 14:
            break
        a = rngT.uniform(0, 2 * math.pi)
        q = V((px + math.cos(a) * rngT.uniform(20, pr - 8), py + math.sin(a) * rngT.uniform(20, pr - 8), 0))
        if not road_clear(q.x, q.y, 17) or (q - c).length < r + 34 or any((q - o).length < 15 for o in placed):
            continue
        if (q - (c + V((math.cos(ma), math.sin(ma), 0)) * (r + 17))).length < 16:
            continue  # cami
        placed.append(q)
        face = (c - q).normalized()
        town_house(q, face, rngT.uniform(7, 9), rngT.uniform(6, 7.5), rngT.choice((1, 2, 2)), terrain_h(q.x, q.y), shop=False)
    for _ in range(14):  # bahçe ağaçları
        a = rngT.uniform(0, 2 * math.pi)
        q = V((px + math.cos(a) * rngT.uniform(15, pr + 20), py + math.sin(a) * rngT.uniform(15, pr + 20), 0))
        if road_clear(q.x, q.y, 6) and all((q - o).length > 7 for o in placed) and (q - c).length > r + 28:
            tree(q.x, q.y, rngT.uniform(1.0, 1.5), terrain_h(q.x, q.y) - 0.2, rngT)
    P["kiosk"] = c + V((math.cos(ma + math.pi / 2), math.sin(ma + math.pi / 2), 0)) * (r - 5)
    T["mosque"] = c + V((math.cos(ma), math.sin(ma), 0)) * (r + 17)
    print("KASABA", T["name"], "EV", TOWN_HOUSES, "Z", round(z, 1))


# ---- Körfez plajı: şemsiyeler, şezlonglar, güneşlenenler, cankurtaran kulesi, voleybol filesi, deniz feneri ----
rngB = random.Random(1950)
SKIN = [mat(f"Skin_{i}", c, rough=0.6) for i, c in enumerate(((0.62, 0.42, 0.3), (0.45, 0.3, 0.2), (0.7, 0.52, 0.4)))]
TOWEL = [mat(f"Towel_{i}", c, rough=0.9) for i, c in enumerate(((0.85, 0.2, 0.25), (0.1, 0.45, 0.75), (0.95, 0.75, 0.1),
                                                                  (0.2, 0.65, 0.45), (0.9, 0.9, 0.88)))]
LIFE_R = mat("Lifeguard_Red", (0.75, 0.08, 0.06), rough=0.6)
LH_W = mat("Lighthouse_White", (0.88, 0.87, 0.84), rough=0.6)
LH_GLASS = mat("Lighthouse_Lamp", (1, 0.9, 0.6), emit=(1, 0.85, 0.5), strength=4.0)
BEACH = {"umbrellas": [], "people": 0}


def sand_x(y):
    """Kumsalın kuru şeridi: düzlüğün kenarından suya kadar (x0, x1)"""
    x0 = KCR[2] + 3.0
    x = x0
    while x < KCR[2] + 80 and terrain_h(x, y) > WATER_Z + 1.0:
        x += 1.0
    return x0, x


def beach_build():
    y = BEACH_Y0 + 6
    while y < BEACH_Y1 - 6:
        if abs(y - KPIER_Y) < 9 or abs(y - (KL.BLVD_Y + 40)) < 12 or abs(y - (KL.BLVD_Y + 150)) < 12:
            y += 10
            continue
        x0, x1 = sand_x(y)
        if x1 - x0 < 9:
            y += 10
            continue
        for row, fx in enumerate((0.32, 0.68)):
            x = x0 + (x1 - x0) * fx + rngB.uniform(-1, 1)
            yy = y + (row * 4.5) + rngB.uniform(-1, 1)
            z = terrain_h(x, yy) + 0.02
            col = rngB.choice(AWN_C)
            xprop.cyl((x, yy, z - 0.3), (x, yy, z + 2.3), 0.04, m=POLE, seg=6)
            xprop.cyl((x, yy, z + 2.05), (x, yy, z + 2.6), 1.45, 0.06, m=col, seg=10)
            BEACH["umbrellas"].append((x, yy))
            for sx in (-0.75, 0.75):  # iki şezlong: başı karaya
                bx = x + 0.6
                xprop.box((bx, yy + sx, z + 0.32), (1.9, 0.62, 0.06), AWN_W)
                xprop.box((bx - 0.98, yy + sx, z + 0.5), (0.35, 0.62, 0.06), AWN_W,
                          rot=Matrix.Rotation(0.6, 4, "Y"))
                for lx in (-0.8, 0.8):
                    xprop.cyl((bx + lx, yy + sx, z), (bx + lx, yy + sx, z + 0.3), 0.025, m=RAIL, seg=4)
                if rngB.random() < 0.45:  # şezlongda güneşlenen
                    sk = rngB.choice(SKIN)
                    xprop.cyl((bx - 0.75, yy + sx, z + 0.48), (bx + 0.45, yy + sx, z + 0.43), 0.17, 0.12, m=sk, seg=8)
                    xprop.box((bx - 0.25, yy + sx, z + 0.45), (0.45, 0.36, 0.14), rngB.choice(TOWEL))  # mayo
                    xprop.sphere((bx - 0.98, yy + sx, z + 0.66), 0.12, sk, seg=8, rings=6)
                    xprop.cyl((bx + 0.45, yy + sx - 0.07, z + 0.42), (bx + 0.95, yy + sx - 0.07, z + 0.4), 0.05, m=sk, seg=6)
                    xprop.cyl((bx + 0.45, yy + sx + 0.07, z + 0.42), (bx + 0.95, yy + sx + 0.07, z + 0.4), 0.05, m=sk, seg=6)
                    BEACH["people"] += 1
            if rngB.random() < 0.35:  # kumda havlu üstünde
                tx, ty = x + rngB.uniform(2.5, 4), yy + rngB.uniform(-2, 2)
                tz = terrain_h(tx, ty) + 0.02
                xprop.box((tx, ty, tz + 0.01), (1.8, 0.9, 0.02), rngB.choice(TOWEL))
                sk = rngB.choice(SKIN)
                xprop.cyl((tx - 0.6, ty, tz + 0.13), (tx + 0.4, ty, tz + 0.12), 0.16, 0.12, m=sk, seg=8)
                xprop.sphere((tx - 0.8, ty, tz + 0.14), 0.12, sk, seg=8, rings=6)
                BEACH["people"] += 1
        y += rngB.uniform(9.5, 12)
    # cankurtaran kulesi
    ly = KL.BLVD_Y + 40
    x0, x1 = sand_x(ly)
    lx = (x0 + x1) / 2
    lz = terrain_h(lx, ly)
    for sx in (-0.9, 0.9):
        for sy in (-0.9, 0.9):
            xprop.cyl((lx + sx, ly + sy, lz - 0.3), (lx + sx * 0.8, ly + sy * 0.8, lz + 2.6), 0.07, m=BENCH, seg=6)
    xprop.box((lx, ly, lz + 2.65), (2.4, 2.4, 0.12), BENCH)
    xprop.box((lx, ly, lz + 3.5), (1.9, 1.9, 1.6), AWN_W)
    xprop.box((lx, ly, lz + 3.5), (1.94, 1.94, 0.35), LIFE_R)
    xprop.box((lx, ly, lz + 4.4), (2.5, 2.5, 0.15), LIFE_R)
    xprop.cyl((lx + 1.2, ly - 1.0, lz + 4.4), (lx + 1.2, ly - 1.0, lz + 6.4), 0.03, m=POLE, seg=4)
    xprop.box((lx + 1.2, ly - 0.6, lz + 6.1), (0.02, 0.7, 0.45), LIFE_R)  # bayrak
    for k in range(6):  # merdiven
        xprop.box((lx - 1.6 + k * 0.02, ly, lz + 0.3 + k * 0.42), (0.5, 0.9, 0.05), BENCH)
    # voleybol filesi
    vy = KL.BLVD_Y + 150
    x0, x1 = sand_x(vy)
    vx = (x0 + x1) / 2
    vz = terrain_h(vx, vy)
    for sy in (-4.6, 4.6):
        xprop.cyl((vx, vy + sy, vz - 0.3), (vx, vy + sy, vz + 2.5), 0.05, m=POLE, seg=6)
    xprop.box((vx, vy, vz + 2.1), (0.02, 9.2, 0.9), CHECK_B)
    xprop.box((vx, vy, vz + 2.55), (0.04, 9.2, 0.06), AWN_W)
    xprop.sphere((vx + 2.5, vy + 1.5, vz + 0.12), 0.11, AWN_W, seg=8, rings=6)
    # deniz feneri: koyun kuzey burnunda, kıyının hemen gerisinde
    best = None
    for fy in range(int(BEACH_Y1 + 70), int(BEACH_Y1 + 260), 6):
        x = KCR[2]
        while x < KCR[2] + 400 and terrain_h(x + 1, fy) > 1.2:
            x += 1.0
        if best is None or x > best[0]:
            best = (x, fy)
    fx, fy = best[0] - 9.0, best[1]
    fz = terrain_h(fx, fy)
    F_ = V((fx, fy, 0))
    xprop.cyl(F_ + Z * (fz - 1.0), F_ + Z * (fz + 1.2), 4.2, m=STONE_W, seg=16)
    xprop.cyl(F_ + Z * (fz + 1.2), F_ + Z * (fz + 21.0), 2.6, 1.7, m=LH_W, seg=20)
    for k in range(3):  # kırmızı kuşaklar
        z_ = fz + 4.0 + k * 5.8
        rr = 2.6 - (z_ - fz - 1.2) / 19.8 * 0.9
        xprop.cyl(F_ + Z * z_, F_ + Z * (z_ + 1.8), rr + 0.03, rr - 0.05, m=LIFE_R, seg=20)
    xprop.cyl(F_ + Z * (fz + 21.0), F_ + Z * (fz + 21.3), 2.4, m=CONC, seg=20)  # balkon
    for k in range(16):
        a = 2 * math.pi * k / 16
        q = F_ + V((math.cos(a), math.sin(a), 0)) * 2.3
        xprop.cyl(q + Z * (fz + 21.3), q + Z * (fz + 22.3), 0.03, m=RAIL, seg=4)
    xprop.cyl(F_ + Z * (fz + 21.3), F_ + Z * (fz + 23.6), 1.25, m=LH_GLASS, seg=12)  # fener odası
    xprop.cyl(F_ + Z * (fz + 23.6), F_ + Z * (fz + 25.0), 1.5, 0.15, m=LIFE_R, seg=12)
    xprop.sphere(F_ + Z * (fz + 25.1), 0.18, GOLD, seg=8, rings=6)
    WALLS.append((fx - 4.2, fy - 4.2, fx + 4.2, fy + 4.2))
    BEACH["lighthouse"] = (fx, fy, fz + 22.45)
    print("PLAJ semsiye", len(BEACH["umbrellas"]), "insan", BEACH["people"], "FENER", round(fx), round(fy), round(fz, 1))


beach_build()


SUMMIT_KIOSK = None
for P in PADS:
    c, r, z = V((P["c"].x, P["c"].y, 0)), P["r"], P["c"].z  # c düzlemde; yükseklik z ile eklenir
    if P["kind"] == "town":
        town_build(P)
        continue
    if P["kind"] == "village":
        ma = pad_openings(P)[0][0] + math.pi if P["name"] == "Pınarbaşı" else None
        nh = village_square(P, ma)
        if ma is not None:  # köy camisi: meydanın yola karşı yanında, meydana bakar
            mosque(c + V((math.cos(ma), math.sin(ma), 0)) * (r + 17), z, ma + math.pi)
        print("KOY", P["name"], "EV", nh, "Z", round(z, 1))
        continue
    disc(xroad, c, r, z + 0.03, PAVE if P["kind"] == "summit" else GRASS)
    opens = pad_openings(P)
    n = int(2 * math.pi * r / 3.0)
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        am = (a0 + a1) / 2
        if any(abs(math.atan2(math.sin(am - oa), math.cos(am - oa))) < ow for oa, ow in opens):
            continue
        q0 = c + V((math.cos(a0), math.sin(a0), 0)) * (r + 0.3)
        q1 = c + V((math.cos(a1), math.sin(a1), 0)) * (r + 0.3)
        q0.z = q1.z = z
        if P["kind"] == "summit":
            xprop.cyl(q0 + Z * 0.3, q1 + Z * 0.3, 0.4, m=STONE_W, seg=4, smooth=False)
            xprop.cyl(q0 + Z * 0.7, q0 + Z * 1.15, 0.035, m=RAIL, seg=6)
            xprop.cyl(q0 + Z * 1.15, q1 + Z * 1.15, 0.035, m=RAIL, seg=6)
        else:
            xprop.cyl(q0, q0 + Z * 1.1, 0.07, m=BENCH, seg=6)
            for zz in (0.5, 0.95):
                xprop.cyl(q0 + Z * zz, q1 + Z * zz, 0.05, m=BENCH, seg=6)
    if P["kind"] == "summit":
        ri = P["island"]
        xprop.cyl(c + Z * z, c + Z * (z + 0.35), ri, m=CURB_M, seg=32)
        xprop.cyl(c + Z * (z + 0.35), c + Z * (z + 0.4), ri - 0.35, m=GRASS, seg=32)
        SOLIDS.append(((c.x - ri, c.y - ri, c.x + ri, c.y + ri), [ri, ri, ri, ri]))
        # Başkanın heykeli ve yanında Kraliçem: ortak kaide, el ele bronz figürler.
        # Başkan (doğuda) kolunu şehre uzatır (kuzey); Kraliçem altın taçlı.
        z0 = z + 0.4
        xprop.box(c + Z * (z0 + 1.3), (3.8, 2.2, 2.6), STONE_W)
        z1 = z0 + 2.6
        A = c + V((0.55, 0, 0))  # Başkan
        for sx in (-0.2, 0.2):
            xprop.cyl(A + V((sx, 0, z1)), A + V((sx * 0.8, 0, z1 + 1.05)), 0.15, 0.13, m=BRONZE, seg=10)
        xprop.cyl(A + V((0, 0, z1 + 1.0)), A + V((0, 0, z1 + 1.8)), 0.33, 0.29, m=BRONZE, seg=12)
        xprop.sphere(A + V((0, 0, z1 + 2.05)), 0.21, BRONZE, seg=12, rings=8)
        xprop.cyl(A + V((0.36, 0, z1 + 1.72)), A + V((0.5, 0.75, z1 + 2.35)), 0.09, m=BRONZE, seg=8)  # şehri gösteren kol
        HAND = c + V((-0.02, 0.12, z1 + 1.08))  # el ele tuttukları nokta
        xprop.cyl(A + V((-0.33, 0, z1 + 1.72)), HAND + V((0.05, 0, 0)), 0.085, m=BRONZE, seg=8)
        xprop.cyl(A + V((0, 0, z1 + 1.0)), A + V((0, 0, z1 + 0.6)), 0.36, 0.42, m=BRONZE, seg=12)  # ceket eteği
        K = c + V((-0.6, 0, 0))  # Kraliçem
        xprop.cyl(K + V((0, 0, z1)), K + V((0, 0, z1 + 1.02)), 0.46, 0.19, m=BRONZE, seg=16)  # uzun etek
        xprop.cyl(K + V((0, 0, z1 + 0.98)), K + V((0, 0, z1 + 1.2)), 0.19, 0.17, m=BRONZE, seg=14)  # bel
        xprop.cyl(K + V((0, 0, z1 + 1.18)), K + V((0, 0, z1 + 1.55)), 0.18, 0.23, m=BRONZE, seg=14)  # göğüs
        xprop.cyl(K + V((0, 0, z1 + 1.53)), K + V((0, 0, z1 + 1.68)), 0.065, m=BRONZE, seg=10)  # boyun
        xprop.sphere(K + V((0, 0.01, z1 + 1.83)), 0.165, BRONZE, seg=12, rings=8)
        xprop.sphere(K + V((0, -0.06, z1 + 1.66)), 1.0, BRONZE, seg=12, rings=8, sc=(0.19, 0.12, 0.3))  # uzun saç
        xprop.cyl(K + V((0.22, 0, z1 + 1.48)), HAND - V((0.05, 0, 0)), 0.065, m=BRONZE, seg=8)  # Başkanın elini tutan kol
        xprop.cyl(K + V((-0.22, 0, z1 + 1.48)), K + V((-0.42, 0.18, z1 + 1.12)), 0.065, m=BRONZE, seg=8)
        xprop.sphere(K + V((-0.44, 0.24, z1 + 1.12)), 0.11, GOLD, seg=10, rings=6)  # gül demeti
        xprop.sphere(HAND, 0.075, BRONZE, seg=8, rings=6)
        # altın taç: halka + beş sivri uç
        xprop.cyl(K + V((0, 0, z1 + 1.94)), K + V((0, 0, z1 + 2.01)), 0.135, m=GOLD, seg=16)
        for k in range(5):
            a = 2 * math.pi * k / 5 + math.pi / 2
            q = K + V((math.cos(a) * 0.12, math.sin(a) * 0.12, z1 + 2.0))
            xprop.cyl(q, q + V((0, 0, 0.1)), 0.03, 0.004, m=GOLD, seg=6)
        # bayrak direği
        fp = c + V((ri - 1.0, -ri + 1.0, 0))
        xprop.cyl(fp + Z * (z + 0.4), fp + Z * (z + 9.5), 0.07, 0.05, m=POLE, seg=8)
        # Türk bayrağı (dalgalanan kumaş) oyunda çizilir: web/src/billboards.js turkFlag
        xprop.sphere(fp + Z * (z + 9.55), 0.09, GOLD, seg=10, rings=6)  # alem topu
        # çay ocağı (güneybatı kenarı) + masalar, kuzey kenarında banklar ve lambalar
        ka = math.radians(215)
        kd = V((math.cos(ka), math.sin(ka), 0))
        kc = c + kd * (r - 4.5)
        krot = Matrix.Rotation(ka + math.pi, 4, "Z")
        xprop.box(kc + Z * (z + 1.3), (3.2, 3.6, 2.6), KIOSK, rot=krot)
        xprop.box(kc + Z * (z + 2.7), (3.8, 4.2, 0.18), CURB_M, rot=krot)
        for k in range(8):
            o = (k - 3.5) * 0.45
            sd = V((-kd.y, kd.x, 0))
            xprop.box(kc - kd * 2.25 + sd * o + Z * (z + 2.35), (1.0, 0.45, 0.06), AWN_R if k % 2 else AWN_W,
                      rot=krot @ Matrix.Rotation(-0.35, 4, "Y"))
        SOLIDS.append(((kc.x - 2.1, kc.y - 2.1, kc.x + 2.1, kc.y + 2.1), [0, 0, 0, 0]))
        SUMMIT_KIOSK = kc - kd * 1.0
        SUMMIT_KDIR = -kd
        for k in (-1, 1):
            tp = kc - kd * 4.5 + V((-kd.y, kd.x, 0)) * (k * 2.2)
            xprop.cyl(tp + Z * z, tp + Z * (z + 0.7), 0.05, m=RAIL, seg=6)
            xprop.cyl(tp + Z * (z + 0.7), tp + Z * (z + 0.74), 0.4, m=BENCH, seg=12)
        for a_deg in (55, 80, 100, 125):
            a = math.radians(a_deg)
            d = V((math.cos(a), math.sin(a), 0))
            bp = c + d * (r - 2.0)
            brot = Matrix.Rotation(a, 4, "Z")
            xprop.box(bp + Z * (z + 0.45), (0.45, 1.9, 0.08), BENCH, rot=brot)
            xprop.box(bp + Z * (z + 0.75) - d * 0.22, (0.06, 1.9, 0.35), BENCH, rot=brot)
        for a_deg in (30, 150, 270, 330):
            a = math.radians(a_deg)
            d = V((math.cos(a), math.sin(a), 0))
            lamp(c + d * (r - 0.8), z, -d)
    else:
        # çoban kulübesi, saman balyaları, yalak
        hc = c + V((-r * 0.55, -r * 0.35, 0))
        xprop.box(hc + Z * (z + 1.3), (4.2, 3.2, 2.6), KIOSK)
        xprop.box(hc + Z * (z + 2.75), (4.8, 3.8, 0.25), TRUNK)
        SOLIDS.append(((hc.x - 2.4, hc.y - 1.9, hc.x + 2.4, hc.y + 1.9), [0, 0, 0, 0]))
        for k in range(3):
            q = c + V((r * 0.45 + k * 2.6, -r * 0.5 + (k % 2) * 1.5, 0))
            xprop.cyl(q + Z * z, q + Z * (z + 1.5), 1.1, m=HAY, seg=14)
            SOLIDS.append(((q.x - 1.2, q.y - 1.2, q.x + 1.2, q.y + 1.2), [1.2, 1.2, 1.2, 1.2]))
        tq = c + V((0, r * 0.45, 0))
        xprop.box(tq + Z * (z + 0.35), (3.5, 0.8, 0.7), CONC)
        SOLIDS.append(((tq.x - 1.9, tq.y - 0.5, tq.x + 1.9, tq.y + 0.5), [0, 0, 0, 0]))
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.3
            q = c + V((math.cos(a), math.sin(a), 0)) * (r + 6)
            tree(q.x, q.y, rngX.uniform(1.1, 1.6), terrain_h(q.x, q.y) - 0.2, rngX)

# ---- Panolar (pano yerleri: JS çizer) ----
BOARDS = []  # (x, y, z, normal, ölçek)


def board_ok(x, y):
    return all(math.hypot(x - b[0], y - b[1]) > 25 for b in BOARDS)


KR = RIBBONS[0]
for i in range(40, len(KR["pts"]) - 40, 38):
    if KR["surf"][i] == "bridge" or KR["surf"][max(0, i - 6)] == "bridge" or KR["surf"][min(len(KR["pts"]) - 1, i + 6)] == "bridge":
        continue
    p = KR["pts"][i]
    t, sd = KR["frames"][i]
    q = p + sd * (-KR["lake_sgn"] * (KR["hw"] + 4.5))
    n = (sd * KR["lake_sgn"] + t * (0.4 if (i // 38) % 2 else -0.4)).normalized()
    if board_ok(q.x, q.y) and road_clear(q.x, q.y, 2.5):
        BOARDS.append((q.x, q.y, p.z, n, 1.0))
HR = RIBBONS[2]
hpts, hF = HR["pts"], HR["frames"]
for i in range(8, len(hpts) - 8):
    a, b = hF[i - 7][0], hF[i + 7][0]
    if a.dot(b) < -0.5 and hF[i - 1][0].dot(hF[i + 1][0]) < 0.999:
        # viraj dışı: virajın merkezinden uzağa
        cen = (hpts[i - 7] + hpts[i + 7]) / 2
        out = V((hpts[i].x - cen.x, hpts[i].y - cen.y, 0)).normalized()
        q = hpts[i] + out * (HR["hw"] + 5)
        if board_ok(q.x, q.y) and road_clear(q.x, q.y, 2.5):
            BOARDS.append((q.x, q.y, hpts[i].z, -out, 1.25))
for i in range(30, len(hpts) - 20, 55):
    p = hpts[i]
    t, sd = hF[i]
    sg = 1 if ground_nat(*(p + sd * 12).xy) > ground_nat(*(p - sd * 12).xy) else -1
    q = p + sd * (sg * (HR["hw"] + 4.5))
    if board_ok(q.x, q.y) and road_clear(q.x, q.y, 2.5) and rect_dist(q.x, q.y, CR) > 10:
        BOARDS.append((q.x, q.y, p.z, (sd * (-sg) + t * 0.35).normalized(), 1.0))
SP = PADS[0]
for a_deg in (-35, -145):
    a = math.radians(a_deg)
    d = V((math.cos(a), math.sin(a), 0))
    q = SP["c"] + d * (SP["r"] + 3.5)
    BOARDS.append((q.x, q.y, SP["c"].z, -d, 1.7))
PP = PADS[1]
q = PP["c"] + V((0, -1, 0)) * (PP["r"] + 3)
BOARDS.append((q.x, q.y, PP["c"].z, V((0, 1, 0)), 1.2))
rngX.shuffle(ROOF_CAND)
roofs = []
for x, y, z, nrm in ROOF_CAND:
    if all(math.hypot(x - a, y - b) > 75 for a, b, *_ in roofs):
        roofs.append((x, y, z, V((nrm[0], nrm[1], 0)), 1.0))
    if len(roofs) >= 16:
        break
BOARDS += roofs
# Körfez Yolu: geçitte panolar (Başkan Adrian, Şovelye Kedi), yolun iki yanında sırayla
KRB = next(R for R in RIBBONS if R["name"] == "Körfez Yolu")
for n_, i in enumerate(range(60, len(KRB["pts"]) - 60, 70)):
    p = KRB["pts"][i]
    t, sd = KRB["frames"][i]
    sg = 1 if n_ % 2 else -1
    q = p + sd * (sg * (KRB["hw"] + 5))
    if board_ok(q.x, q.y) and road_clear(q.x, q.y, 2.5):
        BOARDS.append((q.x, q.y, p.z, (sd * (-sg) - t * 0.45).normalized(), 1.2))
print("PANO", len(BOARDS), "CATI", len(roofs))

# ---- Tepe Mahallesi: yamaçta gecekondular ----
_all = [(p, ri, k) for ri, R in enumerate(RIBBONS) for k, p in enumerate(R["pts"])]
HOUSES = 0
for i in range(18, len(hpts) - 14, 8):
    for sg in (-1, 1):
        if rngX.random() < 0.45:
            continue
        p = hpts[i]
        t, sd = hF[i]
        off = HR["hw"] + rngX.uniform(9.5, 13)
        hc = p + sd * (sg * off)
        if rect_dist(hc.x, hc.y, CR) < 12 or in_pad(hc, 12):
            continue
        if any((V((q.x, q.y, 0)) - V((hc.x, hc.y, 0))).length < 14 and not (ri == 2 and abs(k - i) < 14)
               for q, ri, k in _all):
            continue
        if not all(math.hypot(hc.x - b[0], hc.y - b[1]) > 9 for b in BOARDS):
            continue
        w, d = rngX.uniform(6, 9), rngX.uniform(6, 8)
        fl = rngX.choice((1, 1, 2, 2, 3))
        base, top = p.z - 6.0, p.z + 3.0 * fl
        rot = Matrix.Rotation(math.atan2(t.y, t.x), 4, "Z")
        wm = rngX.choice(HOUSE_M)
        houses.box(V((hc.x, hc.y, (base + top) / 2)), (w, d, top - base), wm, rot=rot)
        face = -sd * sg  # yola bakan yüz
        for f in range(fl):
            for u in (-w / 4, w / 4):
                q = hc + t * u + face * (d / 2 + 0.03)
                houses.box(V((q.x, q.y, p.z + 3 * f + 1.6)), (1.1, 0.08, 1.0), WIN_L if rngX.random() < 0.3 else WIN_D,
                           rot=rot)
        q = hc + face * (d / 2 + 0.03)
        houses.box(V((q.x, q.y, p.z + 1.05)), (0.95, 0.08, 2.1), TRUNK, rot=rot)
        if fl >= 2:
            q = hc + face * (d / 2 + 0.5)
            houses.box(V((q.x, q.y, p.z + 3.0)), (w * 0.6, 1.0, 0.14), CURB_M, rot=rot)
        if rngX.random() < 0.6:
            q = hc + t * (w / 4) - face * (d / 4)
            houses.cyl((q.x, q.y, top), (q.x, q.y, top + 1.2), 0.6, m=TANK, seg=10)
        if rngX.random() < 0.45:  # yarım kalmış kat: demir filizler
            for cx_ in (-1, 1):
                for cy_ in (-1, 1):
                    q = hc + t * (cx_ * (w / 2 - 0.3)) + sd * (cy_ * (d / 2 - 0.3))
                    houses.cyl((q.x, q.y, top), (q.x, q.y, top + 1.4), 0.025, m=POLE, seg=4)
        r_ = max(w, d) / 2 + 0.5
        WALLS.append((hc.x - r_, hc.y - r_, hc.x + r_, hc.y + r_))
        HOUSES += 1
print("GECEKONDU", HOUSES)

# ---- Şehirde parke taşı sokaklar ve hız kesiciler ----
SURFACES, BUMPS = [], []
cob = Builder()


def edge_rect(e):
    ax, c, a, b = e
    return (c - ST_HW, a, c + ST_HW, b) if ax == "ns" else (a, c - ST_HW, b, c + ST_HW)


cand = [e for e in EDGES if not is_blvd(e[0], e[1]) and not near_route(*edge_rect(e))]
west = sorted([e for e in cand if max(edge_nodes(e)[0][0], edge_nodes(e)[1][0]) <= -130])
rngX.shuffle(west)
for e in west[:5]:
    na, nb = edge_nodes(e)
    a, b = V((*na, 0)), V((*nb, 0))
    d = (b - a).normalized()
    di = dir_index(d)
    s0 = a + d * (box_half(na, di) + CROSS + 0.3)
    s1 = b - d * (box_half(nb, (di + 2) % 4) + CROSS + 0.3)
    sd = V((d.y, -d.x, 0)) * ST_HW
    corners = [s0 - sd, s0 + sd, s1 + sd, s1 - sd]
    uv_quad(cob, [(q.x, q.y) for q in corners], COBBLE, 0.006, 4.0)
    xs, ys = [q.x for q in corners], [q.y for q in corners]
    SURFACES.append(((min(xs), min(ys), max(xs), max(ys)), "cobble"))
rest = sorted(e for e in cand if e not in west[:5])
rngX.shuffle(rest)
for e in rest[:9]:
    na, nb = edge_nodes(e)
    a, b = V((*na, 0)), V((*nb, 0))
    d = (b - a).normalized()
    sd = V((d.y, -d.x, 0))
    m = (a + b) / 2 + d * rngX.uniform(-12, 12)
    rot = Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
    n = 8
    for k in range(n):
        q = m + sd * (-ST_HW + (k + 0.5) * 2 * ST_HW / n)
        mm = BUMP_Y if k % 2 else BUMP_K
        cob.box(q + Z * 0.02, (0.9, 2 * ST_HW / n, 0.04), mm, rot=rot)
        cob.box(q + Z * 0.055, (0.5, 2 * ST_HW / n, 0.035), mm, rot=rot)
    BUMPS.append((m, d))
print("PARKE", len(SURFACES), "HIZ KESICI", len(BUMPS))
cob.build("CityExtras", parent=root, weighted=False)
xroad.build("OuterRoads", parent=root, weighted=False)
xprop.build("OuterProps", parent=root, weighted=False)
houses.build("HillHouses", parent=root, weighted=False)

slab.build("Sidewalk", parent=root, weighted=False)
grass.build("Grass", parent=root, weighted=False)
lotb.build("Lots", parent=root, weighted=False)
bld.build("Buildings", parent=root, weighted=False)
trees.build("Trees", parent=root, weighted=False)
camib.build("Mosque", parent=root, weighted=False)
neon.build("Neon", parent=root, weighted=False)
lamps.build("Streetlights", parent=root, weighted=False)
poles.build("Signals", parent=root, weighted=False)

# ---------------- Tur rotası ----------------
chain = []  # rota boyunca kavşaklar (aradakiler düz geçilir)
for i in range(len(ROUTE)):
    a, b = ROUTE[i], ROUTE[(i + 1) % len(ROUTE)]
    di = dir_index((V((*b, 0)) - V((*a, 0))).normalized())
    n = a
    while n != b:
        chain.append(n)
        n = neighbor(n, di)
        assert n is not None, f"rota kenarı yok: {a} -> {b}"
pts = []
M = len(chain)
for i in range(M):
    p, q, r = chain[i], chain[(i + 1) % M], chain[(i + 2) % M]
    sid = LANES[(p, q, 0)]
    pts += SEGS[sid]["pts"][:-1]
    cid = None
    for ko in range(NLANES[(q, r)]):
        cid = CONN.get((sid, LANES[(q, r, ko)])) or cid
    assert cid is not None, f"rota dönüşü yok: {p} {q} {r}"
    pts += SEGS[cid]["pts"][:-1]
P = resample(pts + [pts[0]], 2.0)[:-1]
LENGTH = sum((P[(i + 1) % len(P)] - P[i]).length for i in range(len(P)))
print(f"ROTA {LENGTH:.0f} m, {len(P)} nokta")

# Start kapısı ve dama çizgisi: rotanın başında (bulvarda, doğuya)
T0 = (P[3] - P[0]).normalized()
NL0 = V((-T0.y, T0.x, 0))
g0 = V((P[0].x, BLVD_Y, 0))
gt = Builder()
span = BV_HW + 1.0
for side in (-1, 1):
    gt.box(g0 + NL0 * side * span + V((0, 0, 4.2)), (0.6, 0.6, 8.4), GANTRY)
gt.box(g0 + V((0, 0, 7.6)), (1.0, 2 * span + 1, 1.6), GANTRY)
gantry = gt.build("Gantry", parent=root, weighted=False)
chk = Builder()
w = (BV_HW - MEDIAN - 0.6) / 8
for row in range(2):
    for col in range(8):
        base = V((P[0].x, BLVD_Y, 0)) + T0 * (row - 1.0) - NL0 * (MEDIAN + col * w)
        uv_quad(chk, [base.to_2d(), (base - NL0 * w).to_2d(), (base - NL0 * w + T0).to_2d(), (base + T0).to_2d()],
                CHECK_B if (row + col) % 2 else PAINT_W, 0.016)
chk.build("StartLine", parent=root, weighted=False)
cu = bpy.data.curves.new("PMG_Text", "FONT")
cu.body = "PMG"
cu.size = 1.3
cu.extrude = 0.05
cu.align_x = "CENTER"
cu.align_y = "CENTER"
tob = bpy.data.objects.new("PMG_Text", cu)
bpy.context.scene.collection.objects.link(tob)
bpy.context.view_layer.update()
ev = tob.evaluated_get(bpy.context.evaluated_depsgraph_get())
tm = bpy.data.meshes.new_from_object(ev)
bpy.data.objects.remove(tob)
for face_dir in (-1, 1):
    tb = Builder()
    tb.bm.from_mesh(tm)
    verts = list(tb.bm.verts)
    yaw = math.atan2(T0.y, T0.x) + (-math.pi / 2 if face_dir > 0 else math.pi / 2)
    Mx = (Matrix.Translation(g0 - T0 * face_dir * 0.53 + V((0, 0, 7.6)))
          @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"))
    tb._fin(verts, SIGN, False, Mx)
    tb.build(f"Sign_{'Front' if face_dir > 0 else 'Back'}", parent=gantry, weighted=False)

# ---- Şehir merkezi: altın motor heykeli ----
# Gerçek Chopper modeli (assets/chopper.glb) içe alınır, sürücüsüz, altın kaplanır.
GOLD_YAW = math.radians(35)
GOLD_TOP = CURB + 0.06 + 2.4
gst = Builder()
disc(gst, V((GOLD_C[0], GOLD_C[1], 0)), 10.5, CURB + 0.075, PAVE, n=40)
gst.rbox((GOLD_C[0], GOLD_C[1], CURB + 0.06 + 0.15), (6.6, 3.8, 0.3), STONE_W, rot=Matrix.Rotation(GOLD_YAW, 4, "Z"), bevel=0.04)
gst.rbox((GOLD_C[0], GOLD_C[1], CURB + 0.06 + 1.35), (5.6, 2.6, 2.1), STONE_W, rot=Matrix.Rotation(GOLD_YAW, 4, "Z"), bevel=0.06)
gst.rbox((GOLD_C[0], GOLD_C[1], GOLD_TOP - 0.06), (6.0, 3.0, 0.12), GOLD, rot=Matrix.Rotation(GOLD_YAW, 4, "Z"), bevel=0.03)
gst.build("GoldPlaza", parent=root, weighted=False)
_before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(lib.ASSETS, "chopper.glb"))
_imp = [o for o in bpy.data.objects if o not in _before]
bpy.context.view_layer.update()
_bm = bmesh.new()
for o in _imp:
    if o.type != "MESH" or o.name.split(".")[0] not in ("Body", "Wheel_Front", "Wheel_Rear", "Steer"):
        continue
    me = o.data.copy()
    me.transform(o.matrix_world)
    _bm.from_mesh(me)
    bpy.data.meshes.remove(me)
for o in _imp:
    bpy.data.objects.remove(o, do_unlink=True)
_zmin = min(v.co.z for v in _bm.verts)
SC = 2.0
bmesh.ops.transform(_bm, matrix=Matrix.Translation((GOLD_C[0], GOLD_C[1], GOLD_TOP)) @ Matrix.Rotation(GOLD_YAW + math.pi / 2, 4, "Z")
                    @ Matrix.Scale(SC, 4) @ Matrix.Translation((0, 0, -_zmin)), verts=_bm.verts)
_me = bpy.data.meshes.new("GoldBike")
_bm.to_mesh(_me)
_bm.free()
_me.materials.clear()
_me.materials.append(GOLD)
for poly in _me.polygons:
    poly.material_index = 0
_gob = bpy.data.objects.new("GoldBike", _me)
bpy.context.scene.collection.objects.link(_gob)
_gob.parent = root
print("ALTIN MOTOR", len(_me.polygons))
SOLIDS.append(((GOLD_C[0] - 3.4, GOLD_C[1] - 3.4, GOLD_C[0] + 3.4, GOLD_C[1] + 3.4), [0, 0, 0, 0]))

# ---------------- Dışa aktar ----------------
lib.export_glb(root, os.path.join(lib.ASSETS, "city.glb"), draco=True)


def t3(v):
    return [round(v[0], 2), round(-v[1], 2)]


def rect3(r):
    x0, y0, x1, y1 = r
    return [round(x0, 2), round(-y1, 2), round(x1, 2), round(-y0, 2)]


# Harita için kaba yükselti ızgarası (three koordinatları, satır = z)
TG_N, TG_PAD = 72, 260
tgx0, tgx1 = CR[0] - TG_PAD, CR[2] + TG_PAD
tgy0, tgy1 = CR[1] - TG_PAD, CR[3] + TG_PAD
terrain_json = {"x0": round(tgx0, 1), "z0": round(-tgy1, 1), "dx": round((tgx1 - tgx0) / (TG_N - 1), 3),
                "dz": round((tgy1 - tgy0) / (TG_N - 1), 3), "n": TG_N, "water": WATER_Z,
                "h": [round(terrain_h(tgx0 + (tgx1 - tgx0) * i / (TG_N - 1), tgy1 - (tgy1 - tgy0) * j / (TG_N - 1)))
                      for j in range(TG_N) for i in range(TG_N)]}

EXT_PTS = [p for R in RIBBONS for p in R["pts"]] + [P["c"] for P in PADS]
segs_json = []
for s in SEGS:
    e = {"pts": [t3(p) for p in s["pts"]], "len": round(s["len"], 2), "next": s["next"],
         "speed": round(s["speed"], 2)}
    if s["node"] is not None:
        e["node"] = NODE_ID[s["node"]]
        e["approach"] = s["approach"]
    if "turn" in s:
        e["turn"] = s["turn"]
    segs_json.append(e)
city = {
    # [x0, z0, x1, z1, r00, r10, r11, r01]: köşe yarıçapları three köşe sırasıyla
    "solids": [rect3(r) + [round(rad[3], 2), round(rad[2], 2), round(rad[1], 2), round(rad[0], 2)]
               for r, rad in SOLIDS],
    "solid_curb": [1 if i in CURB_IDS else 0 for i in range(len(SOLIDS))],
    "parks": [rect3(r) for r in PARKS],
    "trees": [[round(x, 2), round(-y, 2), round(r, 2)] for x, y, r, *_ in TREES],
    # [x, z, taban y, ölçek]: ağaç modelleri (web/src/trees.js)
    "tree_spots": [[round(x, 2), round(-y, 2), round(z, 2), round(s_, 3)] for x, y, _r, z, s_ in TREES],
    # [x0, y0, x1, y1, z0, h, cephe, ox] Blender koordinatları; köşe sırası (x0,y0)→(x1,y0)→(x1,y1)→(x0,y1)
    "buildings": [[round(a, 2) for a in b[:6]] + [b[6], b[7]] for b in BLDS],
    "walls": [rect3(r) for r in (WALLS + [
        (RALLY_C[0] - 5.2, RALLY_C[1] + 1.4, RALLY_C[0] + 5.2, RALLY_C[1] + 7.2),
    ])],
    "roads": [{"a": t3(edge_nodes(e)[0]), "b": t3(edge_nodes(e)[1]),
               "hw": BV_HW if is_blvd(e[0], e[1]) else ST_HW, "boulevard": is_blvd(e[0], e[1])} for e in EDGES]
    # batı çıkışı: kavşaktan Yeşilova Yolu'nun başına (yol bulucu)
    + [{"a": t3((-320, -70)), "b": t3((CR[0], -70)), "hw": ST_HW, "boulevard": False}],
    "segs": segs_json,
    "nodes": [{"id": NODE_ID[n], "p": t3(n), "approaches": sorted(NODES[n]), "lit": len(NODES[n]) >= 3,
               "offset": round(rng.uniform(0, 40), 2)} for n in NODE_LIST],
    # yaw: başlığın baktığı yön, three'de Y etrafında (0 = +Z'ye bakar)
    "signals": [{"node": s["node"], "approach": s["approach"],
                 "p": [round(s["p"].x, 2), 3.85, round(-s["p"].y, 2)],
                 "yaw": round(math.atan2(s["dir"].x, -s["dir"].y), 4)} for s in SIGNALS],
    "lots": [{"id": i, "rect": rect3(L["rect"]),
              "center": t3(((L["rect"][0] + L["rect"][2]) / 2, (L["rect"][1] + L["rect"][3]) / 2)),
              "entry": t3(L["entry"]), "yaw": round(math.atan2(L["dir"].x, -L["dir"].y), 4),
              "machine": t3(L["machine"])}
             for i, L in enumerate(LOTS)],
    # Seyir terasları: yaw = manzaraya bakış yönü (three)
    "views": [{"id": i, "name": v["name"], "rect": rect3(v["plaza"]), "center": t3(v["center"]),
               "yaw": round(math.atan2(-v["dir"].x, v["dir"].y), 4),
               "road": {"a": t3(v["node"]), "b": t3(v["center"])},
               "kiosk": t3(v["kiosk"]), "y": 0} for i, v in enumerate(VIEWS)] + [
        {"id": len(VIEWS), "name": "Tepe Meydanı", "rect": rect3((SP["c"].x - SP["r"], SP["c"].y - SP["r"],
                                                                  SP["c"].x + SP["r"], SP["c"].y + SP["r"])),
         "center": t3(SP["c"]), "yaw": 0.0, "road": {"a": t3(SP["c"]), "b": t3(SP["c"])},
         "kiosk": t3(SUMMIT_KIOSK), "kdir": t3(SUMMIT_KDIR), "y": round(SP["c"].z, 2)}],
    # Dış yollar: pts [x, z, y] (three), surf nokta başına, cap [baş, son] uçta duvar
    "ribbons": [{"name": R["name"], "hw": R["hw"], "pts": [[round(p.x, 2), round(-p.y, 2), round(p.z, 3)] for p in R["pts"]],
                 "surf": R["surf"], "cap": list(R["cap"])} for R in RIBBONS],
    "pads": [{"name": P["name"], "c": t3(P["c"]), "r": P["r"], "y": round(P["c"].z, 3), "island": P["island"],
              "kind": P["kind"]} for P in PADS],
    "flat": rect3(CR),
    "bumps": [{"p": t3(m), "d": [round(d.x, 4), round(-d.y, 4)], "hw": ST_HW} for m, d in BUMPS],
    "surfaces": [{"rect": rect3(r), "kind": k} for r, k in SURFACES],
    # Panolar: yaw = panonun baktığı yön (three), s = ölçek
    "boards": [{"p": t3((x, y)), "y": round(z, 2), "yaw": round(math.atan2(n.x, -n.y), 4), "s": sc}
               for x, y, z, n, sc in BOARDS],
    "tekel": None if not TEKEL_SLOT else {
        "p": t3(TEKEL_SLOT["p"]),
        "yaw": round(math.atan2(-TEKEL_SLOT["n"].x, TEKEL_SLOT["n"].y), 4),
        "rect": rect3(TEKEL_SLOT["rect"]),
    },
    "doner": None if not DONER_SLOT else {
        "p": t3(DONER_SLOT["p"]),
        "yaw": round(math.atan2(-DONER_SLOT["n"].x, DONER_SLOT["n"].y), 4),
        "rect": rect3(DONER_SLOT["rect"]),
    },
    "burger": None if not SITES["burger"]["slot"] else {
        "p": t3(SITES["burger"]["slot"]["p"]),
        "yaw": round(math.atan2(-SITES["burger"]["slot"]["n"].x, SITES["burger"]["slot"]["n"].y), 4),
        "rect": rect3(SITES["burger"]["slot"]["rect"]),
    },
    "cigkofte": None if not SITES["cigkofte"]["slot"] else {
        "p": t3(SITES["cigkofte"]["slot"]["p"]),
        "yaw": round(math.atan2(-SITES["cigkofte"]["slot"]["n"].x, SITES["cigkofte"]["slot"]["n"].y), 4),
        "rect": rect3(SITES["cigkofte"]["slot"]["rect"]),
    },
    "hospital": {
        "p": t3(HOSP_O),
        "yaw": 0.0,
        "rect": rect3(HOSP_BLOCK),
        "bike": t3((HOSP_O[0] + HOSP.SPAWN_BIKE[0], HOSP_O[1] + HOSP.SPAWN_BIKE[1])),
        "door": t3((HOSP_O[0] + HOSP.SPAWN_DOOR[0], HOSP_O[1] + HOSP.SPAWN_DOOR[1])),
        "ambs": [t3((HOSP_O[0] + ax_, HOSP_O[1] + ay_)) for ax_, ay_ in HOSP.PARKED_AMB],
    },
    "rally": {
        "p": t3(RALLY_C),
        "yaw": 0.0,
        "rect": rect3((RALLY_C[0] - 20.0, RALLY_C[1] - 20.0, RALLY_C[0] + 20.0, RALLY_C[1] + 20.0)),
    },
    # Gerçek arazi ızgarası (glb'deki ağın düğümleri, three koordinatları):
    # yol dışında yükseklik buradan okunur (motor/sürücü dağın içine düşmesin)
    "tgrid": {"x": [round(x, 2) for x in AX], "z": [round(-y, 2) for y in reversed(AY)],
              "h": [round(H[j][i], 2) for j in reversed(range(len(AY))) for i in range(len(AX))]},
    "lake": {"c": t3((LAKE[0], LAKE[1])), "rx": LAKE[2], "rz": LAKE[3]},
    # Altın motor heykeli: kaide merkezi, kaide üstü yüksekliği, dönüş (three Y), kaide ölçüsü
    "gold_statue": {"p": t3(GOLD_C), "y": round(GOLD_TOP, 3), "yaw": round(GOLD_YAW, 4), "size": [5.6, 2.6, 2.1]},
    # Köyler: meydan merkezi, giriş tabelası (yolun sağında, gelene bakar)
    "villages": [{"name": P["name"], "c": t3(P["c"]), "r": P["r"], "y": round(P["c"].z, 3),
                  "kiosk": t3(P["kiosk"]), "sign": P.get("sign")} for P in PADS if P["kind"] == "village"],
    "terrain": terrain_json,
    # Körfez plajı: şemsiyeler, deniz feneri (x, z, lamba yüksekliği), kumsal aralığı, iskele
    "beach": {"umbrellas": [t3(u) for u in BEACH["umbrellas"]],
              "lighthouse": [round(BEACH["lighthouse"][0], 2), round(-BEACH["lighthouse"][1], 2), round(BEACH["lighthouse"][2], 2)],
              "shore": round(KCR[2], 1), "z0": round(-BEACH_Y1, 1), "z1": round(-BEACH_Y0, 1), "pier": "Körfez İskelesi"},
    # Kasabalar: meydan, çarşı caddesi (kapı -> meydan), cami, giriş tabelası
    "towns": [{"name": T["name"], "sub": T["sub"], "c": t3(T["C"]), "r": TOWN_R, "y": round(T["C"].z, 3),
               "gate": t3(T["G"]), "mosque": t3(T["mosque"]), "sign": next(P["sign"] for P in PADS if P["name"] == T["name"]),
               "kiosk": t3(next(P["kiosk"] for P in PADS if P["name"] == T["name"])),
               "plat": [round(T["plat"][0], 1), round(-T["plat"][1], 1), T["plat"][2]]} for T in TOWNS],
    "mosque": {"name": CAMI["name"], "p": t3(CAMI["c"]), "rect": rect3(CAMI["block"])},
    # İkinci şehir: web korfez.json'u bu bilgiyle yükleyip birleştirir
    "korfez": {"name": KL.NAME, "flat": rect3(KCR), "center": t3(KL.CENTER),
               "link": {"a": t3(KL.ALTAY_EXIT), "b": t3((CR[2], KL.ALTAY_EXIT[1]))},
               "signs": [[round(KRB["pts"][k].x, 2), round(-KRB["pts"][k].y, 2), round(KRB["pts"][k].z, 2)]
                         for k in (len(KRB["pts"]) - 14, 14)]},
    "bounds": [X0 - SW, -(Y1 + SW), X1 + SW, -(Y0 - SW)],
    # Harita: Padrosia adasının tamamı ve çevresindeki kara suları
    "map_bounds": [round(ISLE_BOX[0] - 160, 1), round(-ISLE_BOX[3] - 160, 1), round(ISLE_BOX[2] + 160, 1),
                   round(-ISLE_BOX[1] + 160, 1)],
    "island": {"name": KL.ISLAND["name"], "box": rect3(ISLE_BOX)},
}
with open(os.path.join(lib.ASSETS, "city.json"), "w") as f:
    json.dump(city, f, separators=(",", ":"))

sp = P[0] - T0 * 6
track = {
    "points": [t3(p) for p in P],
    "half_width": LANE,
    "asphalt": BV_HW,
    "barrier": BV_HW,
    "length": round(LENGTH, 2),
    "spawn": {"position": [round(sp.x, 3), 0.02, round(-sp.y, 3)], "yaw": round(math.atan2(-T0.x, T0.y), 5)},
}
with open(os.path.join(lib.ASSETS, "track.json"), "w") as f:
    json.dump(track, f, separators=(",", ":"))
tris = sum(len(p.vertices) - 2 for o in lib.descendants(root) if o.type == "MESH" for p in o.data.polygons)
print("UCGEN", tris, "MALZEME", len({m for o in lib.descendants(root) if o.type == "MESH" for m in o.data.materials}))
print("JSON KB", os.path.getsize(os.path.join(lib.ASSETS, "city.json")) // 1024)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "city.blend"))
