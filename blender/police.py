"""Polis ekip otosu -> assets/police.glb

Türkiye polis tarzı sedan: beyaz gövde, lacivert alt etek ve kapılarda mavi
şerit, yanlarda ve bagajda "POLİS", arka çamurlukta "155", kaputta aynalı
"POLİS", tavanda kırmızı-mavi tepe lambası (light bar), ızgarada flaşörler.
Kovalamaca (web/src/police.js) bu modeli kullanır.

Kök "Police": orijin yerde, dingiller arası ortada; +Y ileri (three'de -Z).
Nesneler: Pol_Body, Wheel_FL/FR/RL/RR (aks ortasında, yerel X ekseninde döner).
Işık malzemeleri Pol_LightRed / Pol_LightBlue: oyun yanıp söndürür.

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
from ambulance import side, text_mesh  # noqa: E402

L_F, L_R = 2.32, -2.34     # ön ve arka uç (y)
HW = 0.9                   # yarı genişlik
WB_F, WB_R = 1.38, -1.32   # aks konumları
WR = 0.32                  # tekerlek yarıçapı
TRACK = 0.79
BELT = 0.86                # cam alt çizgisi


def materials():
    return dict(
        white=mat("Pol_White", (0.88, 0.89, 0.9), metal=0.25, rough=0.3, coat=0.9, coat_rough=0.05),
        navy=mat("Pol_Navy", (0.015, 0.03, 0.12), metal=0.4, rough=0.3, coat=0.8, coat_rough=0.06),
        blue=mat("Pol_Blue", (0.02, 0.2, 0.75), rough=0.35, emit=(0.0, 0.05, 0.25), strength=0.4),
        glass=mat("Pol_Glass", (0.02, 0.03, 0.04), metal=0.2, rough=0.05),
        trim=mat("Pol_Trim", (0.025, 0.025, 0.028), rough=0.6),
        tire=mat("Pol_Tire", (0.02, 0.02, 0.02), rough=0.9),
        rim=mat("Pol_Rim", (0.55, 0.56, 0.58), metal=1.0, rough=0.3),
        head=mat("Pol_Head", (1, 1, 1), emit=(1, 0.96, 0.88), strength=4),
        tail=mat("Pol_Tail", (0.5, 0.02, 0.02), emit=(1, 0.05, 0.03), strength=2),
        lred=mat("Pol_LightRed", (1.0, 0.05, 0.04), emit=(1.0, 0.04, 0.02), strength=6),
        lblue=mat("Pol_LightBlue", (0.05, 0.2, 1.0), emit=(0.02, 0.18, 1.0), strength=6),
    )


def build(parent):
    K = materials()
    out = {}
    root = empty("Police", (0, 0, 0), parent=parent, size=0.6)
    b = Builder()
    # ---------- alt gövde: kaput, kapılar, bagaj ----------
    body = [(L_F, 0.7, 0.32, 0.52, 0.78, 0.78, 3, 3), (L_F - 0.1, 0.78, 0.27, 0.54, 0.87, 0.87, 5, 5),
            (1.5, 0.84, 0.25, 0.55, 0.9, 0.9, 7, 7), (-1.55, BELT + 0.04, 0.25, 0.55, 0.9, 0.9, 7, 7),
            (L_R + 0.12, BELT + 0.02, 0.28, 0.57, 0.86, 0.86, 5, 5), (L_R, 0.82, 0.34, 0.6, 0.8, 0.8, 3, 3)]
    rings = [lib.ring2(*s, seg=36) for s in lib.catmull(body, 3)]
    bp = b.tag(b.loft(rings, K["white"]))
    # kabin: eğik ön ve arka cam, tavan
    cab = [(1.3, BELT + 0.02, BELT - 0.05, BELT, 0.8, 0.88, 3, 5), (0.62, 1.42, BELT - 0.05, 1.05, 0.72, 0.87, 4, 6),
           (-0.55, 1.44, BELT - 0.05, 1.05, 0.72, 0.88, 4, 6), (-1.4, BELT + 0.06, BELT - 0.05, BELT + 0.02, 0.8, 0.88, 3, 5)]
    rings = [lib.ring2(*s, seg=36) for s in lib.catmull(cab, 3)]
    cp = b.tag(b.loft(rings, K["white"]))
    b.region(cp, [((0, 0, BELT + 0.07), (0, 0, 1)), ((0, 0, 1.36), (0, 0, -1))], K["glass"], inset=0.01, depth=-0.01)
    # lacivert alt yarı ve kapılarda mavi şerit
    b.region(bp, [((0, 0, 0.58), (0, 0, -1))], K["navy"])
    for sx in (-1, 1):
        b.box((sx * (HW + 0.004), -0.05, 0.66), (0.008, 3.2, 0.07), K["blue"])
        # kapı yarıkları ve kolları, aynalar
        for y in (1.2, 0.02, -1.1):
            b.box((sx * (HW + 0.003), y, 0.62), (0.006, 0.018, 0.62), K["trim"])
        for y in (0.75, -0.4):
            b.box((sx * (HW + 0.01), y, 0.78), (0.02, 0.16, 0.035), K["trim"])
        b.rbox((sx * (HW + 0.13), 1.12, 1.0), (0.08, 0.1, 0.12), K["navy"], bevel=0.02)
    # farlar, ızgara, tamponlar, stoplar
    for sx in (-1, 1):
        b.region(bp, [((0, L_F - 0.22, 0), (0, 1, 0)), ((0, 0, 0.6), (0, 0, 1)), ((0, 0, 0.72), (0, 0, -1)),
                      ((sx * 0.42, 0, 0), (sx, 0, 0)), ((sx * 0.8, 0, 0), (-sx, 0, 0))], K["head"], inset=0.01, depth=-0.005)
        b.region(bp, [((0, L_R + 0.2, 0), (0, -1, 0)), ((0, 0, 0.7), (0, 0, 1)), ((0, 0, 0.84), (0, 0, -1)),
                      ((sx * 0.45, 0, 0), (sx, 0, 0)), ((sx * 0.84, 0, 0), (-sx, 0, 0))], K["tail"], inset=0.01, depth=-0.005)
        b.box((sx * 0.3, L_F + 0.01, 0.5), (0.16, 0.03, 0.05), K["lblue"] if sx > 0 else K["lred"])  # ızgara flaşör
        b.box((sx * 0.3, L_R - 0.01, 0.92), (0.2, 0.03, 0.04), K["lred"] if sx < 0 else K["lblue"])  # arka cam altı
    b.region(bp, [((0, L_F - 0.15, 0), (0, 1, 0)), ((0, 0, 0.44), (0, 0, 1)), ((0, 0, 0.58), (0, 0, -1)),
                  ((0.38, 0, 0), (-1, 0, 0)), ((-0.38, 0, 0), (1, 0, 0))], K["trim"], inset=0.01, depth=-0.02)
    b.rbox((0, L_F + 0.03, 0.38), (1.75, 0.12, 0.16), K["trim"], bevel=0.04)
    b.rbox((0, L_R - 0.04, 0.42), (1.75, 0.12, 0.14), K["trim"], bevel=0.04)
    # ---------- yazılar ----------
    for sx in (-1, 1):
        Mside = Matrix.Translation((sx * (HW + 0.012), 0, 0)) @ side(sx)
        text_mesh(b, "POLİS", 0.3, Mside @ Matrix.Translation((-0.1 * sx, 0, 0.47)), K["white"], 0.008)
        text_mesh(b, "155", 0.2, Mside @ Matrix.Translation((1.75 * sx, 0, 0.72)), K["navy"], 0.006)
    Mhood = Matrix.Translation((0, L_F - 0.55, 0.8)) @ Matrix.Rotation(-math.radians(84), 4, "X")
    text_mesh(b, "POLİS", 0.22, Mhood, K["navy"], 0.005, mirror=True)
    Mrear = Matrix.Translation((0, L_R - 0.02, 0.62)) @ Matrix.Rotation(math.pi, 4, "Z")
    text_mesh(b, "POLİS", 0.16, Mrear, K["white"], 0.005)
    Mroof = Matrix.Translation((0, -0.95, 1.43)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    text_mesh(b, "155", 0.42, Mroof, K["navy"], 0.004)  # tavan numarası (helikopterden okunur)
    # ---------- tavan: tepe lambası ----------
    b.rbox((0, 0.0, 1.47), (1.25, 0.26, 0.05), K["trim"], bevel=0.02)
    for sx, m in ((-1, K["lred"]), (1, K["lblue"])):
        b.rbox((sx * 0.33, 0.0, 1.55), (0.6, 0.22, 0.1), m, bevel=0.035, segs=2)
    b.rbox((0, 0.0, 1.55), (0.07, 0.24, 0.11), K["white"], bevel=0.01)
    b.build("Pol_Body", pivot=Matrix.Identity(4), parent=root, weighted=False)
    # ---------- tekerlekler ----------
    for name, sy, sx in (("FL", WB_F, -1), ("FR", WB_F, 1), ("RL", WB_R, -1), ("RR", WB_R, 1)):
        c = V((sx * TRACK, sy, WR))
        w = Builder()
        prof = [(-0.1, 0.2), (-0.11, WR * 0.86), (-0.095, WR), (0.095, WR), (0.11, WR * 0.86), (0.1, 0.2), (-0.1, 0.2)]
        w.lathe(prof, (0, 0, 0), K["tire"], seg=22)
        w.lathe([(sx * 0.1, 0.2), (sx * 0.11, 0.19), (sx * 0.11, 0.0)], (0, 0, 0), K["rim"], seg=22)
        for k in range(5):
            a = k * 2 * math.pi / 5
            w.box((sx * 0.112, 0.11 * math.cos(a), 0.11 * math.sin(a)), (0.01, 0.04, 0.025), K["trim"])
        bmesh.ops.transform(w.bm, matrix=Matrix.Translation(c), verts=list(w.bm.verts))
        out[f"Wheel_{name}"] = w.build(f"Wheel_{name}", pivot=Matrix.Translation(c), parent=root, weighted=False)
    out["root"] = root
    return out


if __name__ == "__main__":
    lib.reset()
    top = empty("Police_Root", size=1)
    build(top)
    out = os.path.join(lib.ASSETS, "police.glb")
    lib.export_glb(top, out, draco=True)
    tris = sum(len(p.vertices) - 2 for o in lib.descendants(top) if o.type == "MESH" for p in o.data.polygons)
    print("UCGEN polis", tris, os.path.getsize(out) // 1024, "KB")
    if "--preview" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", "police.blend"))
