"""PMG Scooter'lar: Bl*ebird 50 (Küba Bluebird tarzı retro) ve X-M*x 250 (spor maxi).

Basamaklı (step-through) ayak platformu, ön bacak kalkanı, küçük tekerlekler,
sol CVT şanzıman bloğu ve dik şehir sürücüsü oturuşu.

Kullanım: blender -b -P blender/scooter.py [-- bluebird xmax]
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


def scooter_wheel(name, c, R, rim_r, tw, front, parent, M, whitewall=False, n_spokes=5):
    """Küçük çaplı scooter tekerleği (10-14 inç): dolgun lastik, isteğe bağlı beyaz yanak."""
    b = Builder()
    H = R - rim_r
    half = [(0.42, 0.00), (0.48, 0.14), (0.50, 0.36), (0.48, 0.62),
            (0.42, 0.82), (0.30, 0.94), (0.14, 0.99), (0.0, 1.0)]
    prof = [(x * tw, rim_r + h * H) for x, h in half]
    prof = prof + [(-x, r) for x, r in reversed(prof[:-1])]
    prof = prof + [(-0.40 * tw, rim_r - 0.008), (0.40 * tw, rim_r - 0.008), prof[0]]
    b.lathe(prof, (0, 0, 0), M["rubber"], seg=40)

    if whitewall:
        # Retro krem beyaz yanak şeridi (iki yüzde hafif kabartma halka)
        for sx in (-1, 1):
            wx = sx * (tw * 0.485)
            wp = [(wx, rim_r + H * 0.12), (wx + sx * 0.004, rim_r + H * 0.16),
                  (wx + sx * 0.004, rim_r + H * 0.46), (wx, rim_r + H * 0.50)]
            b.lathe(wp, (0, 0, 0), M["cream"], seg=36)

    # Jant
    w = tw * 0.40
    rprof = [(-w, rim_r - 0.004), (-w, rim_r + 0.011), (-w + 0.008, rim_r + 0.012), (-w + 0.010, rim_r - 0.004),
             (-w * 0.5, rim_r - 0.018), (w * 0.5, rim_r - 0.018), (w - 0.010, rim_r - 0.004),
             (w - 0.008, rim_r + 0.012), (w, rim_r + 0.011), (w, rim_r - 0.004),
             (w * 0.6, rim_r - 0.024), (-w * 0.6, rim_r - 0.024), (-w, rim_r - 0.004)]
    b.lathe(rprof, (0, 0, 0), M["wheel"], seg=40)

    parts.hub(b, 0.10 if front else 0.12, M["wheel"], r=0.045)
    sec = rrect(0.020, 0.014, 0.004, 2)
    for i in range(n_spokes):
        a = 2 * math.pi * i / n_spokes
        p0 = (0.0, 0.042 * math.cos(a), 0.042 * math.sin(a))
        p1 = (0.0, (rim_r - 0.020) * math.cos(a), (rim_r - 0.020) * math.sin(a))
        b.sweep_sec([p0, p1], sec, M["wheel"], up=(1, 0, 0))

    if front:
        parts.disc(b, 0.056, rim_r * 0.72, rim_r * 0.48, M["steel"], M["alu"], M["cast"], holes=False,
                   carrier_r=rim_r * 0.34)
    elif M.get("rear_disc"):
        parts.disc(b, 0.062, rim_r * 0.68, rim_r * 0.45, M["steel"], M["alu"], M["cast"], holes=False,
                   carrier_r=rim_r * 0.32)

    b.cyl((-0.08, 0, 0), (0.08, 0, 0), 0.010, m=M["chrome"], seg=10)
    bmesh.ops.transform(b.bm, matrix=Matrix.Translation(c), verts=list(b.bm.verts))
    return b.build(name, pivot=Matrix.Translation(c), parent=parent)


SPECS = {
    "bluebird": dict(
        title="Bl*ebird 50", retro=True, wb=1.28, rF=0.225, rR=0.225, rim_r=0.142, tw=0.105, rake=24.0,
        p1="#58b4e6", p2="#f2ead8", p3="#2a3846", wheel="#dce0e6", seat="#7a4222",
        rider=("#3a6a8a", "#262c38", "#f2ead8"), rider_accent="#58b4e6",
    ),
    "xmax": dict(
        title="X-M*x 250", retro=False, wb=1.52, rF=0.265, rR=0.255, rim_r=0.175, tw=0.125, rake=26.0,
        p1="#1e2d4a", p2="#3a4352", p3="#121418", wheel="#d0a236", seat="#191a1e",
        rider=("#1c222e", "#181a1f", "#1e2d4a"), rider_accent="#d0a236",
    ),
}


def build(bid):
    S = SPECS[bid]
    retro = S["retro"]
    lib.reset()

    P1 = mat(f"{bid}_Paint", lin(S["p1"]), metal=0.18, rough=0.28, coat=1.0, coat_rough=0.02)
    P2 = mat(f"{bid}_Paint2", lin(S["p2"]), metal=0.08, rough=0.36, coat=0.7, coat_rough=0.04)
    P3 = mat(f"{bid}_Trim", lin(S["p3"]), metal=0.12, rough=0.52)
    DARK = mat("Plastic_Dark", (0.012, 0.012, 0.014), rough=0.62)
    MATTE = mat("Plastic_Matte", (0.020, 0.020, 0.022), rough=0.82)
    WHEEL = mat(f"{bid}_Wheel", lin(S["wheel"]), metal=0.65, rough=0.28, coat=0.6)
    CHROME = mat("Chrome", (0.94, 0.94, 0.96), metal=1.0, rough=0.05)
    STEEL = mat("Steel_Disc", (0.55, 0.55, 0.57), metal=1.0, rough=0.32)
    ALU = mat("Engine_Alu", (0.55, 0.56, 0.59), metal=1.0, rough=0.35)
    ALU_B = mat("Alu_Brushed", (0.72, 0.73, 0.76), metal=1.0, rough=0.22)
    CAST = mat("Engine_Black", (0.04, 0.04, 0.045), metal=0.5, rough=0.45)
    RUBBER = mat("Rubber", (0.018, 0.018, 0.019), rough=0.88)
    SEATM = mat(f"{bid}_Seat", lin(S["seat"]), rough=0.72)
    SMOKE = mat("Screen_Smoke", (0.03, 0.035, 0.045), metal=0.0, rough=0.03, alpha=0.50, double=True)
    HEAD = mat("Lamp_LED", (1, 1, 1), emit=(1.0, 0.95, 0.85) if retro else (0.88, 0.94, 1.0), strength=9)
    DRL = mat("Lamp_DRL", (1, 1, 1), emit=(0.92, 0.96, 1.0), strength=4)
    TAIL = mat("Lamp_Tail", (0.4, 0.0, 0.0), emit=(1, 0.05, 0.02), strength=6)
    AMBER = mat("Lamp_Amber", (0.5, 0.25, 0.0), emit=(1, 0.45, 0.05), strength=1.6)
    TFT = mat("Dash_TFT", (0.04, 0.05, 0.06), emit=(0.35, 0.55, 0.75), strength=1.1)

    WB = S["wb"]
    rF, rR = S["rF"], S["rR"]
    RAKE = math.radians(S["rake"])
    UP = V((0, -math.sin(RAKE), math.cos(RAKE)))

    FA = V((0, WB / 2, rF))
    RA = V((0, -WB / 2, rR))
    HB = FA + UP * ((0.54 if retro else 0.62 - rF + rF) - rF) / math.cos(RAKE)
    # Direksiyon kafası alt noktası doğrudan z yüksekliğinden:
    hb_z = 0.58 if retro else 0.66
    HB = FA + UP * ((hb_z - rF) / math.cos(RAKE))
    HT = HB + UP * (0.34 if retro else 0.26)
    STEER_M = Matrix.Translation(HB) @ Matrix.Rotation(RAKE, 4, "X")

    root = empty(f"PMG_{bid}", size=0.5)
    body = Builder()

    # ============ Gövde ============
    if retro:
        # --- KÜBA BLUEBIRD TARZI RETRO SCOOTER ---
        # 1) Ön bacak kalkanı (yuvarlak klasik ön gövde + krem iç panel + krom kravat)
        apron_st = [
            (0.68, 0.64, 0.44, 0.54, 0.075, 0.065, 2.2, 2.2),
            (0.62, 0.80, 0.34, 0.56, 0.185, 0.165, 2.5, 2.4),
            (0.50, 0.90, 0.24, 0.56, 0.235, 0.215, 2.6, 2.6),
            (0.38, 0.91, 0.20, 0.54, 0.230, 0.210, 2.6, 2.6),
            (0.31, 0.88, 0.22, 0.52, 0.175, 0.175, 2.4, 2.4),
        ]
        body.loft([lib.ring2(*s, seg=36) for s in lib.catmull(apron_st, 3)], P1)
        # Ön krem iç torpido paneli + krom "kravat" süsü (eğime oturtulmuş)
        body.rbox((0, 0.35, 0.62), (0.36, 0.12, 0.38), P2, rot=rx(14), bevel=0.04, segs=2)
        body.rbox((0, 0.628, 0.61), (0.064, 0.028, 0.30), CHROME, rot=rx(14), bevel=0.012, segs=2)
        for kz in (0.52, 0.56, 0.60):  # korna ızgarası yarıkları
            body.rbox((0, 0.642, kz), (0.042, 0.012, 0.010), DARK, rot=rx(14), bevel=0.003, segs=1)
        # Ön yuvarlak sinyaller (kalkan yanlarında)
        for sx in (-1, 1):
            body.rbox((sx * 0.195, 0.565, 0.67), (0.048, 0.022, 0.048), CHROME, rot=ry(sx * -25), bevel=0.01, segs=1)
            body.rbox((sx * 0.200, 0.575, 0.67), (0.036, 0.018, 0.036), AMBER, rot=ry(sx * -25), bevel=0.008, segs=1)

        # 2) Düz basamaklı ayak platformu (step-through floorboard) + kauçuk şeritler
        body.rbox((0, 0.06, 0.215), (0.43, 0.62, 0.055), P1, bevel=0.022, segs=2)
        body.rbox((0, 0.06, 0.246), (0.37, 0.52, 0.014), P2, bevel=0.006, segs=1)
        for rx_ in (-0.13, -0.06, 0.0, 0.06, 0.13):
            body.rbox((rx_, 0.06, 0.256), (0.022, 0.44, 0.008), RUBBER, bevel=0.003, segs=1)
        # Platform altı siyah taban
        body.rbox((0, 0.05, 0.175), (0.36, 0.56, 0.045), DARK, bevel=0.015, segs=1)

        # 3) Damla formlu şişkin retro arka gövde (wasp-waist side cowls)
        rear_st = [
            (-0.16, 0.64, 0.22, 0.44, 0.165, 0.185, 2.6, 2.6),
            (-0.26, 0.72, 0.24, 0.49, 0.220, 0.215, 2.5, 2.5),
            (-0.44, 0.75, 0.27, 0.52, 0.255, 0.235, 2.3, 2.3),
            (-0.66, 0.74, 0.32, 0.54, 0.245, 0.215, 2.3, 2.3),
            (-0.84, 0.71, 0.39, 0.56, 0.185, 0.160, 2.3, 2.3),
            (-0.96, 0.67, 0.46, 0.57, 0.105, 0.095, 2.2, 2.2),
            (-1.01, 0.64, 0.51, 0.575, 0.045, 0.045, 2.0, 2.0),
        ]
        body.loft([lib.ring2(*s, seg=36) for s in lib.catmull(rear_st, 3)], P1)
        # Yan krom koruma çıtaları
        for sx in (-1, 1):
            trim = [V((sx * 0.215, -0.25, 0.49)), V((sx * 0.258, -0.48, 0.52)),
                    V((sx * 0.232, -0.72, 0.54)), V((sx * 0.145, -0.90, 0.56))]
            body.sweep(lib.smooth_path(trim, 3), 0.009, CHROME, seg=8)

        # 4) Konyak kahverengi dikişli retro deri sele
        seat_st = [
            (-0.17, 0.785, 0.675, 0.735, 0.135, 0.145, 2.6, 2.6),
            (-0.34, 0.805, 0.715, 0.760, 0.168, 0.175, 2.8, 2.6),
            (-0.56, 0.815, 0.725, 0.770, 0.172, 0.178, 2.8, 2.6),
            (-0.78, 0.805, 0.715, 0.760, 0.155, 0.158, 2.6, 2.6),
            (-0.88, 0.780, 0.710, 0.745, 0.105, 0.110, 2.4, 2.4),
        ]
        body.loft([lib.ring2(*s, seg=32) for s in lib.catmull(seat_st, 3)], SEATM)

        # 5) Arka krom bagaj demiri ve tutamak
        for sx in (-1, 1):
            rack = [V((sx * 0.14, -0.76, 0.74)), V((sx * 0.14, -1.03, 0.75)),
                    V((sx * 0.14, -1.05, 0.90))]
            body.sweep(lib.smooth_path(rack, 3), 0.011, CHROME, seg=8)
        body.cyl((-0.14, -1.05, 0.90), (0.14, -1.05, 0.90), 0.011, m=CHROME, seg=8)
        body.cyl((-0.14, -0.98, 0.75), (0.14, -0.98, 0.75), 0.009, m=CHROME, seg=8)
        body.cyl((-0.14, -0.88, 0.75), (0.14, -0.88, 0.75), 0.009, m=CHROME, seg=8)

        # Arka klasik oval krom çerçeveli stop lambası + sinyaller + çamurluk
        tail_p = V((0, -1.015, 0.59))
        body.rbox(tail_p + V((0, 0.01, 0)), (0.115, 0.04, 0.095), CHROME, bevel=0.025, segs=2)
        body.rbox(tail_p, (0.092, 0.032, 0.072), TAIL, bevel=0.02, segs=2)
        for sx in (-1, 1):
            body.rbox((sx * 0.135, -0.96, 0.57), (0.044, 0.032, 0.044), AMBER, bevel=0.012, segs=1)
        body.rbox((0, -0.99, 0.41), (0.16, 0.015, 0.13), DARK, rot=rx(-16), bevel=0.006, segs=1)

        # Sol CVT şanzıman kapağı + sağ krom retro egzoz
        body.rbox((-0.125, RA.y + 0.14, RA.z + 0.02), (0.09, 0.38, 0.13), ALU_B, bevel=0.028, segs=2)
        body.cyl((0.12, RA.y + 0.24, RA.z - 0.04), (0.155, RA.y - 0.10, RA.z + 0.03), 0.044, m=CHROME, seg=14)
        body.cyl((0.155, RA.y - 0.10, RA.z + 0.03), (0.155, RA.y - 0.15, RA.z + 0.04), 0.018, m=DARK, seg=10)
        ex_tip = V((0.155, RA.y - 0.15, RA.z + 0.04))
        parts.shock(body, (-0.11, RA.y + 0.02, RA.z + 0.06), (-0.11, RA.y + 0.06, RA.z + 0.29), CHROME, CAST)

        head_c = V((0, HT.y + 0.09, HT.z + 0.06))
        hip = V((0, -0.34, 0.805))
        PEG = {}
        for sx, s in ((-1, "L"), (1, "R")):
            P = V((sx * 0.12, 0.13, 0.26))
            empty(f"Peg_{s}", P, parent=root, size=0.04)
            PEG[s] = (P + V((0, -0.05, 0.07)), P + V((0, 0.13, 0.015)))

    else:
        # --- X-MAX 250 TARZI SPOR MAXI-SCOOTER ---
        # 1) Keskin köşeli spor ön burun kaportası + ikiz LED farlar + uzun füme tur camı
        front_st = [
            (0.95, 0.68, 0.61, 0.645, 0.028, 0.024, 2.4, 2.4),
            (0.87, 0.77, 0.51, 0.640, 0.140, 0.110, 3.2, 3.0),
            (0.74, 0.87, 0.38, 0.630, 0.215, 0.175, 3.5, 3.2),
            (0.58, 0.93, 0.27, 0.600, 0.242, 0.205, 3.5, 3.2),
            (0.42, 0.90, 0.23, 0.560, 0.215, 0.190, 3.2, 3.0),
            (0.35, 0.84, 0.25, 0.530, 0.155, 0.155, 2.8, 2.8),
        ]
        fpid = body.tag(body.loft([lib.ring2(*s, seg=36) for s in lib.catmull(front_st, 3)], P1))
        for sx in (-1, 1):
            # Çift yırtıcı ince LED far + DRL kaşı
            body.region(fpid, [((0, 0.83, 0), (0, 1, 0)), ((0, 0.88, 0.635), (0, 0.38, 1)),
                               ((0, 0.88, 0.682), (0, 0.38, -1)),
                               ((sx * 0.032, 0, 0), (sx, 0, 0)), ((sx * 0.155, 0, 0), (-sx, 0, 0))],
                        HEAD, inset=0.003, depth=-0.006)
            body.region(fpid, [((0, 0.80, 0), (0, 1, 0)), ((0, 0.85, 0.70), (0, 0.42, 1)),
                               ((0, 0.85, 0.718), (0, 0.42, -1)),
                               ((sx * 0.045, 0, 0), (sx, 0, 0)), ((sx * 0.170, 0, 0), (-sx, 0, 0))],
                        DRL, inset=0.002)
        # Uzun füme tur ön camı + gösterge paneli
        body.rbox((0, 0.64, 1.12), (0.36, 0.012, 0.42), SMOKE, rot=rx(-32), bevel=0.045, segs=2)
        body.rbox((0, 0.48, 0.93), (0.24, 0.06, 0.11), DARK, rot=rx(-36), bevel=0.015, segs=2)
        body.rbox((0, 0.465, 0.935), (0.18, 0.006, 0.075), TFT, rot=rx(-36), bevel=0.0, segs=1)

        # 2) Merkez omurga tüneli + iki yanda uzun basamak (step-through maxi platform)
        body.rbox((0, 0.08, 0.22), (0.48, 0.78, 0.06), DARK, bevel=0.02, segs=2)
        body.rbox((0, 0.12, 0.36), (0.16, 0.62, 0.24), P2, bevel=0.04, segs=2)  # orta tünel
        for sx in (-1, 1):
            # İleri uzanan açılı ayak dinlendirme basamağı
            body.rbox((sx * 0.16, 0.38, 0.31), (0.13, 0.26, 0.04), RUBBER, rot=rx(28), bevel=0.01, segs=1)
            body.rbox((sx * 0.17, 0.06, 0.255), (0.14, 0.46, 0.014), RUBBER, bevel=0.004, segs=1)
            # Bumerang yan süs paneli
            boom = [V((sx * 0.245, 0.32, 0.48)), V((sx * 0.26, -0.02, 0.38)),
                    V((sx * 0.255, -0.40, 0.56)), V((sx * 0.215, -0.78, 0.72))]
            body.sweep_sec(lib.smooth_path(boom, 3), rrect(0.025, 0.095, 0.010, 2), P2, up=(sx * 0.2, 0, 1))

        # 3) Geniş spor arka gövde + sele altı bagaj hacmi
        rear_st = [
            (-0.14, 0.70, 0.24, 0.48, 0.20, 0.21, 3.0, 2.8),
            (-0.34, 0.76, 0.28, 0.54, 0.25, 0.23, 3.0, 2.8),
            (-0.62, 0.82, 0.36, 0.60, 0.245, 0.215, 3.0, 2.8),
            (-0.88, 0.85, 0.46, 0.67, 0.19, 0.155, 2.8, 2.8),
            (-1.06, 0.84, 0.58, 0.72, 0.10, 0.085, 2.6, 2.6),
            (-1.12, 0.81, 0.66, 0.74, 0.035, 0.035, 2.2, 2.2),
        ]
        body.loft([lib.ring2(*s, seg=36) for s in lib.catmull(rear_st, 3)], P1)

        # 4) Kademeli konforlu çift kat maxi sele (bel destekli)
        seat_st = [
            (-0.14, 0.77, 0.66, 0.72, 0.16, 0.17, 3.0, 2.8),
            (-0.34, 0.78, 0.69, 0.74, 0.195, 0.20, 3.2, 2.8),
            (-0.54, 0.84, 0.72, 0.78, 0.205, 0.20, 3.2, 2.8),  # bel desteği çıkıntısı
            (-0.74, 0.89, 0.76, 0.83, 0.195, 0.185, 3.0, 2.8),  # artçı katı
            (-0.96, 0.89, 0.79, 0.84, 0.150, 0.145, 2.8, 2.6),
            (-1.04, 0.86, 0.80, 0.83, 0.085, 0.085, 2.4, 2.4),
        ]
        body.loft([lib.ring2(*s, seg=32) for s in lib.catmull(seat_st, 3)], SEATM)

        # Arka X-şekilli LED stop + plaka askısı + yan tutamaklar
        tail_p = V((0, -1.11, 0.73))
        for sx in (-1, 1):
            body.rbox((sx * 0.065, -1.10, 0.74), (0.085, 0.024, 0.045), TAIL, rot=ry(sx * -18), bevel=0.008, segs=1)
            body.sweep([V((sx * 0.19, -0.70, 0.83)), V((sx * 0.18, -0.96, 0.86)), V((sx * 0.11, -1.06, 0.84))],
                       0.015, P2, seg=8)
        body.rbox((0, -1.07, 0.52), (0.17, 0.015, 0.14), DARK, rot=rx(-20), bevel=0.006, segs=1)

        # CVT şanzıman + çift arka amortisör + yukarı açılı spor susturucu
        body.rbox((-0.145, RA.y + 0.18, RA.z + 0.03), (0.10, 0.46, 0.15), CAST, bevel=0.03, segs=2)
        for sx in (-1, 1):
            parts.shock(body, (sx * 0.135, RA.y + 0.02, RA.z + 0.05),
                        (sx * 0.135, RA.y + 0.09, RA.z + 0.34), DARK, ALU_B)
        m0, m1 = V((0.155, RA.y + 0.24, RA.z - 0.03)), V((0.185, RA.y - 0.18, RA.z + 0.14))
        body.sweep_sec([m0, m1], rrect(0.10, 0.125, 0.032, 3), CAST, up=(0, 0, 1))
        body.sweep_sec([m1, m1 + V((0, -0.05, 0.02))], rrect(0.085, 0.105, 0.026, 2), ALU_B,
                       scl=lambda t: (1 - 0.35 * t, 1 - 0.35 * t), up=(0, 0, 1))
        ex_tip = m1 + V((0, -0.055, 0.022))

        head_c = V((0, 0.88, 0.67))
        hip = V((0, -0.34, 0.785))
        PEG = {}
        for sx, s in ((-1, "L"), (1, "R")):
            P = V((sx * 0.15, 0.22, 0.27))
            empty(f"Peg_{s}", P, parent=root, size=0.04)
            PEG[s] = (P + V((0, -0.05, 0.07)), P + V((0, 0.13, 0.015)))

    body_ob = body.build("Body", pivot=Matrix.Identity(4), parent=root)
    empty("Taillight", tail_p, parent=body_ob, size=0.05)
    empty("Headlight", head_c + V((0, 0.06, 0)), rot=look((0, 1, -0.08)), parent=body_ob, size=0.05)
    empty("Exhaust_1", ex_tip, rot=look((0, -1, 0.1)), parent=body_ob, size=0.05)
    empty("Exhaust_2", ex_tip, rot=look((0, -1, 0.1)), parent=body_ob, size=0.05)

    # ============ Direksiyon ============
    st = Builder()
    R_ = Matrix.Rotation(RAKE, 4, "X")
    # Ön çatal bacakları
    for sx in (-1, 1):
        x = V((sx * 0.082, 0, 0))
        st.cyl(HB + x, FA + x, 0.020, m=ALU_B if retro else CAST, seg=12)
        st.cyl(HB + x, (HB + FA) * 0.5 + x, 0.024, m=CAST, seg=12)
    st.rbox(HB, (0.21, 0.07, 0.04), CAST, rot=R_, bevel=0.01)
    st.cyl(HB, HT, 0.022, m=CAST, seg=12)
    st.cyl(FA + V((-0.10, 0, 0)), FA + V((0.10, 0, 0)), 0.010, m=CHROME, seg=10)

    # Ön çamurluk (retro: yuvarlak büyük boyalı çamurluk; maxi: keskin spor çamurluk)
    fs = [V((0, FA.y + (rF + 0.025) * math.cos(math.radians(a)), FA.z + (rF + 0.025) * math.sin(math.radians(a))))
          for a in range(32 if retro else 48, 138 if retro else 128, 6)]
    st.sweep_sec(fs, rrect(0.022, 0.145 if retro else 0.135, 0.009, 2), P1, up=(0, 0, 1))
    if retro:
        # Çamurluk üstü minik krom tepe süsü (Bluebird imzası)
        st.rbox((0, FA.y + 0.03, FA.z + rF + 0.048), (0.016, 0.08, 0.024), CHROME, bevel=0.008, segs=1)

    GRIP = {}
    g_y = HT.y - (0.06 if retro else 0.10)
    g_z = HT.z + (0.07 if retro else 0.10)
    if retro:
        # Gidon gövdesi (mavi boyalı üst başlık + yuvarlak krom far + krom aynalar)
        st.rbox((0, HT.y - 0.01, HT.z + 0.065), (0.34, 0.14, 0.12), P1, rot=rx(-12), bevel=0.045, segs=3)
        # Yuvarlak krom far çerçevesi ve ışık
        hc_ = V((0, HT.y + 0.065, HT.z + 0.06))
        st.cyl(hc_ - V((0, 0.03, 0)), hc_ + V((0, 0.032, 0)), 0.072, m=CHROME, seg=24)
        st.cyl(hc_ + V((0, 0.026, 0)), hc_ + V((0, 0.036, 0)), 0.060, m=HEAD, seg=24)
        # Yuvarlak analog hız göstergesi (üstte)
        st.cyl((0, HT.y - 0.03, HT.z + 0.115), (0, HT.y - 0.045, HT.z + 0.135), 0.045, m=CHROME, seg=20)
        st.cyl((0, HT.y - 0.044, HT.z + 0.134), (0, HT.y - 0.048, HT.z + 0.138), 0.038, m=TFT, seg=20)
    else:
        # Maxi-scooter kapalı gidon kapağı + yan aynalar
        st.rbox((0, HT.y - 0.03, HT.z + 0.08), (0.38, 0.13, 0.095), P2, rot=rx(-12), bevel=0.03, segs=2)

    for sx in (-1, 1):
        bar0 = V((sx * 0.14, HT.y - 0.02, HT.z + 0.07))
        g0 = V((sx * 0.25, g_y, g_z))
        g1 = V((sx * 0.36, g_y - 0.035, g_z - 0.008))
        st.cyl(bar0, g0, 0.012, m=CHROME if retro else CAST, seg=10)
        st.cyl(g0, g1, 0.018, m=SEATM if retro else RUBBER, seg=14)
        st.cyl(g1, g1 + (g1 - g0).normalized() * 0.018, 0.016, m=CHROME if retro else ALU_B, seg=12)
        GRIP["R" if sx > 0 else "L"] = (g0 + g1) / 2
        # Fren kolları (iki yanda — scooter otomatik!)
        st.sweep_sec([g0 + V((0, 0.025, 0)), g0 + V((sx * 0.07, 0.055, -0.005)), g0 + V((sx * 0.13, 0.03, -0.01))],
                     rrect(0.006, 0.011, 0.003, 1), CHROME if retro else ALU_B, up=(0, 0, 1))
        # Aynalar (retro: yuvarlak krom; maxi: köşeli siyah)
        ms = V((sx * 0.20, g_y + 0.02, g_z + 0.02))
        st.sweep([ms, ms + V((sx * 0.05, -0.02, 0.16))], 0.0055, CHROME if retro else CAST, seg=8)
        mc = ms + V((sx * 0.06, -0.025, 0.185))
        if retro:
            st.cyl(mc - V((0, -0.01, 0)), mc + V((0, 0.012, 0)), 0.048, m=CHROME, seg=20)
            st.cyl(mc - V((0, 0.012, 0)), mc - V((0, 0.008, 0)), 0.042, m=ALU_B, seg=18)
        else:
            st.rbox(mc, (0.115, 0.032, 0.062), CAST, bevel=0.015, segs=2)
            st.rbox(mc + V((0, -0.017, 0)), (0.10, 0.004, 0.05), CHROME, bevel=0.01, segs=2)

    steer = st.build("Steer", pivot=STEER_M, parent=root)
    for s_, g in GRIP.items():
        empty(f"Grip_{s_}", g, parent=steer, size=0.04)

    WM = {"rubber": RUBBER, "cream": P2, "wheel": WHEEL, "chrome": CHROME,
          "steel": STEEL, "alu": ALU_B, "cast": CAST, "rear_disc": not retro}
    scooter_wheel("Wheel_Front", FA, rF, S["rim_r"], S["tw"], True, steer, WM,
                  whitewall=retro, n_spokes=5 if retro else 6)
    scooter_wheel("Wheel_Rear", RA, rR, S["rim_r"], S["tw"] * 1.12, False, root, WM,
                  whitewall=retro, n_spokes=5 if retro else 6)

    # ============ Sürücü (dik scooter oturuşu, dizler önde ve bitişik) ============
    empty("Seat", (0, hip.y, hip.z), parent=root, size=0.05)
    top, bottom, helmet = (lin(c) for c in S["rider"])
    build_rider(root, {
        "grip": GRIP, "steer_pivot": HB, "steer_axis": UP, "hip": hip,
        "lean": None, "reach": 0.88, "peg": PEG,
        "foot_down": ((-0.36, hip.y + 0.16, 0.12), (-0.37, hip.y + 0.34, 0.07)),
        "knee_pole": (0.06, 0.90, 0.35), "style": "cruiser",
        "mats": rider_mats(bid, top, bottom, helmet, accent=lin(S["rider_accent"])),
        "steer_max": 38.0 if retro else 34.0,
    })

    root["pmg"] = 1
    root["bike_id"] = bid
    root["title"] = S["title"]
    root["wheelbase"] = float((FA - RA).length)
    root["wheel_radius_front"] = rF
    root["wheel_radius_rear"] = rR
    root["rake_deg"] = float(S["rake"])
    root["steer_max_deg"] = 38.0 if retro else 34.0

    out = os.path.join(lib.ASSETS, f"{bid}.glb")
    lib.export_glb(root, out, animations=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", f"{bid}.blend"))
    tris = sum(len(p.vertices) - 2 for o in lib.descendants(root) if o.type == "MESH" for p in o.data.polygons)
    print("UCGEN", bid, tris)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for bid in argv or list(SPECS):
        build(bid)
