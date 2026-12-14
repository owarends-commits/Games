#!/usr/bin/env python3
"""The box art for the Beat-em'-ups pill box: retro cartoon advertising, drawn small (PS1 texture size), aged.

Six faces, each its own texture so the art can be swapped face by face (the model has one part per face):
  front / back 128 x 188, left / right 48 x 188, top / bottom 128 x 48   (a 6.4 x 9.4 x 2.4 cm carton)

Every slogan and character here is an original placeholder for the product, not story content.
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FACE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art_src", "beatemups_face.png")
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
# ------------------------------------------------------------------ the pitchman: an original flexing character, drawn low-poly and dithered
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

def _blob(d, box, lit, dark, off=(-2, -2), outline=INK):
    x0, y0, x1, y1 = box
    d.ellipse(box, fill=dark, outline=outline)
    d.ellipse([x0 + 2 + max(0, off[0] * -1) * 0, y0 + 1, x1 - 3, y1 - 3], fill=lit)

def pitchman(d, cx, cy, skin=(228, 168, 112), head=True):
    """A bald, moustached pitchman in a red tank top doing a double-biceps flex. cy is the centre of the head."""
    TAN = tuple(skin); TAN_D = tuple(int(c * .74) for c in skin); TAN_L = tuple(min(255, int(c * 1.18)) for c in skin)
    # legs / trunks (cut off by the banner)
    d.polygon([(cx - 26, cy + 64), (cx + 26, cy + 64), (cx + 30, cy + 90), (cx - 30, cy + 90)], fill=BLUE, outline=INK)
    # torso: a tank top over a barrel chest
    d.polygon([(cx - 36, cy + 18), (cx + 36, cy + 18), (cx + 24, cy + 66), (cx - 24, cy + 66)], fill=RED, outline=INK)
    d.polygon([(cx - 36, cy + 18), (cx - 10, cy + 18), (cx - 4, cy + 66), (cx - 24, cy + 66)], fill=(232, 70, 50))
    d.polygon([(cx - 14, cy + 18), (cx + 14, cy + 18), (cx + 8, cy + 36), (cx - 8, cy + 36)], fill=TAN, outline=INK)     # the chest in the neckline
    d.line([cx, cy + 18, cx, cy + 36], fill=TAN_D)
    # both arms: upper arm out, forearm up, a big bicep
    for sgn in (-1, 1):
        sx = cx + sgn * 34
        d.polygon([(sx, cy + 18), (sx + sgn * 20, cy + 24), (sx + sgn * 24, cy + 40), (sx, cy + 36)], fill=TAN, outline=INK)   # upper arm
        _blob(d, [sx + sgn * 14 - 11, cy + 8, sx + sgn * 14 + 11, cy + 32], TAN_L, TAN)                                       # the bicep, huge
        d.polygon([(sx + sgn * 18, cy + 36), (sx + sgn * 40, cy + 34), (sx + sgn * 40, cy + 6), (sx + sgn * 24, cy + 6)], fill=TAN, outline=INK)  # forearm
        d.polygon([(sx + sgn * 40, cy + 34), (sx + sgn * 40, cy + 6), (sx + sgn * 34, cy + 6), (sx + sgn * 34, cy + 34)], fill=TAN_D)
        fx = sx + sgn * 32
        d.rounded_rectangle([fx - 8, cy - 8, fx + 8, cy + 8], radius=3, fill=TAN_L, outline=INK)                              # the fist
        for k in (-4, 0, 4): d.line([fx + k, cy - 7, fx + k, cy - 1], fill=TAN_D)
    # neck and head
    if not head:
        d.rectangle([cx - 10, cy + 8, cx + 10, cy + 22], fill=TAN_D, outline=INK)
        return
    d.rectangle([cx - 9, cy + 10, cx + 9, cy + 22], fill=TAN_D, outline=INK)
    d.polygon([(cx - 18, cy - 2), (cx - 13, cy + 16), (cx + 13, cy + 16), (cx + 18, cy - 2)], fill=TAN, outline=None)       # the jaw
    d.ellipse([cx - 19, cy - 26, cx + 19, cy + 12], fill=TAN, outline=INK)
    d.ellipse([cx - 14, cy - 24, cx + 12, cy + 4], fill=TAN_L)                                                           # the shine on a bald head
    d.polygon([(cx - 19, cy - 8), (cx - 16, cy + 8), (cx - 10, cy + 14), (cx - 10, cy - 2)], fill=TAN_D)                  # the shaded cheek
    d.ellipse([cx - 22, cy - 6, cx - 17, cy + 4], fill=TAN_D, outline=INK); d.ellipse([cx + 17, cy - 6, cx + 22, cy + 4], fill=TAN_D, outline=INK)  # ears
    # a heavy brow, small hard eyes
    d.line([cx - 14, cy - 8, cx - 3, cy - 5], fill=INK, width=3); d.line([cx + 14, cy - 8, cx + 3, cy - 5], fill=INK, width=3)
    d.ellipse([cx - 11, cy - 4, cx - 6, cy + 1], fill=WHITE, outline=INK); d.ellipse([cx + 6, cy - 4, cx + 11, cy + 1], fill=WHITE, outline=INK)
    d.rectangle([cx - 9, cy - 3, cx - 7, cy], fill=INK); d.rectangle([cx + 7, cy - 3, cx + 9, cy], fill=INK)
    d.line([cx, cy - 1, cx - 2, cy + 6], fill=TAN_D); d.line([cx - 2, cy + 6, cx + 2, cy + 6], fill=TAN_D)                  # the nose
    # the moustache and the grin
    d.polygon([(cx - 15, cy + 5), (cx - 2, cy + 3), (cx + 2, cy + 3), (cx + 15, cy + 5), (cx + 20, cy + 9), (cx + 10, cy + 9), (cx, cy + 7), (cx - 10, cy + 9), (cx - 20, cy + 9)], fill=(40, 26, 22), outline=INK)
    d.rectangle([cx - 11, cy + 9, cx + 11, cy + 15], fill=WHITE, outline=INK)
    for k in range(-8, 9, 4): d.line([cx + k, cy + 9, cx + k, cy + 15], fill=(190, 186, 170))
    d.line([cx - 11, cy + 12, cx + 11, cy + 12], fill=(190, 186, 170))

def front():
    im = Image.new("RGB", (128, 188), YEL); d = ImageDraw.Draw(im)
    halftone(im, (240, 150, 40), 6, 1.5, 50)
    # a sunburst behind the pitchman
    for k in range(18):
        a0 = math.pi * 2 * k / 18; a1 = a0 + math.pi / 18
        d.polygon([(64, 112), (64 + 120 * math.cos(a0), 112 + 120 * math.sin(a0)), (64 + 120 * math.cos(a1), 112 + 120 * math.sin(a1))], fill=(252, 226, 90) if k % 2 else (244, 186, 40))
    fig = Image.new("RGB", (128, 188), (0, 0, 0))
    if os.path.exists(FACE):                             # the photographed face, shrunk to a texture and set on a low-poly body
        face = Image.open(FACE).convert("RGBA")
        fa = np.asarray(face, float); sel = fa[16:34, 12:28]
        skin = tuple(int(min(255, v * 1.3)) for v in np.median(sel[..., :3].reshape(-1, 3), 0))
        big = Image.new("RGB", (200, 200), (0, 0, 0))
        pitchman(ImageDraw.Draw(big), 100, 100, skin, head=False)
        sc = 0.74; body = big.resize((int(200 * sc), int(200 * sc)), Image.NEAREST)
        cy = 99
        fig.paste(body, (64 - int(100 * sc), cy - int(100 * sc)), Image.fromarray(((np.asarray(body).sum(2) > 0) * 255).astype(np.uint8)))
        hw, hh = int(face.width * 1.2), int(face.height * 1.2)
        head = face.resize((hw, hh), Image.NEAREST)
        chin = cy + int(14 * sc) + 2
        fig.paste(head.convert("RGB"), (64 - hw // 2, chin - int(hh * 0.915)), head.getchannel("A"))
    else:
        pitchman(ImageDraw.Draw(fig), 64, 88)
    m = np.asarray(fig).sum(2) > 0                       # everything the figure drew
    fig = ps1_look(fig, (0, 52, 128, 160), 8, 8)
    im.paste(fig, (0, 0), Image.fromarray((m * 255).astype(np.uint8)))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 127, 49], fill=RED); d.rectangle([3, 3, 124, 46], outline=YEL, width=1)
    text_out(d, (64, 17), "BEAT-EM'-UPS", fit(d, "BEAT-EM'-UPS", 112, 20), YEL, INK, 1)
    d.rectangle([8, 31, 119, 43], fill=WHITE, outline=INK)
    d.text((64, 37), "STRENGTH TABLETS", font=fit(d, "STRENGTH TABLETS", 106, 9), fill=INK, anchor="mm")
    starburst(d, 20, 70, 17, 11, 9, (255, 250, 120), INK, 0.2)
    d.text((20, 65), "NEW!", font=font(8), fill=RED, anchor="mm"); d.text((20, 75), "2x POW", font=font(7), fill=INK, anchor="mm")
    bubble(d, (88, 56, 125, 84), ["ONE PILL,", "ONE POW!"], (96, 100), 7)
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
