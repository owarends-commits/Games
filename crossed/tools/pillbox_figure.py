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
    tex["tablet"] = Mat("Tablet", "#ffffff", _noisy((214, 60, 44), 8, 16, 10), "glossy")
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

# ------------------------------------------------------------------ poses
# Arm paths, shoulder to hand, for a man facing +Z (x is his right, toward the viewer's left when seen from the front).
def _arm(M, sgn, path_up, path_fore, r_up, r_fore, fist, big=True, bicep=None):
    n = "L" if sgn < 0 else "R"
    pu = [(sgn * x, y, z) for x, y, z in path_up]; pf = [(sgn * x, y, z) for x, y, z in path_fore]
    P = [_limb("Upper arm " + n, pu, r_up, M["skin"]), _limb("Forearm " + n, pf, r_fore, M["skin_d"])]
    if bicep:
        bx, by, bz = bicep
        P.append(lathe("Bicep " + n, [(0.0, -0.075), (0.050, -0.045), (0.062, 0.0), (0.050, 0.045), (0.0, 0.075)], 6, M["skin"], 'x', uvs=0.1).at((sgn * bx, by, bz)))
    fx, fy, fz, sx, sy, sz = fist
    P.append(box("Hand " + n, sx, sy, sz, M["skin"], 0.010, 0.08).at((sgn * fx, fy, fz)))
    return P

BIG_POSES = {
    # both biceps flexed beside the head
    "flex": lambda M, sgn: _arm(M, sgn, [(0.225, 0.135, 0.0), (0.31, 0.125, 0.012), (0.40, 0.108, 0.016), (0.470, 0.100, 0.014)],
                                 [(0.470, 0.100, 0.014), (0.488, 0.190, 0.026), (0.502, 0.290, 0.040), (0.508, 0.362, 0.046)],
                                 [0.066, 0.072, 0.064, 0.052], [0.056, 0.058, 0.044, 0.036], (0.510, 0.420, 0.050, 0.074, 0.082, 0.080), bicep=(0.35, 0.178, 0.014)),
    # standing tall, arms held out from the sides, lats flared
    "stand": lambda M, sgn: _arm(M, sgn, [(0.225, 0.135, 0.0), (0.285, 0.050, 0.012), (0.335, -0.040, 0.020), (0.362, -0.120, 0.030)],
                                  [(0.362, -0.120, 0.030), (0.372, -0.200, 0.040), (0.378, -0.290, 0.052), (0.378, -0.350, 0.060)],
                                  [0.070, 0.074, 0.066, 0.056], [0.058, 0.056, 0.046, 0.040], (0.380, -0.395, 0.062, 0.070, 0.074, 0.076), bicep=(0.30, 0.040, 0.026)),
    # one arm straight out, an open hand held up to stop a car; the other fist on the hip
    "stop": lambda M, sgn: (_arm(M, 1, [(0.225, 0.135, 0.0), (0.36, 0.150, 0.015), (0.50, 0.160, 0.020), (0.600, 0.160, 0.020)],
                                  [(0.600, 0.160, 0.020), (0.650, 0.160, 0.025), (0.700, 0.158, 0.030), (0.740, 0.156, 0.030)],
                                  [0.070, 0.074, 0.066, 0.058], [0.056, 0.052, 0.046, 0.040], (0.780, 0.156, 0.032, 0.036, 0.120, 0.110), bicep=(0.34, 0.208, 0.016))
                            if sgn > 0 else
                            _arm(M, -1, [(0.225, 0.135, 0.0), (0.285, 0.050, 0.020), (0.320, -0.040, 0.040), (0.290, -0.120, 0.060)],
                                 [(0.290, -0.120, 0.060), (0.230, -0.170, 0.080), (0.200, -0.200, 0.090), (0.190, -0.220, 0.092)],
                                 [0.070, 0.074, 0.066, 0.058], [0.058, 0.056, 0.046, 0.040], (0.190, -0.250, 0.094, 0.074, 0.074, 0.076), bicep=(0.30, 0.040, 0.026))),
    # both arms straight up, hands under something heavy
    "throw": lambda M, sgn: _arm(M, sgn, [(0.225, 0.135, 0.0), (0.285, 0.230, 0.012), (0.315, 0.340, 0.016), (0.325, 0.440, 0.016)],
                                  [(0.325, 0.440, 0.016), (0.322, 0.520, 0.020), (0.310, 0.600, 0.022), (0.300, 0.650, 0.022)],
                                  [0.070, 0.074, 0.066, 0.056], [0.056, 0.056, 0.046, 0.040], (0.296, 0.700, 0.024, 0.080, 0.070, 0.080), bicep=(0.30, 0.300, 0.018)),
}

