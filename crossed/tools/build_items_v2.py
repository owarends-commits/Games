#!/usr/bin/env python3
"""Build the v2 item models: real low-poly 3D meshes, one .glb per item, in the PS1 item style.

    python3 tools/build_items_v2.py            # every item
    python3 tools/build_items_v2.py weapons    # one group: weapons / essentials / story

Writes
  assets/meshes/items_v2/<key>.glb           the model (one named node per part, textures embedded, nearest filtering)
  assets/textures/items_v2/v2_*.png          the new 64 px textures the models use (the old b_*.png are only read)
  data/items/items_v2.json                   name, desc, pose, examine pins (positions on the centred model), budgets
  docs/project/items_v2/<key>.png            a preview render of each model, and contact sheets per group

The v1 items (data/items/items.json from the Item Modeler) are not touched. ItemModels uses a v2 model when one
exists and ItemModels.USE_V2 is on; turn it off to get the old models back.
Units are metres. +Y up, long items along X, the front (muzzle, blade tip, head) toward -X. Models are centred.
"""
import json, math, os, sys, zlib
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pillbox_art
import pillbottle_art
from propkit import (Mat, extrude, lathe, sweep, box, card, merge, mirror_z, arc, centre, write_glb, render_preview, rot)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MESH_DIR = os.path.join(ROOT, "assets", "meshes", "items_v2")
TEX_DIR = os.path.join(ROOT, "assets", "textures", "items_v2")
PREV_DIR = os.path.join(ROOT, "docs", "project", "items_v2")
OUT_JSON = os.path.join(ROOT, "data", "items", "items_v2.json")
B = "res://assets/textures/items/b_%s.png"

# ------------------------------------------------------------------ textures (64 px, nearest, PS1 palette)
def _rng(seed): return np.random.default_rng(seed)

def _noise(a, amt, seed):
    return np.clip(a + (_rng(seed).random(a.shape[:2])[..., None] - .5) * amt, 0, 255)

def _save(name, a):
    os.makedirs(TEX_DIR, exist_ok=True)
    p = os.path.join(TEX_DIR, "v2_%s.png" % name)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p)
    return "res://assets/textures/items_v2/v2_%s.png" % name

