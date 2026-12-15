#!/usr/bin/env python3
"""Build the map models: props for building levels (not inventory items). Everything lands in  assets/map models/ .

    python3 tools/build_map_models.py                 # build everything, write the index, the textures and the previews
    python3 tools/build_map_models.py rocks           # one category only: bushes / trees / rocks / fences / wall_decor
    python3 tools/build_map_models.py --list          # what's registered

To add a model: write a function that returns a list of propkit Parts and decorate it with @asset(subfolder, key, triangle_budget,
collider). It is picked up by the build, the index (index.json and MAP_MODELS_INDEX.md) and the previews automatically.
Conventions: metres; +Y up; the pivot is the base (trees and bushes at the middle of the trunk, rocks centred, fences at the foot
of the first post with the run going along +X); the player is 1.78 m tall (the capsule in scenes/characters/player.tscn).
"""
import json
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapkit as mk
from propkit import Mat, Part, extrude, lathe, sweep, box, card, merge, write_glb, render_preview, rot

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "map models")
PREV = os.path.join(ROOT, "docs", "project", "map_models")
PLAYER_H = 1.78

# ------------------------------------------------------------------ textures and materials (shared between models)
TEXTURES = {
    "moss_tile": lambda: mk.tex_moss(), "gravel_road": lambda: mk.tex_gravel(), "dirt_road": lambda: mk.tex_dirt(), "vine_overlay": lambda: mk.tex_vine(),
    "rock": lambda: mk.tex_rock(), "rust": lambda: mk.tex_rust(), "wood_rotten": lambda: mk.tex_wood(), "steel": lambda: mk.tex_steel(),
    "leaf_oak": lambda: mk.tex_leaf("oak", seed=1), "leaf_maple": lambda: mk.tex_leaf("maple", seed=2), "leaf_birch": lambda: mk.tex_leaf("birch", seed=3),
    "leaf_evergreen": lambda: mk.tex_leaf("evergreen", seed=4), "leaf_sycamore": lambda: mk.tex_leaf("sycamore", seed=5),
    "leaf_bush": lambda: mk.tex_leaf("bush", seed=6), "leaf_berry": lambda: mk.tex_leaf("berry", seed=7),
    "bark_oak": lambda: mk.tex_bark("oak"), "bark_maple": lambda: mk.tex_bark("maple", seed=3), "bark_birch": lambda: mk.tex_bark("birch"),
    "bark_evergreen": lambda: mk.tex_bark("evergreen"), "bark_sycamore": lambda: mk.tex_bark("sycamore"),
}
MAIN_TEXTURES = ("moss_tile", "gravel_road", "dirt_road", "vine_overlay")           # these go in textures/; the rest are the models' own
_TX = {}
def tx(name):
    if name not in _TX: _TX[name] = TEXTURES[name]()
    return _TX[name]
def mat(name, tex=None, color="#ffffff", kind="matte", alpha=False):
    return Mat(name, color, tx(tex) if tex else None, kind, alpha)

# ------------------------------------------------------------------ the registry
ASSETS = []
def asset(sub, key, budget, collider, note="", scale="uniform"):
    def deco(fn):
        ASSETS.append(dict(sub=sub, key=key, budget=budget, collider=collider, note=note, scale=scale, fn=fn)); return fn
    return deco

def _p(part, pos=(0, 0, 0), r=(0, 0, 0)): return part.at((0, 0, 0), r).at(pos)

# ================================================================== bushes
def _bush(species, masses, stems, seed, fruit=0):
    leaf = mat("Leaves", "leaf_" + species)
    wood = mat("Stems", "bark_maple")
    P = []
    for k, (x, y, z, rx, ry, rz) in enumerate(masses):
        P.append(_p(mk.blob("Leaves %d" % (k + 1), rx, ry, rz, leaf, seed + k, 7, (-55, 0, 55), .2), (x, y, z)))
    for k, (x, z, h, lx, lz) in enumerate(stems):
        P.append(mk.trunk("Stem %d" % (k + 1), 0.022, 0.012, h, wood, (lx, lz), 4, 2, 1.0, seed + k).at((x, 0, z)))
    if fruit:
        rng = np.random.default_rng(seed + 99); red = Mat("Fruit", "#b8232a", None, "glossy"); V = []; F = []; UV = []
        berries = []
        for k in range(fruit):
            m = masses[int(rng.integers(0, len(masses)))]; x, y, z, rx, ry, rz = m
            a = rng.uniform(0, 2 * math.pi); la = rng.uniform(10, 70); c = math.cos(math.radians(la))
            berries.append(mk.blob("Berry", .034, .034, .034, red, seed + k, 4, (0,), .08, (1, 1)).at((x + rx * 1.02 * c * math.cos(a), y + ry * 1.0 * math.sin(math.radians(la)), z + rz * 1.02 * c * math.sin(a))))
        P.append(merge("Fruit", berries, red))                                                    # one part, so it can be hidden or swapped
    return P

