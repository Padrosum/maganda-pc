# Maganda Motoriçe — PC

[Maganda Motoriçe](https://motoricem.org/)'nin Godot 4.7 + Blender ile yapılan PC sürümü.
Web sürümü (three.js) `Padrosum/maganda-m` deposunda; bu çatal aynı Blender betiklerini
ve sürüş fiziğini kullanır, PC için yeniden yazılmıştır.

## İlk tur (dikey dilim)

- Altay şehri, 17 araç (motorlar, scooterlar, ATV, iki araba), garajda seçim
- Web'deki sürüş fiziği birebir: yatış yayı, ön kaldırma, otomatik vites, Shift ile kayma, geri vites
- Akan trafik: şerit grafiği, IDM takip, trafik ışıkları, maganda araçlar ve alt neon
- Binalara, eşyalara, ağaçlara ve araçlara çarpma; yol, kaldırım, çim ve arazi yüzeyleri
- Takip kamerası (sağ tık + fare serbest bakış, tekerlek yakınlaştırma)
- Sentezlenmiş motor sesi (ateşleme düzenine göre V-twin, I4, V4, tek silindir, scooter) ve rüzgâr
- Grafik ayarı: F2 ile Düşük / Orta / Yüksek; F11 tam ekran

Sonraki fazlar: polis ve radarlar, motor yıkama, Körfez şehri, ara sahneler, görevler, yayalar ve hayvanlar.

## Tuşlar

| Tuş | İş |
| --- | --- |
| W / ↑ | gaz |
| S / ↓ | fren (dururken basılı tut: geri) |
| A D / ← → | dön |
| Boşluk | ön kaldır |
| Shift | kaydır |
| R | en yakın yola koy |
| C | kamerayı uzaklaştır |
| Esc | menü (G garaj, Q çıkış) |

Oyun kolu: sol çubuk direksiyon, sağ tetik gaz, sol tetik fren.

## Çalıştırma ve paketleme

```sh
godot --path .                 # oyna
./build-assets.sh              # Blender'dan varlıkları yeniden üret
./paketle.sh                   # build/ altına Linux ve Windows paketleri
godot --headless --path . -- --smoke   # 25 sn otomatik sürüş testi
```

## Lisans

MIT (kod). Barlow Condensed yazı tipi OFL (`fonts/OFL.txt`).