def make_textures():
    s = 64; T = {}
    yy, xx = np.mgrid[0:s, 0:s]
    # worn blued steel: dark blue-black with brushed streaks and pale wear flecks
    a = np.zeros((s, s, 3)); a[:] = (40, 44, 54)
    r = _rng(1)
    for _ in range(70):
        y, x, L = r.integers(0, s), r.integers(0, s), r.integers(4, 30)
        a[y, x:x + L] += r.choice([10, -8])
    for _ in range(40):
        y, x = r.integers(0, s), r.integers(0, s); a[y, x] = (110, 114, 120)
    T["blued_worn"] = _save("blued_worn", _noise(a, 10, 2))
    # checkered walnut grip: diamond lines over dark grain, worn smooth in the middle
    a = np.zeros((s, s, 3)); g = np.sin(yy * .5 + np.sin(xx * .15) * 2) * 9
    a[..., 0] = 78 + g; a[..., 1] = 48 + g * .7; a[..., 2] = 30 + g * .4
    lines = ((xx + yy) % 4 == 0) | ((xx - yy) % 4 == 0)
    worn = ((xx - 32) ** 2 + (yy - 36) ** 2) < 120
    a[lines & ~worn] *= .55
    T["walnut_check"] = _save("walnut_check", _noise(a, 10, 3))
    # forged steel: mottled grey, a few dark pits
    a = np.zeros((s, s, 3)); a[:] = (74, 76, 80)
    a = _noise(a, 26, 4)
    for _ in range(30):
        y, x = r.integers(0, s), r.integers(0, s); a[y, x] = (40, 38, 36)
    T["forged"] = _save("forged", a)
    # polished steel edge: bright brushed
    a = np.zeros((s, s, 3)); a[:] = (176, 180, 186)
    for _ in range(90):
        y, x, L = r.integers(0, s), r.integers(0, s), r.integers(6, 40); a[y, x:x + L] += r.choice([18, -22])
    T["polished"] = _save("polished", _noise(a, 8, 5))
    # black friction tape, wound diagonally with overlapping edges
    a = np.zeros((s, s, 3)); a[:] = (30, 30, 32)
    a[((xx + yy * 2) % 16) < 2] = (52, 52, 56)
    a[((xx + yy * 2) % 16) == 2] = (18, 18, 20)
    T["tape"] = _save("tape", _noise(a, 10, 6))
    # pale ash bat wood, long grain, a couple of scuffs
    a = np.zeros((s, s, 3)); g = np.sin(yy * .9 + np.sin(xx * .05) * 4) * 10
    a[..., 0] = 196 + g; a[..., 1] = 164 + g * .8; a[..., 2] = 116 + g * .6
    a[20:23, 10:40] *= .78; a[44:46, 30:58] *= .82
    T["ash"] = _save("ash", _noise(a, 10, 7))
    # rusted steel with leftover black paint
    a = np.zeros((s, s, 3)); a[:] = (34, 32, 32)
    m = _rng(8).random((s // 4, s // 4)) < .45
    m = np.kron(m, np.ones((4, 4), bool))
    a[m] = (112, 62, 34)
    T["rust_paint"] = _save("rust_paint", _noise(a, 30, 9))
    # pump forend: black plastic with moulded grooves
    a = np.zeros((s, s, 3)); a[:] = (34, 34, 36); a[(yy % 8) < 2] = (18, 18, 20)
    T["grooved"] = _save("grooved", _noise(a, 8, 10))
    # rubber recoil pad, ribbed
    a = np.zeros((s, s, 3)); a[:] = (40, 30, 26); a[(yy % 6) < 2] = (24, 18, 16)
    T["pad"] = _save("pad", _noise(a, 8, 11))
    # stock wood: oiled walnut, straight grain
    a = np.zeros((s, s, 3)); g = np.sin(xx * .35 + np.sin(yy * .1) * 3) * 12
    a[..., 0] = 104 + g; a[..., 1] = 64 + g * .8; a[..., 2] = 38 + g * .5
    T["walnut"] = _save("walnut", _noise(a, 10, 12))
    return T

# ------------------------------------------------------------------ weapons
def revolver(T):
    """The Old Revolver (v2 of the Item Modeler's): a five-shot .38, worn blued steel, dark checkered wood grips."""
    steel = Mat("Blued steel", "#ffffff", T["blued_worn"], "metal")
    dark = Mat("Bore", "#0c0c0e", None, "matte")
    wear = Mat("Worn steel", "#ffffff", T["polished"], "metal")
    wood = Mat("Walnut grip", "#ffffff", T["walnut_check"], "matte")
    P = []
    by = 0.019                                   # bore axis height
    P.append(lathe("Barrel", [(0.0068, 0), (0.0068, 0.004), (0.0062, 0.006), (0.0062, 0.084), (0.0058, 0.09), (0.0034, 0.094)], 10, steel, 'x').at((-0.024, by, 0)))
    P.append(lathe("Muzzle wear", [(0.0064, 0), (0.0064, 0.006), (0.0060, 0.009)], 10, wear, 'x', cap=False).at((-0.105, by, 0)))
    P.append(lathe("Bore", [(0.0026, 0), (0.0026, 0.001)], 8, dark, 'x').at((-0.1175, by, 0)))
    P.append(extrude("Ejector shroud", [(-0.025, 0.004), (-0.098, 0.006), (-0.104, 0.010), (-0.104, 0.014), (-0.025, 0.014)], 0.009, steel, 0.0015))
    P[-1].at((0, -0.001, 0))
    P.append(extrude("Front sight", [(0, 0), (0.010, 0), (0.008, 0.006), (0.003, 0.0065)], 0.0028, steel, 0.0005).at((-0.114, 0.0245, 0)))
    P.append(extrude("Frame", [(-0.026, 0.031), (0.041, 0.031), (0.049, 0.026), (0.058, 0.012), (0.062, 0.002), (0.054, -0.005),
                               (0.032, -0.006), (0.028, -0.010), (0.004, -0.010), (-0.002, -0.004), (-0.026, 0.002)], 0.019, steel, 0.0018))
    P.append(box("Sight groove", 0.042, 0.0012, 0.0028, dark).at((0.018, 0.0312, 0)))
    cy = 0.008
    P.append(lathe("Cylinder", [(0.0150, 0), (0.0178, 0.003), (0.0182, 0.006), (0.0182, 0.033), (0.0176, 0.036), (0.0150, 0.038)], 10, steel, 'x', phase=math.pi / 10).at((0.014, cy, 0)))
    for k in range(5):
        a = 360 / 5 * k
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        P.append(lathe("Chamber %d" % (k + 1), [(0.0034, 0), (0.0034, 0.001)], 6, dark, 'x').at((-0.0245, cy + 0.011 * ca, 0.011 * sa)))
        b = (k + .5) * 72
        P.append(box("Flute %d" % (k + 1), 0.022, 0.003, 0.0042, dark).at((-0.005, cy + 0.0172 * math.cos(math.radians(b)), 0.0172 * math.sin(math.radians(b))), r=(b, 0, 0)))
    P.append(extrude("Hammer", [(0, 0), (0.007, 0), (0.012, 0.010), (0.018, 0.015), (0.016, 0.019), (0.008, 0.015), (-0.001, 0.007)], 0.0058, steel, 0.0008).at((0.038, 0.022, 0)))
    P.append(box("Hammer spur", 0.006, 0.0012, 0.0064, wear).at((0.0515, 0.0405, 0), r=(0, 0, 38)))
    P.append(extrude("Trigger", [(0, 0), (0.0045, 0), (0.0035, -0.008), (0.0, -0.0155), (-0.0035, -0.0165), (-0.0015, -0.008)], 0.0042, steel, 0.0006).at((0.018, -0.006, 0)))
    P.append(sweep("Trigger guard", [(0.034, -0.009, 0)] + [(0.018 + 0.016 * math.cos(math.radians(t)), -0.011 + 0.014 * math.sin(math.radians(t)), 0) for t in range(0, -181, -20)] + [(0.0015, -0.009, 0)], 0.0022, steel, 6))
    P.append(box("Cylinder latch", 0.009, 0.0045, 0.003, wear, 0.0006).at((0.026, 0.016, -0.0108)))
    grip = [(0.036, 0.001), (0.061, 0.001), (0.072, -0.020), (0.086, -0.061), (0.082, -0.071), (0.062, -0.074), (0.053, -0.066), (0.047, -0.031), (0.037, -0.010)]
    P.append(extrude("Grip", grip, 0.032, wood, 0.0032))
    P.append(sweep("Backstrap", [(0.0615, 0.0, 0), (0.067, -0.010, 0), (0.0735, -0.025, 0), (0.080, -0.043, 0), (0.0865, -0.062, 0)], 0.0034, steel, 6))
    P.append(box("Butt", 0.026, 0.004, 0.026, steel, 0.0012).at((0.071, -0.0735, 0), r=(0, 0, 8)))
    for sgn, nm in ((1, "Grip screw R"), (-1, "Grip screw L")):
        P.append(lathe(nm, [(0.0032, 0), (0.0030, 0.0008), (0.0, 0.0014)], 8, wear, 'z').at((0.0645, -0.036, 0.0158 * sgn), s=(1, 1, sgn)))
    return P, {
        "name": "Old Revolver", "cat": "weapon", "replaces": "revolver",
        "desc": "Five shots. It has never been fired outside the store.",
        "pose": {"yaw": -30, "pitch": 18, "zoom": 1},
        "pins": [("Muzzle wear", (-0.110, 0.0255, 0.0), (0, 1, 0), "examine", "A five-shot .38. The bluing is worn pale at the muzzle."),
                 ("Cylinder", (-0.005, 0.0262, 0.0), (0, 1, 0), "examine", "Five chambers. The cylinder turns with a dry little click."),
                 ("Grip", (0.066, -0.040, 0.0165), (0, 0, 1), "examine", "Wood grips, old and dark. Worn smooth where a thumb sits.")]}

def kitchen_knife(T):
    blade = Mat("Blade", "#ffffff", T["polished"], "metal")
    edge = Mat("Edge", "#e8ecf0", None, "metal")
    handle = Mat("Handle", "#ffffff", B % "black_plastic", "matte")
    rivet = Mat("Rivet", "#ffffff", B % "brushed_metal", "metal")
    P = []
    prof = [(0.0, 0.013), (-0.14, 0.011), (-0.185, 0.006), (-0.205, 0.0005), (-0.19, -0.006), (-0.15, -0.017), (-0.09, -0.026), (-0.02, -0.030), (0.0, -0.030)]
    P.append(extrude("Blade", prof, 0.0024, blade, 0.0009))
    P.append(sweep("Edge", [(-0.203, 0.0, 0), (-0.19, -0.0058, 0), (-0.15, -0.0166, 0), (-0.09, -0.0256, 0), (-0.02, -0.0296, 0), (-0.004, -0.0296, 0)], 0.0006, edge, 4))
    P.append(extrude("Bolster", [(0.0, 0.0145), (0.010, 0.0155), (0.013, 0.010), (0.013, -0.028), (0.009, -0.032), (0.0, -0.031)], 0.013, blade, 0.002))
    hp = [(0.012, 0.012), (0.06, 0.011), (0.10, 0.012), (0.122, 0.010), (0.128, 0.002), (0.127, -0.016), (0.118, -0.024), (0.08, -0.021), (0.04, -0.024), (0.012, -0.024)]
    P.append(extrude("Tang", hp, 0.003, blade, 0.0).at((0, 0, 0), s=(1.0, 1.04, 1)))
    P[-1].at((0, -0.0004, 0))
    P.append(extrude("Handle", hp, 0.0175, handle, 0.0045))
    for k, x in enumerate((0.035, 0.07, 0.105)):
        for sgn in (1, -1):
            P.append(lathe("Rivet %d%s" % (k + 1, "R" if sgn > 0 else "L"), [(0.0034, 0), (0.0032, 0.0006), (0.0, 0.001)], 8, rivet, 'z').at((x, -0.006, 0.0086 * sgn), s=(1, 1, sgn)))
    return P, {"name": "Kitchen Knife", "cat": "weapon", "desc": "An eight-inch kitchen knife. Better than nothing.",
               "pose": {"yaw": -20, "pitch": 30, "zoom": 1},
               "pins": [("Edge", (-0.12, -0.022, 0.0013), (0, 0, 1), "examine", "The edge is nicked in two places but still sharp."),
                        ("Handle", (0.07, -0.006, 0.009), (0, 0, 1), "examine", "Three rivets through a black handle.")],
               "note": "New weapon. Not placed in the game yet; the name and lines are placeholders."}

def claw_hammer(T):
    steel = Mat("Forged steel", "#ffffff", T["forged"], "metal")
    face = Mat("Polished face", "#ffffff", T["polished"], "metal")
    wood = Mat("Hickory", "#ffffff", B % "wood", "matte")
    rubber = Mat("Rubber grip", "#ffffff", B % "rubber_grip", "matte")
    P = []
    P.append(lathe("Handle", [(0.0, 0), (0.0155, 0.002), (0.0165, 0.010), (0.0150, 0.09), (0.0128, 0.20), (0.0118, 0.26), (0.0135, 0.285), (0.0135, 0.300)], 10, wood, 'x').at((0.03, 0, 0), s=(1, 1, 0.72)))
    ribs = [(0.0, 0)] + [(0.0172 if i % 2 else 0.0164, 0.004 + i * 0.006) for i in range(17)] + [(0.0155, 0.106), (0.014, 0.112)]
    P.append(lathe("Grip", ribs, 10, rubber, 'x', cap=True).at((0.031, 0, 0), s=(1, 1, 0.74)))
    hx = -0.278
    P.append(extrude("Head", [(-0.016, -0.016), (0.016, -0.016), (0.017, 0.012), (0.012, 0.020), (-0.012, 0.020), (-0.017, 0.012)], 0.024, steel, 0.003).at((hx, 0, 0)))
    P.append(lathe("Neck", [(0.0118, 0), (0.0128, 0.012), (0.0132, 0.020)], 8, steel, 'y').at((hx, 0.018, 0)))
    P.append(lathe("Face", [(0.0, 0), (0.0136, 0.0), (0.0145, 0.002), (0.0145, 0.0055), (0.0132, 0.007), (0.0, 0.0072)], 10, face, 'y').at((hx, 0.038, 0)))
    claw = [(-0.012, 0.0), (0.012, 0.0), (0.020, -0.026), (0.033, -0.052), (0.044, -0.066), (0.040, -0.071), (0.026, -0.060), (0.008, -0.040), (-0.004, -0.018)]
    for sgn in (1, -1):
        P.append(extrude("Claw " + ("R" if sgn > 0 else "L"), claw, 0.0095, steel, 0.0018).at((hx, -0.012, 0.0072 * sgn)))
    P.append(box("Wedge", 0.004, 0.0016, 0.020, steel).at((hx, -0.0165, 0)))
    return P, {"name": "Claw Hammer", "cat": "weapon", "desc": "A framing hammer from a garage. Heavy at the head.",
               "pose": {"yaw": -35, "pitch": 24, "zoom": 1},
               "pins": [("Face", (hx, 0.046, 0.0), (0, 1, 0), "examine", "The striking face is polished bright from use."),
                        ("Grip", (-0.01, 0.0, 0.0125), (0, 0, 1), "examine", "A cracked rubber grip, taped where it splits.")],
               "note": "New weapon. Not placed in the game yet; the name and lines are placeholders."}

def tire_iron(T):
    iron = Mat("Rusted steel", "#ffffff", T["rust_paint"], "matte")
    dark = Mat("Socket bore", "#0c0c0e", None, "matte")
    P = []
    path = [(0.20, 0, 0), (0.05, 0, 0), (-0.10, 0, 0), (-0.135, 0, 0)] + [(-0.135 - 0.03 * math.sin(math.radians(t)), 0.03 - 0.03 * math.cos(math.radians(t)), 0) for t in range(15, 91, 15)] + [(-0.165, 0.07, 0), (-0.165, 0.10, 0)]
    P.append(sweep("Bar", path, 0.0085, iron, 8))
    P.append(lathe("Socket", [(0.0095, 0), (0.0135, 0.008), (0.0135, 0.040), (0.0125, 0.043)], 6, iron, 'y', smooth=False, phase=math.pi / 6).at((-0.165, 0.095, 0)))
    P.append(lathe("Socket bore", [(0.0095, 0), (0.0095, 0.0008)], 6, dark, 'y', smooth=False, phase=math.pi / 6).at((-0.165, 0.1376, 0)))
    P.append(extrude("Pry end", [(0, -0.0085), (0.034, -0.012), (0.041, -0.0115), (0.041, 0.0115), (0.034, 0.012), (0, 0.0085)], 0.006, iron, 0.0012).at((0.195, 0, 0), r=(90, 0, 0)))
    return P, {"name": "Tire Iron", "cat": "weapon", "desc": "An L-shaped lug wrench. Flaked black paint over rust.",
               "pose": {"yaw": -30, "pitch": 26, "zoom": 1},
               "pins": [("Socket", (-0.165, 0.12, 0.0135), (0, 0, 1), "examine", "A lug socket on the short end."),
                        ("Pry end", (0.225, 0.003, 0.0), (0, 1, 0), "examine", "The other end is flattened for prying off hubcaps.")],
               "note": "New weapon. Not placed in the game yet; the name and lines are placeholders."}

def baseball_bat(T):
    ash = Mat("Ash", "#ffffff", T["ash"], "glossy")
    tape = Mat("Grip tape", "#ffffff", T["tape"], "matte")
    P = []
    pts = [(0.0, 0), (0.0215, 0.002), (0.0235, 0.007), (0.0225, 0.011), (0.0135, 0.016), (0.0128, 0.03), (0.0132, 0.24), (0.0165, 0.39), (0.025, 0.54), (0.0315, 0.65), (0.0330, 0.79), (0.0315, 0.826), (0.022, 0.836), (0.0, 0.838)]
    P.append(lathe("Bat", pts, 10, ash, 'x').at((0.419, 0, 0)))
    P.append(lathe("Tape", [(0.0142, 0), (0.0142, 0.19), (0.0137, 0.195)], 10, tape, 'x', cap=False).at((0.399, 0, 0)))
    return P, {"name": "Baseball Bat", "cat": "weapon", "desc": "A 33-inch wooden bat with friction tape on the handle.",
               "pose": {"yaw": -25, "pitch": 20, "zoom": 1},
               "pins": [("Bat", (-0.33, 0.033, 0.0), (0, 1, 0), "examine", "Dents and scuffs along the barrel."),
                        ("Tape", (0.30, 0.0, 0.0145), (0, 0, 1), "examine", "Black friction tape, wound tight.")],
               "note": "New weapon. Not placed in the game yet; the name and lines are placeholders."}

def pump_shotgun(T):
    steel = Mat("Blued steel", "#ffffff", T["blued_worn"], "metal")
    dark = Mat("Bore", "#0c0c0e", None, "matte")
    wood = Mat("Walnut stock", "#ffffff", T["walnut"], "glossy")
    fore = Mat("Forend", "#ffffff", T["grooved"], "matte")
    pad = Mat("Recoil pad", "#ffffff", T["pad"], "matte")
    brass = Mat("Brass bead", "#ffffff", B % "brass", "metal")
    P = []
    P.append(extrude("Receiver", [(-0.10, 0.034), (0.088, 0.034), (0.104, 0.022), (0.106, -0.018), (0.07, -0.028), (-0.10, -0.028)], 0.030, steel, 0.003))
    P.append(box("Ejection port", 0.052, 0.016, 0.001, dark).at((-0.025, 0.012, 0.0151)))
    P.append(lathe("Barrel", [(0.0115, 0), (0.0115, 0.035), (0.0098, 0.055), (0.0098, 0.512), (0.0094, 0.52)], 10, steel, 'x').at((-0.10, 0.021, 0)))
    P.append(lathe("Muzzle", [(0.0065, 0), (0.0065, 0.001)], 8, dark, 'x').at((-0.6195, 0.021, 0)))
    P.append(sweep("Rib", [(-0.15, 0.0315, 0), (-0.616, 0.0315, 0)], 0.0022, steel, 4, smooth=False))
    P.append(lathe("Bead", [(0.0, 0), (0.0022, 0.0012), (0.0, 0.0034)], 6, brass, 'y').at((-0.612, 0.032, 0)))
    P.append(lathe("Magazine tube", [(0.0105, 0), (0.0105, 0.40)], 10, steel, 'x').at((-0.10, -0.006, 0)))
    P.append(lathe("Magazine cap", [(0.0118, 0), (0.0122, 0.004), (0.0122, 0.020), (0.010, 0.026), (0.0, 0.027)], 10, steel, 'x').at((-0.50, -0.006, 0)))
    P.append(lathe("Barrel band", [(0.0108, 0), (0.0108, 0.012)], 8, steel, 'x', cap=False).at((-0.49, 0.008, 0), s=(1, 1.9, 1)))
    ribs = [(0.0, 0), (0.0195, 0.002)] + [(0.0205 if i % 2 else 0.0192, 0.008 + i * 0.0105) for i in range(14)] + [(0.0185, 0.158), (0.0, 0.16)]
    P.append(lathe("Forend", ribs, 10, fore, 'x').at((-0.14, 0.004, 0), s=(1, 1.22, 0.92)))
    stock = [(0.104, 0.024), (0.16, 0.018), (0.395, 0.024), (0.395, -0.106), (0.33, -0.092), (0.20, -0.050), (0.14, -0.048), (0.104, -0.022)]
    P.append(extrude("Stock", stock, 0.040, wood, 0.007))
    P.append(extrude("Recoil pad", [(0.0, 0.024), (0.016, 0.026), (0.016, -0.109), (0.0, -0.106)], 0.043, pad, 0.004).at((0.392, 0, 0)))
    P.append(sweep("Trigger guard", [(0.068, -0.026, 0)] + [(0.045 + 0.022 * math.cos(math.radians(t)), -0.030 + 0.016 * math.sin(math.radians(t)), 0) for t in range(0, -181, -20)] + [(0.022, -0.026, 0)], 0.0032, steel, 6))
    P.append(extrude("Trigger", [(0, 0), (0.005, 0), (0.004, -0.010), (0.0, -0.019), (-0.004, -0.020), (-0.002, -0.010)], 0.005, steel, 0.0008).at((0.046, -0.026, 0)))
    P.append(lathe("Safety", [(0.0035, 0), (0.0035, 0.034)], 6, steel, 'z').at((0.088, -0.022, -0.017)))
    return P, {"name": "Pump Shotgun", "cat": "weapon", "desc": "A 12-gauge pump. Worn walnut and blued steel.",
               "pose": {"yaw": -28, "pitch": 16, "zoom": 1},
               "pins": [("Forend", (-0.22, 0.004, 0.019), (0, 0, 1), "examine", "Rack it to chamber a shell."),
                        ("Stock", (0.28, -0.03, 0.021), (0, 0, 1), "examine", "Oiled walnut, scratched along the comb.")],
               "note": "New weapon. Not placed in the game yet; the name and lines are placeholders."}


# ------------------------------------------------------------------ essentials (v2 of the Chapter One items; names and lines kept)
def _text_tex(name, size, bg, lines, fg=(30, 30, 30), bands=()):
    """A small label texture: bg colour, optional (y0, y1, colour) bands, then text lines (y, text, colour)."""
    from PIL import ImageDraw
    im = Image.new("RGB", size, bg); d = ImageDraw.Draw(im)
    for y0, y1, c in bands: d.rectangle([0, y0, size[0], y1], fill=c)
    for y, t, c in lines: d.text((2, y), t, fill=c or fg)
    a = np.asarray(im, float)
    return _save(name, _noise(a, 8, len(name)))

def wrap01(part, r, h):
    """Wrap a lathe part's texture exactly once around and once along it, reading the right way round."""
    part.UV = np.stack([1 - part.UV[:, 0] / (2 * math.pi * r), 1 - part.UV[:, 1] / h], 1)
    return part

def flashlight(T, lit=True):
    body = Mat("Knurled body", "#ffffff", B % "knurled", "metal")
    alu = Mat("Head", "#ffffff", B % "brushed_metal", "metal")
    bezel = Mat("Bezel", "#ffffff", T["polished"], "metal")
    rubber = Mat("Rubber", "#ffffff", B % "rubber_grip", "matte")
    lens = Mat("Lens glass" if lit else "Lens dead glass", "#fff0b8" if lit else "#3a3a36", None, "glossy")
    refl = Mat("Reflector", "#e8ecf0" if lit else "#6a6e74", None, "metal")
    P = []
    P.append(lathe("Tail cap", [(0.0, 0), (0.0150, 0.0), (0.0172, 0.003), (0.0172, 0.020), (0.0166, 0.022)], 10, rubber, 'x').at((0.111, 0, 0)))
    P.append(lathe("Body", [(0.0162, 0), (0.0162, 0.13)], 10, body, 'x', cap=False).at((0.090, 0, 0)))
    P.append(lathe("Neck", [(0.0162, 0), (0.0180, 0.008), (0.0215, 0.026), (0.0228, 0.030)], 10, alu, 'x', cap=False).at((-0.040, 0, 0)))
    P.append(lathe("Head", [(0.0228, 0), (0.0230, 0.034), (0.0215, 0.036)], 10, alu, 'x', cap=False).at((-0.070, 0, 0)))
    P.append(lathe("Bezel ring", [(0.0215, 0), (0.0236, 0.002), (0.0236, 0.006), (0.0200, 0.0075), (0.0190, 0.007)], 12, bezel, 'x', cap=False).at((-0.104, 0, 0)))
    P.append(lathe("Reflector", [(0.0190, 0), (0.0060, 0.010), (0.0035, 0.011), (0.0, 0.011)], 10, refl, 'x', cap=False).at((-0.110, 0, 0)))
    P.append(lathe("Lens", [(0.0192, 0), (0.0192, 0.001)], 12, lens, 'x').at((-0.1095, 0, 0)))
    P.append(extrude("Switch boot", [(-0.010, 0.0), (0.010, 0.0), (0.008, 0.0045), (-0.008, 0.0045)], 0.012, rubber, 0.0015).at((-0.022, 0.0158, 0)))
    P.append(box("Switch collar", 0.030, 0.003, 0.016, alu, 0.001).at((-0.022, 0.0158, 0)))
    P.append(sweep("Lanyard loop", [(0.1375 + 0.006 * math.sin(math.radians(t)), 0.006 * math.cos(math.radians(t)) * 0, 0.006 * math.cos(math.radians(t))) for t in range(0, 361, 30)], 0.0011, bezel, 5, cap=False))
    if lit:
        info = {"name": "Flashlight", "replaces": "flashlight", "desc": "A heavy metal flashlight. The beam is yellow and doesn't reach far."}
    else:
        info = {"name": "Flashlight (no batteries)", "replaces": "flashlight_dead", "desc": "A heavy metal flashlight. Clicks. Nothing."}
    info.update({"cat": "item", "pose": {"yaw": -30, "pitch": 22, "zoom": 1},
                 "pins": [("Switch boot", (-0.022, 0.0205, 0.0), (0, 1, 0), "examine", "The switch clicks. Nothing, until there are batteries in it."),
                          ("Lens", (-0.111, 0.0, 0.0), (-1, 0, 0), "examine", "A plain glass lens over a dented reflector.")]})
    return P, info

def _d_cell(name, T, pos=(0, 0, 0), r=(0, 0, 0), tex="dcell"):
    wrap = Mat("Cell wrap" if tex == "dcell" else "Worn cell wrap", "#ffffff", T[tex], "glossy")
    steel = Mat("Terminal", "#c8ccd2", None, "metal")
    c = wrap01(lathe(name, [(0.0158, 0), (0.0166, 0.0012), (0.0166, 0.0588), (0.0158, 0.060)], 10, wrap, 'y', cap=True, uvs=1.0), 0.0166, 0.060)
    t = lathe(name + " terminal", [(0.0045, 0), (0.0045, 0.0015), (0.0035, 0.0022), (0.0, 0.0022)], 8, steel, 'y').at((0, 0.060, 0))
    b = lathe(name + " base", [(0.0, 0), (0.0145, 0), (0.0145, 0.0006)], 10, steel, 'y').at((0, -0.0006, 0))
    return [p.at(pos, r) for p in (c, t, b)]

def batteries(T):
    P = _d_cell("Cell 1", T, (-0.017, 0, 0)) + _d_cell("Cell 2", T, (0.010, -0.014, 0.012), (90, 0, 72))
    return P, {"name": "D Batteries", "replaces": "batteries", "cat": "item", "desc": "Two D batteries. A full charge for the flashlight.",
               "pose": {"yaw": -25, "pitch": 24, "zoom": 1},
               "pins": [("Cell 1", (-0.017, 0.03, 0.0167), (0, 0, 1), "examine", "Size D, 1.5 volts. Still sealed in their wrap.")]}

def battery_half(T):
    """A used D cell (the flashlight takes D): the same model as the fresh pair, with a scuffed, peeling wrap."""
    P = _d_cell("Cell", T, (0, 0, 0), (0, 0, 8), tex="dcell_worn")
    return P, {"name": "Battery (half charge)", "replaces": "battery_half", "cat": "item", "desc": "From Louis's coat pocket. Half a charge, maybe.",
               "pose": {"yaw": -20, "pitch": 18, "zoom": 1},
               "pins": [("Cell", (0.0, 0.03, 0.0167), (0, 0, 1), "examine", "The wrapper is scuffed and peeling at the seam.")]}

def _round(name, T, pos=(0, 0, 0), r=(0, 0, 0)):
    brass = Mat("Brass case", "#ffffff", B % "brass", "metal")
    lead = Mat("Lead", "#8a8a90", None, "metal")
    primer = Mat("Primer", "#c0c4ca", None, "metal")
    case = lathe(name, [(0.0, 0), (0.0055, 0), (0.0055, 0.0012), (0.0047, 0.0016), (0.0048, 0.0295)], 6, brass, 'y', cap=False)
    bul = lathe(name + " bullet", [(0.0045, 0), (0.0045, 0.004), (0.0038, 0.0075), (0.0022, 0.0098), (0.0, 0.0104)], 6, lead, 'y').at((0, 0.0295, 0))
    pr = lathe(name + " primer", [(0.0, 0), (0.0021, 0), (0.0021, 0.0003)], 6, primer, 'y').at((0, -0.0003, 0))
    return [p.at(pos, r) for p in (case, bul, pr)]

def ammo(T):
    card_m = Mat("Cardboard", "#ffffff", B % "cardboard", "matte")
    label = Mat("Box label", "#ffffff", T["ammo_label"], "matte")
    tray = Mat("Tray", "#d8d0bc", None, "matte")
    P = []
    w, d, h, t = 0.058, 0.040, 0.030, 0.0016
    P.append(box("Box bottom", w, t, d, card_m).at((0, -h / 2, 0)))
    P.append(box("Box back", w, h, t, card_m).at((0, 0, -d / 2)))
    P.append(box("Box front", w, h, t, card_m).at((0, 0, d / 2)))
    P.append(box("Box left", t, h, d, card_m).at((-w / 2, 0, 0)))
    P.append(box("Box right", t, h, d, card_m).at((w / 2, 0, 0)))
    P.append(card("Box label", w * 0.96, h * 0.8, label).at((0, 0, d / 2 + t / 2 + 0.0003)))
    P.append(box("Tray", w - 2 * t, 0.002, d - 2 * t, tray).at((0, -0.004, 0)))
    P.append(box("Lid flap", w, t, d, card_m).at((0, h / 2 + d / 2 * 0.95, -d / 2 - 0.0005 - d / 2 * 0.25), r=(-72, 0, 0)))
    n = 0
    for i in range(5):
        for j in range(3):
            if (i, j) in ((4, 2), (3, 2), (4, 1)): continue     # a few already gone
            n += 1
            P += _round("Round %d" % n, T, (-0.0225 + i * 0.0112, -0.0115, -0.0115 + j * 0.0115))
    P += _round("Loose round", T, (0.010, -0.015 - 0.0055 + 0.0, 0.034), (90, 0, 104))
    P += _round("Loose round 2", T, (-0.016, -0.0155, 0.029), (90, 0, 62))
    return P, {"name": ".38 Rounds", "replaces": "ammo", "cat": "item", "desc": "Loose .38 cartridges.",
               "pose": {"yaw": -28, "pitch": 34, "zoom": 1},
               "pins": [("Box label", (0.0, 0.0, 0.022), (0, 0, 1), "examine", ".38 Special. A cardboard box, half empty."),
                        ("Round 1", (-0.0225, 0.03, -0.0115), (0, 1, 0), "examine", "Round-nose lead bullets in brass cases.")]}

def medicine(T):
    amber = Mat("Amber glass", "#d8701c", None, "glass")
    cap = Mat("Cap", "#f2f0ea", None, "matte")
    label = Mat("Label", "#ffffff", T["pill_label"], "matte")
    pill = Mat("Pill", "#f4f4f0", None, "matte")
    P = []
    P.append(lathe("Bottle", [(0.0, 0), (0.0160, 0.0), (0.0172, 0.002), (0.0172, 0.056), (0.0160, 0.058), (0.0150, 0.062)], 12, amber, 'y'))
    ribs = [(0.0, 0.0), (0.0185, 0.0)] + [(0.0190 if k % 2 else 0.0182, 0.002 + k * 0.0016) for k in range(10)] + [(0.0175, 0.0185), (0.0, 0.0190)]
    P.append(lathe("Cap", ribs, 12, cap, 'y').at((0, 0.058, 0)))
    lab = lathe("Label", [(0.0180, 0), (0.0180, 0.038)], 12, label, 'y', cap=False, uvs=1.0)
    wrap01(lab, 0.0180, 0.038)
    P.append(lab.at((0, 0.010, 0), (0, 92, 0)))
    for k, (x, y, z, rr) in enumerate([(-0.004, 0.006, 0.003, 20), (0.005, 0.006, -0.004, 70), (0.0, 0.0115, 0.0, 40)]):
        q = lathe("Pill %d" % (k + 1), [(0.0, 0), (0.0035, 0.0012), (0.0042, 0.0042), (0.0042, 0.0118), (0.0035, 0.0148), (0.0, 0.016)], 6, pill, 'x', phase=0.3)
        P.append(q.at((0.008, 0, 0)).at((x, y, z), (0, rr, 0)))
    return P, {"name": "Pills", "replaces": "medicine", "cat": "item", "desc": "An orange prescription bottle, a few left. Takes the edge off. (Heals a little.)",
               "pose": {"yaw": -20, "pitch": 18, "zoom": 1},
               "pins": [("Label", (0.0, 0.030, 0.0176), (0, 0, 1), "examine", "TAKE ONE AS NEEDED FOR PAIN. REFILLS: 0.")]}

def _key(name, mat, head="round", length=0.042, head_mat=None, bits=(2, 1, 3, 1, 2)):
    """A flat key along -X from a head at the origin. head: round / square / rubber."""
    hw = 0.012
    prof = [(0.0, 0.0028)]
    step = (length - 0.006) / len(bits)
    x = 0.0
    for b in bits:
        prof += [(-x - step * 0.2, -0.0040), (-x - step * 0.5, -0.0040 + 0.0011 * b), (-x - step * 0.8, -0.0040)]
        x += step
    prof += [(-length + 0.004, -0.0040), (-length, -0.0015), (-length, 0.0010), (-length + 0.003, 0.0028)]
    prof = prof[::-1]
    blade = extrude(name + " blade", [(px, py) for px, py in prof] + [(0.002, 0.0028), (0.002, -0.0040)][::-1][::-1], 0.0022, mat, 0.0005)
    P = [blade]
    groove = box(name + " groove", length * 0.75, 0.0012, 0.0005, Mat("Key groove", "#2a2a2c", None, "matte")).at((-length * 0.45, -0.0004, 0.0011))
    P.append(groove)
    hm = head_mat or mat
    if head == "square":
        P.append(extrude(name, [(0.0, -0.007), (0.016, -0.009), (0.022, -0.006), (0.022, 0.006), (0.016, 0.009), (0.0, 0.007)], 0.0024, hm, 0.0006))
    elif head == "rubber":
        P.append(extrude(name, arc(0.012, 0, 0.012, 90, 270, 6) + [(0.008, -0.010), (0.026, -0.008), (0.028, 0.0), (0.026, 0.008), (0.008, 0.010)][::-1][::-1], 0.0068, hm, 0.0018))
    else:
        P.append(extrude(name, arc(0.011, 0, 0.0105, 0, 360, 10)[:-1], 0.0024, hm, 0.0006))
    hole = Mat("Hole", "#0c0c0e", None, "matte")
    hx = 0.017 if head == "round" else 0.019 if head == "square" else 0.021
    th = 0.0069 if head == "rubber" else 0.0025
    P.append(lathe(name + " hole", [(0.0026, 0), (0.0026, th)], 6, hole, 'z').at((hx, 0, -th / 2)))
    return P, hx

def _ring(name, r, T, pos):
    steel = Mat("Split ring", "#a8acb2", None, "metal")
    pts = [(r * math.cos(math.radians(t)), 0.0002 * t / 360 * 3, r * math.sin(math.radians(t))) for t in range(0, 711, 30)]
    return sweep(name, pts, 0.0009, steel, 5, cap=True).at(pos, (90, 0, 0))

def house_keys(T):
    brass = Mat("Brass key", "#c09a48", B % "brass", "metal")
    nickel = Mat("Nickel key", "#e4e6ea", B % "brushed_metal", "metal")
    P = []
    k1, hx1 = _key("Brass key", brass, "round", 0.040, bits=(3, 1, 2, 3, 1))
    for p in k1: p.at((-hx1, 0, 0)).at((0, 0, 0), (0, 0, -150))
    k2, hx2 = _key("Steel key", nickel, "square", 0.044, bits=(1, 3, 2, 1, 3))
    for p in k2: p.at((-hx2, 0, 0)).at((0, 0, 0.003), (0, 0, -55))
    P += k1 + k2
    P.append(_ring("Ring", 0.012, T, (0.0, 0.0, 0.0015)).at((0.0, 0, 0)))
    for p in P: p.at((0.0, 0.0, 0.0), (0, 0, 0))
    # the ring threads both holes: shift it so it passes through them
    P[-1].at((-0.012 * 0, 0, 0))
    return P, {"name": "House keys", "replaces": "house_keys", "cat": "key", "desc": "Front door and back door. The brass one sticks.",
               "pose": {"yaw": -10, "pitch": 52, "zoom": 1},
               "pins": [("Brass key blade", (0.04, 0.02, 0.002), (0, 0, 1), "examine", "The brass one is bent a little at the tip.")]}

def truck_keys(T):
    nickel = Mat("Nickel key", "#e4e6ea", B % "brushed_metal", "metal")
    head = Mat("Rubber head", "#1c1c1e", None, "matte")
    fob = Mat("Red fob", "#ffffff", T["fob"], "glossy")
    P = []
    k1, h1 = _key("Ignition key", nickel, "rubber", 0.046, head_mat=head, bits=(2, 3, 1, 2, 3))
    for p in k1: p.at((-h1, 0, 0)).at((0, 0, 0), (0, 0, -120))
    k2, h2 = _key("Door key", nickel, "square", 0.040, bits=(3, 2, 1, 3, 2))
    for p in k2: p.at((-h2, 0, 0)).at((0, 0, 0.004), (0, 0, -165))
    P += k1 + k2
    P.append(_ring("Ring", 0.0135, T, (0, 0, 0.002)))
    fp = [(0.0, -0.004), (0.010, -0.0125), (0.052, -0.0125), (0.058, -0.008), (0.058, 0.008), (0.052, 0.0125), (0.010, 0.0125), (0.0, 0.004)]
    f = extrude("Fob", fp, 0.0045, fob, 0.0012, uvs=1.0)
    f.UV = np.stack([(f.V[:, 0]) / 0.058, 0.5 - f.V[:, 1] / 0.025], 1)
    P.append(f.at((0.004, 0, -0.001), (0, 0, 35)))
    strap = Mat("Fob strap", "#7a1614", None, "matte")
    P.append(sweep("Fob strap", [(0.0045 + 0.007 * math.cos(math.radians(t)) * 0.6, 0.0 + 0.007 * math.sin(math.radians(t)), -0.001) for t in range(90, 271, 30)], 0.0016, strap, 5).at((0, 0, 0), (0, 0, 35)))
    return P, {"name": "Truck keys", "replaces": "truck_keys", "cat": "key", "desc": "A ring of keys on a red fob, from Louis's safe.",
               "pose": {"yaw": -10, "pitch": 52, "zoom": 1},
               "pins": [("Fob", (0.024, 0.028, 0.0015), (0, 0, 1), "examine", "A red rubber fob, cracked with age. FERMIN in faded marker.")]}

def _pill_label():
    """The prescription label, its text in one block on the front (the middle of the wrap), so it reads at the pose."""
    from PIL import ImageDraw
    im = Image.new("RGB", (256, 64), (242, 239, 230)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 256, 8], fill=(200, 58, 42))
    for k, t in enumerate(["TAKE ONE", "AS NEEDED", "FOR PAIN.", "REFILLS: 0"]):
        w = d.textlength(t)
        d.text((128 - w / 2, 12 + k * 12), t, fill=(30, 30, 30))
    return _save("pill_label", _noise(np.asarray(im, float), 6, 77))

def essential_textures(T):
    T["dcell"] = _text_tex("dcell", (64, 64), (24, 24, 26), [(30, "D  1.5V", (220, 200, 140)), (42, "ALKALINE", (150, 150, 150))], bands=((0, 14, (186, 140, 46)),))
    w = np.asarray(Image.open(T["dcell"].replace("res://", ROOT + "/")), float).copy()
    r = _rng(31)
    for _ in range(26):                                   # scuffs and lint
        y, x = r.integers(0, 64), r.integers(0, 64); w[y, x:x + r.integers(2, 7)] = (90, 88, 84)
    w[:, 58:61] = (150, 150, 152)                         # the wrap peeling back at the seam: bare steel
    w[18:46, 56:58] = (60, 60, 62)
    T["dcell_worn"] = _save("dcell_worn", w * 0.92)
    T["ammo_label"] = _text_tex("ammo_label", (64, 32), (226, 216, 190), [(4, ".38 SPECIAL", (120, 24, 20)), (16, "50 CTGS", (40, 40, 40))], bands=((0, 2, (120, 24, 20)), (29, 31, (120, 24, 20))))
    T["pill_label"] = _pill_label()
    T["box22"] = _text_tex("box22", (64, 32), (40, 70, 130), [(4, " .22 LR", (240, 230, 200)), (16, " 50", (240, 230, 200))], bands=((0, 2, (230, 200, 60)),))
    T["fob"] = _text_tex("fob", (64, 32), (150, 30, 26), [(10, " FERMIN", (210, 190, 180))])
    return T

# ------------------------------------------------------------------ story items
# Writing on paper is a neutral, illegible placeholder: pages and notes use UV 0..1 over the sheet so a texture override
# (ItemModels.build(key, {"Page": {"tex": t}})) can put the real words on without touching the model.
def _scribble(name, size, bg, ink, lines=True, margin=True, rows=None, seed=1, stains=0, yellow=0.0):
    W, H = size
    a = np.zeros((H, W, 3)); a[:] = bg
    yy, xx = np.mgrid[0:H, 0:W]
    a *= (1 - yellow * (yy / H) ** 2)[..., None]
    if lines:
        for y in range(10, H, 6): a[y] = a[y] * .6 + np.array((150, 170, 200)) * .4
    if margin: a[:, 10] = a[:, 10] * .5 + np.array((200, 110, 110)) * .5
    r = _rng(seed)
    for y in (rows if rows is not None else range(15, H - 4, 6)):
        x = 13 + r.integers(0, 3); end = W - 4 - r.integers(0, W // 3)
        while x < end:
            w = r.integers(3, 10)
            for k in range(w):
                yo = int(round(math.sin((x + k) * 1.3 + seed) * 1.2))
                if 0 <= y - 1 + yo < H and x + k < W: a[y - 1 + yo, x + k] = ink
            x += w + r.integers(2, 4)
    for _ in range(stains):
        cy, cx, rad = r.integers(0, H), r.integers(0, W), r.integers(4, 10)
        ring = np.abs(np.hypot(yy - cy, xx - cx) - rad) < 1.2
        a[ring] *= np.array((.86, .8, .7))
    return _save(name, _noise(a, 6, seed))

def _sheet(name, w, h, mat, nx=8, ny=10, bend=None, torn=None, thick=0.0003):
    """A paper sheet (XZ plane, lying flat, facing +Y), UV 0..1. torn: {"top"/"bottom"/"left"/"right": depth} gives
    ragged edges; bend(x, z) lifts it (curl, creases, crumples)."""
    p = card(name, w, h, mat, nx, ny, thick=thick)
    r = _rng(zlib.crc32(name.encode()) % 1000)
    torn = torn or {}
    jag = {k: r.random(max(nx, ny) + 1) * v for k, v in torn.items()}
    V = p.V
    for i in range(len(V)):
        x, y = V[i, 0], V[i, 1]
        ix = int(round((x + w / 2) / w * nx)); iy = int(round((y + h / 2) / h * ny))
        if "top" in torn: V[i, 1] -= jag["top"][ix] * ((y + h / 2) / h) ** 3
        if "bottom" in torn: V[i, 1] += jag["bottom"][ix] * ((h / 2 - y) / h) ** 3
        if "right" in torn: V[i, 0] -= jag["right"][iy] * ((x + w / 2) / w) ** 3
        if "left" in torn: V[i, 0] += jag["left"][iy] * ((w / 2 - x) / w) ** 3
    if bend:
        for i in range(len(V)): V[i, 2] += bend(V[i, 0], V[i, 1])
    return p.at(r=(-90, 0, 0))        # XY sheet -> lying in XZ, front facing +Y

def picture_frame(T, broken=False):
    wood = Mat("Frame wood", "#ffffff", T["walnut"], "glossy")
    matb = Mat("Mat board", "#e8e2d4", B % "paper", "matte")
    glass = Mat("Frame glass", "#cfdde6", None, "glass")
    back = Mat("Backing", "#ffffff", B % "cardboard", "matte")
    photo = Mat("Print", "#ffffff", B % "photo", "matte")
    P = []
    W, H, bw, d = 0.150, 0.200, 0.018, 0.016          # a 5 x 7 frame standing up, facing -X... we face it +Z
    prof = [(0, 0), (bw, 0), (bw, d * 0.55), (bw * 0.55, d), (0.002, d), (0, d * 0.8)]   # moulding cross-section
    def bar(name, L, pos, rz):
        q = extrude(name, [(-L / 2 + 0, 0)] + [(L / 2, 0)] + [(L / 2 - bw, bw)] + [(-L / 2 + bw, bw)], d, wood, 0.0025)
        return q.at(pos, (0, 0, rz))
    P.append(bar("Frame bottom", W, (0, -H / 2, 0), 0))
    P.append(bar("Frame top", W, (0, H / 2, 0), 180))
    P.append(bar("Frame left", H, (-W / 2, 0, 0), -90))
    P.append(bar("Frame right", H, (W / 2, 0, 0), 90))
    iw, ih = W - 2 * bw + 0.004, H - 2 * bw + 0.004
    mat_out = card("Mat board", iw, ih, matb, 1, 1).at((0, 0, 0.0015))
    P.append(mat_out)
    P.append(card("Print", 0.089, 0.108, photo, 1, 1).at((0, 0.004, 0.0020)))
    P.append(box("Backing", iw, ih, 0.003, back).at((0, 0, -0.004)))
    P.append(extrude("Easel stand", [(-0.02, 0), (0.02, 0), (0.008, 0.13), (-0.008, 0.13)], 0.003, back, 0.0).at((0, -H / 2 + 0.005, -0.006), (-75, 0, 0)).at((0, 0, 0)))
    P[-1].at((0, 0.0, -0.002))
    if not broken:
        P.append(card("Glass", iw, ih, glass, 1, 1).at((0, 0, 0.0045)))
        info = {"name": "Picture Frame", "desc": "A wooden 5 x 7 frame with a photo behind the glass.", "pins": [
            ("Print", (0.0, 0.03, 0.005), (0, 0, 1), "examine", "A photo behind the glass. (Swap the print per story beat.)")]}
    else:
        r = _rng(42)
        cx, cy = 0.018, 0.03                          # the impact point; shards fan out from it
        corners = [(-iw / 2, -ih / 2), (iw / 2, -ih / 2), (iw / 2, ih / 2), (-iw / 2, ih / 2)]
        ring = []
        for k in range(4):
            a, b = corners[k], corners[(k + 1) % 4]
            for t in (0, .35, .7):
                ring.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        n = 0
        for k in range(len(ring)):
            if k in (3, 8): continue                 # two shards fell out
            a, b = ring[k], ring[(k + 1) % len(ring)]
            jx, jy = cx + r.normal(0, 0.004), cy + r.normal(0, 0.004)
            n += 1
            sh = extrude("Glass shard %d" % n, [(jx, jy), a, b], 0.0012, glass, 0.0)
            tilt = r.normal(0, 3)
            P.append(sh.at((0, 0, 0.0045 + r.random() * 0.001)).at((0, 0, 0), (tilt * 0.2, tilt * 0.2, 0)))
        for k in range(3):                            # loose shards lying in front
            a = r.random() * 6.28
            q = extrude("Loose shard %d" % (k + 1), [(0, 0), (0.012 + r.random() * 0.01, 0.003), (0.004, 0.014 + r.random() * 0.008)], 0.0012, glass, 0.0)
            P.append(q.at((0, 0, 0), (90, 0, math.degrees(a))).at((-0.04 + k * 0.035, -H / 2 - 0.006, 0.03 + k * 0.006)))
        P[0].at((0, 0, 0), (0, 0, 0))
        info = {"name": "Picture Frame (broken)", "desc": "The glass is smashed out of the frame. The photo is still inside.", "pins": [
            ("Glass shard 1", (cx, cy, 0.006), (0, 0, 1), "examine", "Cracked out from one point, like something struck it."),
            ("Print", (0.0, -0.03, 0.003), (0, 0, 1), "examine", "A photo behind the broken glass. (Swap the print per story beat.)")]}
    info.update({"cat": "story", "pose": {"yaw": -18, "pitch": 8, "zoom": 1},
                 "note": "Story prop. The print is a placeholder: override 'Print' with ItemModels.photo_print(...) per beat."})
    return P, info

def journal(T):
    leather = Mat("Cover", "#ffffff", B % "leather", "matte")
    strapm = Mat("Strap", "#ffffff", B % "leather", "matte")
    pages = Mat("Page edges", "#ffffff", T["page_edges"], "matte")
    ribbon = Mat("Ribbon", "#8a1e1e", None, "matte")
    P = []
    W, L, t = 0.130, 0.190, 0.0022                  # X across, Z long, Y thickness
    cover = [box("Cover front", W, t, L, leather, 0.0008).at((0, 0.0079, 0)),
             box("Cover back", W, t, L, leather, 0.0008).at((0, -0.0079, 0)),
             lathe("Cover spine", [(0.009, 0), (0.009, L)], 8, leather, 'z', cap=False).at((-W / 2 + 0.001, 0, -L / 2), s=(0.45, 1, 1))]
    P.append(merge("Cover", cover))
    P.append(box("Pages", W - 0.006, 0.0136, L - 0.006, pages, 0.0006).at((0.0015, 0, 0)))
    P.append(box("Strap", 0.012, 0.0185, L + 0.0015, strapm, 0.0010).at((W * 0.36, 0, 0)))
    rib = card("Ribbon", 0.006, 0.042, ribbon, 1, 4, bend=lambda x, y: 0.003 * math.sin(y * 60)).at((0, 0, 0), (-90, 0, 8))
    P.append(rib.at((0.02, -0.0012, L / 2 + 0.018)))
    return P, {"name": "Norah's journal", "replaces": "journal", "cat": "story", "desc": "Addie's week, Pickle, work, Louis and the porch step.",
               "pose": {"yaw": -30, "pitch": 32, "zoom": 1},
               "pins": [("Strap", (W * 0.36, 0.0095, 0.03), (0, 1, 0), "examine", "An elastic strap holds it shut. The leather is soft at the corners.")]}

def notebook(T):
    card_m = Mat("Notebook cover", "#ffffff", B % "cardboard", "matte")
    coil = Mat("Spiral wire", "#b0b4ba", None, "metal")
    lp = Mat("Page", "#ffffff", T["notebook_page"], "matte")
    rp = Mat("Page right", "#ffffff", T["notebook_page2"], "matte")
    P = []
    W, L = 0.105, 0.150                               # a pocket spiral notebook lying open, the spiral along Z at x=0
    curl = lambda x, y: 0.003 * (1 - (abs(x) / (W)) ** 0.5)
    P.append(_sheet("Page", W, L, lp, 6, 8, bend=lambda x, y: 0.0025 * ((x + W / 2) / W) ** 0.5).at((-W / 2 - 0.003, 0.0045, 0)))
    P.append(_sheet("Page right", W, L, rp, 6, 8, bend=lambda x, y: 0.0025 * ((W / 2 - x) / W) ** 0.5).at((W / 2 + 0.003, 0.0045, 0)))
    P.append(box("Page block left", W, 0.003, L, Mat("Page edges", "#ffffff", T["page_edges"], "matte")).at((-W / 2 - 0.003, 0.0026, 0)))
    P.append(box("Page block right", W, 0.002, L, Mat("Page edges", "#ffffff", T["page_edges"], "matte")).at((W / 2 + 0.003, 0.0021, 0)))
    P.append(box("Cover", 2 * W + 0.010, 0.0012, L + 0.003, card_m).at((0, 0.0006, 0)))
    for k in range(17):
        z = -L / 2 + 0.008 + k * (L - 0.016) / 16
        pts = [(0.0055 * math.cos(math.radians(a)), 0.0055 + 0.0055 * math.sin(math.radians(a)), z + 0.001 * a / 360) for a in range(-200, 21, 44)]
        P.append(sweep("Spiral %d" % (k + 1), pts, 0.0006, coil, 3, cap=False))
    return P, {"name": "Notebook", "cat": "story", "desc": "A small spiral notebook, lying open.",
               "pose": {"yaw": -20, "pitch": 55, "zoom": 1},
               "pins": [("Page", (-0.05, 0.007, 0.0), (0, 1, 0), "examine", "Handwriting fills the page. (Placeholder: override 'Page' / 'Page right'.)")],
               "note": "Story prop. Pages show placeholder scribble: override 'Page' and 'Page right' with the real writing."}

def note_torn(T):
    m = Mat("Note", "#ffffff", T["note_torn"], "matte")
    sh = _sheet("Note", 0.105, 0.085, m, 8, 7, torn={"top": 0.006, "right": 0.004},
                bend=lambda x, y: 0.004 * (x / 0.1) ** 2 + 0.002 * math.sin(y * 40))
    return [sh], {"name": "Torn Note", "cat": "story", "desc": "A scrap torn from a lined pad.", "pose": {"yaw": -10, "pitch": 60, "zoom": 1},
                  "pins": [("Note", (0.0, 0.004, 0.0), (0, 1, 0), "examine", "Hurried handwriting. (Placeholder: override 'Note'.)")],
                  "note": "Story prop. Writing is placeholder scribble: override 'Note'."}

def note_crumpled(T):
    m = Mat("Note", "#ffffff", T["note_crumpled"], "matte")
    r = _rng(5); bumps = [(r.uniform(-.06, .06), r.uniform(-.07, .07), r.uniform(-.004, .005), r.uniform(.01, .03)) for _ in range(14)]
    def crumple(x, y):
        return sum(h * math.exp(-((x - bx) ** 2 + (y - by) ** 2) / (2 * s * s)) for bx, by, h, s in bumps) + 0.0015 * abs(math.sin(x * 70 + y * 30))
    sh = _sheet("Note", 0.135, 0.17, m, 12, 14, torn={"left": 0.003}, bend=crumple)
    return [sh], {"name": "Crumpled Note", "cat": "story", "desc": "A page that was balled up and smoothed out again.", "pose": {"yaw": -10, "pitch": 55, "zoom": 1},
                  "pins": [("Note", (0.0, 0.006, 0.0), (0, 1, 0), "examine", "Creases run through the words. (Placeholder: override 'Note'.)")],
                  "note": "Story prop. Writing is placeholder scribble: override 'Note'."}

def note_folded(T):
    m = Mat("Note", "#ffffff", T["note_folded"], "matte")
    def fold(x, y):
        return 0.012 * max(0, -x / 0.06) ** 1.0 * 0 + (0.010 * abs(x) / 0.06 if x < 0 else 0) + 0.003 * (1 - abs(y) / 0.07)
    sh = _sheet("Note", 0.110, 0.140, m, 10, 10, torn={"bottom": 0.004}, bend=lambda x, y: (0.016 * (-x / 0.055) if x < 0 else 0.0) + 0.0025 * (abs(y) / 0.07) ** 2)
    return [sh], {"name": "Folded Note", "cat": "story", "desc": "A note folded in half, half open.", "pose": {"yaw": -15, "pitch": 45, "zoom": 1},
                  "pins": [("Note", (0.02, 0.004, 0.0), (0, 1, 0), "examine", "Written in pencil. (Placeholder: override 'Note'.)")],
                  "note": "Story prop. Writing is placeholder scribble: override 'Note'."}

def photo(T):
    printm = Mat("Print", "#ffffff", B % "photo", "matte")
    backm = Mat("Print back", "#2a2a2c", None, "matte")
    curl = lambda x, y: 0.0035 * (y / 0.053) ** 2
    front = card("Print", 0.088, 0.107, printm, 4, 5, bend=curl).at((0, 0, 0), (-90, 0, 0))
    backc = card("Print back", 0.088, 0.107, backm, 4, 5, bend=lambda x, y: curl(x, y) - 0.0006).at((0, 0, 0), (-90, 0, 0))
    backc.F = backc.F[:, ::-1]
    return [front.at((0, 0.0006, 0)), backc], {"name": "Photo", "replaces": "photo", "cat": "story", "desc": "An instant photo, a little curled.",
               "pose": {"yaw": -10, "pitch": 60, "zoom": 1}, "pins": []}

def rosary(T):
    bead = Mat("Bead", "#6a4630", None, "glossy")
    big = Mat("Our Father bead", "#3a2418", None, "glossy")
    chain = Mat("Chain", "#9a9ea4", None, "metal")
    tagm = Mat("Paper tag", "#ffffff", T["rosary_tag"], "matte")
    P = []
    def sphere(name, r, mat, pos):
        return lathe(name, [(0, -r), (r * .85, -r * .45), (r * .85, r * .45), (0, r)], 5, mat, 'y').at(pos)
    # the loop: 5 decades of 10 with a larger bead between, laid out as a slack teardrop
    loop = []
    N = 55
    for k in range(N):
        t = 2 * math.pi * k / N
        loop.append((0.048 * math.sin(t), 0.0, -0.035 - 0.055 * math.cos(t) + 0.012 * math.cos(2 * t)))
    loop = np.array(loop)
    P.append(sweep("Chain", np.vstack([loop, loop[:1]]), 0.0005, chain, 3, cap=False))
    for k in range(N):
        if k == 0: continue                                  # the centrepiece sits here
        nm, rr, m = ("Bead %d" % k, 0.0042, bead) if k % 11 else ("Bead %d" % k, 0.0055, big)
        P.append(sphere(nm, rr, m, loop[k]))
    top = loop[0]
    P.append(extrude("Centrepiece", [(-0.006, 0), (0.006, 0), (0.007, 0.006), (0, 0.010), (-0.007, 0.006)], 0.003, chain, 0.0006).at((0, 0, 0), (90, 0, 0)).at((top[0], 0.0, top[2] + 0.004)))
    tail = [top + np.array([0, 0, 0.012 + 0.011 * j]) for j in range(6)]
    P.append(sweep("Pendant chain", tail, 0.0005, chain, 3, cap=False))
    for j, q in enumerate(tail[1:5]):
        P.append(sphere("Pendant bead %d" % (j + 1), 0.0055 if j in (0, 3) else 0.0042, big if j in (0, 3) else bead, q))
    cz = tail[-1][2] + 0.024
    cross = merge("Cross", [box("c1", 0.007, 0.003, 0.040, chain, 0.0008).at((0, 0, cz)), box("c2", 0.024, 0.003, 0.007, chain, 0.0008).at((0, 0, cz - 0.008))])
    P.append(cross)
    tg = card("Paper tag", 0.030, 0.018, tagm, 2, 1, bend=lambda x, y: 0.0012 * (x / 0.015) ** 2).at((0, 0, 0), (-90, 0, 22)).at((0.024, 0.0012, cz + 0.004))
    P.append(tg)
    P.append(sweep("Tag string", [(0.0035, 0.001, cz - 0.004), (0.012, 0.0015, cz - 0.002), (0.014, 0.0012, cz + 0.002)], 0.0004, Mat("String", "#d8cfb4", None, "matte"), 3))
    return P, {"name": "Louis's Rosary", "replaces": "rosary", "cat": "story", "desc": "Worn smooth. A paper tag: \"Rose's. For keeping.\"",
               "pose": {"yaw": -10, "pitch": 58, "zoom": 1},
               "pins": [("Paper tag", (0.024, 0.003, cz + 0.004), (0, 1, 0), "examine", "A paper tag on the cross, in Louis's hand: \"Rose's. For keeping.\"")]}

def story_textures(T):
    T["page_edges"] = _scribble("page_edges", (32, 32), (226, 220, 204), (226, 220, 204), lines=False, margin=False, rows=[], seed=3)
    a = np.asarray(Image.open(T["page_edges"].replace("res://", ROOT + "/")), float).copy()
    for y in range(0, 32, 2): a[y] *= .9
    T["page_edges"] = _save("page_edges", a)
    T["notebook_page"] = _scribble("notebook_page", (64, 96), (236, 230, 214), (40, 50, 110), seed=11, yellow=.05)
    T["notebook_page2"] = _scribble("notebook_page2", (64, 96), (236, 230, 214), (40, 50, 110), rows=range(15, 60, 6), seed=12, yellow=.05)
    T["note_torn"] = _scribble("note_torn", (64, 64), (232, 226, 206), (30, 30, 40), rows=range(16, 52, 6), seed=21, yellow=.12)
    T["note_crumpled"] = _scribble("note_crumpled", (64, 80), (226, 220, 200), (60, 40, 30), seed=22, stains=2, yellow=.2)
    T["note_folded"] = _scribble("note_folded", (64, 80), (228, 224, 210), (80, 80, 84), lines=False, margin=False, rows=range(14, 66, 7), seed=23, yellow=.1)
    from PIL import ImageDraw
    im = Image.new("RGB", (64, 40), (222, 210, 178)); d = ImageDraw.Draw(im)
    d.text((3, 8), "Rose's.", fill=(60, 40, 30)); d.text((3, 21), "For keeping.", fill=(60, 40, 30))
    T["rosary_tag"] = _save("rosary_tag", _noise(np.asarray(im, float), 8, 31))
    return T

# ------------------------------------------------------------------ more weapons (late-1990s house and garage finds; names and lines are placeholders)
def more_weapon_textures(T):
    s = 64; yy, xx = np.mgrid[0:s, 0:s]; r = _rng(50)
    a = np.zeros((s, s, 3)); a[:] = (150, 28, 24)                     # red paint, chipped to grey steel
    m = np.kron(_rng(51).random((16, 16)) < .22, np.ones((4, 4), bool)); a[m] = (84, 84, 88)
    T["red_chipped"] = _save("red_chipped", _noise(a, 16, 52))
    a = np.zeros((s, s, 3)); a[:] = (226, 92, 24); a[(yy % 16) == 0] *= .85       # flare-gun orange plastic
    T["orange_plastic"] = _save("orange_plastic", _noise(a, 10, 53))
    a = np.zeros((s, s, 3)); a[:] = (96, 98, 96)                       # galvanised pipe: spangled grey, rust at the joints
    for _ in range(80):
        y, x = r.integers(0, s), r.integers(0, s); a[y:y + 2, x:x + 3] += r.choice([14, -12])
    T["galvanised"] = _save("galvanised", _noise(a, 12, 54))
    a = np.zeros((s, s, 3)); g = np.sin(xx * .3 + np.sin(yy * .12) * 2) * 10     # birch-ish rifle stock
    a[..., 0] = 150 + g; a[..., 1] = 104 + g * .8; a[..., 2] = 62 + g * .5
    T["birch"] = _save("birch", _noise(a, 10, 55))
    return T

def rifle_22(T):
    steel = Mat("Blued steel", "#ffffff", T["blued_worn"], "metal")
    dark = Mat("Bore", "#0c0c0e", None, "matte")
    wood = Mat("Stock", "#ffffff", T["birch"], "glossy")
    pad = Mat("Butt plate", "#1c1c1e", None, "matte")
    P = []
    by = 0.028
    P.append(lathe("Barrel", [(0.0090, 0), (0.0090, 0.03), (0.0075, 0.06), (0.0068, 0.50), (0.0065, 0.505)], 8, steel, 'x').at((-0.09, by, 0)))
    P.append(lathe("Muzzle", [(0.0028, 0), (0.0028, 0.0008)], 6, dark, 'x').at((-0.5955, by, 0)))
    P.append(lathe("Receiver", [(0.0, 0), (0.0120, 0.002), (0.0125, 0.008), (0.0125, 0.17), (0.0100, 0.176)], 8, steel, 'x').at((0.085, by, 0)))
    P.append(box("Ejection port", 0.040, 0.010, 0.0008, dark).at((0.0, by + 0.004, 0.0124)))
    P.append(sweep("Bolt handle", [(0.045, by + 0.004, 0.010), (0.046, by - 0.002, 0.024), (0.048, by - 0.010, 0.034)], 0.0024, steel, 5))
    P.append(lathe("Bolt knob", [(0.0, -0.005), (0.0045, -0.003), (0.0048, 0.0), (0.0045, 0.003), (0.0, 0.005)], 6, steel, 'y').at((0.048, by - 0.012, 0.036)))
    P.append(extrude("Front sight", [(0, 0), (0.010, 0), (0.008, 0.008), (0.004, 0.009)], 0.0025, steel, 0.0005).at((-0.585, by + 0.0062, 0)))
    P.append(extrude("Rear sight", [(0, 0), (0.016, 0), (0.016, 0.004), (0.010, 0.008), (0.006, 0.008), (0, 0.004)], 0.008, steel, 0.0008).at((-0.24, by + 0.006, 0)))
    stock = [(-0.40, 0.024), (-0.40, 0.012), (-0.36, 0.006), (-0.10, 0.002), (0.02, -0.004), (0.05, -0.040), (0.08, -0.050), (0.11, -0.030),
             (0.24, -0.050), (0.40, -0.090), (0.40, 0.030), (0.30, 0.032), (0.12, 0.024)]
    P.append(extrude("Stock", stock, 0.036, wood, 0.006))
    P.append(extrude("Butt plate", [(0, 0.030), (0.008, 0.031), (0.008, -0.091), (0, -0.090)], 0.038, pad, 0.003).at((0.399, 0, 0)))
    P.append(extrude("Magazine", [(0, 0), (0.024, 0), (0.026, -0.030), (0.002, -0.030)], 0.012, steel, 0.0015).at((-0.020, 0.012, 0)))
    P.append(sweep("Trigger guard", [(0.090, 0.004, 0)] + [(0.068 + 0.022 * math.cos(math.radians(t)), 0.0 + 0.016 * math.sin(math.radians(t)), 0) for t in range(0, -181, -20)] + [(0.046, 0.004, 0)], 0.0026, steel, 6))
    P.append(extrude("Trigger", [(0, 0), (0.004, 0), (0.003, -0.009), (0.0, -0.016), (-0.003, -0.017), (-0.002, -0.008)], 0.004, steel, 0.0006).at((0.070, 0.002, 0)))
    return P, {"name": ".22 Rifle", "cat": "weapon", "desc": "A bolt-action .22. A farm gun, light and quiet.",
               "pose": {"yaw": -28, "pitch": 16, "zoom": 1},
               "pins": [("Bolt knob", (0.048, by - 0.012, 0.041), (0, 0, 1), "examine", "Work the bolt to chamber a round."),
                        ("Magazine", (-0.008, -0.004, 0.007), (0, 0, 1), "examine", "A small box magazine.")],
               "note": "New weapon. Not placed in the game yet; the name and lines are placeholders."}

def crowbar(T):
    paint = Mat("Painted steel", "#ffffff", T["red_chipped"], "matte")
    P = []
    path = [(0.30, 0.0, 0)] + [(-0.20 + 0.0, 0.0, 0)] + [(-0.22 - 0.04 * math.sin(math.radians(t)), 0.04 - 0.04 * math.cos(math.radians(t)), 0) for t in range(20, 181, 20)]
    P.append(sweep("Bar", path, 0.0095, paint, 6, smooth=False))
    P.append(extrude("Claw", [(0, -0.009), (0.030, -0.006), (0.034, -0.002), (0.034, 0.002), (0.030, 0.006), (0, 0.009)], 0.007, paint, 0.0015).at((0, 0, 0), (90, 0, 0)).at((-0.22, 0.08, 0), (0, 0, 180)))
    P.append(box("Claw slot", 0.022, 0.0075, 0.003, Mat("Slot", "#0c0c0e", None, "matte")).at((-0.20, 0.08, 0)))
    P.append(extrude("Chisel end", [(0, -0.009), (0.030, -0.011), (0.036, -0.009), (0.036, 0.009), (0.030, 0.011), (0, 0.009)], 0.006, paint, 0.0012).at((0, 0, 0), (90, 0, 0)).at((0.295, 0.0, 0), (0, 0, 8)))
    return P, {"name": "Crowbar", "cat": "weapon", "desc": "A two-foot wrecking bar. The red paint is mostly gone.",
               "pose": {"yaw": -30, "pitch": 24, "zoom": 1},
               "pins": [("Claw", (-0.23, 0.08, 0.004), (0, 0, 1), "examine", "A split claw for nails, curled into a hook."),
                        ("Chisel end", (0.32, 0.004, 0.0), (0, 1, 0), "examine", "The flat end is worn bright from prying.")],
               "note": "New weapon. Not placed in the game yet; the name and lines are placeholders."}

def hatchet(T):
    steel = Mat("Forged steel", "#ffffff", T["forged"], "metal")
    edge = Mat("Edge", "#ffffff", T["polished"], "metal")
    wood = Mat("Handle", "#ffffff", B % "wood", "glossy")
    P = []
    P.append(lathe("Handle", [(0.0, 0), (0.0150, 0.003), (0.0160, 0.015), (0.0130, 0.06), (0.0120, 0.20), (0.0130, 0.30), (0.0135, 0.33)], 8, wood, 'x').at((0.03, 0, 0), s=(1, 1, 0.7)))
    hx = -0.282
    head = [(-0.016, 0.022), (0.016, 0.022), (0.018, -0.006), (0.030, -0.040), (0.046, -0.070), (0.010, -0.074), (-0.022, -0.068), (-0.016, -0.040), (-0.018, -0.006)]
    P.append(extrude("Head", head, 0.016, steel, 0.0025).at((hx, 0, 0)))
    P.append(extrude("Poll", [(-0.016, 0.020), (0.016, 0.020), (0.015, 0.032), (-0.015, 0.032)], 0.022, steel, 0.003).at((hx, 0, 0)))
    P.append(extrude("Edge", [(0.046, -0.070), (0.010, -0.074), (-0.022, -0.068), (-0.020, -0.062), (0.010, -0.067), (0.042, -0.064)], 0.006, edge, 0.0015).at((hx, 0, 0)))
    P.append(box("Wedge", 0.004, 0.002, 0.012, steel).at((hx, 0.0325, 0)))
    return P, {"name": "Hatchet", "cat": "weapon", "desc": "A camp hatchet from the woodpile.",
               "pose": {"yaw": -32, "pitch": 22, "zoom": 1},
               "pins": [("Edge", (hx + 0.012, -0.07, 0.003), (0, 0, 1), "examine", "Sharpened by hand. The edge is uneven."),
                        ("Handle", (-0.10, 0.0, 0.009), (0, 0, 1), "examine", "Smooth hickory, dark where it's been held.")],
               "note": "New weapon. Not placed in the game yet; the name and lines are placeholders."}

def flare_gun(T):
    orange = Mat("Orange plastic", "#ffffff", T["orange_plastic"], "glossy")
    dark = Mat("Bore", "#0c0c0e", None, "matte")
    black = Mat("Black plastic", "#ffffff", B % "black_plastic", "matte")
    red = Mat("Flare shell", "#b02a22", None, "glossy")
    brass = Mat("Brass base", "#ffffff", B % "brass", "metal")
    P = []
    by = 0.028
    P.append(lathe("Barrel", [(0.0150, 0), (0.0150, 0.008), (0.0135, 0.012), (0.0135, 0.11), (0.0150, 0.114), (0.0150, 0.12)], 10, orange, 'x').at((0.010, by, 0)))
    P.append(lathe("Bore", [(0.0108, 0), (0.0108, 0.001)], 10, dark, 'x').at((-0.1105, by, 0)))
    P.append(extrude("Frame", [(0.0, 0.044), (0.045, 0.044), (0.052, 0.030), (0.050, 0.012), (0.010, 0.012), (0.0, 0.020)], 0.026, orange, 0.003))
    P.append(extrude("Grip", [(0.020, 0.014), (0.050, 0.014), (0.068, -0.050), (0.064, -0.060), (0.040, -0.060), (0.030, -0.020)], 0.028, orange, 0.004))
    P.append(box("Grip panel R", 0.024, 0.040, 0.001, black).at((0.045, -0.025, 0.0142), r=(0, 0, -18)))
    P.append(box("Grip panel L", 0.024, 0.040, 0.001, black).at((0.045, -0.025, -0.0142), r=(0, 0, -18)))
    P.append(lathe("Hinge pin", [(0.0035, 0), (0.0035, 0.030)], 6, black, 'z').at((0.006, 0.014, -0.015)))
    P.append(extrude("Hammer", [(0, 0), (0.006, 0), (0.012, 0.012), (0.008, 0.015), (-0.002, 0.006)], 0.007, black, 0.001).at((0.044, 0.040, 0)))
    P.append(sweep("Trigger guard", [(0.036, 0.012, 0)] + [(0.022 + 0.014 * math.cos(math.radians(t)), 0.006 + 0.012 * math.sin(math.radians(t)), 0) for t in range(0, -181, -30)] + [(0.008, 0.012, 0)], 0.0028, orange, 6))
    P.append(extrude("Trigger", [(0, 0), (0.004, 0), (0.003, -0.008), (0.0, -0.013), (-0.003, -0.012)], 0.005, black, 0.0007).at((0.023, 0.010, 0)))
    P.append(lathe("Spare flare", [(0.0, 0), (0.0106, 0), (0.0106, 0.075), (0.0090, 0.080), (0.0, 0.081)], 8, red, 'x').at((0.07, -0.050, 0.040), (0, -20, 0)))
    P.append(lathe("Spare flare base", [(0.0, 0), (0.0120, 0), (0.0120, 0.010), (0.0106, 0.0115)], 8, brass, 'x').at((0.08, -0.050, 0.040), (0, -20, 0)))
    return P, {"name": "Flare Gun", "cat": "weapon", "desc": "An orange signal pistol and one red flare.",
               "pose": {"yaw": -28, "pitch": 20, "zoom": 1},
               "pins": [("Barrel", (-0.06, by + 0.014, 0.0), (0, 1, 0), "examine", "It breaks open at the hinge to load a flare."),
                        ("Spare flare", (0.03, -0.040, 0.044), (0, 1, 0), "examine", "One 12-gauge flare. It will burn bright for a few seconds.")],
               "note": "New weapon. Not placed in the game yet; the name and lines are placeholders."}

def lead_pipe(T):
    pipe = Mat("Galvanised pipe", "#ffffff", T["galvanised"], "metal")
    dark = Mat("Bore", "#0c0c0e", None, "matte")
    P = []
    P.append(lathe("Pipe", [(0.0105, 0), (0.0105, 0.38)], 8, pipe, 'x', cap=False).at((0.19, 0, 0)))
    P.append(lathe("Pipe inside", [(0.0085, 0), (0.0085, 0.38)], 8, dark, 'x', cap=False).at((0.19, 0, 0)))
    for x, nm in ((0.19, "End ring"), (-0.19, "Front ring")):
        P.append(lathe(nm, [(0.0085, 0), (0.0105, 0.0), (0.0105, 0.001), (0.0085, 0.001)], 8, pipe, 'x', cap=False).at((x + 0.0005, 0, 0)))
    P.append(lathe("Coupling", [(0.0090, 0), (0.0135, 0.0), (0.0140, 0.004), (0.0140, 0.032), (0.0135, 0.036), (0.0090, 0.036)], 8, pipe, 'x', cap=False).at((-0.170, 0, 0)))
    P.append(lathe("Threads", [(0.0108 if k % 2 else 0.0102, k * 0.002) for k in range(10)], 8, pipe, 'x', cap=False).at((0.208, 0, 0)))
    return P, {"name": "Lead Pipe", "cat": "weapon", "desc": "A length of old plumbing pipe with a coupling on the end.",
               "pose": {"yaw": -28, "pitch": 22, "zoom": 1},
               "pins": [("Coupling", (-0.19, 0.014, 0.0), (0, 1, 0), "examine", "The coupling makes the end heavy."),
                        ("Threads", (0.20, 0.011, 0.0), (0, 1, 0), "examine", "Threaded at the other end, crusted with rust.")],
               "note": "New weapon. Not placed in the game yet; the name and lines are placeholders."}

# ------------------------------------------------------------------ ammo for the extra guns
def _shell(name, pos=(0, 0, 0), r=(0, 0, 0)):
    red = Mat("Shell hull", "#b02a22", None, "glossy")
    brass = Mat("Brass base", "#ffffff", B % "brass", "metal")
    hull = lathe(name, [(0.0, 0), (0.0100, 0.0), (0.0100, 0.052), (0.0085, 0.056), (0.0, 0.057)], 8, red, 'y')
    base = lathe(name + " base", [(0.0, 0), (0.0112, 0.0), (0.0112, 0.0015), (0.0104, 0.002), (0.0104, 0.012)], 8, brass, 'y', cap=False).at((0, -0.0015, 0))
    return [p.at(pos, r) for p in (hull, base)]

def shells(T):
    P = []
    for i, (x, z, rr) in enumerate([(-0.024, 0.0, (90, 0, 12)), (0.0, 0.006, (90, 0, -8)), (0.024, -0.002, (90, 0, 4)), (0.012, 0.03, (90, 0, 70))]):
        P += _shell("Shell %d" % (i + 1), (x, 0.011, z), rr)
    return P, {"name": "12-Gauge Shells", "cat": "item", "desc": "Red plastic shotgun shells.", "pose": {"yaw": -20, "pitch": 40, "zoom": 1},
               "pins": [("Shell 1", (-0.024, 0.022, 0.0), (0, 1, 0), "examine", "12-gauge buckshot.")],
               "note": "Ammo for the pump shotgun. Not placed in the game yet."}

def rounds_22(T):
    card_m = Mat("Small box", "#ffffff", T["box22"], "matte")
    brass = Mat("Brass case", "#ffffff", B % "brass", "metal")
    lead = Mat("Lead", "#8a8a90", None, "metal")
    P = [box("Small box", 0.048, 0.022, 0.032, card_m, 0.001)]
    for i in range(3):
        c = lathe("Round %d" % (i + 1), [(0.0, 0), (0.0030, 0.0), (0.0029, 0.0155)], 6, brass, 'y')
        b = lathe("Round %d bullet" % (i + 1), [(0.0028, 0), (0.0026, 0.003), (0.0, 0.0058)], 6, lead, 'y').at((0, 0.0155, 0))
        for q in (c, b): P.append(q.at((0, 0, 0), (90, 0, 80 + i * 14)).at((-0.012 + i * 0.012, -0.008, 0.026 + i * 0.004)))
    return P, {"name": ".22 Rounds", "cat": "item", "desc": "A small box of .22 long rifle cartridges.", "pose": {"yaw": -25, "pitch": 32, "zoom": 1},
               "pins": [("Small box", (0.0, 0.012, 0.0), (0, 1, 0), "examine", "Fifty rounds when it was new.")],
               "note": "Ammo for the .22 rifle. Not placed in the game yet."}

def flares(T):
    red = Mat("Flare shell", "#b02a22", None, "glossy")
    brass = Mat("Brass base", "#ffffff", B % "brass", "metal")
    P = []
    for i, z in enumerate((-0.013, 0.013)):
        P.append(lathe("Flare %d" % (i + 1), [(0.0, 0), (0.0106, 0), (0.0106, 0.075), (0.0090, 0.080), (0.0, 0.081)], 8, red, 'x').at((0.04, 0.0, z)))
        P.append(lathe("Flare %d base" % (i + 1), [(0.0, 0), (0.0120, 0), (0.0120, 0.010), (0.0106, 0.0115)], 8, brass, 'x').at((0.05, 0.0, z)))
    return P, {"name": "Flares", "cat": "item", "desc": "12-gauge signal flares, for the flare gun.", "pose": {"yaw": -25, "pitch": 30, "zoom": 1},
               "pins": [("Flare 1", (0.0, 0.011, -0.013), (0, 1, 0), "examine", "They burn bright red for a few seconds.")],
               "note": "Ammo for the flare gun. Not placed in the game yet."}

# ------------------------------------------------------------------ supplies and a keepsake: dish rag, rubbing alcohol, bandage, Rose's ring
def _font(size):
    from PIL import ImageFont
    try: return ImageFont.load_default(size=size)
    except TypeError: return ImageFont.load_default()

def supply_textures(T):
    yy, xx = np.mgrid[0:64, 0:64]
    a = np.zeros((64, 64, 3)); a[:] = (231, 225, 207)
    a *= (1 - 0.07 * ((xx + yy) % 2))[..., None]                 # woven check
    a[::4] *= 0.965
    for y0 in (6, 55):                                             # two worn blue stripes
        a[y0:y0 + 3] = a[y0:y0 + 3] * 0.3 + np.array((62, 98, 150)) * 0.7
        a[y0 + 4] = a[y0 + 4] * 0.8 + np.array((62, 98, 150)) * 0.2
    d = np.hypot(yy - 34, xx - 22)                                 # a damp stain with a darker rim
    a[d < 9] *= np.array((.95, .92, .86)); a[(d >= 9) & (d < 10.5)] *= np.array((.86, .81, .72))
    T["rag"] = _save("rag", _noise(a, 7, 61))
    c = np.zeros((32, 32, 3)); c[:] = (226, 219, 198)
    yy, xx = np.mgrid[0:32, 0:32]
    c *= (1 - 0.08 * ((xx + yy) % 2))[..., None]
    c[::3] *= 0.95; c[:, ::5] *= 0.96
    c *= np.array((.98, .96, .93))                                 # damp: a shade darker and warmer
    T["cloth"] = _save("cloth", _noise(c, 7, 62))
    from PIL import ImageDraw
    im = Image.new("RGB", (256, 96), (238, 241, 243)); dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 256, 30], fill=(34, 76, 152)); dr.rectangle([0, 86, 256, 96], fill=(170, 40, 36))
    def centred(y, t, size, col):
        f = _font(size); w = dr.textlength(t, font=f); dr.text((128 - w / 2, y), t, fill=col, font=f)
    centred(8, "RUBBING", 14, (240, 244, 248)); centred(38, "ALCOHOL", 14, (34, 76, 152))
    centred(60, "ISOPROPYL 70%", 9, (40, 40, 44)); centred(74, "EXTERNAL USE", 8, (170, 40, 36))
    T["alcohol_label"] = _save("alcohol_label", _noise(np.asarray(im, float), 5, 63))
    return T

