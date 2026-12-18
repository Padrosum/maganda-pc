#!/bin/sh
# Blender (5.3) betiklerinden Godot'nun okuyacağı varlıkları üretir: assets/*.glb + city.json + track.json.
# blender/lib.py Draco sıkıştırmasını kapatır (Godot glTF içe aktarıcısı Draco okumaz).
set -e
cd "$(dirname "$0")"
blender -b -P blender/chopper.py
blender -b -P blender/sport.py
blender -b -P blender/cross.py
blender -b -P blender/scooter.py
blender -b -P blender/atv.py
blender -b -P blender/car_ride.py
blender -b -P blender/cars.py
blender -b -P blender/trees.py
blender -b -P blender/city.py # chopper.glb gerekir (altın heykel)
godot --headless --path . --import
