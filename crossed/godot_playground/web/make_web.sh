#!/usr/bin/env bash
# Build the Combat Playground for the browser and pack it for the claude.ai artifact page.
#   usage: GODOT=/path/to/godot-4.4.1 godot_playground/web/make_web.sh [outdir]
# Needs Godot 4.4.1 with the Web export templates installed (web_nothreads_release.zip).
# The artifact host serves files of at most 15 MB, of a few types only, so the engine (index.wasm)
# and the game data (index.pck) are gzipped and split into parts named *.wasm. The page
# (crossed_playground.html) joins and unzips them in the browser before Godot asks for them.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; proj="$(cd "$here/../.." && pwd)"
out="${1:-$proj/build/artifact}"
: "${GODOT:?set GODOT to the Godot 4.4.1 binary}"
mkdir -p "$proj/build/web" "$out"
"$GODOT" --headless --path "$proj" --export-release "Combat Playground (Web)" build/web/index.html
rm -f "$out"/*.wasm
gzip -9 -c "$proj/build/web/index.wasm" | split -b 14000000 -d -a 1 --additional-suffix=.wasm - "$out/wasm_"
gzip -9 -c "$proj/build/web/index.pck"  | split -b 14000000 -d -a 1 --additional-suffix=.wasm - "$out/pck_"
cp "$proj/build/web/index.js" "$proj/build/web/index.audio.worklet.js" "$proj/build/web/index.audio.position.worklet.js" "$out/"
# the page lists the parts and the unpacked sizes: write them in
wasm_parts=$(cd "$out" && ls wasm_*.wasm | sed "s/.*/'&'/" | paste -sd, -)
pck_parts=$(cd "$out" && ls pck_*.wasm | sed "s/.*/'&'/" | paste -sd, -)
sed -e "s/^const PARTS = .*/const PARTS = { 'index.wasm': [$wasm_parts], 'index.pck': [$pck_parts] };/" \
    -e "s/\"index.pck\":[0-9]*/\"index.pck\":$(stat -c %s "$proj/build/web/index.pck")/" \
    -e "s/\"index.wasm\":[0-9]*/\"index.wasm\":$(stat -c %s "$proj/build/web/index.wasm")/" \
    "$here/crossed_playground.html" > "$out/crossed_playground.html"
ls -la "$out"
echo "Publish $out/crossed_playground.html with the other files in $out beside it."
