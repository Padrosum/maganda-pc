"""PMG spor motorlar: Z*-6R, Z*-4RR, M*-25, Pan*gale V4, Hay*busa (oyun içi sansürlü adlar).

Her motor aynı hiyerarşiyle (chopper.py'deki gibi) assets/<id>.glb olarak
çıkar; oyun kodu parçaları adla bulur:

  PMG_<id> (kök, yerde, dingil mesafesinin ortası)
  ├─ Body            şasi, motor, kaporta, depo, sele, salıncak, egzoz
  │  ├─ Taillight, Headlight, Exhaust_1/2 (boş)
  ├─ Wheel_Rear      orijin aksta, yerel X etrafında döner
  ├─ Steer           ters çatal + elcikler + ön çamurluk + kaliperler;
  │  │               yerel Z = eğik direksiyon ekseni
  │  ├─ Wheel_Front
  │  └─ Grip_L/R
  ├─ Rider_Armature → Rider (blender/rider.py)
  └─ Seat, Peg_L/R

Kullanım: blender -b -P blender/sport.py [-- zx6r mt25 ...]

Kaporta yandan bakışla tanımlanır: her istasyon (y, üst, alt, zs, gü, ga,
nü, na): y boyunca konum, üst/alt kenar yüksekliği, en geniş yerin
yüksekliği, üst ve alt yarı genişlik, üst ve alt süperelips üssü. İstasyonlar
Catmull-Rom ile sıklaştırılır. Farlar, hava kanalları, panel çizgileri ve
boya ayrımları yüzeye düzlemlerle oyulur. Logo ya da marka yazısı yok.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import lib  # noqa: E402
import parts  # noqa: E402
from lib import V, Builder, empty, look, mat, rrect  # noqa: E402
from rider import build_rider, rider_mats  # noqa: E402


def lin(hex_):
    """sRGB onaltılık -> doğrusal renk."""
    h = hex_.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def ry(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def rz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


# ---------------- Gövde istasyonları ----------------
# (y, üst, alt, zs, gü, ga, nü, na); y 1,40 m dingil mesafesine göre.
ZX_FAIR = [
    (0.902, 0.772, 0.748, 0.760, 0.010, 0.010, 2.000, 2.000),
    (0.872, 0.800, 0.708, 0.752, 0.070, 0.060, 2.300, 2.200),
    (0.821, 0.842, 0.676, 0.748, 0.150, 0.115, 2.600, 2.400),
    (0.744, 0.878, 0.660, 0.742, 0.220, 0.160, 2.900, 2.600),
    (0.655, 0.902, 0.655, 0.736, 0.262, 0.188, 3.100, 2.800),
    (0.560, 0.908, 0.612, 0.722, 0.284, 0.200, 3.300, 3.000),
    (0.470, 0.880, 0.470, 0.680, 0.292, 0.226, 3.400, 3.200),
    (0.385, 0.800, 0.300, 0.615, 0.290, 0.226, 3.400, 3.400),
    (0.290, 0.735, 0.218, 0.560, 0.282, 0.216, 3.400, 3.400),
    (0.160, 0.690, 0.200, 0.500, 0.262, 0.205, 3.400, 3.400),
    (0.040, 0.640, 0.214, 0.470, 0.222, 0.176, 3.200, 3.200),
    (-0.050, 0.600, 0.262, 0.462, 0.150, 0.130, 3.000, 2.800),
    (-0.090, 0.560, 0.310, 0.460, 0.040, 0.044, 2.400, 2.400),
]
ZX_TANK = [
    (0.420, .800, .690, .760, .090, .080, 2.4, 2.4),
    (0.360, .905, .680, .790, .175, .150, 2.8, 3.0),
    (0.250, .965, .680, .810, .205, .175, 3.0, 3.2),
    (0.110, .975, .690, .810, .205, .170, 3.0, 3.2),
    (-0.020, .935, .700, .790, .175, .145, 2.8, 3.0),
    (-0.120, .870, .715, .775, .125, .110, 2.6, 2.6),
    (-0.150, .830, .725, .770, .060, .060, 2.4, 2.4),
]
ZX_TAIL = [
    (-0.080, .845, .640, .760, .150, .120, 3.0, 3.0),
    (-0.260, .850, .680, .780, .155, .120, 3.2, 3.2),
    (-0.460, .895, .745, .835, .140, .105, 3.2, 3.2),
    (-0.640, .945, .820, .895, .105, .075, 3.0, 3.0),
    (-0.800, .985, .885, .945, .062, .045, 2.8, 2.8),
    (-0.880, 1.000, .925, .965, .030, .022, 2.4, 2.4),
    (-0.905, .985, .950, .968, .008, .008, 2.0, 2.0),
]
# Ön cam: (y, alt kenar z, üst z, yarı genişlik, kavis)
ZX_SCREEN = [(0.735, .870, .880, .150, .55), (0.640, .893, .985, .150, .65), (0.555, .900, 1.040, .125, .8),
             (0.515, .898, 1.050, .095, .9)]


def scaled(st, wx=1.0, hz=1.0, dz=0.0, yk=1.0):
    out = []
    for (y, top, bot, zs, wt, wb, nt, nb) in st:
        out.append((y * yk, zs + (top - zs) * hz + dz, zs - (zs - bot) * hz + dz, zs + dz, wt * wx, wb * wx,
                    nt, nb))
    return out


BIKES = {
    "zx6r": dict(
        title="Z*-6R", wb=1.40, rF=0.30, rR=0.315, rake=24, style="sport", body="zx",
        exhaust="side", swingarm="double", spokes=(5, "y", 0.25), engine="i4", eng_w=0.36,
        p1="#62b51f", p2="#141619", p3="#3a3f45", wheel="#15171a", fork="#c9a24f", frame="#1a1c1f",
        seat="#161616", rider=("#16181b", "#16181b", "#62b51f"), rider_accent="#62b51f",
        fair=ZX_FAIR, tank=ZX_TANK, tail=ZX_TAIL, screen=ZX_SCREEN, tank_color="p1",
        livery=[("p3", [((0, 0.10, 0.40), (0, 0.9, -1)), ((0, 0.40, 0.0), (0, -1, 0)),
                        ((0, 0.10, 0.34), (0, -0.9, 1))]),
                ("p2", [((0, 0.0, 0.29), (0, 0.15, -1))])],
        tail_livery=[("p2", [((0, 0, 0.80), (0, 0.10, -1))])],
    ),
    "zx4rr": dict(
        title="Z*-4RR", wb=1.38, rF=0.29, rR=0.305, rake=23.5, style="sport", body="zx",
        exhaust="side", swingarm="double", spokes=(5, "y", 0.25), engine="i4", eng_w=0.31,
        p1="#62b51f", p2="#eef0f2", p3="#121416", wheel="#62b51f", fork="#c9a24f", frame="#121416",
        seat="#161616", rider=("#eef0f2", "#121416", "#62b51f"), rider_accent="#62b51f",
        fair=scaled(ZX_FAIR, 0.95, 0.97), tank=scaled(ZX_TANK, 0.96), tail=scaled(ZX_TAIL, 0.95, dz=-0.01),
        screen=ZX_SCREEN, tank_color="p3",
        livery=[("p3", [((0, 0.20, 0.50), (0, 0.5, -1))]), ("p2", [((0, 0.0, 0.60), (0, 0.6, -1)),
                                                                  ((0, 0.62, 0.0), (0, -1, 0)),
                                                                  ((0, 0.10, 0.0), (0, 1, 0))])],
        tail_livery=[("p2", [((0, 0, 0.79), (0, 0.15, -1))])],
    ),
    "mt25": dict(
        title="M*-25", wb=1.38, rF=0.29, rR=0.30, rake=25, style="naked", body="mt",
        exhaust="stubby", swingarm="double", spokes=(5, "twin", 0.0), engine="twin", eng_w=0.36,
        p1="#2347c9", p2="#2d3036", p3="#0f1012", wheel="#2347c9", fork="#c9a24f", frame="#2d3036",
        seat="#181818", rider=("#16181b", "#1c2638", "#2347c9"), rider_accent="#2347c9",
        tank=[(0.440, .820, .740, .790, .080, .070, 2.4, 2.4),
              (0.360, .935, .700, .815, .190, .150, 3.0, 3.0),
              (0.230, .980, .700, .830, .215, .165, 3.2, 3.2),
              (0.090, .965, .710, .820, .200, .160, 3.0, 3.0),
              (-0.030, .915, .720, .800, .170, .140, 2.8, 2.8),
              (-0.120, .860, .730, .785, .120, .100, 2.6, 2.6),
              (-0.145, .825, .740, .780, .050, .050, 2.4, 2.4)],
        tail=[(-0.080, .835, .660, .760, .145, .115, 3.0, 3.0),
              (-0.280, .845, .700, .785, .150, .115, 3.2, 3.2),
              (-0.480, .880, .760, .830, .130, .095, 3.0, 3.0),
              (-0.650, .915, .815, .870, .085, .065, 2.8, 2.8),
              (-0.740, .925, .850, .888, .040, .035, 2.4, 2.4),
              (-0.765, .918, .870, .892, .010, .010, 2.0, 2.0)],
        tank_color="p1", livery=[], tail_livery=[("p2", [((0, 0, 0.78), (0, 0.1, -1))])],
    ),
    # Büyük macera motoru: boxer iki silindir, yüksek cam, gaga, alüminyum çantalar
    "gs1200": dict(
        title="GS 1200", wb=1.52, rF=0.34, rR=0.33, rake=26, style="naked", body="mt",
        exhaust="side", swingarm="single", spokes=(12, "blade", 0.0), engine="twin", eng_w=0.30,
        p1="#e9eaec", p2="#1d4fa0", p3="#c8102e", wheel="#1a1b1e", fork="#c9a24f", frame="#2a2c30",
        seat="#1b1b1d", rider=("#3a3f46", "#1f2328", "#e9eaec"), rider_accent="#1d4fa0",
        tank=[(0.440, .880, .760, .830, .100, .090, 2.4, 2.4),
              (0.360, 1.000, .720, .860, .230, .180, 3.0, 3.0),
              (0.230, 1.040, .720, .870, .260, .200, 3.2, 3.2),
              (0.090, 1.020, .730, .860, .240, .190, 3.0, 3.0),
              (-0.030, .960, .740, .840, .200, .160, 2.8, 2.8),
              (-0.120, .900, .750, .820, .140, .110, 2.6, 2.6),
              (-0.145, .870, .760, .815, .060, .060, 2.4, 2.4)],
        tail=[(-0.080, .900, .700, .800, .170, .130, 3.0, 3.0),
              (-0.280, .910, .740, .825, .175, .130, 3.2, 3.2),
              (-0.480, .930, .790, .860, .160, .115, 3.0, 3.0),
              (-0.650, .950, .835, .890, .120, .090, 2.8, 2.8),
              (-0.740, .955, .865, .905, .060, .050, 2.4, 2.4),
              (-0.765, .948, .885, .910, .015, .015, 2.0, 2.0)],
        tank_color="p1", livery=[], tail_livery=[("p2", [((0, 0, 0.83), (0, 0.1, -1))])],
    ),
    "panigale": dict(
        title="Pan*gale V4", wb=1.47, rF=0.30, rR=0.32, rake=24.5, style="sport", body="pani",
        exhaust="under", swingarm="single", spokes=(3, "blade", 0.35), engine="v4", eng_w=0.34,
        p1="#c8102e", p2="#c8102e", p3="#1a1a1c", wheel="#1c1d20", fork="#d4a83a", frame="#c8102e",
        seat="#161616", rider=("#c8102e", "#f2f2f2", "#c8102e"), rider_accent="#f2f2f2",
        fair=[(0.960, .745, .725, .735, .010, .010, 2.0, 2.0),
              (0.920, .772, .690, .730, .060, .050, 2.3, 2.2),
              (0.860, .812, .660, .728, .140, .105, 2.6, 2.4),
              (0.770, .852, .648, .724, .205, .150, 3.0, 2.6),
              (0.660, .878, .645, .718, .245, .175, 3.2, 2.8),
              (0.560, .886, .605, .708, .262, .185, 3.3, 3.0),
              (0.470, .860, .470, .668, .268, .188, 3.4, 3.2),
              (0.380, .785, .300, .605, .266, .188, 3.4, 3.4),
              (0.280, .725, .215, .550, .258, .180, 3.4, 3.4),
              (0.150, .680, .200, .495, .240, .170, 3.4, 3.4),
              (0.030, .630, .215, .465, .200, .145, 3.2, 3.2),
              (-0.050, .590, .260, .458, .135, .105, 3.0, 2.8),
              (-0.085, .550, .310, .455, .035, .035, 2.4, 2.4)],
        tank=scaled(ZX_TANK, 0.94, 0.96),
        tail=[(-0.080, .850, .660, .770, .140, .110, 3.0, 3.0),
              (-0.280, .860, .700, .790, .135, .100, 3.2, 3.2),
              (-0.500, .920, .790, .860, .112, .080, 3.2, 3.2),
              (-0.700, .985, .875, .935, .075, .052, 3.0, 3.0),
              (-0.860, 1.030, .945, .990, .038, .028, 2.6, 2.6),
              (-0.920, 1.040, .985, 1.012, .010, .010, 2.0, 2.0)],
        screen=[(0.745, .850, .858, .135, .55), (0.650, .872, .955, .135, .65), (0.565, .880, 1.005, .110, .8),
                (0.525, .878, 1.012, .085, .9)],
        tank_color="p1", livery=[("p3", [((0, 0, 0.30), (0, 0.2, -1))])], tail_livery=[],
    ),
    "hayabusa": dict(
        title="Hay*busa", wb=1.48, rF=0.31, rR=0.32, rake=24.5, style="sport", body="busa",
        exhaust="twin", swingarm="double", spokes=(6, "blade", 0.0), engine="i4", eng_w=0.40,
        p1="#e9e7e2", p2="#7d0a12", p3="#1a1b1e", wheel="#2a2b2e", fork="#c9a24f", frame="#2a2b2e",
        seat="#161616", rider=("#16171a", "#16171a", "#e9e7e2"), rider_accent="#7d0a12",
        fair=[(0.975, .770, .730, .750, .035, .030, 2.2, 2.2),
              (0.940, .810, .690, .748, .120, .095, 2.4, 2.3),
              (0.870, .860, .662, .745, .205, .155, 2.6, 2.4),
              (0.770, .905, .652, .740, .265, .195, 2.8, 2.6),
              (0.660, .930, .650, .735, .300, .215, 3.0, 2.8),
              (0.555, .935, .610, .720, .318, .225, 3.1, 3.0),
              (0.460, .905, .470, .680, .322, .228, 3.2, 3.2),
              (0.375, .820, .300, .615, .318, .226, 3.2, 3.2),
              (0.280, .750, .215, .560, .310, .218, 3.2, 3.2),
              (0.150, .700, .200, .500, .290, .205, 3.2, 3.2),
              (0.030, .655, .214, .470, .245, .175, 3.0, 3.0),
              (-0.055, .610, .262, .462, .165, .128, 2.8, 2.8),
              (-0.095, .570, .310, .460, .045, .045, 2.4, 2.4)],
        tank=[(0.420, .820, .700, .770, .100, .090, 2.4, 2.4),
              (0.360, .930, .690, .800, .195, .165, 2.8, 3.0),
              (0.250, .990, .690, .820, .225, .190, 3.0, 3.2),
              (0.110, .995, .700, .820, .225, .185, 3.0, 3.2),
              (-0.020, .950, .705, .800, .190, .155, 2.8, 3.0),
              (-0.120, .880, .720, .785, .135, .115, 2.6, 2.6),
              (-0.150, .840, .728, .780, .060, .060, 2.4, 2.4)],
        tail=[(-0.080, .850, .650, .765, .165, .130, 3.0, 3.0),
              (-0.280, .860, .680, .785, .170, .132, 3.0, 3.0),
              (-0.480, .905, .720, .830, .172, .135, 2.8, 2.8),
              (-0.680, .935, .760, .860, .150, .120, 2.6, 2.6),
              (-0.850, .945, .790, .875, .105, .090, 2.4, 2.4),
              (-0.940, .935, .815, .880, .050, .045, 2.2, 2.2),
              (-0.965, .915, .840, .880, .012, .012, 2.0, 2.0)],
        screen=[(0.835, .900, .905, .135, .5), (0.730, .930, 1.010, .155, .6), (0.625, .938, 1.065, .140, .75),
                (0.565, .935, 1.080, .105, .9)],
        tank_color="p1",
        livery=[("p2", [((0, 0.0, 0.55), (0, 0.30, -1))])],
        tail_livery=[("p2", [((0, 0, 0.84), (0, 0.0, -1))])],
    ),
    # MT-07: kaslı çıplak sokak motoru, tek göz projektör + kanat DRL, cyan jant
    "mt07": dict(
        title="M*-07", wb=1.40, rF=0.295, rR=0.31, rake=24.5, style="naked", body="mt07",
        exhaust="stubby", swingarm="double", spokes=(5, "y", 0.15), engine="twin", eng_w=0.38,
        p1="#1e222a", p2="#00c4d4", p3="#323842", wheel="#00c4d4", fork="#1f2126", frame="#24272d",
        seat="#161618", rider=("#191c22", "#1c222e", "#00c4d4"), rider_accent="#00c4d4",
        tank=[(0.450, .845, .740, .805, .095, .085, 2.5, 2.5),
              (0.365, .965, .700, .835, .215, .165, 3.1, 3.0),
              (0.235, 1.005, .700, .850, .238, .178, 3.3, 3.2),
              (0.095, .980, .710, .835, .218, .168, 3.1, 3.0),
              (-0.030, .920, .720, .808, .178, .145, 2.8, 2.8),
              (-0.120, .865, .732, .790, .122, .102, 2.6, 2.6),
              (-0.145, .830, .742, .784, .052, .052, 2.4, 2.4)],
        tail=[(-0.080, .845, .665, .765, .148, .115, 3.0, 3.0),
              (-0.270, .858, .710, .795, .150, .112, 3.2, 3.2),
              (-0.460, .895, .775, .845, .125, .090, 3.0, 3.0),
              (-0.620, .930, .835, .888, .082, .062, 2.8, 2.8),
              (-0.710, .942, .872, .908, .038, .032, 2.4, 2.4),
              (-0.735, .935, .890, .912, .010, .010, 2.0, 2.0)],
        tank_color="p1", livery=[], tail_livery=[("p2", [((0, 0, 0.80), (0, 0.12, -1))])],
    ),
    # Y*F-R1M: yarış mavisi + karbon/gümüş, M-hava kanallı burun, geçitli kuyruk
    "r1": dict(
        title="Y*F-R1M", wb=1.405, rF=0.30, rR=0.315, rake=24.0, style="sport", body="r1",
        exhaust="side", swingarm="double", spokes=(5, "y", 0.18), engine="v4", eng_w=0.35,
        p1="#1246d6", p2="#d5dae2", p3="#15171c", wheel="#1246d6", fork="#d9ad3b", frame="#8d939c",
        seat="#151517", rider=("#1246d6", "#16181e", "#d5dae2"), rider_accent="#1246d6",
        fair=scaled(ZX_FAIR, 0.97, 0.99),
        tank=scaled(ZX_TANK, 0.98, 1.01),
        tail=[(-0.080, .848, .650, .765, .148, .115, 3.0, 3.0),
              (-0.270, .860, .695, .792, .145, .108, 3.2, 3.2),
              (-0.480, .915, .775, .855, .128, .092, 3.2, 3.2),
              (-0.670, .970, .855, .918, .092, .065, 3.0, 3.0),
              (-0.830, 1.015, .925, .972, .048, .035, 2.6, 2.6),
              (-0.900, 1.022, .965, .992, .012, .012, 2.0, 2.0)],
        screen=ZX_SCREEN, tank_color="p2",
        livery=[("p3", [((0, 0.0, 0.34), (0, 0.2, -1))]),
                ("p2", [((0, 0.42, 0.56), (0, -0.5, 1)), ((0, 0.72, 0.0), (0, -1, 0)),
                        ((0, 0.0, 0.75), (0, 0, -1))])],
        tail_livery=[("p3", [((0, 0, 0.82), (0, 0.12, -1))])],
    ),
    # S 1000 R*: üç renkli pist superbike, solungaç yan çıkışlar, aero kanatçıklar
    "s1000rr": dict(
        title="S 1000 R*", wb=1.44, rF=0.30, rR=0.315, rake=23.8, style="sport", body="s1000rr",
        exhaust="stubby", swingarm="double", spokes=(7, "blade", 0.12), engine="i4", eng_w=0.36,
        p1="#f0f2f6", p2="#1656c8", p3="#d81b2a", wheel="#16181c", fork="#c9a24f", frame="#26292f",
        seat="#161618", rider=("#f0f2f6", "#16181c", "#d81b2a"), rider_accent="#1656c8",
        fair=scaled(ZX_FAIR, 0.99, 0.99),
        tank=scaled(ZX_TANK, 0.97, 0.99),
        tail=scaled(ZX_TAIL, 0.96, 1.0, dz=0.01),
        screen=ZX_SCREEN, tank_color="p1",
        livery=[("p2", [((0, 0.25, 0.50), (0, 0.65, -1)), ((0, 0.0, 0.28), (0, 0.15, 1))]),
                ("p3", [((0, 0.20, 0.56), (0, 0.65, -1)), ((0, 0.18, 0.49), (0, -0.65, 1))]),
                ("p2", [((0, 0.0, 0.28), (0, 0.12, -1))])],
        tail_livery=[("p3", [((0, 0, 0.83), (0, 0.12, -1))])],
    ),
    # N*nja H2R: süperşarjlı pist canavarı, yeşil kafes şasi, çift kat dev karbon kanatlar
    "h2r": dict(
        title="N*nja H2R", wb=1.45, rF=0.30, rR=0.32, rake=24.5, style="sport", body="h2r",
        exhaust="side", swingarm="single", spokes=(5, "y", 0.30), engine="i4", eng_w=0.37,
        p1="#1b1e24", p2="#4ae024", p3="#101216", wheel="#181a1f", fork="#d2a538", frame="#4ae024",
        seat="#141416", rider=("#14161a", "#14161a", "#4ae024"), rider_accent="#4ae024",
        fair=scaled(ZX_FAIR, 1.02, 1.01),
        tank=scaled(ZX_TANK, 1.02, 1.02),
        tail=[(-0.080, .855, .655, .770, .148, .112, 3.2, 3.2),
              (-0.280, .875, .705, .802, .142, .102, 3.2, 3.2),
              (-0.500, .935, .795, .872, .118, .082, 3.2, 3.2),
              (-0.700, 1.000, .885, .948, .078, .055, 3.0, 3.0),
              (-0.860, 1.045, .958, 1.002, .038, .028, 2.6, 2.6),
              (-0.925, 1.052, .995, 1.022, .010, .010, 2.0, 2.0)],
        screen=[(0.755, .875, .888, .145, .55), (0.655, .900, .995, .145, .65), (0.565, .908, 1.052, .120, .8),
                (0.520, .905, 1.062, .092, .9)],
        tank_color="p1",
        livery=[("p3", [((0, 0.0, 0.36), (0, 0.25, -1))]),
                ("p2", [((0, 0.35, 0.56), (0, 0.85, -1)), ((0, 0.35, 0.52), (0, -0.85, 1)),
                        ((0, 0.58, 0.0), (0, -1, 0))])],
        tail_livery=[("p2", [((0, 0, 0.84), (0, 0.10, -1)), ((0, 0, 0.81), (0, -0.10, 1))])],
    ),
}


ring2 = lib.ring2



def build(bid):
    S = BIKES[bid]
    lib.reset()
    k = S["wb"] / 1.40
    ky = lambda y: y * k  # noqa: E731

    acc = lin(S.get("rider_accent", S["p1"]))
    P1 = mat(f"{bid}_Paint", lin(S["p1"]), metal=0.25, rough=0.32, coat=1.0, coat_rough=0.02)
    P2 = mat(f"{bid}_Paint2", lin(S["p2"]), metal=0.2, rough=0.35, coat=1.0, coat_rough=0.03)
    P3 = mat(f"{bid}_Paint3", lin(S["p3"]), metal=0.15, rough=0.45, coat=0.6, coat_rough=0.08)
    DARK = mat("Plastic_Dark", (0.010, 0.010, 0.011), rough=0.55)
    MATTE = mat("Plastic_Matte", (0.018, 0.018, 0.02), rough=0.8)
    VOID = mat("Vent_Void", (0.003, 0.003, 0.003), rough=0.9)
    FRAME = mat(f"{bid}_Frame", lin(S["frame"]), metal=0.75, rough=0.32, coat=0.4)
    WHEEL = mat(f"{bid}_Wheel", lin(S["wheel"]), metal=0.4, rough=0.3, coat=0.8, coat_rough=0.05)
    FORK = mat(f"{bid}_Fork", lin(S["fork"]), metal=1.0, rough=0.22)
    FORK_IN = mat("Fork_Inner", (0.75, 0.75, 0.77), metal=1.0, rough=0.06)
    CHROME = mat("Chrome", (0.92, 0.92, 0.94), metal=1.0, rough=0.06)
    STEEL = mat("Steel_Disc", (0.55, 0.55, 0.57), metal=1.0, rough=0.32)
    ALU = mat("Engine_Alu", (0.48, 0.48, 0.5), metal=1.0, rough=0.38)
    ALU_B = mat("Alu_Brushed", (0.7, 0.7, 0.72), metal=1.0, rough=0.22)
    CAST = mat("Engine_Black", (0.035, 0.035, 0.038), metal=0.5, rough=0.45)
    CALIPER = mat("Caliper", lin("#b8202a") if bid != "panigale" else lin("#c9a24f"), metal=0.3, rough=0.35,
                  coat=0.6)
    RUBBER = mat("Rubber", (0.018, 0.018, 0.019), rough=0.88)
    SEATM = mat(f"{bid}_Seat", lin(S["seat"]), rough=0.75)
    SMOKE = mat("Screen_Smoke", (0.03, 0.035, 0.04), metal=0.0, rough=0.02, alpha=0.55, double=True)
    HEAD = mat("Lamp_LED", (1, 1, 1), emit=(0.85, 0.92, 1.0), strength=10)
    DRL = mat("Lamp_DRL", (1, 1, 1), emit=(0.9, 0.95, 1.0), strength=4)
    LENS = mat("Lamp_Lens", (0.05, 0.05, 0.055), metal=0.9, rough=0.05)
    TAIL = mat("Lamp_Tail", (0.4, 0.0, 0.0), emit=(1, 0.04, 0.02), strength=6)
    AMBER = mat("Lamp_Amber", (0.5, 0.25, 0.0), emit=(1, 0.45, 0.05), strength=1.5)
    EXH = mat("Exhaust_Ti", (0.36, 0.33, 0.36), metal=1.0, rough=0.28)
    CARBON = mat("Carbon", (0.02, 0.02, 0.022), metal=0.3, rough=0.25, coat=1.0, coat_rough=0.02)
    TFT = mat("Dash_TFT", (0.02, 0.02, 0.03), emit=(0.25, 0.45, 0.8), strength=1.2)
    paint = {"p1": P1, "p2": P2, "p3": P3}
    tank_m = paint[S.get("tank_color", "p1")]

    RAKE = math.radians(S["rake"])
    UP = V((0, -math.sin(RAKE), math.cos(RAKE)))
    rF, rR = S["rF"], S["rR"]
    FA = V((0, S["wb"] / 2, rF))
    RA = V((0, -S["wb"] / 2, rR))
    HB = FA + UP * ((0.72 - rF) / math.cos(RAKE))
    HT = HB + UP * 0.14
    STEER_M = Matrix.Translation(HB) @ Matrix.Rotation(RAKE, 4, "X")
    SP = V((0, RA.y + 0.58 * k, 0.44))  # salıncak pivotu
    naked = S["body"] in ("mt", "mt07")
    sport = S["style"] == "sport"

    root = empty(f"PMG_{bid}", size=0.5)

    # ============ Tekerlekler ============
    def wheel(name, c, R, tw, rimw, front, parent):
        b = Builder()
        n, style, twist = S["spokes"]
        parts.tire(b, R, tw, RUBBER)
        parts.rim(b, rimw, WHEEL)
        parts.spokes(b, n, style, WHEEL, twist=twist, width=0.026 if style != "y" else 0.02)
        parts.hub(b, 0.13 if front else 0.17, WHEEL)
        if front:
            for sx in (-1, 1):
                parts.disc(b, sx * 0.074, 0.160, 0.112, STEEL, ALU_B, CAST, wave=14 if bid != "hayabusa" else 0)
        else:
            parts.disc(b, 0.078, 0.110, 0.078, STEEL, CAST, CAST, wave=10, holes=False, carrier_r=0.06)
            parts.sprocket(b, -0.088, 0.105, CAST, teeth=42)
            if S["swingarm"] == "single":  # tek kollu salıncakta sağda göbek somunu
                b.lathe([(0.08, 0.05), (0.11, 0.045), (0.125, 0.03), (0.13, 0.0)], (0, 0, 0), ALU_B, seg=6)
        b.cyl((-0.1, 0, 0), (0.1, 0, 0), 0.012, m=CHROME, seg=10)
        bmesh_tr = Matrix.Translation(c)
        import bmesh
        bmesh.ops.transform(b.bm, matrix=bmesh_tr, verts=list(b.bm.verts))
        return b.build(name, pivot=Matrix.Translation(c), parent=parent)

    # ============ Gövde ============
    body = Builder()
    M_ENG = {"alu": ALU, "dark": CAST, "cover": CAST if bid in ("zx6r", "zx4rr") else ALU_B, "black": CAST,
             "filter": CAST}
    eb = SP + V((0, 0.26, -0.10))
    if S["engine"] == "v4":
        ex_start = parts.inline4(body, eb, M_ENG, width=S["eng_w"], vee=True)
    else:
        ex_start = parts.inline4(body, eb, M_ENG, width=S["eng_w"], twin=S["engine"] == "twin", naked=naked)

    # Şasi
    if naked:  # çelik boru elmas şasi
        for sx in (-1, 1):
            for path in ([HB + UP * 0.08 + V((sx * 0.04, 0, 0)), (sx * 0.12, ky(0.30), 0.80),
                          (sx * 0.14, ky(0.0), 0.72), (sx * 0.13, SP.y + 0.04, SP.z + 0.06)],
                         [HB + V((sx * 0.04, -0.02, -0.02)), (sx * 0.13, ky(0.34), 0.56), (sx * 0.15, ky(0.24), 0.40)]):
                body.sweep(lib.smooth_path(path, 4), 0.019, FRAME, seg=12)
            body.rbox((sx * 0.125, SP.y + 0.02, SP.z + 0.02), (0.03, 0.14, 0.2), FRAME, bevel=0.01)
    else:  # alüminyum çift kiriş
        beam = rrect(0.045, 0.11, 0.014, 2)
        for sx in (-1, 1):
            path = [HB + UP * 0.03 + V((sx * 0.055, -0.02, 0)), (sx * 0.13, ky(0.33), 0.70),
                    (sx * 0.155, ky(0.16), 0.64), (sx * 0.15, ky(0.0), 0.58), (sx * 0.135, SP.y + 0.06, SP.z + 0.06)]
            body.sweep_sec(lib.smooth_path(path, 4), beam, FRAME, scl=lambda t: (1.0, 1.15 - 0.35 * t),
                           up=(0, 0, 1))
            body.rbox((sx * 0.13, SP.y + 0.02, SP.z + 0.0), (0.04, 0.16, 0.24), FRAME, bevel=0.015, segs=2)
    body.cyl(HB - UP * 0.03, HT + UP * 0.01, 0.042, m=FRAME, seg=16)  # direksiyon kafası
    # Sele altı şasi (arka)
    for sx in (-1, 1):
        body.sweep([(sx * 0.12, SP.y + 0.06, 0.66), (sx * 0.10, ky(-0.45), 0.80), (sx * 0.07, ky(-0.68), 0.87)],
                   0.012, FRAME, seg=8)

    # Radyatör
    if not naked:
        parts.radiator(body, V((0, ky(0.36), 0.50)), S["eng_w"] + 0.04, 0.32, rx(-14), CAST, VOID, CAST)
    else:
        parts.radiator(body, V((0, ky(0.38), 0.52)), 0.30, 0.26, rx(-12), CAST, VOID, CAST)

    # Salıncak
    if S["swingarm"] == "single":
        arm = rrect(0.06, 0.13, 0.02, 3)
        body.sweep_sec(lib.smooth_path([(-0.12, SP.y, SP.z), (-0.135, SP.y - 0.25, SP.z - 0.04),
                                        (-0.125, RA.y + 0.08, RA.z + 0.01), (-0.11, RA.y, RA.z)], 4),
                       arm, FRAME if bid != "panigale" else ALU_B, scl=lambda t: (1.0, 1.25 - 0.45 * t), up=(0, 0, 1))
        body.lathe([(-0.16, 0.075), (-0.04, 0.075), (-0.035, 0.06), (-0.035, 0.0)], RA, ALU_B, seg=32)
        body.cyl((-0.10, SP.y, SP.z), (0.12, SP.y, SP.z), 0.03, m=FRAME, seg=14)
        sa_m = ALU_B
    else:
        arm = rrect(0.045, 0.095, 0.014, 2)
        for sx in (-1, 1):
            body.sweep_sec(lib.smooth_path([(sx * 0.12, SP.y, SP.z), (sx * 0.13, SP.y - 0.2, SP.z + 0.01),
                                            (sx * 0.135, RA.y + 0.05, RA.z + 0.005), (sx * 0.135, RA.y - 0.02, RA.z)],
                                           4),
                           arm, ALU_B if not naked else FRAME, scl=lambda t: (1.0, 1.3 - 0.5 * t), up=(0, 0, 1))
            body.rbox((sx * 0.135, RA.y - 0.035, RA.z), (0.05, 0.05, 0.05), CAST, bevel=0.01)  # gergi
        body.sweep_sec([(-0.12, SP.y - 0.12, SP.z + 0.02), (0.12, SP.y - 0.12, SP.z + 0.02)],
                       rrect(0.05, 0.04, 0.012, 2), ALU_B if not naked else FRAME, up=(0, 1, 0))
        body.cyl((-0.13, SP.y, SP.z), (0.13, SP.y, SP.z), 0.028, m=FRAME, seg=14)
        body.cyl((-0.16, RA.y, RA.z), (0.16, RA.y, RA.z), 0.016, m=CHROME, seg=10)
        sa_m = ALU_B
    # Arka kaliper (sağ, aksın önü-altı)
    parts.caliper(body, RA + V((0.078, 0.06, -0.085)), rx(145), CAST, DARK)
    # Zincir
    parts.chain(body, eb + V((0, -0.16, -0.01)), 0.035, RA, 0.105, -0.088, CAST)
    # Amortisör
    parts.shock(body, (0, SP.y - 0.02, SP.z + 0.02), (0, SP.y + 0.02, SP.z + 0.34), FORK, CAST,
                m_res=FORK if sport else None)
    # Arka çamurluk (hugger)
    body.sweep_sec([V((0, RA.y + (rR + 0.04) * math.cos(math.radians(a)), RA.z + (rR + 0.04) * math.sin(math.radians(a))))
                    for a in range(55, 150, 8)], [(0.0, -0.07), (0.0, 0.07), (-0.02, 0.075), (-0.02, -0.075)],
                   CARBON if sport else MATTE, up=(1, 0, 0))

    # --- Egzoz ---
    ex_tips = []
    collector = V((0.06, eb.y - 0.06, 0.10))
    ncyl = 2 if S["engine"] == "twin" else 4
    if S["engine"] != "v4":
        parts.headers(body, ex_start, ncyl, (S["eng_w"] * 0.72 if ncyl == 2 else S["eng_w"]) * 0.92 / ncyl * 1.0,
                      collector, EXH, r=0.018, drop=0.25)

    def muffler(p0, p1, w, h, m_body, m_cap, sec="hex"):
        d = (p1 - p0)
        sh = rrect(w, h, min(w, h) * (0.45 if sec == "round" else 0.25), 3)
        body.sweep_sec([p0, p0 + d * 0.5, p1], sh, m_body, scl=lambda t: (1.0 - 0.15 * t, 1.0 - 0.12 * t),
                       up=(0, 0, 1))
        body.sweep_sec([p1 - d.normalized() * 0.005, p1 + d.normalized() * 0.04], sh, m_cap,
                       scl=lambda t: (0.85 - 0.25 * t, 0.86 - 0.25 * t), up=(0, 0, 1))
        tip = p1 + d.normalized() * 0.045
        body.cyl(tip - d.normalized() * 0.02, tip + d.normalized() * 0.005, 0.022, m=VOID, seg=12)
        return tip, d

    if S["exhaust"] == "side":
        m0, m1 = V((0.14, SP.y + 0.06, 0.22)), V((0.19, SP.y - 0.17 * k, 0.37))
        body.sweep(lib.smooth_path([collector, (0.10, eb.y - 0.16, 0.12), m0], 4), 0.032, EXH, seg=12)
        ex_tips.append(muffler(m0, m1, 0.13, 0.15, CAST, EXH))
    elif S["exhaust"] == "stubby":
        m0, m1 = V((0.10, eb.y - 0.12, 0.16)), V((0.18, SP.y - 0.06, 0.24))
        body.sweep(lib.smooth_path([collector, m0], 3), 0.03, EXH, seg=12)
        ex_tips.append(muffler(m0, m1, 0.14, 0.15, CAST, EXH))
    elif S["exhaust"] == "under":
        body.rbox((0.02, eb.y - 0.02, 0.17), (0.26, 0.36, 0.12), EXH, bevel=0.03, segs=3)
        body.rbox((0.02, eb.y - 0.02, 0.165), (0.272, 0.30, 0.1), CARBON, bevel=0.03, segs=3)
        for i, sz in enumerate((0.15, 0.20)):
            t0 = V((0.10, eb.y - 0.17, sz))
            t1 = t0 + V((0.07, -0.13, 0.04))
            body.sweep_sec([t0, t1], lib.ellipse(0.045, 0.035, 14), EXH, up=(0, 0, 1))
            body.cyl(t1 - V((0, 0.01, 0)), t1 + V((0.003, -0.002, 0.001)), 0.015, m=VOID, seg=10)
            ex_tips.append((t1, t1 - t0))
        for sx in (-1, 1):  # V4 manifoldları
            body.sweep(lib.smooth_path([eb + V((sx * 0.08, 0.20, 0.26)), eb + V((sx * 0.07, 0.30, 0.08)),
                                        eb + V((sx * 0.05, 0.22, -0.12)), V((0.02, eb.y + 0.08, 0.13))], 4),
                       0.02, EXH, seg=10)
    else:  # twin: iki yanda uzun susturucu
        for sx in (-1, 1):
            m0, m1 = V((sx * 0.17, SP.y + 0.0, 0.30)), V((sx * 0.20, SP.y - 0.44 * k, 0.48))
            body.sweep(lib.smooth_path([collector * V((sx, 1, 1)), (sx * 0.12, eb.y - 0.12, 0.16), m0], 4), 0.034,
                       EXH, seg=12)
            ex_tips.append(muffler(m0, m1, 0.12, 0.15, ALU_B, CHROME, "round"))

    # --- Kaporta ---
    def stations(st, sub=3):
        return lib.catmull([(ky(s[0]),) + tuple(s[1:]) for s in st], sub)

    def loft(st, m, sub=3, seg=44):
        rings = [ring2(*s, seg=seg) for s in stations(st, sub)]
        vs = body.loft(rings, m)
        return body.tag(vs)

    def side(planes, sx):
        """Düzlemlere x işareti düzlemi ekler (sağ/sol)."""
        return list(planes) + [((0, 0, 0), (sx, 0, 0))]

    def livery(pid, spec):
        for key, planes in spec:
            body.paint(pid, [(V(c), V(n)) for c, n in planes], paint[key])

    head_c = V((0, ky(0.92), 0.76))
    def Pl(y, z, ny, nz):
        """y-z düzleminde eğik düzlem: (0, y, z) noktasından, normal (0, ny, nz)."""
        return ((0, ky(y), z), (0, ny, nz))

    def Ymin(y):
        return ((0, ky(y), 0), (0, 1, 0))

    def Ymax(y):
        return ((0, ky(y), 0), (0, -1, 0))

    def Zmin(z):
        return ((0, 0, z), (0, 0, 1))

    def Zmax(z):
        return ((0, 0, z), (0, 0, -1))

    def Xin(sx, a, b):
        """|x| a ile b arasında, sx tarafında."""
        return [((sx * a, 0, 0), (sx, 0, 0)), ((sx * b, 0, 0), (-sx, 0, 0))]

    def Xmid(a):
        return [((a, 0, 0), (-1, 0, 0)), ((-a, 0, 0), (1, 0, 0))]

    if not naked:
        fpid = loft(S["fair"], P1)
        livery(fpid, S["livery"])
        if S["body"] == "zx":
            # Ram-air girişi ortada, iki ince LED far iki yanda
            body.region(fpid, [Ymin(0.83), Zmin(0.71), Zmax(0.765)] + Xmid(0.035), VOID, inset=0.004, depth=-0.03)
            for sx in (-1, 1):
                body.region(fpid, [Ymin(0.80), Pl(0.86, 0.755, 0.3, 1), Pl(0.86, 0.80, 0.3, -1)]
                            + Xin(sx, 0.045, 0.155), LENS, inset=0.003, depth=-0.006)
                body.region(fpid, [Ymin(0.80), Pl(0.86, 0.766, 0.3, 1), Pl(0.86, 0.79, 0.3, -1)]
                            + Xin(sx, 0.06, 0.14), HEAD, inset=0.003)
                # Yan hava çıkışı (ön tekerlek arkası)
                body.region(fpid, [Pl(0.30, 0.48, 1, 0.25), Pl(0.44, 0.48, -1, -0.15), Zmin(0.40),
                                   Pl(0.37, 0.56, -0.25, -1)] + Xin(sx, 0.18, 1.0), VOID, inset=0.006, depth=-0.025)
                # Sinyal
                body.region(fpid, [Ymin(0.56), Ymax(0.62), Zmin(0.73), Zmax(0.745)] + Xin(sx, 0.2, 1.0),
                            AMBER, inset=0.002)
        elif S["body"] == "pani":
            for sx in (-1, 1):
                # İnce eğik DRL çizgileri, altta gizli far boşluğu
                body.region(fpid, [Ymin(0.78), Pl(0.84, 0.755, 0.35, 1), Pl(0.84, 0.776, 0.45, -1)]
                            + Xin(sx, 0.04, 0.17), DRL, inset=0.002, depth=-0.004)
                body.region(fpid, [Ymin(0.84), Zmin(0.69), Pl(0.88, 0.735, 0.3, -1)] + Xin(sx, 0.03, 0.12),
                            VOID, inset=0.004, depth=-0.03)
                body.region(fpid, [Pl(0.26, 0.45, 1, 0.3), Pl(0.42, 0.45, -1, -0.2), Zmin(0.36),
                                   Pl(0.34, 0.55, -0.3, -1)] + Xin(sx, 0.17, 1.0), VOID, inset=0.006, depth=-0.025)
                # Kanatçıklar (çift katlı)
                for dz in (0.0, 0.045):
                    body.rbox((sx * 0.27, ky(0.60), 0.67 + dz), (0.11, 0.12, 0.008), CARBON,
                              rot=ry(sx * -10) @ rx(-6), bevel=0.003, segs=1)
                body.rbox((sx * 0.325, ky(0.60), 0.692), (0.008, 0.12, 0.06), CARBON, bevel=0.003, segs=1)
        elif S["body"] == "busa":
            # Dikey çift far (ortada), iki yanda hava girişi
            body.region(fpid, [Ymin(0.90), Zmin(0.70), Zmax(0.80)] + Xmid(0.06), LENS, inset=0.004, depth=-0.008)
            body.region(fpid, [Ymin(0.90), Zmin(0.765), Zmax(0.795)] + Xmid(0.045), HEAD, inset=0.002)
            body.region(fpid, [Ymin(0.90), Zmin(0.71), Zmax(0.74)] + Xmid(0.04), HEAD, inset=0.002)
            for sx in (-1, 1):
                body.region(fpid, [Ymin(0.84), Zmin(0.69), Pl(0.90, 0.74, 0.2, -1)] + Xin(sx, 0.09, 0.20),
                            VOID, inset=0.005, depth=-0.03)
                body.region(fpid, [Ymin(0.86), Pl(0.90, 0.775, 0.4, 1), Pl(0.90, 0.80, 0.6, -1)]
                            + Xin(sx, 0.07, 0.19), AMBER, inset=0.002)
                # Kendine özgü yan çıkışlar (üç eğik yarık)
                for j in range(3):
                    y0 = 0.30 - j * 0.05
                    body.region(fpid, [Pl(y0, 0.46, -1, -0.5), Pl(y0 - 0.022, 0.46, 1, 0.5), Zmin(0.34),
                                       Zmax(0.58)] + Xin(sx, 0.2, 1.0), VOID, inset=0.003, depth=-0.02)
        elif S["body"] == "r1":
            # M-şekilli merkezi ram-air girişi, kaş altında gizli çift projektör + keskin DRL kaşları
            body.region(fpid, [Ymin(0.83), Zmin(0.715), Zmax(0.78)] + Xmid(0.042), VOID, inset=0.004, depth=-0.035)
            for sx in (-1, 1):
                # Üst kaş DRL şeridi
                body.region(fpid, [Ymin(0.79), Pl(0.85, 0.772, 0.38, 1), Pl(0.85, 0.792, 0.42, -1)]
                            + Xin(sx, 0.055, 0.18), DRL, inset=0.002, depth=-0.003)
                # Alt gizli projektör gözleri
                body.region(fpid, [Ymin(0.82), Zmin(0.69), Zmax(0.732)] + Xin(sx, 0.07, 0.13), HEAD, inset=0.002)
                # Yan sıcak hava kanalı
                body.region(fpid, [Pl(0.28, 0.47, 1, 0.28), Pl(0.43, 0.47, -1, -0.18), Zmin(0.38),
                                   Pl(0.36, 0.56, -0.25, -1)] + Xin(sx, 0.18, 1.0), VOID, inset=0.006, depth=-0.025)
                # Kuyruk yan geçit kanatçıkları
                body.rbox((sx * 0.14, ky(-0.62), 0.90), (0.014, 0.28, 0.055), P1, rot=ry(sx * 16) @ rx(14),
                          bevel=0.004, segs=1)
        elif S["body"] == "s1000rr":
            # Yırtıcı çift LED far, merkez hava yarık, köpekbalığı solungaçları + MotoGP kanatçık
            body.region(fpid, [Ymin(0.84), Zmin(0.72), Zmax(0.775)] + Xmid(0.032), VOID, inset=0.003, depth=-0.032)
            for sx in (-1, 1):
                body.region(fpid, [Ymin(0.80), Pl(0.86, 0.745, 0.35, 1), Pl(0.86, 0.795, 0.35, -1)]
                            + Xin(sx, 0.048, 0.165), LENS, inset=0.003, depth=-0.006)
                body.region(fpid, [Ymin(0.80), Pl(0.86, 0.758, 0.35, 1), Pl(0.86, 0.782, 0.35, -1)]
                            + Xin(sx, 0.06, 0.15), HEAD, inset=0.002)
                # Üç eğik solungaç yarığı
                for j in range(3):
                    y0 = 0.36 - j * 0.045
                    body.region(fpid, [Pl(y0, 0.49, -1, -0.35), Pl(y0 - 0.02, 0.49, 1, 0.35), Zmin(0.39),
                                       Zmax(0.58)] + Xin(sx, 0.19, 1.0), VOID, inset=0.003, depth=-0.022)
                # MotoGP ön yan kanatçık (tek parça karbon bıçak)
                body.rbox((sx * 0.29, ky(0.62), 0.69), (0.14, 0.13, 0.011), CARBON,
                          rot=ry(sx * -12) @ rx(-8), bevel=0.003, segs=1)
                body.rbox((sx * 0.355, ky(0.62), 0.705), (0.010, 0.13, 0.055), CARBON, bevel=0.003, segs=1)
        elif S["body"] == "h2r":
            # Süperşarjlı pist canavarı: burun hava kanalı, far yok (pist kapağı + ince yeşil DRL),
            # üst ayna kanatları + dev yan karbon aero kanatlar + açık yeşil kafes borular
            body.region(fpid, [Ymin(0.83), Zmin(0.70), Zmax(0.785)] + Xmid(0.065), VOID, inset=0.004, depth=-0.04)
            for sx in (-1, 1):
                body.region(fpid, [Ymin(0.80), Pl(0.86, 0.782, 0.35, 1), Pl(0.86, 0.802, 0.35, -1)]
                            + Xin(sx, 0.055, 0.175), DRL, inset=0.002)
                # Büyük yan süperşarj egzoz yarığı
                body.region(fpid, [Pl(0.24, 0.48, 1, 0.25), Pl(0.46, 0.48, -1, -0.2), Zmin(0.38),
                                   Pl(0.35, 0.60, -0.2, -1)] + Xin(sx, 0.18, 1.0), VOID, inset=0.006, depth=-0.03)
                # Alt büyük karbon kanatlar
                body.rbox((sx * 0.31, ky(0.58), 0.66), (0.17, 0.16, 0.012), CARBON,
                          rot=ry(sx * -14) @ rx(-10), bevel=0.004, segs=1)
                body.rbox((sx * 0.39, ky(0.58), 0.685), (0.012, 0.16, 0.075), CARBON, bevel=0.003, segs=1)
                # Üst ayna yerine büyük karbon aero kanat
                body.rbox((sx * 0.26, ky(0.64), 0.90), (0.20, 0.11, 0.012), CARBON,
                          rot=ry(sx * 18) @ rx(-6), bevel=0.004, segs=1)
                # Görünür yeşil trellis (kafes) yan boruları
                body.sweep([(sx * 0.15, ky(0.34), 0.72), (sx * 0.21, ky(0.18), 0.64), (sx * 0.18, ky(-0.02), 0.56)],
                           0.015, FRAME, seg=10)
                body.sweep([(sx * 0.15, ky(0.34), 0.72), (sx * 0.18, ky(0.12), 0.52)], 0.012, FRAME, seg=8)
        # Panel çizgileri: üst/yan kaporta ayrımı ve karın
        body.groove(fpid, (0, ky(0.42), 0.62), (0, 1, 0.55), DARK)
        body.groove(fpid, (0, 0, 0.255), (0, 0.15, 1), DARK)
        # Ön cam
        scr = []
        for (y, zb, zt, w, cv) in S["screen"]:
            scr.append((ky(y), zb, zt, w, cv))
        scr = lib.catmull(scr, 3)
        rings = []
        for (y, zb, zt, w, cv) in scr:
            r = []
            nn = 16
            for i in range(nn + 1):
                x = -w + 2 * w * i / nn
                r.append((x, y + 0.004, zt - cv * x * x * 2 - (zt - zb) * 0.0))
            for i in range(nn, -1, -1):
                x = -w + 2 * w * i / nn
                r.append((x, y - 0.004, zt - cv * x * x * 2 - 0.004))
            rings.append(r)
        # alt kenarı kaportaya göm: ilk istasyon zaten alçakta
        body.loft(rings, SMOKE)
        # Ön cam çerçevesi ve gösterge
        body.rbox((0, ky(S["screen"][-1][0]) - 0.07, S["screen"][-1][1] - 0.01), (0.16, 0.03, 0.10), DARK,
                  rot=rx(-55), bevel=0.01)
        body.rbox((0, ky(S["screen"][-1][0]) - 0.085, S["screen"][-1][1] - 0.005), (0.13, 0.004, 0.075), TFT,
                  rot=rx(-55), bevel=0.0, segs=1)
        # Aynalar (kaporta üstünde; pist H2R'de üst aero kanat olduğu için ayna yok)
        if S["body"] != "h2r":
            for sx in (-1, 1):
                fy = ky(S["fair"][5][0]) + 0.01
                fz = S["fair"][5][1] - 0.08
                ms = V((sx * (S["fair"][5][4] - 0.06), fy, fz))
                body.sweep_sec([ms, ms + V((sx * 0.06, -0.02, 0.05))], rrect(0.016, 0.03, 0.006, 1), DARK, up=(0, 1, 0))
                mc = ms + V((sx * 0.12, -0.035, 0.07))
                body.rbox(mc, (0.13, 0.05, 0.065), P1 if bid != "zx4rr" else P3, bevel=0.022, segs=3)
                body.rbox(mc + V((0, -0.024, 0)), (0.115, 0.006, 0.052), CHROME, bevel=0.012, segs=2)
                body.rbox(mc + V((sx * 0.02, 0.022, -0.015)), (0.07, 0.01, 0.008), AMBER, bevel=0.003, segs=1)
    else:
        # MT: çıplak; far ünitesi, depo kulakları, motor altı spoyler
        head_c = V((0, ky(0.66), 0.88))
        hv = body.loft([ring2(head_c.y + 0.05, head_c.z + 0.03, head_c.z - 0.06, head_c.z - 0.01, .05, .04, 2.4, 2.4),
                        ring2(head_c.y + 0.0, head_c.z + 0.08, head_c.z - 0.10, head_c.z - 0.01, .13, .09, 3, 2.6),
                        ring2(head_c.y - 0.10, head_c.z + 0.07, head_c.z - 0.08, head_c.z - 0.01, .12, .08, 3, 2.6),
                        ring2(head_c.y - 0.13, head_c.z + 0.04, head_c.z - 0.05, head_c.z - 0.01, .05, .04, 2.4, 2.4)],
                       MATTE)
        hpid = body.tag(hv)
        body.region(hpid, [((0, head_c.y + 0.02, 0), (0, 1, 0)), ((0.05, 0, 0), (-1, 0, 0)),
                           ((-0.05, 0, 0), (1, 0, 0)), ((0, 0, head_c.z - 0.07), (0, 0, 1)),
                           ((0, 0, head_c.z - 0.01), (0, 0, -1))], LENS, inset=0.004, depth=-0.01)
        body.region(hpid, [((0, head_c.y + 0.02, 0), (0, 1, 0)), ((0.03, 0, 0), (-1, 0, 0)),
                           ((-0.03, 0, 0), (1, 0, 0)), ((0, 0, head_c.z - 0.058), (0, 0, 1)),
                           ((0, 0, head_c.z - 0.022), (0, 0, -1))], HEAD, inset=0.003)
        for sx in (-1, 1):
            body.region(hpid, side([((0, head_c.y - 0.01, 0), (0, 1, 0)), ((0, 0, head_c.z + 0.02), (0, 0, 1)),
                                    ((0, 0, head_c.z + 0.045), (0, -0.2, -1)), ((sx * 0.05, 0, 0), (sx, 0, 0)),
                                    ((sx * 0.11, 0, 0), (-sx, 0, 0))], sx), DRL, inset=0.002, depth=-0.003)
            # Depo kulakları (hava kanalı panelleri)
            ear = [((sx * 0.20, ky(0.44), 0.78), 0.006), ((sx * 0.235, ky(0.36), 0.73), 0.02),
                   ((sx * 0.235, ky(0.22), 0.66), 0.022), ((sx * 0.215, ky(0.10), 0.62), 0.01)]
            pts = [p for p, _ in ear]
            body.sweep_sec(lib.smooth_path(pts, 4), rrect(0.03, 0.20, 0.012, 2), P1,
                           scl=lambda t: (1.0, 0.5 + 0.6 * math.sin(math.pi * min(t * 1.2, 1))), up=(sx * 0.3, 0, 1))
            body.sweep_sec(lib.smooth_path([(sx * 0.19, ky(0.30), 0.56), (sx * 0.20, ky(0.18), 0.52)], 3),
                           rrect(0.025, 0.12, 0.01, 2), P2, up=(0, 0, 1))
        body.rbox(head_c + V((0, -0.17, 0.10)), (0.13, 0.03, 0.08), DARK, rot=rx(-30), bevel=0.01)
        body.rbox(head_c + V((0, -0.185, 0.105)), (0.11, 0.004, 0.06), TFT, rot=rx(-30), bevel=0.0, segs=1)
        # Motor altı küçük spoyler
        body.rbox((0, eb.y + 0.02, 0.17), (0.26, 0.32, 0.05), MATTE, rot=rx(-6), bevel=0.02, segs=2)
        if S["body"] == "mt07":
            # MT-07'ye özgü ön yan hava kanalları + cyan vurgu şeritleri + merkezi projektör halkası
            body.cyl(head_c + V((0, 0.022, -0.036)), head_c + V((0, 0.044, -0.036)), 0.028, m=HEAD, seg=18)
            for sx in (-1, 1):
                # Geniş yan hava kepçeleri (depo önünden radyatör yanına)
                body.rbox((sx * 0.225, ky(0.37), 0.76), (0.048, 0.22, 0.13), P3, rot=ry(sx * -10) @ rx(14),
                          bevel=0.016, segs=2)
                body.rbox((sx * 0.246, ky(0.36), 0.755), (0.012, 0.19, 0.028), P2, rot=ry(sx * -10) @ rx(14),
                          bevel=0.004, segs=1)
                # Radyatör yan koruma kapağı
                body.rbox((sx * 0.185, ky(0.38), 0.52), (0.032, 0.08, 0.24), P3, rot=rx(-12), bevel=0.01, segs=2)
                # İnce yan V-şekilli DRL şeritleri (maskeye gömülü)
                body.rbox((sx * 0.082, head_c.y + 0.012, head_c.z + 0.008), (0.014, 0.032, 0.062), DRL,
                          rot=ry(sx * -22) @ rx(12), bevel=0.004, segs=1)

    # Depo
    tpid = loft(S["tank"], tank_m)
    body.groove(tpid, (0, 0, S["tank"][2][2] + 0.035), (0, 0.0, 1), DARK, width=0.003, depth=0.002)
    t2 = S["tank"][2]
    body.lathe([(0.0, 0.045), (0.006, 0.045), (0.008, 0.0)], (0, ky(t2[0]) + 0.02, t2[1] - 0.004), ALU_B,
               seg=24, axis="Z")  # yakıt kapağı
    for sx in (-1, 1):  # diz girintisi (mat koruma pedi)
        body.region(tpid, [Ymax(0.02), Ymin(-0.13), Zmin(0.74), Zmax(0.86)] + Xin(sx, 0.11, 1.0), MATTE,
                    inset=0.006, depth=-0.004)

    # Arka (kuyruk)
    lpid = loft(S["tail"], P1 if bid != "zx4rr" else P3)
    livery(lpid, S["tail_livery"])
    for sx in (-1, 1):
        zt = S["tail"][2][3]
        body.region(lpid, [Ymax(-0.42), Ymin(-0.62), Pl(-0.5, zt - 0.025, 0.33, 1), Pl(-0.5, zt + 0.005, -0.33, -1)]
                    + Xin(sx, 0.06, 1.0), VOID, inset=0.003, depth=-0.012)
    tail_tip = S["tail"][-1]
    tip = V((0, ky(tail_tip[0]), tail_tip[3]))
    # Stop lambası: kuyruk ucunun altında, arkaya bakan yüzde
    body.region(lpid, [((0, tip.y + 0.06, 0), (0, -1, 0)), ((0, 0, tip.z - 0.015), (0, 0, -1)),
                       ((0, 0, tip.z - 0.05), (0, 0, 1))], TAIL, inset=0.003, depth=-0.004)
    tail_p = tip + V((0, 0.05, -0.03))
    # Sele: arkanın üstünde ince, dikişli pad
    seat_st = []
    for s in S["tail"][:3]:
        y, top, bot, zs, wt, wb, nt, nb = s
        seat_st.append((y, top + 0.035, top - 0.02, top + 0.008, wt * 0.86, wt * 0.82, 3.2, 3.0))
    spid = loft(seat_st, SEATM, sub=4)
    body.groove(spid, (0, ky(-0.16), 0), (0, 1, 0), DARK, width=0.003, depth=0.003)
    # Plaka askısı
    hang = [tip + V((0, 0.20, -0.07)), tip + V((0, 0.12, -0.20)), tip + V((0, 0.10, -0.30))]
    body.sweep_sec(lib.smooth_path(hang, 3), rrect(0.012, 0.07, 0.004, 1), MATTE, up=(1, 0, 0))
    body.rbox(hang[-1] + V((0, -0.01, -0.05)), (0.17, 0.008, 0.11), MATTE, rot=rx(-15), bevel=0.004)
    for sx in (-1, 1):  # arka sinyaller
        sp_ = hang[1] + V((sx * 0.05, 0, 0))
        body.cyl(sp_, sp_ + V((sx * 0.08, -0.01, 0)), 0.007, m=MATTE, seg=8)
        body.rbox(sp_ + V((sx * 0.09, -0.012, 0)), (0.025, 0.02, 0.015), AMBER, bevel=0.005)

    # Ayak basamakları ve kollar
    PEG = {}
    hip = V((0, SP.y - (0.12 if sport else 0.16), 0.875 if sport else 0.84))
    for sx, s in ((-1, "L"), (1, "R")):
        P = V((sx * 0.17, SP.y + (0.0 if sport else 0.06) - 0.06, 0.40 if sport else 0.36))
        body.rbox(P + V((-sx * 0.04, 0.05, 0.06)), (0.012, 0.16, 0.10), ALU_B, rot=rx(25), bevel=0.006)
        body.cyl(P - V((sx * 0.04, 0, 0)), P + V((sx * 0.06, 0, 0)), 0.011, m=ALU_B, seg=10)
        for kk in range(4):
            px = P + V((sx * (0.0 + kk * 0.015), 0, 0))
            body.cyl(px - V((sx * 0.003, 0, 0)), px + V((sx * 0.003, 0, 0)), 0.0135, m=CAST, seg=8)
        lev = [P + V((sx * 0.005, 0.02, 0.0)), P + V((sx * 0.02, 0.17, -0.04)), P + V((sx * 0.025, 0.21, -0.03))]
        body.sweep_sec(lev, rrect(0.008, 0.014, 0.003, 1), ALU_B, up=(0, 0, 1))
        empty(f"Peg_{s}", P, parent=root, size=0.04)
        PEG[s] = (P + V((sx * 0.03, -0.10, 0.07)), P + V((sx * 0.02, 0.08, 0.01)))

    if bid == "gs1200":
        # Boxer silindirler iki yana taşar; üstünde koruma barı
        for sx in (-1, 1):
            c0 = V((sx * 0.12, eb.y + 0.12, 0.36))
            c1 = V((sx * 0.33, eb.y + 0.15, 0.39))
            body.cyl(c0, c1, 0.068, m=CAST, seg=18)
            for kk in range(6):  # soğutma kanatları
                q = c0 + (c1 - c0) * (0.15 + kk * 0.12)
                body.cyl(q - (c1 - c0).normalized() * 0.006, q + (c1 - c0).normalized() * 0.006, 0.08, m=CAST, seg=18)
            body.rbox(c1 + V((sx * 0.03, 0, 0.01)), (0.08, 0.17, 0.15), ALU_B, bevel=0.025, segs=2)  # kapak
            bar = [V((sx * 0.15, eb.y + 0.34, 0.66)), V((sx * 0.40, eb.y + 0.26, 0.52)), V((sx * 0.43, eb.y + 0.12, 0.38)),
                   V((sx * 0.40, eb.y - 0.02, 0.27)), V((sx * 0.17, eb.y - 0.06, 0.20))]
            body.sweep(lib.smooth_path(bar, 4), 0.014, CAST, seg=10)
            # alüminyum yan çantalar
            pc = V((sx * 0.31, ky(-0.56), 0.64))
            body.rbox(pc, (0.15, 0.46, 0.38), ALU_B, bevel=0.02, segs=2)
            body.rbox(pc + V((0, 0, 0.2)), (0.16, 0.47, 0.03), CAST, bevel=0.01)
            body.rbox(pc + V((-sx * 0.1, 0, 0.0)), (0.05, 0.34, 0.26), CAST, bevel=0.01)  # askı
        body.rbox((0, ky(-0.86), 1.0), (0.4, 0.36, 0.28), ALU_B, bevel=0.025, segs=2)  # arka çanta
        body.rbox((0, ky(-0.86), 1.15), (0.41, 0.37, 0.03), CAST, bevel=0.01)
        # gaga (yüksek ön çamurluk) ve uzun cam
        body.rbox((0, ky(0.80), 0.74), (0.13, 0.36, 0.05), P1, rot=rx(-18), bevel=0.02, segs=2)
        body.rbox((0, ky(0.80), 0.755), (0.06, 0.34, 0.03), P2, rot=rx(-18), bevel=0.01, segs=1)
        body.rbox((0, ky(0.60), 1.08), (0.36, 0.008, 0.36), SMOKE, rot=rx(-28), bevel=0.04, segs=2)
        body.rbox((0, ky(0.635), 0.93), (0.30, 0.06, 0.08), DARK, rot=rx(-28), bevel=0.02)
        # depo yanlarında mavi-kırmızı şerit
        for sx in (-1, 1):
            body.rbox((sx * 0.245, ky(0.25), 0.80), (0.012, 0.32, 0.04), P2, rot=rx(-8), bevel=0.004, segs=1)
            body.rbox((sx * 0.245, ky(0.25), 0.755), (0.012, 0.30, 0.025), P3, rot=rx(-8), bevel=0.004, segs=1)

    body_ob = body.build("Body", pivot=Matrix.Identity(4), parent=root)
    empty("Taillight", tail_p, parent=body_ob, size=0.05)
    empty("Headlight", head_c + V((0, 0.05, 0)), rot=look((0, 1, -0.08)), parent=body_ob, size=0.05)
    for i, (p, d) in enumerate((ex_tips * 2)[:2]):
        empty(f"Exhaust_{i + 1}", p, rot=look(V(d)), parent=body_ob, size=0.05)

    # ============ Direksiyon ============
    st = Builder()
    R_ = Matrix.Rotation(RAKE, 4, "X")
    for sx in (-1, 1):
        x = V((sx * 0.105, 0, 0))
        parts.usd_fork(st, HT + UP * 0.03 + x, None, FA + x, FORK, FORK_IN, CAST, ALU_B,
                       slide=0.52 if sport else 0.5)
        # Radyal kaliper: diskin arka-üst kenarı
        cpos = FA + V((sx * 0.074, -0.142 * 0.66, 0.142 * 0.75))
        parts.caliper(st, cpos, rx(48), CALIPER, CAST)
    # Üst ve alt maşa
    st.rbox(HT - UP * 0.005, (0.27, 0.10, 0.022), ALU_B, rot=R_, bevel=0.008)
    st.rbox(HB - UP * 0.035, (0.27, 0.085, 0.05), ALU_B, rot=R_, bevel=0.012)
    st.lathe([(0.0, 0.02), (0.012, 0.02), (0.016, 0.0)], HT + UP * 0.006, ALU_B, seg=6, axis="Z", rot=R_)
    st.cyl(FA + V((-0.13, 0, 0)), FA + V((0.13, 0, 0)), 0.012, m=CHROME, seg=10)
    # Ön çamurluk: lastiği saran kavisli kabuk
    fs = []
    for a in range(48, 128, 5):
        ar = math.radians(a)
        r = rF + 0.024
        c = V((0, FA.y + r * math.cos(ar), FA.z + r * math.sin(ar)))
        fs.append(c)
    fen_sec = [(-0.068, -0.03), (-0.072, 0.0), (-0.05, 0.016), (0.0, 0.022), (0.05, 0.016), (0.072, 0.0),
               (0.068, -0.03), (0.06, -0.03), (0.062, -0.002), (0.0, 0.016), (-0.062, -0.002), (-0.06, -0.03)]
    st.sweep_sec(fs, [(y, x) for x, y in fen_sec], P1 if not naked else MATTE,
                 scl=lambda t: (1.0, 1.0), up=(1, 0, 0))
    GRIP = {}
    if naked:
        g_y, g_z = HT.y - 0.16, HT.z + 0.13
        right = [(0.0, HT.y - 0.02, HT.z + 0.06), (0.12, HT.y - 0.04, HT.z + 0.08), (0.26, g_y + 0.04, g_z),
                 (0.30, g_y + 0.01, g_z)]
        left = [(-x, y, z) for x, y, z in reversed(right[1:])]
        st.sweep(lib.smooth_path(left + right, 4), 0.012, CAST, seg=12)
        for sx in (-1, 1):
            st.cyl((sx * 0.04, HT.y, HT.z + 0.02), (sx * 0.04, HT.y - 0.02, HT.z + 0.07), 0.016, m=ALU_B, seg=10)
            g0, g1 = V((sx * 0.30, g_y + 0.01, g_z)), V((sx * 0.40, g_y - 0.02, g_z - 0.005))
            st.cyl(g0, g1, 0.018, m=RUBBER, seg=14)
            st.cyl(g1, g1 + (g1 - g0).normalized() * 0.02, 0.016, m=ALU_B, seg=12)
            GRIP["R" if sx > 0 else "L"] = (g0 + g1) / 2
            st.rbox(g0 + V((-sx * 0.02, 0, 0)), (0.04, 0.05, 0.04), CAST, bevel=0.01)  # anahtar grubu
            st.sweep_sec([g0 + V((0, 0.02, 0)), g0 + V((sx * 0.08, 0.06, -0.005)), g0 + V((sx * 0.16, 0.035, -0.01))],
                         rrect(0.006, 0.012, 0.003, 1), ALU_B, up=(0, 0, 1))
            ms = V((sx * 0.27, g_y + 0.02, g_z + 0.01))
            st.sweep([ms, ms + V((sx * 0.04, -0.02, 0.14))], 0.006, CAST)
            st.rbox(ms + V((sx * 0.06, -0.02, 0.16)), (0.11, 0.03, 0.06), CAST, bevel=0.015, segs=2)
            st.rbox(ms + V((sx * 0.06, -0.036, 0.16)), (0.095, 0.004, 0.048), CHROME, bevel=0.01, segs=2)
    else:
        for sx in (-1, 1):
            c0 = HT - UP * 0.035 + V((sx * 0.105, 0, 0))
            g0 = V((sx * 0.20, HT.y - 0.07, HT.z - 0.045))
            g1 = V((sx * 0.31, HT.y - 0.12, HT.z - 0.06))
            st.cyl(c0 - V((sx * 0.03, 0, 0)), c0 + V((sx * 0.03, 0, 0)), 0.034, m=ALU_B, seg=14)  # klips kelepçe
            st.cyl(c0, g0, 0.0115, m=ALU_B, seg=12)
            st.cyl(g0, g1, 0.018, m=RUBBER, seg=14)
            st.cyl(g1, g1 + (g1 - g0).normalized() * 0.022, 0.017, m=ALU_B, seg=12)  # gidon ağırlığı
            st.rbox(g0 + (g1 - g0).normalized() * -0.01, (0.04, 0.05, 0.04), CAST, bevel=0.01)  # anahtar grubu
            GRIP["R" if sx > 0 else "L"] = (g0 + g1) / 2
            st.sweep_sec([g0 + V((0, 0.03, 0.0)), g0 + V((sx * 0.08, 0.07, -0.01)), g0 + V((sx * 0.16, 0.04, -0.02))],
                         rrect(0.006, 0.012, 0.003, 1), ALU_B, up=(0, 0, 1))  # fren/debriyaj kolu
        # Fren hidrolik deposu (sağ)
        rp = V((0.17, HT.y - 0.03, HT.z + 0.02))
        st.cyl(rp, rp + V((0, 0, 0.05)), 0.018, m=SMOKE, seg=12)
        st.cyl(rp + V((0, 0, 0.05)), rp + V((0, 0, 0.058)), 0.02, m=CAST, seg=12)
    steer = st.build("Steer", pivot=STEER_M, parent=root)
    for s_, g in GRIP.items():
        empty(f"Grip_{s_}", g, parent=steer, size=0.04)

    wheel("Wheel_Front", FA, rF, 0.12, 0.09, True, steer)
    wheel("Wheel_Rear", RA, rR, 0.18 if bid != "mt25" else 0.14, 0.14 if bid != "mt25" else 0.11, False, root)

    # ============ Sürücü ============
    seat_y = hip.y
    empty("Seat", (0, seat_y, hip.z), parent=root, size=0.05)
    top, bottom, helmet = (lin(c) for c in S["rider"])
    build_rider(root, {
        "grip": GRIP, "steer_pivot": HB, "steer_axis": UP, "hip": hip,
        "lean": None, "reach": 0.78 if sport else 0.9, "peg": PEG,
        "foot_down": ((-0.38, hip.y + 0.15, 0.12), (-0.39, hip.y + 0.33, 0.07)),
        "knee_pole": (0.35, 0.6, 0.3), "style": "sport" if sport else "naked",
        "mats": rider_mats(bid, top, bottom, helmet, accent=acc), "steer_max": 24.0 if sport else 30.0,
    })

    root["pmg"] = 1
    root["bike_id"] = bid
    root["title"] = S["title"]
    root["wheelbase"] = float((FA - RA).length)
    root["wheel_radius_front"] = rF
    root["wheel_radius_rear"] = rR
    root["rake_deg"] = float(S["rake"])
    root["steer_max_deg"] = 24.0 if sport else 30.0

    out = os.path.join(lib.ASSETS, f"{bid}.glb")
    lib.export_glb(root, out, animations=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.ROOT, "blender", f"{bid}.blend"))
    tris = sum(len(p.vertices) - 2 for o in lib.descendants(root) if o.type == "MESH" for p in o.data.polygons)
    print("UCGEN", bid, tris)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for bid in argv or list(BIKES):
        build(bid)