OLD_POSES = {
    # arms hanging forward, a little bent
    "hunch": lambda M, sgn: _arm(M, sgn, [(0.150, 0.150, 0.0), (0.185, 0.020, 0.020), (0.196, -0.100, 0.050), (0.200, -0.190, 0.085)],
                                  [(0.200, -0.190, 0.085), (0.204, -0.230, 0.100), (0.206, -0.265, 0.112), (0.206, -0.285, 0.118)],
                                  [0.036, 0.034, 0.030, 0.028], [0.030, 0.028, 0.026, 0.024], (0.208, -0.320, 0.122, 0.040, 0.060, 0.044)),
    # both hands up, palms out, bracing
    "scared": lambda M, sgn: _arm(M, sgn, [(0.150, 0.150, 0.0), (0.215, 0.100, 0.040), (0.255, 0.040, 0.075), (0.270, 0.000, 0.090)],
                                   [(0.270, 0.000, 0.090), (0.285, 0.080, 0.120), (0.295, 0.180, 0.150), (0.298, 0.240, 0.160)],
                                   [0.036, 0.034, 0.030, 0.028], [0.030, 0.030, 0.026, 0.024], (0.300, 0.290, 0.164, 0.060, 0.070, 0.030)),
    # the right hand up at the mouth with a tablet, the left hanging
    "pill": lambda M, sgn: (_arm(M, 1, [(0.150, 0.150, 0.0), (0.190, 0.060, 0.050), (0.180, -0.020, 0.100), (0.150, -0.040, 0.130)],
                                  [(0.150, -0.040, 0.130), (0.120, 0.060, 0.170), (0.080, 0.180, 0.200), (0.050, 0.250, 0.210)],
                                  [0.036, 0.034, 0.030, 0.028], [0.030, 0.028, 0.026, 0.024], (0.046, 0.285, 0.216, 0.044, 0.044, 0.044))
                            if sgn > 0 else OLD_POSES_HANG(M, sgn)),
}

def OLD_POSES_HANG(M, sgn):
    return _arm(M, sgn, [(0.150, 0.150, 0.0), (0.185, 0.020, 0.020), (0.196, -0.100, 0.050), (0.200, -0.190, 0.085)],
                [(0.200, -0.190, 0.085), (0.204, -0.230, 0.100), (0.206, -0.265, 0.112), (0.206, -0.285, 0.118)],
                [0.036, 0.034, 0.030, 0.028], [0.030, 0.028, 0.026, 0.024], (0.208, -0.320, 0.122, 0.040, 0.060, 0.044))

def _pivot(parts, deg, pivot):
    px, py, pz = pivot
    for q in parts:
        q.at((-px, -py, -pz)); q.at((0, 0, 0), (deg, 0, 0)); q.at((px, py, pz))
    return parts