def dish_rag(T):
    cloth = Mat("Cloth", "#ffffff", T["rag"], "matte")
    fray = Mat("Threads", "#e4dcc4", None, "matte")
    P = []
    def wrinkle(w, h, amp, ph):
        return lambda x, y: amp * math.cos(math.pi * x / w) * math.cos(math.pi * y / h) + 0.0011 * math.sin(x * 95 + y * 40 + ph)
    # folded in thirds: three layers, the middle one a little short, so the side shows the folds
    for k, (ww, hh, dx, y0, ph) in enumerate([(0.220, 0.096, 0.0, 0.0020, 0.0), (0.212, 0.094, 0.004, 0.0056, 1.7), (0.220, 0.096, -0.002, 0.0092, 3.1)]):
        nm = "Rag top" if k == 2 else "Rag layer %d" % (k + 1)
        P.append(card(nm, ww, hh, cloth, 9, 4, thick=0.0036, bend=wrinkle(ww, hh, 0.0012 + 0.0006 * k, ph)).at((0, 0, 0), (-90, 0, 0)).at((dx, y0, 0)))
    # one corner lifted off the pile
    flap = card("Lifted corner", 0.070, 0.058, cloth, 4, 3, thick=0.0024,
                bend=lambda x, y: 0.020 * max(0.0, (x + 0.035) / 0.07) ** 2 * max(0.0, (y + 0.029) / 0.058) ** 1.5)
    P.append(flap.at((0, 0, 0), (-90, 0, 0)).at((0.070, 0.0126, 0.020), (0, -14, 0)))
    # frayed threads along one cut edge
    r = _rng(64)
    for k in range(9):
        z = -0.040 + 0.010 * k + r.uniform(-.002, .002)
        L = 0.006 + r.uniform(0, .006); c = r.uniform(-.003, .003)
        P.append(sweep("Thread %d" % (k + 1), [(0.1085, 0.0050, z), (0.1085 + L * .5, 0.0046, z + c), (0.1085 + L, 0.0030, z + 2 * c)], 0.00028, fray, 3, cap=False))
    return P, {"name": "Dish Rag", "cat": "item", "desc": "A dish rag from the kitchen.",
               "pose": {"yaw": -18, "pitch": 52, "zoom": 1},
               "pins": [("Rag top", (-0.045, 0.0114, 0.010), (0, 1, 0), "examine", "Soft cotton, washed thin, with two blue stripes. It's damp."),
                        ("Lifted corner", (0.090, 0.022, 0.026), (0, 1, 0), "examine", "A corner is frayed where it was cut.")]}

