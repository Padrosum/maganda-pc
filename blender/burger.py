"""Kırmızı Hamburger -> assets/burger.glb

Kırmızı-beyaz hamburgerci: ışıklı "KIRMIZI HAMBURGER" tabelası, kırmızı
tente; içeride kırmızı-krem dama zemin, tezgâhta ızgara (köfteler, ekmekler,
kızaran soğan), fritöz ve patates sepetleri, cam vitrinde hazır burgerler,
sos şişeleri, kola dolabı, ışıklı menü panosu, masalarda ketçap-hardal.
Tezgâhta kırmızı kasketli, ince bıyıklı Burger Ustası elinde spatula.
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

th = Theme("KH", main=(0.75, 0.04, 0.04), dark=(0.22, 0.02, 0.02), glow=(1.0, 0.15, 0.1),
           accent=(1.0, 0.75, 0.1), tile_a=(0.7, 0.05, 0.05), tile_b=(0.95, 0.92, 0.85))
BUN = mat("KH_Bun", (0.85, 0.5, 0.18), rough=0.55, coat=0.3)
SESAME = mat("KH_Sesame", (0.98, 0.93, 0.78), rough=0.6)
PATTY = mat("KH_Patty", (0.22, 0.1, 0.05), rough=0.8)
CHEESE = mat("KH_Cheese", (1.0, 0.72, 0.1), rough=0.4)
LETTUCE = mat("KH_Lettuce", (0.3, 0.7, 0.15), rough=0.6)
TOMATO = mat("KH_Tomato", (0.85, 0.1, 0.06), rough=0.35)
FRIES = mat("KH_Fries", (1.0, 0.8, 0.3), rough=0.6)
OIL = mat("KH_Oil", (0.8, 0.6, 0.15), rough=0.05, emit=(0.6, 0.4, 0.05), strength=0.3)
HEAT = mat("KH_Grill_Heat", (1.0, 0.35, 0.05), emit=(1.0, 0.3, 0.04), strength=3.0)
KETCHUP = mat("KH_Ketchup", (0.8, 0.05, 0.03), rough=0.3)
MUSTARD = mat("KH_Mustard", (0.95, 0.75, 0.05), rough=0.3)
COLA = mat("KH_Cola", (0.75, 0.04, 0.04), metal=0.7, rough=0.3)
COLA2 = mat("KH_Can_Orange", (0.95, 0.5, 0.05), metal=0.7, rough=0.3)
WATER = mat("KH_Water", (0.6, 0.8, 0.95), rough=0.1)
SKIN = mat("KH_Skin", (0.78, 0.55, 0.4), rough=0.6)
HAIR = mat("KH_Hair", (0.25, 0.14, 0.06), rough=0.7)
SHIRT = mat("KH_Shirt", (0.95, 0.95, 0.93), rough=0.7)
PANTS = mat("KH_Pants", (0.1, 0.1, 0.12), rough=0.8)

root = empty("Burger_Root")
root["width"], root["depth"] = K.W, K.D
shop, props = K.shell(root, th, "KIRMIZI HAMBURGER", "IZGARA BURGER • PATATES • 7/24", "SICAK BURGER", "IZGARADA • ÇİFT KÖFTE • CHEDDAR")
K.blade_sign(shop, props, th, "BURGER", "7/24")


def burger(b, x, y, z, s=1.0):
    """Susamlı ekmek, marul, domates, cheddar, köfte."""
    b.cyl((x, y, z), (x, y, z + 0.03 * s), 0.07 * s, m=BUN, seg=12)
    b.cyl((x, y, z + 0.03 * s), (x, y, z + 0.055 * s), 0.075 * s, m=PATTY, seg=12)
    b.box((x, y, z + 0.06 * s), (0.13 * s, 0.13 * s, 0.008 * s), CHEESE, rot=None)
    b.cyl((x, y, z + 0.064 * s), (x, y, z + 0.072 * s), 0.065 * s, m=TOMATO, seg=10)
    b.cyl((x, y, z + 0.072 * s), (x, y, z + 0.08 * s), 0.08 * s, m=LETTUCE, seg=10)
    b.sphere((x, y, z + 0.085 * s), 0.072 * s, BUN, sc=(1, 1, 0.6), seg=12, rings=6)
    for k in range(5):
        a = k * 1.3
        b.sphere((x + 0.04 * s * math.cos(a), y + 0.04 * s * math.sin(a), z + 0.125 * s), 0.006 * s, SESAME, seg=4, rings=3)


# ---------- Tezgâh: ızgara, fritöz, vitrin ----------
K.counter_body(shop, th, th.MAIN)
# arka duvarda ızgara bankosu (Usta döner, pişirir)
GX = -4.0
shop.box((GX, K.yb + 0.6, 0.5), (2.2, 0.8, 1.0), th.STEEL_D)
shop.box((GX, K.yb + 0.6, 1.02), (2.0, 0.7, 0.04), th.BLACK)
for k in range(8):  # ızgara çubukları ve altında kızıllık
    shop.box((GX - 0.9 + k * 0.26, K.yb + 0.6, 1.045), (0.03, 0.66, 0.012), th.STEEL)
shop.box((GX, K.yb + 0.6, 0.98), (1.9, 0.6, 0.02), HEAT)
for i in range(4):
    for j in range(2):
        props.cyl((GX - 0.7 + i * 0.45, K.yb + 0.45 + j * 0.3, 1.06), (GX - 0.7 + i * 0.45, K.yb + 0.45 + j * 0.3, 1.09),
                  0.075, m=PATTY, seg=12)
        if (i + j) % 2:
            props.box((GX - 0.7 + i * 0.45, K.yb + 0.45 + j * 0.3, 1.095), (0.12, 0.12, 0.008), CHEESE)
# davlumbaz
shop.cyl((GX, K.yb + 0.75, 3.0), (GX, K.yb + 0.75, 3.45), 1.4, 0.6, m=th.STEEL, seg=4)
shop.cyl((GX, K.yb + 0.75, 3.45), (GX, K.yb + 0.75, K.H), 0.35, m=th.STEEL, seg=8)
# fritöz (ızgaranın sağında) ve sepetler
FX = -2.2
shop.box((FX, K.yb + 0.6, 0.5), (0.9, 0.7, 1.0), th.STEEL)
shop.box((FX, K.yb + 0.6, 1.0), (0.75, 0.55, 0.02), OIL)
for sx in (-0.18, 0.18):
    props.box((FX + sx, K.yb + 0.6, 1.08), (0.28, 0.4, 0.16), th.STEEL_D)
    for k in range(10):
        props.box((FX + sx - 0.1 + (k % 5) * 0.05, K.yb + 0.5 + (k // 5) * 0.15, 1.17), (0.015, 0.015, 0.12), FRIES)
# cam vitrin: hazır burgerler
VX0, VX1 = -5.3, -2.4
shop.box(((VX0 + VX1) / 2, -4.8, 1.12), (VX1 - VX0, 0.6, 0.04), th.STEEL)
shop.box(((VX0 + VX1) / 2, -4.48, 1.42), (VX1 - VX0, 0.02, 0.6), th.GLASS, rot=__import__("mathutils").Matrix.Rotation(-0.25, 4, "X"))
shop.box(((VX0 + VX1) / 2, -4.8, 1.73), (VX1 - VX0, 0.62, 0.02), th.GLASS)
for k in range(6):
    burger(props, VX0 + 0.25 + k * 0.5, -4.85, 1.14, 1.3)
# kasa, sos istasyonu, patates külahları
props.box((-0.75, -4.6, 1.25), (0.35, 0.3, 0.22), th.STEEL_D)
props.box((-0.75, -4.45, 1.38), (0.28, 0.02, 0.16), th.GLOW)
for k, m in enumerate((KETCHUP, MUSTARD, KETCHUP, th.PLASTIC)):
    props.cyl((-1.9 + k * 0.12, -4.7, 1.1), (-1.9 + k * 0.12, -4.7, 1.32), 0.04, m=m, seg=8)
    props.cyl((-1.9 + k * 0.12, -4.7, 1.32), (-1.9 + k * 0.12, -4.7, 1.38), 0.04, 0.01, m=m, seg=8)
for k in range(3):
    props.cyl((-1.3 + k * 0.14, -6.05, 0.88), (-1.3 + k * 0.14, -6.05, 1.06), 0.05, 0.07, m=th.MAIN, seg=10)
    for f in range(5):
        props.box((-1.33 + k * 0.14 + f * 0.015, -6.05, 1.1), (0.012, 0.012, 0.1), FRIES)
K.text_mesh(props, "PATATES", 0.12, T(-1.3, -5.8, 0.6), th.WHITE_E, 0.01)

# ---------- Menü panosu, kola dolabı, masalar, A-pano ----------
K.menu_board(shop, props, th, [("KIRMIZI BURGER", "95 ₺"), ("CHEESEBURGER", "110 ₺"), ("DUBLE MENÜ", "160 ₺"), ("PATATES", "40 ₺")])
K.fridge(shop, props, th, [COLA, COLA2, WATER, COLA], "KOLA")


def on_table(b, x, y, z):
    burger(b, x + 0.18, y + 0.12, z, 1.0)
    b.cyl((x - 0.05, y + 0.1, z), (x - 0.05, y + 0.1, z + 0.16), 0.03, m=KETCHUP, seg=8)
    b.cyl((x + 0.02, y + 0.1, z), (x + 0.02, y + 0.1, z + 0.16), 0.03, m=MUSTARD, seg=8)
    b.cyl((x + 0.25, y - 0.15, z), (x + 0.25, y - 0.15, z + 0.12), 0.033, m=COLA, seg=8)


K.tables(props, th, th.MAIN, on_table)
K.a_board(props, th, "BURGER 95 ₺", "MENÜ 160 ₺")
# dev burger maketi (tabelanın üstünde, çatıda)
burger(props, 0.0 - 4.4, 0.0, K.H + 0.7, 6.5)
K.finish(root, shop, props, "Burger")

K.vendor(root, th, skin=SKIN, hair=HAIR, shirt=SHIRT, apron=th.MAIN, pants=PANTS, hat="cap", hat_mat=th.MAIN,
         mustache=0.7, tool="spatula")

lib.export_glb(root, os.path.join(lib.ASSETS, "burger.glb"), draco=True)
print("BURGER", sum(len(o.data.polygons) for o in lib.descendants(root) if o.type == "MESH"), "yüz")
if "--preview" in sys.argv:
    K.preview(root, os.path.join(lib.ROOT, "renders", "burger"), sys.argv[sys.argv.index("--preview") + 1])
