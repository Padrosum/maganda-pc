"""Altay Devlet Hastanesi -> assets/hospital.glb

Bulvara bakan tam bir şehir adası (city.py HOSP_BLOCK): dört katlı geniş
podyum, üstünde 14 katlı yataklı kule ve çatıda helikopter pisti; yanda ambulans
saçaklı ACİL kanadı; önde araç yaklaşma saçağı, cam giriş holü, otopark, bayrak
direkleri ve "ALTAY DEVLET HASTANESİ" totemi.

Yerel çerçeve: orijin adanın yola bakan iç kenarının ortası (kaldırımın iç
çizgisi), +Y yola (ön), zemin z=0 (kaldırım üstü). city.py bu dosyadaki WALLS ve
SPAWN'u içe aktarır; yeniden kurmadan değiştirilebilir sabitler burada.

Adrian Padros, Ablası için canını bile verir.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ---------- Yerleşim (city.py de kullanır) ----------
PODIUM = (-34.0, -62.0, 16.0, -24.0)
PODIUM_H = 12.8
TOWER = (-26.0, -50.0, 8.0, -32.0)
TOWER_H = 44.8
ER = (16.0, -60.0, 35.0, -28.0)  # acil kanadı
ER_H = 6.4
ATRIUM = (-13.0, -24.0, 3.0, -20.0)
SIGN = (-31.0, -5.6, -21.0, -4.4)  # totem
# çarpışma kutuları (x0, y0, x1, y1), yerel
WALLS = [PODIUM, ER, ATRIUM, SIGN]
# canlanma: motor ön avluda yola bakar, sen giriş kapısının önünde
SPAWN_BIKE = (-5.0, -10.0)
SPAWN_DOOR = (-5.0, -18.6)
# acil saçağı altında park hâlinde ambulanslar (oyun ambulance.glb kopyalarını koyar)
PARKED_AMB = [(21.5, -18.0), (29.5, -18.0)]

if __name__ == "__main__":
    import bpy  # noqa: E402
    from mathutils import Matrix  # noqa: E402

    import ambulance  # noqa: E402
    import lib  # noqa: E402
    from lib import V, Builder, empty, mat  # noqa: E402

    lib.reset()
    WHITE = mat("Hosp_White", (0.86, 0.87, 0.86), rough=0.6)
    PANEL = mat("Hosp_Panel", (0.72, 0.74, 0.76), rough=0.5, metal=0.1)
    BASE = mat("Hosp_Base", (0.35, 0.36, 0.38), rough=0.8)
    GLASS = mat("Hosp_Glass", (0.05, 0.12, 0.2), metal=0.5, rough=0.08)
    LIT = mat("Hosp_GlassLit", (0.25, 0.32, 0.38), metal=0.3, rough=0.1, emit=(0.95, 0.9, 0.75), strength=0.45)
    MULL = mat("Hosp_Mullion", (0.6, 0.62, 0.64), metal=0.7, rough=0.35)
    BLUE = mat("Hosp_Blue", (0.02, 0.18, 0.6), rough=0.4, emit=(0.02, 0.2, 0.8), strength=1.2)
    SIGNW = mat("Hosp_SignWhite", (1, 1, 1), emit=(1, 1, 1), strength=2.5)
    RED = mat("Hosp_Red", (0.8, 0.03, 0.03), rough=0.4, emit=(1.0, 0.05, 0.03), strength=2.5)
    ROOF = mat("Hosp_Roof", (0.25, 0.26, 0.27), rough=0.9)
    PAD = mat("Hosp_Helipad", (0.12, 0.13, 0.14), rough=0.8)
    YEL = mat("Hosp_Yellow", (0.95, 0.75, 0.05), rough=0.6)
    PAVE = mat("Hosp_Pave", (0.55, 0.53, 0.5), rough=0.85)
    LINE = mat("Hosp_Line", (0.9, 0.9, 0.88), rough=0.6)
    GRASS = mat("Hosp_Grass", (0.12, 0.3, 0.08), rough=0.9)
    TRUNK = mat("Hosp_Trunk", (0.2, 0.13, 0.08), rough=0.9)
    LEAF = mat("Hosp_Leaf", (0.1, 0.3, 0.07), rough=0.8)
    STEEL = mat("Hosp_Steel", (0.7, 0.72, 0.75), metal=1.0, rough=0.3)
    FLAG = mat("Hosp_FlagRed", (0.8, 0.02, 0.05), rough=0.7, double=True)
    FLAGW = mat("Hosp_FlagWhite", (0.95, 0.95, 0.95), rough=0.7, double=True)
    LAMP = mat("Hosp_Lamp", (1, 0.95, 0.85), emit=(1, 0.95, 0.85), strength=4)

    root = empty("Hospital", size=2)
    b = Builder()

    def block(r, z0, z1, m):
        x0, y0, x1, y1 = r
        b.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), m)

    def facade(p0, p1, z0, floors, nrm, seed, fh=3.2, step=2.0, lit=0.35):
        """Şerit pencereler: her katta cam bant + dikmeler. p0->p1 duvar çizgisi."""
        ax, ay = p0
        bx, by = p1
        L = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / L, (by - ay) / L
        nx, ny = nrm
        n = max(1, int(L // step))
        seg = L / n
        yaw = math.atan2(uy, ux)
        Rz = Matrix.Rotation(yaw, 4, "Z")
        for f in range(floors):
            zc = z0 + f * fh + 1.75
            for k in range(n):
                s = (k + 0.5) * seg
                cx, cy = ax + ux * s + nx * 0.04, ay + uy * s + ny * 0.04
                h = (seed * 131 + f * 37 + k * 11 + (f * k) % 7) % 100
                m = LIT if h < lit * 100 else GLASS
                b.box((cx, cy, zc), (seg - 0.16, 0.08, 1.8), m, rot=Rz)
                if k:
                    mx, my = ax + ux * k * seg + nx * 0.1, ay + uy * k * seg + ny * 0.1
                    b.box((mx, my, zc), (0.14, 0.2, 1.9), MULL, rot=Rz)
            # kat silmesi
            b.box(((ax + bx) / 2 + nx * 0.12, (ay + by) / 2 + ny * 0.12, z0 + f * fh + 0.4), (L, 0.24, 0.16), PANEL, rot=Rz)

    def box_facades(r, z0, floors, seed, sides="nsew", **kw):
        x0, y0, x1, y1 = r
        if "n" in sides:
            facade((x1, y1), (x0, y1), z0, floors, (0, 1), seed, **kw)
        if "s" in sides:
            facade((x0, y0), (x1, y0), z0, floors, (0, -1), seed + 1, **kw)
        if "e" in sides:
            facade((x1, y0), (x1, y1), z0, floors, (1, 0), seed + 2, **kw)
        if "w" in sides:
            facade((x0, y1), (x0, y0), z0, floors, (-1, 0), seed + 3, **kw)

    # ---------- zemin: avlu, şeritler, otopark ----------
    b.box((0, -11.0, 0.01), (70, 22, 0.02), PAVE)
    for k in range(7):  # otopark çizgileri (sol)
        x = -33 + k * 2.8
        b.box((x, -14.0, 0.025), (0.12, 5.0, 0.01), LINE)
    b.box((-24.6, -11.5, 0.025), (16.9, 0.12, 0.01), LINE)
    for x in (-14.5, 4.5):  # yeşil adacıklar ve ağaçlar
        b.box((x, -8.0, 0.15), (3.0, 9.0, 0.3), BASE)
        b.box((x, -8.0, 0.31), (2.6, 8.6, 0.02), GRASS)
        for y in (-5.0, -11.0):
            b.cyl((x, y, 0.3), (x, y, 2.6), 0.12, 0.09, m=TRUNK, seg=6)
            b.sphere((x, y, 3.4), 1.3, LEAF, seg=8, rings=6, sc=(1, 1, 1.2))
    # acil yolu: kırmızı "ACİL" zemin yazısı ve sarı şerit
    b.box((25.5, -10.0, 0.025), (14.0, 0.25, 0.01), YEL)

    # ---------- podyum, kule, acil kanadı ----------
    block(PODIUM, 0, PODIUM_H, WHITE)
    block((PODIUM[0] - 0.2, PODIUM[1] - 0.2, PODIUM[2] + 0.2, PODIUM[3] + 0.2), PODIUM_H, PODIUM_H + 0.8, PANEL)  # korkuluk
    box_facades(PODIUM, 0, 4, 3, sides="nsw", lit=0.45)
    block(TOWER, PODIUM_H, TOWER_H, WHITE)
    block((TOWER[0] - 0.2, TOWER[1] - 0.2, TOWER[2] + 0.2, TOWER[3] + 0.2), TOWER_H, TOWER_H + 1.0, PANEL)
    box_facades(TOWER, PODIUM_H, int((TOWER_H - PODIUM_H) // 3.2), 9, lit=0.4)
    # kule ön yüzünde dikey mavi şerit (merdiven kovası)
    b.box((-9.0, TOWER[3] + 0.15, (PODIUM_H + TOWER_H) / 2), (3.0, 0.3, TOWER_H - PODIUM_H), BLUE)
    block(ER, 0, ER_H, WHITE)
    box_facades(ER, 0, 2, 21, sides="es", lit=0.6)
    b.box(((ER[0] + ER[2]) / 2, (ER[1] + ER[3]) / 2, ER_H + 0.3), (ER[2] - ER[0] + 0.4, ER[3] - ER[1] + 0.4, 0.6), PANEL)
    # acil saçağı: ambulans girişi
    CY0, CY1, CZ = -28.0, -11.0, 4.6
    b.box(((ER[0] + ER[2]) / 2, (CY0 + CY1) / 2, CZ), (ER[2] - ER[0] + 1.0, CY1 - CY0, 0.5), WHITE)
    b.box(((ER[0] + ER[2]) / 2, CY1 + 0.02, CZ), (ER[2] - ER[0] + 1.0, 0.1, 0.5), RED)
    for x in (ER[0] + 0.6, (ER[0] + ER[2]) / 2, ER[2] - 0.4):
        b.cyl((x, CY1 + 0.8, 0), (x, CY1 + 0.8, CZ - 0.25), 0.2, m=STEEL, seg=10)
    for x in (18.0, 25.5, 33.0):
        b.box((x, -20.0, CZ - 0.27), (2.5, 0.6, 0.04), LAMP)
    # acil kapısı (sürgülü cam) ve kırmızı ACİL yazıları
    b.box((25.5, ER[3] + 0.05, 1.4), (5.0, 0.1, 2.8), GLASS)
    # saçağın üstünde ışıklı ACİL levhası
    b.box((25.5, CY1 + 0.6, CZ + 1.35), (9.0, 0.4, 2.0), WHITE)
    ambulance.text_mesh(b, "ACİL", 1.5, Matrix.Translation((25.5, CY1 + 0.8, CZ + 1.35)), RED, 0.1)
    ambulance.text_mesh(b, "ACİL SERVİS", 0.9, Matrix.Translation((25.5, ER[3] + 0.06, ER_H - 0.9)), RED, 0.08)
    # doğu yüzünde ACİL (yan sokaktan görünür)
    M = Matrix.Translation((ER[2] + 0.06, -44.0, ER_H - 1.4)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
    ambulance.text_mesh(b, "ACİL", 1.6, M, RED, 0.1)

    # ---------- giriş holü ve yaklaşma saçağı ----------
    block(ATRIUM, 0, 8.0, GLASS)
    for x in range(-13, 4, 2):
        b.box((x, ATRIUM[3] + 0.05, 4.0), (0.16, 0.16, 8.0), MULL)
    for z in (2.8, 5.4):
        b.box(((ATRIUM[0] + ATRIUM[2]) / 2, ATRIUM[3] + 0.06, z), (ATRIUM[2] - ATRIUM[0], 0.14, 0.14), MULL)
    b.box((-5.0, ATRIUM[3] + 0.08, 1.35), (3.6, 0.06, 2.7), LIT)  # kapı
    b.box((-5.0, -14.5, 5.2), (14.0, 11.0, 0.45), WHITE)  # saçak
    b.box((-5.0, -9.0, 5.2), (14.0, 0.1, 0.45), BLUE)
    for x in (-11.5, 1.5):
        b.cyl((x, -9.8, 0), (x, -9.8, 5.0), 0.22, m=STEEL, seg=10)
    for x in (-9.0, -5.0, -1.0):
        b.box((x, -15.0, 4.95), (2.0, 0.5, 0.04), LAMP)
    # podyum alnında büyük yazı
    ambulance.text_mesh(b, "ALTAY DEVLET HASTANESİ", 1.7, Matrix.Translation((-9.0, PODIUM[3] + 0.08, PODIUM_H - 1.3)), BLUE, 0.15)
    ambulance.text_mesh(b, "T.C. SAĞLIK BAKANLIĞI", 0.6, Matrix.Translation((-9.0, PODIUM[3] + 0.08, PODIUM_H - 2.6)), BLUE, 0.06)

    # ---------- kule tepesinde mavi "H" ve helikopter pisti ----------
    HZ = TOWER_H + 1.0
    hx, hy = (TOWER[0] + TOWER[2]) / 2, (TOWER[1] + TOWER[3]) / 2
    b.box((hx + 10.0, TOWER[3] + 0.4, TOWER_H - 3.5), (5.0, 0.4, 5.0), BLUE)
    ambulance.text_mesh(b, "H", 4.2, Matrix.Translation((hx + 10.0, TOWER[3] + 0.62, TOWER_H - 3.5)), SIGNW, 0.08)
    block(TOWER, TOWER_H, TOWER_H + 0.05, ROOF)
    b.cyl((hx - 5, hy, HZ - 0.9), (hx - 5, hy, HZ + 0.2), 8.0, m=PAD, seg=32)
    b.cyl((hx - 5, hy, HZ + 0.2), (hx - 5, hy, HZ + 0.23), 7.2, m=YEL, seg=32)
    b.cyl((hx - 5, hy, HZ + 0.23), (hx - 5, hy, HZ + 0.25), 6.8, m=PAD, seg=32)
    for x in (-1.2, 1.2):
        b.box((hx - 5 + x, hy, HZ + 0.27), (0.6, 4.4, 0.02), SIGNW)
    b.box((hx - 5, hy, HZ + 0.27), (2.4, 0.6, 0.02), SIGNW)
    for k in range(12):
        a = k * math.pi / 6
        b.sphere((hx - 5 + 7.8 * math.cos(a), hy + 7.8 * math.sin(a), HZ + 0.32), 0.15, RED if k % 2 else LAMP, seg=6, rings=4)
    b.box((hx + 8, hy, HZ + 1.0), (6.0, 8.0, 2.0), PANEL)  # makine dairesi
    # ---------- totem ve bayraklar ----------
    sx0, sy0, sx1, sy1 = SIGN
    b.box(((sx0 + sx1) / 2, (sy0 + sy1) / 2, 0.4), (sx1 - sx0, sy1 - sy0, 0.8), BASE)
    b.box(((sx0 + sx1) / 2, (sy0 + sy1) / 2, 2.3), (sx1 - sx0 - 0.6, 0.6, 3.0), WHITE)
    fy = (sy0 + sy1) / 2 + 0.3  # totem panelinin ön yüzü
    b.box((sx0 + 1.6, fy + 0.03, 2.3), (1.8, 0.06, 1.8), BLUE)
    ambulance.text_mesh(b, "H", 1.5, Matrix.Translation((sx0 + 1.6, fy + 0.06, 2.3)), SIGNW, 0.04)
    ambulance.text_mesh(b, "ALTAY DEVLET", 0.62, Matrix.Translation(((sx0 + sx1) / 2 + 1.0, fy, 2.75)), BLUE, 0.04)
    ambulance.text_mesh(b, "HASTANESİ", 0.62, Matrix.Translation(((sx0 + sx1) / 2 + 1.0, fy, 1.95)), BLUE, 0.04)
    for k, x in enumerate((-19.0, -17.0, -15.0)):
        b.cyl((x, -3.0, 0), (x, -3.0, 9.0), 0.07, 0.05, m=STEEL, seg=8)
        # dalgalanan bayrak: üç dilim
        for j in range(3):
            fx0 = x + 0.08 + j * 0.6
            b.box((fx0 + 0.3, -3.0 + 0.05 * math.sin(j * 1.6 + k), 8.1), (0.6, 0.02, 1.2), FLAG if k != 1 else FLAGW)
    for x in (-24.0, -6.0, 12.0, 30.0):  # avlu lambaları
        b.cyl((x, -2.0, 0), (x, -2.0, 4.5), 0.06, m=STEEL, seg=6)
        b.box((x, -2.0, 4.55), (0.5, 0.5, 0.12), LAMP)

    b.build("Hospital_Main", pivot=Matrix.Identity(4), parent=root, weighted=False)
    ob = root.children[0]
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    out = os.path.join(lib.ASSETS, "hospital.glb")
    lib.export_glb(root, out, draco=True)
    print("UCGEN hastane", tris, os.path.getsize(out) // 1024, "KB")
    if "--preview" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "hospital.blend"))
