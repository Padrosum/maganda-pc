"""112 ambulansı -> assets/ambulance.glb

Türkiye 112 tarzı yüksek tavanlı panelvan: beyaz gövde, yanlarda kırmızı-sarı
damalı reflektör şerit, "112" ve "AMBULANS" yazıları, kaputta aynalı
"AMBULANS", tavanda kırmızı-mavi tepe lambası, açılan arka kapılar, içeride
sedye. Ara sahne (cutscene_ambulance.py) aynı `build()` ile kurar.

Kök "Ambulance": orijin yerde, dingiller arası ortada; +Y ileri (three'de -Z).
Nesneler: Amb_Body (sabit parçalar), Wheel_FL/FR/RL/RR (aks ortasında, yerel X
ekseninde döner), Door_RL/Door_RR (menteşede, Z ekseninde açılır), Stretcher.
Işık malzemeleri Amb_LightRed / Amb_LightBlue: oyun yanıp söndürür.

Adrian Padros, Ablası için canını bile verir.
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

FONT = os.path.join(lib.ROOT, "web", "fonts", "BarlowCondensed-SemiBold.ttf")

L_F, L_R = 2.95, -3.0      # ön ve arka uç (y)
HW = 1.0                   # yarı genişlik
WB_F, WB_R = 1.85, -1.8    # aks konumları
WR = 0.37                  # tekerlek yarıçapı
TRACK = 0.86
BOX_F = 0.7                # hasta bölmesinin önü (kabin arkası)
ROOF = 2.72                # bölme tavanı
FLOOR = 0.62               # bölme tabanı


def materials():
    return dict(
        white=mat("Amb_White", (0.86, 0.87, 0.88), metal=0.2, rough=0.35, coat=0.8, coat_rough=0.06),
        red=mat("Amb_Red", (0.72, 0.02, 0.03), rough=0.4, emit=(0.25, 0.0, 0.0), strength=0.4),
        yellow=mat("Amb_Yellow", (0.75, 0.9, 0.02), rough=0.35, emit=(0.3, 0.38, 0.0), strength=0.5),
        blue=mat("Amb_Blue", (0.02, 0.12, 0.55), rough=0.4),
        glass=mat("Amb_Glass", (0.02, 0.03, 0.04), metal=0.2, rough=0.06),
        frost=mat("Amb_Frosted", (0.55, 0.6, 0.62), rough=0.35),
        trim=mat("Amb_Trim", (0.025, 0.025, 0.028), rough=0.6),
        tire=mat("Amb_Tire", (0.02, 0.02, 0.02), rough=0.9),
        rim=mat("Amb_Rim", (0.62, 0.63, 0.65), metal=1.0, rough=0.3),
        head=mat("Amb_Head", (1, 1, 1), emit=(1, 0.95, 0.85), strength=4),
        tail=mat("Amb_Tail", (0.5, 0.02, 0.02), emit=(1, 0.05, 0.03), strength=2),
        lred=mat("Amb_LightRed", (1.0, 0.05, 0.04), emit=(1.0, 0.04, 0.02), strength=6),
        lblue=mat("Amb_LightBlue", (0.05, 0.2, 1.0), emit=(0.02, 0.18, 1.0), strength=6),
        inner=mat("Amb_Interior", (0.78, 0.8, 0.78), rough=0.6),
        lamp=mat("Amb_InteriorLamp", (1, 1, 1), emit=(0.95, 1.0, 1.0), strength=3),
        floor=mat("Amb_Floor", (0.18, 0.2, 0.22), rough=0.8),
        alu=mat("Stretcher_Frame", (0.7, 0.72, 0.75), metal=1.0, rough=0.25),
        pad=mat("Stretcher_Pad", (0.95, 0.42, 0.04), rough=0.6),
        sheet=mat("Stretcher_Sheet", (0.93, 0.94, 0.95), rough=0.85),
    )


def text_mesh(b, body, size, M, m, extrude=0.008, mirror=False):
    """Yazı yerel XZ düzleminde, yüzü +Y, ortalı."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.resolution_u = 2  # harf eğrileri: varsayılan 12 yüz sayısını katlıyor
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    t = bmesh.new()
    t.from_mesh(me)
    if mirror:
        bmesh.ops.scale(t, vec=(-1, 1, 1), verts=list(t.verts))
        bmesh.ops.reverse_faces(t, faces=list(t.faces))
    bmesh.ops.triangulate(t, faces=list(t.faces))
    Rx = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    b._add_bm(t, m, smooth=False, M=M @ Rx)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