def alcohol(T):
    plastic = Mat("Bottle", "#e6eef1", None, "glass")
    liquid = Mat("Rubbing alcohol", "#c4dfe8", None, "glass")
    capm = Mat("Cap", "#f1f4f6", None, "matte")
    label = Mat("Label", "#ffffff", T["alcohol_label"], "matte")
    P = []
    P.append(lathe("Bottle", [(0.0, 0), (0.026, 0.0), (0.0305, 0.004), (0.0315, 0.012), (0.0315, 0.112), (0.030, 0.128), (0.022, 0.142), (0.0135, 0.150), (0.0135, 0.158)], 14, plastic, 'y'))
    P.append(lathe("Liquid", [(0.0, 0.002), (0.0245, 0.002), (0.0290, 0.006), (0.0298, 0.012), (0.0298, 0.066), (0.0, 0.066)], 14, liquid, 'y'))
    P.append(lathe("Cap", [(0.0, 0.156), (0.0158, 0.156), (0.0158, 0.166), (0.0122, 0.170), (0.0056, 0.172), (0.0050, 0.181), (0.0, 0.181)], 12, capm, 'y'))
    lab = lathe("Label", [(0.0321, 0), (0.0321, 0.082)], 14, label, 'y', cap=False, uvs=1.0)
    wrap01(lab, 0.0321, 0.082)
    P.append(lab.at((0, 0.022, 0), (0, 120, 0)))
    return P, {"name": "Rubbing Alcohol", "cat": "item", "desc": "Half a bottle. Stings like hell. Combine with a rag to make a bandage.",
               "pose": {"yaw": -20, "pitch": 12, "zoom": 1},
               "pins": [("Label", (0.0, 0.063, 0.0322), (0, 0, 1), "examine", "ISOPROPYL ALCOHOL 70%. FOR EXTERNAL USE ONLY."),
                        ("Liquid", (0.0, 0.040, 0.0299), (0, 0, 1), "examine", "About half left.")]}

