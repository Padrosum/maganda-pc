"""PMG Cross (Motocross / Enduro): CR* 450 -> assets/cross.glb

Uzun stroklu ters çatal, yüksek ön çamurluk (gaga), 21"/18" telli jant ve
dişli arazi lastikleri, yüksek yerden yükseklik, ince alüminyum çevre şasi,
tek silindir motor, kuyruk altı yüksek egzoz, uzun düz cross selesi,
çapraz destekli geniş gidon ve el korumaları.

Kullanım: blender -b -P blender/cross.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import lib  # noqa: E402
import parts  # noqa: E402
from lib import V, Builder, empty, look, mat, rrect  # noqa: E402
from rider import build_rider, rider_mats  # noqa: E402


def lin(hex_):
    h = hex_.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def ry(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def knobby_wheel(name, c, R, rim_r, tw, front, parent, M):
    """Telli jant + dişli (knobby) arazi lastiği + dalgalı disk / büyük arka dişli."""
    b = Builder()
    H = R - rim_r
    half = [(0.40, 0.00), (0.47, 0.12), (0.50, 0.36), (0.48, 0.62),
            (0.42, 0.84), (0.28, 0.96), (0.0, 1.0)]
    prof = [(x * tw, rim_r + h * H) for x, h in half]
    prof = prof + [(-x, r) for x, r in reversed(prof[:-1])]
    prof = prof + [(-0.38 * tw, rim_r - 0.008), (0.38 * tw, rim_r - 0.008), prof[0]]
    b.lathe(prof, (0, 0, 0), M["rubber"], seg=40)

    # Lastik dişleri (knobs): merkez + iki yan sıra
    n_knobs = 24
    for i in range(n_knobs):
        a = 2 * math.pi * i / n_knobs
        rot = Matrix.Rotation(a, 4, "X")
        # orta diş (dönüşümlü)
        r_mid = R + 0.008
        if i % 2 == 0:
            b.rbox((0, r_mid * math.sin(a), r_mid * math.cos(a)), (tw * 0.42, 0.022, 0.018),
                   M["rubber"], rot=rot, bevel=0.004, segs=1)
        else:
            for sx in (-1, 1):
                b.rbox((sx * tw * 0.20, r_mid * math.sin(a), r_mid * math.cos(a)),
                       (tw * 0.22, 0.020, 0.018), M["rubber"], rot=rot, bevel=0.004, segs=1)
        # yan omuz dişleri
        a2 = a + math.pi / n_knobs
        rot2 = Matrix.Rotation(a2, 4, "X")
        for sx in (-1, 1):
            b.rbox((sx * tw * 0.41, (R - 0.008) * math.sin(a2), (R - 0.008) * math.cos(a2)),
                   (tw * 0.18, 0.024, 0.020), M["rubber"],
                   rot=rot2 @ ry(sx * 24), bevel=0.004, segs=1)

    # Jant çemberi (siyah anodize)
    w = tw * 0.38
    rprof = [(-w, rim_r - 0.003), (-w, rim_r + 0.012), (-w + 0.008, rim_r + 0.014), (-w + 0.010, rim_r - 0.004),
             (-w * 0.45, rim_r - 0.020), (w * 0.45, rim_r - 0.020), (w - 0.010, rim_r - 0.004),
             (w - 0.008, rim_r + 0.014), (w, rim_r + 0.012), (w, rim_r - 0.003),
             (w * 0.55, rim_r - 0.028), (-w * 0.55, rim_r - 0.028), (-w, rim_r - 0.003)]
    b.lathe(rprof, (0, 0, 0), M["wheel"], seg=40)

    # Göbek + 24 çapraz çelik tel
    parts.hub(b, 0.11 if front else 0.14, M["hub"], r=0.048)
    n_sp = 24
    for i in range(n_sp):
        sx = 1 if i % 2 == 0 else -1
        a0 = 2 * math.pi * i / n_sp
        a1 = a0 + sx * 0.24
        p0 = V((sx * (0.036 if front else 0.044), 0.042 * math.cos(a0), 0.042 * math.sin(a0)))
        p1 = V((sx * 0.006, (rim_r - 0.018) * math.cos(a1), (rim_r - 0.018) * math.sin(a1)))
        b.cyl(p0, p1, 0.0028, m=M["chrome"], seg=5)

    if front:
        # Tek büyük ön dalgalı arazi diski (sol)
        parts.disc(b, -0.062, 0.138, 0.095, M["steel"], M["alu"], M["cast"], wave=12)
    else:
        parts.disc(b, 0.068, 0.118, 0.082, M["steel"], M["alu"], M["cast"], wave=10, holes=False, carrier_r=0.06)
        # Büyük motocross arka dişlisi (50 diş)
        parts.sprocket(b, -0.074, 0.128, M["hub"], teeth=48)

    b.cyl((-0.09, 0, 0), (0.09, 0, 0), 0.012, m=M["chrome"], seg=10)
    bmesh.ops.transform(b.bm, matrix=Matrix.Translation(c), verts=list(b.bm.verts))
    return b.build(name, pivot=Matrix.Translation(c), parent=parent)


def build():
    lib.reset()
    bid = "cross"
    WB = 1.48
    rF, rR = 0.365, 0.345  # 21" ön, 18" arka arazi tekeri
    RAKE = math.radians(27.0)
    UP = V((0, -math.sin(RAKE), math.cos(RAKE)))

    P1 = mat("cross_Red", lin("#e0241c"), metal=0.12, rough=0.32, coat=0.9, coat_rough=0.04)
    P2 = mat("cross_White", lin("#f0f2f4"), metal=0.05, rough=0.35, coat=0.8, coat_rough=0.05)
    DARK = mat("Plastic_Dark", (0.012, 0.012, 0.014), rough=0.58)
    MATTE = mat("Plastic_Matte", (0.02, 0.02, 0.022), rough=0.82)
    FRAME = mat("cross_Frame", (0.72, 0.74, 0.77), metal=0.95, rough=0.25)
    WHEEL = mat("cross_Wheel", (0.02, 0.022, 0.025), metal=0.6, rough=0.32)
    HUB = mat("cross_Hub", lin("#c81d18"), metal=0.85, rough=0.28)
    FORK = mat("cross_Fork", lin("#d6ad42"), metal=1.0, rough=0.20)
    FORK_IN = mat("Fork_Inner", (0.78, 0.78, 0.80), metal=1.0, rough=0.06)
    CHROME = mat("Chrome", (0.92, 0.92, 0.94), metal=1.0, rough=0.06)
    STEEL = mat("Steel_Disc", (0.55, 0.55, 0.57), metal=1.0, rough=0.32)
    ALU = mat("Engine_Alu", (0.56, 0.57, 0.60), metal=1.0, rough=0.35)
    ALU_B = mat("Alu_Brushed", (0.74, 0.75, 0.78), metal=1.0, rough=0.22)
    CAST = mat("Engine_Black", (0.04, 0.04, 0.045), metal=0.5, rough=0.45)
    RUBBER = mat("Rubber", (0.018, 0.018, 0.019), rough=0.88)
    SEAT = mat("cross_Seat", lin("#b81a18"), rough=0.82)
    HEAD = mat("Lamp_LED", (1, 1, 1), emit=(0.9, 0.95, 1.0), strength=9)
    TAIL = mat("Lamp_Tail", (0.4, 0.0, 0.0), emit=(1, 0.04, 0.02), strength=6)
    EXH = mat("Exhaust_Ti", (0.48, 0.42, 0.36), metal=1.0, rough=0.26)
    SPRING = mat("cross_Spring", lin("#e0241c"), metal=0.2, rough=0.35, coat=0.8)

    FA = V((0, WB / 2, rF))
    RA = V((0, -WB / 2, rR))
    HB = FA + UP * ((0.86 - rF) / math.cos(RAKE))  # uzun stroklu yüksek direksiyon kafası
    HT = HB + UP * 0.16
    STEER_M = Matrix.Translation(HB) @ Matrix.Rotation(RAKE, 4, "X")
    SP = V((0, RA.y + 0.58, 0.47))

    root = empty(f"PMG_{bid}", size=0.5)

    # ============ Gövde ============
    body = Builder()
    eb = SP + V((0, 0.24, -0.04))

    # Tek silindir 450cc dik motocross motoru
    body.rbox(eb + V((0, -0.02, 0.0)), (0.20, 0.28, 0.19), ALU, bevel=0.028, segs=2)  # karter
    body.lathe([(0.095, 0.0), (0.125, 0.08), (0.132, 0.072), (0.132, 0.0)],
               eb + V((0, -0.02, -0.01)), CAST, seg=20)  # debriyaj kapağı
    body.lathe([(-0.095, 0.0), (-0.122, 0.068), (-0.128, 0.06), (-0.128, 0.0)],
               eb + V((0, 0.01, -0.01)), CAST, seg=20)  # statör kapağı
    # Dik silindir + kafa (soğutma/su ceketi çıkıntıları)
    cyl_top = eb + V((0, 0.07, 0.31))
    body.rbox(eb + V((0, 0.05, 0.17)), (0.15, 0.15, 0.18), ALU, rot=rx(-12), bevel=0.02, segs=2)
    body.rbox(cyl_top, (0.165, 0.175, 0.095), ALU_B, rot=rx(-12), bevel=0.022, segs=2)
    body.rbox(cyl_top + V((0, -0.01, 0.055)), (0.15, 0.15, 0.032), P1, rot=rx(-12), bevel=0.01, segs=1)  # kırmızı külbütör
    # Alt karter koruma sacı (skid plate)
    body.sweep_sec([eb + V((0, 0.22, -0.05)), eb + V((0, 0.06, -0.14)), eb + V((0, -0.16, -0.13))],
                   rrect(0.012, 0.21, 0.004, 1), ALU_B, up=(1, 0, 0))

    # İkiz kirişli alüminyum motocross çevre şasi + alt beşik
    beam = rrect(0.036, 0.072, 0.012, 2)
    for sx in (-1, 1):
        p_up = [HB + UP * 0.05 + V((sx * 0.038, -0.01, 0)), (sx * 0.12, 0.32, 0.84),
                (sx * 0.135, 0.04, 0.68), (sx * 0.115, SP.y + 0.04, SP.z + 0.04)]
        body.sweep_sec(lib.smooth_path(p_up, 4), beam, FRAME, up=(0, 0, 1))
        # Alt beşik boruları
        p_lo = [HB - UP * 0.02 + V((sx * 0.025, -0.02, 0)), (sx * 0.08, 0.36, 0.40),
                (sx * 0.09, 0.02, 0.33), (sx * 0.10, SP.y + 0.02, SP.z - 0.05)]
        body.sweep(lib.smooth_path(p_lo, 4), 0.015, FRAME, seg=10)
        # Arka alt şasi (subframe)
        body.sweep([(sx * 0.10, SP.y + 0.08, 0.72), (sx * 0.095, -0.58, 0.88)], 0.013, FRAME, seg=8)
        body.sweep([(sx * 0.10, SP.y + 0.04, 0.50), (sx * 0.095, -0.46, 0.84)], 0.011, FRAME, seg=8)
    body.cyl(HB - UP * 0.03, HT + UP * 0.02, 0.040, m=FRAME, seg=16)

    # Çift radyatör (iki yanda ince dikey motocross peteği)
    for sx in (-1, 1):
        body.rbox((sx * 0.13, 0.36, 0.69), (0.045, 0.13, 0.24), ALU, rot=ry(sx * 10) @ rx(-10), bevel=0.008, segs=1)

    # Uzun alüminyum motocross salıncak + arka amortisör (kırmızı yaylı)
    arm = rrect(0.036, 0.075, 0.012, 2)
    for sx in (-1, 1):
        body.sweep_sec(lib.smooth_path([(sx * 0.11, SP.y, SP.z), (sx * 0.125, SP.y - 0.26, SP.z - 0.04),
                                        (sx * 0.125, RA.y + 0.04, RA.z), (sx * 0.125, RA.y - 0.02, RA.z)], 4),
                       arm, ALU_B, scl=lambda t: (1.0, 1.25 - 0.45 * t), up=(0, 0, 1))
    body.cyl((-0.12, SP.y, SP.z), (0.12, SP.y, SP.z), 0.026, m=FRAME, seg=12)
    body.cyl((-0.15, RA.y, RA.z), (0.15, RA.y, RA.z), 0.015, m=CHROME, seg=10)
    parts.shock(body, (0, SP.y - 0.04, SP.z + 0.02), (0, SP.y + 0.04, SP.z + 0.39), SPRING, CAST, m_res=FORK)
    parts.caliper(body, RA + V((0.068, 0.06, -0.085)), rx(145), CAST, DARK)
    parts.chain(body, eb + V((0, -0.13, -0.01)), 0.032, RA, 0.128, -0.074, CAST)

    # Yüksek motocross egzoz: silindir önünden sağa kıvrılıp kuyruk altına çıkar
    ex_path = [eb + V((0.02, 0.16, 0.25)), eb + V((0.15, 0.22, 0.19)), eb + V((0.16, 0.02, 0.28)),
               V((0.145, SP.y - 0.06, 0.62)), V((0.145, -0.44, 0.78))]
    body.sweep(lib.smooth_path(ex_path, 4), 0.021, EXH, seg=12)
    m0, m1 = V((0.145, -0.44, 0.78)), V((0.145, -0.82, 0.87))
    body.sweep_sec([m0, m1], rrect(0.085, 0.105, 0.028, 3), ALU_B, up=(0, 0, 1))
    body.sweep_sec([m1, m1 + V((0, -0.05, 0.012))], rrect(0.075, 0.095, 0.025, 3), DARK,
                   scl=lambda t: (1 - 0.35 * t, 1 - 0.35 * t), up=(0, 0, 1))
    ex_tip = m1 + V((0, -0.055, 0.013))
    body.cyl(m1, ex_tip, 0.018, m=DARK, seg=10)

    # Kompakt cross deposu + keskin radyatör kanatları (shrouds)
    tank_st = [
        (0.46, 0.90, 0.78, 0.85, 0.065, 0.055, 2.4, 2.4),
        (0.35, 0.97, 0.76, 0.88, 0.135, 0.115, 2.8, 2.8),
        (0.18, 0.98, 0.76, 0.88, 0.142, 0.118, 2.8, 2.8),
        (0.02, 0.95, 0.78, 0.87, 0.118, 0.098, 2.6, 2.6),
        (-0.08, 0.92, 0.80, 0.86, 0.085, 0.075, 2.4, 2.4),
    ]
    body.loft([lib.ring2(*s, seg=32) for s in lib.catmull(tank_st, 3)], DARK)
    body.lathe([(0.0, 0.032), (0.012, 0.032), (0.014, 0.0)], (0, 0.28, 0.975), DARK, seg=18, axis="Z")

    for sx in (-1, 1):
        # İleri uzanan keskin kırmızı radyatör kanatçıkları
        shroud = [V((sx * 0.11, 0.56, 0.82)), V((sx * 0.185, 0.42, 0.80)),
                  V((sx * 0.185, 0.20, 0.79)), V((sx * 0.125, -0.02, 0.84))]
        body.sweep_sec(lib.smooth_path(shroud, 3), rrect(0.024, 0.22, 0.008, 2), P1,
                       scl=lambda t: (1.0, 0.55 + 0.55 * math.sin(math.pi * min(t * 1.15, 1))),
                       up=(sx * 0.18, 0, 1))
        # Beyaz yan numara plakaları (sele altı)
        side_p = [V((sx * 0.12, -0.08, 0.84)), V((sx * 0.155, -0.34, 0.84)), V((sx * 0.145, -0.68, 0.87))]
        body.sweep_sec(lib.smooth_path(side_p, 3), rrect(0.022, 0.17, 0.008, 2), P2,
                       scl=lambda t: (1.0, 0.95 - 0.35 * t), up=(sx * 0.15, 0, 1))

    # Uzun, düz, kavrayıcı motocross selesi (depodan kuyruğa düz akış)
    seat_st = [
        (0.28, 0.985, 0.925, 0.955, 0.075, 0.085, 2.8, 2.6),
        (0.10, 0.955, 0.895, 0.925, 0.105, 0.115, 3.0, 2.8),
        (-0.14, 0.945, 0.875, 0.910, 0.115, 0.122, 3.2, 2.8),
        (-0.40, 0.960, 0.885, 0.922, 0.108, 0.112, 3.0, 2.8),
        (-0.62, 0.982, 0.915, 0.948, 0.082, 0.085, 2.8, 2.6),
        (-0.70, 0.985, 0.945, 0.965, 0.045, 0.045, 2.4, 2.4),
    ]
    body.loft([lib.ring2(*s, seg=28) for s in lib.catmull(seat_st, 3)], SEAT)

    # Keskin yukarı bakan kırmızı arka çamurluk (MX kuyruğu)
    rfen = [V((0, -0.58, 0.92)), V((0, -0.78, 0.95)), V((0, -0.96, 1.00)), V((0, -1.07, 1.03))]
    body.sweep_sec(lib.smooth_path(rfen, 3), rrect(0.022, 0.16, 0.008, 2), P1,
                   scl=lambda t: (1.0, 1.0 - 0.55 * t), up=(0, 0, 1))
    tail_p = V((0, -1.00, 0.99))
    body.rbox(tail_p, (0.09, 0.025, 0.028), TAIL, rot=rx(-15), bevel=0.006, segs=1)

    # Geniş tırtıklı motocross ayak basamakları
    PEG = {}
    hip = V((0, SP.y - 0.08, 0.955))
    for sx, s in ((-1, "L"), (1, "R")):
        P = V((sx * 0.19, SP.y + 0.08, 0.40))
        body.rbox(P + V((sx * 0.02, 0, 0)), (0.09, 0.055, 0.018), STEEL, bevel=0.004, segs=1)
        body.cyl(P - V((sx * 0.05, 0, 0)), P, 0.012, m=ALU_B, seg=8)
        empty(f"Peg_{s}", P, parent=root, size=0.04)
        PEG[s] = (P + V((sx * 0.03, -0.07, 0.075)), P + V((sx * 0.02, 0.11, 0.015)))

    body_ob = body.build("Body", pivot=Matrix.Identity(4), parent=root)
    empty("Taillight", tail_p, parent=body_ob, size=0.05)
    empty("Headlight", HB + V((0, 0.22, 0.10)), rot=look((0, 1, -0.06)), parent=body_ob, size=0.05)
    empty("Exhaust_1", ex_tip, rot=look((0, -1, 0.22)), parent=body_ob, size=0.05)
    empty("Exhaust_2", ex_tip, rot=look((0, -1, 0.22)), parent=body_ob, size=0.05)

    # ============ Direksiyon (uzun ters çatal + yüksek gaga + numara plakası + geniş MX gidon) ============
    st = Builder()
    R_ = Matrix.Rotation(RAKE, 4, "X")
    for sx in (-1, 1):
        x = V((sx * 0.10, 0, 0))
        parts.usd_fork(st, HT + UP * 0.05 + x, None, FA + x, FORK, FORK_IN, CAST, ALU_B,
                       r_out=0.028, r_in=0.022, slide=0.56)
        # Beyaz çatal alt koruyucu (fork guards)
        fg_c = FA + UP * 0.17 + x + V((0, 0.028, 0))
        st.rbox(fg_c, (0.048, 0.026, 0.29), P2, rot=R_, bevel=0.008, segs=1)
    # Ön sol kaliper
    parts.caliper(st, FA + V((-0.062, -0.125 * 0.65, 0.125 * 0.76)), rx(48), CAST, DARK)
    # Üst/alt maşa + aks
    st.rbox(HT - UP * 0.005, (0.26, 0.095, 0.024), ALU_B, rot=R_, bevel=0.008)
    st.rbox(HB - UP * 0.03, (0.26, 0.085, 0.052), ALU_B, rot=R_, bevel=0.010)
    st.cyl(FA + V((-0.12, 0, 0)), FA + V((0.12, 0, 0)), 0.012, m=CHROME, seg=10)

    # Yüksek motocross ön çamurluk (alt maşadan ileri uzanan gaga)
    beak = [HB + V((0, -0.08, -0.02)), HB + V((0, 0.10, 0.00)),
            HB + V((0, 0.34, -0.01)), HB + V((0, 0.56, -0.055))]
    st.sweep_sec(lib.smooth_path(beak, 3), rrect(0.022, 0.155, 0.008, 2), P1,
                 scl=lambda t: (1.0, 1.0 - 0.38 * t), up=(0, 0, 1))

    # Ön numara plakası + ince enduro LED far barı
    np_c = (HB + HT) * 0.5 + V((0, 0.105, 0.02))
    st.rbox(np_c, (0.23, 0.028, 0.27), P2, rot=R_, bevel=0.014, segs=2)
    st.rbox(np_c + V((0, 0.016, 0.015)), (0.16, 0.014, 0.055), HEAD, rot=R_, bevel=0.005, segs=1)
    st.rbox(np_c + V((0, 0.013, 0.015)), (0.18, 0.010, 0.072), DARK, rot=R_, bevel=0.006, segs=1)

    # Geniş destekli MX gidonu + orta sünger ped + el korumaları
    g_y, g_z = HT.y - 0.10, HT.z + 0.155
    right = [(0.0, HT.y - 0.01, HT.z + 0.06), (0.12, HT.y - 0.02, HT.z + 0.09),
             (0.28, g_y + 0.02, g_z), (0.34, g_y, g_z)]
    left = [(-x, y, z) for x, y, z in reversed(right[1:])]
    st.sweep(lib.smooth_path(left + right, 4), 0.0125, ALU_B, seg=12)
    # Gidon çapraz demiri ve kırmızı sünger pedi
    st.cyl((-0.14, HT.y - 0.03, HT.z + 0.13), (0.14, HT.y - 0.03, HT.z + 0.13), 0.008, m=ALU_B, seg=8)
    st.cyl((-0.095, HT.y - 0.03, HT.z + 0.13), (0.095, HT.y - 0.03, HT.z + 0.13), 0.022, m=P1, seg=12)
    GRIP = {}
    for sx in (-1, 1):
        st.cyl((sx * 0.045, HT.y, HT.z + 0.01), (sx * 0.045, HT.y - 0.01, HT.z + 0.07), 0.016, m=ALU_B, seg=10)
        g0, g1 = V((sx * 0.34, g_y, g_z)), V((sx * 0.45, g_y - 0.03, g_z - 0.005))
        st.cyl(g0, g1, 0.018, m=RUBBER, seg=14)
        GRIP["R" if sx > 0 else "L"] = (g0 + g1) / 2
        # El koruması (handguard)
        hg = [g0 + V((-sx * 0.03, 0.03, 0.01)), g0 + V((sx * 0.04, 0.09, 0.01)), g1 + V((sx * 0.02, 0.05, 0.0)), g1]
        st.sweep_sec(lib.smooth_path(hg, 3), rrect(0.014, 0.068, 0.005, 2), P2, up=(0, 0, 1))

    steer = st.build("Steer", pivot=STEER_M, parent=root)
    for s_, g in GRIP.items():
        empty(f"Grip_{s_}", g, parent=steer, size=0.04)

    WM = {"rubber": RUBBER, "wheel": WHEEL, "hub": HUB, "chrome": CHROME, "steel": STEEL, "alu": ALU_B, "cast": CAST}
    knobby_wheel("Wheel_Front", FA, rF, 0.266, 0.095, True, steer, WM)
    knobby_wheel("Wheel_Rear", RA, rR, 0.228, 0.125, False, root, WM)

    # ============ Sürücü (dik motocross duruşu) ============
    empty("Seat", (0, hip.y, hip.z), parent=root, size=0.05)
    build_rider(root, {
        "grip": GRIP, "steer_pivot": HB, "steer_axis": UP, "hip": hip,
        "lean": None, "reach": 0.90, "peg": PEG,
        "foot_down": ((-0.40, hip.y + 0.16, 0.12), (-0.42, hip.y + 0.34, 0.07)),
        "knee_pole": (0.38, 0.65, 0.35), "style": "naked",
        "mats": rider_mats(bid, lin("#e0241c"), lin("#16181c"), lin("#f0f2f4"), accent=lin("#e0241c")),
        "steer_max": 36.0,
    })

    root["pmg"] = 1
    root["bike_id"] = bid
    root["title"] = "CR* 450"
    root["wheelbase"] = float((FA - RA).length)
    root["wheel_radius_front"] = rF
    root["wheel_radius_rear"] = rR
    root["rake_deg"] = 27.0
    root["steer_max_deg"] = 36.0

    out = os.path.join(lib.ASSETS, f"{bid}.glb")
    lib.export_glb(root, out, animations=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", f"{bid}.blend"))
    tris = sum(len(p.vertices) - 2 for o in lib.descendants(root) if o.type == "MESH" for p in o.data.polygons)
    print("UCGEN", bid, tris)


if __name__ == "__main__":
    build()
