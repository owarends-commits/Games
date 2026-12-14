#!/usr/bin/env python3
"""The box art for the Beat-em'-ups pill box: retro cartoon advertising, drawn small (PS1 texture size), aged.

Six faces, each its own texture so the art can be swapped face by face (the model has one part per face):
  front / back 128 x 188, left / right 48 x 188, top / bottom 128 x 48   (a 6.4 x 9.4 x 2.4 cm carton)

Every slogan and character here is an original placeholder for the product, not story content.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pillbox_figure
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

def dith(sp, levels=12, grain=6):
    """A rendered sprite, brightened a little, posterised with an ordered dither and grain; its cut-out kept."""
    lit = Image.fromarray(np.clip(np.asarray(sp.convert("RGB"), float) * 1.16 + 6, 0, 255).astype(np.uint8))
    rgb = ps1_look(lit, (0, 0, sp.width, sp.height), levels, grain)
    rgb.putalpha(sp.getchannel("A")); return rgb

def put(im, sp, x, y):
    im.paste(sp.convert("RGB"), (int(x), int(y)), sp.getchannel("A"))

def man(kind, pose, ppm, yaw=-12, pitch=3, hs=1.45):
    return dith(pillbox_figure.man_sprite(kind, pose, ppm, yaw, pitch, hs))

def car(ppm, yaw=-20, pitch=8, roll=0.0):
    return dith(pillbox_figure.car_sprite(ppm, yaw, pitch, roll))

def arrow(d, x0, x1, y, h=13):
    """A fat red arrow, white-edged, pointing right."""
    d.polygon([(x0, y - h // 3), (x1 - h, y - h // 3), (x1 - h, y - h // 2 - 3), (x1, y), (x1 - h, y + h // 2 + 3), (x1 - h, y + h // 3), (x0, y + h // 3)], fill=RED, outline=WHITE)
    d.polygon([(x0 + 1, y - h // 3 + 1), (x1 - h, y - h // 3 + 1), (x1 - h, y - 1), (x0 + 1, y - 1)], fill=(232, 70, 50))

def tag(d, cx, y, text, fill=INK, fg=YEL, size=7):
    f = font(size); w = d.textlength(text, font=f) + 6
    d.rectangle([cx - w / 2, y, cx + w / 2, y + size + 3], fill=fill, outline=WHITE)
    d.text((cx, y + (size + 3) / 2 + 1), text, font=f, fill=fg, anchor="mm")

def front():
    im = Image.new("RGB", (128, 188), YEL); d = ImageDraw.Draw(im)
    halftone(im, (240, 150, 40), 6, 1.5, 50)
    for k in range(18):                                              # a sunburst behind them
        a0 = math.pi * 2 * k / 18; a1 = a0 + math.pi / 18
        d.polygon([(64, 112), (64 + 120 * math.cos(a0), 112 + 120 * math.sin(a0)), (64 + 120 * math.cos(a1), 112 + 120 * math.sin(a1))], fill=(252, 226, 90) if k % 2 else (244, 186, 40))
    after = man("big", "stand", 74, -8, 3, 1.6); before = man("old", "hunch", 74, -34, 3, 1.6)
    ax, ay = 126 - after.width, 62
    foot = ay + after.height                                          # the same ground line for both: they're the same man
    put(im, after, ax, ay); put(im, before, 3, foot - before.height)
    d = ImageDraw.Draw(im)
    arrow(d, 3 + before.width + 2, ax - 1, 118)
    d.rectangle([0, 0, 127, 49], fill=RED); d.rectangle([3, 3, 124, 46], outline=YEL, width=1)
    text_out(d, (64, 17), "BEAT-EM'-UPS", fit(d, "BEAT-EM'-UPS", 112, 20), YEL, INK, 1)
    d.rectangle([8, 31, 119, 43], fill=WHITE, outline=INK)
    d.text((64, 37), "STRENGTH TABLETS", font=fit(d, "STRENGTH TABLETS", 106, 9), fill=INK, anchor="mm")
    tag(d, 3 + before.width // 2, foot - before.height - 12, "BEFORE")
    tag(d, ax + after.width // 2, 54, "AFTER!", RED, WHITE)
    d.rectangle([0, 160, 127, 187], fill=DRED); d.line([0, 160, 127, 160], fill=YEL)
    d.text((64, 169), "TURNS NOODLE ARMS INTO", font=fit(d, "TURNS NOODLE ARMS INTO", 118, 8), fill=YEL, anchor="mm")
    text_out(d, (64, 180), "WRECKING BALLS!", fit(d, "WRECKING BALLS!", 112, 12), WHITE, INK, 1)
    return im

# ------------------------------------------------------------------ the back: a four-panel comic, same man, same low-poly look
PW, PH = 58, 70
SKY = (176, 208, 232); ROAD = (66, 66, 74)

def _panel(bg=SKY, road=True):
    pn = Image.new("RGB", (PW, PH), bg); d = ImageDraw.Draw(pn)
    if road:
        d.rectangle([0, 55, PW, PH], fill=ROAD)
        for x in range(2, PW, 12): d.rectangle([x, 62, x + 6, 63], fill=(220, 210, 120))
    return pn

def _speed(d, x0, x1, ys):
    for y in ys: d.line([x0, y, x1, y], fill=INK)

def panel1():
    pn = _panel(); d = ImageDraw.Draw(pn)
    put(pn, car(21, -20, 8), 2, 31)                                   # the car, nose toward him
    put(pn, man("old", "scared", 40, -30), 36, 18)
    pn_d = ImageDraw.Draw(pn)
    _speed(pn_d, 0, 12, (40, 46, 52))
    starburst(pn_d, 14, 17, 12, 7, 8, (255, 250, 120), INK, 0.2); pn_d.text((14, 17), "HONK!", font=font(6), fill=RED, anchor="mm")
    bubble(pn_d, (22, 2, 57, 17), ["OH, COME ON."], (46, 24), 6)
    return pn

def panel2():
    pn = _panel((246, 232, 190), False); d = ImageDraw.Draw(pn)
    for k in range(10):                                               # a little sunburst for the moment of truth
        a0 = math.pi * 2 * k / 10; a1 = a0 + math.pi / 10
        d.polygon([(30, 38), (30 + 60 * math.cos(a0), 38 + 60 * math.sin(a0)), (30 + 60 * math.cos(a1), 38 + 60 * math.sin(a1))], fill=(252, 220, 120))
    put(pn, man("old", "pill", 44, -28), 12, 14)
    d = ImageDraw.Draw(pn)
    starburst(d, 47, 15, 11, 7, 8, (255, 250, 120), INK, 0.1); d.text((47, 15), "GULP!", font=font(6), fill=RED, anchor="mm")
    d.rectangle([0, 59, PW, PH], fill=INK); d.text((PW // 2, 64), "ONE TABLET. THAT'S IT.", font=fit(d, "ONE TABLET. THAT'S IT.", PW - 4, 6), fill=YEL, anchor="mm")
    return pn

def panel3():
    pn = _panel(); d = ImageDraw.Draw(pn)
    put(pn, car(17, 160, 8), 36, 36)                                  # the car, nose crumpled against his hand
    put(pn, man("big", "stop", 38, -6), 1, 14)
    d = ImageDraw.Draw(pn)
    starburst(d, 42, 26, 13, 8, 9, (255, 250, 120), INK, 0.2); d.text((42, 26), "CRUNCH", font=font(6), fill=RED, anchor="mm")
    for k, (px, py, r) in enumerate([(52, 56, 5), (47, 51, 4), (56, 49, 3)]): d.ellipse([px - r, py - r, px + r, py + r], fill=(210, 210, 214), outline=INK)
    bubble(d, (12, 3, 48, 15), ["NOT TODAY."], (20, 24), 6)
    return pn

def panel4():
    pn = Image.new("RGB", (PW, PH), (20, 26, 70)); d = ImageDraw.Draw(pn)
    for y in range(PH):                                               # space at the top, the atmosphere below
        t = y / PH; d.line([0, y, PW, y], fill=(int(20 + 120 * t * t), int(26 + 150 * t * t), int(70 + 150 * t)))
    r = np.random.default_rng(3)
    for _ in range(12): d.point((int(r.integers(0, PW)), int(r.integers(0, 28))), fill=(255, 255, 220))
    d.arc([-30, 58, 90, 120], 190, 350, fill=(120, 180, 230))
    put(pn, car(10, 160, 8, 40), 38, 4)
    for k in range(3): d.line([40 + k * 3, 17 + k * 3, 30 - k * 2, 38 + k * 3], fill=(255, 255, 255))
    put(pn, man("big", "throw", 27, -10), 4, 22)
    d = ImageDraw.Draw(pn)
    bubble(d, (22, 31, 56, 46), ["HA HA HA", "HA HA!"], (16, 50), 6)
    d.text((46, 6), "WHEEE", font=font(6), fill=(255, 255, 255), anchor="mm")
    return pn

def back():
    im = Image.new("RGB", (128, 188), (244, 226, 150)); d = ImageDraw.Draw(im)
    halftone(im, (232, 196, 90), 6, 1.2)
    d.rectangle([0, 0, 127, 17], fill=RED)
    text_out(d, (64, 9), "HOW IT WORKS!", fit(d, "HOW IT WORKS!", 108, 12), YEL, INK, 1)
    for n, (fn, (x, y)) in enumerate([(panel1, (4, 21)), (panel2, (66, 21)), (panel3, (4, 94)), (panel4, (66, 94))]):
        im.paste(fn(), (x, y)); d = ImageDraw.Draw(im)
        d.rectangle([x - 1, y - 1, x + PW, y + PH], outline=INK, width=1)
        d.rectangle([x, y, x + 8, y + 8], fill=INK); d.text((x + 4, y + 4), str(n + 1), font=font(7), fill=YEL, anchor="mm")
    d.text((64, 169), "NOT COVERED BY INSURANCE.", font=fit(d, "NOT COVERED BY INSURANCE.", 120, 8), fill=RED, anchor="mm")
    d.text((64, 178), "WARNING: MAY CAUSE EXTREME", font=fit(d, "WARNING: MAY CAUSE EXTREME", 120, 7), fill=DRED, anchor="mm")
    d.text((64, 185), "HANDSHAKES. NOT FOR ROBOTS.", font=fit(d, "HANDSHAKES. NOT FOR ROBOTS.", 120, 7), fill=DRED, anchor="mm")
    return im

def _vertical(text, size, fg, bg, h=188, w=48, outline=INK):
    tmp = Image.new("RGB", (h, w), bg); d = ImageDraw.Draw(tmp)
    text_out(d, (h // 2, w // 2), text, fit(d, text, h - 14, size), fg, outline, 1)
    return tmp.rotate(90, expand=True)

def side_left():
    im = _vertical("BEAT-EM'-UPS  ·  STRENGTH TABLETS", 14, YEL, RED); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 2, 187], fill=YEL); d.rectangle([45, 0, 47, 187], fill=YEL)
    return im

def side_right():
    im = Image.new("RGB", (48, 188), YEL); d = ImageDraw.Draw(im)
    halftone(im, (240, 150, 40), 6, 1.4)
    starburst(d, 24, 34, 21, 13, 9, RED, INK, 0.1); d.text((24, 34), "POW!", font=font(12), fill=YEL, anchor="mm")
    m = man("big", "flex", 44, -10); put(im, m, 24 - m.width // 2, 140 - m.height)
    d.rectangle([4, 150, 43, 184], fill=WHITE, outline=INK)
    d.text((24, 158), "50", font=font(13), fill=RED, anchor="mm"); d.text((24, 171), "TABLETS", font=fit(d, "TABLETS", 36, 8), fill=INK, anchor="mm")
    return im

def top():
    im = Image.new("RGB", (128, 48), RED); d = ImageDraw.Draw(im)
    d.rectangle([2, 2, 125, 45], outline=YEL)
    text_out(d, (64, 16), "BEAT-EM'-UPS", fit(d, "BEAT-EM'-UPS", 108, 17), YEL, INK, 1)
    d.line([8, 30, 120, 30], fill=DRED); d.text((64, 38), "▲ OPEN HERE ▲".replace("▲", "^"), font=font(8), fill=WHITE, anchor="mm")
    return im

def bottom():
    im = Image.new("RGB", (128, 48), KRAFT); d = ImageDraw.Draw(im)
    d.text((64, 14), "LOT 71", font=font(10), fill=(90, 60, 36), anchor="mm")
    d.text((64, 27), "BEST BEFORE: WHENEVER", font=fit(d, "BEST BEFORE: WHENEVER", 116, 8), fill=(90, 60, 36), anchor="mm")
    for x in range(16, 112, 3): d.line([x, 36, x, 44 if x % 2 else 42], fill=(70, 46, 30))
    return im

# ------------------------------------------------------------------ age it
def age(im, seed, crease=None, stain=None, scuff=1.0):
    a = np.asarray(im, float).copy(); H, W = a.shape[:2]
    r = np.random.default_rng(seed)
    a *= np.array((.97, .93, .84))                                  # yellowed
    yy, xx = np.mgrid[0:H, 0:W]
    edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    a[edge < 2] *= .82                                              # rubbed edges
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
        "front": age(front(), 1, ("h", 150), (66, 118, 7)),
        "back": age(back(), 2, ("v", 90)),
        "side_l": age(side_left(), 3, ("h", 120)),
        "side_r": age(side_right(), 4),
        "top": age(top(), 5, ("v", 70), scuff=1.4),
        "bottom": age(bottom(), 6, None, (22, 96, 9)),
    }

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    F = faces()
    for k, im in F.items(): im.save("%s/bu_%s.png" % (out, k))
    sheet = Image.new("RGB", (128 * 2 + 48 * 2 + 40, 188 + 48 + 30), (30, 28, 30))
    sheet.paste(F["front"], (8, 8)); sheet.paste(F["back"], (144, 8)); sheet.paste(F["side_l"], (280, 8)); sheet.paste(F["side_r"], (336, 8))
    sheet.paste(F["top"], (8, 206)); sheet.paste(F["bottom"], (144, 206))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save("%s/bu_sheet.png" % out)
