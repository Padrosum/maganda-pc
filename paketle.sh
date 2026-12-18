#!/bin/sh
# Linux ve Windows paketleri: build/MagandaMotorice.x86_64 ve build/MagandaMotorice.exe (tek dosya, pck gömülü).
# Gerekli: ~/.local/share/godot/export_templates/4.7.2.stable/{linux_release.x86_64,windows_release_x86_64.exe}
set -e
cd "$(dirname "$0")"
mkdir -p build
godot --headless --path . --import
godot --headless --path . --export-release "Linux" build/MagandaMotorice.x86_64
godot --headless --path . --export-release "Windows" build/MagandaMotorice.exe
./build/MagandaMotorice.x86_64 --headless -- --smoke | grep SMOKE
ls -la build