@asset("foliage/bushes", "bush_round", 340, ("sphere", 0.6, 0.45), "A low, round, leafy bush about 1.5 m across and 0.8 m high. Scales well from 0.5x to 3x.")
def bush_round():
    return _bush("bush", [(0, .40, 0, .58, .38, .58), (.36, .28, .18, .36, .26, .34), (-.34, .30, -.14, .36, .28, .34), (.08, .30, -.38, .32, .24, .30), (-.12, .26, .36, .32, .24, .30)],
                 [(0.0, .08, .25, 0, 0), (.2, -.1, .22, 0, 0), (-.18, .1, .22, 0, 0)], 10)

@asset("foliage/bushes", "bush_tall", 420, ("cylinder", 0.45, 1.4), "An upright shrub, 1.4 m tall and slim: hedge rows and corners. Scales 0.6x to 2.5x.")
def bush_tall():
    return _bush("oak", [(0, .30, 0, .38, .26, .36), (.1, .62, .06, .34, .26, .32), (-.1, .92, -.04, .30, .26, .30), (.06, 1.18, .05, .24, .22, .24),
                         (.3, .46, -.12, .24, .22, .22), (-.28, .52, .16, .24, .22, .22), (0, .2, -.3, .22, .18, .22)],
                 [(0, 0, .5, 0, 0), (.1, .08, .7, 0, 0), (-.1, 0, .7, 0, 0), (0, -.1, .5, 0, 0)], 20)

@asset("foliage/bushes", "bush_berry", 520, ("sphere", 0.55, 0.45), "A round bush with red berries (cosmetic: the berries are one separate part called 'Fruit', so they can be hidden or recoloured).")
def bush_berry():
    return _bush("berry", [(0, .38, 0, .52, .36, .50), (.34, .26, .16, .34, .26, .32), (-.32, .28, -.12, .34, .26, .32), (.06, .26, -.34, .30, .24, .28), (-.14, .24, .34, .30, .24, .28)],
                 [(0, .08, .25, 0, 0), (.2, -.1, .22, 0, 0), (-.18, .1, .22, 0, 0)], 30, fruit=26)

# ================================================================== rocks: 3 designs x 3 sizes
ROCKS = {"boulder": {"s": (.55, .38, .50), "m": (1.30, .90, 1.15), "l": (2.80, 1.90, 2.40)},
         "slab":    {"s": (.90, .24, .70), "m": (2.00, .55, 1.50), "l": (4.20, 1.15, 3.20)},
         "spire":   {"s": (.40, .65, .40), "m": (.90, 1.45, .90), "l": (1.90, 3.10, 1.90)}}
SEGS = {"s": (8, 4), "m": (9, 4), "l": (10, 5)}
BUDG = {"s": 70, "m": 90, "l": 120}
def _reg_rock(kind, size):
    w, h, d = ROCKS[kind][size]; segs, rings = SEGS[size]
    names = {"s": "small", "m": "medium", "l": "large"}
    @asset("rocks", "rock_%s_%s" % (kind, size), BUDG[size], ("box", w * .9, h, d * .9) if kind != "spire" else ("cylinder", w * .45, h),
           "%s, %s: %.1f x %.1f x %.1f m (%.0f%% of the player's height)" % (kind, names[size], w, h, d, h / PLAYER_H * 100))
    def make():
        return [mk.rock("Rock", kind, w, h, d, mat("Rock", "rock"), seed={"boulder": 3, "slab": 7, "spire": 11}[kind] + {"s": 0, "m": 1, "l": 2}[size], segs=segs, rings=rings)]
for _k in ROCKS:
    for _s in "sml": _reg_rock(_k, _s)

