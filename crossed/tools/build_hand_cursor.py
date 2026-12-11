"""Draws the inventory's mouse cursor: a small pale hand in three poses, skinned with a patch cut from
the back of Norah's hand in her character texture (assets/characters/norah.png, the hands at the bottom).
    python3 tools/build_hand_cursor.py
Writes assets/textures/inventory/cursor_point.png, cursor_open.png and cursor_grab.png (40 x 40).
Hotspots (the pixel that clicks) are in HOTSPOTS below and in scripts/inventory/backpack_inventory.gd.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "textures" / "inventory"
S = 8                      # drawn 8x larger, then reduced
N = 40
HOTSPOTS = {"point": (10, 1), "open": (10, 3), "grab": (17, 12)}

skin_src = Image.open(ROOT / "assets" / "characters" / "norah.png").convert("RGB")
patch = skin_src.crop((230, 450, 250, 470))           # back of the left hand
# paler, as asked: lift it toward a cool ivory
patch = Image.blend(patch, Image.new("RGB", patch.size, (236, 214, 198)), 0.35)
tile = Image.new("RGB", (N * S, N * S))
big = patch.resize((patch.width * 8, patch.height * 8), Image.BICUBIC)
for y in range(0, N * S, big.height):
    for x in range(0, N * S, big.width):
        tile.paste(big, (x, y))


def rr(d, x0, y0, x1, y1, r):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=255)


def shapes(pose):
    m = Image.new("L", (N * S, N * S), 0)
    d = ImageDraw.Draw(m)
    lines = []          # creases between fingers: (x0, y0, x1, y1)
    if pose == "point":
        rr(d, 7, 0.5, 13, 21, 3)                  # index finger, straight up
        rr(d, 12, 12, 17, 20, 2.4); rr(d, 16, 13, 21, 21, 2.4); rr(d, 20, 14.5, 25, 22, 2.4)   # curled fingers
        rr(d, 7, 16, 25, 31, 5)                   # palm
        d.ellipse([1.5 * S, 17 * S, 10 * S, 27 * S], fill=255)   # thumb
        rr(d, 10, 29, 22, 38, 2)                  # wrist
        lines = [(12.5, 13, 12.5, 20), (16.5, 14, 16.5, 21), (20.5, 15, 20.5, 22)]
    elif pose == "open":
        rr(d, 7, 2.5, 12, 20, 2.6); rr(d, 12, 1, 17, 19, 2.6); rr(d, 17, 2.5, 22, 20, 2.6); rr(d, 22, 6, 26.5, 21, 2.3)
        rr(d, 7, 14, 26.5, 31, 5)
        d.ellipse([0.5 * S, 16 * S, 9 * S, 26 * S], fill=255)
        rr(d, 10, 29, 23, 38, 2)
        lines = [(12, 6, 12, 18), (17, 5, 17, 18), (22, 8, 22, 19)]
    else:  # grab: a closed fist
        rr(d, 7, 7, 13, 15, 2.6); rr(d, 12, 6, 18, 14.5, 2.6); rr(d, 17, 6.5, 23, 15, 2.6); rr(d, 22, 8, 27, 16, 2.4)
        rr(d, 7, 10, 27, 29, 5)
        rr(d, 4, 15, 17, 21, 3)                   # thumb across the front
        rr(d, 10, 27, 23, 37, 2)
        lines = [(12.5, 8, 12.5, 13), (17.5, 7.5, 17.5, 13), (22.5, 9, 22.5, 14), (6, 15, 16, 15)]
    return m, lines


def build(pose):
    mask, lines = shapes(pose)
    img = tile.copy()
    # light from the top left: a soft gradient and a darker rim inside the edge
    g1 = Image.linear_gradient("L").resize(img.size)
    grad = ImageChops.add(g1.point(lambda v: v // 2), g1.rotate(90).point(lambda v: v // 2))
    shade = Image.merge("RGB", [grad.point(lambda v: 255 - v // 4)] * 3)
    img = ImageChops.multiply(img, shade)
    inner = mask.filter(ImageFilter.MinFilter(S * 2 + 1)).filter(ImageFilter.GaussianBlur(S))
    rim = Image.merge("RGB", [inner.point(lambda v: 170 + v * 85 // 255)] * 3)
    img = ImageChops.multiply(img, rim)
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in lines:
        d.line([x0 * S, y0 * S, x1 * S, y1 * S], fill=(150, 104, 92), width=S)
    small = img.resize((N, N), Image.LANCZOS)
    a = mask.resize((N, N), Image.LANCZOS).point(lambda v: 255 if v > 110 else 0)
    # a dark outline one pixel wide so it reads on the dark pages
    ring = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(3)), a)
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.paste(Image.new("RGBA", (N, N), (38, 22, 18, 255)), (0, 0), ring)
    out.paste(small.convert("RGBA"), (0, 0), a)
    return out


OUT.mkdir(parents=True, exist_ok=True)
for pose in ("point", "open", "grab"):
    build(pose).save(OUT / f"cursor_{pose}.png")
    print("wrote", OUT / f"cursor_{pose}.png", "hotspot", HOTSPOTS[pose])
