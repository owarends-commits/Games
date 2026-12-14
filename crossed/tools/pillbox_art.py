#!/usr/bin/env python3
"""The box art for the Beat-em'-ups pill box: retro cartoon advertising, drawn small (PS1 texture size), aged.

Six faces, each its own texture so the art can be swapped face by face (the model has one part per face):
  front / back 128 x 188, left / right 48 x 188, top / bottom 128 x 48   (a 6.4 x 9.4 x 2.4 cm carton)

Every slogan and character here is an original placeholder for the product, not story content.
"""
import math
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

# ------------------------------------------------------------------ the characters
def brute(d, cx, cy, s=1.0, punch=True):
    """The box's mascot: a huge-jawed cartoon bruiser in a red tank top, one fist coming out of the picture."""
    k = lambda v: v * s
    d.rectangle([cx - k(14), cy + k(26), cx + k(14), cy + k(50)], fill=BLUE, outline=INK)                       # trousers
    d.line([cx, cy + k(34), cx, cy + k(50)], fill=INK)
    d.polygon([(cx - k(26), cy - k(2)), (cx + k(26), cy - k(2)), (cx + k(14), cy + k(30)), (cx - k(14), cy + k(30))], fill=RED, outline=INK)  # tank top
    d.ellipse([cx - k(34), cy - k(8), cx - k(12), cy + k(14)], fill=SKIN, outline=INK)                          # back arm, flexed
    d.ellipse([cx - k(44), cy - k(26), cx - k(30), cy - k(8)], fill=SKIN, outline=INK)
    d.arc([cx - k(36), cy - k(6), cx - k(18), cy + k(8)], 200, 330, fill=SKIN_D)
    d.rectangle([cx - k(6), cy - k(10), cx + k(6), cy - k(2)], fill=SKIN, outline=INK)                          # neck
    d.ellipse([cx - k(15), cy - k(34), cx + k(15), cy - k(6)], fill=SKIN, outline=INK)                          # head
    d.rectangle([cx - k(10), cy - k(14), cx + k(10), cy - k(6)], fill=SKIN, outline=None)                       # the jaw
    d.polygon([(cx - k(11), cy - k(36)), (cx - k(4), cy - k(44)), (cx + k(2), cy - k(36)), (cx + k(9), cy - k(43)), (cx + k(13), cy - k(34))], fill=INK)  # hair
    d.line([cx - k(10), cy - k(24), cx - k(3), cy - k(21)], fill=INK, width=max(1, int(k(1.6))))                # brows
    d.line([cx + k(10), cy - k(24), cx + k(3), cy - k(21)], fill=INK, width=max(1, int(k(1.6))))
    d.ellipse([cx - k(8), cy - k(21), cx - k(4), cy - k(17)], fill=INK); d.ellipse([cx + k(4), cy - k(21), cx + k(8), cy - k(17)], fill=INK)
    d.rectangle([cx - k(8), cy - k(13), cx + k(8), cy - k(9)], fill=WHITE, outline=INK)                          # clenched grin
    d.line([cx - k(3), cy - k(13), cx - k(3), cy - k(9)], fill=INK); d.line([cx + k(3), cy - k(13), cx + k(3), cy - k(9)], fill=INK)
    if punch:                                                                                                    # the fist out of the picture
        fx, fy, fr = cx + k(32), cy + k(2), k(15)
        for i, dy in enumerate((-9, 0, 9)):
            d.line([fx + fr + 3, fy + k(dy), fx + fr + 14, fy + k(dy)], fill=INK, width=1)
        d.ellipse([fx - fr, fy - fr, fx + fr, fy + fr], fill=SKIN, outline=INK)
        for i in (-1, 0, 1): d.line([fx - fr * .1 + i * fr * .38, fy - fr * .7, fx - fr * .1 + i * fr * .38, fy - fr * .15], fill=SKIN_D)
        d.rectangle([fx - fr - k(10), fy - k(7), fx - fr + 2, fy + k(7)], fill=SKIN, outline=INK)

def weakling(d, cx, cy, s=1.0):
    """The 'before' guy: noodle arms, a sad moustache, trousers hitched too high."""
    k = lambda v: v * s
    d.line([cx - k(2), cy + k(14), cx - k(5), cy + k(40)], fill=INK, width=2); d.line([cx + k(2), cy + k(14), cx + k(5), cy + k(40)], fill=INK, width=2)
    d.rectangle([cx - k(7), cy - k(2), cx + k(7), cy + k(16)], fill=WHITE, outline=INK)
    d.line([cx - k(7), cy], fill=INK); d.line([cx - k(7), cy + k(1), cx - k(18), cy + k(12)], fill=INK, width=1); d.line([cx + k(7), cy + k(1), cx + k(18), cy + k(14)], fill=INK, width=1)
    d.ellipse([cx - k(8), cy - k(18), cx + k(8), cy - k(2)], fill=SKIN, outline=INK)
    d.line([cx - k(5), cy - k(11), cx - k(2), cy - k(11)], fill=INK); d.line([cx + k(5), cy - k(11), cx + k(2), cy - k(11)], fill=INK)
    d.line([cx - k(4), cy - k(6), cx + k(4), cy - k(6)], fill=INK); d.line([cx - k(5), cy - k(5), cx - k(3), cy - k(6)], fill=INK)