def bandage(T):
    cloth = Mat("Cloth", "#ffffff", T["cloth"], "matte")
    tie = Mat("Tie strip", "#d9cfb0", T["cloth"], "matte")
    P = []
    left = [(0.0, -0.031), (0.0125, -0.031), (0.0125, -0.0295), (0.0150, -0.0295), (0.0150, -0.028), (0.0178, -0.028),
            (0.0178, -0.0265), (0.0205, -0.0265), (0.0205, -0.0250), (0.0222, -0.0250)]
    prof = left + [(rr, -xx) for rr, xx in reversed(left)]            # the ends step in, like the turns of a rolled strip
    P.append(lathe("Roll", prof, 14, cloth, 'x', uvs=0.03).at((0, 0.0234, 0)))
    P.append(lathe("Tie band", [(0.0214, -0.0075), (0.0234, -0.0058), (0.0234, 0.0058), (0.0214, 0.0075)], 14, tie, 'x', cap=False, uvs=0.03).at((0.003, 0.0234, 0)))
    knot = lathe("Knot", [(0, -0.0045), (0.0048, -0.0030), (0.0052, 0.0020), (0.0030, 0.0045), (0, 0.0050)], 7, tie, 'y', uvs=0.03)
    P.append(knot.at((0.003, 0.0468, 0.0)))
    P.append(sweep("Tie end 1", [(0.003, 0.0470, 0.0), (0.011, 0.0488, 0.004), (0.021, 0.0420, 0.012), (0.027, 0.0350, 0.016)], 0.0022, tie, 4, uvs=0.03))
    P.append(sweep("Tie end 2", [(0.003, 0.0470, 0.0), (-0.006, 0.0490, -0.004), (-0.014, 0.0430, -0.011), (-0.017, 0.0370, -0.019)], 0.0022, tie, 4, uvs=0.03))
    # the loose end of the strip lying out in front of the roll, curling at its tip
    strip = card("Loose end", 0.034, 0.104, cloth, 3, 9, thick=0.0012,
                 bend=lambda x, y: 0.0020 * math.sin(y * 62) * 0.6 + 0.0028 * (x / 0.017) ** 2 + 0.012 * max(0.0, (y - 0.030) / 0.022) ** 2)
    P.append(strip.at((0, 0, 0), (-90, 0, 0)).at((-0.004, 0.0012, 0.058), (0, -8, 0)))
    return P, {"name": "Bandage", "cat": "item", "desc": "A rag soaked in rubbing alcohol. Moves Caution back to Fine.",
               "pose": {"yaw": -22, "pitch": 38, "zoom": 1},
               "pins": [("Roll", (0.0, 0.040, 0.020), (0, 0, 1), "examine", "Rolled tight and knotted. It smells of rubbing alcohol."),
                        ("Loose end", (-0.004, 0.0050, 0.078), (0, 1, 0), "examine", "The loose end is still damp.")]}

