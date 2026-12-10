"""Builds the backpack inventory prototype page.

Reads template.html, embeds the game's own item icons, photos and document
images (from assets/textures) as data URIs, and writes index.html: one file
that opens in any browser with no other files.

    python3 tools/inventory_prototype/build.py
"""
import base64
import io
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DOCS = ROOT / "assets" / "textures" / "docs"
TEX = ROOT / "assets" / "textures"

# Item icons: rendered on a dark vignette, so the background is keyed out.
ICONS = ["revolver", "ammo", "flashlight", "batteries", "battery", "medicine",
         "house_keys", "truck_keys", "lockbox_code", "safe_code", "rosary", "roses_ring"]
# Photos and documents: kept as they are.
PICTURES = {
    "photo_birthday": DOCS / "photo_birthday.png",
    "photo_school": DOCS / "photo_school.png",
    "photo_lake": DOCS / "photo_lake.png",
    "photo_christmas": DOCS / "photo_christmas.png",
    "photo_louis_rose": DOCS / "photo_louis_rose.png",
    "photo_storm": DOCS / "photo_storm.png",
    "photo_louis_addie": DOCS / "photo_louis_addie.png",
    "doc_journal": DOCS / "doc_journal.png",
    "doc_bible_journal": DOCS / "doc_bible_journal.png",
    "fridge_pickle": TEX / "fridge_pickle.png",
}


def data_uri(im: Image.Image) -> str:
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def keyed_icon(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, _ = px[x, y]
            hi, lo = max(r, g, b), min(r, g, b)
            # the backdrop is a near-neutral dark grey (about 20-34)
            if hi - lo < 10 and hi < 46:
                a = 0 if hi < 38 else int((hi - 38) / 8 * 255)
                px[x, y] = (r, g, b, a)
    return im.crop(im.getbbox() or (0, 0, im.width, im.height))


def main() -> None:
    assets = {}
    for name in ICONS:
        assets["icon_" + name] = data_uri(keyed_icon(DOCS / f"item_{name}.png"))
    for name, path in PICTURES.items():
        assets[name] = data_uri(Image.open(path).convert("RGB"))
    html = (HERE / "template.html").read_text(encoding="utf-8")
    html = html.replace("__ASSETS__", json.dumps(assets))
    out = HERE / "index.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size // 1024} KB, {len(assets)} images)")


if __name__ == "__main__":
    main()