def pill(d, cx, cy, r=7, ang=30):
    a = math.radians(ang); dx, dy = math.cos(a) * r, math.sin(a) * r
    d.ellipse([cx - dx - r * .5, cy - dy - r * .5, cx - dx + r * .5, cy - dy + r * .5], fill=RED, outline=INK)
    d.ellipse([cx + dx - r * .5, cy + dy - r * .5, cx + dx + r * .5, cy + dy + r * .5], fill=WHITE, outline=INK)
    d.line([cx - dx, cy - dy, cx + dx, cy + dy], fill=INK, width=int(r))
    d.line([cx - dx, cy - dy, cx + dx, cy + dy], fill=(236, 60, 44), width=max(1, int(r) - 2))

# ------------------------------------------------------------------ the faces
def front():
    im = Image.new("RGB", (128, 188), YEL); d = ImageDraw.Draw(im)
    halftone(im, (240, 150, 40), 6, 1.5, 50)
    d.rectangle([0, 0, 127, 49], fill=RED); d.rectangle([3, 3, 124, 46], outline=YEL, width=1)
    text_out(d, (64, 17), "BEAT-EM'-UPS", fit(d, "BEAT-EM'-UPS", 112, 20), YEL, INK, 1)
    d.rectangle([8, 31, 119, 43], fill=WHITE, outline=INK)
    d.text((64, 37), "STRENGTH TABLETS", font=fit(d, "STRENGTH TABLETS", 106, 9), fill=INK, anchor="mm")
    starburst(d, 108, 66, 17, 11, 9, (255, 250, 120), INK, 0.2)
    d.text((108, 61), "NEW!", font=font(8), fill=RED, anchor="mm"); d.text((108, 71), "2x POW", font=font(7), fill=INK, anchor="mm")
    brute(d, 46, 112, 1.05)
    bubble(d, (60, 56, 100, 86), ["ONE PILL,", "ONE POW!"], (68, 96), 8)
    d.rectangle([0, 160, 127, 187], fill=DRED); d.line([0, 160, 127, 160], fill=YEL)
    d.text((64, 169), "TURNS NOODLE ARMS INTO", font=fit(d, "TURNS NOODLE ARMS INTO", 118, 8), fill=YEL, anchor="mm")
    text_out(d, (64, 180), "WRECKING BALLS!", fit(d, "WRECKING BALLS!", 112, 12), WHITE, INK, 1)
    return im

def back():
    im = Image.new("RGB", (128, 188), (244, 226, 150)); d = ImageDraw.Draw(im)
    halftone(im, (232, 196, 90), 6, 1.2)
    d.rectangle([0, 0, 127, 24], fill=RED)
    text_out(d, (64, 12), "HOW IT WORKS!", fit(d, "HOW IT WORKS!", 110, 14), YEL, INK, 1)
    panels = [(28, "1. YOU", "SIGH."), (72, "2. GULP", "GULP!"), (116, "3. THE REST", "POW!")]
    for k, (y, cap, say) in enumerate(panels):
        d.rectangle([8, y - 2, 119, y + 39], fill=(255, 250, 226), outline=INK, width=1)
        d.rectangle([8, y - 2, 40, y + 7], fill=INK); d.text((24, y + 2), cap, font=fit(d, cap, 30, 7), fill=YEL, anchor="mm")
        if k == 0:
            weakling(d, 40, y + 24, .95); bubble(d, (66, y + 6, 112, y + 22), [say], (52, y + 22), 8)
        elif k == 1:
            pill(d, 60, y + 24, 12, 25); starburst(d, 96, y + 22, 13, 8, 8, (255, 250, 120), INK, 0.1)
            d.text((96, y + 22), say, font=font(8), fill=RED, anchor="mm")
        else:
            brute(d, 46, y + 22, .5, punch=False)
            d.rectangle([70, y + 2, 114, y + 14], fill=BLUE, outline=INK); d.ellipse([76, y + 11, 84, y + 19], fill=INK); d.ellipse([100, y + 11, 108, y + 19], fill=INK)
            d.line([60, y + 14, 74, y + 10], fill=INK); starburst(d, 98, y + 30, 10, 6, 8, (255, 250, 120), INK, 0.3)
            d.text((98, y + 30), say, font=font(7), fill=RED, anchor="mm")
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
    brute(d, 24, 110, .55, punch=False)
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
        "front": age(front(), 1, ("h", 150), (140, 114, 8)),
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