def roses_ring(T):
    gold = Mat("Gold", "#d9a93c", None, "metal")
    chainm = Mat("Chain", "#b48a2e", None, "metal")
    garnet = Mat("Garnet", "#8c1224", None, "glossy")
    Rin, Rout, hw = 0.0092, 0.0104, 0.0024          # worn thin: 1.2 mm of gold, 5 mm wide
    P = []
    loop = [(Rin, -hw), (Rin, hw), (Rin + 0.0006, hw + 0.0004), (Rout - 0.0004, hw + 0.0003), (Rout, 0.0010), (Rout, -0.0010),
            (Rout - 0.0004, -hw - 0.0003), (Rin + 0.0006, -hw - 0.0004), (Rin, -hw)]
    band = lathe("Band", loop, 16, gold, 'y', cap=False, uvs=0.02).fix_winding()
    collar = lathe("Setting", [(0.0, 0.0100), (0.0042, 0.0100), (0.0044, 0.0114), (0.0038, 0.0120), (0.0, 0.0120)], 8, gold, 'x')
    gem = lathe("Garnet", [(0.0, 0.0114), (0.0031, 0.0117), (0.0037, 0.0124), (0.0029, 0.0138), (0.0, 0.0141)], 7, garnet, 'x', smooth=False)
    ring = [band, collar, gem]
    for q in ring:
        q.at((0, 0, 0), (90, 0, 0)).at((0, 0, 0), (0, 0, -90))            # axis along Z, the stone on top
        q.at((0, Rout + 0.0003, 0))
        P.append(q)
    # the chain it hung on: lies on the floor, passes through the ring, one link snapped open
    pts = np.array([(-0.020, -0.028), (-0.010, -0.022), (-0.003, -0.010), (0, 0), (0.002, 0.012), (0.008, 0.028), (0.020, 0.038), (0.034, 0.036), (0.042, 0.024), (0.044, 0.012)])
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
    pitch = 0.0036; n = int(cum[-1] / pitch)
    def at_len(L):
        i = min(np.searchsorted(cum, L, side="right") - 1, len(seg) - 1); f = (L - cum[i]) / seg[i]
        xz = pts[i] + (pts[i + 1] - pts[i]) * f; tg = (pts[i + 1] - pts[i]) / seg[i]
        return xz, tg
    links = []
    for k in range(n):
        xz, tg = at_len(k * pitch + 0.002)
        c = np.array([xz[0], 0.0022 + (0.0010 if abs(xz[1]) < 0.012 and abs(xz[0]) < 0.008 else 0.0), xz[1]])
        T_ = np.array([tg[0], 0.0, tg[1]]); up = np.array([0.0, 1.0, 0.0]); side = np.cross(T_, up)
        N_ = up if k % 2 == 0 else side
        last = k == n - 1
        ts = np.linspace(0, 2 * math.pi * (0.82 if last else 1.0), 7)
        path = [c + T_ * 0.0027 * math.cos(t) + N_ * 0.0016 * math.sin(t) for t in ts]
        if last: path = [pp + T_ * 0.0006 + up * 0.0004 * i / 6 for i, pp in enumerate(path)]      # the open, bent end
        links.append(sweep("l%d" % k, path, 0.00042, chainm, 3, cap=last))
    P.append(merge("Chain", links, chainm))
    return P, {"name": "Rose's Wedding Band", "replaces": "roses_ring", "cat": "treasure",
               "desc": "Gold, worn thin, a small garnet. Inside: \"L. & R. Forever.\" On the chain Louis wore it on, snapped.",
               "pose": {"yaw": -32, "pitch": 34, "zoom": 1},
               "pins": [("Band", (0.0, Rout + 0.0003 + Rin - 0.0004, 0.0), (0, -1, 0), "examine", "Engraved inside: \"L. & R. Forever.\""),
                        ("Garnet", (0.0, Rout + 0.0003 + 0.0140, 0.0), (0, 1, 0), "examine", "A small garnet, deep red."),
                        ("Chain", (0.044, 0.0035, 0.012), (0, 1, 0), "examine", "The chain Louis wore it on. One link is snapped open.")]}


# ------------------------------------------------------------------ the Beat-em'-ups strength tablets: an old tuck-end carton with retro cartoon art
def beatemups_textures(T):
    for k, im in pillbox_art.faces().items():
        T["bu_" + k] = _save("bu_" + k, np.asarray(im, float))
    return T

def beatemups(T):
    W, H, D = 0.064, 0.094, 0.024
    face = lambda nm, key: Mat(nm, "#ffffff", T[key], "matte")
    inner = Mat("Inside", "#3a2a1c", None, "matte")
    P = []
    puff = lambda amp: (lambda x, y: amp * math.cos(math.pi * x / W) * math.cos(math.pi * y / H))
    def crush(cx, cy, amp, rad):                      # a knocked-in corner
        return lambda x, y: -amp * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / rad ** 2)
    front_b = lambda x, y: puff(0.0009)(x, y) + crush(-W / 2, -H / 2, 0.0016, 0.012)(x, y)
    P.append(box("Inside", W - 0.0016, H - 0.0016, D - 0.0016, inner, 0.0, 0.05))
    P.append(card("Front", W, H, face("Front", "bu_front"), 8, 10, bend=front_b).at((0, 0, D / 2)))
    P.append(card("Back", W, H, face("Back", "bu_back"), 8, 10, bend=puff(0.0007)).at((0, 0, 0), (0, 180, 0)).at((0, 0, -D / 2)))
    P.append(card("Side L", D, H, face("Side L", "bu_side_l"), 2, 10, bend=puff(0.0005)).at((0, 0, 0), (0, -90, 0)).at((-W / 2, 0, 0)))
    P.append(card("Side R", D, H, face("Side R", "bu_side_r"), 2, 10, bend=puff(0.0005)).at((0, 0, 0), (0, 90, 0)).at((W / 2, 0, 0)))
    P.append(card("Bottom", W, D, face("Bottom", "bu_bottom"), 4, 2).at((0, 0, 0), (90, 0, 0)).at((0, -H / 2, 0)))
    # the tuck flap, pushed up a little at the front edge
    top = card("Top", W, D, face("Top", "bu_top"), 4, 2).at((0, 0, 0), (-90, 0, 0)).at((0, 0, D / 2)).at((0, 0, 0), (-9, 0, 0)).at((0, H / 2, -D / 2))
    P.append(top)
    return P, {"name": "Beat-em'-ups", "cat": "item", "stores_in": "medicine",
               "desc": "A small, old-fashioned box of strength tablets. The box promises a lot.",
               "note": "The face on the front, back and right side is a stock photograph, cropped to a 56 x 53 texture (tools/art_src/beatemups_head.png) and put on a low-poly figure (tools/pillbox_figure.py). Confirm the stock licence covers this use.",
               "pose": {"yaw": -22, "pitch": 12, "zoom": 1},
               "pins": [("Front", (0.0, -0.030, D / 2 + 0.001), (0, 0, 1), "examine", "\"TURNS NOODLE ARMS INTO WRECKING BALLS!\""),
                        ("Back", (0.0, -0.038, -D / 2 - 0.001), (0, 0, -1), "examine", "\"WARNING: MAY CAUSE EXTREME HANDSHAKES. NOT FOR ROBOTS.\"")]}


