"""PMG sürülebilir arabalar: İmpala (60'lar uzun hardtop) ve Cabrio (üstü açık)
-> assets/impala.glb, assets/cabrio.glb

Hiyerarşi ATV ile aynıdır (oyun kodu adlarla bulur, quad=1, car=1):

  PMG_<id> (kök, yerde, dingil mesafesinin ortası; +Y ileri)
  ├─ Body            kaporta, camlar, tamponlar, iç kabin
  │  ├─ Taillight, Exhaust_1/2 (boş)
  ├─ Wheel_Rear      arka aks: iki tekerlek tek parça; yerel X etrafında döner
  ├─ Knuckle_L/R     ön aks taşıyıcıları (boş): yerel Y etrafında döner
  │  └─ Wheel_FL/FR
  ├─ Steer           direksiyon simidi; yerel Z = kolon ekseni
  │  └─ Grip_L/R     simitte eller (boş)
  ├─ Headlight, Seat, Peg_L/R (pedallar)
  └─ Rider_Armature  sol koltukta oturan sürücü (blender/rider.py)

Kullanım: blender -b -P blender/car_ride.py [-- impala|cabrio]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import lib  # noqa: E402
from lib import V, Builder, empty, look, mat  # noqa: E402
from rider import build_rider, rider_mats  # noqa: E402

CARS = {
    # İmpala '67: siyah, kanatsız uzun gövde, arka çamurlukta "kola şişesi" kalça,
    # yatık arka camlı tavan, ızgaranın içinde dörtlü far, arkada üçer dikdörtgen stop
    "impala": dict(
        L=5.45, wb=3.0, r=0.36, track=0.81, paint=(0.008, 0.008, 0.01), roof=True, whitewall=False, fins=False,
        body=[(2.72, .76, .34, .55, .86, .84, 2.6, 3), (2.64, .84, .28, .56, .97, .95, 5, 4),
              (1.9, .86, .27, .56, .98, .97, 6, 5), (0.2, .86, .27, .56, .97, .96, 6, 5),
              (-0.9, .87, .28, .57, 1.0, .98, 6, 5), (-1.6, .88, .28, .57, 1.02, 1.0, 6, 5),
              (-2.5, .87, .31, .58, .99, .97, 5, 4), (-2.73, .84, .36, .60, .94, .92, 3, 3)],
        cabin=[(0.80, .87, .80, .83, .86, .90, 2.6, 4), (0.10, 1.31, .80, 1.0, .80, .90, 3, 4),
               (-0.85, 1.32, .82, 1.0, .80, .90, 3, 4), (-1.55, 1.13, .84, .96, .85, .91, 3, 4),
               (-2.08, .88, .86, .87, .90, .92, 2.6, 4)],
        hip=(-0.42, -0.35, 0.60), top=30, accel=5.6, hp=250, kg=1650,
    ),
    # modern üstü açık: kırmızı, kısa, ön cam çerçevesi ve iki koltuk
    "cabrio": dict(
        L=4.35, wb=2.55, r=0.33, track=0.79, paint=(0.55, 0.02, 0.02), roof=False, whitewall=False, fins=False,
        body=[(2.17, .64, .32, .48, .72, .72, 2.4, 3), (2.07, .76, .27, .52, .88, .86, 4, 4),
              (1.4, .82, .25, .54, .92, .90, 5, 5), (0.0, .84, .25, .55, .93, .91, 5, 5),
              (-1.4, .86, .27, .57, .92, .90, 5, 5), (-2.07, .86, .33, .59, .88, .86, 4, 4),
              (-2.18, .80, .40, .60, .74, .74, 2.4, 3)],
        cabin=None,
        hip=(-0.40, -0.25, 0.56), top=62, accel=8.4, hp=340, kg=1500,
    ),
}


def build(cid):
    S = CARS[cid]
    lib.reset()
    PAINT = mat(f"{cid}_Paint", S["paint"], metal=0.45, rough=0.3, coat=1.0, coat_rough=0.03)
    GLASS = mat(f"{cid}_Glass", (0.05, 0.07, 0.08), metal=0.1, rough=0.04, alpha=0.32, double=True)
    TRIM = mat("Car_Trim", (0.02, 0.02, 0.022), rough=0.6)
    CHROME = mat("Chrome", (0.92, 0.92, 0.94), metal=1.0, rough=0.06)
    TIRE = mat("Car_Tire", (0.02, 0.02, 0.02), rough=0.9)
    WALL = mat("Whitewall", (0.85, 0.84, 0.8), rough=0.6)
    INTER = mat(f"{cid}_Interior", (0.03, 0.03, 0.032) if cid == "impala" else (0.06, 0.05, 0.045), rough=0.7)
    HEAD = mat("Car_Head", (1, 1, 1), emit=(1, 0.95, 0.85), strength=5)
    TAIL = mat("Car_Tail", (0.5, 0.02, 0.02), emit=(1, 0.05, 0.03), strength=3)

    L, wb, R, tr = S["L"], S["wb"], S["r"], S["track"]
    FA, RA = V((0, wb / 2, R)), V((0, -wb / 2, R))
    root = empty(f"PMG_{cid}", size=0.5)

    # ============ Gövde ============
    body = Builder()
    rings = [lib.ring2(*s, seg=36) for s in lib.catmull(S["body"], 3)]
    bpid = body.tag(body.loft(rings, PAINT))
    zb = max(s[1] for s in S["body"])
    yF, yR = S["body"][0][0], S["body"][-1][0]
    # tekerlek kemerleri: koyu iç
    for c in (FA, RA):
        for sx in (-1, 1):
            body.region(bpid, [((0, c.y - R - 0.12, 0), (0, 1, 0)), ((0, c.y + R + 0.12, 0), (0, -1, 0)),
                               ((0, 0, R + 0.32), (0, 0, -1)), ((sx * 0.7, 0, 0), (sx, 0, 0))], TRIM,
                        inset=0.01, depth=-0.03)
    if S["cabin"]:
        rings = [lib.ring2(*s, seg=36) for s in lib.catmull(S["cabin"], 3)]
        cpid = body.tag(body.loft(rings, PAINT))
        zt = max(s[1] for s in S["cabin"])
        if cid == "impala":
            # '67: yan camlar C direğine kadar; kalın boyalı C direği; ayrı, yatık arka cam
            body.region(cpid, [((0, 0, zb + 0.04), (0, 0, 1)), ((0, 0, zt - 0.06), (0, 0, -1)),
                               ((0, -1.28, 0), (0, 1, 0))], GLASS, inset=0.006, depth=-0.01)
            body.region(cpid, [((0, 0, zb + 0.06), (0, 0, 1)), ((0, 0, zt - 0.05), (0, 0, -1)),
                               ((0, -1.5, 0), (0, -1, 0)), ((0.6, 0, 0), (-1, 0, 0)), ((-0.6, 0, 0), (1, 0, 0))],
                        GLASS, inset=0.006, depth=-0.01)
        else:
            body.region(cpid, [((0, 0, zb + 0.04), (0, 0, 1)), ((0, 0, zt - 0.06), (0, 0, -1))], GLASS, inset=0.006,
                        depth=-0.01)
    else:
        # üstü açık: kabin boşluğu koyu, ön cam çerçevesi, koltuk sırtları, arkada koruma çemberleri
        body.region(bpid, [((0, 0.55, 0), (0, -1, 0)), ((0, -1.25, 0), (0, 1, 0)), ((0, 0, zb - 0.06), (0, 0, 1)),
                           ((0.78, 0, 0), (-1, 0, 0)), ((-0.78, 0, 0), (1, 0, 0))], INTER, inset=0.01, depth=-0.04)
        ws = Matrix.Rotation(math.radians(58), 4, "X")  # üst kenar arkaya yatık
        wc = V((0, 0.80, zb + 0.2))
        wd = V((0, -math.sin(math.radians(58)), math.cos(math.radians(58))))
        body.rbox(wc, (1.6, 0.01, 0.5), GLASS, rot=ws, bevel=0.04, segs=2)
        for sx in (-1, 1):
            body.rbox(wc + V((sx * 0.8, 0, 0)), (0.05, 0.05, 0.52), TRIM, rot=ws, bevel=0.01)
        body.rbox(wc + wd * 0.26, (1.64, 0.06, 0.05), TRIM, rot=ws, bevel=0.01)
        for sx in (-1, 1):
            sc = V((sx * 0.42, S["hip"][1] - 0.2, zb + 0.22))
            body.rbox(sc, (0.5, 0.14, 0.62), INTER, rot=Matrix.Rotation(math.radians(-12), 4, "X"), bevel=0.06, segs=3)
            body.rbox(sc + V((0, -0.03, 0.42)), (0.26, 0.1, 0.2), INTER, bevel=0.04, segs=2)  # başlık
            hoop = [V((sx * 0.62, -1.2, zb - 0.02)), V((sx * 0.62, -1.24, zb + 0.32)), V((sx * 0.22, -1.24, zb + 0.32)),
                    V((sx * 0.22, -1.2, zb - 0.02))]
            body.sweep(lib.smooth_path(hoop, 3), 0.03, CHROME, seg=10)
    # gösterge paneli ve kolon (iç)
    hx, hy, hz = S["hip"]
    body.rbox((0, hy + 0.78, zb - 0.03), (1.5, 0.26, 0.14), INTER, bevel=0.04, segs=2)
    # farlar, ızgara, stoplar
    for sx in (-1, 1):
        hz_ = 0.56 if cid == "impala" else 0.6  # '67: farlar ızgara bandının içinde
        for k, ox in enumerate((0.52, 0.74) if cid == "impala" else (0.62,)):
            body.lathe([(0.0, 0.085), (0.02, 0.085), (0.03, 0.0)], (sx * ox, yF + 0.03, hz_), CHROME, seg=20, axis="Y")
            body.lathe([(0.0, 0.07), (0.024, 0.0)], (sx * ox, yF + 0.06, hz_), HEAD, seg=20, axis="Y")
        if cid == "impala":
            for k in range(3):  # '67: yan yana üçer dikdörtgen stop, krom çerçeveli
                q = V((sx * (0.3 + k * 0.21), yR - 0.0, 0.6))
                body.rbox(q, (0.18, 0.04, 0.1), CHROME, bevel=0.02, segs=2)
                body.rbox(q + V((0, -0.015, 0)), (0.15, 0.03, 0.075), TAIL, bevel=0.015, segs=2)
        else:
            body.rbox((sx * 0.55, yR + 0.02, 0.7), (0.32, 0.03, 0.08), TAIL, bevel=0.02)
    if cid == "impala":
        # tam genişlikte koyu ızgara bandı, yatay krom çubuklar, ortada amblem
        body.rbox((0, yF + 0.02, 0.56), (1.72, 0.06, 0.22), TRIM, bevel=0.02)
        for k in range(5):
            body.box((0, yF + 0.055, 0.475 + k * 0.042), (1.0, 0.01, 0.008), CHROME)
        body.rbox((0, yF + 0.06, 0.56), (0.16, 0.02, 0.07), CHROME, bevel=0.02, segs=2)
        body.rbox((0, yF + 0.03, 0.68), (1.76, 0.04, 0.025), CHROME, bevel=0.01)  # üst krom çıta
        body.rbox((0, yR - 0.01, 0.6), (1.74, 0.03, 0.16), TRIM, bevel=0.02)  # arka panel
    else:
        body.rbox((0, yF + 0.0, 0.5), (1.0, 0.06, 0.16), TRIM, bevel=0.02)  # ızgara
    # tamponlar
    for y_, d in ((yF + 0.06, 1), (yR - 0.06, -1)):
        body.rbox((0, y_, 0.38), (1.9, 0.12, 0.13), CHROME if cid == "impala" else PAINT, bevel=0.05, segs=3)
    # yan krom çıtalar (İmpala '67; kanat yok)
    if cid == "impala":
        for sx in (-1, 1):
            body.rbox((sx * 0.99, 0.0, 0.42), (0.02, 4.6, 0.03), CHROME, bevel=0.01, segs=1)  # alt krom marşpiyel
            body.rbox((sx * 0.86, -0.4, 0.86), (0.02, 2.6, 0.02), CHROME, bevel=0.005, segs=1)  # cam altı çıtası
    # aynalar
    for sx in (-1, 1):
        body.rbox((sx * 1.04, 0.55, zb + 0.12), (0.12, 0.06, 0.08), CHROME, bevel=0.02, segs=2)
    tail_p = V((0, yR - 0.02, 0.7))
    ex_end = V((0.45, yR - 0.08, 0.28))
    body.cyl(ex_end + V((0, 0.4, 0)), ex_end, 0.04, m=CHROME, seg=12)
    body_ob = body.build("Body", pivot=Matrix.Identity(4), parent=root)
    empty("Taillight", tail_p, parent=body_ob, size=0.05)
    for n in ("Exhaust_1", "Exhaust_2"):
        empty(n, ex_end, rot=look(V((0, -1, 0.02))), parent=body_ob, size=0.05)
    empty("Headlight", V((0, yF + 0.05, 0.6)), rot=look((0, 1, -0.05)), parent=root, size=0.05)

    # ============ Tekerlekler ============
    def wheel(b, c, side):
        prof = [(-0.11, R * 0.6), (-0.12, R * 0.86), (-0.1, R), (0.1, R), (0.12, R * 0.86), (0.11, R * 0.6),
                (-0.11, R * 0.6)]
        b.lathe(prof, c, TIRE, seg=24)
        if S["whitewall"]:
            b.lathe([(side * 0.121, R * 0.62), (side * 0.123, R * 0.8)], c, WALL, seg=24)
        b.lathe([(side * 0.11, R * 0.6), (side * 0.12, R * 0.5), (side * 0.13, R * 0.2), (side * 0.135, 0.0)],
                c, CHROME, seg=24)

    for sx, side in ((-1, "L"), (1, "R")):
        kc = FA + V((sx * tr, 0, 0))
        kn = empty(f"Knuckle_{side}", kc, parent=root, size=0.08)
        w = Builder()
        wheel(w, (0, 0, 0), sx)
        bmesh.ops.transform(w.bm, matrix=Matrix.Translation(kc), verts=list(w.bm.verts))
        w.build(f"Wheel_F{side}", pivot=Matrix.Translation(kc), parent=kn)
    rear = Builder()
    for sx in (-1, 1):
        wheel(rear, (sx * tr, 0, 0), sx)
    rear.cyl((-tr + 0.1, 0, 0), (tr - 0.1, 0, 0), 0.03, m=TRIM, seg=8)
    bmesh.ops.transform(rear.bm, matrix=Matrix.Translation(RA), verts=list(rear.bm.verts))
    rear.build("Wheel_Rear", pivot=Matrix.Translation(RA), parent=root)

    # ============ Direksiyon ============
    tilt = math.radians(62)  # kolon dikeyden 62° yatık: simit sürücüye bakar
    UP = V((0, -math.sin(tilt), math.cos(tilt)))
    HB = V((hx, hy + 0.58, zb + 0.1))  # simit merkezi
    STEER_M = Matrix.Translation(HB) @ Matrix.Rotation(tilt, 4, "X")
    st = Builder()
    rim_r = 0.19
    ring = [STEER_M @ V((math.cos(a) * rim_r, math.sin(a) * rim_r, 0)) for a in
            [2 * math.pi * k / 24 for k in range(25)]]
    st.sweep(ring, 0.018, TRIM if cid == "cabrio" else CHROME, seg=8, caps=False)
    for a in (math.pi / 2 + 0.3, math.pi * 1.5, -0.3 + math.pi / 2 + math.pi):
        st.sweep([HB, STEER_M @ V((math.cos(a) * rim_r, math.sin(a) * rim_r, 0))], 0.012, TRIM, seg=6)
    st.cyl(HB - UP * 0.02, HB + UP * 0.02, 0.05, m=TRIM, seg=14)
    st.cyl(HB - UP * 0.02, HB - UP * 0.4, 0.025, m=TRIM, seg=8)
    steer = st.build("Steer", pivot=STEER_M, parent=root)
    GRIP = {"L": STEER_M @ V((-rim_r, 0.02, 0.02)), "R": STEER_M @ V((rim_r, 0.02, 0.02))}
    for side, g in GRIP.items():
        empty(f"Grip_{side}", g, parent=steer, size=0.04)

    # ============ Sürücü ============
    hip = V((hx, hy, hz))
    empty("Seat", hip, parent=root, size=0.05)
    peg = {}
    for sx, s in ((-1, "L"), (1, "R")):
        a = V((hx + sx * 0.12, hy + 0.82, 0.32))
        peg[s] = (a, a + V((0, 0.14, 0.08)))
        empty(f"Peg_{s}", a, parent=root, size=0.04)
    build_rider(root, {
        "grip": GRIP, "steer_pivot": HB, "steer_axis": UP, "hip": hip,
        "lean": 8.0, "reach": 0.9,
        "peg": peg, "foot_down": peg["L"],
        "knee_pole": (0.2, 0.8, 0.6), "style": "naked",
        "mats": rider_mats(cid, (0.12, 0.12, 0.14) if cid == "impala" else (0.85, 0.85, 0.86), (0.08, 0.1, 0.18),
                           (0.03, 0.03, 0.03), accent=S["paint"]),
        "steer_max": 32.0,
    })

    root["pmg"] = 1
    root["bike_id"] = cid
    root["quad"] = 1
    root["car"] = 1
    root["collide_r"] = 1.05
    root["wheelbase"] = float(wb)
    root["wheel_radius_front"] = R
    root["wheel_radius_rear"] = R
    root["track_front"] = 2 * tr
    root["track_rear"] = 2 * tr
    root["steer_max_deg"] = 32.0
    out = os.path.join(lib.ASSETS, f"{cid}.glb")
    lib.export_glb(root, out, animations=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", f"{cid}.blend"))
    tris = sum(len(p.vertices) - 2 for o in lib.descendants(root) if o.type == "MESH" for p in o.data.polygons)
    print("UCGEN", cid, tris)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for cid in argv or list(CARS):
        build(cid)
