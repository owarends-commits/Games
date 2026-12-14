#!/usr/bin/env python3
"""Label art for the two new pill bottles, wrapped once round the bottle (the middle of the picture is the front):

  quet_label()   a plain, professional pharmacy label for the quetiapine bottle (all names and numbers are placeholders)
  elis_label()   Uncle Eli's Feel-Goods: a cartoon back-alley label, the man with his arms crossed on the front, before and after on the back
  tablet_tex()   the stamped yellow tablet

Nothing here is a real pharmacy, prescriber, patient or product; the slogans are original placeholders.
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pillbox_art as pa
import pitchman_model as pm
from pillbox_art import font, fit, text_out, starburst, ps1_look

INK = (28, 20, 22)

def _grain(im, seed, amt=7):
    a = np.asarray(im, float); r = np.random.default_rng(seed)
    a = a + (r.random(a.shape[:2])[..., None] - .5) * amt
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def _bold(d, xy, text, f, fill, anchor="mm"):
    x, y = xy
    d.text((x + 1, y), text, font=f, fill=fill, anchor=anchor); d.text((x, y), text, font=f, fill=fill, anchor=anchor)

# ------------------------------------------------------------------ quetiapine: the pharmacy label
def quet_label():
    W, H = 320, 116
    im = Image.new("RGB", (W, H), (247, 247, 243)); d = ImageDraw.Draw(im)
    NAVY = (26, 50, 98); GREY = (92, 96, 104)
    d.rectangle([0, 0, W, 17], fill=NAVY)
    _bold(d, (160, 9), "SAMPLE PHARMACY", font(10), (240, 244, 252))
    d.text((52, 9), "Rx", font=font(10), fill=(240, 244, 252), anchor="mm"); d.text((268, 9), "Rx", font=font(10), fill=(240, 244, 252), anchor="mm")
    # the middle (what faces the player): the drug and the instructions
    _bold(d, (160, 33), "QUETIAPINE", fit(d, "QUETIAPINE", 112, 17), INK)
    d.text((160, 48), "100 mg TABLETS", font=fit(d, "100 mg TABLETS", 112, 9), fill=INK, anchor="mm")
    d.line([100, 56, 220, 56], fill=GREY)
    rows = ["PATIENT:  NAME PLACEHOLDER", "PRESCRIBER:  PLACEHOLDER", "QTY: 30     REFILLS: 0", "TAKE AS DIRECTED BY YOUR DOCTOR.", "DATE FILLED: --/--/----"]
    for k, t in enumerate(rows):
        d.text((100, 66 + k * 9), t, font=fit(d, t, 122, 7), fill=INK, anchor="lm")
    d.rectangle([100, 108, 220, 112], fill=NAVY)
    # the left: the pharmacy's details; the right: the stickers
    for k, t in enumerate(["SAMPLE PHARMACY", "123 PLACEHOLDER ST.", "TEL: 000-000-0000", "Rx ONLY", "KEEP OUT OF REACH", "OF CHILDREN."]):
        d.text((10, 26 + k * 10), t, font=fit(d, t, 80, 7), fill=GREY, anchor="lm")
    d.rectangle([234, 22, 310, 52], fill=(250, 222, 70), outline=INK)
    for k, t in enumerate(["MAY CAUSE", "DROWSINESS.", "ALCOHOL MAY", "INTENSIFY THIS", "EFFECT."]):
        d.text((272, 28 + k * 5.4), t, font=font(5), fill=INK, anchor="mm")
    d.rectangle([236, 56, 308, 70], fill=(240, 150, 60), outline=INK)
    d.text((272, 63), "TAKE AS DIRECTED", font=font(6), fill=INK, anchor="mm")
    d.text((272, 88), "DISCARD AFTER:", font=font(6), fill=GREY, anchor="mm"); d.text((272, 97), "--/--/----", font=font(7), fill=GREY, anchor="mm")
    return _grain(im, 81)

# ------------------------------------------------------------------ Uncle Eli's Feel-Goods
def elis_label():
    W, H = 320, 110
    CREAM = (216, 190, 120); RED = (176, 32, 30); PURPLE = (62, 34, 86)
    im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.asarray(im, float)
    a *= (1 - 0.10 * np.sin(xx / 17.0 + yy / 29.0) ** 2)[..., None]          # a mottled, grimy paper
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    # the front (centre): the title, the man, a strip underneath
    d.rectangle([92, 0, 228, 31], fill=RED)
    text_out(d, (160, 9), "UNCLE ELI'S", fit(d, "UNCLE ELI'S", 124, 17), (255, 232, 120), INK, 1)
    text_out(d, (160, 24), "FEEL-GOODS", fit(d, "FEEL-GOODS", 124, 15), (255, 255, 235), INK, 1)
    man = pm.shot("eli_crossed", 130, 0, 3, head_scale=1.3)
    man = pa.dith(man, 14, 4)
    keep = int(man.height * 0.46)                                              # head and chest
    bust = man.crop((0, 0, man.width, keep))
    scale = 70.0 / bust.height
    bust = bust.resize((int(bust.width * scale), 72), Image.LANCZOS)
    im.paste(bust.convert("RGB"), (160 - bust.width // 2, 33), bust.getchannel("A"))
    d.rectangle([92, 100, 228, 110], fill=INK)
    d.text((160, 105), "BACK-ALLEY RELIEF", font=fit(d, "BACK-ALLEY RELIEF", 120, 7), fill=(255, 232, 120), anchor="mm")
    # the back wraps across the left and right edges: sad, an arrow, happy
    sad = pa.dith(pm.head_shot("eli", "sad", 230, 0, 0, 14), 14, 4); happy = pa.dith(pm.head_shot("eli", "happy", 230, 0, 0, -6), 14, 4)
    sad.thumbnail((56, 70)); happy.thumbnail((56, 70))
    full = np.asarray(im).copy()
    br = np.roll(np.asarray(_back_unrolled(sad, happy, W, H, PURPLE)), W // 2, axis=1)       # the panel's middle goes to the seam
    mask = np.zeros((H, W), bool); mask[:, :68] = True; mask[:, W - 68:] = True      # the back's share of the circumference
    full[mask] = br[mask]
    return _grain(Image.fromarray(full), 82)

def _back_unrolled(sad, happy, W, H, PURPLE):
    """The before/after panel drawn with its middle at x = W/2, ready to be rolled to the seam."""
    back = Image.new("RGB", (W, H), PURPLE); bd = ImageDraw.Draw(back); cx = W // 2
    bd.rectangle([cx - 66, 2, cx + 66, H - 3], outline=(250, 214, 60), width=1)
    back.paste(sad.convert("RGB"), (cx - 38 - sad.width // 2, 24), sad.getchannel("A"))
    back.paste(happy.convert("RGB"), (cx + 38 - happy.width // 2, 24), happy.getchannel("A"))
    bd.polygon([(cx - 13, 52), (cx + 2, 52), (cx + 2, 44), (cx + 15, 56), (cx + 2, 68), (cx + 2, 60), (cx - 13, 60)], fill=(255, 214, 20), outline=INK)
    text_out(bd, (cx - 38, 14), "BEFORE", font(8), (240, 236, 220), INK, 1); text_out(bd, (cx + 38, 14), "AFTER", font(8), (255, 232, 120), INK, 1)
    for k, t in enumerate(["NO REFUNDS. NO QUESTIONS.", "MAY DIM THE LIGHTS. AND THE PAIN."]):
        text_out(bd, (cx, 92 + k * 9), t, fit(bd, t, 124, 7), (255, 232, 120), INK, 1)
    return back

# ------------------------------------------------------------------ the tablet
def tablet_tex():
    im = Image.new("RGB", (32, 32), (238, 214, 124)); d = ImageDraw.Draw(im)
    d.text((16, 16), "261", font=font(10), fill=(190, 158, 64), anchor="mm")
    d.text((15, 15), "261", font=font(10), fill=(252, 238, 170), anchor="mm")
    return _grain(im, 83, 6)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for n, f in (("quet_label", quet_label), ("elis_label", elis_label), ("tablet", tablet_tex)):
        f().save(os.path.join(out, n + ".png"))
