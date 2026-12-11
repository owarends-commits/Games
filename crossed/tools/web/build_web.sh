#!/usr/bin/env bash
# Build the browser playtest: Godot web export (no threads). The engine is gzipped and, with the game data,
# wrapped as base64 in .js files, because the artifact page host serves only common types (no .pck or .gz)
# and at most 32 MiB a file. tools/web/shim.html decodes them in the browser. Needs Godot 4.4.1 and its web_nothreads_release
# template in ~/.local/share/godot/export_templates/4.4.1.stable/.
#   tools/web/build_web.sh <godot binary> <output dir>
set -euo pipefail
GODOT="$1"; OUT="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"; PROJ="$HERE/../.."
rm -rf "$OUT"; mkdir -p "$OUT"
"$GODOT" --headless --path "$PROJ" --import >/dev/null 2>&1 || true
"$GODOT" --headless --path "$PROJ" --export-release "Web" "$OUT/index.html"
gzip -9 -f "$OUT/index.wasm"
python3 - "$OUT" <<'PY'
import sys, base64, os
out = sys.argv[1]
for src, js, var in [("index.wasm.gz", "engine_wasm.js", "CROSSED_WASM_GZ"), ("index.pck", "game_pck.js", "CROSSED_PCK")]:
    data = base64.b64encode(open(os.path.join(out, src), "rb").read()).decode()
    open(os.path.join(out, js), "w").write("window.%s=\"%s\";\n" % (var, data))
    os.remove(os.path.join(out, src))
PY
python3 - "$OUT/index.html" "$HERE/shim.html" <<'PY'
import sys
page, shim = sys.argv[1], open(sys.argv[2]).read()
s = open(page).read()
s = s.replace('"ensureCrossOriginIsolationHeaders":true', '"ensureCrossOriginIsolationHeaders":false')
s = s.replace("<title>Crossed</title>", "<title>Crossed playtest</title>")
i = s.index('<script src="index.js"')
s = s[:i] + shim + s[i:]
open(page, "w").write(s)
PY
ls -la "$OUT"
