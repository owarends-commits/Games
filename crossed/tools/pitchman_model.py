#!/usr/bin/env python3
"""The Beat-em'-ups man as a proper 3D character: a real head with the face photo wrapped onto it, a jointed body, two builds.

    python3 tools/pitchman_model.py            # writes assets/characters/beatemups_man_{old,big}.glb (rest pose) and a pose sheet

  head     a rounded skull from rings of superellipses; the front is pushed into a nose, brow, cheekbones, lips and chin;
           the photo is projected onto the front of it (UV from the head's own x / y), the rest is skin, hair and ears. No hat.
  body     segments with joints (pelvis > spine > neck > head, shoulder > elbow > hand, hip > knee > foot); a pose is a table
           of joint angles, applied by forward kinematics, then the whole figure is dropped onto the ground.
  builds   "old": thin, in a vest and trousers.  "big": the same man, very muscular, in a tank top and trunks.

Metres, +Y up, the man faces +Z, his right arm is +X. Everything is flat-shaded low-poly, textures are tiny and nearest-sampled.
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import Mat, Part, extrude, lathe, sweep, box, merge, write_glb, render_preview, rot

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PHOTO = os.path.join(HERE, "art_src", "beatemups_head.png")
ELI = os.path.join(HERE, "art_src", "eli_head.png")
PEOPLE = {"beat": dict(photo=PHOTO, hair=(178, 174, 168), hair_front=0.098),         # the Beat-em'-ups man: grey, bald on top
          "eli": dict(photo=ELI, hair=(46, 36, 32), hair_front=0.066)}               # Uncle Eli: dark hair with a hairline across the forehead
def person_of(kind): return "eli" if kind == "eli" else "beat"
KEY = (255, 0, 255)

# ------------------------------------------------------------------ materials
def _noisy(base, seed, size=16, amt=12, shade=None):
    r = np.random.default_rng(seed)
    a = np.zeros((size, size, 3)); a[:] = base
    a += (r.random((size, size, 1)) - .5) * amt
    if shade is not None: a *= shade
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def skin_tone(person="beat"):
    """The photo's lit skin: the brighter half of cheeks and forehead (not the whites of the eyes or the collar)."""
    photo = PEOPLE[person]["photo"]
    if os.path.exists(photo):
        f = np.asarray(Image.open(photo).convert("RGB"), float)
        h, w = f.shape[:2]
        edge = np.concatenate([f[12:36, 0:4].reshape(-1, 3), f[12:36, w - 4:w].reshape(-1, 3)])      # the cheeks at the photo's edges
        mid = f[8:44, 6:50].reshape(-1, 3); lum = mid.sum(1); keep = mid[(lum > np.percentile(lum, 50)) & (mid[:, 0] < 210)]
        return tuple(int(min(255, v)) for v in (edge.mean(0) * .55 + keep.mean(0) * .45))
    return (156, 116, 96)

