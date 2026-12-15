#!/usr/bin/env bash
# Puts the ACROSS model and scripts into this test project and renders the test scene with Godot 4.4.
#   GODOT=/path/to/godot ./run_test.sh            screenshots land in ./shots/
# On a machine without a screen it needs xvfb-run (it uses it automatically if there is no DISPLAY).
set -euo pipefail
cd "$(dirname "$0")"
GODOT="${GODOT:-godot}"
A=monsters/across
rm -rf "$A" && mkdir -p "$A/pants"
cp -r ../across.glb ../hitboxes.json ../textures ../godot "$A/"
cp ../pants/*.png "$A/pants/" && rm -f "$A"/pants/body_*.png
"$GODOT" --headless --path . --import >/dev/null 2>&1 || true
export ACROSS_SHOTS="$PWD/shots/"
if [ -z "${DISPLAY:-}" ] && command -v xvfb-run >/dev/null; then RUN="xvfb-run -a -s '-screen 0 1600x900x24'"; else RUN=""; fi
eval $RUN "$GODOT" --path . --rendering-driver opengl3
echo "screenshots in $ACROSS_SHOTS"
