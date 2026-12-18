"""Körfez: Altay'ın doğusunda, dağların ardındaki sahil şehri (yerleşim sabitleri).

city.py iki kez çalışır: Altay (varsayılan) ve `PMG_CITY=korfez` ile Körfez.
Altay çalışması bu sabitlerden Körfez'in düz zeminini, denizi ve iki şehri
bağlayan Körfez Yolu'nu (dağ geçidi) kurar; Körfez çalışması aynı ızgara
üreticisiyle sokakları, adaları, binaları, trafik şeritlerini ve ışıkları
korfez.glb + korfez.json olarak dışa aktarır. Koordinatlar Blender (x doğu, y kuzey).

Adrian Padros, Ablası için canını bile verir.
"""

NAME = "Körfez"
SEED = 1453
XS = [1020, 1110, 1200, 1290, 1380, 1460]  # kuzey-güney caddeleri
YS = [-200, -110, -20, 70, 160]  # doğu-batı caddeleri
BLVD_X, BLVD_Y = 1200, -20  # Körfez bulvarları (doğu-batı bulvarı sahile iner)
REMOVED = {("ns", 1290, -110, -20), ("ew", 70, 1020, 1110), ("ns", 1110, 70, 160)}
ROUTE = [(1110, -110), (1380, -110), (1380, 70), (1110, 70)]
CENTER = (1240.0, -20.0)  # yüksek binalar sahile yakın merkezde
EXIT = (1020, -110)  # Körfez Yolu'nun girdiği batı kavşağı
SOUTH_EXIT = (1380, -200)  # güney çıkışı: sahil yolu Kumburnu kasabasına

ST_HW, OUTER = 5.0, 70
X0, X1 = XS[0] - ST_HW, XS[-1] + ST_HW
Y0, Y1 = YS[0] - ST_HW, YS[-1] + ST_HW
KCR = (X0 - OUTER, Y0 - OUTER, X1 + OUTER, Y1 + OUTER)  # düz zemin (dış halka dahil)
COAST = KCR[2] + 28.0  # kıyı çizgisi (x): doğusu deniz

# Altay'ın doğu çıkışı (330, -70) -> dağ geçidi -> Körfez batı girişi
ALTAY_EXIT = (330, -70)
ROAD_CTRL = [(480, -72), (560, -58), (650, -76), (740, -116), (820, -132), (880, -118)]

# Dükkânlar: Altay'daki bulvar yemek meydanının aynısı, Körfez bulvarında (y = -20).
# Kuzey adası (y = -1.6) güneye, güney adası (y = -38.4) kuzeye bakar.
SHOP_N, SHOP_S = BLVD_Y + 9.4 + 4.0 + 5.0, BLVD_Y - 9.4 - 4.0 - 5.0
TEKEL_AT = (1250.0, SHOP_S)
SITES = {
    "doner": {"at": (1263.0, SHOP_N), "face": -1},
    "burger": {"at": (1173.0, SHOP_N), "face": -1},
    "cigkofte": {"at": (1340.0, SHOP_S), "face": 1},
}
# Görev durakları (Blender koordinatı): kavşaklar ve sahil şeridi
PLACES = [
    ("Körfez Meydanı", (1200, 70)),
    ("Liman Caddesi", (1380, -200)),
    ("Körfez Çarşısı", (1110, 160)),
    ("Sahil Kordonu", (1500, 110)),
    ("Palmiye Plajı", (1500, -140)),
    ("Fener Sokağı", (1460, 160)),
]

# Padrosia: iki şehrin bulunduğu ada ülkesi. Kıyı, yuvarlatılmış bir dikdörtgen
# (süperelips) ve gürültüyle oynayan bir çizgidir; doğusu Körfez sahili.
ISLAND = {"name": "Padrosia", "c": (330.0, 80.0), "r": (1300.0, 1150.0)}