def materials(kind, expr=None):
    person = person_of(kind); skin = skin_tone(person); sd = tuple(int(c * .80) for c in skin)
    g = np.linspace(1.06, .90, 16)[:, None, None]
    M = {"skin": Mat("Skin", "#ffffff", _noisy(skin, 1, 16, 14, g), "matte"),
         "skin_d": Mat("Skin shade", "#ffffff", _noisy(sd, 2, 16, 12), "matte"),
         "hair": Mat("Hair", "#ffffff", _noisy(PEOPLE[person]["hair"], 7, 16, 18), "matte"), "hair_front": PEOPLE[person]["hair_front"],
         "tablet": Mat("Tablet", "#ffffff", _noisy((214, 60, 44), 8, 16, 10), "glossy")}
    fold = np.ones((16, 16, 1)); fold[:, ::5] *= .88
    if kind == "big":
        M["top"] = Mat("Tank top", "#ffffff", _noisy((196, 44, 36), 3, 16, 16, fold), "matte")
        M["legwear"] = Mat("Trunks", "#ffffff", _noisy((52, 78, 150), 4, 16, 12), "matte")
        M["shoe"] = Mat("Shoes", "#ffffff", _noisy((226, 222, 212), 9, 16, 10), "matte")
    elif kind == "eli":
        M["top"] = Mat("Shirt", "#ffffff", _noisy((186, 172, 150), 3, 16, 14, fold), "matte")
        M["sleeve"] = M["top"]
        M["legwear"] = Mat("Trousers", "#ffffff", _noisy((52, 54, 62), 4, 16, 12), "matte")
        M["shoe"] = Mat("Shoes", "#ffffff", _noisy((72, 54, 42), 9, 16, 10), "matte")
    else:
        M["top"] = Mat("Vest", "#ffffff", _noisy((222, 218, 206), 3, 16, 14, fold), "matte")
        M["legwear"] = Mat("Trousers", "#ffffff", _noisy((98, 94, 86), 4, 16, 12), "matte")
        M["shoe"] = Mat("Shoes", "#ffffff", _noisy((46, 38, 34), 9, 16, 10), "matte")
    if os.path.exists(PEOPLE[person]["photo"]):
        f = Image.open(PEOPLE[person]["photo"]).convert("RGB"); fd = ImageDraw.Draw(f); w, h = f.size
        fd.polygon([(0, int(h * .50)), (0, h), (int(w * .34), h), (int(w * .20), int(h * .80))], fill=skin)      # the shirt collar beside the chin, painted out
        fd.polygon([(w, int(h * .50)), (w, h), (int(w * .66), h), (int(w * .80), int(h * .80))], fill=skin)
        fa = np.asarray(f, float); yy, xx = np.mgrid[0:h, 0:w]
        edge = np.minimum(np.minimum(xx, w - 1 - xx) / 6.0, yy / 7.0).clip(0, 1)[..., None]          # ease the top and sides into skin
        f = Image.fromarray((fa * edge + np.array(skin) * (1 - edge)).astype(np.uint8))
        if expr: f = express(f, expr)
        M["face"] = Mat("Face", "#ffffff", f, "matte")
    else:
        M["face"] = M["skin"]
    return M

