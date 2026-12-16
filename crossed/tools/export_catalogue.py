"""Export the 3D model catalogue for the browser.

Runs the "Model catalogue (Web)" preset into build/catalogue/, then gzips index.wasm
(43 MB raw, too big for some hosts) and patches index.html to unpack it in the page.
Usage: python3 tools/export_catalogue.py /path/to/Godot_v4.4.1-stable_linux.x86_64
"""
import gzip, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build", "catalogue")
PATCH = """<script>
(function(){const f=window.fetch;window.__B={};
function load(js){return new Promise((ok,no)=>{const t=document.createElement("script");t.src=js;t.onload=ok;t.onerror=no;document.head.appendChild(t);});}
async function bytes(name,js){await load(js);const s=window.__B[name];delete window.__B[name];
const bin=atob(s),n=bin.length,u=new Uint8Array(n);for(let i=0;i<n;i++)u[i]=bin.charCodeAt(i);return u;}
window.fetch=function(u,o){const s=(typeof u==="string")?u:(u&&u.url)||"";
if(s.endsWith("index.wasm"))return bytes("wasm","index.wasm.gz.js").then(async b=>{
 const d=await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
 return new Response(d,{status:200,headers:{"Content-Type":"application/wasm","Content-Length":String(d.byteLength)}});});
if(s.endsWith("index.pck"))return bytes("pck","index.pck.js").then(b=>new Response(b,{status:200,headers:{"Content-Length":String(b.byteLength)}}));
return f(u,o);};})();
</script>
"""

def main():
    godot = sys.argv[1] if len(sys.argv) > 1 else "godot"
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(ROOT, "build", ".gdignore"), "a").close()   # keep Godot from importing the build
    subprocess.run([godot, "--headless", "--path", ROOT, "--export-release", "Model catalogue (Web)", os.path.join(OUT, "index.html")], check=True)
    wasm = os.path.join(OUT, "index.wasm")
    with open(wasm, "rb") as f, gzip.open(wasm + ".gz", "wb", 9) as g:
        shutil.copyfileobj(f, g)
    os.remove(wasm)
    import base64
    for src, key, js in ((wasm + ".gz", "wasm", "index.wasm.gz.js"), (os.path.join(OUT, "index.pck"), "pck", "index.pck.js")):
        with open(src, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        with open(os.path.join(OUT, js), "w") as g:
            g.write('window.__B["%s"]="%s";\n' % (key, data))
        os.remove(src)
    html = os.path.join(OUT, "index.html")
    s = open(html).read()
    if PATCH not in s:
        s = s.replace('<script src="index.js"></script>', PATCH + '<script src="index.js"></script>', 1)
    s = s.replace("<title>The Extrecated</title>", '<title>Crossed: model catalogue</title>\n<meta name="claude:search" content="A 3D catalogue of the props and map models for the survival horror game Crossed, running in the Godot engine in the browser. Browse or search the list of items, buildings, vehicles, furniture and foliage, then drag to orbit each model and scroll to zoom. Dark panels with red headings beside a lit 3D view.">')
    open(html, "w").write(s)
    print("exported to", OUT)

if __name__ == "__main__":
    main()