def side(sx):
    """Yan yüzey çerçevesi: +Y yazı yüzü dışarı (sx) bakar."""
    return Matrix.Rotation(-sx * math.pi / 2, 4, "Z")


def star_of_life(b, M, r, m, m2):
    """Mavi altı kollu yaşam yıldızı ve ortada beyaz asa."""
    for k in range(3):
        b.box((0, 0, 0), (r * 0.36, 0.006, r * 2), m, rot=M @ Matrix.Rotation(k * math.pi / 3, 4, "Y"))
    b.box((0, 0, 0), (0.025, 0.004, r * 1.5), m2, rot=M @ Matrix.Translation((0, 0.006, 0)))


def build(parent, M=lambda m: m):
    """Ambulansı `parent` altına kurar. Döndürür: {ad: nesne}."""
    K = materials()
    out = {}
    root = empty("Ambulance", (0, 0, 0), parent=parent, size=0.6)
    b = Builder()
    # ---------- alt gövde (kaput, çamurluklar, etek) ----------
    body = [(L_F, 1.02, 0.42, 0.72, 0.86, 0.86, 3, 3), (L_F - 0.1, 1.12, 0.36, 0.74, 0.97, 0.95, 5, 5),
            (2.2, 1.18, 0.34, 0.76, 1.0, 0.98, 7, 7), (BOX_F + 0.25, 1.18, 0.34, 0.76, 1.0, 0.98, 8, 8),
            # bölmenin altında üst yüz taban hizasında: iç mekân boş kalsın
            (BOX_F - 0.15, 0.6, 0.34, 0.47, 0.99, 0.98, 8, 8),
            (L_R + 0.1, 0.6, 0.36, 0.48, 0.99, 0.98, 8, 8), (L_R, 0.58, 0.42, 0.5, 0.98, 0.96, 6, 6)]
    rings = [lib.ring2(*s, seg=36) for s in lib.catmull(body, 3)]
    bp = b.tag(b.loft(rings, K["white"]))
    # kabin: eğik ön cam, tavan
    cab = [(2.3, 1.2, 1.1, 1.12, 0.92, 0.98, 3, 5), (1.75, 2.12, 1.12, 1.5, 0.95, 0.99, 5, 6),
           (BOX_F + 0.05, 2.22, 1.12, 1.5, 0.97, 0.99, 6, 6)]
    rings = [lib.ring2(*s, seg=36) for s in lib.catmull(cab, 3)]
    cp = b.tag(b.loft(rings, K["white"]))
    b.region(cp, [((0, 0, 1.34), (0, 0, 1)), ((0, 0, 2.04), (0, 0, -1)), ((0, BOX_F + 0.35, 0), (0, 1, 0))],
             K["glass"], inset=0.01, depth=-0.012)
    # hasta bölmesi: yüksek kutu
    # arkası açık (kapılar kapatır): yan duvarlar, tavan, ön duvar; köşe dikmeleri
    BL, BC = BOX_F - L_R, (BOX_F + L_R) / 2
    for sx in (-1, 1):
        b.rbox((sx * (HW - 0.03), BC, (0.42 + ROOF) / 2), (0.06, BL, ROOF - 0.42), K["white"], bevel=0.025)
        b.rbox((sx * (HW - 0.06), L_R + 0.04, (0.45 + ROOF) / 2), (0.12, 0.08, ROOF - 0.45), K["white"], bevel=0.02)
    b.rbox((0, BC, ROOF - 0.03), (HW * 2, BL, 0.06), K["white"], bevel=0.025)
    b.rbox((0, BOX_F - 0.03, (0.42 + ROOF) / 2), (HW * 2, 0.06, ROOF - 0.42), K["white"], bevel=0.025)
    # farlar, ızgara, tampon, stoplar
    for sx in (-1, 1):
        b.region(bp, [((0, L_F - 0.2, 0), (0, 1, 0)), ((0, 0, 0.8), (0, 0, 1)), ((0, 0, 0.98), (0, 0, -1)),
                      ((sx * 0.5, 0, 0), (sx, 0, 0)), ((sx * 0.9, 0, 0), (-sx, 0, 0))], K["head"], inset=0.01, depth=-0.006)
        b.box((sx * 0.86, L_R - 0.012, 1.0), (0.14, 0.03, 0.5), K["tail"])
        b.box((sx * 0.86, L_R - 0.014, 2.45), (0.16, 0.03, 0.12), K["lred"] if sx < 0 else K["lblue"])  # arka tepe
        b.box((sx * 0.62, L_F + 0.005, 0.62), (0.2, 0.04, 0.08), K["lblue"] if sx > 0 else K["lred"])  # ızgara flaşör
    b.region(bp, [((0, L_F - 0.16, 0), (0, 1, 0)), ((0, 0, 0.56), (0, 0, 1)), ((0, 0, 0.78), (0, 0, -1)),
                  ((0.42, 0, 0), (-1, 0, 0)), ((-0.42, 0, 0), (1, 0, 0))], K["trim"], inset=0.01, depth=-0.02)
    b.region(bp, [((0, 0, 0.5), (0, 0, -1))], K["trim"])  # alt etek
    b.rbox((0, L_F + 0.04, 0.48), (2.0, 0.16, 0.2), K["trim"], bevel=0.04)
    b.rbox((0, L_R - 0.06, 0.5), (2.0, 0.16, 0.18), K["trim"], bevel=0.04)
    # kabin kapısı yarıkları ve kolları, aynalar
    for sx in (-1, 1):
        b.box((sx * (HW + 0.002), 1.1, 1.3), (0.006, 0.02, 1.6), K["trim"])
        b.box((sx * (HW + 0.002), BOX_F + 0.06, 1.3), (0.006, 0.02, 1.6), K["trim"])
        b.box((sx * (HW + 0.01), 1.15, 1.25), (0.02, 0.18, 0.04), K["trim"])
        b.rbox((sx * (HW + 0.18), 2.05, 1.95), (0.08, 0.1, 0.34), K["trim"], bevel=0.02)
        b.cyl((sx * HW, 2.1, 1.85), (sx * (HW + 0.16), 2.06, 1.9), 0.015, m=K["trim"], seg=6)
        # yan sürgülü kapı (sağda) ve bölme pencereleri
        if sx > 0:
            for y in (BOX_F - 0.05, BOX_F - 1.3):
                b.box((HW + 0.003, y, 1.6), (0.006, 0.02, 2.0), K["trim"])
            b.box((HW + 0.004, BOX_F - 0.7, 2.25), (0.008, 0.9, 0.42), K["frost"])
        b.box((sx * (HW + 0.004), -1.6, 2.25), (0.008, 0.85, 0.38), K["frost"])
    # ---------- reflektör şerit ve yazılar ----------
    sq = 0.36
    for sx in (-1, 1):
        R = side(sx)
        y = L_R + 0.06
        k = 0
        while y + sq <= L_F - 0.25:
            if y > BOX_F - 0.05 and y < 1.25:
                y = 1.25  # kabin kapısında boşluk yok, şerit devam eder
            for row in (0, 1):
                m = K["red"] if (k + row) % 2 == 0 else K["yellow"]
                b.box((sx * (HW + 0.006), y + sq / 2, 0.78 + row * sq * 0.7), (0.008, sq, sq * 0.7), m)
            y += sq
            k += 1
        b.box((sx * (HW + 0.006), (L_R + BOX_F) / 2, 2.62), (0.008, BOX_F - L_R - 0.15, 0.08), K["red"])  # tavan çizgisi
        # yan yazılar: "112" büyük, "AMBULANS", "ACİL SAĞLIK HİZMETLERİ"
        cx = (L_R + BOX_F) / 2 - 0.2
        Mside = Matrix.Translation((sx * (HW + 0.01), 0, 0)) @ R
        # yerel x = -sx·y (yazı yüzü dışarı, okuma yönü önden arkaya değil izleyicinin sağına)
        text_mesh(b, "112", 0.78, Mside @ Matrix.Translation((-(cx - 0.9) * sx, 0, 1.85)), K["red"], 0.012)
        text_mesh(b, "AMBULANS", 0.36, Mside @ Matrix.Translation((-(cx + 0.55) * sx, 0, 1.4)), K["red"], 0.01)
        text_mesh(b, "ACİL SAĞLIK HİZMETLERİ", 0.13, Mside @ Matrix.Translation((-(cx + 0.55) * sx, 0, 1.18)), K["blue"], 0.006)
        star_of_life(b, Mside @ Matrix.Translation((-(cx + 1.55) * sx, 0.004, 1.95)), 0.26, K["blue"], K["white"])
    # kaput: aynalı AMBULANS (dikiz aynasında okunur), ön kabinde 112
    Mhood = Matrix.Translation((0, L_F - 0.36, 1.16)) @ Matrix.Rotation(-math.radians(80), 4, "X")
    text_mesh(b, "AMBULANS", 0.24, Mhood, K["red"], 0.006, mirror=True)
    text_mesh(b, "112", 0.2, Matrix.Translation((0, L_F + 0.04, 0.95)), K["red"], 0.006)
    # ---------- tavan: tepe lambası, klima ünitesi ----------
    b.rbox((0, 1.25, 2.27), (1.5, 0.34, 0.06), K["trim"], bevel=0.02)
    for sx, m in ((-1, K["lred"]), (1, K["lblue"])):
        b.rbox((sx * 0.38, 1.25, 2.36), (0.72, 0.28, 0.12), m, bevel=0.04, segs=2)
    b.rbox((0, 1.25, 2.36), (0.06, 0.3, 0.13), K["white"], bevel=0.01)
    b.rbox((0, -1.2, ROOF + 0.12), (1.1, 0.9, 0.22), K["white"], bevel=0.06)
    for sx in (-1, 1):  # bölme köşe flaşörleri
        b.rbox((sx * 0.8, BOX_F - 0.12, ROOF + 0.05), (0.26, 0.14, 0.1), K["lred"] if sx < 0 else K["lblue"], bevel=0.03)
    # ---------- iç mekân (arka kapılar açılınca görünür) ----------
    b.box((0, (BOX_F + L_R) / 2, FLOOR - 0.01), (1.9, BOX_F - L_R - 0.1, 0.02), K["floor"])
    b.box((0, BOX_F - 0.03, 1.7), (1.9, 0.02, 2.1), K["inner"])
    for sx in (-1, 1):
        b.box((sx * 0.94, (BOX_F + L_R) / 2, 1.7), (0.02, BOX_F - L_R - 0.1, 2.1), K["inner"])
        b.box((sx * 0.75, -0.6, 1.8), (0.36, 1.6, 0.5), K["inner"])  # dolaplar
    b.box((0, (BOX_F + L_R) / 2, ROOF - 0.06), (1.9, BOX_F - L_R - 0.1, 0.02), K["inner"])
    b.box((0, -1.2, ROOF - 0.08), (0.5, 1.6, 0.02), K["lamp"])
    b.box((-0.7, -0.4, 0.95), (0.4, 1.2, 0.08), K["blue"])  # yan sedir
    # arka çerçeve ve basamak
    b.box((0, L_R - 0.02, ROOF - 0.12), (2.0, 0.06, 0.16), K["white"])
    b.box((0, L_R - 0.16, 0.42), (1.6, 0.3, 0.05), K["alu"])
    b.build("Amb_Body", pivot=Matrix.Identity(4), parent=root, weighted=False)
    # ---------- tekerlekler ----------
    for name, sy, sx in (("FL", WB_F, -1), ("FR", WB_F, 1), ("RL", WB_R, -1), ("RR", WB_R, 1)):
        c = V((sx * TRACK, sy, WR))
        w = Builder()
        prof = [(-0.12, 0.22), (-0.13, WR * 0.86), (-0.11, WR), (0.11, WR), (0.13, WR * 0.86), (0.12, 0.22), (-0.12, 0.22)]
        w.lathe(prof, (0, 0, 0), K["tire"], seg=22)
        w.lathe([(sx * 0.12, 0.22), (sx * 0.13, 0.21), (sx * 0.13, 0.0)], (0, 0, 0), K["rim"], seg=22)
        for k in range(5):
            a = k * 2 * math.pi / 5
            w.box((sx * 0.132, 0.12 * math.cos(a), 0.12 * math.sin(a)), (0.01, 0.03, 0.03), K["trim"])
        bmesh.ops.transform(w.bm, matrix=Matrix.Translation(c), verts=list(w.bm.verts))
        out[f"Wheel_{name}"] = w.build(f"Wheel_{name}", pivot=Matrix.Translation(c), parent=root, weighted=False)
    # ---------- arka kapılar (menteşe dış kenarda) ----------
    for name, sx in (("RL", -1), ("RR", 1)):
        d = Builder()
        hx = sx * HW
        cx = sx * HW / 2
        d.rbox((cx, L_R - 0.03, 1.65), (HW - 0.02, 0.05, 1.95), K["white"], bevel=0.02)
        d.box((cx, L_R - 0.058, 2.15), (HW - 0.3, 0.01, 0.55), K["glass"])
        for row in (0, 1):
            for k in range(3):
                m = K["red"] if (k + row) % 2 == 0 else K["yellow"]
                d.box((cx - sx * (k - 1) * 0.3, L_R - 0.058, 0.95 + row * 0.24), (0.3, 0.006, 0.24), m)
        d.box((sx * 0.06, L_R - 0.062, 1.5), (0.04, 0.02, 0.2), K["trim"])
        Mr = Matrix.Translation((cx, L_R - 0.062, 1.62)) @ Matrix.Rotation(math.pi, 4, "Z")
        text_mesh(d, "112" if sx < 0 else "ACİL", 0.32, Mr, K["red"], 0.005)
        out[f"Door_{name}"] = d.build(f"Door_{name}", pivot=Matrix.Translation((hx, L_R, 1.65)), parent=root, weighted=False)
    # ---------- sedye ----------
    s = Builder()
    SY, SZ = -1.25, FLOOR
    for sx in (-1, 1):
        s.cyl((sx * 0.27, SY - 0.95, SZ + 0.32), (sx * 0.27, SY + 0.95, SZ + 0.32), 0.02, m=K["alu"], seg=8)
        for sy in (-0.85, 0.85):
            s.cyl((sx * 0.25, SY + sy, SZ + 0.06), (sx * 0.27, SY + sy, SZ + 0.32), 0.016, m=K["alu"], seg=6)
            s.cyl((sx * 0.25 - 0.03, SY + sy, SZ + 0.05), (sx * 0.25 + 0.03, SY + sy, SZ + 0.05), 0.05, m=K["tire"], seg=10)
    s.rbox((0, SY, SZ + 0.38), (0.58, 1.95, 0.1), K["pad"], bevel=0.03, segs=2)
    s.rbox((0, SY + 0.75, SZ + 0.47), (0.46, 0.34, 0.1), K["sheet"], bevel=0.04, segs=2)  # yastık
    s.rbox((0, SY - 0.25, SZ + 0.44), (0.6, 1.3, 0.03), K["sheet"], bevel=0.01)
    for sy in (-0.3, 0.35):  # kemerler
        s.box((0, SY + sy, SZ + 0.46), (0.62, 0.06, 0.012), K["trim"])
    out["Stretcher"] = s.build("Stretcher", pivot=Matrix.Translation((0, SY, SZ)), parent=root, weighted=False)
    out["root"] = root
    return out


if __name__ == "__main__":
    lib.reset()
    top = empty("Ambulance_Root", size=1)
    parts = build(top)
    out = os.path.join(lib.ASSETS, "ambulance.glb")
    lib.export_glb(top, out, draco=True)
    tris = sum(len(p.vertices) - 2 for o in lib.descendants(top) if o.type == "MESH" for p in o.data.polygons)
    print("UCGEN ambulans", tris, os.path.getsize(out) // 1024, "KB")
    if "--preview" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "ambulance.blend"))