def express(f, expr):
    """The same photographed face, pushed to 'sad' or 'happy' with a little painting on top (a frown and tears, or a big grin)."""
    k = 3; w, h = f.size
    f = f.resize((w * k, h * k), Image.LANCZOS); W, H = f.size
    a = np.asarray(f, float)
    if expr == "sad":
        g = a.mean(2, keepdims=True); a = (a * .45 + g * .55) * np.array((.88, .95, 1.10)) * .92
    else:
        g = a.mean(2, keepdims=True); a = np.clip((a * 1.28 - g * .28) * np.array((1.08, 1.0, .90)) * 1.08, 0, 255)
    f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(f)
    ink = (40, 22, 22); wd = max(2, W // 28)
    cx, my = W * .50, H * .665; mw = W * .36
    if expr == "sad":
        d.arc([cx - mw / 2, my - H * .02, cx + mw / 2, my + H * .16], 200, 340, fill=ink, width=wd)                  # the frown
        d.line([W * .13, H * .15, W * .38, H * .06], fill=ink, width=wd); d.line([W * .87, H * .15, W * .62, H * .06], fill=ink, width=wd)   # brows, inner ends up
        for ex in (.30, .70):                                                                                            # tears, running down the cheeks
            d.line([W * ex, H * .24, W * (ex + (-.03 if ex < .5 else .03)), H * .52], fill=(170, 214, 255), width=wd)
            d.ellipse([W * ex - W * .035, H * .50, W * ex + W * .035, H * .60], fill=(190, 226, 255), outline=(110, 160, 230))
    else:
        d.chord([cx - mw / 2, my - H * .10, cx + mw / 2, my + H * .15], 0, 180, fill=(252, 250, 244), outline=ink, width=wd)   # the grin
        d.arc([cx - mw / 2, my - H * .10, cx + mw / 2, my + H * .15], 0, 180, fill=ink, width=wd)
        d.line([cx - mw / 2, my + H * .025, cx + mw / 2, my + H * .025], fill=(200, 196, 188), width=max(1, wd // 2))
        d.arc([W * .12, H * .03, W * .40, H * .16], 190, 350, fill=ink, width=wd); d.arc([W * .60, H * .03, W * .88, H * .16], 190, 350, fill=ink, width=wd)  # brows, raised
        ov = Image.new("RGBA", f.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for ex in (.20, .80): od.ellipse([W * ex - W * .09, H * .46, W * ex + W * .09, H * .60], fill=(255, 110, 100, 90))   # rosy cheeks
        f = Image.alpha_composite(f.convert("RGBA"), ov).convert("RGB")
    return f

# ------------------------------------------------------------------ the head
HY = [-0.100, -0.085, -0.060, -0.030, 0.0, 0.030, 0.060, 0.090, 0.115, 0.130]          # up the head, from under the chin to the crown
HA = [0.030, 0.048, 0.062, 0.070, 0.074, 0.076, 0.077, 0.074, 0.060, 0.028]            # half width
HB = [0.040, 0.062, 0.080, 0.090, 0.095, 0.098, 0.100, 0.098, 0.085, 0.050]            # half depth
RINGS = [-0.100, -0.086, -0.070, -0.054, -0.038, -0.022, -0.006, 0.010, 0.026, 0.042, 0.058, 0.078, 0.098, 0.116, 0.130]
TS = [-180, -150, -120, -90, -70, -55, -42, -30, -20, -10, 0, 10, 20, 30, 42, 55, 70, 90, 120, 150, 180]   # degrees round, 0 = straight ahead
FACE_T = 70; FACE_Y0, FACE_Y1 = -0.100, 0.058                                            # the part of the head the photo covers
U_HALF = 0.075; V_TOP, V_H = 0.055, 0.150                                                # how the photo maps: x -> u, y -> v

def _g(x, c, w): return math.exp(-((x - c) / w) ** 2)

def _face_relief(x, y):
    """How far forward (m) the front of the head is pushed at (x, y): the features."""
    ax = abs(x)
    z = 0.0
    z += 0.022 * _g(x, 0, 0.013) * max(0.0, min(1.0, (y + 0.018) / 0.030)) * max(0.0, min(1.0, (0.074 - y) / 0.046)) ** 1.5     # the nose ridge
    z += 0.008 * _g(x, 0, 0.016) * _g(y, -0.014, 0.012)                                                                   # the tip
    z += 0.007 * _g(y, 0.044, 0.011) * max(0.0, 1 - (ax / 0.075) ** 2)                                                    # the brow
    z += 0.006 * _g(ax, 0.046, 0.020) * _g(y, -0.010, 0.026)                                                              # cheekbones
    z += 0.006 * _g(y, -0.050, 0.010) * _g(x, 0, 0.026)                                                                   # the lips
    z -= 0.004 * _g(ax, 0.032, 0.011) * _g(y, 0.026, 0.009)                                                               # the eye sockets
    z += 0.005 * _g(y, -0.088, 0.010) * _g(x, 0, 0.020)                                                                   # the point of the chin
    return z

def _head_vertex(t_deg, y):
    a = float(np.interp(y, HY, HA)); b = float(np.interp(y, HY, HB))
    t = math.radians(t_deg); n = 2.6
    s, c = math.sin(t), math.cos(t)
    x = a * math.copysign(abs(s) ** (2 / n), s); z = b * math.copysign(abs(c) ** (2 / n), c)
    if abs(t_deg) < 80 and c > 0: z += _face_relief(x, y) * min(1.0, (c - 0.15) / 0.5)
    return np.array([x, y, z])

def build_head(M):
    """A head with its origin at the middle of the ear line: Head (skin), Face (the photo), Hair, two ears."""
    V = np.array([[_head_vertex(t, y) for t in TS] for y in RINGS])          # [ring, t, 3]
    nR, nT = len(RINGS), len(TS)
    face_f, skin_f, hair_f = [], [], []
    for j in range(nR - 1):
        for i in range(nT - 1):
            t0, t1 = TS[i], TS[i + 1]; y0, y1 = RINGS[j], RINGS[j + 1]
            q = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
            inface = abs(t0) <= FACE_T and abs(t1) <= FACE_T and y0 >= FACE_Y0 - 1e-6 and y1 <= FACE_Y1 + 1e-6
            (face_f if inface else skin_f).append(q)
            if not inface and ((max(abs(t0), abs(t1)) >= 95 and y0 >= -0.016) or y0 >= M.get("hair_front", 0.098)): hair_f.append(q)
    def make(name, quads, mat, uvf, push=0.0, smooth=False):
        idx = {}; Vs = []; UV = []; F = []
        for qd in quads:
            ids = []
            for (j, i) in qd:
                if (j, i) not in idx:
                    p = V[j, i].copy()
                    if push:
                        a = float(np.interp(RINGS[j], HY, HA)); b = float(np.interp(RINGS[j], HY, HB))
                        nrm = np.array([p[0] / (a * a), 0.0, p[2] / (b * b)]); nn = np.linalg.norm(nrm)
                        if nn > 1e-9: p = p + nrm / nn * push
                        if j == nR - 1: p[1] += push
                    idx[(j, i)] = len(Vs); Vs.append(p); UV.append(uvf(p))
                ids.append(idx[(j, i)])
            F += [(ids[0], ids[1], ids[2]), (ids[0], ids[2], ids[3])]
        return Part(name, Vs, F, UV, mat, smooth)
    face_uv = lambda p: (min(0.999, max(0.0, (p[0] + U_HALF) / (2 * U_HALF))), min(0.999, max(0.0, (V_TOP - p[1]) / V_H)))
    grain = lambda p: ((p[0] * 9) % 1.0, (p[1] * 9 + p[2] * 5) % 1.0)
    P = [make("Face", face_f, M["face"], face_uv), make("Head", skin_f, M["skin"], grain), make("Hair", hair_f, M["hair"], grain, 0.004)]
    # the top of the head: a cap over the last ring, in skin and in hair
    top = V[-1]; ctr = np.array([0.0, 0.140, 0.0]); capF = []; capV = [ctr] + [top[i] for i in range(nT)]
    for i in range(nT - 1): capF.append((0, 1 + i + 1, 1 + i))
    P.append(Part("Crown", capV, capF, [grain(p) for p in capV], M["hair"], False).fix_winding())
    bot = V[0]; bc = np.array([0.0, -0.102, 0.0]); bV = [bc] + [bot[i] for i in range(nT)]
    P.append(Part("Jaw", bV, [(0, 1 + i, 1 + i + 1) for i in range(nT - 1)], [grain(p) for p in bV], M["skin_d"], False).fix_winding())
    for sgn in (-1, 1):
        e = lathe("Ear " + ("L" if sgn < 0 else "R"), [(0.0, -0.022), (0.011, -0.014), (0.014, 0.0), (0.011, 0.016), (0.0, 0.024)], 6, M["skin_d"], 'y', uvs=0.05)
        P.append(e.at((0, 0, 0), (0, 0, 0), (0.55, 1.0, 1.25)).at((sgn * 0.077, 0.0, -0.004)))
    for p in P:
        if p.name in ("Face", "Head", "Hair", "Crown", "Jaw"): p.fix_winding()
    return P

# ------------------------------------------------------------------ the body
BUILD = {
    "big": dict(sw=0.285, waist=0.170, chest=0.250, shoulder=0.268, depth=0.240, hipw=0.105,
                ua=[0.080, 0.098, 0.086, 0.064], fa=[0.070, 0.074, 0.058, 0.046], th=[0.118, 0.110, 0.094, 0.078], sh=[0.074, 0.078, 0.062, 0.048],
                neck=0.070, delt=0.104, hip_h=0.90),
    "eli": dict(sw=0.215, waist=0.150, chest=0.190, shoulder=0.205, depth=0.190, hipw=0.090,
                ua=[0.046, 0.050, 0.044, 0.036], fa=[0.040, 0.040, 0.033, 0.028], th=[0.078, 0.072, 0.062, 0.052], sh=[0.050, 0.048, 0.042, 0.036],
                neck=0.052, delt=0.060, hip_h=0.90),
    "old": dict(sw=0.190, waist=0.115, chest=0.135, shoulder=0.165, depth=0.150, hipw=0.075,
                ua=[0.030, 0.029, 0.025, 0.022], fa=[0.026, 0.024, 0.020, 0.018], th=[0.054, 0.050, 0.044, 0.038], sh=[0.038, 0.036, 0.032, 0.028],
                neck=0.036, delt=0.040, hip_h=0.88),
}

class Seg:
    def __init__(self, name, parent, pivot, parts):
        self.name, self.parent, self.pivot, self.parts = name, parent, np.asarray(pivot, float), parts

def _limb(name, lengths, radii, mat, sides=6):
    path = [(0, -l, 0) for l in lengths]
    return sweep(name, path, radii, mat, sides, 0.1, smooth=False, cap=True)

def build_segments(kind, M, hands=("fist", "fist"), head_scale=1.0):
    B = BUILD[kind]; big = kind == "big"
    S = []
    depth = B["depth"]
    # pelvis and legwear
    if big: pel = extrude("Trunks", [(-0.170, -0.130), (0.170, -0.130), (0.165, 0.070), (-0.165, 0.070)], 0.210, M["legwear"], 0.02, 0.1)
    else:   pel = extrude("Trousers", [(-0.140, -0.170), (0.140, -0.170), (0.135, 0.160), (-0.135, 0.160)], 0.165, M["legwear"], 0.02, 0.1)
    S.append(Seg("pelvis", None, (0, B["hip_h"], 0), [pel]))
    # spine: the torso, the top over it, the traps
    w, c, sh = B["waist"], B["chest"], B["shoulder"]
    torso = extrude("Torso", [(-w, 0.0), (w, 0.0), (c, 0.26), (sh, 0.45), (-sh, 0.45), (-c, 0.26)], depth, M["skin"], 0.03, 0.1)
    if big:
        topp = [(-w - 0.002, -0.06), (w + 0.002, -0.06), (c + 0.006, 0.26), (sh - 0.01, 0.46), (0.08, 0.46), (0.0, 0.30), (-0.08, 0.46), (-sh + 0.01, 0.46), (-c - 0.006, 0.26)]
        trap = extrude("Traps", [(-sh, 0.40), (-0.060, 0.50), (0.060, 0.50), (sh, 0.40), (sh, 0.34), (-sh, 0.34)], depth * 0.62, M["skin"], 0.02, 0.1).at((0, 0, -0.01))
        spine = [torso, extrude("Tank top", topp, depth + 0.012, M["top"], 0.025, 0.1), trap]
    else:
        topp = [(-w - 0.002, -0.10), (w + 0.002, -0.10), (c + 0.004, 0.26), (sh - 0.008, 0.45), (0.058, 0.45), (0.0, 0.31), (-0.058, 0.45), (-sh + 0.008, 0.45), (-c - 0.004, 0.26)]
        spine = [torso, extrude("Vest", topp, depth + 0.010, M["top"], 0.02, 0.1)]
    S.append(Seg("spine", "pelvis", (0, 0.060, 0), spine))
    S.append(Seg("neck", "spine", (0, 0.45, 0), [lathe("Neck", [(0.0, 0.0), (B["neck"], 0.0), (B["neck"] * .96, 0.085), (0.0, 0.085)], 6, M["skin_d"], 'y', uvs=0.1)]))
    S.append(Seg("head", "neck", (0, 0.085, 0.0), [p.at((0, 0, 0), (0, 0, 0), (head_scale,) * 3).at((0, 0.080 * head_scale, 0.022 * head_scale)) for p in build_head(M)]))
    # arms
    for sgn, n in ((-1, "L"), (1, "R")):
        sx = sgn * B["sw"]
        arm_m = M.get("sleeve", M["skin"])
        ua = [_limb("Upper arm " + n, [0.0, 0.10, 0.20, 0.30], B["ua"], arm_m),
              lathe("Shoulder " + n, [(0.0, -0.07), (B["delt"], -0.035), (B["delt"] * 1.05, 0.02), (0.0, 0.07)], 6, arm_m, 'y', uvs=0.1)]
        if big: ua.append(lathe("Bicep " + n, [(0.0, -0.075), (0.050, -0.045), (0.064, 0.0), (0.050, 0.045), (0.0, 0.075)], 6, M["skin"], 'y', uvs=0.1).at((0, -0.13, 0.034)))
        S.append(Seg("uarm" + n, "spine", (sx, 0.405, 0), ua))
        S.append(Seg("farm" + n, "uarm" + n, (0, -0.30, 0), [_limb("Forearm " + n, [0.0, 0.09, 0.18, 0.27], B["fa"], M.get("sleeve", M["skin_d"]))]))
        hand = hands[0 if sgn < 0 else 1]
        if hand == "open": hp = [box("Hand " + n, 0.100, 0.100, 0.026, M["skin"], 0.006, 0.05).at((0, -0.055, 0))]
        elif big:          hp = [box("Fist " + n, 0.080, 0.088, 0.086, M["skin"], 0.012, 0.08).at((0, -0.048, 0.005))]
        else:              hp = [box("Hand " + n, 0.044, 0.090, 0.034, M["skin"], 0.008, 0.08).at((0, -0.050, 0))]
        S.append(Seg("hand" + n, "farm" + n, (0, -0.27, 0), hp))
    # legs
    for sgn, n in ((-1, "L"), (1, "R")):
        hx = sgn * B["hipw"]
        leg_mat = M["skin"] if big else M["legwear"]
        S.append(Seg("thigh" + n, "pelvis", (hx, -0.07, 0), [_limb("Thigh " + n, [0.0, 0.14, 0.28, 0.42], B["th"], leg_mat)]))
        S.append(Seg("shin" + n, "thigh" + n, (0, -0.42, 0), [_limb("Shin " + n, [0.0, 0.13, 0.26, 0.40], B["sh"], M["skin"] if big else M["legwear"])]))
        S.append(Seg("foot" + n, "shin" + n, (0, -0.40, 0), [box("Shoe " + n, 0.095, 0.075, 0.270, M["shoe"], 0.015, 0.1).at((0, -0.032, 0.070))]))
    return S

def _R(rx=0, ry=0, rz=0):
    m = np.eye(4); m[:3, :3] = rot(rx, ry, rz); return m

def pose_parts(kind, pose, hands=("fist", "fist"), head_scale=1.0):
    """The figure in a pose: every segment's parts transformed by its chain of joints, then set down on the floor."""
    M = materials(kind); segs = build_segments(kind, M, hands, head_scale); ang = POSES[pose] if isinstance(pose, str) else pose
    W = {}; out = []
    for s in segs:
        T = np.eye(4); T[:3, 3] = s.pivot
        L = T @ _R(*ang.get(s.name, (0, 0, 0)))
        W[s.name] = (W[s.parent] @ L) if s.parent else L
        for p in s.parts:
            q = p.copy(); q.V = (W[s.name][:3, :3] @ q.V.T).T + W[s.name][:3, 3]
            if np.linalg.det(W[s.name][:3, :3]) < 0: q.F = q.F[:, ::-1]
            out.append(q)
    low = min(p.V[:, 1].min() for p in out)
    for p in out: p.V = p.V - np.array([0, low, 0])
    return out

# ------------------------------------------------------------------ the poses (joint angles, degrees: x tips forward/back, z swings out/in)
POSES = {
    "rest":        {"uarmR": (0, 0, 24), "uarmL": (0, 0, -24), "farmR": (0, 0, 6), "farmL": (0, 0, -6), "thighR": (0, 0, 4), "thighL": (0, 0, -4)},
    # old man
    "old_hunch":   {"spine": (50, 0, 0), "neck": (-12, 0, 0), "head": (-28, 0, 0), "uarmR": (-24, 0, 4), "uarmL": (-20, 0, -4), "farmR": (-26, 0, 0), "farmL": (-22, 0, 0),
                    "thighR": (-26, 0, 2), "thighL": (-20, 0, -2), "shinR": (40, 0, 0), "shinL": (34, 0, 0), "footR": (-14, 0, 0), "footL": (-14, 0, 0)},
    "old_brace":   {"spine": (14, 0, 0), "neck": (-4, 0, 0), "head": (-6, 0, 0), "uarmR": (-62, 0, 14), "uarmL": (-62, 0, -14), "farmR": (-84, 0, 0), "farmL": (-84, 0, 0),
                    "thighR": (-16, 0, 3), "thighL": (-12, 0, -3), "shinR": (28, 0, 0), "shinL": (22, 0, 0)},
    "old_pill":    {"spine": (28, 0, 0), "neck": (-10, 0, 0), "head": (-18, 0, 0), "uarmR": (-30, 0, -22), "farmR": (-120, 0, 0), "uarmL": (-10, 0, -5), "farmL": (-16, 0, 0),
                    "thighR": (-12, 0, 2), "thighL": (-10, 0, -2), "shinR": (20, 0, 0), "shinL": (18, 0, 0)},
    # the muscular man
    "big_stand":   {"spine": (0, 0, 0), "neck": (-2, 0, 0), "uarmR": (-6, 0, 26), "uarmL": (-6, 0, -26), "farmR": (-16, 0, -6), "farmL": (-16, 0, 6),
                    "thighR": (0, 0, 7), "thighL": (0, 0, -7)},
    "big_flex":    {"spine": (0, 0, 0), "uarmR": (-8, 0, 92), "uarmL": (-8, 0, -92), "farmR": (0, 0, 98), "farmL": (0, 0, -98),
                    "thighR": (0, 0, 8), "thighL": (0, 0, -8)},
    "big_stop":    {"spine": (0, 0, 0), "uarmR": (-12, 0, 86), "farmR": (0, 0, 6), "uarmL": (0, 0, -34), "farmL": (0, 0, 74),
                    "thighR": (0, 0, 8), "thighL": (0, 0, -8)},
    "big_throw":   {"spine": (-6, 0, 0), "neck": (4, 0, 0), "head": (14, 0, 0), "uarmR": (0, 0, 166), "uarmL": (0, 0, -166), "farmR": (0, 0, 8), "farmL": (0, 0, -8),
                    "thighR": (0, 0, 9), "thighL": (0, 0, -9), "shinR": (6, 0, 0), "shinL": (6, 0, 0)},
}
POSES["eli_crossed"] = {"uarmR": (-30, 0, -10), "farmR": (0, 0, -90), "uarmL": (-50, 0, 10), "farmL": (0, 0, 90),
                        "thighR": (0, 0, 3), "thighL": (0, 0, -3), "head": (-2, 0, 0)}
HANDS = {"big_stop": ("fist", "open")}                  # (left, right): the open hand is the one stopping the car

def _render(parts, ppm, yaw, pitch, supersample=2, canvas_m=2.4):
    allv = np.vstack([p.V for p in parts]); lo, hi = allv.min(0), allv.max(0)
    c = (lo + hi) / 2
    for p in parts: p.V = p.V - c
    n = int(canvas_m * ppm * supersample)
    im = render_preview(parts, "", (n, n), yaw, pitch, bg=KEY, ext=canvas_m)
    a = np.asarray(im).astype(int)
    m = (np.abs(a - np.array(KEY)).sum(2) > 6)
    out = Image.fromarray(np.dstack([a.astype(np.uint8), (m * 255).astype(np.uint8)]), "RGBA")
    out = out.resize((int(canvas_m * ppm), int(canvas_m * ppm)), Image.LANCZOS)
    bb = out.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    return out.crop(bb) if bb else out

def shot(pose, ppm, yaw=-12, pitch=3, head_scale=1.0, supersample=2, canvas_m=2.4):
    """'Photograph' a pose: render it on a flat key colour with a fixed camera and light, and cut it out. RGBA, cropped to the figure."""
    kind = pose.split("_")[0] if pose.split("_")[0] in ("big", "eli") else "old"
    return _render(pose_parts(kind, pose, HANDS.get(pose, ("fist", "fist")), head_scale), ppm, yaw, pitch, supersample, canvas_m)

def head_shot(kind, expr, ppm, yaw=0, pitch=0, tilt=0.0, supersample=2):
    """The head alone, with a face expression ('sad', 'happy' or None), tipped forward/back by tilt degrees: an RGBA cut-out."""
    M = materials(kind, expr); parts = build_head(M)
    neck = lathe("Neck", [(0.0, -0.20), (0.050, -0.20), (0.048, -0.06), (0.0, -0.06)], 6, M["skin_d"], 'y', uvs=0.1)
    parts.append(neck)
    for q in parts: q.at((0, 0, 0), (tilt, 0, 0))
    return _render(parts, ppm, yaw, pitch, supersample, 0.7)

def export(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for kind in ("old", "big", "eli"):
        parts = pose_parts(kind, "rest")
        tris = sum(p.tris() for p in parts)
        path = os.path.join(out_dir, ("beatemups_man_%s.glb" if kind != "eli" else "uncle_eli_%s.glb") % kind) if kind != "eli" else os.path.join(out_dir, "uncle_eli.glb")
        write_glb(path, "BeatEmUpsMan_" + kind, parts, ROOT, {"build": kind})
        size = (np.vstack([p.V for p in parts]).max(0) - np.vstack([p.V for p in parts]).min(0))
        print("%-22s %5d tris  %2d parts  %.2f x %.2f x %.2f m" % (os.path.basename(path), tris, len(parts), *size))

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets", "characters")
    export(out)
    sheet_dir = sys.argv[2] if len(sys.argv) > 2 else None
    if sheet_dir:
        names = ["old_hunch", "old_brace", "old_pill", "big_stand", "big_flex", "big_stop", "big_throw"]
        W = 150 * len(names); sheet = Image.new("RGB", (W, 300), (250, 206, 40)); x = 0
        for nme in names:
            s = shot(nme, 120, -25 if nme.startswith("old") else -12); s.thumbnail((148, 296)); sheet.paste(s, (x + 2, 298 - s.height), s); x += 150
        sheet.save(os.path.join(sheet_dir, "man_poses.png"))