# ================================================================== trees: 5 species x 3 sizes
STAGES = ("sapling", "grown", "tall")
TREES = {
    "oak":       dict(H=(1.3, 6.5, 10.5),  trunk=.36, br=.052, rx=.20, ry=.150, ring=.21, n=(3, 7, 9),   lean=.0),
    "maple":     dict(H=(1.2, 6.0, 10.0),  trunk=.38, br=.040, rx=.17, ry=.155, ring=.15, n=(3, 6, 8),   lean=.0),
    "birch":     dict(H=(1.4, 7.0, 11.5),  trunk=.55, br=.026, rx=.085, ry=.105, ring=.06, n=(3, 5, 7),  lean=.05),
    "sycamore":  dict(H=(1.3, 7.0, 12.0),  trunk=.34, br=.048, rx=.21, ry=.115, ring=.21, n=(3, 7, 9),   lean=.02),
    "evergreen": dict(H=(1.2, 8.0, 14.0),  trunk=.16, br=.030, rx=.0, ry=.0, ring=.0, n=(3, 5, 7),       lean=.0),
}
TREE_BUDGET = {"sapling": 190, "grown": 480, "tall": 600}
def _build_tree(sp, stage):
    S = TREES[sp]; si = STAGES.index(stage); H = S["H"][si]; n = S["n"][si]
    bark = mat("Bark", "bark_" + sp); leaf = mat("Leaves", "leaf_" + sp)
    rng = np.random.default_rng(len(sp) * 13 + si)
    th = H * S["trunk"] if sp != "evergreen" else H * .16
    base_r = max(0.034, S["br"] * H) if stage != "sapling" else 0.036
    lean = (S["lean"] * H, S["lean"] * H * .3)
    P = [mk.trunk("Trunk", base_r, base_r * (.5 if sp != "birch" else .55), th * (1.0 if sp != "evergreen" else 1.1), bark, lean, 6 if stage != "sapling" else 4, 4 if stage != "sapling" else 3, 1.45 if stage != "sapling" else 1.1, si + 1)]
    if sp == "evergreen":
        r0 = H * .17 if stage != "sapling" else H * .26
        top = th * .7
        for k in range(n):                                              # stacked tiers, widest at the bottom
            t = k / max(1, n - 1)
            r = r0 * (1.0 - .78 * t) + .1; hh = (H - top) / n * 1.9
            y0 = top + (H - top - hh * .55) * t
            P.append(mk.cone("Tier %d" % (k + 1), r, hh, leaf, 8 if stage != "sapling" else 6, y0, r * .12, si * 10 + k))
        return P
    top = (lean[0] + 0, th)
    rx, ry, ring = S["rx"] * H, S["ry"] * H, S["ring"] * H
    if stage == "sapling": rx, ry, ring = rx * 1.15, ry * 1.2, ring * 1.1
    y_mid = th + ry * .55
    for k in range(n - 1):                                              # a ring of clumps round the crown, each a little higher than the last
        a = 2 * math.pi * k / (n - 1) + rng.uniform(0, .6); r = ring * rng.uniform(.8, 1.1)
        x, z = lean[0] * 1.2 + r * math.cos(a), lean[1] + r * math.sin(a)
        y = y_mid + (k % 3) * ry * .45 + rng.uniform(-.05, .05) * H
        P.append(mk.blob("Crown %d" % (k + 1), rx * rng.uniform(.85, 1.05), ry * rng.uniform(.9, 1.1), rx * rng.uniform(.85, 1.05), leaf, si * 20 + k, 7, (-55, 0, 55), .2).at((x, y, z)))
    P.append(mk.blob("Crown top", rx * .95, ry * 1.05, rx * .95, leaf, si * 20 + 19, 7, (-55, 0, 55), .2).at((lean[0] * 1.3, y_mid + ry * 1.25 + (n // 3) * ry * .3, lean[1])))
    if stage != "sapling":                                             # a few limbs from the trunk into the crown
        for k in range(3):
            a = 2 * math.pi * k / 3 + .5
            P.append(mk.branch("Limb %d" % (k + 1), (lean[0] * .9, th * .82, lean[1] * .9), (lean[0] + ring * .55 * math.cos(a), th + ry * .5, lean[1] + ring * .55 * math.sin(a)), base_r * .42, base_r * .18, bark, 5, .06 * H))
    return P

for _sp in TREES:
    for _si, _st in enumerate(STAGES):
        _H = TREES[_sp]["H"][_si]
        def _mk(sp=_sp, st=_st): return _build_tree(sp, st)
        _br = max(0.034, TREES[_sp]["br"] * _H) if _st != "sapling" else 0.036
        asset("foliage/trees", "tree_%s_%s" % (_sp, _st), TREE_BUDGET[_st], ("cylinder", _br * 1.2, min(_H * TREES[_sp]["trunk"] + .5, _H)),
              "%s, %s: %.1f m tall (%.1fx the player). %s" % (_sp, _st, _H, _H / PLAYER_H, "Below the player's head." if _H < PLAYER_H else "Taller than the player."))(_mk)

# ================================================================== fences (a run: repeat `segment` along +X, finish with `post`)
def _wood_post(wood, h=1.30, lean=2.0, split=True):
    prof = [(-.065, 0), (.065, 0), (.06, h - .08), (.02, h), (-.05, h - .12)]
    return _p(extrude("Post", prof, .12, wood, 0.0, 0.5), (0, 0, 0), (0, 0, lean))

def _loop(name, c, r, mat_, rr=.004, n=8):
    pts = [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + 0.012 * i / n, c[2] + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    return sweep(name, pts, rr, mat_, 3, 1.0, smooth=False, cap=False)

@asset("fences", "fence_wood_segment", 620, ("box", 2.0, 1.3, 0.2), "Rotting wood fence, 2.0 m per segment, 1.3 m high. Repeat along +X; end the run with fence_wood_post.", "length")
def fence_wood_segment():
    wood = mat("Wood", "wood_rotten"); wire_m = Mat("Wire", "#4a4a50", None, "metal"); barb = Mat("Barbs", "#6c6c72", None, "metal")
    P = [_wood_post(wood)]
    P.append(_p(box("Rail low", 1.92, .09, .035, wood, 0, .5), (1.0, .42, .085), (0, 0, 1.5)))
    P.append(_p(box("Rail high", 1.55, .09, .035, wood, 0, .5), (.82, .92, .085), (0, 0, -2.2)))
    for k, (x, h, lean) in enumerate([(.38, .92, 0), (.82, 1.05, 7), (1.30, .78, -4), (1.74, 1.0, 0)]):
        P.append(_p(box("Picket %d" % (k + 1), .09, h, .025, wood, 0, .5), (x, h / 2 + .1, .115), (0, 0, lean)))
    for k, (y, sag) in enumerate([(.62, .07), (.92, .09), (1.22, .06)]):
        P += mk.wire("Wire %d" % (k + 1), (0, y, .08), (2.0, y - .03, .08), sag, wire_m, .008, 9, 9, barb, 40 + k)
        P.append(_loop("Wrap %d" % (k + 1), (0, y, 0.0), .085, wire_m))
    return P

@asset("fences", "fence_wood_post", 300, ("box", .15, 1.3, .15), "The end or corner post of a rotting wood fence, with wire wrapped on and stubs hanging. Turn it 90 degrees for a corner.", "none")
def fence_wood_post():
    wood = mat("Wood", "wood_rotten"); wire_m = Mat("Wire", "#4a4a50", None, "metal"); barb = Mat("Barbs", "#6c6c72", None, "metal")
    P = [_wood_post(wood, 1.34, -2.5)]
    for k, y in enumerate((.62, .92, 1.22)):
        P.append(_loop("Wrap %d" % (k + 1), (0, y, 0.0), .085, wire_m))
        P += mk.wire("Stub %d" % (k + 1), (0, y, .08), (-.35, y - .20, .12), .03, wire_m, .008, 5, 3, barb, 50 + k)
    return P

@asset("fences", "fence_wood_broken", 520, ("box", 2.0, .6, 0.4), "A collapsed wood fence segment: leaning post, a fallen rail, the wire sagging to the ground.", "length")
def fence_wood_broken():
    wood = mat("Wood", "wood_rotten"); wire_m = Mat("Wire", "#4a4a50", None, "metal"); barb = Mat("Barbs", "#6c6c72", None, "metal")
    P = [_wood_post(wood, 1.05, 17.0)]
    P.append(_p(box("Rail fallen", 1.70, .09, .035, wood, 0, .5), (1.05, .18, .20), (0, 12, -16)))
    P.append(_p(box("Rail low", 1.0, .09, .035, wood, 0, .5), (.55, .40, .08), (0, 0, -7)))
    P.append(_p(box("Picket down", .09, .85, .025, wood, 0, .5), (1.2, .05, .38), (0, 40, 90)))
    for k, (y, sag) in enumerate([(.55, .40), (.85, .55)]):
        P += mk.wire("Wire %d" % (k + 1), (.05, y, .08), (2.0, .08 + k * .04, .26), sag, wire_m, .008, 9, 9, barb, 60 + k)
    return P

def _rust_post(rust, h=1.55, lean=1.5):
    return _p(lathe("Post", [(0.0, 0.0), (.042, 0.0), (.036, .1), (.034, h - .05), (.038, h), (0.0, h)], 6, rust, 'y', uvs=.4, smooth=False), (0, 0, 0), (0, 0, lean))

@asset("fences", "fence_rust_segment", 640, ("box", 2.0, 1.5, 0.15), "Rusted sheet-metal fence, 2.0 m per segment, 1.5 m high, wired to pipe posts. Repeat along +X; end with fence_rust_post.", "length")
def fence_rust_segment():
    rust = mat("Rust", "rust"); wire_m = Mat("Wire", "#6a6a6e", None, "metal")
    def corr(x, y):
        return .03 * math.sin(x * 2 * math.pi / .2)
    P = [_rust_post(rust)]
    s1 = card("Sheet 1", .96, 1.15, rust, 10, 2, thick=.005, bend=lambda x, y: corr(x, y) + .02 * (y / 1.15))
    P.append(_p(s1, (.55, .72, .06), (0, 0, 1.2)))
    s2 = card("Sheet 2", .96, 1.0, rust, 10, 2, thick=.005, bend=lambda x, y: corr(x, y) + .02 * (y / 1.0) + .14 * max(0, (x - .15) / .33) ** 2 * max(0, y / 1.0) ** 2 * (1 if y > 0 else 0))
    P.append(_p(s2, (1.50, .66, .04), (0, 0, -2.5)))
    for k, y in enumerate((.30, .78, 1.24)):
        P.append(_loop("Tie %d" % (k + 1), (0, y, 0.0), .052, wire_m, .004, 8))
    P += mk.wire("Brace 1", (0, .25, .09), (1.98, 1.15, .09), .03, wire_m, .004, 8)
    P += mk.wire("Brace 2", (0, 1.15, .09), (1.98, .30, .09), .03, wire_m, .004, 8)
    return P

@asset("fences", "fence_rust_post", 240, ("box", .1, 1.55, .1), "The end or corner post of a rusted metal fence, with the tie wire still on.", "none")
def fence_rust_post():
    rust = mat("Rust", "rust"); wire_m = Mat("Wire", "#6a6a6e", None, "metal")
    P = [_rust_post(rust, 1.5, -2.0)]
    for k, y in enumerate((.30, .78, 1.24)):
        P.append(_loop("Tie %d" % (k + 1), (0, y, 0.0), .052, wire_m, .004, 8))
    P += mk.wire("Tail", (0, 1.2, .04), (.45, .95, .20), .05, wire_m, .004, 6)
    return P

@asset("fences", "fence_rust_broken", 520, ("box", 2.0, .8, 0.6), "A fallen rusted fence segment: one sheet flat on the ground, the other hanging off its wire.", "length")
def fence_rust_broken():
    rust = mat("Rust", "rust"); wire_m = Mat("Wire", "#6a6a6e", None, "metal")
    corr = lambda x, y: .03 * math.sin(x * 2 * math.pi / .2)
    P = [_rust_post(rust, 1.35, 12.0)]
    P.append(_p(card("Sheet down", .96, 1.15, rust, 10, 2, thick=.005, bend=lambda x, y: corr(x, y)), (1.0, .06, .35), (-86, 8, 0)))
    P.append(_p(card("Sheet hanging", .96, 1.0, rust, 10, 2, thick=.005, bend=lambda x, y: corr(x, y) + .1 * max(0, (y + .5)) ** 2), (.62, .62, .10), (0, 0, -31)))
    P += mk.wire("Wire", (0, .90, .08), (1.4, .10, .30), .15, wire_m, .004, 8)
    P.append(_loop("Tie", (0, .90, 0.0), .052, wire_m, .004, 8))
    return P

def _steel_post(steel, h=3.1):
    P = [_p(box("Post", .10, h, .10, steel, 0, .4), (0, h / 2, 0)), _p(box("Base plate", .30, .03, .30, steel, 0, .4), (0, .015, 0))]
    for sgn in (-1, 1):
        P.append(_p(box("Bracket %s" % ("out" if sgn > 0 else "in"), .05, .05, .50, steel, 0, .4), (0, h - .08, sgn * .20), (-sgn * 28, 0, 0)))
    return P

@asset("fences", "fence_steel_segment", 800, ("box", 2.5, 3.3, 0.35), "Tall steel fence, 2.5 m per segment and about 3.1 m high (1.7x the player): bars, barbed wire on top, thick cables between the posts. Repeat along +X; end with fence_steel_post.", "length")
def fence_steel_segment():
    steel = mat("Steel", "steel"); cable = Mat("Cable", "#3c3c42", None, "metal"); wire_m = Mat("Wire", "#55555a", None, "metal"); barb = Mat("Barbs", "#76767c", None, "metal")
    P = _steel_post(steel)
    for y in (2.72, 1.55, .34):
        P.append(_p(box("Rail", 2.4, .05, .05, steel, 0, .4), (1.25, y, 0)))
    for k in range(12):
        P.append(_p(box("Bar %d" % (k + 1), .022, 2.46, .022, steel, 0, .3), (.22 + k * .19, 1.55, 0)))
    for k, (y, z) in enumerate([(3.14, -.20), (3.28, 0.0), (3.14, .20)]):
        P += mk.wire("Barbed wire %d" % (k + 1), (0, y, z), (2.5, y, z), .03, wire_m, .009, 10, 14, barb, 70 + k)
    for k, y in enumerate((2.5, .95)):
        P.append(sweep("Cable %d" % (k + 1), [(0, y, .09), (.625, y - .09, .09), (1.25, y - .13, .09), (1.875, y - .09, .09), (2.5, y, .09)], .024, cable, 5, 1.0, smooth=False, cap=False))
    return P

@asset("fences", "fence_steel_post", 260, ("box", .3, 3.1, .3), "The end or corner post of the tall steel fence, with its barbed wire and cables left hanging.", "none")
def fence_steel_post():
    steel = mat("Steel", "steel"); cable = Mat("Cable", "#3c3c42", None, "metal"); wire_m = Mat("Wire", "#55555a", None, "metal"); barb = Mat("Barbs", "#76767c", None, "metal")
    P = _steel_post(steel)
    for k, (y, z) in enumerate([(3.14, -.20), (3.28, 0.0), (3.14, .20)]):
        P += mk.wire("Barbed wire %d" % (k + 1), (0, y, z), (-.5, y - .35, z), .06, wire_m, .009, 6, 4, barb, 80 + k)
    P.append(sweep("Cable", [(0, 2.5, .09), (-.25, 2.3, .09), (-.4, 1.8, .09)], .024, cable, 5, 1.0, smooth=False, cap=False))
    return P

@asset("fences", "fence_steel_broken", 640, ("box", 2.5, 3.1, 0.5), "A cut and bent section of the tall steel fence: bars pulled apart, cables and wire hanging.", "length")
def fence_steel_broken():
    steel = mat("Steel", "steel"); cable = Mat("Cable", "#3c3c42", None, "metal"); wire_m = Mat("Wire", "#55555a", None, "metal"); barb = Mat("Barbs", "#76767c", None, "metal")
    P = _steel_post(steel)
    P.append(_p(box("Rail low", 2.4, .05, .05, steel, 0, .4), (1.25, .34, 0)))
    P.append(_p(box("Rail top bent", 1.2, .05, .05, steel, 0, .4), (.62, 2.55, 0), (0, 0, -12)))
    for k in range(12):
        if k in (4, 5, 6): continue
        bent = 14 if k in (3, 7) else 0
        P.append(_p(box("Bar %d" % (k + 1), .022, 2.46 if not bent else 1.9, .022, steel, 0, .3), (.22 + k * .19 + (.06 if bent else 0), 1.55 if not bent else 1.2, 0), (0, 0, bent * (1 if k == 3 else -1))))
    for k, (y, z) in enumerate([(3.14, -.20), (3.28, 0.0), (3.14, .20)]):
        P += mk.wire("Barbed wire %d" % (k + 1), (0, y, z), (1.6, y - 1.2 - k * .2, z + .3), .15, wire_m, .009, 9, 10, barb, 90 + k)
    P.append(sweep("Cable", [(0, 2.5, .09), (.8, 2.25, .09), (1.5, 1.2, .14), (1.9, .25, .3)], .024, cable, 5, 1.0, smooth=False, cap=False))
    return P

# ================================================================== wall decor
@asset("wall_decor", "vine_panel_1x2", 180, ("none",), "A 1 x 2 m panel of 3D-looking vines (two layers, cut-out leaves) to stand flush against a wall or an abandoned thing: back of the panel at z = 0, front 0.06 m out. Tile it, or scale it.", "xy")
def vine_panel():
    v1 = mat("Vines back", "vine_overlay", alpha=True)
    P = []
    P.append(_p(card("Vines back", 1.0, 2.0, v1, 4, 8, uv_rect=(0, 0, 1, 2), bend=lambda x, y: .02 * math.sin(y * 2.2 + x * 3) + .02), (0, 1.0, 0)))
    P.append(_p(card("Vines front", 1.0, 2.0, v1, 4, 8, uv_rect=(.37, .21, 1.37, 2.21), bend=lambda x, y: .02 * math.sin(y * 2.6 + x * 2) + .055), (0.02, 1.0, 0)))
    return P

# ------------------------------------------------------------------ build, index, previews
def _ground(parts):
    lo = min(p.V[:, 1].min() for p in parts)
    for p in parts: p.V = p.V - np.array((0, lo, 0))

def _player_ref(x):
    m = Mat("Player", "#6a6c70", None, "matte")
    return [box("Player body", .44, 1.35, .26, m, 0, .5).at((x, .70 + .08, 0)), box("Player head", .20, .22, .20, m, 0, .5).at((x, 1.67, 0))]

def build(only=None):
    results = []
    for a in ASSETS:
        if only and only not in (a["sub"], a["sub"].split("/")[-1], a["key"]): continue
        _TX.clear() if False else None
        parts = a["fn"](); _ground(parts)
        tris = sum(p.tris() for p in parts)
        allv = np.vstack([p.V for p in parts]); size = allv.max(0) - allv.min(0)
        d = os.path.join(OUT, a["sub"]); os.makedirs(d, exist_ok=True)
        path = os.path.join(d, a["key"] + ".glb")
        write_glb(path, a["key"], parts, ROOT, {"category": a["sub"], "collider": a["collider"][0]})
        res = dict(key=a["key"], sub=a["sub"], path="assets/map models/%s/%s.glb" % (a["sub"], a["key"]), tris=int(tris), budget=a["budget"], ok=bool(tris <= a["budget"]),
                   size_m=[round(float(v), 2) for v in size], height_vs_player=round(float(size[1]) / PLAYER_H, 2), collider=list(a["collider"]), scale=a["scale"],
                   textures=sorted({p.mat.name for p in parts}), note=a["note"], parts=len(parts))
        results.append(res); a["parts_cache"] = parts
        print("%-26s %5d / %-4d tris %s  %s m" % (a["key"], tris, a["budget"], "ok " if res["ok"] else "OVER", " x ".join("%.2f" % v for v in size)))
    return results

def write_textures():
    d = os.path.join(OUT, "textures"); os.makedirs(os.path.join(d, "parts"), exist_ok=True)
    out = {}
    for k in TEXTURES:
        im = tx(k); path = os.path.join(d if k in MAIN_TEXTURES else os.path.join(d, "parts"), k + ".png"); im.save(path)
        out[k] = os.path.relpath(path, ROOT).replace(os.sep, "/")
    return out

def write_materials(tex):
    d = os.path.join(OUT, "materials"); os.makedirs(d, exist_ok=True)
    def tres(name, key, extra):
        txt = '[gd_resource type="StandardMaterial3D" load_steps=2 format=3]\n\n[ext_resource type="Texture2D" path="res://%s" id="1"]\n\n[resource]\nalbedo_texture = ExtResource("1")\ntexture_filter = 0\nroughness = 1.0\n%s' % (tex[key], extra)
        open(os.path.join(d, name + ".tres"), "w").write(txt)
    tres("moss", "moss_tile", "uv1_triplanar = true\nuv1_world_triplanar = true\nuv1_scale = Vector3(0.5, 0.5, 0.5)\n")
    tres("gravel_road", "gravel_road", "uv1_triplanar = true\nuv1_world_triplanar = true\nuv1_scale = Vector3(0.5, 0.5, 0.5)\n")
    tres("dirt_road", "dirt_road", "uv1_triplanar = true\nuv1_world_triplanar = true\nuv1_scale = Vector3(0.4, 0.4, 0.4)\n")
    tres("vine_overlay", "vine_overlay", "transparency = 2\nalpha_scissor_threshold = 0.5\ncull_mode = 2\nuv1_scale = Vector3(1, 1, 1)\n")

def previews(results):
    os.makedirs(PREV, exist_ok=True)
    groups = {}
    for a in ASSETS:
        if "parts_cache" not in a: continue
        groups.setdefault(a["sub"].split("/")[-1], []).append(a)
    for gname, items in groups.items():
        cols = 4 if len(items) > 6 else 3; rows = (len(items) + cols - 1) // cols
        W, H = 300, 300; sheet = Image.new("RGB", (W * cols, H * rows), (26, 30, 28))
        for i, a in enumerate(items):
            parts = [p.copy() for p in a["parts_cache"]]
            allv = np.vstack([p.V for p in parts]); lo, hi = allv.min(0), allv.max(0)
            cx = (lo[0] + hi[0]) / 2; cz = (lo[2] + hi[2]) / 2
            for p in parts: p.V = p.V - np.array((cx, 0, cz))
            width = hi[0] - lo[0]
            parts += _player_ref(-(width / 2 + .55)) if a["sub"] != "wall_decor" else []
            allv = np.vstack([p.V for p in parts]); ext = (allv[:, 1].max() - 0) * 1.25
            allv_c = allv.copy();
            for p in parts: p.V = p.V - np.array((0, (allv[:, 1].max()) / 2, 0))
            ext = max(ext, (allv[:, 0].max() - allv[:, 0].min()) * .75) * 1.1
            r = next(x for x in results if x["key"] == a["key"])
            im = render_preview(parts, ROOT, (W, H), -32 if a["sub"] != "fences" else -22, 14, bg=(36, 44, 40), title="%s  %d tris" % (a["key"], r["tris"]), ext=ext * 1.15)
            sheet.paste(im, ((i % cols) * W, (i // cols) * H))
        sheet.save(os.path.join(PREV, "%s.png" % gname))

def write_index(results, tex):
    idx = {"about": "Map models for building levels (not inventory items). Built by tools/build_map_models.py. Metres, +Y up, pivot at the base; the player is %.2f m tall." % PLAYER_H,
           "player_height_m": PLAYER_H, "textures": tex, "materials": {n: "assets/map models/materials/%s.tres" % n for n in ("moss", "gravel_road", "dirt_road", "vine_overlay")},
           "assets": results}
    json.dump(idx, open(os.path.join(OUT, "index.json"), "w"), indent=1)

def write_markdown(results, tex):
    cats = [("foliage/bushes", "Bushes"), ("foliage/trees", "Trees"), ("rocks", "Rocks"), ("fences", "Fences"), ("wall_decor", "Wall decor")]
    L = ["# Map models", "",
         "Props for building levels (not inventory items). Everything here is generated by `tools/build_map_models.py` into `assets/map models/`; "
         "`index.json` is the same list for scripts. Metres, +Y up, pivot at the base. **The player is %.2f m tall** (the capsule in `scenes/characters/player.tscn`), "
         "so the last column says how each model compares." % PLAYER_H, "",
         "Low-poly, PS1 style: the detail is in the textures (painted light and shadow), not the geometry. Each model states a triangle budget; the build reports the real count.", ""]
    for sub, title in cats:
        items = [r for r in results if r["sub"] == sub]
        if not items: continue
        L += ["## " + title, "", "| Model | Triangles (budget) | Size W x H x D (m) | Height vs player | Suggested collider | Notes |", "|---|---|---|---|---|---|"]
        for r in items:
            c = r["collider"]; cs = c[0] + (" " + " x ".join("%.2f" % v for v in c[1:]) if len(c) > 1 else "")
            L.append("| `%s` | %d (%d) | %s | %.2fx | %s | %s |" % (r["path"].replace("assets/map models/", ""), r["tris"], r["budget"], " x ".join("%.2f" % v for v in r["size_m"]), r["height_vs_player"], cs, r["note"]))
        L.append("")
    L += ["## Textures and materials", "",
          "Tileable, low resolution, with the 3D look painted in (light from the top left). In `textures/`:", "",
          "- `moss_tile.png` (128 px): moss for walls, ground and rocks. Material `materials/moss.tres` (world-space triplanar, 2 m per tile).",
          "- `gravel_road.png` (128 px) and `dirt_road.png` (128 px): for roads and paths. Materials `materials/gravel_road.tres`, `materials/dirt_road.tres` (world-space triplanar, no UV needed: just assign the material to the road mesh).",
          "- `vine_overlay.png` (128 px, with transparency): vines with cut-out leaves for walls and abandoned things. Material `materials/vine_overlay.tres` (alpha scissor, double-sided): put it on a quad against a wall, or use the ready-made `wall_decor/vine_panel_1x2.glb`.",
          "- `textures/parts/`: the bark, leaf, rock, rust, rotten-wood and steel textures the models use; reuse them for anything new so the set stays consistent.", "",
          "## Using them", "",
          "- **Trees, bushes, rocks:** drop the .glb into a scene. Each size is its own model; scale uniformly if you need something in between (bushes take 0.5x to 3x well).",
          "- **Fences:** repeat `*_segment` along +X (2.0 m for wood and rust, 2.5 m for steel) and finish the run with the matching `*_post`. Use `*_broken` to break a run up. The wire and cables join up because every segment starts at its post.",
          "- **Colliders:** the models carry none. The suggested collider in the tables is a box, cylinder or sphere sized to the model (trees: the trunk only).", "",
          "## Adding more", "",
          "1. Write a function in `tools/build_map_models.py` that returns a list of propkit parts, and decorate it with `@asset(subfolder, key, triangle_budget, collider, note)`. The build, `index.json`, this file and the previews pick it up.",
          "2. Reuse the helpers in `tools/mapkit.py` (`blob`, `trunk`, `branch`, `cone`, `rock`, `wire`) and the shared textures (`mat(name, texture_key)`), and add new textures to `TEXTURES`.",
          "3. New category: use a new subfolder name in `@asset`, and add it to the list at the top of `write_markdown`. Run `python3 tools/build_map_models.py`.",
          "4. Ideas that slot straight in: more tree species and a dead-tree set, stumps and logs, reeds and tall grass, more rock designs, wooden and chain-link gates, walls and curbs, road and path textures (asphalt, cracked concrete), a ground-cover moss decal.", ""]
    open(os.path.join(OUT, "MAP_MODELS_INDEX.md"), "w").write("\n".join(L))

def texture_preview():
    """Each main texture tiled 3 x 3, the vines laid over a stand-in wall colour: docs/project/map_models/textures.png"""
    os.makedirs(PREV, exist_ok=True)
    names = ["moss_tile", "gravel_road", "dirt_road", "vine_overlay"]
    T = 128 * 3
    sheet = Image.new("RGB", (len(names) * (T + 10) + 10, T + 40), (26, 30, 28)); d = ImageDraw.Draw(sheet)
    for i, n in enumerate(names):
        base = Image.new("RGBA", (T, T), (96, 92, 86, 255)) if n == "vine_overlay" else Image.new("RGBA", (T, T), (0, 0, 0, 255))
        im = tx(n).convert("RGBA")
        for x in range(3):
            for y in range(3): base.alpha_composite(im, (x * 128, y * 128))
        sheet.paste(base.convert("RGB"), (10 + i * (T + 10), 30)); d.text((14 + i * (T + 10), 10), n + (".png  (3 x 3 tiles, over a wall colour)" if n == "vine_overlay" else ".png  (3 x 3 tiles)"), fill=(220, 214, 190))
    sheet.save(os.path.join(PREV, "textures.png"))

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--list" in sys.argv:
        for a in ASSETS: print("%-14s %-26s budget %d" % (a["sub"], a["key"], a["budget"])); sys.exit()
    res = build(args[0] if args else None)
    if not args:
        tex = write_textures(); write_materials(tex); write_index(res, tex); write_markdown(res, tex); previews(res); texture_preview()
        bad = [r["key"] for r in res if not r["ok"]]
        print("\n%d models; over budget: %s" % (len(res), bad or "none"))