def man_parts(kind, pose, head_scale=1.45):
    """kind 'big': the muscular man; kind 'old': the same man, thin and bent. pose picks the arms (see the two tables)."""
    M = _mats("flex" if kind == "big" else "weak")
    P = []
    if kind == "big":
        body = [(-0.150, -0.30), (0.150, -0.30), (0.205, 0.10), (0.222, 0.19), (-0.222, 0.19), (-0.205, 0.10)]
        P.append(extrude("Torso", body, 0.17, M["skin"], 0.03, 0.1))
        top = [(-0.152, -0.24), (0.152, -0.24), (0.210, 0.05), (0.176, 0.196), (0.078, 0.196), (0.0, 0.070), (-0.078, 0.196), (-0.176, 0.196), (-0.210, 0.05)]
        P.append(extrude("Tank top", top, 0.184, M["top"], 0.025, 0.1))
        P.append(extrude("Trunks", [(-0.160, -0.44), (0.160, -0.44), (0.158, -0.22), (-0.158, -0.22)], 0.180, M["trunks"], 0.02, 0.1))
        P.append(extrude("Traps", [(-0.226, 0.150), (-0.062, 0.262), (0.062, 0.262), (0.226, 0.150), (0.226, 0.100), (-0.226, 0.100)], 0.120, M["skin"], 0.02, 0.1).at((0, 0, -0.01)))
        P.append(lathe("Neck", [(0.0, 0.0), (0.058, 0.0), (0.056, 0.080), (0.0, 0.080)], 6, M["skin_d"], 'y', uvs=0.1).at((0, 0.215, 0.0)))
        hs = head_scale; P.extend(h.at((0, 0, 0), (0, 0, 0), (hs, hs, hs)).at((0, 0.215 + 0.080 + 0.098 * hs, 0.012)) for h in _head(M, "flex"))
        for sgn in (-1, 1):
            P.append(lathe("Shoulder " + ("L" if sgn < 0 else "R"), [(0.0, -0.08), (0.075, -0.04), (0.082, 0.02), (0.0, 0.08)], 6, M["skin"], 'y', uvs=0.1).at((sgn * 0.225, 0.135, 0.0)))
            P.extend(BIG_POSES[pose](M, sgn))
        # the legs, so a full-length view stands on something
        for sgn in (-1, 1):
            P.append(box("Leg " + ("L" if sgn < 0 else "R"), 0.120, 0.220, 0.130, M["skin"], 0.015, 0.1).at((sgn * 0.080, -0.550, 0.0)))
        return P
    # the old man: thin, with a vest, trousers hitched up, and the upper body bent forward from the hips
    upper = []
    upper.append(extrude("Torso", [(-0.105, -0.26), (0.105, -0.26), (0.128, 0.10), (0.142, 0.176), (-0.142, 0.176), (-0.128, 0.10)], 0.105, M["skin"], 0.02, 0.1))
    top = [(-0.110, -0.24), (0.110, -0.24), (0.134, 0.05), (0.114, 0.182), (0.060, 0.182), (0.0, 0.088), (-0.060, 0.182), (-0.114, 0.182), (-0.134, 0.05)]
    upper.append(extrude("Vest", top, 0.117, M["top"], 0.02, 0.1))
    upper.append(lathe("Neck", [(0.0, 0.0), (0.038, 0.0), (0.036, 0.070), (0.0, 0.070)], 6, M["skin_d"], 'y', uvs=0.1).at((0, 0.186, 0.0)))
    hs = head_scale * 0.96
    upper.extend(h.at((0, 0, 0), (0, 0, 0), (hs, hs, hs)).at((0, 0.186 + 0.070 + 0.098 * hs, 0.050)) for h in _head(M, "weak"))
    for sgn in (-1, 1):
        upper.extend(OLD_POSES[pose](M, sgn))
    P.extend(_pivot(upper, 26 if pose != "scared" else 14, (0, -0.24, 0.0)))
    P.append(extrude("Trousers", [(-0.125, -0.46), (0.125, -0.46), (0.118, -0.20), (-0.118, -0.20)], 0.125, M["trunks"], 0.02, 0.1))
    for sgn in (-1, 1):
        P.append(box("Leg " + ("L" if sgn < 0 else "R"), 0.085, 0.250, 0.095, M["skin_d"], 0.012, 0.1).at((sgn * 0.058, -0.585, 0.0)))
    if pose == "pill":                                   # the tablet in the fingers
        tb = M["tablet"]
        a = lathe("Tablet", [(0.0, -0.012), (0.009, -0.008), (0.009, 0.006), (0.0, 0.012)], 6, tb, 'y', uvs=0.1)
        P.append(_pivot([a.at((0.040, 0.318, 0.236))], 26, (0, -0.24, 0.0))[0])
    return P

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

def man_sprite(kind, pose, ppm, yaw=-12, pitch=3, head_scale=1.45, **kw):
    return sprite(man_parts(kind, pose, head_scale), ppm, yaw, pitch, **kw)

def car_sprite(ppm, yaw=-35, pitch=8, roll=0.0):
    return sprite(car_parts(), ppm, yaw, pitch, roll)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    sheet = Image.new("RGB", (900, 300), (250, 206, 40)); x = 4
    for k, po, ppm in (("old", "hunch", 150), ("old", "pill", 150), ("old", "scared", 150), ("big", "stand", 150), ("big", "stop", 110), ("big", "throw", 110)):
        s = man_sprite(k, po, ppm, -25 if k == "old" else -12); sheet.paste(s, (x, 296 - s.height), s); x += s.width + 6
    c = car_sprite(120); sheet.paste(c, (4, 4), c)
    sheet.save(os.path.join(out, "figs_all.png"))
