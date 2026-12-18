"""Urfa Çiğköfte -> assets/cigkofte.glb

Dürüm çiğköfteci: isot kırmızısı cephe, ışıklı "URFA ÇİĞKÖFTE" tabelası,
Urfa taşı (krem-hardal) dama zemin ve kuşak. Tezgâhta dev bakır tepside
yoğrulmuş çiğköfte tepesi, marul ve maydanoz kasaları, limon, nar ekşisi
şişeleri, isot kâseleri, lavaş yığını; arkada şalgam dolabı, duvarda
Balıklıgöl tablosu ve ışıklı menü. Tezgâhın arkasında Urfalı Abi: kocaman
pala bıyık, siyah yelek, omzunda kırmızı-beyaz puşi, iki eliyle yoğuruyor.
Yerleşim blender/shop_kit.py'deki ortak dükkân planıdır.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lib  # noqa: E402
from lib import empty, mat  # noqa: E402

lib.reset()
import shop_kit as K  # noqa: E402
from shop_kit import Theme, T  # noqa: E402

th = Theme("UC", main=(0.55, 0.07, 0.03), dark=(0.16, 0.05, 0.02), glow=(1.0, 0.45, 0.1),
           accent=(1.0, 0.8, 0.25), tile_a=(0.72, 0.52, 0.28), tile_b=(0.95, 0.9, 0.78))
KOFTE = mat("UC_Kofte", (0.42, 0.08, 0.04), rough=0.85)
COPPER = mat("UC_Copper", (0.85, 0.42, 0.22), metal=0.9, rough=0.25)
LETTUCE = mat("UC_Lettuce", (0.35, 0.72, 0.18), rough=0.6)
PARSLEY = mat("UC_Parsley", (0.1, 0.45, 0.08), rough=0.7)
LEMON = mat("UC_Lemon", (1.0, 0.85, 0.1), rough=0.4)
NAR = mat("UC_Nar_Eksisi", (0.25, 0.02, 0.03), rough=0.1, alpha=0.85)
ISOT = mat("UC_Isot", (0.35, 0.04, 0.02), rough=0.9)
LAVAS = mat("UC_Lavas", (0.93, 0.82, 0.6), rough=0.8)
SALGAM = mat("UC_Salgam", (0.45, 0.02, 0.15), rough=0.1, alpha=0.8)
WATER = mat("UC_Water", (0.6, 0.8, 0.95), rough=0.1)
CRATE = mat("UC_Crate", (0.55, 0.38, 0.2), rough=0.8)
LAKE = mat("UC_Lake", (0.1, 0.45, 0.55), rough=0.3)
STONE = mat("UC_Stone", (0.82, 0.68, 0.45), rough=0.8)
SKIN = mat("UC_Skin", (0.62, 0.4, 0.27), rough=0.6)
HAIR = mat("UC_Hair", (0.03, 0.025, 0.02), rough=0.7)
SHIRT = mat("UC_Shirt", (0.92, 0.92, 0.9), rough=0.7)
VEST = mat("UC_Vest", (0.04, 0.04, 0.05), rough=0.6)
PANTS = mat("UC_Pants", (0.12, 0.1, 0.08), rough=0.8)
PUSI_R = mat("UC_Pusi_Red", (0.75, 0.03, 0.04), rough=0.8)
PUSI_W = mat("UC_Pusi_White", (0.95, 0.95, 0.93), rough=0.8)

root = empty("Cigkofte_Root")
root["width"], root["depth"] = K.W, K.D
shop, props = K.shell(root, th, "URFA ÇİĞKÖFTE", "DÜRÜM • BOL İSOT • NAR EKŞİLİ", "ACILI DÜRÜM", "ETSİZ • ŞALGAMLA İYİ GİDER")
K.blade_sign(shop, props, th, "ÇİĞKÖFTE", "URFA")


def durum(b, x, y, z, a=0.0):
    """Sarılmış dürüm: lavaş silindiri, ucunda marul ve köfte."""
    import mathutils
    R = mathutils.Matrix.Translation((x, y, z)) @ mathutils.Matrix.Rotation(a, 4, "Z")
    p0, p1 = R @ lib.V((-0.11, 0, 0.03)), R @ lib.V((0.11, 0, 0.03))
    b.cyl(p0, p1, 0.03, m=LAVAS, seg=10)
    b.sphere(R @ lib.V((0.115, 0, 0.032)), 0.024, KOFTE, seg=8, rings=5)
    b.sphere(R @ lib.V((0.12, 0, 0.045)), 0.016, LETTUCE, seg=6, rings=4)


# ---------- Tezgâh ----------
K.counter_body(shop, th, th.MAIN)
CZ = 1.1
# dev bakır tepsi ve yoğrulmuş çiğköfte tepesi
props.cyl((-3.6, -4.85, CZ), (-3.6, -4.85, CZ + 0.05), 0.55, m=COPPER, seg=28)
props.sphere((-3.6, -4.85, CZ + 0.05), 0.44, KOFTE, sc=(1, 1, 0.42), seg=20, rings=10)
for k in range(14):  # tepside sıra sıra sıkılmış köfteler
    a = k * 2 * math.pi / 14
    props.sphere((-3.6 + 0.48 * math.cos(a), -4.85 + 0.48 * math.sin(a), CZ + 0.07), 0.035, KOFTE, sc=(1.6, 0.8, 0.7), seg=8, rings=5)
# marul ve maydanoz kasaları
for k, m in enumerate((LETTUCE, PARSLEY)):
    cx = -2.4 + k * 0.6
    props.box((cx, -4.8, CZ + 0.08), (0.5, 0.4, 0.16), CRATE)
    for i in range(12):
        props.sphere((cx - 0.18 + (i % 4) * 0.12, -4.92 + (i // 4) * 0.12, CZ + 0.17), 0.06, m, sc=(1, 1, 0.6), seg=8, rings=5)
# limon sepeti
props.cyl((-1.0, -4.8, CZ), (-1.0, -4.8, CZ + 0.1), 0.18, 0.2, m=CRATE, seg=14)
for i in range(7):
    a = i * 0.9
    props.sphere((-1.0 + 0.09 * math.cos(a), -4.8 + 0.09 * math.sin(a), CZ + 0.14 + (i == 6) * 0.04), 0.045, LEMON, sc=(1.3, 1, 1), seg=8, rings=6)
# nar ekşisi şişeleri, isot kâseleri
for k in range(3):
    x = -5.3 + k * 0.14
    props.cyl((x, -4.65, CZ), (x, -4.65, CZ + 0.2), 0.035, m=NAR, seg=8)
    props.cyl((x, -4.65, CZ + 0.2), (x, -4.65, CZ + 0.28), 0.035, 0.012, m=NAR, seg=8)
for k in range(2):
    x = -4.9 + k * 0.22
    props.cyl((x, -4.7, CZ), (x, -4.7, CZ + 0.07), 0.06, 0.09, m=th.PLASTIC, seg=12, caps=False)
    props.sphere((x, -4.7, CZ + 0.05), 0.08, ISOT, sc=(1, 1, 0.35), seg=10, rings=5)
# lavaş yığını ve hazır dürümler
for k in range(12):
    props.cyl((-1.6, -4.95, CZ + k * 0.006), (-1.6, -4.95, CZ + k * 0.006 + 0.004), 0.24, m=LAVAS, seg=18)
for k in range(5):
    durum(props, -0.75, -4.6 + 0.0 - k * 0.0, CZ + 0.02 + k * 0.05, a=0.2 * k)
# arka duvarda şalgam dolabı (Usta'nın solunda, sırtı duvarda)
SX, SY = -5.0, K.yb + 0.45
props.box((SX, SY, 1.0), (1.1, 0.5, 2.0), th.STEEL)
props.box((SX, SY + 0.26, 1.05), (0.95, 0.02, 1.7), th.GLASS)
props.box((SX, SY + 0.26, 1.95), (0.95, 0.03, 0.1), th.GLOW)
for lv in range(4):
    props.box((SX, SY + 0.05, 0.3 + lv * 0.42 - 0.02), (0.95, 0.36, 0.02), th.STEEL_D)
    for k in range(5):
        props.cyl((SX - 0.36 + k * 0.18, SY + 0.08, 0.3 + lv * 0.42), (SX - 0.36 + k * 0.18, SY + 0.08, 0.56 + lv * 0.42), 0.045,
                  m=SALGAM if (k + lv) % 3 else WATER, seg=8)
K.text_mesh(props, "ŞALGAM", 0.16, T(SX, SY + 0.28, 2.15), th.ACCENT, 0.01)

# ---------- Duvar: Balıklıgöl tablosu ----------
PX, PZ = -2.0, 2.9
shop.box((PX, K.yb + 0.24, PZ), (2.2, 0.06, 1.3), th.WOOD)
shop.box((PX, K.yb + 0.28, PZ - 0.25), (2.0, 0.02, 0.6), LAKE)
shop.box((PX, K.yb + 0.28, PZ + 0.25), (2.0, 0.02, 0.6), mat("UC_Sky", (0.55, 0.75, 0.95), emit=(0.55, 0.75, 0.95), strength=0.3))
for k in range(5):  # kemerli taş medrese silueti
    shop.box((PX - 0.8 + k * 0.4, K.yb + 0.29, PZ + 0.12), (0.3, 0.02, 0.45), STONE)
shop.box((PX + 0.75, K.yb + 0.29, PZ + 0.4), (0.12, 0.02, 0.6), STONE)  # minare
K.text_mesh(props, "BALIKLIGÖL", 0.13, T(PX, K.yb + 0.3, PZ - 0.5), th.WHITE_E, 0.005)

# ---------- Menü, dolap, masalar, A-pano ----------
K.menu_board(shop, props, th, [("DÜRÜM", "60 ₺"), ("ACILI DÜRÜM", "65 ₺"), ("PORSİYON", "120 ₺"), ("ŞALGAM", "25 ₺")])
K.fridge(shop, props, th, [SALGAM, WATER, SALGAM, LEMON], "ŞALGAM")


def on_table(b, x, y, z):
    durum(b, x + 0.15, y + 0.1, z, 0.4)
    durum(b, x + 0.2, y - 0.12, z, -0.3)
    b.cyl((x - 0.1, y - 0.15, z), (x - 0.1, y - 0.15, z + 0.14), 0.035, m=SALGAM, seg=8)
    b.sphere((x + 0.28, y + 0.25, z + 0.03), 0.035, LEMON, sc=(1.3, 1, 1), seg=8, rings=5)


K.tables(props, th, th.DARK, on_table)
K.a_board(props, th, "DÜRÜM 60 ₺", "ŞALGAM 25 ₺")
# çatıda dev dürüm maketi
import mathutils  # noqa: E402
R = mathutils.Matrix.Translation((-4.4, 0.0, K.H + 0.9)) @ mathutils.Matrix.Rotation(0.35, 4, "Y")
props.cyl(R @ lib.V((-1.2, 0, 0)), R @ lib.V((1.0, 0, 0)), 0.42, m=LAVAS, seg=20)
props.sphere(R @ lib.V((1.05, 0, 0)), 0.36, KOFTE, sc=(0.5, 1, 1), seg=14, rings=8)
props.sphere(R @ lib.V((1.15, 0, 0.18)), 0.2, LETTUCE, sc=(0.6, 1.2, 0.6), seg=10, rings=6)
K.finish(root, shop, props, "Cigkofte")

K.vendor(root, th, skin=SKIN, hair=HAIR, shirt=SHIRT, apron=None, pants=PANTS, mustache=1.7,
         vest=VEST, scarf=(PUSI_R, PUSI_W), tool="none")

lib.export_glb(root, os.path.join(lib.ASSETS, "cigkofte.glb"), draco=True)
print("CIGKOFTE", sum(len(o.data.polygons) for o in lib.descendants(root) if o.type == "MESH"), "yüz")
if "--preview" in sys.argv:
    K.preview(root, os.path.join(lib.ROOT, "renders", "cigkofte"), sys.argv[sys.argv.index("--preview") + 1])
