#!/usr/bin/env python3
"""A low-poly man in the chunky early-3D look, for the Beat-em'-ups box art.

Realistic proportions, no outlines: a blocky head with a photographed face on its front, a hat, a red tank top over a
flexed upper body, flat-shaded and rendered with propkit's software rasteriser (nearest texture sampling, no smoothing),
then keyed onto the box. The body is built from a few hundred triangles, like a game character of the time.

    figure_image("flex", (w, h))   the double-biceps pose, as an RGBA image
    figure_image("weak", (w, h))   the same man, thin and slumped, in a vest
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
    if shade is not None:
        a *= shade
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def _skin_tone():
    """The face's lit skin: the brighter half of the cheeks and forehead (not the whites of the eyes or the collar)."""
    if os.path.exists(HEAD):
        f = np.asarray(Image.open(HEAD).convert("RGB"), float)[8:44, 6:50].reshape(-1, 3)
        lum = f.sum(1); keep = f[(lum > np.percentile(lum, 50)) & (f[:, 0] < 210)]
        t = keep.mean(0) * 1.05
        return tuple(int(min(255, v)) for v in t)
    return (176, 122, 92)

def _mats(kind):
    skin = _skin_tone()
    sd = tuple(int(c * .78) for c in skin)
    tex = {}
    # skin: grain plus a soft top-to-bottom shading, so the arms read as muscle under the flat lighting
    yy = np.linspace(1.08, .86, 32)[:, None, None]
    tex["skin"] = Mat("Skin", "#ffffff", _noisy(skin, 1, 32, 16, yy), "matte")
    tex["skin_d"] = Mat("Skin shade", "#ffffff", _noisy(sd, 2, 32, 14), "matte")
    # the tank top: worn red cotton with fold lines
    fold = np.ones((32, 32, 1)); fold[:, ::7] *= .88; fold[::9] *= .94
    red = (196, 44, 36) if kind == "flex" else (230, 226, 214)
    tex["top"] = Mat("Tank top", "#ffffff", _noisy(red, 3, 32, 18, fold), "matte")
    tex["trunks"] = Mat("Trunks", "#ffffff", _noisy((52, 78, 150) if kind == "flex" else (96, 92, 84), 4, 32, 14), "matte")
    # the hat: pale grey felt, and a dark band
    tex["hat"] = Mat("Hat", "#ffffff", _noisy((198, 194, 186), 5, 32, 12), "matte")
    tex["band"] = Mat("Hat band", "#ffffff", _noisy((70, 64, 72), 6, 32, 8), "matte")
    # the face: the photographed texture on the head's front
    if os.path.exists(HEAD):
        from PIL import ImageDraw
        f = Image.open(HEAD).convert("RGB"); fd = ImageDraw.Draw(f); w, h = f.size
        fd.polygon([(0, int(h * .62)), (0, h), (int(w * .2), h)], fill=sd)            # the shirt collar beside the chin, painted over
        fd.polygon([(w, int(h * .62)), (w, h), (int(w * .8), h)], fill=sd)
        tex["face"] = Mat("Face", "#ffffff", f, "matte")
    else:
        tex["face"] = tex["skin"]
    tex["hair"] = Mat("Hair", "#ffffff", _noisy((176, 172, 166), 7, 32, 16), "matte")
    return tex

def _head(M, kind):
    P = []
    prof = [(-0.050, -0.096), (0.050, -0.096), (0.066, -0.040), (0.084, 0.070), (0.084, 0.118), (-0.084, 0.118), (-0.084, 0.070), (-0.066, -0.040)]
    P.append(extrude("Head", prof, 0.17, M["skin_d"], 0.012, 0.08))
    # the face photo on the front, a little proud of it
    P.append(card("Face", 0.156, 0.148, M["face"], 4, 4).at((0, -0.020, 0.0865)))
    for sgn in (-1, 1):                                                  # ears
        P.append(box("Ear %s" % ("L" if sgn < 0 else "R"), 0.014, 0.040, 0.026, M["skin_d"], 0.003, 0.05).at((sgn * 0.089, 0.008, 0.002)))
    P.append(box("Hair", 0.178, 0.050, 0.178, M["hair"], 0.01, 0.1).at((0, 0.040, -0.004)))
    # the hat: crown, band and a drooping brim
    P.append(lathe("Hat crown", [(0.0, 0.0), (0.088, 0.0), (0.086, 0.060), (0.074, 0.092), (0.0, 0.098)], 8, M["hat"], 'y', uvs=0.1).at((0, 0.074, 0.0)))
    P.append(lathe("Hat band", [(0.0905, 0.004), (0.0905, 0.030)], 8, M["band"], 'y', cap=False, uvs=0.1).at((0, 0.074, 0.0)))
    P.append(lathe("Hat brim", [(0.080, 0.006), (0.140, -0.012), (0.148, -0.006), (0.140, 0.000), (0.080, 0.012)], 8, M["hat"], 'y', uvs=0.1).at((0, 0.074, 0.004)))
    return P

def _limb(name, path, radii, mat, sides=6):
    return sweep(name, path, radii, mat, sides, 0.1, smooth=False, cap=True)