# ------------------------------------------------------------------ the Beat-em'-up pill: one huge red gas-station capsule with a yellow lightning bolt
def pill_texture(T):
    """128 x 108, wrapping once round the capsule (the front is the middle): red, glossy streaks, a seam, and a big yellow bolt."""
    from PIL import ImageDraw
    W, H = 128, 108
    im = Image.new("RGB", (W, H), (214, 30, 28)); d = ImageDraw.Draw(im)
    yy, xx = np.mgrid[0:H, 0:W]
    shade = 1.0 - 0.34 * (np.abs(((xx / W) - 0.5) * 2) ** 2)                    # darker round the sides, like a lit cylinder
    a = np.asarray(im, float) * shade[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([0, 52, W, 55], fill=(132, 14, 16)); d.line([0, 56, W, 56], fill=(236, 90, 80))     # the seam between the two halves
    for x0, y0, y1, w in [(30, 6, 46, 5), (30, 60, 100, 4), (92, 8, 24, 3)]:                      # painted gloss
        d.rectangle([x0, y0, x0 + w, y1], fill=(246, 150, 140)); d.rectangle([x0 + 1, y0 + 2, x0 + w - 1, y1 - 2], fill=(255, 226, 220))
    d.ellipse([84, 12, 96, 20], fill=(255, 236, 232)); d.ellipse([88, 24, 94, 28], fill=(255, 220, 214))
    cx = W // 2; top, bot = 5, 103
    bolt = [(0.58, 0.00), (0.14, 0.56), (0.44, 0.56), (0.26, 1.00), (0.88, 0.40), (0.56, 0.40), (0.82, 0.00)]
    def pts(dx=0, dy=0, grow=0.0):
        out = []
        for u, v in bolt:
            out.append((cx - 27 + u * 54 + dx + (u - 0.5) * grow, top + v * (bot - top) + dy + (v - 0.5) * grow))
        return out
    for k in range(10):                                                          # zap lines round it, to be loud about it
        ang = math.radians(-62 + k * 14); r0, r1 = 36, 46
        d.line([cx + r0 * math.cos(ang) * 0.9 + 0, 55 + r0 * math.sin(ang) * 1.3, cx + r1 * math.cos(ang) * 0.9, 55 + r1 * math.sin(ang) * 1.3], fill=(255, 224, 80), width=2)
    d.polygon(pts(3, 3, 5), fill=(88, 8, 10))                                    # drop shadow
    d.polygon(pts(0, 0, 5), fill=(24, 18, 22))                                   # the thick black edge
    d.polygon(pts(0, 0, 0), fill=(255, 214, 20))
    d.polygon([(x - 3, y) for x, y in pts(0, 0, -10)], fill=(255, 244, 150))
    T["pill"] = _save("pill_bolt", _noise(np.asarray(im, float), 5, 91))
    return T

def pill_pill(T):
    L, R = 0.058, 0.0110                                  # a huge capsule: 5.8 cm long, 2.2 cm across
    ys = L * 0.50                                         # the seam, halfway
    Rc = R * 1.035                                        # the cap half is a touch wider, so the lip shows
    segs = 14
    mat = Mat("Capsule", "#ffffff", T["pill"], "glossy")
    body_pts = arc(0, R, R, -90, 0, 6) + [(R, ys)]
    cap_pts = [(Rc, ys - 0.0012), (Rc, L - R)] + arc(0, L - R, Rc, 0, 90, 6)[1:]
    def wrap(part, pts):
        n = len(pts)
        for idx in range(len(part.V)):
            if idx < (segs + 1) * n:
                i = idx // n; u = i / segs + 0.25
            else:
                u = 0.5
            part.UV[idx] = (u, 1.0 - part.V[idx][1] / L)
        return part
    body = wrap(lathe("Pill body", body_pts, segs, mat, 'y', uvs=1.0), body_pts)
    cap = wrap(lathe("Pill cap", cap_pts, segs, mat, 'y', uvs=1.0), cap_pts)
    return [body, cap], {"name": "Beat-em'-up Pill", "cat": "item", "stores_in": "medicine",
                         "desc": "One huge red capsule with a lightning bolt on it. It looks like it came from a gas station.",
                         "pose": {"yaw": 0, "pitch": 8, "zoom": 1},
                         "pins": [("Pill body", (0.0, 0.0, R + 0.0004), (0, 0, 1), "examine", "A big yellow lightning bolt on the side. Subtle."),
                                  ("Pill cap", (0.0, 0.0, 0.0), (0, 0, 1), "examine", "The two halves meet at a ridge in the middle.")]}


# ------------------------------------------------------------------ the quetiapine bottle and tablets, Uncle Eli's bottle and capsules
def bottle_textures(T):
    T["quet_label"] = _save("quet_label", np.asarray(pillbottle_art.quet_label(), float))
    T["elis_label"] = _save("elis_label", np.asarray(pillbottle_art.elis_label(), float))
    T["quet_tab"] = _save("quet_tab", np.asarray(pillbottle_art.tablet_tex(), float))
    return T

def _rx_bottle(T, label_key, R, H, label_h, glass_hex, cap_hex, cap_r, cap_h, label_rot=90, label_y0=0.008):
    """A pharmacy-style bottle standing on its base: glass body, a shoulder, a ribbed cap, and a label wrapped once round the body."""
    glass = Mat("Glass", glass_hex, None, "glass"); capm = Mat("Cap", cap_hex, None, "matte")
    label = Mat("Label", "#ffffff", T[label_key], "matte")
    rn = R * 0.62
    P = [lathe("Bottle", [(0.0, 0.0), (R * 0.92, 0.0), (R, 0.003), (R, H - 0.014), (R * 0.84, H - 0.008), (rn, H - 0.002), (rn, H + 0.006)], 14, glass, 'y')]
    ribs = [(0.0, 0.0), (cap_r, 0.0)] + [(cap_r + (0.0007 if k % 2 else 0.0), 0.002 + k * (cap_h - 0.006) / 9) for k in range(10)] + [(cap_r - 0.0012, cap_h), (0.0, cap_h)]
    P.append(lathe("Cap", ribs, 14, capm, 'y').at((0, H + 0.002, 0)))
    lab = lathe("Label", [(R + 0.0004, 0), (R + 0.0004, label_h)], 16, label, 'y', cap=False, uvs=1.0)
    wrap01(lab, R + 0.0004, label_h)
    P.append(lab.at((0, label_y0, 0), (0, label_rot, 0)))
    return P

def quetiapine(T):
    R, H = 0.0185, 0.068
    P = _rx_bottle(T, "quet_label", R, H, 0.044, "#d8701c", "#f1f1ec", 0.0196, 0.020)
    return P, {"name": "Quetiapine", "cat": "item", "stores_in": "medicine",
               "desc": "A pharmacy bottle of quetiapine tablets. Prescription only.",
               "note": "Heals the player (how much is not defined yet). The label text is placeholder: no real pharmacy, patient or prescriber.",
               "effect": "heal",
               "pose": {"yaw": 0, "pitch": 10, "zoom": 1},
               "pins": [("Label", (0.0, 0.040, R + 0.0006), (0, 0, 1), "examine", "QUETIAPINE 100 mg TABLETS. TAKE AS DIRECTED BY YOUR DOCTOR.")]}

def _tablet(name, mat, R, t, up=True):
    bev = t * 0.38
    pts = [(0.0, 0.0), (R - bev, 0.0), (R, bev), (R, t - bev), (R - bev, t), (0.0, t)]
    p = lathe(name, pts, 16, mat, 'y', uvs=1.0)
    n = len(pts)
    for idx in range(len(p.V)):
        x, y, z = p.V[idx]
        if (idx < 17 * n and idx % n >= n - 2) or (idx >= 17 * n and y > t * 0.9):     # the top face: the stamp, planar
            p.UV[idx] = (0.5 + x / (2 * R), 0.5 + z / (2 * R))
        else:
            p.UV[idx] = (0.03, 0.03)                                                # the edge and the underside: plain
    return p

def quetiapine_tab(T):
    R, t = 0.0045, 0.0034
    mat = Mat("Tablet", "#ffffff", T["quet_tab"], "matte"); plain = Mat("Tablet back", "#eed67c", None, "matte")
    a = _tablet("Tablet A", mat, R, t).at((-0.0058, 0, 0.0030), (0, 25, 0))
    b = _tablet("Tablet B", plain, R, t).at((0, 0, 0), (180, 0, 0)).at((0.0062, t, -0.0034), (0, -12, 0))
    return [a, b], {"name": "Quetiapine Tablets", "cat": "item", "stores_in": "medicine",
                    "desc": "Small, flat, round yellow tablets, stamped 261.",
                    "note": "Heals the player (how much is not defined yet). Much smaller than the Beat-em'-up pill.",
                    "effect": "heal",
                    "pose": {"yaw": 0, "pitch": 55, "zoom": 1},
                    "pins": [("Tablet A", (-0.0058, t, 0.0030), (0, 1, 0), "examine", "Stamped 261.")]}

def uncle_elis(T):
    R, H = 0.0255, 0.074
    P = _rx_bottle(T, "elis_label", R, H, 0.058, "#4a5a2a", "#8a2a22", 0.0262, 0.022, label_y0=0.007)
    return P, {"name": "Uncle Eli's Feel-Goods", "cat": "item", "stores_in": "medicine",
               "desc": "A bottle from Uncle Eli. A back-alley treatment for those unlucky enough to need it.",
               "note": "Dampens incoming damage and impairs the player's vision (amounts and duration not defined yet). The man on the label is a stock photograph on a 3D head (tools/pitchman_model.py); confirm its licence.",
               "effect": "dampen incoming damage; impair vision",
               "pose": {"yaw": 0, "pitch": 10, "zoom": 1},
               "pins": [("Label", (0.0, 0.040, R + 0.0006), (0, 0, 1), "examine", "\"UNCLE ELI'S FEEL-GOODS. BACK-ALLEY RELIEF.\" A man with his arms crossed, staring right at you."),
                        ("Label", (0.0, 0.040, -R - 0.0006), (0, 0, -1), "examine", "On the back: a sad face, a big yellow arrow, a smiley face. Before and after.")]}

def _capsule(name, L, r, mat_a, mat_b, split=0.5):
    n = 8
    ys = L * split
    a_pts = [(0.0, 0.0)] + [(r * math.sin(math.radians(a)), r - r * math.cos(math.radians(a))) for a in (30, 60, 90)] + [(r, ys)]
    b_pts = [(r * 1.03, ys - 0.0006), (r * 1.03, L - r)] + [(r * 1.03 * math.sin(math.radians(a)), L - r + r * 1.03 * math.cos(math.radians(a)) - 0.0) for a in (60, 30)] + [(0.0, L + r * 0.03)]
    return [lathe(name + " a", a_pts, n, mat_a, 'y'), lathe(name + " b", b_pts, n, mat_b, 'y')]

def uncle_elis_capsule(T):
    L, r = 0.0150, 0.0034
    wa = Mat("Capsule", "#f4f2ea", None, "glossy"); wb = Mat("Capsule cap", "#fbfaf4", None, "glossy")
    P = []
    for k, (x, z, ry, rz, y) in enumerate([(-0.010, 0.002, 20, 90, r), (0.004, -0.004, -35, 90, r), (0.0, 0.0072, 70, 90, r)]):
        for q in _capsule("Capsule %d" % (k + 1), L, r, wa, wb):
            P.append(q.at((0, -L / 2, 0)).at((0, 0, 0), (0, ry, rz)).at((x, y, z)))
    return P, {"name": "Uncle Eli's Capsules", "cat": "item", "stores_in": "medicine",
               "desc": "Small white capsules, no markings.",
               "note": "Dampens incoming damage and impairs the player's vision (amounts and duration not defined yet).",
               "effect": "dampen incoming damage; impair vision",
               "pose": {"yaw": -10, "pitch": 55, "zoom": 1},
               "pins": []}


# ================================================================== items from docs/ATMOSPHERE_PUZZLE_RESEARCH/item_ideas_2-10_and_research.md (ideas 1-8)
def idea_textures(T):
    from PIL import ImageDraw
    def label(name, size, bg, rows, bands=()):
        im = Image.new("RGB", size, bg); d = ImageDraw.Draw(im)
        for y0, y1, c in bands: d.rectangle([0, y0, size[0], y1], fill=c)
        for y, t, sz, c in rows:
            f = _font(sz); w = d.textlength(t, font=f); d.text(((size[0] - w) / 2, y), t, fill=c, font=f)
        T[name] = _save(name, _noise(np.asarray(im, float), 6, zlib.crc32(name.encode()) % 997))
    # first aid kit: green and white, words only (no cross symbol: the cross is a mark in this story, not a medical sign)
    label("fak_lid", (128, 80), (236, 234, 226), [(14, "FIRST AID", 16, (30, 110, 60)), (40, "KIT", 14, (30, 110, 60)), (62, "HOME  -  AUTO  -  WORK", 8, (80, 80, 80))], [(0, 8, (30, 110, 60)), (72, 80, (30, 110, 60))])
    label("iodine_label", (128, 64), (236, 226, 200), [(4, "TINCTURE", 10, (110, 50, 20)), (18, "OF IODINE 2%", 12, (110, 50, 20)), (38, "ANTISEPTIC", 9, (40, 40, 40)), (50, "POISON - EXTERNAL USE", 7, (170, 30, 30))], [(0, 2, (110, 50, 20)), (62, 64, (110, 50, 20))])
    label("nails_label", (128, 96), (196, 160, 110), [(10, "COMMON NAILS", 13, (30, 30, 30)), (34, "16d  3-1/2 IN", 12, (30, 30, 30)), (60, "1 LB", 16, (150, 30, 24))], [(0, 4, (150, 30, 24)), (90, 96, (150, 30, 24))])
    label("kerosene_label", (128, 64), (220, 200, 60), [(6, "KEROSENE", 16, (20, 20, 20)), (32, "1-K  -  5 GAL", 10, (20, 20, 20)), (46, "FLAMMABLE", 10, (170, 30, 24))])
    label("lampoil_label", (128, 64), (230, 222, 200), [(6, "LAMP OIL", 15, (40, 60, 110)), (30, "CLEAR  -  SMOKELESS", 9, (40, 40, 40)), (44, "KEEP FROM CHILDREN", 8, (170, 30, 24))], [(0, 3, (40, 60, 110))])
    label("matches_label", (96, 64), (180, 40, 30), [(8, "SAFETY", 11, (240, 220, 160)), (24, "MATCHES", 13, (240, 220, 160)), (44, "STRIKE ON BOX", 8, (240, 220, 160))])
    label("radio_face", (128, 80), (40, 40, 42), [(56, "AM  FM", 9, (200, 200, 196))])
    a = np.asarray(Image.open(os.path.join(TEX_DIR, "v2_radio_face.png")).convert("RGB"), float).copy()
    a[10:26, 8:120] = (210, 200, 150)                                       # tuning dial window
    for x in range(12, 118, 8): a[12:16, x] = (40, 40, 40)
    a[10:26, 70] = (200, 30, 24)
    yy, xx = np.mgrid[0:80, 0:128]
    a[((yy - 46) ** 2 + (xx - 34) ** 2 < 300) & ((xx + yy) % 3 == 0)] = (20, 20, 20)   # speaker grille
    T["radio_face"] = _save("radio_face", a)
    label("clock_face", (96, 96), (240, 236, 222), [(10, "12", 11, (20, 20, 20)), (40, "9          3", 11, (20, 20, 20)), (72, "6", 11, (20, 20, 20))])
    a = np.asarray(Image.open(os.path.join(TEX_DIR, "v2_clock_face.png")).convert("RGB"), float).copy()
    for k in range(60):
        t = k / 60 * 2 * math.pi; r0 = 40 if k % 5 else 36
        for r in range(r0, 44): a[int(48 - r * math.cos(t)), int(48 + r * math.sin(t))] = (30, 30, 30)
    T["clock_face"] = _save("clock_face", a)
    w = np.zeros((32, 128, 3)); w[:] = (176, 140, 96)
    g = _rng(802).random((32, 1)) * 0.25 + 0.85                             # long grain: streaks along the board
    w *= np.repeat(g, 128, 1)[..., None] * (0.95 + 0.05 * np.sin(np.arange(128) / 9.0))[None, :, None]
    w[14:16, 40:52] *= .6; w[15, 38:54] *= .8                                 # a knot
    T["board"] = _save("board", _noise(w, 14, 801))
    return T

def first_aid_kit(T):
    body = Mat("Case", "#e8e6de", None, "glossy"); lidl = Mat("Lid label", "#ffffff", T["fak_lid"], "matte"); latch = Mat("Latch", "#2e7a48", None, "glossy")
    P = [box("Case", 0.22, 0.06, 0.15, body, 0.006).at((0, 0.03, 0)), box("Lid", 0.224, 0.022, 0.154, body, 0.006).at((0, 0.071, 0))]
    P.append(card("Lid label", 0.19, 0.12, lidl).at((0, 0, 0), (-90, 0, 0)).at((0, 0.0825, 0)))
    P += [box("Latch", 0.03, 0.03, 0.008, latch, 0.002).at((x, 0.06, -0.079)) for x in (-0.06, 0.06)]
    P += [box("Handle", 0.08, 0.012, 0.014, latch, 0.004).at((0, 0.048, -0.084))]
    return P, {"name": "First Aid Kit", "cat": "item", "desc": "A proper first aid kit. Heals completely. Rare.",
               "pose": {"yaw": -25, "pitch": 40, "zoom": 1},
               "pins": [("Lid label", (0, 0.083, 0), (0, 1, 0), "examine", "Gauze, tape, scissors, a sling. Barely touched."),
                        ("Latch", (0.06, 0.06, -0.083), (0, 0, -1), "examine", "Two green latches. They snap open.")]}

def iodine(T):
    glass = Mat("Brown glass", "#5a2a10", None, "glass"); liquid = Mat("Iodine", "#6a1c08", None, "glass"); cap = Mat("Cap", "#202020", None, "matte")
    lab = Mat("Label", "#ffffff", T["iodine_label"], "matte")
    P = [lathe("Bottle", [(0, 0), (0.018, 0), (0.021, 0.004), (0.021, 0.06), (0.016, 0.072), (0.009, 0.078), (0.009, 0.084)], 12, glass, 'y'),
         lathe("Liquid", [(0, 0.002), (0.019, 0.002), (0.0195, 0.045), (0, 0.045)], 12, liquid, 'y'),
         lathe("Cap", [(0, 0.082), (0.011, 0.082), (0.011, 0.1), (0, 0.1)], 10, cap, 'y')]
    l = lathe("Label", [(0.0213, 0), (0.0213, 0.04)], 12, lab, 'y', cap=False, uvs=1.0); wrap01(l, 0.0213, 0.04); P.append(l.at((0, 0.012, 0), (0, 120, 0)))
    return P, {"name": "Iodine", "cat": "item", "desc": "A small brown bottle of iodine. On its own it only cleans a cut. Combine with a bandage for a stronger dressing.",
               "pose": {"yaw": -20, "pitch": 12, "zoom": 1},
               "pins": [("Label", (0, 0.035, 0.0214), (0, 0, 1), "examine", "TINCTURE OF IODINE 2%. ANTISEPTIC."), ("Cap", (0, 0.1, 0), (0, 1, 0), "examine", "The cap is a dropper.")]}

def iodine_dressing(T):
    P, _ = bandage(T)
    stain = Mat("Iodine stain", "#8a4a1c", T["cloth"], "matte")
    for p in P:
        if p.name in ("Roll", "Loose end"): p.mat = stain
    return P, {"name": "Iodine Dressing", "cat": "item", "desc": "A bandage soaked in iodine. Moves Danger back to Fine. Made from a bandage and iodine.",
               "pose": {"yaw": -22, "pitch": 38, "zoom": 1},
               "pins": [("Roll", (0.0, 0.040, 0.020), (0, 0, 1), "examine", "Stained brown all through. It stings just to look at.")]}

def board(T):
    m = Mat("Board", "#ffffff", T["board"], "matte"); nail = Mat("Nail", "#7a7a7c", None, "metal")
    b = box("Board", 0.9, 0.02, 0.14, m, 0.002, 1.0).at((0, 0.01, 0))
    b.UV = np.stack([(b.V[:, 0] + 0.45) / 0.9, (b.V[:, 2] + 0.07) / 0.14], 1)
    P = [b] + [lathe("Old nail", [(0, 0), (0.002, 0), (0.002, 0.03), (0.004, 0.031), (0, 0.032)], 5, nail, 'y').at((0, 0, 0), (0, 0, 70)).at((x, 0.02, 0.03)) for x in (-0.4, 0.38)]
    return P, {"name": "Board", "cat": "item", "desc": "A pine board, 90 cm. With nails and a hammer it seals one window or door for good. Hammering is loud.",
               "pose": {"yaw": -30, "pitch": 40, "zoom": 1},
               "pins": [("Board", (0.1, 0.021, 0), (0, 1, 0), "examine", "Pulled off a fence. Still solid."), ("Old nail", (-0.4, 0.03, 0.03), (0, 1, 0), "examine", "A bent old nail still in one end.")]}

def nail_box(T):
    m = Mat("Box", "#ffffff", T["nails_label"], "matte"); card_m = Mat("Card", "#b4905e", None, "matte"); nail = Mat("Nails", "#8a8a8c", None, "metal")
    P = [box("Box", 0.09, 0.055, 0.06, card_m, 0.001).at((0, 0.0275, 0)), card("Label", 0.088, 0.05, m).at((0, 0.028, 0.0305))]
    flap = box("Open flap", 0.09, 0.002, 0.06, card_m).at((0, 0, 0.03), (60, 0, 0)).at((0, 0.055, -0.03)); P.append(flap)
    r = _rng(77)
    for k in range(10):
        P.append(lathe("Nail", [(0, 0), (0.0018, 0.004), (0.0018, 0.085), (0.004, 0.086), (0, 0.087)], 4, nail, 'y').at((0, 0, 0), (r.uniform(-20, 20), 0, r.uniform(-60, 60))).at((r.uniform(-0.035, 0.035), 0.03, r.uniform(-0.02, 0.02))))
    for k in range(3):
        P.append(lathe("Loose nail", [(0, 0), (0.0018, 0.004), (0.0018, 0.085), (0.004, 0.086), (0, 0.087)], 4, nail, 'y').at((0, 0, 0), (0, 0, 90)).at((0.07 + k * 0.01, 0.002, 0.05 - k * 0.02), (0, r.uniform(0, 180), 0)))
    return P, {"name": "Box of Nails", "cat": "item", "desc": "Common nails, about a pound. Enough to board up a few openings.",
               "pose": {"yaw": -25, "pitch": 30, "zoom": 1},
               "pins": [("Label", (0, 0.03, 0.031), (0, 0, 1), "examine", "COMMON NAILS. 16d, 3-1/2 inch."), ("Nail", (0, 0.07, 0), (0, 1, 0), "examine", "Bright steel, a little rust on some.")]}

def kerosene_can(T):
    m = Mat("Can", "#2c4e8a", None, "glossy"); lab = Mat("Label", "#ffffff", T["kerosene_label"], "matte"); cap = Mat("Cap", "#d0a020", None, "glossy")
    P = [box("Can", 0.24, 0.3, 0.16, m, 0.02).at((0, 0.15, 0)), card("Label", 0.2, 0.1, lab).at((0, 0.15, 0.0805))]
    P += [sweep("Handle", [(-0.06, 0.3, 0), (-0.04, 0.34, 0), (0.04, 0.34, 0), (0.06, 0.3, 0)], 0.012, m, 6)]
    P += [lathe("Spout", [(0, 0), (0.014, 0), (0.014, 0.05), (0.01, 0.06), (0, 0.06)], 8, cap, 'y').at((0, 0, 0), (0, 0, -35)).at((0.085, 0.29, 0))]
    P += [box("Ridge", 0.2, 0.008, 0.162, m, 0.002).at((0, y, 0)) for y in (0.06, 0.24)]
    return P, {"name": "Kerosene", "cat": "item", "desc": "A blue can of kerosene, about a third full. Pour it on a downed enemy and light it so it stays down.",
               "pose": {"yaw": -25, "pitch": 18, "zoom": 1},
               "pins": [("Label", (0, 0.15, 0.081), (0, 0, 1), "examine", "KEROSENE. FLAMMABLE."), ("Spout", (0.1, 0.33, 0), (0, 1, 0), "examine", "It sloshes. Maybe a third left.")]}

def lamp_oil(T):
    plastic = Mat("Bottle", "#e8e4d8", None, "glass"); oil = Mat("Oil", "#c8d0b0", None, "glass"); cap = Mat("Cap", "#2c3c6a", None, "matte"); lab = Mat("Label", "#ffffff", T["lampoil_label"], "matte")
    P = [lathe("Bottle", [(0, 0), (0.03, 0), (0.034, 0.006), (0.034, 0.15), (0.026, 0.17), (0.013, 0.18), (0.013, 0.19)], 12, plastic, 'y'),
         lathe("Oil", [(0, 0.003), (0.032, 0.003), (0.032, 0.12), (0, 0.12)], 12, oil, 'y'), lathe("Cap", [(0, 0.188), (0.015, 0.188), (0.015, 0.205), (0, 0.205)], 10, cap, 'y')]
    l = lathe("Label", [(0.0345, 0), (0.0345, 0.09)], 12, lab, 'y', cap=False, uvs=1.0); wrap01(l, 0.0345, 0.09); P.append(l.at((0, 0.03, 0), (0, 120, 0)))
    return P, {"name": "Lamp Oil", "cat": "item", "desc": "A quart of lamp oil. Refills a lantern, or burns like kerosene in a pinch.",
               "pose": {"yaw": -20, "pitch": 12, "zoom": 1},
               "pins": [("Label", (0, 0.075, 0.0346), (0, 0, 1), "examine", "LAMP OIL. CLEAR. SMOKELESS.")]}

def matches(T):
    lab = Mat("Box", "#ffffff", T["matches_label"], "matte"); tray = Mat("Tray", "#d8c8a0", None, "matte"); strike = Mat("Striker", "#5a3a28", None, "matte")
    stick = Mat("Match", "#e0c890", None, "matte"); head = Mat("Match head", "#b02018", None, "matte")
    P = [box("Sleeve", 0.055, 0.016, 0.036, tray).at((0, 0.008, 0)), card("Label", 0.054, 0.035, lab).at((0, 0, 0), (-90, 0, 0)).at((0, 0.0162, 0))]
    P += [card("Striker", 0.054, 0.014, strike).at((0, 0.008, 0.0182)), card("Striker", 0.054, 0.014, strike).at((0, 0, 0), (0, 180, 0)).at((0, 0.008, -0.0182))]
    P += [box("Tray", 0.05, 0.014, 0.034, tray).at((-0.025, 0.008, 0))]
    for k in range(5): P += [box("Match", 0.045, 0.002, 0.002, stick).at((-0.03, 0.013, -0.012 + k * 0.006)), box("Match head", 0.004, 0.0035, 0.0035, head).at((-0.054, 0.013, -0.012 + k * 0.006))]
    return P, {"name": "Matches", "cat": "item", "desc": "A box of safety matches, a few left. Lights a lantern, a candle or kerosene.",
               "pose": {"yaw": -30, "pitch": 45, "zoom": 1},
               "pins": [("Label", (0.01, 0.017, 0), (0, 1, 0), "examine", "SAFETY MATCHES. Five left."), ("Striker", (0, 0.008, 0.0183), (0, 0, 1), "examine", "The striker is worn smooth in the middle.")]}

def lighter(T):
    steel = Mat("Brushed steel", "#b8bcc0", None, "metal"); wheel = Mat("Flint wheel", "#5a5a5c", None, "metal")
    P = [box("Body", 0.038, 0.04, 0.013, steel, 0.003).at((0, 0.02, 0)), box("Lid", 0.038, 0.016, 0.013, steel, 0.003).at((0, 0.048, 0)),
         box("Chimney", 0.014, 0.012, 0.011, steel, 0.0005).at((-0.006, 0.062, 0)), lathe("Flint wheel", [(0, -0.003), (0.004, -0.003), (0.004, 0.003), (0, 0.003)], 8, wheel, 'z').at((0.006, 0.063, 0))]
    P += [box("Hinge", 0.004, 0.012, 0.013, steel).at((0.019, 0.042, 0))]
    return P, {"name": "Lighter", "cat": "item", "desc": "A steel flip lighter. Still has fuel. Never runs out of strikes like matches do, but it's worth more.",
               "pose": {"yaw": -30, "pitch": 15, "zoom": 1},
               "pins": [("Lid", (0, 0.05, 0.007), (0, 0, 1), "examine", "Brushed steel, scratched. No engraving."), ("Flint wheel", (0.006, 0.066, 0), (0, 1, 0), "examine", "The wheel catches first try.")]}

def radio(T):
    body = Mat("Plastic", "#2a2a2c", None, "matte"); face = Mat("Face", "#ffffff", T["radio_face"], "matte"); chrome = Mat("Antenna", "#c8ccd0", None, "metal"); knob = Mat("Knob", "#909094", None, "metal")
    P = [box("Body", 0.16, 0.1, 0.045, body, 0.008).at((0, 0.05, 0)), card("Face", 0.15, 0.092, face).at((0, 0.05, 0.0228))]
    P += [lathe("Volume", [(0, 0), (0.01, 0), (0.01, 0.008), (0, 0.009)], 10, knob, 'x').at((0.08, 0.075, 0)), lathe("Tuning", [(0, 0), (0.01, 0), (0.01, 0.008), (0, 0.009)], 10, knob, 'x').at((0.08, 0.04, 0))]
    P += [sweep("Antenna", [(-0.065, 0.1, -0.012), (-0.08, 0.19, -0.02), (-0.095, 0.28, -0.03)], 0.0025, chrome, 4), sweep("Strap", [(-0.07, 0.1, 0), (-0.04, 0.125, 0), (0.04, 0.125, 0), (0.07, 0.1, 0)], 0.004, body, 4)]
    return P, {"name": "Portable Radio", "cat": "item", "desc": "A battery AM/FM radio. Between stations the static rises when something is close. Turned up, it can give you away.",
               "pose": {"yaw": -25, "pitch": 10, "zoom": 1},
               "pins": [("Face", (0.02, 0.07, 0.023), (0, 0, 1), "examine", "The dial needle sits between stations. Only static."), ("Volume", (0.084, 0.075, 0), (1, 0, 0), "examine", "Volume. Louder warns you sooner, and tells them where you are.")]}

def penlight(T):
    alu = Mat("Aluminium", "#4a5a7a", None, "metal"); lens = Mat("Lens", "#e8e8d8", None, "glass"); clip = Mat("Clip", "#c8ccd0", None, "metal")
    body = lathe("Penlight", [(0, 0), (0.007, 0), (0.007, 0.11), (0.0085, 0.115), (0.0085, 0.13), (0, 0.13)], 10, alu, 'x')
    body.at((-(body.V[:, 0].min() + body.V[:, 0].max()) / 2, 0.0085, 0))
    hx = body.V[:, 0].max() if abs(body.V[:, 0].max()) > abs(body.V[:, 0].min()) else body.V[:, 0].min()
    P = [body, box("Lens", 0.002, 0.013, 0.013, lens).at((hx + np.sign(hx) * 0.001, 0.0085, 0)), box("Clip", 0.05, 0.002, 0.004, clip).at((-np.sign(hx) * 0.03, 0.017, 0))]
    P += [sweep("Key ring", [(-np.sign(hx) * 0.072 + 0.01 * math.cos(a), 0.0085, 0.01 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)], 0.0012, clip, 3, cap=False)]
    return P, {"name": "Penlight", "cat": "item", "desc": "A tiny keychain light. Weak and narrow, but it barely makes you visible. A backup when the flashlight dies.",
               "pose": {"yaw": -20, "pitch": 30, "zoom": 1},
               "pins": [("Lens", (0.066, 0.0085, 0), (1, 0, 0), "examine", "A dim yellow beam. Enough to read by.")]}

def empty_bottle(T):
    glass = Mat("Green glass", "#2e5a34", None, "glass")
    P = [lathe("Bottle", [(0, 0), (0.03, 0), (0.032, 0.005), (0.032, 0.15), (0.025, 0.18), (0.012, 0.21), (0.012, 0.26), (0.0145, 0.265), (0, 0.266)], 12, glass, 'y')]
    return [p.at((0, 0, 0), (0, 0, 90)).at((0.13, 0.032, 0)) for p in P], {"name": "Empty Bottle", "cat": "item", "desc": "An empty bottle. Throw it and it smashes loud, far from you. Whatever hears it goes to look.",
               "pose": {"yaw": -20, "pitch": 25, "zoom": 1},
               "pins": [("Bottle", (0.0, 0.064, 0), (0, 1, 0), "examine", "Empty. Thick green glass.")]}

def windup_toy(T):
    tin = Mat("Tin", "#b8342a", None, "glossy"); tin2 = Mat("Tin trim", "#e0c040", None, "glossy"); key = Mat("Key", "#c8ccd0", None, "metal"); black = Mat("Wheels", "#1c1c1e", None, "matte")
    P = [lathe("Body", [(0, -0.04), (0.018, -0.036), (0.024, -0.01), (0.022, 0.02), (0.012, 0.04), (0, 0.045)], 10, tin, 'x').at((0, 0.028, 0)),
         box("Base", 0.07, 0.006, 0.036, tin2, 0.002).at((0, 0.008, 0))]
    P += [lathe("Wheel", [(0, -0.003), (0.007, -0.003), (0.007, 0.003), (0, 0.003)], 8, black, 'z').at((x, 0.007, s * 0.02)) for x in (-0.025, 0.025) for s in (-1, 1)]
    P += [lathe("Ear", [(0, 0), (0.008, 0), (0, 0.002)], 8, tin2, 'z').at((0.03, 0.045, s * 0.01)) for s in (-1, 1)]
    P += [box("Key stem", 0.004, 0.012, 0.004, key).at((-0.005, 0.055, 0)), box("Key wings", 0.004, 0.012, 0.03, key, 0.002).at((-0.005, 0.066, 0))]
    P += [sweep("Tail", [(-0.042, 0.02, 0), (-0.06, 0.015, 0.01), (-0.075, 0.02, -0.005)], 0.0015, black, 3)]
    return P, {"name": "Wind-up Mouse", "cat": "item", "desc": "A tin wind-up mouse. Wind it and let it go: it clatters across the floor for a few seconds and draws them away.",
               "pose": {"yaw": -30, "pitch": 20, "zoom": 1},
               "pins": [("Key wings", (-0.005, 0.07, 0), (0, 1, 0), "examine", "Wind it up. It rattles loud for a few seconds."), ("Body", (0.01, 0.04, 0.02), (0, 0, 1), "examine", "Red tin, chipped yellow trim. A child's toy.")]}

def alarm_clock(T):
    m = Mat("Case", "#3a6a8a", None, "glossy"); face = Mat("Face", "#ffffff", T["clock_face"], "matte"); bell = Mat("Bells", "#c8ccd0", None, "metal"); black = Mat("Hands", "#1c1c1e", None, "matte")
    P = [lathe("Case", [(0, -0.02), (0.05, -0.02), (0.052, 0.0), (0.05, 0.02), (0, 0.02)], 14, m, 'z').at((0, 0.065, 0)),
         lathe("Face", [(0, 0), (0.046, 0)], 16, face, 'z').at((0, 0.065, 0.0205))]
    P[-1].UV = np.stack([0.5 + (P[-1].V[:, 0]) / 0.092, 0.5 - (P[-1].V[:, 1] - 0.065) / 0.092], 1)
    P += [lathe("Bell", [(0, 0), (0.02, 0), (0.024, 0.012), (0, 0.014)], 10, bell, 'y').at((0, 0, 0), (0, 0, s * 35)).at((s * 0.035, 0.11, 0)) for s in (-1, 1)]
    P += [sweep("Hammer", [(0, 0.115, 0), (0, 0.128, 0)], 0.002, bell, 3)] + [box("Foot", 0.008, 0.02, 0.008, bell).at((s * 0.03, 0.01, 0)) for s in (-1, 1)]
    P += [box("Hour hand", 0.003, 0.022, 0.001, black).at((0, 0.074, 0.022), (0, 0, -60)), box("Minute hand", 0.002, 0.034, 0.001, black).at((0, 0.08, 0.0225), (0, 0, 20))]
    P += [lathe("Winding key", [(0, 0), (0.006, 0), (0.006, 0.01), (0, 0.01)], 6, bell, 'z').at((0, 0.065, -0.03))]
    return P, {"name": "Alarm Clock", "cat": "item", "desc": "A wind-up alarm clock with twin bells. Set it, leave it, and in a few seconds it rings loud enough to pull them to it.",
               "pose": {"yaw": -20, "pitch": 8, "zoom": 1},
               "pins": [("Face", (0, 0.065, 0.021), (0, 0, 1), "examine", "Still ticking. Set it a few seconds ahead and walk away."), ("Bell", (0.035, 0.11, 0), (0, 1, 0), "examine", "Twin steel bells. Very loud.")]}

GRIPS = {"revolver": (0.066, -0.032, 0), "kitchen_knife": (0.07, -0.006, 0), "claw_hammer": (0.0, 0, 0), "hatchet": (0.0, 0, 0),
         "tire_iron": (0.15, 0, 0), "lead_pipe": (0.13, 0, 0), "crowbar": (0.22, 0, 0), "baseball_bat": (0.33, 0, 0),
         "pump_shotgun": (0.13, -0.03, 0), "rifle_22": (0.07, -0.02, 0), "flare_gun": (0.047, -0.028, 0)}

GROUPS = {"weapons": [("revolver", revolver), ("kitchen_knife", kitchen_knife), ("claw_hammer", claw_hammer),
                      ("tire_iron", tire_iron), ("baseball_bat", baseball_bat), ("pump_shotgun", pump_shotgun),
                      ("rifle_22", rifle_22), ("crowbar", crowbar), ("hatchet", hatchet), ("flare_gun", flare_gun), ("lead_pipe", lead_pipe)],
          "essentials": [("flashlight", flashlight), ("flashlight_dead", lambda T: flashlight(T, False)), ("batteries", batteries),
                         ("battery_half", battery_half), ("ammo", ammo), ("medicine", medicine), ("house_keys", house_keys), ("truck_keys", truck_keys),
                         ("shells", shells), ("rounds_22", rounds_22), ("flares", flares),
                         ("dish_rag", dish_rag), ("alcohol", alcohol), ("bandage", bandage), ("beatemups", beatemups), ("beatemups_pill", pill_pill),
                         ("quetiapine", quetiapine), ("quetiapine_tab", quetiapine_tab), ("uncle_elis", uncle_elis), ("uncle_elis_capsule", uncle_elis_capsule)],
          "story": [("picture_frame", picture_frame), ("picture_frame_broken", lambda T: picture_frame(T, True)), ("journal", journal),
                    ("notebook", notebook), ("note_torn", note_torn), ("note_crumpled", note_crumpled), ("note_folded", note_folded),
                    ("photo", photo), ("rosary", rosary), ("roses_ring", roses_ring)],
          "ideas": [("first_aid_kit", first_aid_kit), ("iodine", iodine), ("iodine_dressing", iodine_dressing), ("board", board), ("nail_box", nail_box),
                    ("kerosene", kerosene_can), ("lamp_oil", lamp_oil), ("matches", matches), ("lighter", lighter), ("radio", radio), ("penlight", penlight),
                    ("empty_bottle", empty_bottle), ("windup_mouse", windup_toy), ("alarm_clock", alarm_clock)]}

# ------------------------------------------------------------------ build
def build(groups):
    os.makedirs(MESH_DIR, exist_ok=True); os.makedirs(PREV_DIR, exist_ok=True)
    T = idea_textures(bottle_textures(pill_texture(beatemups_textures(supply_textures(more_weapon_textures(story_textures(essential_textures(make_textures()))))))))
    db = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {"about": "", "items": {}}
    db["about"] = "v2 item models from tools/build_items_v2.py. Units m, +Y up, front toward -X, models centred."
    for gname in groups:
        sheet = []
        for key, fn in GROUPS[gname]:
            parts, info = fn(T)
            offset, size = centre(parts)
            pins = []
            for part, pos, nrm, kind, text in info.pop("pins", []):
                pins.append({"part": part, "pos": [round(v, 4) for v in (np.asarray(pos) - offset)], "nrm": list(nrm), "kind": kind, "text": text})
            if key in GRIPS:
                info["grip"] = [round(v, 4) for v in (np.asarray(GRIPS[key]) - offset)]
            tris = sum(p.tris() for p in parts)
            glb = os.path.join(MESH_DIR, key + ".glb")
            write_glb(glb, "Item_" + key, parts, ROOT, {"key": key})
            mats = sorted({p.mat.name for p in parts})
            texs = sorted({p.mat.tex for p in parts if isinstance(p.mat.tex, str)})
            db["items"][key] = dict(info, key=key, group=gname, glb="res://assets/meshes/items_v2/%s.glb" % key, pins=pins,
                                    size_cm=[round(v * 100, 1) for v in size], tris=tris, parts=len(parts), materials=mats, textures=texs)
            pose = info["pose"]
            im = render_preview(parts, ROOT, (420, 300), pose["yaw"], pose["pitch"], title="%s  %d tris" % (info["name"], tris))
            im.save(os.path.join(PREV_DIR, key + ".png")); sheet.append(im)
            print("%-16s %5d tris  %2d parts  %s cm" % (key, tris, len(parts), " x ".join("%.1f" % (v * 100) for v in size)))
        cols = 3; rows = (len(sheet) + cols - 1) // cols
        cs = Image.new("RGB", (420 * cols, 300 * rows), (24, 22, 26))
        for i, im in enumerate(sheet): cs.paste(im, ((i % cols) * 420, (i // cols) * 300))
        cs.save(os.path.join(PREV_DIR, "sheet_%s.png" % gname))
    json.dump(db, open(OUT_JSON, "w"), indent=1)

if __name__ == "__main__":
    build(sys.argv[1:] or list(GROUPS))
