#!/usr/bin/env python3
"""The box art for the Beat-em'-ups pill box: retro cartoon advertising, drawn small (PS1 texture size), aged.

Six faces, each its own texture so the art can be swapped face by face (the model has one part per face):
  front / back 256 x 376, left / right 96 x 376, top / bottom 256 x 96   (a 6.4 x 9.4 x 2.4 cm carton)
The figures on it are renders ('photographs') of the 3D man in tools/pitchman_model.py, posed per picture.

Every slogan and character here is an original placeholder for the product, not story content.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pillbox_figure
import pitchman_model
import numpy as np
from PIL import Image, ImageDraw, ImageFont

YEL = (250, 206, 40); RED = (206, 38, 30); DRED = (140, 22, 20); INK = (28, 20, 22); WHITE = (248, 244, 232)
SKIN = (240, 188, 138); SKIN_D = (206, 142, 98); BLUE = (46, 84, 168); KRAFT = (196, 160, 104); ORANGE = (236, 120, 36)

def font(size):
    try: return ImageFont.load_default(size=size)
    except TypeError: return ImageFont.load_default()

def fit(d, text, maxw, size):
    while size > 5 and d.textlength(text, font=font(size)) > maxw: size -= 1
    return font(size)

def text_out(d, xy, text, f, fill, outline=INK, w=1, anchor="mm"):
    x, y = xy
    for dx in range(-w, w + 1):
        for dy in range(-w, w + 1):
            if dx or dy: d.text((x + dx, y + dy), text, font=f, fill=outline, anchor=anchor)
    d.text((x, y), text, font=f, fill=fill, anchor=anchor)

def halftone(im, col, step=6, r=1.6, y0=0, y1=None):
    d = ImageDraw.Draw(im); y1 = y1 or im.size[1]
    for j, y in enumerate(range(y0, y1, step)):
        for x in range(-step if j % 2 else 0, im.size[0] + step, step):
            xx = x + (step // 2 if j % 2 else 0)
            d.ellipse([xx - r, y - r, xx + r, y + r], fill=col)

def starburst(d, cx, cy, r_out, r_in, n, fill, outline=INK, rot=0.0):
    pts = []
    for k in range(n * 2):
        a = rot + math.pi * k / n; r = r_out if k % 2 == 0 else r_in
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=fill, outline=outline)

def bubble(d, box, lines, tail, size=9, fill=WHITE):
    x0, y0, x1, y1 = box
    tx, ty = tail
    d.polygon([(x0 + (x1 - x0) * .3, y1 - 2), (x0 + (x1 - x0) * .55, y1 - 2), (tx, ty)], fill=fill, outline=INK)
    d.rounded_rectangle(box, radius=6, fill=fill, outline=INK, width=1)
    d.polygon([(x0 + (x1 - x0) * .31, y1 - 2), (x0 + (x1 - x0) * .54, y1 - 2), (tx, ty - 1)], fill=fill)
    f = font(size); lh = size + 1
    y = (y0 + y1) / 2 - lh * len(lines) / 2 + lh / 2 - 1
    for t in lines:
        d.text(((x0 + x1) / 2, y), t, font=fit(d, t, x1 - x0 - 6, size), fill=INK, anchor="mm"); y += lh

# ------------------------------------------------------------------ the props
# ------------------------------------------------------------------ the faces
# ------------------------------------------------------------------ the man: a low-poly model rendered small and dithered
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

def ps1_look(im, box, levels=6, grain=9, seed=7):
    """Posterise a region with an ordered dither and a little film grain: the chunky, grainy look of an early-3D capture."""
    x0, y0, x1, y1 = box
    a = np.asarray(im, float).copy(); reg = a[y0:y1, x0:x1]
    h, w = reg.shape[:2]
    th = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w][..., None]
    reg += (np.random.default_rng(seed).random((h, w, 1)) - .5) * grain
    q = np.floor(np.clip(reg, 0, 255) / 255 * (levels - 1) + th) / (levels - 1) * 255
    a[y0:y1, x0:x1] = q
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

K = 2                                     # the art is composed at twice the base size: text and shapes stay chunky, the renders keep their detail

class Scene:
    """A face of the box in layers: a background, the rendered sprites (hi-res), then an overlay of text and bubbles. Coordinates are in base units."""
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.bg = Image.new("RGB", (w, h), bg); self.dbg = ImageDraw.Draw(self.bg)
        self.fg = Image.new("RGBA", (w, h), (0, 0, 0, 0)); self.dfg = ImageDraw.Draw(self.fg)
        self.sprites = []
    def add(self, sprite, x, y): self.sprites.append((sprite, x, y))
    def render(self):
        hi = self.bg.resize((self.w * K, self.h * K), Image.NEAREST)
        for sp, x, y in self.sprites: hi.paste(sp.convert("RGB"), (int(round(x * K)), int(round(y * K))), sp.getchannel("A"))
        fg = self.fg.resize((self.w * K, self.h * K), Image.NEAREST); hi.paste(fg, (0, 0), fg)
        return hi

def dith(sp, levels=14, grain=5):
    """A rendered sprite, brightened a little, posterised with an ordered dither and grain; its cut-out kept."""
    lit = Image.fromarray(np.clip(np.asarray(sp.convert("RGB"), float) * 1.16 + 6, 0, 255).astype(np.uint8))
    rgb = ps1_look(lit, (0, 0, sp.width, sp.height), levels, grain)
    rgb.putalpha(sp.getchannel("A")); return rgb

HEAD = 1.25                               # the head is a little over-size on the box so the face reads at this size

def photo(pose, ppm, yaw=-12, pitch=3):
    """A 'photograph' of the 3D man in a pose, at ppm base pixels per metre (rendered at K times that)."""
    return dith(pitchman_model.shot(pose, ppm * K, yaw, pitch, head_scale=HEAD))

def car(ppm, yaw=-20, pitch=8, roll=0.0):
    return dith(pillbox_figure.car_sprite(ppm * K, yaw, pitch, roll))

def base(sp): return sp.width / K, sp.height / K

def arrow(d, x0, x1, y, h=13):
    """A fat red arrow, white-edged, pointing right."""
    d.polygon([(x0, y - h // 3), (x1 - h, y - h // 3), (x1 - h, y - h // 2 - 3), (x1, y), (x1 - h, y + h // 2 + 3), (x1 - h, y + h // 3), (x0, y + h // 3)], fill=RED, outline=WHITE)
    d.polygon([(x0 + 1, y - h // 3 + 1), (x1 - h, y - h // 3 + 1), (x1 - h, y - 1), (x0 + 1, y - 1)], fill=(232, 70, 50))

def tag(d, cx, y, text, fill=INK, fg=YEL, size=7):
    f = font(size); w = d.textlength(text, font=f) + 6
    d.rectangle([cx - w / 2, y, cx + w / 2, y + size + 3], fill=fill, outline=WHITE)
    d.text((cx, y + (size + 3) / 2 + 1), text, font=f, fill=fg, anchor="mm")

def front():
    sc = Scene(128, 188, YEL); d = sc.dfg
    halftone(sc.bg, (240, 150, 40), 6, 1.5, 50)
    for k in range(18):                                              # a sunburst behind them
        a0 = math.pi * 2 * k / 18; a1 = a0 + math.pi / 18
        sc.dbg.polygon([(64, 112), (64 + 120 * math.cos(a0), 112 + 120 * math.sin(a0)), (64 + 120 * math.cos(a1), 112 + 120 * math.sin(a1))], fill=(252, 226, 90) if k % 2 else (244, 186, 40))
    # the two photographs are shot at the same scale (it's one man), as large as will fit side by side
    wa = base(photo("big_stand", 60, -8))[0]; wo = base(photo("old_hunch", 60, -55))[0]
    P = min(60 * (122 - 16) / (wa + wo), 56)
    after = photo("big_stand", P, -8); before = photo("old_hunch", P, -55)
    (aw, ah), (bw, bh) = base(after), base(before)
    ax, ay = 126 - aw, 62
    ground = ay + ah
    sc.add(after, ax, ay); sc.add(before, 3, ground - bh)
    arrow(d, 3 + bw + 1, ax + 2, ay + ah * 0.42)
    d.rectangle([0, 0, 127, 49], fill=RED); d.rectangle([3, 3, 124, 46], outline=YEL, width=1)
    text_out(d, (64, 17), "BEAT-EM'-UPS", fit(d, "BEAT-EM'-UPS", 112, 20), YEL, INK, 1)
    d.rectangle([8, 31, 119, 43], fill=WHITE, outline=INK)
    d.text((64, 37), "STRENGTH TABLETS", font=fit(d, "STRENGTH TABLETS", 106, 9), fill=INK, anchor="mm")
    tag(d, 3 + bw / 2, ground - bh - 13, "BEFORE")
    tag(d, ax + aw / 2, 52, "AFTER!", RED, WHITE)
    d.rectangle([0, 160, 127, 187], fill=DRED); d.line([0, 160, 127, 160], fill=YEL)
    d.text((64, 169), "TURNS NOODLE ARMS INTO", font=fit(d, "TURNS NOODLE ARMS INTO", 118, 8), fill=YEL, anchor="mm")
    text_out(d, (64, 180), "WRECKING BALLS!", fit(d, "WRECKING BALLS!", 112, 12), WHITE, INK, 1)
    return sc.render()

# ------------------------------------------------------------------ the back: a four-panel comic, the same photographed man
PW, PH = 58, 70
SKY = (176, 208, 232); ROAD = (66, 66, 74)

def _scene(bg=SKY, road=True):
    sc = Scene(PW, PH, bg)
    if road:
        sc.dbg.rectangle([0, 55, PW, PH], fill=ROAD)
        for x in range(2, PW, 12): sc.dbg.rectangle([x, 62, x + 6, 63], fill=(220, 210, 120))
    return sc

def panel1():
    sc = _scene(); d = sc.dfg
    sc.add(car(19, -20, 8), 0, 37)                                      # the car, nose toward him
    m = photo("old_brace", 29, -28); w, h = base(m); sc.add(m, PW - w - 1, 58 - h)
    for y in (44, 50, 56): d.line([0, y, 8, y], fill=INK)
    starburst(d, 12, 14, 11, 7, 8, (255, 250, 120), INK, 0.2); d.text((12, 14), "HONK!", font=font(6), fill=RED, anchor="mm")
    bubble(d, (20, 2, 56, 14), ["OH, COME ON."], (44, 24), 6)
    return sc.render()

def panel2():
    sc = _scene((246, 232, 190), False)
    for k in range(10):                                                 # a little sunburst for the moment of truth
        a0 = math.pi * 2 * k / 10; a1 = a0 + math.pi / 10
        sc.dbg.polygon([(30, 38), (30 + 60 * math.cos(a0), 38 + 60 * math.sin(a0)), (30 + 60 * math.cos(a1), 38 + 60 * math.sin(a1))], fill=(252, 220, 120))
    m = photo("old_pill", 54, -34); sc.add(m, 12, 2)                    # a close shot: head and shoulders, the rest cut off by the caption
    d = sc.dfg
    starburst(d, 47, 15, 11, 7, 8, (255, 250, 120), INK, 0.1); d.text((47, 15), "GULP!", font=font(6), fill=RED, anchor="mm")
    d.rectangle([0, 59, PW, PH], fill=INK); d.text((PW // 2, 64), "ONE TABLET. THAT'S IT.", font=fit(d, "ONE TABLET. THAT'S IT.", PW - 4, 6), fill=YEL, anchor="mm")
    return sc.render()

def panel3():
    sc = _scene(); d = sc.dfg
    sc.add(car(17, 160, 8), 36, 36)                                     # the car, nose crumpled against his hand
    m = photo("big_stop", 26, -8); w, h = base(m); sc.add(m, 1, 59 - h)
    starburst(d, 46, 25, 12, 8, 9, (255, 250, 120), INK, 0.2); d.text((46, 25), "CRUNCH", font=font(6), fill=RED, anchor="mm")
    for px, py, r in [(52, 57, 5), (47, 52, 4), (56, 50, 3)]: d.ellipse([px - r, py - r, px + r, py + r], fill=(210, 210, 214), outline=INK)
    bubble(d, (22, 2, 57, 13), ["NOT TODAY."], (16, 22), 6)
    return sc.render()

def panel4():
    sc = Scene(PW, PH, (20, 26, 70)); d = sc.dbg
    for y in range(PH):                                                 # space at the top, the atmosphere below
        t = y / PH; d.line([0, y, PW, y], fill=(int(20 + 120 * t * t), int(26 + 150 * t * t), int(70 + 150 * t)))
    r = np.random.default_rng(3)
    for _ in range(12): d.point((int(r.integers(0, PW)), int(r.integers(0, 28))), fill=(255, 255, 220))
    d.arc([-30, 58, 90, 120], 190, 350, fill=(120, 180, 230))
    sc.add(car(10, 160, 8, 40), 38, 4)
    for k in range(3): sc.dfg.line([40 + k * 3, 17 + k * 3, 30 - k * 2, 38 + k * 3], fill=(255, 255, 255))
    m = photo("big_throw", 22, -8); sc.add(m, 4, PH - base(m)[1] - 2)
    sc.dfg.text((46, 6), "WHEEE", font=font(6), fill=(255, 255, 255), anchor="mm")
    bubble(sc.dfg, (22, 31, 56, 46), ["HA HA HA", "HA HA!"], (16, 50), 6)
    return sc.render()

def back():
    sc = Scene(128, 188, (244, 226, 150)); d = sc.dfg
    halftone(sc.bg, (232, 196, 90), 6, 1.2)
    d.rectangle([0, 0, 127, 17], fill=RED)
    text_out(d, (64, 9), "HOW IT WORKS!", fit(d, "HOW IT WORKS!", 108, 12), YEL, INK, 1)
    for n, (fn, (x, y)) in enumerate([(panel1, (4, 21)), (panel2, (66, 21)), (panel3, (4, 94)), (panel4, (66, 94))]):
        sc.add(fn().convert("RGBA"), x, y)
        d.rectangle([x - 1, y - 1, x + PW, y + PH], outline=INK, width=1)
        d.rectangle([x, y, x + 8, y + 8], fill=INK); d.text((x + 4, y + 4), str(n + 1), font=font(7), fill=YEL, anchor="mm")
    d.text((64, 169), "NOT COVERED BY INSURANCE.", font=fit(d, "NOT COVERED BY INSURANCE.", 120, 8), fill=RED, anchor="mm")
    d.text((64, 178), "WARNING: MAY CAUSE EXTREME", font=fit(d, "WARNING: MAY CAUSE EXTREME", 120, 7), fill=DRED, anchor="mm")
    d.text((64, 185), "HANDSHAKES. NOT FOR ROBOTS.", font=fit(d, "HANDSHAKES. NOT FOR ROBOTS.", 120, 7), fill=DRED, anchor="mm")
    return sc.render()

def _vertical(text, size, fg, bg, h=188, w=48, outline=INK):
    tmp = Image.new("RGB", (h, w), bg); d = ImageDraw.Draw(tmp)
    text_out(d, (h // 2, w // 2), text, fit(d, text, h - 14, size), fg, outline, 1)
    return tmp.rotate(90, expand=True)

def up(im): return im.resize((im.width * K, im.height * K), Image.NEAREST)

def side_left():
    im = _vertical("BEAT-EM'-UPS  ·  STRENGTH TABLETS", 14, YEL, RED); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 2, 187], fill=YEL); d.rectangle([45, 0, 47, 187], fill=YEL)
    return up(im)

def side_right():
    sc = Scene(48, 188, YEL); d = sc.dfg
    halftone(sc.bg, (240, 150, 40), 6, 1.4)
    m = photo("big_flex", 36, -10); w, h = base(m); sc.add(m, 24 - w / 2, 142 - h)
    starburst(d, 24, 34, 21, 13, 9, RED, INK, 0.1); d.text((24, 34), "POW!", font=font(12), fill=YEL, anchor="mm")
    d.rectangle([4, 150, 43, 184], fill=WHITE, outline=INK)
    d.text((24, 158), "50", font=font(13), fill=RED, anchor="mm"); d.text((24, 171), "TABLETS", font=fit(d, "TABLETS", 36, 8), fill=INK, anchor="mm")
    return sc.render()

def top():
    im = Image.new("RGB", (128, 48), RED); d = ImageDraw.Draw(im)
    d.rectangle([2, 2, 125, 45], outline=YEL)
    text_out(d, (64, 16), "BEAT-EM'-UPS", fit(d, "BEAT-EM'-UPS", 108, 17), YEL, INK, 1)
    d.line([8, 30, 120, 30], fill=DRED); d.text((64, 38), "^ OPEN HERE ^", font=font(8), fill=WHITE, anchor="mm")
    return up(im)

def bottom():
    im = Image.new("RGB", (128, 48), KRAFT); d = ImageDraw.Draw(im)
    d.text((64, 14), "LOT 71", font=font(10), fill=(90, 60, 36), anchor="mm")
    d.text((64, 27), "BEST BEFORE: WHENEVER", font=fit(d, "BEST BEFORE: WHENEVER", 116, 8), fill=(90, 60, 36), anchor="mm")
    for x in range(16, 112, 3): d.line([x, 36, x, 44 if x % 2 else 42], fill=(70, 46, 30))
    return up(im)

# ------------------------------------------------------------------ age it
def age(im, seed, crease=None, stain=None, scuff=1.0):
    a = np.asarray(im, float).copy(); H, W = a.shape[:2]
    r = np.random.default_rng(seed)
    a *= np.array((.97, .93, .84))                                  # yellowed
    yy, xx = np.mgrid[0:H, 0:W]
    edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    a[edge < 3] *= .82                                              # rubbed edges
    for _ in range(int(W * H * 0.0035 * scuff)):                    # scuffs and flecks
        y, x = r.integers(0, H), r.integers(0, W); a[y, x:x + r.integers(1, 4)] = a[y, x:x + 1] * .6 + 70
    for _ in range(int(W * H * 0.002 * scuff)):
        y, x = r.integers(0, H), r.integers(0, W); a[y, x] = (238, 226, 196)
    if crease is not None:                                          # a fold line, light and dark side by side
        kind, pos = crease
        if kind == "h": a[pos] *= .78; a[min(H - 1, pos + 1)] = np.minimum(255, a[min(H - 1, pos + 1)] * 1.12)
        else: a[:, pos] *= .78; a[:, min(W - 1, pos + 1)] = np.minimum(255, a[:, min(W - 1, pos + 1)] * 1.12)
    if stain is not None:                                           # a coffee ring
        cy, cx, rad = stain
        d = np.hypot(yy - cy, xx - cx)
        a[np.abs(d - rad) < 1.4] *= np.array((.7, .6, .45)); a[d < rad - 1.4] *= np.array((.95, .9, .82))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def faces():
    return {
        "front": age(front(), 1, ("h", 150 * K), (66 * K, 118 * K, 7 * K)),
        "back": age(back(), 2, ("v", 90 * K)),
        "side_l": age(side_left(), 3, ("h", 120 * K)),
        "side_r": age(side_right(), 4),
        "top": age(top(), 5, ("v", 70 * K), scuff=1.4),
        "bottom": age(bottom(), 6, None, (22 * K, 96 * K, 9 * K)),
    }

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    F = faces()
    for k, im in F.items(): im.save("%s/bu_%s.png" % (out, k))
    sheet = Image.new("RGB", (K * (128 * 2 + 48 * 2 + 40), K * (188 + 48 + 30)), (30, 28, 30))
    sheet.paste(F["front"], (8 * K, 8 * K)); sheet.paste(F["back"], (144 * K, 8 * K)); sheet.paste(F["side_l"], (280 * K, 8 * K)); sheet.paste(F["side_r"], (336 * K, 8 * K))
    sheet.paste(F["top"], (8 * K, 206 * K)); sheet.paste(F["bottom"], (144 * K, 206 * K))
    sheet.resize((sheet.width * 3 // 2, sheet.height * 3 // 2), Image.NEAREST).save("%s/bu_sheet.png" % out)
