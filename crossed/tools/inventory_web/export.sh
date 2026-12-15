#!/usr/bin/env bash
# Builds the backpack inventory as a stand-alone web game (Godot 4.4.1, single-threaded, so it runs on any page
# without special headers). It copies only what the inventory uses into a small project, then exports it.
#   tools/inventory_web/export.sh <godot binary> <output folder>
# Needs the 4.4.1 web export template (web_nothreads_release.zip) in Godot's export_templates folder.
set -euo pipefail
GODOT="$1"; OUT="$2"
SRC="$(cd "$(dirname "$0")/../.." && pwd)"
WORK="$(mktemp -d)"
copy() { mkdir -p "$WORK/$(dirname "$1")"; cp -r "$SRC/$1" "$WORK/$1"; }
for f in scenes/inventory scripts/inventory scripts/items/item_models.gd shaders/ps1_item.gdshader \
         shaders/ps1_item_glass.gdshader shaders/inventory_ecg.gdshader shaders/backpack_canvas.gdshader data/inventory data/items/items_v2.json \
         data/items/items.json assets/meshes/items_v2 assets/textures/items_v2 assets/textures/inventory \
         assets/textures/docs assets/textures/fridge_pickle.png; do copy "$f"; done
find "$WORK" -name '*.import' -delete
find "$WORK" -name '*.uid' -delete
cp "$SRC/tools/inventory_web/project.godot" "$SRC/tools/inventory_web/export_presets.cfg" "$WORK/"
"$GODOT" --headless --path "$WORK" --import >/dev/null 2>&1 || true
mkdir -p "$OUT"
"$GODOT" --headless --path "$WORK" --export-release "Web" "$OUT/index.html"
rm -rf "$WORK"
ls -la "$OUT"
