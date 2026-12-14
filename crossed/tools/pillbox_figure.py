#!/usr/bin/env python3
"""The low-poly car for the Beat-em'-ups comic, and a small sprite renderer (the man is in pitchman_model.py).

A plain, unbranded family saloon, flat-shaded and rendered with propkit's software rasteriser (nearest texture sampling),
then keyed onto the box.

    car_sprite(ppm, yaw, pitch, roll)    the car as an RGBA image, ppm pixels per metre
"""
import math
import os
import numpy as np
from PIL import Image

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import Mat, extrude, lathe, sweep, box, card, merge, render_preview

HERE = os.path.dirname(os.path.abspath(__file__))
HEAD = os.path.join(HERE, "art_src", "beatemups_head.png")
KEY = (255, 0, 255)

def _noisy(base, seed, size=32, amt=14, shade=None):
    r = np.random.default_rng(seed)
    a = np.zeros((size, size, 3)); a[:] = base
    a += (r.random((size, size, 1)) - .5) * amt
    if shade is not None: a *= shade
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def _car_mats():
    body = _noisy((70, 140, 126), 11, 32, 18)
    dirt = np.ones((32, 32, 1)); dirt[26:] *= .82
    return {"body": Mat("Body", "#ffffff", Image.fromarray(np.clip(np.asarray(body, float) * dirt, 0, 255).astype(np.uint8)), "matte"),
            "glass": Mat("Glass", "#ffffff", _noisy((40, 52, 70), 12, 16, 10), "matte"),
            "tyre": Mat("Tyre", "#ffffff", _noisy((24, 24, 26), 13, 16, 8), "matte"),
            "hub": Mat("Hub", "#ffffff", _noisy((170, 172, 176), 14, 16, 10), "matte"),
            "lamp": Mat("Lamp", "#ffffff", _noisy((250, 232, 150), 15, 16, 8), "matte"),
            "tail": Mat("Tail lamp", "#ffffff", _noisy((200, 40, 36), 16, 16, 8), "matte"),
            "bumper": Mat("Bumper", "#ffffff", _noisy((120, 122, 126), 17, 16, 10), "matte")}

def car_parts(crumple=False):
    """A plain, unbranded family saloon, half scale (a little over two metres long), nose toward +X."""
    M = _car_mats(); P = []
    side = [(-1.02, 0.18), (1.02, 0.18), (1.06, 0.30), (0.98, 0.42), (0.52, 0.46), (0.36, 0.64), (-0.46, 0.64), (-0.66, 0.46), (-1.02, 0.42)]
    P.append(extrude("Body", side, 0.84, M["body"], 0.05, 0.4))
    glass = [(-0.40, 0.48), (-0.58, 0.48), (-0.42, 0.62), (0.30, 0.62), (0.44, 0.48)]
    P.append(extrude("Windows", glass, 0.86, M["glass"], 0.0, 0.4))
    P.append(box("Bumper F", 0.10, 0.10, 0.92, M["bumper"], 0.02, 0.2).at((1.07, 0.24, 0)))
    P.append(box("Bumper R", 0.10, 0.10, 0.92, M["bumper"], 0.02, 0.2).at((-1.07, 0.24, 0)))
    for z in (-0.28, 0.28):
        P.append(box("Lamp", 0.04, 0.07, 0.14, M["lamp"], 0.01, 0.2).at((1.065, 0.36, z)))
        P.append(box("Tail lamp", 0.04, 0.07, 0.14, M["tail"], 0.01, 0.2).at((-1.045, 0.36, z)))
    for x in (-0.64, 0.66):
        for z in (-0.40, 0.40):
            P.append(lathe("Tyre", [(0.0, -0.09), (0.19, -0.09), (0.20, -0.06), (0.20, 0.06), (0.19, 0.09), (0.0, 0.09)], 8, M["tyre"], 'z', uvs=0.2).at((x, 0.19, z)))
            P.append(lathe("Hub", [(0.0, 0.0), (0.10, 0.0), (0.10, 0.02), (0.0, 0.02)], 6, M["hub"], 'z', uvs=0.2).at((x, 0.19, z + (0.092 if z > 0 else -0.112))))
    return P

# ------------------------------------------------------------------ rendering to a sprite
def sprite(parts, ppm, yaw=-12, pitch=3, roll=0.0, supersample=2, canvas_m=1.9):
    """Render the parts at ppm pixels per metre onto a key colour, cut out, and crop to what's drawn: an RGBA image."""
    allv = np.vstack([p.V for p in parts]); lo, hi = allv.min(0), allv.max(0); c = (lo + hi) / 2
    for p in parts:
        p.V = p.V - c
        if roll: p.at((0, 0, 0), (0, 0, roll))
    n = int(canvas_m * ppm * supersample)
    im = render_preview(parts, "", (n, n), yaw, pitch, bg=KEY, ext=canvas_m)
    a = np.asarray(im).astype(int)
    m = (np.abs(a - np.array(KEY)).sum(2) > 6)
    out = Image.fromarray(np.dstack([a.astype(np.uint8), (m * 255).astype(np.uint8)]), "RGBA")
    out = out.resize((int(canvas_m * ppm), int(canvas_m * ppm)), Image.LANCZOS)
    bb = out.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    return out.crop(bb) if bb else out

def car_sprite(ppm, yaw=-35, pitch=8, roll=0.0):
    return sprite(car_parts(), ppm, yaw, pitch, roll)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    car_sprite(120).save(os.path.join(out, "car.png"))