def _flex(M):
    P = []
    # torso: a V-taper, with a tank top over it
    body = [(-0.150, -0.30), (0.150, -0.30), (0.205, 0.10), (0.222, 0.19), (-0.222, 0.19), (-0.205, 0.10)]
    P.append(extrude("Torso", body, 0.17, M["skin"], 0.03, 0.1))
    top = [(-0.152, -0.24), (0.152, -0.24), (0.210, 0.05), (0.176, 0.196), (0.078, 0.196), (0.0, 0.070), (-0.078, 0.196), (-0.176, 0.196), (-0.210, 0.05)]
    P.append(extrude("Tank top", top, 0.184, M["top"], 0.025, 0.1))
    P.append(extrude("Trunks", [(-0.160, -0.44), (0.160, -0.44), (0.158, -0.22), (-0.158, -0.22)], 0.180, M["trunks"], 0.02, 0.1))
    P.append(extrude("Traps", [(-0.226, 0.150), (-0.062, 0.262), (0.062, 0.262), (0.226, 0.150), (0.226, 0.100), (-0.226, 0.100)], 0.120, M["skin"], 0.02, 0.1).at((0, 0, -0.01)))
    P.append(lathe("Neck", [(0.0, 0.0), (0.058, 0.0), (0.056, 0.080), (0.0, 0.080)], 6, M["skin_d"], 'y', uvs=0.1).at((0, 0.215, 0.0)))
    P.extend(h.at((0, 0, 0), (0, 0, 0), (1.25, 1.25, 1.25)).at((0, 0.366, 0.012)) for h in _head(M, "flex"))
    for sgn in (-1, 1):
        n = "L" if sgn < 0 else "R"
        sx = sgn * 0.225
        P.append(lathe("Shoulder " + n, [(0.0, -0.08), (0.075, -0.04), (0.082, 0.02), (0.0, 0.08)], 6, M["skin"], 'y', uvs=0.1).at((sx, 0.135, 0.0)))
        P.append(_limb("Upper arm " + n, [(sx, 0.135, 0.0), (sgn * 0.31, 0.125, 0.012), (sgn * 0.40, 0.108, 0.016), (sgn * 0.470, 0.100, 0.014)], [0.066, 0.072, 0.064, 0.052], M["skin"]))
        P.append(lathe("Bicep " + n, [(0.0, -0.075), (0.050, -0.045), (0.062, 0.0), (0.050, 0.045), (0.0, 0.075)], 6, M["skin"], 'x', uvs=0.1).at((0, 0, 0)).at((sgn * 0.35, 0.178, 0.014)))
        P.append(_limb("Forearm " + n, [(sgn * 0.470, 0.100, 0.014), (sgn * 0.488, 0.190, 0.026), (sgn * 0.502, 0.290, 0.040), (sgn * 0.508, 0.362, 0.046)], [0.056, 0.058, 0.044, 0.036], M["skin_d"]))
        P.append(box("Fist " + n, 0.074, 0.082, 0.080, M["skin"], 0.012, 0.08).at((sgn * 0.510, 0.420, 0.050)))
    return P

def _weak(M):
    P = []
    P.append(extrude("Torso", [(-0.110, -0.30), (0.110, -0.30), (0.135, 0.10), (0.150, 0.18), (-0.150, 0.18), (-0.135, 0.10)], 0.110, M["skin"], 0.02, 0.1))
    top = [(-0.115, -0.26), (0.115, -0.26), (0.140, 0.05), (0.118, 0.186), (0.062, 0.186), (0.0, 0.090), (-0.062, 0.186), (-0.118, 0.186), (-0.140, 0.05)]
    P.append(extrude("Vest", top, 0.122, M["top"], 0.02, 0.1))
    P.append(extrude("Trousers", [(-0.130, -0.46), (0.130, -0.46), (0.118, -0.22), (-0.118, -0.22)], 0.130, M["trunks"], 0.02, 0.1))
    P.append(lathe("Neck", [(0.0, 0.0), (0.040, 0.0), (0.038, 0.074), (0.0, 0.074)], 6, M["skin_d"], 'y', uvs=0.1).at((0, 0.190, 0.0)))
    P.extend(h.at((0, 0, 0), (0, 0, 0), (1.15, 1.15, 1.15)).at((0.0, 0.330, 0.030)) for h in _head(M, "weak"))
    for sgn in (-1, 1):
        n = "L" if sgn < 0 else "R"
        sx = sgn * 0.150
        P.append(_limb("Arm " + n, [(sx, 0.150, 0.0), (sgn * 0.185, 0.020, 0.012), (sgn * 0.200, -0.100, 0.030), (sgn * 0.205, -0.210, 0.052)], [0.036, 0.034, 0.030, 0.028], M["skin"]))
        P.append(box("Hand " + n, 0.040, 0.060, 0.044, M["skin"], 0.008, 0.08).at((sgn * 0.208, -0.250, 0.056)))
    return P

def figure_parts(kind):
    M = _mats(kind)
    return _flex(M) if kind == "flex" else _weak(M)

def figure_image(kind, size, yaw=-12, pitch=3, supersample=2):
    """The figure rendered on a flat key colour and cut out: an RGBA image of `size`, filling it as much as it can."""
    w, h = size
    parts = figure_parts(kind)
    allv = np.vstack([p.V for p in parts]); lo, hi = allv.min(0), allv.max(0); c = (lo + hi) / 2
    for p in parts: p.V = p.V - c
    # pick a scale so the figure's width and height both fit the target
    ext_w = (hi - lo)[0] * 1.06; ext_h = (hi - lo)[1] * 1.06
    W, H = w * supersample, h * supersample
    ext = max(ext_w * H / W, ext_h)
    im = render_preview(parts, "", (W, H), yaw, pitch, bg=KEY, ext=ext)
    a = np.asarray(im).astype(int)
    m = (np.abs(a - np.array(KEY)).sum(2) > 6)
    out = Image.fromarray(np.dstack([a.astype(np.uint8), (m * 255).astype(np.uint8)]), "RGBA")
    return out.resize((w, h), Image.LANCZOS)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for k, sz in (("flex", (240, 220)), ("weak", (140, 220))):
        figure_image(k, sz).save(os.path.join(out, "fig_%s.png" % k))
