"""Fits the web build to the artifact host: it serves only some file types, at most 32 MiB each.
The engine (index.wasm, ~44 MB) and the game data (index.pck) become JavaScript files that hold their bytes
(gzipped, base64): index.wasm.js and index.pck.js. A small script in index.html serves them to Godot when it
asks for index.wasm and index.pck.
    python3 tools/inventory_web/pack_for_artifact.py <web build folder>
"""
import base64, gzip, pathlib, sys

out = pathlib.Path(sys.argv[1])
for name in ("index.wasm", "index.pck"):
    f = out / name
    data = gzip.compress(f.read_bytes(), 9)
    (out / (name + ".js")).write_text(
        "window.__packed=window.__packed||{};window.__packed[%r]=%r;\n" % (name, base64.b64encode(data).decode()),
        encoding="ascii")
    print(name, f.stat().st_size, "->", name + ".js", (out / (name + ".js")).stat().st_size)
    f.unlink()
shim = """<script src="index.wasm.js"></script><script src="index.pck.js"></script>
<script>
// index.wasm and index.pck are stored gzipped inside the two scripts above; hand them to Godot when it asks.
(() => {
  const realFetch = window.fetch.bind(window);
  const types = { 'index.wasm': 'application/wasm', 'index.pck': 'application/octet-stream' };
  window.fetch = async (input, init) => {
    const url = typeof input === 'string' ? input : input.url;
    const name = Object.keys(types).find(n => new RegExp(n.replace('.', '\\\\.') + '(\\\\?|$)').test(url));
    if (name && window.__packed && window.__packed[name]) {
      const bin = Uint8Array.from(atob(window.__packed[name]), c => c.charCodeAt(0));
      const plain = await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
      return new Response(plain, { headers: { 'Content-Type': types[name], 'Content-Length': String(plain.byteLength) } });
    }
    return realFetch(input, init);
  };
})();
</script>
"""
html = (out / "index.html").read_text(encoding="utf-8")
html = html.replace('<script src="index.js"></script>', shim + '<script src="index.js"></script>', 1)
html = html.replace('<link id="-gd-engine-icon" rel="apple-touch-icon"', '<link id="-gd-engine-icon-unused" rel="x-unused"')
(out / "index.html").write_text(html, encoding="utf-8")
