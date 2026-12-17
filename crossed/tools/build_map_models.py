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
import zlib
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
BUDGET_MUL = {"buildings": 3.0, "vehicles": 2.0}      # detail pass (Dec 2026): budgets raised with the extra detail; big models get the most
def asset(sub, key, budget, collider, note="", scale="uniform", ground=True):
    budget = int(math.ceil(budget * BUDGET_MUL.get(sub.split("/")[0], 2.0) / 10.0) * 10)
    def deco(fn):
        ASSETS.append(dict(sub=sub, key=key, budget=budget, collider=collider, note=note, scale=scale, fn=fn, ground=ground)); return fn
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
BUDG = {"s": 120, "m": 150, "l": 200}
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
TREE_BUDGET = {"sapling": 300, "grown": 900, "tall": 1150}
def _build_tree(sp, stage):
    """Detail pass 2: every leaf clump sits on its own branch from the trunk (with twigs into it), roots flare at the base;
    spruces carry a trunk to the tip and limbs under each tier."""
    S = TREES[sp]; si = STAGES.index(stage); H = S["H"][si]; n = S["n"][si]
    bark = mat("Bark", "bark_" + sp); leaf = mat("Leaves", "leaf_" + sp)
    rng = np.random.default_rng(len(sp) * 13 + si)
    th = H * S["trunk"] if sp != "evergreen" else H * .16
    base_r = max(0.034, S["br"] * H) if stage != "sapling" else 0.036
    lean = (S["lean"] * H, S["lean"] * H * .3)
    big = stage != "sapling"
    def tpt(f):                                                         # a point on the trunk's centre line, f = 0..1 of its height
        return np.array((lean[0] * f * f, th * f, lean[1] * f * f))
    if sp == "evergreen":
        P = [mk.trunk("Trunk", base_r, base_r * .18, H * .97, bark, lean, 6 if big else 4, 6 if big else 3, 1.45 if big else 1.1, si + 1)]
        r0 = H * .17 if big else H * .26
        top = th * .7
        for k in range(n):                                              # stacked tiers, widest at the bottom
            t = k / max(1, n - 1)
            r = r0 * (1.0 - .78 * t) + .1; hh = (H - top) / n * 1.9
            y0 = top + (H - top - hh * .55) * t
            P.append(mk.cone("Tier %d" % (k + 1), r, hh, leaf, 8 if big else 6, y0, r * .12, si * 10 + k))
            if big:                                                     # limbs under the tier, from the trunk out to the skirt
                for j in range(5):
                    a = 2 * math.pi * (j + .5 * (k % 2)) / 5 + rng.uniform(-.2, .2)
                    c = np.array((lean[0] * (y0 / H) ** 2, y0 + hh * .05, lean[1] * (y0 / H) ** 2))
                    tip = c + np.array((r * .85 * math.cos(a), -r * .18, r * .85 * math.sin(a)))
                    P.append(mk.branch("Limb %d.%d" % (k + 1, j + 1), c, tip, base_r * .16 * (1 - .6 * t), .008, bark, 4, -.02 * r))
        if big:
            P += _roots(base_r, bark, rng, 4)
        return P
    P = [mk.trunk("Trunk", base_r, base_r * (.5 if sp != "birch" else .55), th, bark, lean, 6 if big else 4, 4 if big else 3, 1.45 if big else 1.1, si + 1)]
    rx, ry, ring = S["rx"] * H, S["ry"] * H, S["ring"] * H
    if not big: rx, ry, ring = rx * 1.15, ry * 1.2, ring * 1.1
    y_mid = th + ry * .55
    clumps = []
    for k in range(n - 1):                                              # a ring of clumps round the crown, each a little higher than the last
        a = 2 * math.pi * k / (n - 1) + rng.uniform(0, .6); r = ring * rng.uniform(.8, 1.1) * (1.3 if big else 1.0)
        x, z = lean[0] * 1.2 + r * math.cos(a), lean[1] + r * math.sin(a)
        y = y_mid + (k % 3) * ry * (.6 if big else .45) + rng.uniform(-.05, .05) * H + (ry * .25 if big else 0)
        f = .8 if big else 1.0                                          # a little smaller and further out, so the limbs show between clumps
        sc = (rx * rng.uniform(.85, 1.05) * f, ry * rng.uniform(.9, 1.1) * f, rx * rng.uniform(.85, 1.05) * f)
        clumps.append(((x, y, z), sc))
    clumps.append(((lean[0] * 1.3, y_mid + ry * (1.6 if big else 1.25) + (n // 3) * ry * .3, lean[1]), (rx * .9, ry, rx * .9)))
    if big:                                                             # a few smaller clumps lower down, on their own limbs, to fill the crown
        for k in range(2):
            a = 2 * math.pi * rng.uniform(); r = ring * .9
            clumps.append(((lean[0] + r * math.cos(a), th * .88, lean[1] + r * math.sin(a)), (rx * .6, ry * .6, rx * .6)))
    for k, (c, sc) in enumerate(clumps):
        name = "Crown top" if k == n - 1 else "Crown %d" % (k + 1)
        P.append(mk.blob(name, sc[0], sc[1], sc[2], leaf, si * 20 + k, 7, (-55, 0, 55), .2).at(c))
        c = np.array(c, float)
        f0 = .62 + .3 * rng.uniform() if k != n - 1 else .97              # where the branch leaves the trunk
        p0 = tpt(f0)
        end = p0 + (c - p0) * .92                                       # into the middle of the clump, hidden in the leaves
        r0 = max(base_r * (.38 if k != n - 1 else .45) * (.7 if big else .9), .016)
        P.append(mk.branch("Branch %d" % (k + 1), p0, end, r0, max(.008, r0 * .25), bark, 5 if big else 4, .06 * H * (k != n - 1)))
        if big:                                                         # two twigs off the branch, out to the clump's edge
            for j in range(2):
                q0 = p0 + (c - p0) * (.55 + .15 * j)
                d = np.array((rng.uniform(-1, 1), rng.uniform(-.2, .6), rng.uniform(-1, 1))); d /= np.linalg.norm(d)
                q1 = c + d * np.array(sc) * .75
                P.append(mk.branch("Twig %d.%d" % (k + 1, j + 1), q0, q1, r0 * .35, .006, bark, 3, .02 * H))
    if big:
        P += _roots(base_r, bark, rng, 4)
    return P

def _roots(base_r, bark, rng, n):
    """Root flares spreading from the base into the ground."""
    P = []
    for j in range(n):
        a = 2 * math.pi * (j + rng.uniform(-.2, .2)) / n; L = base_r * rng.uniform(3.0, 4.5)
        P.append(sweep("Root %d" % (j + 1), [(0, base_r * 1.4, 0), (math.cos(a) * L * .45, base_r * .5, math.sin(a) * L * .45), (math.cos(a) * L, -.02, math.sin(a) * L)],
                       [base_r * .55, base_r * .3, base_r * .08], bark, 4, 1.0, False, True))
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
    post = _p(extrude("Post", prof, .12, wood, 0.01, 0.5), (0, 0, 0), (0, 0, lean))
    nails = Mat("Nail heads", "#3a3634", None, "metal")                     # detail pass: rusty nail heads where the rails meet the post
    return [post] + [lathe("Nail", [(0, 0), (.007, 0), (.007, .004), (0, .005)], 4, nails, 'z').at((0, 0, 0), (0, 0, lean)).at((math.sin(math.radians(-lean)) * y, y, .062)) for y in (.42, .92)]

def _loop(name, c, r, mat_, rr=.004, n=8):
    pts = [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + 0.012 * i / n, c[2] + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    return sweep(name, pts, rr, mat_, 3, 1.0, smooth=False, cap=False)

@asset("fences", "fence_wood_segment", 620, ("box", 2.0, 1.3, 0.2), "Rotting wood fence, 2.0 m per segment, 1.3 m high. Repeat along +X; end the run with fence_wood_post.", "length")
def fence_wood_segment():
    wood = mat("Wood", "wood_rotten"); wire_m = Mat("Wire", "#4a4a50", None, "metal"); barb = Mat("Barbs", "#6c6c72", None, "metal")
    P = _wood_post(wood)
    P.append(_p(box("Rail low", 1.92, .09, .035, wood, .006, .5), (1.0, .42, .085), (0, 0, 1.5)))
    P.append(_p(box("Rail high", 1.55, .09, .035, wood, .006, .5), (.82, .92, .085), (0, 0, -2.2)))
    for k, (x, h, lean) in enumerate([(.38, .92, 0), (.82, 1.05, 7), (1.30, .78, -4), (1.74, 1.0, 0)]):
        P.append(_p(box("Picket %d" % (k + 1), .09, h, .025, wood, 0, .5), (x, h / 2 + .1, .115), (0, 0, lean)))
    for k, (y, sag) in enumerate([(.62, .07), (.92, .09), (1.22, .06)]):
        P += mk.wire("Wire %d" % (k + 1), (0, y, .08), (2.0, y - .03, .08), sag, wire_m, .008, 9, 9, barb, 40 + k)
        P.append(_loop("Wrap %d" % (k + 1), (0, y, 0.0), .085, wire_m))
    return P

@asset("fences", "fence_wood_post", 300, ("box", .15, 1.3, .15), "The end or corner post of a rotting wood fence, with wire wrapped on and stubs hanging. Turn it 90 degrees for a corner.", "none")
def fence_wood_post():
    wood = mat("Wood", "wood_rotten"); wire_m = Mat("Wire", "#4a4a50", None, "metal"); barb = Mat("Barbs", "#6c6c72", None, "metal")
    P = _wood_post(wood, 1.34, -2.5)
    for k, y in enumerate((.62, .92, 1.22)):
        P.append(_loop("Wrap %d" % (k + 1), (0, y, 0.0), .085, wire_m))
        P += mk.wire("Stub %d" % (k + 1), (0, y, .08), (-.35, y - .20, .12), .03, wire_m, .008, 5, 3, barb, 50 + k)
    return P

@asset("fences", "fence_wood_broken", 520, ("box", 2.0, .6, 0.4), "A collapsed wood fence segment: leaning post, a fallen rail, the wire sagging to the ground.", "length")
def fence_wood_broken():
    wood = mat("Wood", "wood_rotten"); wire_m = Mat("Wire", "#4a4a50", None, "metal"); barb = Mat("Barbs", "#6c6c72", None, "metal")
    P = _wood_post(wood, 1.05, 17.0)
    P.append(_p(box("Rail fallen", 1.70, .09, .035, wood, .006, .5), (1.05, .18, .20), (0, 12, -16)))
    P.append(_p(box("Rail low", 1.0, .09, .035, wood, .006, .5), (.55, .40, .08), (0, 0, -7)))
    P.append(_p(box("Picket down", .09, .85, .025, wood, .006, .5), (1.2, .05, .38), (0, 40, 90)))
    for k, (y, sag) in enumerate([(.55, .40), (.85, .55)]):
        P += mk.wire("Wire %d" % (k + 1), (.05, y, .08), (2.0, .08 + k * .04, .26), sag, wire_m, .008, 9, 9, barb, 60 + k)
    return P

def _rust_post(rust, h=1.55, lean=1.5):
    return _p(lathe("Post", [(0.0, 0.0), (.042, 0.0), (.036, .1), (.034, h - .05), (.038, h), (0.0, h)], 8, rust, 'y', uvs=.4, smooth=False), (0, 0, 0), (0, 0, lean))

@asset("fences", "fence_rust_segment", 640, ("box", 2.0, 1.5, 0.15), "Rusted sheet-metal fence, 2.0 m per segment, 1.5 m high, wired to pipe posts. Repeat along +X; end with fence_rust_post.", "length")
def fence_rust_segment():
    rust = mat("Rust", "rust"); wire_m = Mat("Wire", "#6a6a6e", None, "metal")
    def corr(x, y):
        return .03 * math.sin(x * 2 * math.pi / .2)
    P = [_rust_post(rust)]
    s1 = card("Sheet 1", .96, 1.15, rust, 14, 2, thick=.005, bend=lambda x, y: corr(x, y) + .02 * (y / 1.15))
    P.append(_p(s1, (.55, .72, .06), (0, 0, 1.2)))
    s2 = card("Sheet 2", .96, 1.0, rust, 14, 2, thick=.005, bend=lambda x, y: corr(x, y) + .02 * (y / 1.0) + .14 * max(0, (x - .15) / .33) ** 2 * max(0, y / 1.0) ** 2 * (1 if y > 0 else 0))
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
    P.append(_p(card("Sheet down", .96, 1.15, rust, 14, 2, thick=.005, bend=lambda x, y: corr(x, y)), (1.0, .06, .35), (-86, 8, 0)))
    P.append(_p(card("Sheet hanging", .96, 1.0, rust, 14, 2, thick=.005, bend=lambda x, y: corr(x, y) + .1 * max(0, (y + .5)) ** 2), (.62, .62, .10), (0, 0, -31)))
    P += mk.wire("Wire", (0, .90, .08), (1.4, .10, .30), .15, wire_m, .004, 8)
    P.append(_loop("Tie", (0, .90, 0.0), .052, wire_m, .004, 8))
    return P

def _steel_post(steel, h=3.1):
    P = [_p(box("Post", .10, h, .10, steel, .006, .4), (0, h / 2, 0)), _p(box("Base plate", .30, .03, .30, steel, .006, .4), (0, .015, 0))]
    P += [_p(lathe("Post cap", [(0, 0), (.062, 0), (.062, .03), (.03, .06), (0, .065)], 6, steel, 'y'), (0, h, 0))]
    P += [_p(lathe("Anchor bolt", [(0, 0), (.014, 0), (.014, .02), (0, .024)], 4, steel, 'y'), (x, .03, z)) for x, z in ((-.1, -.1), (.1, .1))]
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

# ================================================================== furniture: end tables (3 styles; light / dark wood, dark stone; upright, tipped over, destroyed)
TEXTURES.update({
    "furn_wood_light": lambda: mk.tex_furn_wood("light", seed=11), "furn_wood_light2": lambda: mk.tex_furn_wood("light2", seed=12),
    "furn_wood_dark": lambda: mk.tex_furn_wood("dark", seed=13), "furn_wood_dark2": lambda: mk.tex_furn_wood("dark2", seed=14),
    "parquet_light": lambda: mk.tex_parquet("light", seed=15), "parquet_dark": lambda: mk.tex_parquet("dark", seed=16),
    "stone_dark": lambda: mk.tex_stone_dark(seed=17), "raw_wood": lambda: mk.tex_raw("wood", seed=18), "raw_stone": lambda: mk.tex_raw("stone", seed=19)})

def _bm(p, scale=.25, vertical=False): return mk.boxmap(p, scale, vertical)
def _all(parts, pos=(0, 0, 0), r=(0, 0, 0)):
    for p in parts: p.at((0, 0, 0), r).at(pos)
    return parts
def _flat(part):                                    # an extruded plan shape (x, y) with its thickness along z, laid flat: thickness up
    return part.at((0, 0, 0), (-90, 0, 0))
def _planar(part, d, cx=0.0, cy=0.0, axes=(0, 2)):
    part.UV = np.stack([(part.V[:, axes[0]] - cx) / d + .5, (part.V[:, axes[1]] - cy) / d + .5], 1); return part
def _rubble(name, mat_, n, area, seed, size=(.05, .11)):
    rng = np.random.default_rng(seed); P = []
    for k in range(n):
        s = rng.uniform(*size)
        P.append(mk.rock("%s %d" % (name, k + 1), "boulder", s, s * .7, s * .9, mat_, seed + k, 5, 3, .15).at((0, 0, 0), (0, rng.uniform(0, 360), 0)).at((rng.uniform(-area[0], area[0]), 0, rng.uniform(-area[1], area[1]))))
    return P

# ------------------------------------------------------------------ 1. the Shaker table: tapered legs, arched aprons, one drawer
def _taper_leg(name, h, wood, rt=.032, rb=.019):
    return _bm(lathe(name, [(0, 0), (rb, 0), (rt, h), (0, h)], 4, wood, 'y', .25, False, True, math.pi / 4), .2, True)

def _leg_piece(name, L, r0, r1, wood, top=True, bottom=False):
    """A length of tapered leg with splintered ends: the break comes to a ragged point."""
    pts = ([(0, -.02), (r0 * .5, -.034)] if bottom else [(0, 0)]) + [(r0, 0), (r1, L)] + ([(r1 * .45, L + .035), (0, L + .02)] if top else [(0, L)])
    return _bm(lathe(name, pts, 4, wood, 'y', .25, False, True, math.pi / 4), .2, True)

def _apron(name, length, h, t, wood, arch=.03, n=8):
    xs = np.linspace(-length / 2, length / 2, n)
    pts = [(x, -h + arch * (1 - (2 * x / length) ** 2)) for x in xs] + [(length / 2, 0), (-length / 2, 0)]
    return _bm(extrude(name, pts, t, wood, 0.0, .25), .25)

def _knob(wood):
    return lathe("Knob", [(0, 0), (.007, 0), (.007, .01), (.015, .018), (.010, .03), (0, .03)], 6, wood, 'z', .05)

SH_W, SH_D, SH_H, SH_T, SH_LX, SH_LZ = .60, .42, .64, .025, .255, .165
def _shaker(fin, drawer_out=0.0, with_box=False):
    wood = mat("Wood", "furn_wood_" + fin); front = mat("Drawer front", "furn_wood_" + fin + "2")
    P = [_bm(box("Top", SH_W, SH_T, SH_D, wood, .004, .25)).at((0, SH_H - SH_T / 2, 0))]
    for sx in (-1, 1):
        for sz in (-1, 1): P.append(_taper_leg("Leg", SH_H - SH_T, wood).at((sx * SH_LX, 0, sz * SH_LZ)))
    ay = SH_H - SH_T
    P.append(_apron("Apron back", 2 * SH_LX, .085, .02, wood).at((0, ay, -SH_LZ)))
    P.append(_apron("Apron front", 2 * SH_LX, .085, .02, wood).at((0, ay, SH_LZ)))
    for sx in (-1, 1): P.append(_apron("Apron end", 2 * SH_LZ, .085, .02, wood).at((0, 0, 0), (0, 90, 0)).at((sx * SH_LX, ay, 0)))
    fz = SH_LZ + .019 + drawer_out
    P.append(_bm(box("Drawer front", .34, .066, .016, front, .002, .25)).at((0, ay - .042, fz)))
    P.append(_knob(front).at((0, ay - .042, fz + .008)))
    if with_box:                                     # the drawer itself, slid half out
        for sx in (-1, 1): P.append(_bm(box("Drawer side", .012, .058, .30, front, 0, .25)).at((sx * .155, ay - .046, fz - .158)))
        P.append(_bm(box("Drawer back", .30, .058, .012, front, 0, .25)).at((0, ay - .046, fz - .302)))
        P.append(_bm(box("Drawer bottom", .30, .008, .29, front, 0, .25)).at((0, ay - .072, fz - .155)))
    return P

def _shaker_destroyed(fin):
    wood = mat("Wood", "furn_wood_" + fin); front = mat("Drawer front", "furn_wood_" + fin + "2"); raw = mat("Break", "raw_wood")
    L = SH_H - SH_T; P = []
    P.append(_taper_leg("Leg standing", L, wood).at((0, 0, 0), (0, 0, -7)).at((-.24, 0, -.15)))
    P.append(_leg_piece("Leg stump", .25, .019, .025, wood).at((.25, 0, -.16)))
    P.append(_leg_piece("Leg broken off", .33, .025, .032, wood, top=False, bottom=True).at((0, 0, 0), (0, 0, 84)).at((.42, .03, -.02)))
    P.append(_taper_leg("Leg fallen", L, wood).at((0, 0, 0), (90, 35, 0)).at((-.36, .03, .05)))
    a = [(-.30, -.21), (.03, -.21), (-.01, -.10), (.04, -.02), (.0, .08), (.035, .21), (-.30, .21)]
    b = [(.03, -.21), (.30, -.21), (.30, .21), (.035, .21), (0, .08), (.04, -.02), (-.01, -.10)]
    P.append(_bm(_flat(extrude("Top half", a, SH_T, wood, .003, .25))).at((0, 0, 0), (0, 0, 52)).at((-.13, .17, -.05)))
    P.append(_bm(_flat(extrude("Top half", b, SH_T, wood, .003, .25))).at((0, 0, 0), (5, 28, 0)).at((.08, .03, .18)))
    P.append(_flat(_apron("Apron piece", .30, .085, .02, wood)).at((0, 0, 0), (0, 22, 0)).at((-.02, .012, -.30)))
    P.append(_apron("Apron piece", .22, .085, .02, wood).at((0, 0, 0), (0, -30, 12)).at((.17, .10, -.24)))
    P.append(_bm(box("Drawer front piece", .19, .016, .066, front, .002, .25)).at((0, 0, 0), (0, 35, 0)).at((.36, .008, .30)))
    P.append(_bm(box("Drawer front piece", .15, .016, .066, front, .002, .25)).at((0, 0, 0), (0, -50, 4)).at((.18, .012, .42)))
    P.append(_bm(box("Drawer side", .30, .012, .058, front, 0, .25)).at((0, 0, 0), (0, 70, 0)).at((-.10, .006, .40)))
    P.append(_knob(front).at((0, 0, 0), (0, 40, 0)).at((.48, .015, .14)))
    rng = np.random.default_rng(5)
    for k in range(4):
        P.append(_bm(box("Splinter %d" % (k + 1), rng.uniform(.06, .14), .008, .012, raw, 0, .1)).at((0, 0, 0), (0, rng.uniform(0, 180), 0)).at((rng.uniform(-.3, .4), .004, rng.uniform(-.2, .4))))
    return P

# ------------------------------------------------------------------ 2. the round table: sunburst top, apron ring, turned legs, an X stretcher
TL = [(0, 0), (.026, 0), (.026, .035), (.017, .045), (.028, .11), (.017, .17), (.030, .27), (.017, .37), (.027, .45), (.031, .47), (.031, .55), (0, .55)]
TT_R, TT_H, TT_T = .28, .62, .035
def _turned_leg(name, wood, y0=0.0, y1=.55, jag_top=False, jag_bot=False):
    rad = lambda y: float(np.interp(y, [p[1] for p in TL[1:-1]], [p[0] for p in TL[1:-1]]))
    inner = [p for p in TL[1:-1] if y0 < p[1] < y1]
    pts = ([(0, y0 - .02), (rad(y0) * .5, y0 - .03)] if jag_bot else [(0, y0)]) + [(rad(y0), y0)] + inner + [(rad(y1), y1)] + ([(rad(y1) * .45, y1 + .03), (0, y1 + .02)] if jag_top else [(0, y1)])
    p = lathe(name, pts, 6, wood, 'y', .15, True, True)
    p.UV = p.UV[:, ::-1].copy(); return p

def _sunburst_disc(name, top_mat, r=TT_R, t=TT_T, segs=12):
    p = lathe(name, [(0, 0), (r - .006, 0), (r, .006), (r, t - .006), (r - .006, t), (0, t)], segs, top_mat, 'y', .2, False)
    return _planar(p, 2 * r)

def _turned(fin):
    wood = mat("Wood", "furn_wood_" + fin); top = mat("Top", "parquet_" + fin)
    P = [_sunburst_disc("Top", top).at((0, TT_H - TT_T, 0))]
    P.append(lathe("Apron", [(.235, -.065), (.248, -.065), (.248, 0), (.235, 0), (.235, -.065)], 12, wood, 'y', .2, False, False).fix_winding().at((0, TT_H - TT_T, 0)))
    for sx in (-1, 1):
        for sz in (-1, 1): P.append(_turned_leg("Leg", wood).at((sx * .172, 0, sz * .172)))
    P.append(_bm(box("Stretcher", .50, .024, .024, wood, 0, .25)).at((0, 0, 0), (0, 45, 0)).at((0, .125, 0)))
    P.append(_bm(box("Stretcher", .50, .024, .024, wood, 0, .25)).at((0, 0, 0), (0, -45, 0)).at((0, .149, 0)))
    return P

def _half_disc(name, top_mat, side, r=TT_R, t=TT_T, n=9):
    arc = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in np.linspace(-90, 90, n)] if side > 0 else \
          [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in np.linspace(90, 270, n)]
    zig = [(.012 * side, r * .5), (-.02 * side, r * .15), (.015 * side, -r * .2), (-.01 * side, -r * .55)]
    pts = arc + (zig if side > 0 else zig[::-1])
    p = extrude(name, pts, t, top_mat, .003, .2)
    _planar(p, 2 * r, axes=(0, 1))
    return _flat(p)

def _turned_destroyed(fin):
    wood = mat("Wood", "furn_wood_" + fin); top = mat("Top", "parquet_" + fin); P = []
    P.append(_half_disc("Top half", top, 1).at((.04, .0, -.06)))
    P.append(_half_disc("Top half", top, -1).at((0, 0, 0), (0, 0, -24)).at((-.12, .10, -.04)))
    P.append(_turned_leg("Leg", wood).at((0, 0, 0), (0, 0, 90)).at((.30, .03, .22)))
    P.append(_turned_leg("Leg", wood).at((0, 0, 0), (90, 0, 0)).at((0, 0, 0), (0, 60, 0)).at((-.25, .03, .12)))
    P.append(_turned_leg("Leg lower", wood, 0, .29, jag_top=True).at((0, 0, 0), (0, 0, 88)).at((.08, .03, .36)))
    P.append(_turned_leg("Leg upper", wood, .29, .55, jag_bot=True).at((0, 0, 0), (0, 0, -84)).at((-.36, .03, -.24)))
    P.append(_bm(box("Stretcher", .50, .024, .024, wood, 0, .25)).at((0, 0, 0), (0, 20, 0)).at((.0, .012, .26)))
    P.append(_bm(box("Stretcher piece", .22, .024, .024, wood, 0, .25)).at((0, 0, 0), (0, -35, 0)).at((.30, .012, -.18)))
    for k, (a0, a1, pos, yaw) in enumerate([(0, 120, (.05, .02, -.26), 0), (150, 250, (-.32, .02, .30), 40)]):
        pts = [(.242 * math.cos(math.radians(a)), 0, .242 * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 6)]
        P.append(sweep("Apron piece %d" % (k + 1), pts, .03, wood, 4, .2, False, True).at((0, 0, 0), (0, yaw, 0)).at(pos))
    return P

# ------------------------------------------------------------------ 3. the stone pedestal: a round top on a tapering column
ST_R, ST_H, ST_T = .26, .62, .03
COL = [(0, 0), (.150, 0), (.150, .022), (.135, .027), (.088, ST_H - ST_T), (0, ST_H - ST_T)]
def _stone(fin="dark"):
    st = mat("Stone", "stone_" + fin)
    P = [_planar(lathe("Top", [(0, 0), (ST_R - .005, 0), (ST_R, .005), (ST_R, ST_T - .005), (ST_R - .005, ST_T), (0, ST_T)], 16, st, 'y', .3, False), 2 * ST_R * 1.2).at((0, ST_H - ST_T, 0))]
    P.append(lathe("Column", COL, 16, st, 'y', .35, True))
    return P

def _col_r(y): return float(np.interp(y, [.027, ST_H - ST_T], [.135, .088]))
def _stone_destroyed(fin="dark"):
    st = mat("Stone", "stone_" + fin); raw = mat("Break", "raw_stone"); P = []
    P.append(lathe("Column stump", [(0, 0), (.150, 0), (.150, .022), (.135, .027), (_col_r(.20), .20), (_col_r(.20) * .55, .245), (.03, .215), (0, .23)], 10, st, 'y', .35, True))
    for k, (y0, y1, pos, yaw, roll) in enumerate([(.21, .40, (.30, 0, .10), 30, 90), (.40, .59, (-.05, 0, .38), -65, 92)]):
        r0, r1 = _col_r(y0), _col_r(y1)
        ch = lathe("Column piece %d" % (k + 1), [(0, -.01), (r0 * .5, -.03), (r0, 0), (r1, y1 - y0), (r1 * .5, y1 - y0 + .03), (0, y1 - y0 + .01)], 10, st, 'y', .35, True)
        P.append(ch.at((0, -(y1 - y0) / 2, 0)).at((0, 0, 0), (0, 0, roll)).at((0, 0, 0), (0, yaw, 0)).at((pos[0], r0, pos[2])))
    cuts = [(-15, 105), (105, 220), (220, 345)]
    for k, (a0, a1) in enumerate(cuts):
        c = (.02 * math.cos(math.radians((a0 + a1) / 2)), .02 * math.sin(math.radians((a0 + a1) / 2)))
        pts = [c] + [(ST_R * math.cos(math.radians(a)), ST_R * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 6)]
        piece = _planar(extrude("Top piece %d" % (k + 1), pts, ST_T, st, .003, .3), 2 * ST_R * 1.2, axes=(0, 1))
        _flat(piece)
        place = [((-.22, .0, -.18), (0, 20, 0)), ((.12, .06, -.30), (14, -40, 0)), ((-.40, .0, .22), (180, 75, 0))][k]
        P.append(piece.at((0, 0, 0), place[1]).at((place[0][0], place[0][1] + ST_T / 2, place[0][2])))
    P += _rubble("Rubble", raw, 4, (.42, .40), 31)
    return P

FURN_SETS = [("shaker", "light"), ("shaker", "dark"), ("turned", "light"), ("turned", "dark"), ("stone", "dark")]
FURN_DESC = {"shaker": "Shaker-style end table with one drawer, tapered legs and arched aprons, 0.60 x 0.64 x 0.42 m",
             "turned": "Round end table with turned legs, a sunburst plank top and an X stretcher, 0.56 m across, 0.62 m high",
             "stone": "Stone pedestal end table, a round top on a tapering column, 0.52 m across, 0.62 m high"}
FURN_BUDGET = {("shaker", "upright"): 360, ("shaker", "tipped"): 420, ("shaker", "destroyed"): 480,
               ("turned", "upright"): 800, ("turned", "tipped"): 800, ("turned", "destroyed"): 800,
               ("stone", "upright"): 340, ("stone", "tipped"): 340, ("stone", "destroyed"): 620}
FURN_COLL = {("shaker", "upright"): ("box", .60, .64, .42), ("shaker", "tipped"): ("box", .64, .60, .42), ("shaker", "destroyed"): ("none",),
             ("turned", "upright"): ("cylinder", .28, .62), ("turned", "tipped"): ("box", .62, .56, .56), ("turned", "destroyed"): ("none",),
             ("stone", "upright"): ("cylinder", .26, .62), ("stone", "tipped"): ("box", .62, .52, .52), ("stone", "destroyed"): ("none",)}
def _furn(style, fin, state):
    if state == "upright": return {"shaker": lambda: _shaker(fin), "turned": lambda: _turned(fin), "stone": lambda: _stone(fin)}[style]()
    if state == "tipped":
        if style == "shaker": return _all(_all(_shaker(fin, .15, True), r=(0, 0, 90)), r=(0, 18, 0))
        if style == "turned": return _all(_all(_turned(fin), r=(0, 0, 90)), r=(0, -22, 0))
        return _all(_all(_stone(fin), r=(0, 0, 79)), r=(0, 30, 0))
    return {"shaker": lambda: _shaker_destroyed(fin), "turned": lambda: _turned_destroyed(fin), "stone": lambda: _stone_destroyed(fin)}[style]()

for _st, _fin in FURN_SETS:
    for _state in ("upright", "tipped", "destroyed"):
        _key = "endtable_%s_%s%s" % (_st, _fin, "" if _state == "upright" else "_" + _state)
        _note = "%s, %s %s. %s" % (FURN_DESC[_st], _fin, "stone" if _st == "stone" else "wood",
                                    {"upright": "Standing.", "tipped": "Tipped over on its side" + (", the drawer slid half out." if _st == "shaker" else "."),
                                     "destroyed": "Smashed: broken legs and top, pieces on the floor" + (", the drawer in bits." if _st == "shaker" else (", the column in chunks with rubble." if _st == "stone" else "."))}[_state])
        asset("furniture/end_tables", _key, FURN_BUDGET[(_st, _state)], FURN_COLL[(_st, _state)], _note, "uniform")(lambda st=_st, fin=_fin, state=_state: _furn(st, fin, state))

# ================================================================== ground and terrain: grass, weeds, reeds, litter, dead wood, dead trees
TEXTURES.update({
    "grass_green": lambda: mk.tex_grass("green", seed=21), "grass_dry": lambda: mk.tex_grass("dry", seed=22), "grass_dead": lambda: mk.tex_grass("dead", seed=23),
    "grass_tall_green": lambda: mk.tex_grass("green", seed=24, n=40), "grass_tall_dry": lambda: mk.tex_grass("dry", seed=25, n=40), "grass_reed": lambda: mk.tex_grass("reed", seed=26, n=24),
    "weeds_yellow": lambda: mk.tex_weeds("yellow", seed=27), "weeds_white": lambda: mk.tex_weeds("white", seed=28),
    "litter_autumn": lambda: mk.tex_litter("autumn", seed=29), "litter_green": lambda: mk.tex_litter("green", seed=30), "litter_brown": lambda: mk.tex_litter("brown", seed=31),
    "ground_mud": lambda: mk.tex_ground("mud", seed=32), "ground_grass": lambda: mk.tex_ground("grass", seed=33), "ground_forest": lambda: mk.tex_ground("forest", seed=34),
    "ground_asphalt": lambda: mk.tex_ground("asphalt", seed=35), "ground_concrete": lambda: mk.tex_ground("concrete", seed=36),
    "rings_fresh": lambda: mk.tex_rings("fresh", seed=37), "rings_old": lambda: mk.tex_rings("old", seed=38), "rings_burnt": lambda: mk.tex_rings("burnt", seed=39),
    "bark_mossy": lambda: mk.tex_bark_variant("mossy", seed=40), "bark_rotten": lambda: mk.tex_bark_variant("rotten", seed=41),
    "bark_dead": lambda: mk.tex_bark_variant("dead", seed=42), "bark_burnt": lambda: mk.tex_bark_variant("burnt", seed=43)})
MAIN_TEXTURES = MAIN_TEXTURES + ("ground_mud", "ground_grass", "ground_forest", "ground_asphalt", "ground_concrete")

def _cards(name, tex, w, h, n=3, tilt=7, seed=0, wid_var=.15):
    """n alpha cards standing on the ground, crossed round the Y axis: a clump of grass or weeds. Cheap: 4 triangles a card."""
    rng = np.random.default_rng(seed); m = mat(name, tex, alpha=True); P = []
    for k in range(n):
        ww = w * rng.uniform(1 - wid_var, 1 + wid_var)
        c = card("%s %d" % (name, k + 1), ww, h, m, 1, 2, bend=lambda x, y: .05 * (y / h + .5) ** 2)
        P.append(c.at((0, h / 2, 0)).at((0, 0, 0), (rng.uniform(-tilt, tilt), 180 / n * k + rng.uniform(-12, 12), 0)))
    return P

for _c in ("green", "dry", "dead"):
    asset("ground/grass", "grass_clump_" + _c, 24, ("none",), "A clump of %s grass, 0.5 m across, 0.45 m high: three crossed cut-out cards. Scatter them; scale 0.5x to 2x." % _c)(lambda c=_c: _cards("Grass", "grass_" + c, .55, .45, 3, 8, len(c)))
for _c in ("green", "dry"):
    asset("ground/grass", "grass_tall_" + _c, 32, ("none",), "Tall %s grass, 0.7 m across and 1.0 m high: four crossed cards. Good for field edges and overgrown yards." % _c)(lambda c=_c: _cards("Tall grass", "grass_tall_" + c, .75, 1.0, 4, 10, len(c) + 3))
for _c in ("yellow", "white"):
    asset("ground/grass", "weeds_" + _c, 24, ("none",), "Broad-leaved weeds with small %s flowers, 0.5 m: three crossed cards." % _c)(lambda c=_c: _cards("Weeds", "weeds_" + c, .5, .42, 3, 6, len(c) + 5))

@asset("ground/grass", "reeds_cattail", 300, ("none",), "A clump of reeds with cattail heads, 1.3 m high: for ditches, ponds and wet ground.")
def reeds_cattail():
    P = _cards("Reed blades", "grass_reed", .7, 1.1, 3, 6, 9)
    stem = Mat("Reed stem", "#5a6e36", None, "matte"); head = Mat("Cattail", "#5a3a22", None, "matte")
    rng = np.random.default_rng(12)
    for k in range(7):
        x, z = rng.uniform(-.2, .2, 2); h = rng.uniform(1.0, 1.35); lean = rng.uniform(-.12, .12, 2)
        P.append(sweep("Stem %d" % (k + 1), [(x, 0, z), (x + lean[0] * .5, h * .5, z + lean[1] * .5), (x + lean[0], h, z + lean[1])], .006, stem, 3, 1.0, False, False))
        if k < 5: P.append(lathe("Cattail %d" % (k + 1), [(0, 0), (.016, .01), (.018, .11), (.012, .13), (0, .14)], 5, head, 'y').at((x + lean[0] * .82, h * .82, z + lean[1] * .82)))
    return P

def _decal(name, tex, size, seed):
    m = mat(name, tex, alpha=True); rng = np.random.default_rng(seed)
    a = card(name, size, size, m, 3, 3, bend=lambda x, y: .015 * math.sin(x * 2.3 + y * 1.7)).at((0, 0, 0), (-90, 0, 0)).at((0, 0, 0), (0, rng.uniform(0, 360), 0)).at((0, .015, 0))
    b = card(name + " 2", size * .6, size * .6, m, 2, 2, uv_rect=(.3, .2, .9, .8)).at((0, 0, 0), (-90, 0, 0)).at((0, 0, 0), (0, rng.uniform(0, 360), 0)).at((size * .3, .025, -size * .2))
    return [a, b]
for _c in ("autumn", "green", "brown"):
    asset("ground/litter", "leaf_litter_" + _c, 40, ("none",), "A 1.5 m patch of fallen %s leaves and twigs, lying flat (cut-out): for floors, roads and woods. Overlap a few." % _c)(lambda c=_c: _decal("Leaves", "litter_" + c, 1.5, len(c)))

@asset("ground/litter", "twig_scatter", 200, ("none",), "A scatter of dead twigs and sticks, about 1.2 m across.")
def twig_scatter():
    bark = mat("Twigs", "bark_dead"); rng = np.random.default_rng(14); P = []
    for k in range(9):
        x, z = rng.uniform(-.6, .6, 2); a = rng.uniform(0, math.pi); L = rng.uniform(.25, .6)
        d = np.array((math.cos(a), 0, math.sin(a))) * L / 2
        P.append(sweep("Twig %d" % (k + 1), [(x - d[0], .012, z - d[2]), (x + rng.uniform(-.03, .03), .02, z + rng.uniform(-.03, .03)), (x + d[0], .012, z + d[2])], rng.uniform(.008, .016), bark, 3, .3, False, True))
    return P

def _log(name, kind, L=2.2, r=.22, hollow=False):
    bark = mat("Bark", {"fresh": "bark_oak", "mossy": "bark_mossy", "rotten": "bark_rotten"}[kind])
    ends = mat("Cut end", "rings_fresh" if kind == "fresh" else "rings_old")
    P = [lathe(name, [(r * .96, -L / 2), (r, -L / 2 + .1), (r * .97, L / 2 - .1), (r * .93, L / 2)], 8, bark, 'x', .4, False, False)]
    for sgn in (-1, 1):
        if hollow and sgn > 0:                                               # an open, rotten end: a dark funnel into the log
            hole = lathe("Hollow end", [(0, -.35), (r * .55, -.35), (r * .62, 0), (r * .93, 0)], 8, mat("Rot", "rings_old"), 'x', .3, False, True)
            P.append(_planar(hole, r * 2, axes=(1, 2)).at((0, 0, 0), (0, 180, 0)).at((L / 2, 0, 0)))
        else:
            disc = _planar(lathe("End", [(0, 0), (r * .95, 0)], 8, ends, 'x', .3, False, True), r * 2, axes=(1, 2))
            P.append(disc.at((0, 0, 0), (0, 0 if sgn < 0 else 180, 0)).at((sgn * L / 2, 0, 0)))
    for p in P: p.at((0, r * .92, 0))
    return P

asset("ground/deadwood", "log_fresh", 120, ("cylinder", .22, 2.2), "A felled log, 2.2 m long, 0.44 m thick, freshly cut ends.")(lambda: _log("Log", "fresh"))
asset("ground/deadwood", "log_mossy", 120, ("cylinder", .22, 2.2), "An old log gone green with moss, grey cut ends.")(lambda: _log("Log", "mossy"))
asset("ground/deadwood", "log_rotten_hollow", 160, ("cylinder", .22, 2.2), "A rotten, hollow log: soft dark bark with fungus, one end open.")(lambda: _log("Log", "rotten", hollow=True))

def _stump(kind):
    bark = mat("Bark", {"fresh": "bark_oak", "mossy": "bark_mossy", "broken": "bark_dead"}[kind])
    r, h = .26, (.38 if kind != "broken" else .75)
    P = [lathe("Stump", [(0, 0), (r * 1.45, 0), (r * 1.1, .06), (r, .18), (r * .97, h), (0, h)], 8, bark, 'y', .4, False, True)]
    st = P[0]
    if kind == "broken":                                                     # a ragged, splintered top instead of a saw cut
        rng = np.random.default_rng(17)
        top = st.V[:, 1] > h - 1e-6
        st.V[top, 1] += rng.uniform(-.18, .22, top.sum()) * (np.hypot(st.V[top, 0], st.V[top, 2]) > .01) + .05 * (np.hypot(st.V[top, 0], st.V[top, 2]) <= .01)
    else:
        disc = _planar(lathe("Cut top", [(0, 0), (r * .97, 0)], 8, mat("Rings", "rings_fresh" if kind == "fresh" else "rings_old"), 'y', .3, False, True), r * 2, axes=(0, 2))
        P.append(disc.at((0, 0, 0), (180, 0, 0)).at((0, h + .002, 0)))
    for k in range(4):                                                       # roots
        a = k * math.pi / 2 + .4
        P.append(sweep("Root %d" % (k + 1), [(r * .8 * math.cos(a), .12, r * .8 * math.sin(a)), (r * 1.6 * math.cos(a), .05, r * 1.6 * math.sin(a)), (r * 2.2 * math.cos(a + .2), 0.0, r * 2.2 * math.sin(a + .2))], [.07, .05, .025], bark, 4, .3, False, True))
    return P
asset("ground/deadwood", "stump_fresh", 210, ("cylinder", .3, .4), "A sawn stump, 0.4 m high, pale fresh rings on top, roots spreading.")(lambda: _stump("fresh"))
asset("ground/deadwood", "stump_mossy", 210, ("cylinder", .3, .4), "An old, mossy stump with grey weathered rings.")(lambda: _stump("mossy"))
asset("ground/deadwood", "stump_broken", 210, ("cylinder", .3, .9), "A dead trunk snapped off 0.75 to 0.95 m up: grey, splintered top.")(lambda: _stump("broken"))

def _branch_fallen(kind, seed):
    bark = mat("Bark", "bark_dead" if kind == "dead" else "bark_mossy"); rng = np.random.default_rng(seed)
    path = [(-1.0, .06, 0), (-.3, .09, .08), (.4, .07, -.05), (1.1, .05, .06)]
    P = [sweep("Branch", path, [.07, .06, .045, .025], bark, 5, .3, False, True)]
    for k in range(4):
        t = .2 + .2 * k; p0 = np.array(path[1]) * (1 - t) + np.array(path[2]) * t
        a = rng.uniform(-1.2, 1.2) + (math.pi if k % 2 else 0); L = rng.uniform(.35, .7)
        P.append(sweep("Twig %d" % (k + 1), [p0, p0 + np.array((math.cos(a) * L * .5, .05, math.sin(a) * L * .5)), p0 + np.array((math.cos(a) * L, .1 + rng.uniform(0, .15), math.sin(a) * L))], [.03, .018, .008], bark, 4, .3, False, True))
    return P
asset("ground/deadwood", "branch_fallen_dead", 220, ("none",), "A fallen dead branch, 2.1 m, grey with side twigs.")(lambda: _branch_fallen("dead", 3))
asset("ground/deadwood", "branch_fallen_mossy", 220, ("none",), "A fallen branch gone soft and mossy.")(lambda: _branch_fallen("mossy", 4))

def _dead_tree(kind, H=6.5, seed=5):
    bark = mat("Bark", {"bare": "bark_dead", "dark": "bark_rotten", "burnt": "bark_burnt", "snapped": "bark_dead"}[kind])
    rng = np.random.default_rng(seed); P = []
    th = H * (.55 if kind != "burnt" else .7)
    P.append(mk.trunk("Trunk", .24, .10, th, bark, (rng.uniform(-.2, .2), rng.uniform(-.2, .2)), 6, 4, 1.5, seed))
    nb = 6 if kind != "burnt" else 3
    for k in range(nb):
        a = 2 * math.pi * k / nb + rng.uniform(-.3, .3); y0 = th * rng.uniform(.55, .95); L = H * rng.uniform(.25, .4)
        p0 = np.array((0, y0, 0)); p1 = p0 + np.array((math.cos(a) * L * .7, L * .6, math.sin(a) * L * .7))
        P.append(mk.branch("Limb %d" % (k + 1), p0, p1, .07, .02, bark, 5, .05 * H))
        for j in range(2 if kind != "burnt" else 1):
            q1 = p1 + np.array((math.cos(a + (j - .5) * 1.4) * L * .35, L * .3, math.sin(a + (j - .5) * 1.4) * L * .35))
            P.append(mk.branch("Twig %d.%d" % (k + 1, j + 1), p1, q1, .02, .006, bark, 4, .02 * H))
    return P

def _dead_tree_snapped():
    bark = mat("Bark", "bark_dead"); P = _stump("broken")
    for p in P: p.V = p.V * np.array((1.0, 2.6, 1.0))                        # a taller broken trunk, about 2.2 m
    top = _dead_tree("bare", 5.0, 8)
    for p in top: p.at((0, -1.6, 0)).at((0, 0, 0), (0, 0, 82)).at((-.4, .25, .3))
    return P + [p for p in top if p.V[:, 1].max() > -10]

asset("ground/deadwood", "tree_dead_bare", 560, ("cylinder", .26, 3.5), "A dead, bare tree, 6.5 m: grey weathered wood, no leaves.")(lambda: _dead_tree("bare", 6.5, 5))
asset("ground/deadwood", "tree_dead_dark", 560, ("cylinder", .26, 3.5), "A dead tree with dark, rotting, mossy bark, 6.5 m.")(lambda: _dead_tree("dark", 6.5, 6))
asset("ground/deadwood", "tree_dead_burnt", 260, ("cylinder", .26, 4.5), "A burned tree, 6.5 m: charred black trunk with a glow of old embers in the cracks, few limbs left.")(lambda: _dead_tree("burnt", 6.5, 7))
asset("ground/deadwood", "tree_dead_snapped", 760, ("cylinder", .3, 2.2), "A dead tree snapped about 2 m up, the top lying on the ground beside it.")(_dead_tree_snapped)

# ================================================================== roads and outdoors
TEXTURES.update({
    "road_clean": lambda: mk.tex_road("clean", seed=55), "road_cracked": lambda: mk.tex_road("cracked", seed=55), "road_ruined": lambda: mk.tex_road("ruined", seed=55),
    "stop_clean": lambda: mk.tex_stop("clean"), "stop_rusty": lambda: mk.tex_stop("rusty"),
    "sign_green_clean": lambda: mk.tex_sign_blank("clean"), "sign_green_rusty": lambda: mk.tex_sign_blank("rusty"),
    "cone_new": lambda: mk.tex_cone("new"), "cone_faded": lambda: mk.tex_cone("faded"), "stripes_new": lambda: mk.tex_stripes("new"), "stripes_faded": lambda: mk.tex_stripes("faded"),
    "tread": lambda: mk.tex_tread(), "burnt": lambda: mk.tex_burnt(seed=65), "steel_rusty": lambda: mk.tex_paint((128, 132, 136), .5, seed=66),
    "paint_black": lambda: mk.tex_paint((34, 34, 36), .04, seed=60), "paint_blue_faded": lambda: mk.tex_paint((70, 96, 132), .38, seed=61), "paint_red_rusty": lambda: mk.tex_paint((150, 40, 32), .6, seed=62),
    "car_red": lambda: mk.tex_paint((150, 36, 30), .42, seed=63), "car_blue": lambda: mk.tex_paint((62, 86, 120), .55, seed=64)})
MAIN_TEXTURES = MAIN_TEXTURES + ("road_clean", "road_cracked", "road_ruined")

def _grid(name, nx, nz, pos, uvf, mat_):
    V = []; UV = []; F = []
    for i in range(nx + 1):
        for j in range(nz + 1):
            p_ = pos(i, j); V.append(p_); UV.append(uvf(i, j, p_))
    for i in range(nx):
        for j in range(nz):
            a = i * (nz + 1) + j; b = a + nz + 1
            F += [(a, a + 1, b + 1), (a, b + 1, b)]
    g = Part(name, V, F, UV, mat_, False)
    t = g.V[g.F[0]]
    if np.cross(t[1] - t[0], t[2] - t[0])[1] < 0: g.F = g.F[:, ::-1]
    return g

def _quad(name, x0, x1, z0, z1, y, mat_, uvs=2.0):
    return _grid(name, 1, 1, lambda i, j: (x0 + (x1 - x0) * i, y, z0 + (z1 - z0) * j), lambda i, j, p_: (p_[0] / uvs, p_[2] / uvs), mat_)

def _img_planar(part, w, h):
    part.UV = np.stack([part.V[:, 0] / w + .5, .5 - part.V[:, 1] / h], 1); return part

def _rot_about(parts, pivot, r):
    px, py, pz = pivot
    for q in parts: q.at((-px, -py, -pz)); q.at((0, 0, 0), r); q.at((px, py, pz))
    return parts

# ------------------------------------------------------------------ roads: 7.2 m, two lanes, 1 m shoulders; pieces run along +X from x = 0, centred on z = 0
RW, RSH, RL = 7.2, 1.0, 8.0
def _dip(x, z):
    d = 0.0
    for u, v, r in mk.POTHOLES:
        for k in range(-1, 3):
            px, pz, rad = (v + k) * RW, u * RW - RW / 2, r * RW
            d -= .09 * max(0.0, 1 - math.hypot(x - px, z - pz) / rad) ** .6
    return d

def _road_parts(state, centre, length, width_uv=True):
    m = mat("Road", "road_" + state)
    return m

def _shoulders(state, segs):
    sh = mat("Shoulder", "gravel_road" if state != "ruined" else "dirt_road")
    return [_grid("Shoulder", nx, 1, f, lambda i, j, p_: (p_[0] / 2.0, p_[2] / 2.0), sh) for (nx, f) in segs]

def _verge(state, spots, seed):
    if state == "clean": return []
    P = []; rng = np.random.default_rng(seed)
    for k, (x, z) in enumerate(spots[: (2 if state == "cracked" else len(spots))]):
        P += _all(_cards("Weeds", "grass_dry" if k % 2 else "grass_green", .5, .35 if state == "cracked" else .5, 2, 6, seed + k), pos=(x, .02, z))
    return P

def _road_straight(state):
    m = mat("Road", "road_" + state); ru = state == "ruined"
    road = _grid("Road", 16, 8, lambda i, j: (RL * i / 16, .02 + (_dip(RL * i / 16, -RW / 2 + RW * j / 8) if ru else 0), -RW / 2 + RW * j / 8),
                 lambda i, j, p_: ((p_[2] + RW / 2) / RW, p_[0] / RW), m)
    P = [road] + _shoulders(state, [(4, lambda i, j, s=s: (RL * i / 4, 0.0, s * (RW / 2 + RSH * j))) for s in (-1, 1)])
    return P + _verge(state, [(1.5, RW / 2 + .4), (5.5, -RW / 2 - .5), (3.2, RW / 2 + .6), (6.8, RW / 2 + .3), (2.4, -.2)], 71)

def _road_curve(state, R=10.0):
    m = mat("Road", "road_" + state); ru = state == "ruined"; A = math.pi / 2
    def at(th, s_): return (R * math.sin(th) - s_ * math.sin(th), R - R * math.cos(th) + s_ * math.cos(th))
    def pos(i, j):
        th = A * i / 16; s_ = -RW / 2 + RW * j / 8; x, z = at(th, s_)
        return (x, .02 + (_dip(R * th, s_) if ru else 0), z)
    road = _grid("Road", 16, 8, pos, lambda i, j, p_: (j / 8, R * A * (i / 16) / RW), m)
    sh = []
    for s0, s1 in ((RW / 2, RW / 2 + RSH), (-RW / 2 - RSH, -RW / 2)):
        def f(i, j, s0=s0, s1=s1):
            th = A * i / 12; x, z = at(th, s0 + (s1 - s0) * j); return (x, 0.0, z)
        sh.append((12, f))
    return [road] + _shoulders(state, sh) + _verge(state, [(3.0, 5.0), (8.6, 2.4), (6.0, -1.2), (1.0, -4.5)], 72)

def _road_t(state):
    """A T-junction: the main road along X (8 m), a side road leaving its +Z side in the middle, with a stop line."""
    m = mat("Road", "road_" + state); ru = state == "ruined"; xc = RL / 2; BL = 4.4
    road = _grid("Road", 16, 8, lambda i, j: (RL * i / 16, .02 + (_dip(RL * i / 16, -RW / 2 + RW * j / 8) if ru else 0), -RW / 2 + RW * j / 8), lambda i, j, p_: ((p_[2] + RW / 2) / RW, p_[0] / RW), m)
    side = _grid("Side road", 8, 6, lambda i, j: (xc - RW / 2 + RW * i / 8, .021 + (_dip(BL * j / 6, RW * i / 8 - RW / 2) if ru else 0), RW / 2 - .02 + BL * j / 6), lambda i, j, p_: ((p_[0] - xc + RW / 2) / RW, (p_[2] - RW / 2) / RW), m)
    patch = _quad("Junction", xc - RW / 2, xc + RW / 2, RW / 2 - .6, RW / 2 + .02, .023, mat("Asphalt", "ground_asphalt"), 7.2)
    line = _quad("Stop line", xc + .2, xc + RW / 2 - .3, RW / 2 + .35, RW / 2 + .75, .025, Mat("Paint", "#e6e4da" if state == "clean" else ("#b4b0a4" if state == "cracked" else "#7c7a74"), None, "matte"))
    sh = [(2, lambda i, j: (RL * i / 2, 0.0, -(RW / 2 + RSH * j))),
          (2, lambda i, j: ((xc - RW / 2) * i / 2, 0.0, RW / 2 + RSH * j)), (2, lambda i, j: (xc + RW / 2 + (RL - xc - RW / 2) * i / 2, 0.0, RW / 2 + RSH * j)),
          (3, lambda i, j: (xc - RW / 2 - RSH * j, 0.0, RW / 2 + RSH + (BL - RSH) * i / 3)), (3, lambda i, j: (xc + RW / 2 + RSH * j, 0.0, RW / 2 + RSH + (BL - RSH) * i / 3))]
    return [road, side, patch, line] + _shoulders(state, sh) + _verge(state, [(1.2, RW / 2 + .5), (6.9, -RW / 2 - .5), (xc + RW / 2 + .5, RW / 2 + 2.5), (2.6, -RW / 2 - .4)], 73)

for _state in ("clean", "cracked", "ruined"):
    _d = {"clean": "fresh paint, smooth", "cracked": "worn: cracks, patches, faded paint, a few weeds at the edge", "ruined": "ruined: potholes (dipped in the mesh), heavy cracks, paint almost gone, weeds"}[_state]
    asset("roads", "road_straight_" + _state, 380, ("box", RL, .1, RW + 2 * RSH), "Straight road, 8 m long, 7.2 m wide (two lanes) with 1 m gravel shoulders; %s. Chain along +X." % _d, "none")(lambda st=_state: _road_straight(st))
    asset("roads", "road_curve90_" + _state, 380, ("none",), "A 90 degree bend, 10 m radius at the centre line, starting heading +X at the origin and ending heading +Z at (10, 0, 10); %s." % _d, "none")(lambda st=_state: _road_curve(st))
    asset("roads", "road_tjunction_" + _state, 460, ("none",), "A T-junction: 8 m of main road along X, a side road leaving the +Z side in the middle (stop line on it); %s." % _d, "none")(lambda st=_state: _road_t(st))

def _curb(state):
    conc = mat("Concrete", "ground_concrete")
    if state == "intact":
        return [_bm(box("Curb", 2.0, .18, .22, conc, .01, .5)).at((1.0, .09, 0)), _bm(box("Gutter", 2.0, .02, .32, conc, 0, .5)).at((1.0, .01, .27))]
    P = [_bm(box("Curb", .85, .18, .22, conc, .01, .5)).at((.425, .09, 0)), _bm(box("Curb", .6, .16, .22, conc, .01, .5)).at((0, 0, 0), (0, 4, -3)).at((1.70, .08, .01)),
         _bm(box("Chunk", .35, .14, .2, conc, .01, .5)).at((0, 0, 0), (12, 35, 70)).at((1.1, .1, .35)), _bm(box("Gutter", 2.0, .02, .32, conc, 0, .5)).at((1.0, .01, .27))]
    return P + _rubble("Rubble", mat("Break", "raw_stone"), 3, (.5, .2), 75, (.04, .09))
asset("roads", "curb_intact", 60, ("box", 2.0, .18, .22), "A 2 m concrete curb with its gutter strip, for town streets. Chain along +X.", "length")(lambda: _curb("intact"))
asset("roads", "curb_broken", 220, ("box", 2.0, .18, .22), "A broken 2 m curb: a missing section, a chunk knocked loose, rubble.", "length")(lambda: _curb("broken"))

# ------------------------------------------------------------------ signs, mailboxes, utility poles
def _post(name, h, m, w=.06):
    if w <= .07:                                                      # detail pass: a round galvanised tube with a cap
        return lathe(name, [(0, 0), (w / 2, 0), (w / 2, h), (w * .3, h + .012), (0, h + .015)], 4, m, 'y', .3, False)
    return _bm(box(name, w, h, w, m, .008, .3), .3, True).at((0, h / 2, 0))

def _octagon(R):
    return [(R * math.cos(math.radians(22.5 + 45 * k)), R * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]

def _plate(name, pts, w, h, face, back):
    f = _img_planar(extrude(name, pts, .003, face, 0, .3), w, h).at((0, 0, .002))
    b = extrude(name + " back", pts, .003, back, 0, .3).at((0, 0, -.0015))
    bolts = [B(name + " bolt", .018, .018, .008, back, (0, y, .0055), bev=0) for y in (-.18, .18)]   # detail pass
    return [f, b] + bolts

def _stop_sign(state):
    steel = mat("Post", "steel" if state == "clean" else "steel_rusty"); face = mat("Sign", "stop_clean" if state == "clean" else "stop_rusty"); back = Mat("Sign back", "#8a8c90", None, "metal")
    plate = _all(_plate("Stop", _octagon(.40), .74, .74, face, back), pos=(0, 0, .04))
    if state != "knocked":
        P = [_post("Post", 2.4, steel)] + _all(plate, pos=(0, 2.05, 0))
        return P if state == "clean" else _all(P, r=(5, 0, 7))
    lower = [_post("Post", .55, steel)]
    upper = [_post("Post bent", 1.85, steel)] + _all(plate, pos=(0, 1.5, 0))
    return lower + _all(_all(upper, r=(0, 0, 72)), pos=(0, .55, 0))

def _road_sign(state):
    steel = mat("Post", "steel" if state == "clean" else "steel_rusty"); face = mat("Sign", "sign_green_clean" if state == "clean" else "sign_green_rusty"); back = Mat("Sign back", "#8a8c90", None, "metal")
    rect = [(-.6, -.4), (.6, -.4), (.6, .4), (-.6, .4)]
    plate = _all(_plate("Sign", rect, 1.2, .8, face, back), pos=(0, 0, .04))
    if state == "fallen":
        stump = _post("Post stump", .45, steel).at((-.4, 0, 0))
        rest = [_post("Post", 2.4, steel).at((.4, 0, 0))] + _all(plate, pos=(0, 2.0, 0)) + [_post("Post broken", 1.9, steel).at((-.4, .5, 0))]
        return [stump] + _all(_rot_about(rest, (.4, 0, 0), (0, 0, 64)), pos=(0, 0, 0))
    P = [_post("Post", 2.4, steel).at((-.4, 0, 0)), _post("Post", 2.4, steel).at((.4, 0, 0))] + _all(plate, pos=(0, 2.0, 0))
    return P if state == "clean" else _all(P, r=(-4, 0, 3))

def _mailbox(state):
    wood = mat("Post", "wood_rotten")
    body_m = mat("Mailbox", {"black": "paint_black", "blue": "paint_blue_faded", "knocked": "paint_red_rusty"}[state])
    flag_m = Mat("Flag", "#b8262a", None, "matte")
    prof = [(-.09, 0), (.09, 0), (.09, .10)] + [(.09 * math.cos(math.radians(a)), .10 + .09 * math.sin(math.radians(a))) for a in range(30, 151, 30)] + [(-.09, .10)]
    body = _bm(extrude("Mailbox", prof, .46, body_m, .006, .3), .3)
    door = _bm(extrude("Door", prof, .012, body_m, .003, .3), .3)
    flag = _bm(box("Flag", .015, .2, .05, flag_m, 0, .2))
    box_parts = [body.at((0, 0, .05)), door.at((0, 0, .285))]
    box_parts.append(flag.at((0, 0, 0), (0, 0, 0 if state == "black" else 90)).at((.1, .16 if state == "black" else .07, .12)))
    if state == "knocked":
        door.at((0, 0, -.285)); _rot_about([door], (0, 0, .006), (100, 0, 0)); door.at((0, 0, .285))
        stump = _post("Post stump", .32, wood, .09)
        rest = [_post("Post", .75, wood, .09)] + _all(box_parts, pos=(0, .75, 0))
        return [stump] + _all(_all(rest, r=(0, 0, 86)), pos=(-.15, .05, 0))
    P = [_post("Post", 1.05, wood, .09)] + _all(box_parts, pos=(0, 1.05, 0))
    return P if state == "black" else _all(P, r=(3, 0, -4))

asset("outdoor/signs", "stop_sign_clean", 120, ("box", .1, 2.4, .1), "A stop sign on a galvanised post, 2.4 m: clean.")(lambda: _stop_sign("clean"))
asset("outdoor/signs", "stop_sign_rusty", 120, ("box", .1, 2.4, .1), "A stop sign gone rusty and faded, bullet holes in it, leaning.")(lambda: _stop_sign("rusty"))
asset("outdoor/signs", "stop_sign_knocked", 140, ("box", .3, 1.0, 1.0), "A stop sign hit by something: the post bent over, the sign near the ground.")(lambda: _stop_sign("knocked"))
asset("outdoor/signs", "road_sign_blank_clean", 140, ("box", 1.2, 2.4, .1), "A blank green road sign (1.2 x 0.8 m) on two posts: put your own name on the 'Sign' texture.")(lambda: _road_sign("clean"))
asset("outdoor/signs", "road_sign_blank_rusty", 140, ("box", 1.2, 2.4, .1), "A blank road sign gone rusty, faded and shot up, leaning.")(lambda: _road_sign("rusty"))
asset("outdoor/signs", "road_sign_blank_fallen", 180, ("box", 2.5, .8, .3), "A road sign that came down: one post snapped, the sign on the ground.")(lambda: _road_sign("fallen"))
asset("outdoor/signs", "mailbox_black", 180, ("box", .2, 1.3, .5), "A rural mailbox on a wooden post: black, flag up.")(lambda: _mailbox("black"))
asset("outdoor/signs", "mailbox_blue_faded", 180, ("box", .2, 1.3, .5), "A rural mailbox: faded blue, rust coming through, flag down, leaning.")(lambda: _mailbox("blue"))
asset("outdoor/signs", "mailbox_knocked", 200, ("box", 1.3, .3, .5), "A mailbox knocked over: post snapped, the rusty red box on the ground, door hanging open.")(lambda: _mailbox("knocked"))

POLE_GAP = 12.0
def _pole_top(wood, metal, glass, transformer=True, H=9.0):
    P = [lathe("Pole", [(0, 0), (.16, 0), (.15, 1.5), (.13, H), (0, H)], 8, wood, 'y', .5, False)]
    P[0].UV = P[0].UV[:, ::-1].copy()
    P.append(_bm(box("Crossarm", .12, .1, 2.4, wood, 0, .5)).at((0, H - .6, 0)))
    for z in (-1.0, 0.0, 1.0):
        P.append(lathe("Insulator", [(0, 0), (.04, 0), (.05, .04), (.03, .1), (0, .12)], 6, glass, 'y').at((.0, H - .55, z) if z else (0, H + .0, 0)))
    if transformer:
        P.append(lathe("Transformer", [(0, 0), (.22, 0), (.22, .55), (.18, .6), (0, .6)], 8, metal, 'y').at((.32, H - 2.4, 0)))
        P.append(_bm(box("Bracket", .3, .06, .06, metal, 0, .3)).at((.16, H - 2.1, 0)))
    return P

def _utility_pole(state):
    wood = mat("Pole", "wood_rotten"); metal = Mat("Hardware", "#6a6c70", None, "metal"); glass = Mat("Insulator", "#5f8f78", None, "glossy"); wire_m = Mat("Wire", "#1c1c1e", None, "metal")
    H = 9.0; tips = [(0, H - .45, -1.0), (0, H + .12, 0), (0, H - .45, 1.0)]
    if state == "intact":
        P = _pole_top(wood, metal, glass)
        for k, t in enumerate(tips): P += mk.wire("Wire %d" % (k + 1), t, (POLE_GAP, t[1], t[2]), .9, wire_m, .012, 12)
        return P
    if state == "leaning":
        P = _pole_top(wood, metal, glass, False)
        R = rot(0, 0, -12)
        _all(P, r=(0, 0, -12))
        P[1].at((0, 0, 0))
        for k, t in enumerate(tips):
            tt = R @ np.array(t)
            P += mk.wire("Wire %d" % (k + 1), tt, (POLE_GAP, t[1], t[2]), 2.6 + k * .4, wire_m, .012, 12)
        return P
    stump = lathe("Pole stump", [(0, 0), (.16, 0), (.15, 2.4), (0, 2.4)], 6, wood, 'y', .5, False)
    top = stump.V[:, 1] > 2.39; stump.V[top, 1] += np.random.default_rng(3).uniform(-.25, .3, top.sum())
    stump.UV = stump.UV[:, ::-1].copy()
    fallen = _pole_top(wood, metal, glass, False)
    for q in fallen: q.at((0, -2.4, 0)); q.at((0, 0, 0), (0, 0, -88)); q.at((2.6, .3, .4))
    fallen = [q for q in fallen]
    P = [stump] + fallen
    for k, z in enumerate((-1.0, 0.0, 1.0)):
        P += mk.wire("Wire %d" % (k + 1), (8.6, .3 + .1 * k, .4 + z), (POLE_GAP, .05, z * 1.4), .0, wire_m, .012, 6)
    return P

asset("outdoor/signs", "utility_pole_intact", 500, ("cylinder", .16, 9.0), "A 9 m wooden utility pole: crossarm, three insulators, a transformer, three wires sagging to the next pole 12 m along +X. Chain poles every 12 m.", "none")(lambda: _utility_pole("intact"))
asset("outdoor/signs", "utility_pole_leaning", 460, ("cylinder", .16, 9.0), "A utility pole leaning hard, its wires drooping low to the next pole.", "none")(lambda: _utility_pole("leaning"))
asset("outdoor/signs", "utility_pole_snapped", 360, ("cylinder", .16, 2.6), "A utility pole snapped at 2.4 m, the top lying in the road, the wires down on the ground.", "none")(lambda: _utility_pole("snapped"))

# ------------------------------------------------------------------ barriers: guardrail, cones, sawhorses
def _guardrail(state):
    steel = mat("Steel", "steel" if state == "intact" else "steel_rusty"); L = 4.0
    def bend(x, y, dent=0.0):
        return .035 * math.sin((y / .31 + .5) * 2 * math.pi) - dent * math.exp(-((x - .4) / .55) ** 2)
    P = []
    for k, x in enumerate((0.0, 2.0)):
        post = _bm(box("Post", .1, .75, .08, steel, .008, .4)).at((x, .375, 0)); blk = _bm(box("Block", .08, .14, .12, steel, 0, .4)).at((x, .56, .09))
        blk = merge("Block", [blk] + [B("Rail bolt", .022, .022, .012, steel, (x, .58 + dy, .185), bev=0) for dy in (-.04, .04)], steel)
        if state == "dented" and k == 1: _rot_about([post, blk], (x, 0, 0), (-18, 0, 0))
        if state == "broken" and k == 1: _rot_about([post, blk], (x, 0, 0), (-68, 0, 0))
        P += [post, blk]
    if state != "broken":
        P.append(card("Rail", L, .31, steel, 8, 3, thick=.004, bend=lambda x, y: bend(x, y, .28 if state == "dented" else 0), uv_rect=(0, 0, 6, 1)).at((L / 2, .58, .17)))
    else:
        P.append(card("Rail", 2.3, .31, steel, 5, 3, thick=.004, bend=lambda x, y: bend(x, y), uv_rect=(0, 0, 3.4, 1)).at((1.15, .58, .17)))
        torn = card("Rail torn", 1.7, .31, steel, 4, 3, thick=.004, bend=lambda x, y: bend(x, y) + .06 * (x / .85) ** 2, uv_rect=(0, 0, 2.6, 1)).at((.85, 0, 0))
        _all([torn], r=(0, 28, -30)); torn.at((2.3, .58, .17))
        P.append(torn)
    return P

def _cone(state):
    m = mat("Cone", "cone_new" if state == "new" else "cone_faded"); rub = Mat("Base", "#1e1e20", None, "matte")
    body = lathe("Cone", [(0, .03), (.15, .03), (.135, .08), (.04, .70), (.03, .72), (0, .72)], 10, m, 'y', 1.0, True)
    body.UV[:, 1] = np.clip((.72 - body.V[:, 1]) / .69, 0, .999)
    P = [_bm(box("Base", .36, .03, .36, rub, .004, .3)).at((0, .015, 0)), body]
    if state == "new": return P
    if state == "faded": return _all(P, r=(4, 0, -3))
    body.V = body.V * np.array((1.0, .78, .82))                                    # crushed under a wheel: the cone lies on its side, torn off its base
    _all([body], r=(90, 0, 0)); _all([body], r=(0, 30, 0)); body.at((.25, .12, .1))
    P[0].at((0, 0, 0), (0, 15, 3))
    return P

def _sawhorse(state):
    st = mat("Board", "stripes_new" if state == "new" else "stripes_faded"); legm = mat("Legs", "steel" if state == "new" else "steel_rusty")
    def frame(x):
        return [_bm(box("Leg", .04, .95, .04, legm, 0, .3), .3, True).at((0, 0, 0), (s * 14, 0, 0)).at((x, .46, s * .11)) for s in (-1, 1)]
    top = _bm(box("Top board", 1.3, .2, .025, st, .003, .45)).at((0, .85, .03)); low = _bm(box("Low board", 1.3, .15, .025, st, .003, .45)).at((0, .45, .03))
    if state == "new": return frame(-.5) + frame(.5) + [top, low]
    a = _bm(box("Top board", .7, .2, .025, st, .003, .45)).at((-.3, .85, .03)); b = _bm(box("Top board half", .6, .2, .025, st, .003, .45))
    b.at((.3, 0, 0)); _all([b], r=(0, 0, -38)); b.at((.05, .85, .03))
    right = _all(frame(0), r=(0, 0, 80)); _all(right, pos=(.95, .04, .1))
    low2 = low.at((0, -.44, 0)); _all([low2], r=(0, 25, 0)); low2.at((.1, .015, .45))
    _all([low2], r=(0, 0, 0))
    return frame(-.5) + right + [a, b, low2]

asset("outdoor/barriers", "guardrail_intact", 220, ("box", 4.0, .75, .3), "A 4 m section of galvanised W-beam guardrail on two posts (2 m apart). Chain along +X.", "length")(lambda: _guardrail("intact"))
asset("outdoor/barriers", "guardrail_dented", 220, ("box", 4.0, .75, .4), "Guardrail hit by a car: the rail caved in, a post pushed back, rusting.", "length")(lambda: _guardrail("dented"))
asset("outdoor/barriers", "guardrail_broken", 240, ("box", 4.0, .75, 1.0), "Guardrail torn open: the rail ripped, the loose end bent out to the ground, a post flattened.", "length")(lambda: _guardrail("broken"))
asset("outdoor/barriers", "traffic_cone_new", 140, ("cylinder", .16, .72), "A 0.72 m traffic cone: bright orange, two white bands.")(lambda: _cone("new"))
asset("outdoor/barriers", "traffic_cone_faded", 140, ("cylinder", .16, .72), "A traffic cone left out for years: faded, grimy, leaning.")(lambda: _cone("faded"))
asset("outdoor/barriers", "traffic_cone_crushed", 140, ("box", .72, .3, .4), "A traffic cone run over: squashed and lying on its side.")(lambda: _cone("crushed"))
asset("outdoor/barriers", "sawhorse_barricade_new", 160, ("box", 1.3, .95, .4), "A road barricade, 1.3 m: two striped boards on steel A-frame legs.")(lambda: _sawhorse("new"))
asset("outdoor/barriers", "sawhorse_barricade_broken", 200, ("box", 1.5, .95, .6), "A barricade knocked apart: the top board snapped, one leg frame down, the low board on the ground; faded and rusty.")(lambda: _sawhorse("broken"))

# ------------------------------------------------------------------ wrecks: car shells and tyres
def _tyre(name, m, r=.32, w=.2, squash=1.0, segs=12, simple=False):
    prof = [(.2, -w * .4), (.25, -w * .5), (r - .01, -w * .45), (r, 0), (r - .01, w * .45), (.25, w * .5), (.2, w * .4), (.2, -w * .4)]
    if simple: prof = [(.2, -w * .45), (r, -w * .4), (r, w * .4), (.2, w * .45), (.2, -w * .45)]
    t = lathe(name, prof, segs, m, 'y', .3, False, False).fix_winding()
    t.V[:, 0] *= squash
    return t

def _car(variant):
    body_m = mat("Body", {"burnt": "burnt", "red": "car_red", "blue": "car_blue"}[variant])
    glass = Mat("Windows", "#0c0c0c" if variant == "burnt" else "#2a3036", None, "matte" if variant == "burnt" else "glossy")
    metal = Mat("Metal", "#3e3a38" if variant == "burnt" else "#7a7470", None, "metal"); tread = mat("Tyre", "tread")
    side = [(-2.15, .30), (2.15, .30), (2.2, .55), (2.05, .82), (1.05, .92), (.62, 1.38), (-.95, 1.40), (-1.40, .95), (-2.15, .88)]
    win = [(-.92, .98), (-1.30, .96), (-.92, 1.36), (.56, 1.34), (.95, .98)]
    sink = -.12 if variant == "burnt" else -.05
    P = [extrude("Body", side, 1.72, body_m, .06, .6).at((0, sink, 0)), extrude("Windows", win, 1.74, glass, 0, .6).at((0, sink, 0))]
    for x in (-1.35, 1.35):
        for z in (-.80, .80):
            if variant == "burnt":
                P.append(lathe("Rim", [(0, -.08), (.19, -.08), (.2, .08), (0, .08)], 8, metal, 'z').at((x, .2, z)))
            else:
                t = _tyre("Tyre", tread, .33, .21, 1.0, 8, True).at((0, 0, 0), (90, 0, 0)).at((x, .30, z))
                t.V[:, 1] = np.maximum(t.V[:, 1], .02 + (t.V[:, 1] - .02) * .0) if False else np.where(t.V[:, 1] < .08, .02 + (t.V[:, 1] + .03) * .3, t.V[:, 1])   # flat: the bottom squashed onto the ground
                P.append(t)
    if variant == "burnt":
        P.append(_bm(box("Hood", 1.05, .03, 1.6, body_m, 0, .6)).at((0, 0, 0), (0, 0, 14)).at((1.55, .93 + sink, 0)))
        P.append(_bm(box("Bumper", .12, .14, 1.7, metal, 0, .6)).at((0, 0, 0), (0, 20, 80)).at((2.6, .08, .6)))
    else:
        for x in (-2.18, 2.2): P.append(_bm(box("Bumper", .1, .14, 1.76, metal, .01, .6)).at((x, .36 + sink, 0)))
        for z in (-.6, .6): P.append(_bm(box("Light", .04, .08, .22, Mat("Lamp", "#c8c4a0", None, "glossy"), 0, .3)).at((2.2, .62 + sink, z)))
    return P

asset("outdoor/wrecks", "car_shell_burnt", 460, ("box", 4.4, 1.4, 1.8), "A burnt-out car shell, 4.3 m: charred black and rust, no glass, bare rims, the hood popped, a bumper on the ground.")(lambda: _car("burnt"))
asset("outdoor/wrecks", "car_shell_rusted_red", 560, ("box", 4.4, 1.4, 1.8), "An abandoned car: faded red paint giving way to rust, grimy windows, flat tyres.")(lambda: _car("red"))
asset("outdoor/wrecks", "car_shell_rusted_blue", 560, ("box", 4.4, 1.4, 1.8), "An abandoned car: faded blue, heavily rusted, grimy windows, flat tyres.")(lambda: _car("blue"))
asset("outdoor/wrecks", "tyre_single", 180, ("cylinder", .33, .2), "A loose tyre leaning on its side.")(lambda: _all([_tyre("Tyre", mat("Tyre", "tread"))], r=(78, 0, 0)))
asset("outdoor/wrecks", "tyre_stack", 520, ("cylinder", .33, .62), "Three old tyres stacked, a little out of line.")(lambda: [_tyre("Tyre %d" % (k + 1), mat("Tyre", "tread")).at((.03 * k, .1 + .205 * k, -.02 * k)) for k in range(3)])
asset("outdoor/wrecks", "tyre_flat", 180, ("cylinder", .36, .15), "A flat, squashed tyre lying on the ground.")(lambda: [_tyre("Tyre", mat("Tyre", "tread"), .34, .14, 1.18)])

# ------------------------------------------------------------------ gates for the three fences (each replaces one segment: hinge post at x = 0, the run's next post at the far end)
def _gate(kind, state):
    wire_m = Mat("Wire", "#4a4a50", None, "metal"); barb = Mat("Barbs", "#6c6c72", None, "metal"); hinge_m = Mat("Hinge", "#3c3a38", None, "metal")
    if kind == "wood":
        wood = mat("Wood", "wood_rotten"); L = 2.0; post = _wood_post(wood)
        leaf = [_bm(box("Rail", 1.86, .09, .035, wood, .006, .5)).at((1.0, y, .09)) for y in (.30, .98)]
        ang = math.degrees(math.atan2(.68, 1.8))
        leaf.append(_bm(box("Brace", 1.9, .08, .03, wood, .006, .5)).at((0, 0, 0), (0, 0, ang)).at((1.0, .64, .11)))
        for k in range(6): leaf.append(_bm(box("Picket %d" % (k + 1), .085, 1.05, .025, wood, 0, .5), .5, True).at((.18 + k * .32, .62, .125)))
        leaf += mk.wire("Barbed wire", (.08, 1.16, .11), (1.94, 1.14, .11), .02, wire_m, .008, 8, 8, barb, 91)
        top = 1.0
    elif kind == "rust":
        rust = mat("Rust", "rust"); L = 2.0; post = [_rust_post(rust)]
        frame = [(.08, .1, .05), (1.94, .1, .05), (1.94, 1.38, .05), (.08, 1.38, .05), (.08, .1, .05)]
        leaf = [sweep("Frame", frame, .022, rust, 5, .4, False, False)]
        leaf.append(card("Sheet", 1.8, 1.22, rust, 14, 2, thick=.005, bend=lambda x, y: .03 * math.sin(x * 2 * math.pi / .2)).at((1.0, .74, .07)))
        for y in (.25, 1.2): leaf.append(_loop("Tie", (.08, y, .05), .04, wire_m, .004, 8))
        top = 1.3
    else:
        steel = mat("Steel", "steel"); L = 2.5; post = _steel_post(steel)
        leaf = [_bm(box("Frame top", 2.36, .06, .06, steel, 0, .4)).at((1.25, 2.72, 0)), _bm(box("Frame bottom", 2.36, .06, .06, steel, 0, .4)).at((1.25, .14, 0)),
                _bm(box("Frame side", .06, 2.6, .06, steel, 0, .4), .4, True).at((.10, 1.43, 0)), _bm(box("Frame side", .06, 2.6, .06, steel, 0, .4), .4, True).at((2.40, 1.43, 0))]
        for k in range(11): leaf.append(_bm(box("Bar %d" % (k + 1), .022, 2.55, .022, steel, 0, .3), .3, True).at((.30 + k * .19, 1.43, 0)))
        for k, z in enumerate((-.1, .1)): leaf += mk.wire("Barbed wire %d" % (k + 1), (.1, 2.86 + .08 * k, z), (2.4, 2.86 + .08 * k, z), .02, wire_m, .009, 9, 10, barb, 92 + k)
        if state == "closed":
            for k in range(4): leaf.append(_loop("Chain", (2.43, 1.3 - k * .06, 0), .03, Mat("Chain", "#5a5a5e", None, "metal"), .006, 6))
            leaf.append(_bm(box("Padlock", .06, .07, .03, Mat("Padlock", "#8a7a40", None, "metal"), .005, .2)).at((2.45, 1.02, .05)))
        top = 2.6
    hinges = [_bm(box("Hinge", .1, .05, .05, hinge_m, 0, .2)).at((.05, y, .06)) for y in (.3, top)]
    hinges += [lathe("Hinge pin", [(0, -.04), (.012, -.04), (.012, .04), (0, .04)], 4, hinge_m, 'y').at((.0, y, .06)) for y in (.3, top)]   # detail pass
    latch = [_bm(box("Latch", .12, .04, .03, hinge_m, 0, .2)).at((L - .1, top * .55 + .1, .1)), lathe("Latch knob", [(0, 0), (.018, 0), (.018, .03), (0, .04)], 4, hinge_m, 'z').at((L - .16, top * .55 + .1, .115))]
    leaf += latch
    if state == "open":
        _rot_about(leaf, (0, 0, 0), (0, -75, 0))
    elif state == "broken":                                               # torn off its top hinge: hanging by the bottom one, the far end down in the dirt
        _rot_about(leaf, (.05, .3, 0), (0, -28, 0)); _rot_about(leaf, (.05, .3, 0), (0, 0, -11))
        lo = min(q.V[:, 1].min() for q in leaf)
        if lo < 0: _all(leaf, pos=(0, -lo, 0))
        hinges = hinges[:1]
    return post + hinges + leaf

for _kind, _L, _desc in (("wood", 2.0, "rotting wood gate, barbed wire along the top"), ("rust", 2.0, "pipe-framed gate of rusted sheet metal, wired together"), ("steel", 2.5, "tall steel gate with bars and barbed wire")):
    for _gs in ("closed", "open", "broken"):
        asset("fences", "fence_%s_gate_%s" % (_kind, _gs), {"wood": 460, "rust": 640, "steel": 1000}[_kind], ("box", _L, 1.3 if _kind != "steel" else 3.0, .2),
              "A %s, %.1f m: use it in place of a fence_%s_segment (hinge post at x = 0). %s" % (_desc, _L, _kind, {"closed": "Shut" + (", chained and padlocked." if _kind == "steel" else "."), "open": "Swung open 75 degrees.", "broken": "Torn off its top hinge, hanging, the far end down in the dirt."}[_gs]), "length")(lambda k=_kind, st=_gs: _gate(k, st))

# ================================================================== building kit: walls, doors, windows, floors, ceilings, stairs, railings, trim
# Walls are 2.0 m wide, 2.8 m high, 0.15 m thick. Pivot: the bottom of the wall's left end, on the floor; the wall runs along +X,
# its inside face looks toward +Z and its outside face toward -Z. Openings: a doorway 1.0 x 2.2 m and a window 1.0 x 1.2 m (sill at 0.9 m),
# both 0.5 m in from the left end, so the doors and windows below drop straight into them at x = 0.5.
WALL_W, WALL_H, WALL_T, CELL = 2.0, 2.8, .15, .2
WALL_FIN = {   # interior finish, its outside
    "cream":  (lambda w: mk.tex_wall_paint((222, 210, 178), w, seed=71), lambda w: mk.tex_siding((226, 224, 214), w, seed=72), "white siding"),
    "green":  (lambda w: mk.tex_wallpaper((112, 138, 104), (204, 172, 150), w, seed=73), lambda w: mk.tex_brick(w, seed=74), "red brick"),
    "blue":   (lambda w: mk.tex_wall_paint((118, 142, 170), w, seed=75), lambda w: mk.tex_siding((132, 140, 146), w, seed=76), "grey siding")}
for _f, (_in, _out, _) in WALL_FIN.items():
    for _w in ("clean", "peeling"):
        TEXTURES["wall_%s_%s" % (_f, _w)] = (lambda fn=_in, w=_w: fn(w)); TEXTURES["wallout_%s_%s" % (_f, _w)] = (lambda fn=_out, w=_w: fn(w))
TEXTURES.update({"lath": lambda: mk.tex_lath(), "plaster_edge": lambda: mk.tex_wall_paint((200, 194, 182), "clean", seed=77),
    "door_white": lambda: mk.tex_door("white", seed=78), "door_dark": lambda: mk.tex_door("dark", seed=79), "door_green": lambda: mk.tex_door("green", "worn", seed=80),
    "door_white_worn": lambda: mk.tex_door("white", "worn", seed=81), "door_dark_worn": lambda: mk.tex_door("dark", "worn", seed=82),
    "glass_clean": lambda: mk.tex_glass("clean"), "glass_dirty": lambda: mk.tex_glass("dirty"), "glass_cracked": lambda: mk.tex_glass("cracked"),
    "trim_white": lambda: mk.tex_wall_paint((232, 228, 218), "clean", seed=83), "trim_dark": lambda: mk.tex_furn_wood("dark", seed=84), "trim_green": lambda: mk.tex_wall_paint((84, 110, 88), "clean", seed=85),
    "planks_light": lambda: mk.tex_planks("light"), "planks_light_worn": lambda: mk.tex_planks("light", "worn"), "planks_dark": lambda: mk.tex_planks("dark", seed=86), "planks_dark_worn": lambda: mk.tex_planks("dark", "worn", seed=86),
    "lino": lambda: mk.tex_lino(), "lino_worn": lambda: mk.tex_lino("worn"), "carpet": lambda: mk.tex_carpet((122, 42, 40)), "carpet_worn": lambda: mk.tex_carpet((122, 42, 40), "worn"),
    "ceiling": lambda: mk.tex_ceiling(), "ceiling_stained": lambda: mk.tex_ceiling("stained"), "joist": lambda: mk.tex_wood(seed=87)})

def _quad3(name, p0, p1, p2, p3, mat_, uv):
    return Part(name, [p0, p1, p2, p3], [(0, 1, 2), (0, 2, 3)], uv, mat_, False)

def _cells_wall(keep, nx, ny, cell, thick, m_in, m_out, m_edge, m_open, m_break, opening, uvs=1.0):
    """Build a wall from a grid of cells: faces in merged runs on both sides, and edge faces wherever a cell borders air.
    opening(i, j) says whether an empty cell is a doorway/window (clean edge) or a hole (broken edge)."""
    P = []; zi, zo = thick / 2, -thick / 2
    for j in range(ny):
        i = 0
        while i < nx:
            if not keep[i][j]: i += 1; continue
            k = i
            while k < nx and keep[k][j]: k += 1
            x0, x1, y0, y1 = i * cell, k * cell, j * cell, (j + 1) * cell
            P.append(_quad3("Inside", (x0, y0, zi), (x1, y0, zi), (x1, y1, zi), (x0, y1, zi), m_in, [(x0 / uvs, 1 - y0 / uvs), (x1 / uvs, 1 - y0 / uvs), (x1 / uvs, 1 - y1 / uvs), (x0 / uvs, 1 - y1 / uvs)]))
            P.append(_quad3("Outside", (x1, y0, zo), (x0, y0, zo), (x0, y1, zo), (x1, y1, zo), m_out, [(x1 / uvs, 1 - y0 / uvs), (x0 / uvs, 1 - y0 / uvs), (x0 / uvs, 1 - y1 / uvs), (x1 / uvs, 1 - y1 / uvs)]))
            i = k
    edges = {}                                                         # (dir, line, mat) -> list of spans, merged below
    for i in range(nx):
        for j in range(ny):
            if not keep[i][j]: continue
            for d, (di, dj) in enumerate(((-1, 0), (1, 0), (0, -1), (0, 1))):
                a, b = i + di, j + dj
                if 0 <= a < nx and 0 <= b < ny and keep[a][b]: continue
                if not (0 <= a < nx and 0 <= b < ny): m = m_edge
                else: m = m_open if opening(a, b) else m_break
                line = (i + (1 if di > 0 else 0)) if di else (j + (1 if dj > 0 else 0))
                span = j if di else i
                edges.setdefault((d, line, m.name), (m, []))[1].append(span)
    for (d, line, _), (m, spans) in edges.items():
        spans.sort(); runs = []; st = spans[0]; pr = spans[0]
        for s_ in spans[1:]:
            if s_ == pr + 1: pr = s_; continue
            runs.append((st, pr + 1)); st = pr = s_
        runs.append((st, pr + 1))
        for a, b in runs:
            if d < 2:
                x = line * cell; y0, y1 = a * cell, b * cell
                pts = [(x, y0, zo), (x, y0, zi), (x, y1, zi), (x, y1, zo)] if d == 0 else [(x, y0, zi), (x, y0, zo), (x, y1, zo), (x, y1, zi)]
                uv = [(0, y0 / uvs), (thick / uvs, y0 / uvs), (thick / uvs, y1 / uvs), (0, y1 / uvs)]
            else:
                y = line * cell; x0, x1 = a * cell, b * cell
                pts = [(x0, y, zi), (x1, y, zi), (x1, y, zo), (x0, y, zo)] if d == 2 else [(x0, y, zo), (x1, y, zo), (x1, y, zi), (x0, y, zi)]
                uv = [(x0 / uvs, 0), (x1 / uvs, 0), (x1 / uvs, thick / uvs), (x0 / uvs, thick / uvs)]
            P.append(_quad3("Edge", *pts, m, uv))
    return P

WALL_OPEN = {"plain": [], "doorway": [(.5, 1.5, 0.0, 2.2)], "window": [(.5, 1.5, .9, 2.1)]}
def _wall(kind, fin, wear):
    nx, ny = int(WALL_W / CELL + .5), int(WALL_H / CELL + .5)
    inside = lambda i, j: any(x0 - 1e-6 <= (i + .5) * CELL <= x1 + 1e-6 and y0 - 1e-6 <= (j + .5) * CELL <= y1 + 1e-6 for x0, x1, y0, y1 in WALL_OPEN[kind])
    rng = np.random.default_rng(zlib.crc32(("%s|%s" % (kind, fin)).encode()) % 1000)
    holes = []
    if wear == "holed":
        for k in range(2 if kind == "plain" else 1):
            for _try in range(80):                                     # as big a hole as fits beside the opening
                r = max(.2, .5 - _try * .005)
                cx, cy = rng.uniform(.2 + r * .5, 1.8 - r * .5), rng.uniform(.4, 2.5)
                if not any(x0 - r < cx < x1 + r and y0 - r < cy < y1 + r for x0, x1, y0, y1 in WALL_OPEN[kind]): holes.append((cx, cy, r)); break
    def is_hole(i, j):
        x, y = (i + .5) * CELL, (j + .5) * CELL
        return any(math.hypot(x - cx, (y - cy) * .8) < r * (1 + .35 * math.sin(i * 2.1 + j * 1.7)) for cx, cy, r in holes)
    keep = [[not inside(i, j) and not is_hole(i, j) for j in range(ny)] for i in range(nx)]
    w = "clean" if wear == "clean" else "peeling"
    m_in = mat("Inside", "wall_%s_%s" % (fin, w)); m_out = mat("Outside", "wallout_%s_%s" % (fin, w))
    P = _cells_wall(keep, nx, ny, CELL, WALL_T, m_in, m_out, mat("Wall edge", "plaster_edge"), mat("Opening", "plaster_edge"), mat("Broken", "lath"), inside)
    if holes:                                                          # plaster and lath fallen out of the holes, on the inside floor
        P += _rubble("Plaster", mat("Plaster", "plaster_edge"), 5, (.7, .25), 77, (.05, .12))
        _all(P[-5:], pos=(1.0, 0, .45))
        for k in range(3):
            P.append(_bm(box("Lath %d" % (k + 1), rng.uniform(.3, .6), .012, .035, mat("Broken", "lath"), 0, .2)).at((0, 0, 0), (0, rng.uniform(0, 180), 0)).at((rng.uniform(.4, 1.6), .006, rng.uniform(.25, .7))))
    return P

for _kind in ("plain", "doorway", "window"):
    for _fin, (_a, _b, _outname) in WALL_FIN.items():
        for _wear in ("clean", "peeling", "holed"):
            asset("building/walls", "wall_%s_%s_%s" % (_kind, _fin, _wear), 500, ("box", WALL_W, WALL_H, WALL_T) if _kind == "plain" else ("custom",),
                  "%s wall, 2.0 x 2.8 m, 0.15 m thick: %s inside, %s outside; %s.%s" % ({"plain": "Plain", "doorway": "Doorway (1.0 x 2.2 m opening)", "window": "Window (1.0 x 1.2 m opening, sill at 0.9 m)"}[_kind],
                  {"cream": "cream paint", "green": "green flowered wallpaper", "blue": "faded blue paint"}[_fin], _outname,
                  {"clean": "clean", "peeling": "peeling: paint flaking to the plaster, water stains, grime at the floor", "holed": "peeling and broken through: holes showing the lath, plaster and lath on the floor"}[_wear],
                  " Fits doors at x = 0.5." if _kind == "doorway" else (" Fits windows at x = 0.5." if _kind == "window" else "")), "none", True)(lambda k=_kind, f=_fin, w=_wear: _wall(k, f, w))

# ------------------------------------------------------------------ doors: frame + leaf for the 1.0 x 2.2 m doorway; pivot = the opening's bottom-left, so place at the wall's x = 0.5
def _leaf_uv(part, x0, w, h):
    part.UV = np.stack([(part.V[:, 0] - x0) / w, 1 - part.V[:, 1] / h], 1); return part

def _door_frame(trim):
    return [_bm(box("Jamb", .06, 2.2, .17, trim, 0, .5), .5, True).at((.03, 1.1, 0)), _bm(box("Jamb", .06, 2.2, .17, trim, 0, .5), .5, True).at((.97, 1.1, 0)),
            _bm(box("Head", 1.0, .06, .17, trim, 0, .5)).at((.5, 2.17, 0))] + \
           [_bm(box("Casing", .08, 2.24, .02, trim, 0, .5), .5, True).at((x, 1.12, s * .095)) for x in (-.02, 1.02) for s in (-1, 1)] + \
           [_bm(box("Casing head", 1.2, .08, .02, trim, 0, .5)).at((.5, 2.24, s * .095)) for s in (-1, 1)]

def _door(col, state):
    trim = mat("Frame", "trim_" + ("white" if col == "white" else ("dark" if col == "dark" else "green")))
    leaf_m = mat("Door", "door_" + col + ("_worn" if state != "closed" and col != "green" else ""))
    brass = Mat("Brass", "#a8883e", None, "metal"); hinge_m = Mat("Hinge", "#3c3a38", None, "metal")
    P = _door_frame(trim)
    W, H, T = .9, 2.12, .045
    leaf = [_leaf_uv(_bm(box("Door", W, H, T, leaf_m, .004, .5)), .0, W, H).at((.05 + W / 2, H / 2 + .02, 0))]
    leaf[0].V; leaf[0].UV = np.stack([(leaf[0].V[:, 0] - .05) / W, 1 - (leaf[0].V[:, 1] - .02) / H], 1)
    for s in (-1, 1): leaf.append(lathe("Knob", [(0, 0), (.012, 0), (.012, .03), (.028, .045), (.02, .065), (0, .068)], 6, brass, 'z').at((0, 0, 0), (0, 0 if s > 0 else 180, 0)).at((.83, 1.0, s * T / 2)))
    hinges = [_bm(box("Hinge", .03, .1, .05, hinge_m, 0, .2)).at((.06, y, 0)) for y in (.3, 1.9)]
    if state == "ajar": _rot_about(leaf, (.05, 0, 0), (0, -38, 0))
    if state == "broken":                                             # kicked in: the lock side split away, the leaf hanging off its bottom hinge
        top = [(0, 1.18), (.25, 1.05), (.5, 1.2), (.72, 1.0), (.9, 1.12), (.9, H), (0, H)]
        bot = [(0, 0), (.9, 0), (.9, 1.12), (.72, 1.0), (.5, 1.2), (.25, 1.05), (0, 1.18)]
        lo = extrude("Door lower", bot, T, leaf_m, .003, .5); lo.at((.05, .02, 0))
        hi = extrude("Door upper", top, T, leaf_m, .003, .5); hi.at((.05, .02, 0))
        for q in (lo, hi): q.UV = np.stack([(q.V[:, 0] - .05) / W, 1 - (q.V[:, 1] - .02) / H], 1)
        _rot_about([lo], (.05, .3, 0), (0, -62, 0)); _rot_about([lo], (.05, .3, 0), (0, 0, -6))
        _all([hi], r=(-90, 0, 0)); _all([hi], r=(0, 70, 0)); hi.at((.6, .03, 1.4))
        knob = leaf[1]; _all([knob], pos=(0, 0, 0)); knob.at((-.83, -1.0, 0)); knob.at((0, 0, 0), (90, 0, 0)); knob.at((.4, .02, .9))
        P += [lo, hi, knob, hinges[0], _bm(box("Hinge torn", .03, .1, .012, hinge_m, 0, .2)).at((.06, 1.9, .02))]
        P += [_bm(box("Strike plate", .025, .12, .004, brass, 0, .2)).at((.95, 1.0, .087)), _bm(box("Lock split", .02, .25, .03, mat("Break", "raw_wood"), 0, .2)).at((.94, 1.02, .07))]
        rng = np.random.default_rng(9)
        for k in range(4): P.append(_bm(box("Splinter %d" % (k + 1), rng.uniform(.08, .2), .01, .03, mat("Break", "raw_wood"), 0, .2)).at((0, 0, 0), (0, rng.uniform(0, 180), 0)).at((rng.uniform(.1, .9), .005, rng.uniform(.2, 1.0))))
        return P
    return P + leaf + hinges

for _col in ("white", "dark", "green"):
    for _st in ("closed", "ajar", "broken"):
        asset("building/doors", "door_%s_%s" % (_col, _st), 360, ("box", 1.0, 2.2, .17) if _st == "closed" else ("custom",),
              "A panel door in its frame, for the doorway walls (place at the wall's x = 0.5): %s; %s." % ({"white": "white paint", "dark": "dark stained wood", "green": "worn green paint"}[_col],
              {"closed": "shut", "ajar": "standing open 38 degrees", "broken": "kicked in: the lock side split off, the lower half hanging from one hinge, the top on the floor, splinters"}[_st]), "none")(lambda c=_col, st=_st: _door(c, st))

# ------------------------------------------------------------------ windows: frame, cross bars and four panes for the 1.0 x 1.2 m opening; pivot = the opening's bottom-left (place at x = 0.5, y = 0.9)
def _window(col, state):
    trim = mat("Frame", "trim_" + col); glass_tex = {"intact": "glass_clean", "cracked": "glass_cracked", "boarded": "glass_dirty", "shattered": "glass_dirty"}[state]
    gl = mat("Glass", glass_tex, alpha="blend"); W, H = 1.0, 1.2; P = []
    P += [_bm(box("Frame side", .06, H, .14, trim, 0, .5), .5, True).at((x, H / 2, 0)) for x in (.03, W - .03)]
    P += [_bm(box("Frame top", W, .06, .14, trim, 0, .5)).at((W / 2, H - .03, 0)), _bm(box("Sill", W + .12, .045, .24, trim, .004, .5)).at((W / 2, .0, .05))]
    P += [_bm(box("Bar", .035, H - .1, .05, trim, 0, .5), .5, True).at((W / 2, H / 2, 0)), _bm(box("Bar", W - .1, .035, .05, trim, 0, .5)).at((W / 2, H / 2, 0))]
    P += [_bm(box("Sash lift", .08, .015, .02, Mat("Brass", "#a8883e", None, "metal"), 0, .2)).at((W / 2, .62, .035)), _bm(box("Sash lock", .05, .02, .03, Mat("Brass", "#a8883e", None, "metal"), 0, .2)).at((W / 2, .6, .03))]   # detail pass
    P += [_bm(box("Glazing bead", x1 - x0, .012, .012, trim, 0, .5)).at(((x0 + x1) / 2, yy, .012)) for x0, x1 in ((.06, .5), (.5, .94)) for yy in (.04, .59, .61, 1.16)]
    panes = [(.06, .5, .03, .6), (.5, .94, .03, .6), (.06, .5, .6, 1.17), (.5, .94, .6, 1.17)]
    rng = np.random.default_rng(len(col) + len(state))
    for k, (x0, x1, y0, y1) in enumerate(panes):
        if state == "shattered":                                       # jagged teeth of glass left in the frame
            cx = (x0 + x1) / 2
            for edge in range(2):
                yb = y0 if edge == 0 else y1; sgn = 1 if edge == 0 else -1
                pts = [(x0, yb), (x1, yb)] + [(x1 - (x1 - x0) * t, yb + sgn * rng.uniform(.04, .22)) for t in np.linspace(.15, .85, 3)]
                pts = [pts[0], pts[1]] + pts[2:] if edge == 0 else [pts[1], pts[0]] + pts[2:][::-1]
                try:
                    sh = extrude("Glass shard", pts, .004, gl, 0, .4)
                    sh.UV = np.stack([(sh.V[:, 0] - x0) / (x1 - x0), (sh.V[:, 1] - y0) / (y1 - y0)], 1); P.append(sh)
                except Exception:
                    pass
            continue
        P.append(_quad3("Glass", (x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), gl, [(0, 1), (1, 1), (1, 0), (0, 0)]))
    if state == "boarded":
        wood = mat("Boards", "wood_rotten"); nail = Mat("Nail", "#4a4644", None, "metal")
        for k, (y, rz) in enumerate(((.25, 4), (.62, -7), (.98, 3))):
            P.append(_bm(box("Board %d" % (k + 1), W + .3, .16, .025, wood, .004, .5)).at((0, 0, 0), (0, 0, rz)).at((W / 2, y, -.09)))
            for sx in (-1, 1):                                           # detail pass: two nails at each end
                P += [B("Nail", .012, .012, .006, nail, (W / 2 + sx * (W / 2 + .07) * math.cos(math.radians(rz)), y + sx * (W / 2 + .07) * math.sin(math.radians(rz)) + dy, -.106), bev=0) for dy in (-.04, .04)]
        P.append(_bm(box("Board diagonal", 1.35, .14, .025, wood, 0, .5)).at((0, 0, 0), (0, 0, 42)).at((W / 2, .6, -.115)))
    if state == "shattered":
        for k in range(6):
            s_ = rng.uniform(.04, .1)
            sh = extrude("Glass on the sill", [(0, 0), (s_, .01), (s_ * .4, s_ * .9)], .004, gl, 0, .4)
            sh.UV = sh.V[:, :2] / .2
            P.append(sh.at((0, 0, 0), (-90, rng.uniform(0, 180), 0)).at((rng.uniform(.1, .9), .028, rng.uniform(.0, .15))))
    return P

for _col in ("white", "dark"):
    for _st in ("intact", "cracked", "boarded", "shattered"):
        asset("building/windows", "window_%s_%s" % (_col, _st), 320, ("custom",),
              "A window frame with cross bars and four panes for the window walls (place at the wall's x = 0.5, y = 0.9): %s frame; %s." % ({"white": "white painted", "dark": "dark wood"}[_col],
              {"intact": "clean glass", "cracked": "glass with a spider-web crack", "boarded": "dirty glass, boarded up from outside with nailed planks", "shattered": "the glass smashed out, teeth left in the frame, pieces on the sill"}[_st]), "none")(lambda c=_col, st=_st: _window(c, st))

# ------------------------------------------------------------------ floors (2 x 2 m, top surface at y = 0) and ceilings (2 x 2 m, underside at y = 0)
FLOORS = {"planks_light": "light floorboards", "planks_dark": "dark floorboards", "lino": "checked linoleum", "carpet": "red carpet"}
def _floor(fin, state):
    tex = fin + ("_worn" if state != "clean" else "")
    top = mat("Floor", tex); edge = mat("Floor edge", "joist"); brk = mat("Broken", "raw_wood" if fin.startswith("planks") else "joist")
    n = 10; cell = .2; rng = np.random.default_rng(len(fin))
    holes = [(rng.uniform(.6, 1.4), rng.uniform(.6, 1.4), rng.uniform(.4, .55))] if state == "broken" else []
    keep = [[not any(math.hypot((i + .5) * cell - cx, (j + .5) * cell - cy) < r * (1 + .3 * math.sin(i * 1.9 + j * 2.3)) for cx, cy, r in holes) for j in range(n)] for i in range(n)]
    wall = _cells_wall(keep, n, n, cell, .05, top, Mat("Underside", "#2a2420", None, "matte"), edge, edge, brk, lambda a, b: False, 1.0)
    P = _all(wall, r=(-90, 0, 0)); _all(P, pos=(0, -.025, 2.0))                # the wall builder's 'inside' becomes the top; the tile spans x, z = 0..2
    for q in P:
        if q.name == "Inside": q.UV = np.stack([q.V[:, 0], q.V[:, 2]], 1)
    if holes:                                                         # joists and the dark under the floor, seen through the hole
        for k in range(3): P.append(_bm(box("Joist", .05, .2, 2.0, mat("Joist", "joist"), 0, .5)).at((.4 + k * .6, -.13, 1.0)))
        P.append(_quad3("Void", (0, -.24, 0), (0, -.24, 2), (2, -.24, 2), (2, -.24, 0), Mat("Void", "#0c0a08", None, "matte"), [(0, 0), (0, 1), (1, 1), (1, 0)]))
        for k in range(3): P.append(_bm(box("Board end", rng.uniform(.3, .6), .02, .12, brk, 0, .3)).at((0, 0, 0), (rng.uniform(-25, 10), rng.uniform(0, 180), 0)).at((holes[0][0] + rng.uniform(-.3, .3), -.06, holes[0][1] + rng.uniform(-.3, .3))))
    return P

for _fin, _fd in FLOORS.items():
    for _st in ("clean", "worn", "broken"):
        asset("building/floors", "floor_%s_%s" % (_fin, _st), 520, ("box", 2.0, .05, 2.0), "A 2 x 2 m floor tile of %s, 5 cm thick, the top at y = 0 (it sits flush with the walls' base): %s." % (_fd,
              {"clean": "clean", "worn": "worn and stained", "broken": "worn, with a hole broken through to the joists and the dark beneath"}[_st]), "none", ground=False)(lambda f=_fin, st=_st: _floor(f, st))

def _ceiling(state):
    m = mat("Ceiling", "ceiling" if state == "clean" else "ceiling_stained"); lath = mat("Broken", "lath")
    n = 10; cell = .2
    holes = [(1.1, .9, .55)] if state == "collapsed" else []
    keep = [[not any(math.hypot((i + .5) * cell - cx, (j + .5) * cell - cy) < r * (1 + .3 * math.sin(i * 1.7 + j * 2.9)) for cx, cy, r in holes) for j in range(n)] for i in range(n)]
    P = _all(_cells_wall(keep, n, n, cell, .04, Mat("Ceiling top", "#3a342c", None, "matte"), m, lath, lath, lath, lambda a, b: False, 1.0), r=(-90, 0, 0))
    _all(P, pos=(0, .02, 2.0))
    for q in P:
        if q.name == "Outside": q.UV = np.stack([q.V[:, 0], q.V[:, 2]], 1)
    if holes:                                                         # lath strips and plaster hanging down into the room
        rng = np.random.default_rng(4)
        for k in range(6):
            L = rng.uniform(.3, .7); x = 1.1 + rng.uniform(-.45, .45); z = .9 + rng.uniform(-.4, .4)
            P.append(_bm(box("Hanging lath %d" % (k + 1), .03, L, .01, lath, 0, .2)).at((0, -L / 2, 0)).at((0, 0, 0), (rng.uniform(-25, 25), rng.uniform(0, 180), rng.uniform(-20, 20))).at((x, 0, z)))
        for k in range(3):
            P.append(_bm(box("Hanging plaster %d" % (k + 1), rng.uniform(.15, .3), .03, rng.uniform(.12, .25), m, 0, .5)).at((0, 0, 0), (rng.uniform(30, 70), rng.uniform(0, 180), 0)).at((1.1 + rng.uniform(-.4, .4), -.12, .9 + rng.uniform(-.4, .4))))
    return P

for _st in ("clean", "stained", "collapsed"):
    asset("building/ceilings", "ceiling_plaster_" + _st, 520, ("none",), "A 2 x 2 m plaster ceiling tile, its underside at y = 0 (place at the walls' 2.8 m): %s." % {"clean": "clean", "stained": "water-stained, with mould", "collapsed": "stained, with a hole fallen through, lath and plaster hanging into the room"}[_st], "none", ground=False)(lambda st=_st: _ceiling(st))

# ------------------------------------------------------------------ stairs and railings
def _stairs(state):
    wood = mat("Wood", "planks_dark" if state == "intact" else "planks_dark_worn"); side = mat("Stringer", "trim_dark")
    n, rise, run, W = 14, .2, .25, 1.0; P = []
    rng = np.random.default_rng(6); missing = {4, 9} if state == "broken" else set()
    for k in range(n):
        y = (k + 1) * rise; x = k * run
        if k in missing: continue
        tread = _bm(box("Tread %d" % (k + 1), run + .03, .035, W, wood, .004, .5)).at((x + run / 2, y - .0175, W / 2))
        if state == "broken" and k == 7: _rot_about([tread], (x, y, 0), (0, 0, -22))
        P.append(tread)
        P.append(_bm(box("Riser %d" % (k + 1), .02, rise, W - .02, side, 0, .5)).at((x + .01, y - rise / 2, W / 2)))
    for z in (0.02, W - .02):
        prof = [(0, 0), (.35, 0), (n * run, n * rise - .45), (n * run, n * rise - .16), (0, .05)]      # kept below the treads, so the steps stand clear of it
        P.append(_bm(extrude("Stringer", prof, .04, side, 0, .5)).at((0, 0, z)))
    if state == "broken":
        for k in (4, 9):
            P.append(_bm(box("Fallen tread", run + .03, .035, W, wood, .004, .5)).at((0, 0, 0), (rng.uniform(-30, 30), rng.uniform(-40, 40), rng.uniform(40, 80))).at((-.4 - k * .05, .15, rng.uniform(.2, .8))))
    return P

def _railing(col, state, L=2.0):
    m = mat("Wood", "trim_" + col); P = [_bm(box("Newel post", .09, 1.0, .09, m, .006, .5), .5, True).at((0, .5, 0)), lathe("Newel cap", [(0, 0), (.06, 0), (.05, .06), (0, .08)], 6, m, 'y').at((0, 1.0, 0))]
    rail_ok = state == "intact"
    if rail_ok:
        P.append(_bm(box("Handrail", L, .06, .08, m, .008, .5)).at((L / 2, .92, 0)))
    else:
        P.append(_bm(box("Handrail", 1.1, .06, .08, m, .008, .5)).at((.55, .92, 0)))
        hang = _bm(box("Handrail broken", .9, .06, .08, m, .008, .5)).at((.45, 0, 0)); _all([hang], r=(0, 0, -48)); hang.at((1.1, .92, 0)); P.append(hang)
    P.append(_bm(box("Bottom rail", L, .04, .06, m, 0, .5)).at((L / 2, .06, 0)))
    gone = {3, 4, 7} if not rail_ok else set()
    for k in range(10):
        if k in gone: continue
        P.append(_bm(box("Baluster %d" % (k + 1), .03, .82, .03, m, 0, .5), .5, True).at((.18 + k * .19, .49, 0)))
    if not rail_ok:
        rng = np.random.default_rng(3)
        for k in range(2): P.append(_bm(box("Baluster down", .03, .82, .03, m, 0, .5), .5, True).at((0, 0, 0), (90, rng.uniform(0, 180), 0)).at((rng.uniform(.4, 1.6), .016, rng.uniform(.2, .5))))
    return P

def _stair_rail(state):
    m = mat("Wood", "trim_dark"); n, rise, run = 14, .2, .25; L = math.hypot(n * run, n * rise); ang = math.degrees(math.atan2(n * rise, n * run))
    P = [_bm(box("Newel post", .1, 1.1, .1, m, .006, .5), .5, True).at((.05, .55, 0)), _bm(box("Newel post", .1, 1.0, .1, m, .006, .5), .5, True).at((n * run - .05, n * rise + .5, 0))]
    if state == "intact":
        P.append(_bm(box("Handrail", L, .06, .08, m, .008, .5)).at((0, 0, 0), (0, 0, ang)).at((n * run / 2, n * rise / 2 + .92, 0)))
    else:
        P.append(_bm(box("Handrail", L * .45, .06, .08, m, .008, .5)).at((L * .225, 0, 0)).at((0, 0, 0), (0, 0, ang)).at((.05, .97, 0)))
        P.append(_bm(box("Handrail broken", L * .5, .06, .08, m, .008, .5)).at((0, 0, 0), (0, 0, ang - 40)).at((n * run * .62, n * rise * .5 + .2, .1)))
    for k in range(n):
        if state == "broken" and k in (5, 6, 7, 11): continue
        h = .92 - .03
        P.append(_bm(box("Baluster %d" % (k + 1), .03, h, .03, m, 0, .5), .5, True).at((k * run + run / 2, (k + 1) * rise + h / 2, 0)))
    return P

asset("building/stairs", "stairs_flight_intact", 640, ("custom",), "A straight flight of 14 steps rising one 2.8 m storey over 3.5 m, 1.0 m wide: dark wood treads, risers and stringers. The stairs climb along +X; the side at z = 0 takes stair_railing_*.")(lambda: _stairs("intact"))
asset("building/stairs", "stairs_flight_worn", 640, ("custom",), "The same flight of stairs, worn and stained.")(lambda: _stairs("worn"))
asset("building/stairs", "stairs_flight_broken", 640, ("custom",), "The flight of stairs, broken: two treads gone (lying at the foot), one collapsed at an angle.")(lambda: _stairs("broken"))
asset("building/stairs", "stair_railing_intact", 300, ("none",), "The banister for a stair flight: newel posts, a sloping handrail and a baluster on every step (along z = 0).")(lambda: _stair_rail("intact"))
asset("building/stairs", "stair_railing_broken", 300, ("none",), "A broken banister: the handrail snapped, balusters missing.")(lambda: _stair_rail("broken"))
asset("building/stairs", "railing_white_intact", 260, ("box", 2.0, 1.0, .1), "A 2 m railing for landings and balconies, white: newel post, handrail, ten balusters. Chain along +X.", "length")(lambda: _railing("white", "intact"))
asset("building/stairs", "railing_dark_intact", 260, ("box", 2.0, 1.0, .1), "A 2 m railing in dark wood.", "length")(lambda: _railing("dark", "intact"))
asset("building/stairs", "railing_white_broken", 280, ("box", 2.0, 1.0, .5), "A broken 2 m railing: handrail snapped and hanging, three balusters gone, two on the floor.", "length")(lambda: _railing("white", "broken"))

# ------------------------------------------------------------------ trim: skirting along the floor, crown moulding at the ceiling (both 2 m, along +X, on the wall's inside face z = 0.075)
def _trim(kind, col, state):
    m = mat("Trim", "trim_" + col)
    # detail pass: proper moulding profiles (a bead and an ogee on the skirting, a cove and fillets on the crown)
    if kind == "skirting": prof = [(0, 0), (.02, 0), (.02, .095), (.017, .1), (.019, .106), (.016, .114), (.012, .122), (.006, .128), (0, .13)]; y0 = 0.0
    else: prof = [(0, 0), (.01, 0), (.012, .012), (.016, .022), (.026, .036), (.04, .052), (.054, .066), (.062, .076), (.07, .083), (.07, .09), (.074, .094), (.074, .1), (0, .1)]; y0 = WALL_H - .1
    def piece(name, L):
        p_ = extrude(name, prof, L, m, 0, .5)
        return _bm(p_).at((0, 0, 0), (0, 90, 0)).at((L / 2, 0, 0))
    if state == "intact": P = [piece("Trim", 2.0)]
    else:
        a = piece("Trim", 1.1); b = piece("Trim loose", .85)
        if kind == "skirting": _all([b], r=(0, 0, 12)); _all([b], r=(0, -18, 0)); b.at((1.15, .02, .06))
        else: _all([b], r=(0, 0, -35)); b.at((1.15, -.25, 0))
        P = [a, b]
    return _all(P, pos=(0, y0, WALL_T / 2))

asset("building/trim", "skirting_white", 40, ("none",), "A 2 m white skirting board, 13 cm high, along the bottom of a wall's inside face (place with the wall).", "length", ground=False)(lambda: _trim("skirting", "white", "intact"))
asset("building/trim", "skirting_dark", 40, ("none",), "A 2 m dark-wood skirting board.", "length", ground=False)(lambda: _trim("skirting", "dark", "intact"))
asset("building/trim", "skirting_white_broken", 80, ("none",), "A skirting board half pulled away from the wall.", "length", ground=False)(lambda: _trim("skirting", "white", "broken"))
asset("building/trim", "crown_white", 50, ("none",), "A 2 m white crown moulding for the top of a wall's inside face, at 2.7 to 2.8 m (place with the wall).", "length", ground=False)(lambda: _trim("crown", "white", "intact"))
asset("building/trim", "crown_white_broken", 100, ("none",), "A crown moulding with a length fallen loose and hanging.", "length", ground=False)(lambda: _trim("crown", "white", "broken"))

# ================================================================== indoor furniture (seating, tables, bedroom, storage, kitchen, bathroom)
TEXTURES.update({
    "fabric_green": lambda: mk.tex_fabric((70, 96, 62), seed=101), "fabric_green_torn": lambda: mk.tex_fabric((70, 96, 62), "torn", seed=101),
    "fabric_red": lambda: mk.tex_fabric((132, 44, 40), seed=102), "fabric_red_torn": lambda: mk.tex_fabric((132, 44, 40), "torn", seed=102),
    "fabric_brown": lambda: mk.tex_fabric((104, 78, 56), seed=103), "fabric_brown_torn": lambda: mk.tex_fabric((104, 78, 56), "torn", seed=103),
    "fabric_blue": lambda: mk.tex_fabric((64, 82, 116), seed=104), "fabric_blue_torn": lambda: mk.tex_fabric((64, 82, 116), "torn", seed=104),
    "quilt": lambda: mk.tex_quilt((150, 64, 58)), "mattress": lambda: mk.tex_mattress(), "mattress_stained": lambda: mk.tex_mattress("stained"),
    "porcelain": lambda: mk.tex_porcelain(), "porcelain_filthy": lambda: mk.tex_porcelain("filthy"), "enamel": lambda: mk.tex_enamel(), "enamel_rusty": lambda: mk.tex_enamel("rusty"),
    "books": lambda: mk.tex_books(), "mirror": lambda: mk.tex_mirror(), "mirror_cracked": lambda: mk.tex_mirror("cracked"),
    "pillow": lambda: mk.tex_wall_paint((232, 228, 218), "clean", seed=105), "stuffing": lambda: mk.tex_wall_paint((222, 210, 170), "clean", seed=106),
    "counter_top": lambda: mk.tex_ground("concrete", 64, seed=107), "paint_grimy": lambda: mk.tex_wall_paint((226, 222, 210), "peeling", seed=108)})

def B(name, w, h, d, m, pos, r=(0, 0, 0), bev=.004, vert=False):
    return _bm(box(name, w, h, d, m, bev, .5), .3, vert).at((0, 0, 0), r).at(pos)

def _tip(P, r=(0, 0, 90), yaw=20):
    _all(P, r=r); return _all(P, r=(0, yaw, 0))

def _wreck(P, seed, keep=.3, spread=1.25, splinters=4, raw="raw_wood"):
    """Smash something: a few pieces stay roughly where they were (tilted), the rest come down and lie on the floor around it."""
    rng = np.random.default_rng(seed)
    allv = np.vstack([q.V for q in P]); lo, hi = allv.min(0), allv.max(0); c = (lo + hi) / 2; ext = (hi - lo) / 2 * spread
    for q in P:
        if rng.random() < keep:
            _rot_about([q], tuple(q.V.min(0)), (rng.uniform(-8, 8), 0, rng.uniform(-8, 8))); continue
        qc = (q.V.min(0) + q.V.max(0)) / 2; q.at(tuple(-qc))
        d = q.V.max(0) - q.V.min(0)
        if d[1] > max(d[0], d[2]): q.at((0, 0, 0), (90 if d[2] < d[0] else 0, 0, 0 if d[2] < d[0] else 90))
        q.at((0, 0, 0), (rng.uniform(-6, 6), rng.uniform(0, 360), rng.uniform(-6, 6)))
        q.at((c[0] + rng.uniform(-ext[0], ext[0]), 0, c[2] + rng.uniform(-ext[2], ext[2])))
        q.at((0, -q.V[:, 1].min() + rng.uniform(0, .03), 0))
    for k in range(splinters):
        P.append(B("Splinter %d" % (k + 1), rng.uniform(.06, .18), .01, .03, mat("Break", raw), (c[0] + rng.uniform(-ext[0], ext[0]), .005, c[2] + rng.uniform(-ext[2], ext[2])), (0, rng.uniform(0, 180), 0), 0))
    return P

def _stuffing(n, area, y, seed):
    m = mat("Stuffing", "stuffing"); rng = np.random.default_rng(seed)
    return [mk.blob("Stuffing %d" % (k + 1), rng.uniform(.05, .1), rng.uniform(.03, .06), rng.uniform(.05, .1), m, seed + k, 5, (0,), .3).at((rng.uniform(-area[0], area[0]), y + rng.uniform(0, .05), rng.uniform(-area[1], area[1]))) for k in range(n)]

FURN_STATES = {}
def furniture(key, sub, budget, coll, note, scale="uniform"):
    return asset("furniture/" + sub, key, budget, coll, note, scale)

# ------------------------------------------------------------------ seating
def _chair(fin):
    w = mat("Wood", "furn_wood_" + fin); P = [B("Seat", .44, .03, .42, w, (0, .45, 0))]
    for x in (-.19, .19):
        P.append(B("Front leg", .035, .45, .035, w, (x, .225, .18), vert=True)); P.append(B("Back leg", .035, 1.0, .035, w, (x, .5, -.19), vert=True))
    for y in (.62, .77, .92): P.append(B("Back slat", .38, .06, .02, w, (0, y, -.19)))
    for z in (.0,): P.append(B("Stretcher", .38, .025, .025, w, (0, .15, z)))
    for x in (-.19, .19): P.append(B("Side stretcher", .025, .025, .36, w, (x, .18, 0)))
    return P

def _upholstered(col, wear, width=.8, seats=1):
    fab = mat("Fabric", "fabric_%s%s" % (col, "_torn" if wear != "clean" else "")); leg = mat("Legs", "furn_wood_dark")
    D = .82; P = [B("Base", width, .26, D, fab, (0, .3, 0), bev=.03), B("Back", width, .52, .2, fab, (0, .7, -D / 2 + .1), bev=.04)]
    for s in (-1, 1): P.append(B("Arm", .15, .26, D - .04, fab, (s * (width / 2 - .075), .56, .02), bev=.04))
    cw = (width - .3) / seats
    for k in range(seats):
        P.append(B("Cushion %d" % (k + 1), cw - .01, .12, D - .26, fab, (-(width - .3) / 2 + cw * (k + .5), .49, .08), bev=.03))
    for x in (-width / 2 + .06, width / 2 - .06):
        for z in (-D / 2 + .06, D / 2 - .06): P.append(B("Leg", .05, .17, .05, leg, (x, .085, z), vert=True))
    return P

def _seating(kind, col, state):
    width, seats = (.8, 1) if kind == "armchair" else (2.0, 3)
    P = _upholstered(col, "clean" if state == "clean" else "torn", width, seats)
    if state == "clean": return P
    if state == "torn":
        cush = [q for q in P if q.name.startswith("Cushion")][0]
        _rot_about([cush], (0, .49, 0), (0, 25, -12)); cush.at((.1, .04, .25))
        return P + _stuffing(5, (width / 2, .3), .55, 7)
    if state == "tipped": return _tip(P, (-90, 0, 0), 25)
    cushions = [q for q in P if q.name.startswith("Cushion")]                       # destroyed: cushions torn off and thrown down, the frame slumped
    for k, q in enumerate(cushions):
        qc = (q.V.min(0) + q.V.max(0)) / 2; q.at(tuple(-qc)); q.at((0, 0, 0), (0, 40 * k + 15, 8)); q.at((-.8 + k * .8, .06, .9 + (k % 2) * .2))
    base = [q for q in P if q.name == "Base"][0]; base.V[:, 1] = np.where(base.V[:, 1] > .3, base.V[:, 1] - .1 * np.exp(-(base.V[:, 0] / .5) ** 2), base.V[:, 1])
    arm = [q for q in P if q.name == "Arm"][0]; _rot_about([arm], tuple(arm.V.min(0)), (0, 0, -35))
    return P + _stuffing(8, (width / 2 + .2, .6), .02, 9)

def _stool(state):
    w = mat("Wood", "furn_wood_dark"); P = [_planar(lathe("Seat", [(0, 0), (.17, 0), (.17, .03), (0, .035)], 10, w, 'y', .2, False), .34, axes=(0, 2)).at((0, .6, 0))]
    for k in range(3):
        a = k * 2 * math.pi / 3
        P.append(mk.branch("Leg %d" % (k + 1), (.1 * math.cos(a), .6, .1 * math.sin(a)), (.2 * math.cos(a), 0, .2 * math.sin(a)), .02, .016, w, 5, 0))
    return P if state == "upright" else _tip(P, (0, 0, 72), 30)

for _f in ("light", "dark"):
    furniture("chair_%s" % _f, "seating", 400, ("box", .45, 1.0, .45), "A ladder-back dining chair, %s wood, 1.0 m high, seat at 0.45 m." % _f)(lambda f=_f: _chair(f))
    furniture("chair_%s_tipped" % _f, "seating", 400, ("box", 1.0, .45, .45), "A dining chair knocked over onto its side.")(lambda f=_f: _tip(_chair(f)))
    furniture("chair_%s_destroyed" % _f, "seating", 380, ("none",), "A dining chair smashed: legs and slats on the floor, splinters.")(lambda f=_f: _wreck(_chair(f), 11))
for _c in ("green", "red"):
    for _st in ("clean", "torn", "tipped"):
        furniture("armchair_%s_%s" % (_c, _st), "seating", 420, ("box", .8, .96, .82), "An upholstered armchair in %s fabric: %s." % (_c, {"clean": "clean", "torn": "stained and ripped, stuffing out, the cushion half off", "tipped": "tipped over onto its back"}[_st]))(lambda c=_c, st=_st: _seating("armchair", c, st))
for _c in ("brown", "blue"):
    for _st in ("clean", "torn", "destroyed"):
        furniture("sofa_%s_%s" % (_c, _st), "seating", 560, ("box", 2.0, .96, .82), "A three-seat sofa, 2.0 m, %s fabric: %s." % (_c, {"clean": "clean", "torn": "stained and ripped, stuffing out, a cushion pulled off", "destroyed": "wrecked: cushions torn off and thrown down, the seat slumped, an arm broken out, stuffing everywhere"}[_st]))(lambda c=_c, st=_st: _seating("sofa", c, st))
furniture("stool_upright", "seating", 160, ("cylinder", .2, .63), "A round wooden stool, 0.63 m.")(lambda: _stool("upright"))
furniture("stool_tipped", "seating", 160, ("none",), "A stool knocked over.")(lambda: _stool("tipped"))

# ------------------------------------------------------------------ tables
def _dining(fin):
    w = mat("Wood", "furn_wood_" + fin); P = [B("Top", 1.6, .035, .9, w, (0, .74, 0))]
    for x in (-.72, .72):
        for z in (-.37, .37): P.append(B("Leg", .07, .72, .07, w, (x, .36, z), vert=True))
    for z in (-.37, .37): P.append(B("Apron", 1.38, .1, .025, w, (0, .67, z)))
    for x in (-.72, .72): P.append(B("Apron end", .025, .1, .68, w, (x, .67, 0)))
    return P
def _coffee():
    w = mat("Wood", "furn_wood_dark"); P = [B("Top", 1.1, .03, .55, w, (0, .42, 0)), B("Shelf", 1.0, .02, .45, w, (0, .12, 0))]
    for x in (-.5, .5):
        for z in (-.23, .23): P.append(B("Leg", .05, .41, .05, w, (x, .205, z), vert=True))
    return P
for _f in ("light", "dark"):
    furniture("dining_table_%s" % _f, "tables", 280, ("box", 1.6, .76, .9), "A dining table for four, 1.6 x 0.9 m, %s wood." % _f)(lambda f=_f: _dining(f))
    furniture("dining_table_%s_tipped" % _f, "tables", 280, ("box", .76, .9, 1.6), "A dining table thrown over on its side, legs out.")(lambda f=_f: _tip(_dining(f), (90, 0, 0), 15))
    furniture("dining_table_%s_destroyed" % _f, "tables", 320, ("none",), "A dining table smashed apart: top down, legs broken off and scattered.")(lambda f=_f: _wreck(_dining(f), 13, .25))
furniture("coffee_table", "tables", 180, ("box", 1.1, .43, .55), "A low coffee table with a shelf, dark wood.")(_coffee)
furniture("coffee_table_destroyed", "tables", 240, ("none",), "A coffee table stamped flat: boards and legs on the floor.")(lambda: _wreck(_coffee(), 14, .2))

# ------------------------------------------------------------------ bedroom
def _bed(state):
    w = mat("Wood", "furn_wood_dark"); P = [B("Headboard", 1.6, 1.0, .06, w, (0, .5, -1.0)), B("Footboard", 1.6, .55, .06, w, (0, .275, 1.0))]
    for s in (-1, 1): P.append(B("Side rail", .05, .18, 1.94, w, (s * .78, .3, 0)))
    for x in (-.78, .78):
        P.append(B("Post", .07, 1.1, .07, w, (x, .55, -1.0), vert=True)); P.append(B("Post", .07, .62, .07, w, (x, .31, 1.0), vert=True))
    mt = B("Mattress", 1.46, .22, 1.92, mat("Mattress", "mattress" if state == "made" else "mattress_stained"), (0, .5, 0), bev=.04)
    P.append(mt)
    pil = mat("Pillow", "pillow")
    if state == "made":
        P.append(B("Quilt", 1.52, .07, 1.5, mat("Quilt", "quilt"), (0, .63, .25), bev=.03))
        for x in (-.36, .36): P.append(mk.blob("Pillow", .3, .07, .18, pil, 3, 7, (-40, 0, 40), .1).at((x, .66, -.78)))
        return P
    if state == "stripped":
        P.append(mk.blob("Pillow", .3, .06, .18, pil, 4, 7, (-40, 0, 40), .15).at((.3, .64, -.7)))
        return P
    _rot_about([mt], (0, .5, -1.0), (14, 0, 0)); mt.at((0, -.05, 0))            # collapsed: the slats gave out, the foot end of the mattress down on the floor
    fb = P[1]; _all([fb], pos=(0, -.275, -1.0)); _all([fb], r=(-80, 15, 0)); _all([fb], pos=(.2, .04, 1.4))
    return P + _stuffing(5, (.6, .8), .45, 12)
for _st in ("made", "stripped", "collapsed"):
    furniture("bed_double_%s" % _st, "bedroom", 420, ("box", 1.6, .65, 2.05), "A double bed in dark wood, 1.6 x 2.05 m: %s." % {"made": "made, with a patchwork quilt and two pillows", "stripped": "stripped to a stained mattress, one pillow", "collapsed": "collapsed: the mattress sagging to the floor at the foot, the footboard knocked off, stuffing torn out"}[_st])(lambda st=_st: _bed(st))

def _dresser(fin, state):
    w = mat("Wood", "furn_wood_" + fin); fr = mat("Drawer", "furn_wood_" + fin + "2"); knob = Mat("Knob", "#8a7444", None, "metal")
    P = [B("Carcass", .9, .82, .45, w, (0, .43, 0)), B("Top", .94, .025, .48, w, (0, .855, .01))]
    for k in range(4):
        y = .14 + k * .19; out = 0.0
        if state == "ransacked": out = [.3, .0, .18, .38][k]
        dr = [B("Drawer %d" % (k + 1), .82, .17, .02, fr, (0, y, .235 + out))] + [B("Knob", .03, .03, .03, knob, (x, y, .255 + out), bev=0) for x in (-.22, .22)]
        if out > 0: dr += [B("Drawer box", .8, .13, out, fr, (0, y - .01, .225 + out / 2), bev=0)]
        P += dr
    if state == "ransacked":
        rng = np.random.default_rng(15); cloth = [mat("Fabric", "fabric_blue"), mat("Fabric", "fabric_red"), mat("Pillow", "pillow")]
        for k in range(5): P.append(mk.blob("Clothes", rng.uniform(.15, .25), .03, rng.uniform(.1, .2), cloth[k % 3], 20 + k, 6, (0,), .3).at((rng.uniform(-.6, .6), .02, rng.uniform(.4, 1.0))))
        dd = B("Drawer on the floor", .82, .17, .4, fr, (0, 0, 0)); dd.at((0, 0, 0), (0, 30, 0)); dd.at((.6, .085, .9)); P.append(dd)
        return P
    if state == "tipped": return _tip(P, (90, 0, 0), 10)
    return P
for _f in ("light", "dark"):
    for _st in ("upright", "ransacked", "tipped"):
        furniture("dresser_%s_%s" % (_f, _st), "bedroom", 420, ("box", .9, .87, .45), "A four-drawer dresser, %s wood, 0.9 m wide: %s." % (_f, {"upright": "drawers shut", "ransacked": "ransacked: drawers pulled out, one on the floor, clothes thrown around", "tipped": "pulled over onto its face"}[_st]))(lambda f=_f, st=_st: _dresser(f, st))

def _wardrobe(state):
    w = mat("Wood", "furn_wood_dark"); knob = Mat("Knob", "#8a7444", None, "metal"); dark = Mat("Inside", "#1c1612", None, "matte")
    P = [B("Carcass", 1.0, 1.9, .55, w, (0, .98, 0)), B("Cornice", 1.06, .06, .6, w, (0, 1.96, 0)), B("Plinth", 1.04, .08, .58, w, (0, .04, 0))]
    doors = []
    for s in (-1, 1):
        d = [B("Door", .49, 1.75, .02, w, (s * .25, .98, .285)), B("Knob", .03, .05, .03, knob, (s * .04, 1.0, .3), bev=0)]
        if state == "open":
            P.append(_quad3("Inside", (-.48, .1, .27), (.48, .1, .27), (.48, 1.86, .27), (-.48, 1.86, .27), dark, [(0, 0), (1, 0), (1, 1), (0, 1)]))
            _rot_about(d, (s * .495, 0, .285), (0, s * 100, 0))
        doors += d
    P += doors
    if state == "open":
        P.append(sweep("Rail", [(-.45, 1.7, .05), (.45, 1.7, .05)], .012, knob, 5, .2, False, True))
        for k in range(3): P.append(sweep("Hanger %d" % (k + 1), [(-.3 + k * .25, 1.7, .05), (-.3 + k * .25 - .18, 1.58, .05), (-.3 + k * .25 + .18, 1.58, .05), (-.3 + k * .25, 1.7, .05)], .005, knob, 3, .2, False, False))
    return P if state != "tipped" else _tip(P, (0, 0, 90), 15)
for _st in ("closed", "open", "tipped"):
    furniture("wardrobe_%s" % _st, "bedroom", 300, ("box", 1.0, 2.0, .6), "A tall dark wardrobe, 1.0 x 2.0 m: %s." % {"closed": "doors shut", "open": "both doors standing open, empty inside but for a few hangers", "tipped": "fallen on its side"}[_st])(lambda st=_st: _wardrobe(st))

# ------------------------------------------------------------------ storage
def _books_block(name, w, h, d, pos):
    q = box(name, w, h, d, mat("Books", "books"), 0, .5).at(pos)
    q.UV = np.stack([(q.V[:, 0] - pos[0] + w / 2) / w, 1 - (q.V[:, 1] - pos[1] + h / 2) / h], 1); return q
def _bookshelf(state):
    w = mat("Wood", "furn_wood_dark"); P = [B("Side", .025, 1.8, .3, w, (-.44, .9, 0)), B("Side", .025, 1.8, .3, w, (.44, .9, 0)), B("Back", .88, 1.8, .01, w, (0, .9, -.145))]
    for k, y in enumerate((.04, .45, .87, 1.29, 1.78)): P.append(B("Shelf", .86, .025, .29, w, (0, y, 0)))
    gone = {1, 3} if state == "ransacked" else set()
    for k, y in enumerate((.06, .47, .89, 1.31)):
        if k in gone: continue
        P.append(_books_block("Books", .84, .3, .22, (0, y + .15, .01)))
    rng = np.random.default_rng(16)
    if state != "full":
        for k in range(12):
            b = _books_block("Book", .03, .22, .16, (0, 0, 0)); b.at((0, 0, 0), (rng.choice([0, 90]), rng.uniform(0, 360), 90)); b.at((rng.uniform(-.7, .7), .02, rng.uniform(.3, 1.0))); P.append(b)
    if state == "tipped": _tip(P[:-12], (90, 0, 0), 5)
    return P
for _st in ("full", "ransacked", "tipped"):
    furniture("bookshelf_%s" % _st, "storage", 440, ("box", .9, 1.8, .3), "A dark wood bookshelf, 0.9 x 1.8 m: %s." % {"full": "full of books", "ransacked": "two shelves swept bare, books all over the floor", "tipped": "pulled over face down, books spilled out"}[_st])(lambda st=_st: _bookshelf(st))

def _cabinet(state):
    w = mat("Paint", "enamel" if state == "closed" else "enamel_rusty"); knob = Mat("Knob", "#8a7444", None, "metal")
    P = [B("Carcass", .8, .82, .45, w, (0, .43, 0)), B("Top", .84, .025, .48, mat("Wood", "furn_wood_dark"), (0, .855, .01))]
    for s in (-1, 1):
        d = [B("Door", .39, .72, .02, w, (s * .2, .44, .235)), B("Knob", .025, .04, .025, knob, (s * .04, .5, .25), bev=0)]
        if state == "broken" and s > 0:
            _all(d, pos=(-.2, -.44, -.235)); _all(d, r=(-88, 35, 0)); _all(d, pos=(.55, .02, .65))
        if state == "broken" and s < 0: _rot_about(d, (-.395, 0, .235), (0, -70, 8))
        P += d
    return P
furniture("cabinet_closed", "storage", 140, ("box", .8, .87, .45), "A low painted cupboard, 0.8 m, doors shut.")(lambda: _cabinet("closed"))
furniture("cabinet_broken", "storage", 200, ("box", .8, .87, .45), "The cupboard grimy and broken: one door torn off and on the floor, the other hanging open.")(lambda: _cabinet("broken"))

# ------------------------------------------------------------------ kitchen
def _counter(width, sink, state):
    paint = mat("Paint", "trim_white" if state == "clean" else "paint_grimy"); top = mat("Counter", "counter_top"); knob = Mat("Knob", "#8a8a8e", None, "metal")
    P = [B("Base", width, .84, .58, paint, (0, .46, -.01)), B("Kickboard", width - .04, .08, .5, mat("Dark", "trim_dark"), (0, .04, -.05)), B("Counter top", width + .02, .04, .62, top, (0, .9, 0))]
    n = 2 if width > .9 else 1
    for k in range(n):
        x = -width / 2 + width / n * (k + .5); P += [B("Door", width / n - .03, .7, .02, paint, (x, .47, .285)), B("Knob", .025, .04, .025, knob, (x + (width / n / 2 - .06) * (1 if k else -1) * -1, .7, .3), bev=0)]
    if sink:
        por = mat("Porcelain", "porcelain" if state == "clean" else "porcelain_filthy"); steel = Mat("Tap", "#9a9ea4", None, "metal")
        P.append(B("Sink rim", .6, .02, .44, por, (0, .925, .02), bev=.01))
        P.append(_quad3("Basin", (-.26, .93, -.17), (.26, .93, -.17), (.26, .93, .21), (-.26, .93, .21), Mat("Basin", "#30302e" if state == "clean" else "#2a2418", None, "matte"), [(0, 0), (1, 0), (1, 1), (0, 1)]))
        P.append(sweep("Tap", [(0, .92, -.25), (0, 1.15, -.25), (0, 1.17, -.14), (0, 1.06, -.06)], .015, steel, 5, .2, False, True))
    return P
for _st in ("clean", "dirty"):
    furniture("kitchen_counter_sink_%s" % _st, "kitchen", 260, ("box", 1.2, .92, .62), "A 1.2 m kitchen base unit with a worktop and a porcelain sink and tap: %s." % ("clean" if _st == "clean" else "grimy, the paint peeling, the sink stained"))(lambda st=_st: _counter(1.2, True, st))
    furniture("kitchen_counter_%s" % _st, "kitchen", 140, ("box", .6, .92, .62), "A 0.6 m kitchen base unit and worktop, to run beside the sink unit along X: %s." % ("clean" if _st == "clean" else "grimy"), "length")(lambda st=_st: _counter(.6, False, st))

def _fridge(state):
    en = mat("Enamel", "enamel" if state == "clean" else "enamel_rusty"); chrome = Mat("Chrome", "#b4b8bc", None, "metal"); dark = Mat("Inside", "#20201e", None, "matte")
    P = [B("Body", .7, 1.55, .62, en, (0, .82, -.02), bev=.05), B("Foot", .66, .06, .58, mat("Dark", "trim_dark"), (0, .03, -.02), bev=0)]
    door = [B("Door", .7, 1.1, .06, en, (0, .6, .32), bev=.03), B("Freezer door", .7, .4, .06, en, (0, 1.36, .32), bev=.03), B("Handle", .04, .3, .05, chrome, (.28, .9, .37), bev=.01), B("Handle", .04, .16, .05, chrome, (.28, 1.3, .37), bev=.01)]
    if state != "clean":
        P.append(_quad3("Inside", (-.32, .1, .29), (.32, .1, .29), (.32, 1.12, .29), (-.32, 1.12, .29), dark, [(0, 0), (1, 0), (1, 1), (0, 1)]))
        _rot_about(door[:1] + door[2:3], (-.35, 0, .32), (0, -40 if state == "rusty" else -100, 0))
    P += door
    return P if state != "tipped" else _tip(P, (-90, 0, 0), 20)
for _st in ("clean", "rusty", "tipped"):
    furniture("fridge_%s" % _st, "kitchen", 240, ("box", .7, 1.6, .7), "An old rounded fridge, 1.6 m: %s." % {"clean": "clean white enamel", "rusty": "rusting through, the door hanging open on a dark inside", "tipped": "fallen on its back, the door swung open"}[_st])(lambda st=_st: _fridge(st))

def _stove(state):
    en = mat("Enamel", "enamel" if state == "clean" else "enamel_rusty"); chrome = Mat("Chrome", "#b4b8bc", None, "metal"); black = Mat("Burner", "#1e1e1e", None, "metal"); dark = Mat("Oven", "#141412", None, "matte")
    P = [B("Body", .76, .88, .64, en, (0, .45, 0), bev=.02), B("Back panel", .76, .16, .06, en, (0, .97, -.29), bev=.015)]
    for x in (-.18, .18):
        for z in (-.12, .14): P.append(lathe("Burner", [(0, 0), (.09, 0), (.08, .015), (0, .018)], 8, black, 'y').at((x, .89, z)))
    for k in range(4): P.append(lathe("Knob", [(0, 0), (.02, 0), (.02, .025), (0, .03)], 6, black, 'z').at((-.27 + k * .18, .97, -.26)))
    door = [B("Oven door", .64, .45, .03, en, (0, .38, .33), bev=.01), _quad3("Oven window", (-.18, .3, .348), (.18, .3, .348), (.18, .46, .348), (-.18, .46, .348), dark, [(0, 0), (1, 0), (1, 1), (0, 1)]), B("Handle", .5, .03, .04, chrome, (0, .58, .36), bev=.008)]
    if state == "grimy":
        P.append(_quad3("Oven inside", (-.3, .16, .31), (.3, .16, .31), (.3, .6, .31), (-.3, .6, .31), dark, [(0, 0), (1, 0), (1, 1), (0, 1)]))
        _rot_about(door, (0, .155, .33), (80, 0, 0))
    return P + door
for _st in ("clean", "grimy"):
    furniture("stove_%s" % _st, "kitchen", 480, ("box", .76, 1.05, .64), "A gas stove with four burners and an oven: %s." % ("clean white enamel" if _st == "clean" else "rusted and greasy, the oven door dropped open"))(lambda st=_st: _stove(st))

# ------------------------------------------------------------------ bathroom
def _toilet(state):
    por = mat("Porcelain", "porcelain" if state == "clean" else "porcelain_filthy"); water = Mat("Water", "#4a4a36" if state != "clean" else "#6a8a90", None, "glossy")
    bowl = lathe("Bowl", [(0, 0), (.12, 0), (.11, .15), (.17, .34), (.19, .4), (.15, .41), (.12, .36)], 10, por, 'y', .3, True)
    bowl.V[:, 2] *= 1.3; bowl.at((0, 0, .08))
    P = [bowl, _quad3("Water", (-.1, .3, -.05), (.1, .3, -.05), (.1, .3, .22), (-.1, .3, .22), water, [(0, 0), (1, 0), (1, 1), (0, 1)])]
    tank = B("Tank", .46, .36, .18, por, (0, .6, -.2), bev=.02); lid = B("Tank lid", .48, .03, .2, por, (0, .795, -.2), bev=.01)
    seat = lathe("Seat", [(.11, 0), (.18, 0), (.18, .025), (.11, .025), (.11, 0)], 10, mat("Seat", "pillow" if state == "clean" else "paint_grimy"), 'y', .3, False, False).fix_winding()
    seat.V[:, 2] *= 1.3; seat.at((0, .415, .08))
    if state == "broken":
        _all([lid], pos=(0, -.795, .2)); _all([lid], r=(0, 35, 6)); _all([lid], pos=(.45, .03, .35))
        _rot_about([seat], (0, .415, -.13), (-100, 0, 0))
        return P + [tank, lid, seat] + _rubble("Porcelain", por, 4, (.3, .3), 33, (.03, .07))
    return P + [tank, lid, seat]
for _st in ("clean", "filthy", "broken"):
    furniture("toilet_%s" % _st, "bathroom", 420, ("box", .48, .8, .7), "A toilet: %s." % {"clean": "clean", "filthy": "filthy: stained porcelain, dark water", "broken": "filthy and broken: the seat up, the tank lid smashed on the floor, porcelain pieces"}[_st])(lambda st=_st: _toilet(st))

def _bathtub(state):
    por = mat("Porcelain", "porcelain" if state == "clean" else "porcelain_filthy"); foot = Mat("Feet", "#3a3836" if state != "clean" else "#a8a6a0", None, "metal")
    prof = [(.25, .14), (.36, .2), (.39, .62), (.41, .64), (.40, .67), (.35, .66), (.33, .3), (.25, .24), (.0, .24)]
    tub = lathe("Tub", [(0, .14)] + prof, 14, por, 'y', .4, True); tub.V[:, 0] *= 2.0
    P = [tub]
    for x in (-.55, .55):
        for z in (-.22, .22): P.append(lathe("Claw foot", [(0, 0), (.05, 0), (.03, .08), (.04, .16), (0, .17)], 6, foot, 'y').at((x, 0, z)))
    P.append(sweep("Tap", [(-.72, .62, 0), (-.72, .78, 0), (-.62, .8, 0)], .015, foot, 5, .2, False, True))
    if state != "clean": P.append(_quad3("Grime", (-.6, .25, -.22), (.6, .25, -.22), (.6, .25, .22), (-.6, .25, .22), Mat("Sludge", "#3a3220", None, "matte"), [(0, 0), (1, 0), (1, 1), (0, 1)]))
    return P
for _st in ("clean", "grimy"):
    furniture("bathtub_%s" % _st, "bathroom", 500, ("box", 1.6, .68, .8), "A clawfoot bathtub, 1.6 m: %s." % ("clean" if _st == "clean" else "stained, rusted feet, sludge in the bottom"))(lambda st=_st: _bathtub(st))

def _washbasin(state):
    por = mat("Porcelain", "porcelain" if state == "clean" else "porcelain_filthy"); steel = Mat("Tap", "#9a9ea4", None, "metal"); w = mat("Wood", "trim_white" if state == "clean" else "paint_grimy")
    ped = lathe("Pedestal", [(0, 0), (.13, 0), (.09, .1), (.07, .6), (.12, .72), (0, .74)], 8, por, 'y', .3, True)
    basin = lathe("Basin", [(0, .7), (.26, .7), (.28, .84), (.25, .85), (.22, .78), (0, .77)], 12, por, 'y', .3, True); basin.V[:, 2] *= .75
    P = [ped, basin, sweep("Tap", [(0, .82, -.18), (0, .95, -.18), (0, .96, -.1)], .012, steel, 5, .2, False, True)]
    P += [B("Mirror cabinet", .5, .62, .12, w, (0, 1.55, -.24), bev=.008)]
    mir = _quad3("Mirror", (-.21, 1.27, -.177), (.21, 1.27, -.177), (.21, 1.83, -.177), (-.21, 1.83, -.177), mat("Mirror", "mirror" if state == "clean" else "mirror_cracked", kind="glossy"), [(0, 1), (1, 1), (1, 0), (0, 0)])
    return P + [mir]
for _st in ("clean", "cracked"):
    furniture("washbasin_mirror_%s" % _st, "bathroom", 320, ("box", .56, .86, .45), "A pedestal washbasin with a mirror cabinet above (its back against the wall at z = -0.3): %s." % ("clean" if _st == "clean" else "grimy, the mirror cracked"))(lambda st=_st: _washbasin(st))

# ================================================================== clutter and set dressing
TEXTURES.update({
    "shade_cream": lambda: mk.tex_fabric((214, 196, 150), seed=120), "shade_green": lambda: mk.tex_fabric((86, 112, 74), seed=121), "shade_torn": lambda: mk.tex_fabric((190, 170, 130), "torn", seed=122),
    "print_landscape": lambda: mk.tex_painting("landscape"), "print_botanical": lambda: mk.tex_painting("botanical"), "clock_ok": lambda: mk.tex_clock("ok"), "clock_broken": lambda: mk.tex_clock("broken"),
    "curtain_red": lambda: mk.tex_fabric((128, 36, 34), seed=123), "curtain_red_torn": lambda: mk.tex_fabric((128, 36, 34), "torn", seed=123),
    "curtain_green": lambda: mk.tex_fabric((74, 96, 70), seed=124), "curtain_green_torn": lambda: mk.tex_fabric((74, 96, 70), "torn", seed=124),
    "rug_red": lambda: mk.tex_rug("red"), "rug_red_worn": lambda: mk.tex_rug("red", "worn"), "rug_blue": lambda: mk.tex_rug("blue", seed=125), "rug_braided": lambda: mk.tex_rug("braided", seed=126),
    "cardboard": lambda: mk.tex_cardboard(), "cardboard_plain": lambda: mk.tex_cardboard(tape=False, seed=127),
    "can_red": lambda: mk.tex_can_label("red"), "can_green": lambda: mk.tex_can_label("green", seed=128), "can_blue": lambda: mk.tex_can_label("blue", seed=129),
    "newspaper": lambda: mk.tex_newspaper(), "papers": lambda: mk.tex_paper_scatter(),
    "blood_pool": lambda: mk.tex_blood("pool"), "blood_smear": lambda: mk.tex_blood("smear", seed=130), "blood_splatter": lambda: mk.tex_blood("splatter", seed=131), "glass_shards": lambda: mk.tex_glass_shards()})

def _flat_decal(name, tex, w, d, seed=0, y=.008):
    m = mat(name, tex, alpha=True)
    return [card(name, w, d, m, 2, 2).at((0, 0, 0), (-90, 0, 0)).at((0, 0, 0), (0, seed * 37 % 360, 0)).at((0, y, 0))]

# ------------------------------------------------------------------ lights (lit versions glow: an emissive bulb and shade)
def _bulb(on, r=.035):
    return mk.blob("Bulb", r, r * 1.3, r, Mat("Bulb", "#fff2c0" if on else "#c8c4b4", None, "glow" if on else "glossy"), 1, 6, (-40, 0, 40), .02)

def _shade(name, rt, rb, h, tex, on, open_=True):
    p_ = lathe(name, [(rb, 0), (rt, h)], 10, mat(name, tex, color="#ffe2a8" if on else "#ffffff", kind="glow" if on else "matte"), 'y', .3, True, False)
    return p_

def _table_lamp(col, state):
    brass = Mat("Brass", "#9a8040", None, "metal"); on = state == "on"
    base = lathe("Base", [(0, 0), (.08, 0), (.08, .02), (.03, .05), (.02, .32), (0, .33)], 8, brass, 'y')
    P = [base, _bulb(on).at((0, .38, 0)), _shade("Shade", .09, .16, .2, "shade_" + col if state != "broken" else "shade_torn", on).at((0, .33, 0))]
    if state == "broken":
        _all(P, r=(0, 0, 82)); _all(P, r=(0, 30, 0))
        P += _flat_decal("Glass", "glass_shards", .5, .5, 3)
        P[1] = mk.blob("Bulb broken", .03, .02, .03, Mat("Bulb", "#8a8678", None, "glossy"), 2, 5, (0,), .3).at((-.3, .02, .1))
    return P

def _floor_lamp(state):
    iron = Mat("Iron", "#2a2826", None, "metal"); on = state == "on"
    P = [lathe("Base", [(0, 0), (.16, 0), (.15, .025), (0, .03)], 8, iron, 'y'), sweep("Pole", [(0, .02, 0), (0, 1.45, 0)], .014, iron, 5, .2, False, True),
         _bulb(on).at((0, 1.5, 0)), _shade("Shade", .13, .24, .28, "shade_cream" if state != "knocked" else "shade_torn", on).at((0, 1.43, 0))]
    if state == "knocked": _all(P, r=(0, 0, 86)); _all(P, r=(0, 25, 0))
    return P

def _bare_bulb(state):
    cord = Mat("Cord", "#1a1a1a", None, "matte"); on = state == "on"; fit = Mat("Fitting", "#3a3836", None, "metal")
    P = [sweep("Cord", [(0, 0, 0), (0, -.9, 0)], .005, cord, 3, .2, False, False), lathe("Fitting", [(0, 0), (.025, 0), (.025, .05), (0, .05)], 6, fit, 'y').at((0, -.95, 0))]
    if state == "broken": P.append(lathe("Broken bulb", [(0, 0), (.03, 0), (.025, .02), (.012, .035), (0, .03)], 6, Mat("Glass", "#9aa4a8", None, "glossy"), 'y').at((0, -.98, 0)))
    else: P.append(_bulb(on, .03).at((0, -.99, 0)))
    return P

for _c in ("cream", "green"):
    for _st in ("on", "off"):
        asset("clutter/lights", "table_lamp_%s_%s" % (_c, _st), 200, ("cylinder", .16, .55), "A brass table lamp, 0.55 m, %s shade: %s." % (_c, "lit (the bulb and shade glow; add a light to the scene)" if _st == "on" else "off"))(lambda c=_c, st=_st: _table_lamp(c, st))
asset("clutter/lights", "table_lamp_broken", 220, ("none",), "A table lamp knocked to the floor: shade torn, bulb smashed, glass around it.")(lambda: _table_lamp("cream", "broken"))
for _st in ("on", "off", "knocked"):
    asset("clutter/lights", "floor_lamp_%s" % _st, 200, ("cylinder", .2, 1.7), "A standing iron floor lamp, 1.7 m: %s." % {"on": "lit", "off": "off", "knocked": "knocked over, the shade torn"}[_st])(lambda st=_st: _floor_lamp(st))
for _st in ("on", "off", "broken"):
    asset("clutter/lights", "bare_bulb_%s" % _st, 120, ("none",), "A bare bulb on a 0.9 m cord, hanging from the ceiling (pivot at the top: hang it from y = 2.8): %s." % {"on": "lit", "off": "off", "broken": "smashed, only the jagged base left"}[_st], "uniform", ground=False)(lambda st=_st: _bare_bulb(st))

# ------------------------------------------------------------------ wall pieces: prints, clock, curtains (backs at z = 0, facing +Z, pivot at the hanging point)
def _frame(kind, state, w=.6, h=.45):
    wood = mat("Frame", "furn_wood_dark"); pic = mat("Print", "print_" + kind); gl = Mat("Glass", "#c8d4d8", None, "glossy")
    P = [B("Frame top", w + .06, .04, .03, wood, (0, h / 2 + .02, 0)), B("Frame bottom", w + .06, .04, .03, wood, (0, -h / 2 - .02, 0)),
         B("Frame side", .04, h, .03, wood, (-w / 2 - .02, 0, 0), vert=True), B("Frame side", .04, h, .03, wood, (w / 2 + .02, 0, 0), vert=True)]
    P.append(_quad3("Print", (-w / 2, -h / 2, .005), (w / 2, -h / 2, .005), (w / 2, h / 2, .005), (-w / 2, h / 2, .005), pic, [(0, 1), (1, 1), (1, 0), (0, 0)]))
    if state == "crooked":
        _all(P, r=(0, 0, 11)); P += _all(_flat_decal("Glass", "glass_shards", .4, .4, 2, .0), r=(90, 0, 0), pos=(0, 0, .02))
    if state == "fallen":
        _all(P, r=(-80, 0, 0)); _all(P, r=(0, 20, 0)); _all(P, pos=(0, h / 2 + .05, .3)); P += _flat_decal("Glass", "glass_shards", .7, .7, 4)
    return P

def _clock(state):
    wood = mat("Case", "furn_wood_dark")
    rim = lathe("Rim", [(.16, 0), (.18, 0), (.18, .05), (.16, .05), (.16, 0)], 14, wood, 'z', .3, False, False).fix_winding()
    face = _planar(lathe("Face", [(0, 0), (.16, 0)], 14, mat("Face", "clock_" + ("ok" if state == "ok" else "broken")), 'z', .3, False, True), .32, axes=(0, 1))
    face.UV[:, 1] = 1 - face.UV[:, 1]
    P = [rim, face.at((0, 0, .01))]
    return P if state == "ok" else _all(P, r=(0, 0, 17))

def _curtains(col, state):
    tex = "curtain_%s%s" % (col, "_torn" if state == "torn" else ""); m = mat("Curtain", tex); rod = Mat("Rod", "#6a5a3a", None, "metal")
    P = [sweep("Rod", [(-.8, 0, .08), (.8, 0, .08)], .012, rod, 5, .2, False, True)]
    for s in (-1, 1):
        drop = 2.2 if state != "torn" else (2.2 if s < 0 else 1.3)
        c = card("Curtain", .55, drop, m, 8, 4, bend=lambda x, y: .035 * math.sin(x * 2 * math.pi / .11)).at((s * .5, -drop / 2, .1))
        P += [B("Curtain ring", .012, .04, .04, rod, (s * .5 + (k - 2) * .11, -.005, .08), bev=0) for k in range(5)]
        P.append(lathe("Finial", [(0, 0), (.02, .01), (.025, .03), (0, .05)], 4, rod, 'x').at((s * .82, 0, .08)))
        if state == "torn" and s > 0: _rot_about([c], (s * .5, 0, .1), (0, 0, -12))
        P.append(c)
    if state == "torn":
        P.append(card("Curtain fallen", .55, .9, m, 6, 4, bend=lambda x, y: .03 * math.sin(x * 50) + .04 * math.sin(y * 9)).at((0, 0, 0), (-90, 0, 0)).at((.4, -2.2, .4)))
    return P

for _k in ("landscape", "botanical"):
    for _st in ("hung", "crooked", "fallen"):
        asset("clutter/wall", "picture_%s_%s" % (_k, _st), 140, ("none",), "A framed %s print, 0.6 x 0.45 m: %s (pivot at its centre for hanging; the back at z = 0)." % (_k, {"hung": "hanging straight", "crooked": "hanging crooked, its glass cracked", "fallen": "fallen to the floor below its nail, glass scattered"}[_st]), "uniform", ground=(_st == "fallen"))(lambda k=_k, st=_st: _frame(k, st))
for _st in ("ok", "broken"):
    asset("clutter/wall", "wall_clock_%s" % _st, 170, ("none",), "A round wall clock, 0.36 m: %s." % ("ticking" if _st == "ok" else "stopped, the face cracked, hanging askew"), "uniform", ground=False)(lambda st=_st: _clock(st))
for _c in ("red", "green"):
    for _st in ("closed", "torn"):
        asset("clutter/wall", "curtains_%s_%s" % (_c, _st), 260, ("none",), "A pair of %s curtains on a 1.6 m rod, 2.2 m drop, to hang over a window (pivot at the rod, 2.5 m up): %s." % (_c, "drawn" if _st == "closed" else "torn, one side ripped short and the rag of it on the floor"), "uniform", ground=False)(lambda c=_c, st=_st: _curtains(c, st))

# ------------------------------------------------------------------ rugs
def _rug(tex, shape, state):
    m = mat("Rug", tex)
    if shape == "round":
        r = _planar(lathe("Rug", [(0, 0), (.8, 0), (.8, .012), (0, .012)], 16, m, 'y', .3, False), 1.6, axes=(0, 2)); P = [r]
    else:
        rb = card("Rug", 2.4, 1.6, m, 7, 4, thick=.01, bend=(lambda x, y: .03 * max(0, (x - .7) / .5) ** 2 * (1 if y > 0 else .3)) if state != "clean" else None).at((0, 0, 0), (-90, 0, 0))
        P = [rb]
        fr = Mat("Fringe", "#d8ccb0", None, "matte")                   # detail pass: tasselled fringe on the short ends
        for sx in (-1, 1):
            P.append(card("Fringe", 1.5, .07, fr, 1, 1).at((0, 0, 0), (-90, 90, 0)).at((sx * 1.235, .003, 0)))
    return _all(P, pos=(0, .006, 0))
asset("clutter/rugs", "rug_red", 150, ("none",), "A 2.4 x 1.6 m patterned rug, red and gold.")(lambda: _rug("rug_red", "rect", "clean"))
asset("clutter/rugs", "rug_red_worn", 150, ("none",), "The red rug, stained and worn bare, one corner kicked up.")(lambda: _rug("rug_red_worn", "rect", "worn"))
asset("clutter/rugs", "rug_blue", 150, ("none",), "A 2.4 x 1.6 m patterned rug, blue and cream.")(lambda: _rug("rug_blue", "rect", "clean"))
asset("clutter/rugs", "rug_braided_round", 110, ("none",), "A round braided rag rug, 1.6 m across.")(lambda: _rug("rug_braided", "round", "clean"))

# ------------------------------------------------------------------ boxes, crates, bottles, cans
def _cbox(state, w=.5, h=.4, d=.4):
    c = mat("Cardboard", "cardboard"); cp = mat("Cardboard", "cardboard_plain")
    if state == "closed": return [B("Box", w, h, d, c, (0, h / 2, 0), bev=.006)]
    if state == "open":
        P = [B("Box", w, h - .01, d, cp, (0, h / 2, 0), bev=.004), _quad3("Inside", (-w / 2 + .01, h - .02, -d / 2 + .01), (w / 2 - .01, h - .02, -d / 2 + .01), (w / 2 - .01, h - .02, d / 2 - .01), (-w / 2 + .01, h - .02, d / 2 - .01), Mat("Inside", "#3a2c1e", None, "matte"), [(0, 0), (1, 0), (1, 1), (0, 1)])]
        for s in (-1, 1): P.append(_rot_about([B("Flap", w, .005, d / 2, cp, (0, h, s * d / 4), bev=0)], (0, h, s * d / 2), (s * 120, 0, 0))[0])
        return P
    q = B("Box", w, h * .45, d * 1.1, cp, (0, h * .225, 0), bev=.004); q.V[:, 1] *= np.where(q.V[:, 0] > 0, .7, 1.0); return [q]
def _crate(state):
    B0 = lambda n, w_, h, d, m, pos, r=(0, 0, 0), vert=False: B(n, w_, h, d, m, pos, r, 0, vert)
    w = mat("Wood", "wood_rotten"); P = []
    if state == "closed":
        for y in (.06, .2, .34): P += [B0("Slat", .6, .1, .02, w, (0, y, s * .19)) for s in (-1, 1)] + [B0("Slat", .02, .1, .36, w, (s * .29, y, 0)) for s in (-1, 1)]
        P += [B0("Lid slat", .6, .02, .12, w, (0, .41, z)) for z in (-.13, 0, .13)] + [B0("Corner", .04, .4, .04, w, (x, .2, z), vert=True) for x in (-.27, .27) for z in (-.17, .17)]
        nail = Mat("Nail heads", "#3a3634", None, "metal")                # detail pass
        P += [B("Nail", .01, .004, .01, nail, (x, .422, z), bev=0) for x in (-.26, .26) for z in (-.13, .13)]
        P += [B("Nail", .01, .01, .004, nail, (x, y, .202), bev=0) for x in (-.27, .27) for y in (.06, .34)]
        return P
    return _wreck(_crate("closed"), 41, .35, 1.4)
def _bottles(state):
    cols = ["#3a5a2a", "#5a3a1c", "#2a3a2a", "#6a4a24"]; rng = np.random.default_rng(len(state)); P = []
    for k in range(7):
        m = Mat("Bottle", cols[k % 4], None, "glossy")
        b = lathe("Bottle %d" % (k + 1), [(0, 0), (.035, 0), (.036, .17), (.014, .22), (.012, .27), (0, .27)], 6, m, 'y')
        x, z = rng.uniform(-.25, .25, 2)
        if state == "broken" and k % 2: b.at((0, 0, 0), (0, 0, 88)); b.at((0, 0, 0), (0, rng.uniform(0, 360), 0)); b.at((x * 1.6, .035, z * 1.6))
        else: b.at((x, 0, z))
        P.append(b)
    if state == "broken": P += _flat_decal("Glass", "glass_shards", .7, .7, 5)
    return P
def _cans(state):
    rng = np.random.default_rng(5); P = []
    for k in range(6):
        m = mat("Label", ["can_red", "can_green", "can_blue"][k % 3])
        c = lathe("Can %d" % (k + 1), [(0, 0), (.037, 0), (.037, .11), (0, .11)], 7, m, 'y', 1.0)
        c.UV = np.stack([c.UV[:, 0] / c.UV[:, 0].max(), 1 - c.V[:, 1] / .11], 1)
        if state == "crushed": c.V[:, 1] *= rng.uniform(.3, .6); c.V[:, 0] *= 1.25
        x, z = rng.uniform(-.25, .25, 2)
        if k % 3 == 2: c.at((0, -.055, 0)); c.at((0, 0, 0), (90, rng.uniform(0, 180), 0)); c.at((x, .037, z))
        else: c.at((x, 0, z))
        P.append(c)
    return P
for _st in ("closed", "open", "crushed"):
    asset("clutter/containers", "cardboard_box_%s" % _st, 60, ("box", .5, .4, .4), "A cardboard box, 0.5 x 0.4 x 0.4 m: %s." % {"closed": "taped shut", "open": "open, flaps up, empty", "crushed": "stepped on and crushed"}[_st])(lambda st=_st: _cbox(st))
asset("clutter/containers", "crate_wood", 360, ("box", .6, .42, .4), "A nailed slat crate of grey, rotting wood, 0.6 m.")(lambda: _crate("closed"))
asset("clutter/containers", "crate_wood_broken", 420, ("none",), "A slat crate smashed open, slats all over the floor.")(lambda: _crate("broken"))
asset("clutter/containers", "bottles_cluster", 440, ("none",), "Seven glass bottles, green and brown, standing about.")(lambda: _bottles("standing"))
asset("clutter/containers", "bottles_broken", 450, ("none",), "Bottles knocked over and broken, glass on the floor.")(lambda: _bottles("broken"))
asset("clutter/containers", "cans_food", 270, ("none",), "A few food cans, labels red, green and blue, some on their sides.")(lambda: _cans("ok"))
asset("clutter/containers", "cans_crushed", 270, ("none",), "Crushed, flattened cans.")(lambda: _cans("crushed"))

# ------------------------------------------------------------------ trash, papers
def _trash_bag(seed, torn=False):
    m = Mat("Bag", "#18181a", None, "glossy"); P = [mk.blob("Bag", .26, .26, .24, m, seed, 8, (-55, -15, 25, 60), .2).at((0, .24, 0)), lathe("Knot", [(0, 0), (.04, 0), (.02, .08), (0, .09)], 5, m, 'y').at((0, .48, 0))]
    if torn: P += _rubble("Trash", mat("Paper", "cardboard_plain"), 4, (.4, .4), seed + 1, (.04, .1)) + _cans("crushed")[:2]
    return P
asset("clutter/trash", "trash_bag", 140, ("sphere", .27, .5), "A tied black rubbish bag, 0.5 m.")(lambda: _trash_bag(3))
asset("clutter/trash", "trash_bag_torn", 360, ("sphere", .27, .5), "A rubbish bag ripped open, rubbish spilling out.")(lambda: _trash_bag(4, True))
asset("clutter/trash", "trash_bag_pile", 420, ("box", 1.2, .7, 1.0), "A heap of black rubbish bags.")(lambda: _all(_trash_bag(5), pos=(-.3, 0, 0)) + _all(_trash_bag(6), pos=(.25, 0, .15)) + _all(_trash_bag(7), r=(0, 40, 0), pos=(0, .38, 0)))
asset("clutter/trash", "newspaper_stack", 60, ("box", .4, .2, .3), "A tied stack of old newspapers.")(lambda: [_bm(box("Newspapers", .4, .2, .3, mat("Paper", "newspaper"), .004, .4)).at((0, .1, 0)), sweep("String", [(0, .205, -.16), (0, .205, .16)], .004, Mat("String", "#c8b890", None, "matte"), 3, .2, False, False)])
asset("clutter/trash", "papers_scattered", 30, ("none",), "Loose papers scattered across 1.5 m of floor (a flat cut-out decal).")(lambda: _flat_decal("Papers", "papers", 1.5, 1.5, 2))

# ------------------------------------------------------------------ debris and decals
def _rubble_pile(kind, seed):
    m = mat("Rubble", "raw_stone" if kind == "plaster" else "brick_rubble")
    P = _rubble("Rubble", m, 14, (.6, .5), seed, (.06, .2))
    P += [mk.rock("Heap", "boulder", 1.1, .35, .9, m, seed + 50, 8, 3, .3)]
    return P
TEXTURES["brick_rubble"] = lambda: mk.tex_brick("peeling", seed=132)
asset("clutter/decals", "rubble_pile_plaster", 560, ("box", 1.2, .4, 1.0), "A heap of fallen plaster and stone, 1.2 m across.")(lambda: _rubble_pile("plaster", 50))
asset("clutter/decals", "rubble_pile_brick", 560, ("box", 1.2, .4, 1.0), "A heap of broken brick, 1.2 m across.")(lambda: _rubble_pile("brick", 51))
asset("clutter/decals", "plaster_chunks", 300, ("none",), "Plaster chunks scattered over 1.4 m of floor.")(lambda: _rubble("Plaster", mat("Plaster", "plaster_edge"), 9, (.7, .7), 52, (.04, .12)))
asset("clutter/decals", "broken_glass", 30, ("none",), "Broken glass on the floor, a 1 m cut-out decal.")(lambda: _flat_decal("Glass", "glass_shards", 1.0, 1.0, 6))
for _k, _sz, _d in (("pool", 1.4, "a dark pool of blood, 1.4 m"), ("smear", 2.0, "a smear of blood where something was dragged, 2 m"), ("splatter", 1.4, "blood spattered in drops round a splash, 1.4 m")):
    asset("clutter/decals", "blood_%s" % _k, 30, ("none",), "A flat cut-out decal: %s. Lay it on floors (or stand it against a wall)." % _d)(lambda k=_k, sz=_sz: _flat_decal("Blood", "blood_" + k, sz, sz * (.6 if k == "smear" else 1), 1))

# ================================================================== wall-mounted furniture (backs at z = 0 facing +Z; pivot at the bottom-centre of the back)
TEXTURES.update({
    "ad_drink": lambda: mk.tex_ad("drink"), "ad_drink_torn": lambda: mk.tex_ad("drink", True), "ad_motel": lambda: mk.tex_ad("motel", seed=144), "ad_motel_torn": lambda: mk.tex_ad("motel", True, seed=144),
    "ad_diner": lambda: mk.tex_ad("diner", seed=145), "ad_diner_torn": lambda: mk.tex_ad("diner", True, seed=145),
    "cork": lambda: mk.tex_cork(), "cork_torn": lambda: mk.tex_cork(True), "crosswalk": lambda: mk.tex_crosswalk(), "crosswalk_faded": lambda: mk.tex_crosswalk(True),
    "sidewalk": lambda: mk.tex_sidewalk(), "sidewalk_cracked": lambda: mk.tex_sidewalk("cracked"),
    "paint_green_iron": lambda: mk.tex_paint((44, 74, 52), .1, seed=146), "paint_green_iron_rusty": lambda: mk.tex_paint((44, 74, 52), .55, seed=147),
    "paint_black_iron": lambda: mk.tex_paint((34, 34, 36), .08, seed=148), "paint_yellow": lambda: mk.tex_paint((210, 170, 40), .1, seed=149), "paint_yellow_rusty": lambda: mk.tex_paint((190, 156, 50), .5, seed=150),
    "paint_red": lambda: mk.tex_paint((176, 34, 30), .05, seed=151), "paint_red_rusty2": lambda: mk.tex_paint((160, 44, 34), .55, seed=152), "plastic_beige": lambda: mk.tex_paint((214, 198, 166), 0, seed=153, scratches=4),
    "paint_grey": lambda: mk.tex_paint((112, 116, 120), .1, seed=154)})

def _wall_shelf(fin, state):
    w = mat("Wood", "furn_wood_" + fin); iron = Mat("Bracket", "#2a2826", None, "metal")
    P = [B("Shelf", .9, .025, .22, w, (0, .25, .11))] + [_bm(box("Bracket", .02, .18, .18, iron, 0, .2)).at((x, .16, .09)) for x in (-.33, .33)]
    rng = np.random.default_rng(3)
    items = [_books_block("Books", .3, .22, .16, (-.18, .375, .1)), lathe("Jar", [(0, 0), (.04, 0), (.04, .12), (.03, .14), (0, .14)], 6, Mat("Glass", "#6a8070", None, "glossy"), 'y').at((.2, .262, .1)),
             lathe("Jar", [(0, 0), (.035, 0), (.035, .1), (0, .1)], 6, mat("Label", "can_red"), 'y').at((.32, .262, .1))]
    if state == "stocked": return P + items
    if state == "empty": return P
    _rot_about(P[:2], (.33, .25, 0), (0, 0, 32)); P.pop(1)                      # one bracket torn out: the shelf hangs from the other
    for q in items: q.at((0, -q.V[:, 1].min(), 0)); q.at((rng.uniform(-.4, .4), 0, rng.uniform(.3, .6)))
    return P + items
for _f in ("light", "dark"):
    asset("furniture/wall_mounted", "wall_shelf_%s_stocked" % _f, 220, ("none",), "A 0.9 m %s wood wall shelf on iron brackets, with books and jars, hung 0.25 m above its pivot." % _f, "uniform", ground=False)(lambda f=_f: _wall_shelf(f, "stocked"))
    asset("furniture/wall_mounted", "wall_shelf_%s_empty" % _f, 120, ("none",), "The %s wall shelf, bare." % _f, "uniform", ground=False)(lambda f=_f: _wall_shelf(f, "empty"))
asset("furniture/wall_mounted", "wall_shelf_broken", 220, ("none",), "A wall shelf torn half off the wall, hanging from one bracket, its things fallen to the floor below (0.25 m below the pivot's shelf height... place the pivot on the floor).", "uniform", ground=False)(lambda: _wall_shelf("dark", "broken"))

def _kitchen_wall_cabinet(state):
    paint = mat("Paint", "enamel" if state == "closed" else "enamel_rusty"); knob = Mat("Knob", "#8a8a8e", None, "metal"); dark = Mat("Inside", "#2a2420", None, "matte")
    P = [B("Cabinet", .8, .7, .32, paint, (0, .35, .16))]
    doors = []
    for sgn in (-1, 1):
        d = [B("Door", .39, .66, .02, paint, (sgn * .2, .35, .33)), B("Knob", .025, .04, .025, knob, (sgn * .04, .12, .35), bev=0)]
        if state != "closed": _rot_about(d, (sgn * .395, 0, .33), (0, sgn * (95 if state == "open" else 70), 0))
        doors += d
    if state != "closed": P.append(_quad3("Inside", (-.38, .02, .31), (.38, .02, .31), (.38, .68, .31), (-.38, .68, .31), dark, [(0, 0), (1, 0), (1, 1), (0, 1)]))
    P += doors
    if state == "fallen":
        _all(P, r=(-75, 0, 0)); _all(P, r=(0, 15, 0))
        P += _rubble("Plates", mat("Porcelain", "porcelain"), 5, (.5, .5), 22, (.04, .1))
    return P
for _st in ("closed", "open", "fallen"):
    asset("furniture/wall_mounted", "kitchen_wall_cabinet_%s" % _st, 260, ("box", .8, .7, .34), "A kitchen wall cupboard, 0.8 x 0.7 m (hang its pivot about 1.45 m up): %s." % {"closed": "white, shut", "open": "grimy, both doors open, empty", "fallen": "torn off the wall and on the floor, broken plates around it"}[_st], "uniform", ground=(_st == "fallen"))(lambda st=_st: _kitchen_wall_cabinet(st))

def _coat_rack(state):
    w = mat("Wood", "furn_wood_dark"); brass = Mat("Hook", "#9a8040", None, "metal"); coat = [mat("Coat", "fabric_brown"), mat("Coat", "fabric_blue")]
    P = [B("Rail", .8, .12, .025, w, (0, 0, .0125))] + [sweep("Hook %d" % (k + 1), [(-.3 + k * .2, .02, .02), (-.3 + k * .2, .02, .07), (-.3 + k * .2, .06, .09)], .008, brass, 4, .2, False, True) for k in range(4)]
    P += [mk.blob("Coat %d" % (k + 1), .18, .45, .08, coat[k], 30 + k, 7, (-50, 0, 50), .15).at((-.3 + k * .4, -.42, .1)) for k in range(2)]
    if state == "broken":
        _rot_about(P[:5], (-.4, 0, 0), (0, 0, -28))
        P[-1] = mk.blob("Coat", .4, .06, .3, coat[1], 34, 7, (0,), .2).at((.2, -1.55, .3))
    return P
asset("furniture/wall_mounted", "coat_rack", 260, ("none",), "A wall coat rack with four brass hooks and two coats hanging (pivot on the rail: hang it about 1.6 m up).", "uniform", ground=False)(lambda: _coat_rack("ok"))
asset("furniture/wall_mounted", "coat_rack_broken", 260, ("none",), "The coat rack pulled loose at one end, a coat fallen to the floor below.", "uniform", ground=False)(lambda: _coat_rack("broken"))

def _wall_phone(state):
    pl = mat("Plastic", "plastic_beige"); cord = Mat("Cord", "#cbb894", None, "matte"); dial = Mat("Dial", "#3a3836", None, "matte")
    P = [B("Phone body", .16, .22, .07, pl, (0, 0, .035), bev=.015), lathe("Dial", [(0, 0), (.045, 0), (.045, .008), (0, .01)], 10, dial, 'z').at((0, -.03, .07))]
    if state == "ok":
        P += [B("Receiver", .05, .22, .05, pl, (-.11, 0, .06), bev=.015)]
        P.append(sweep("Cord", [(-.11, -.11, .06), (-.13, -.18, .06), (-.1, -.25, .05), (-.06, -.16, .05), (0, -.11, .04)], .006, cord, 4, .2, False, False))
    else:
        P += [B("Receiver", .05, .22, .05, pl, (-.05, -.85, .1), (0, 0, 70), .015)]
        P.append(sweep("Cord", [(0, -.11, .04), (-.05, -.3, .06), (.03, -.5, .05), (-.04, -.7, .07), (-.05, -.82, .1)], .006, cord, 4, .2, False, False))
    return P
asset("furniture/wall_mounted", "wall_phone", 180, ("none",), "A beige rotary wall telephone, receiver on its hook (hang about 1.4 m up).", "uniform", ground=False)(lambda: _wall_phone("ok"))
asset("furniture/wall_mounted", "wall_phone_off_hook", 180, ("none",), "The wall telephone with its receiver dangling off the hook on its cord.", "uniform", ground=False)(lambda: _wall_phone("off"))

def _sconce(state):
    brass = Mat("Brass", "#9a8040", None, "metal"); on = state == "on"
    P = [B("Plate", .1, .16, .02, brass, (0, 0, .01), bev=.005), sweep("Arm", [(0, 0, .02), (0, .03, .1), (0, .08, .12)], .01, brass, 5, .2, False, True)]
    if state == "broken":
        P.append(lathe("Shade broken", [(.03, 0), (.08, .05), (.06, .07), (.03, .02)], 8, Mat("Glass", "#c8c0a8", None, "glossy"), 'y', .2, False, False).at((0, .08, .12)))
        return P + _all(_flat_decal("Glass", "glass_shards", .4, .4, 7), pos=(0, -1.6, .25))
    P.append(_bulb(on, .025).at((0, .11, .12)))
    P.append(lathe("Shade", [(.03, 0), (.08, .1), (.075, .11)], 8, Mat("Shade", "#ffe6b4" if on else "#d8d0b8", None, "glow" if on else "glossy"), 'y', .2, False, False).at((0, .08, .12)))
    return P
for _st in ("on", "off", "broken"):
    asset("furniture/wall_mounted", "wall_sconce_%s" % _st, 140, ("none",), "A brass wall lamp with a glass shade (hang about 1.7 m up): %s." % {"on": "lit (it glows; add a light)", "off": "off", "broken": "the shade smashed, glass on the floor 1.6 m below"}[_st], "uniform", ground=False)(lambda st=_st: _sconce(st))

def _notice_board(state):
    w = mat("Frame", "furn_wood_dark"); board = mat("Cork", "cork" if state == "ok" else "cork_torn")
    P = [B("Frame top", 1.0, .04, .03, w, (0, .35, .015)), B("Frame bottom", 1.0, .04, .03, w, (0, -.35, .015)), B("Frame side", .04, .66, .03, w, (-.48, 0, .015), vert=True), B("Frame side", .04, .66, .03, w, (.48, 0, .015), vert=True)]
    P.append(_quad3("Board", (-.46, -.33, .01), (.46, -.33, .01), (.46, .33, .01), (-.46, .33, .01), board, [(0, 1), (1, 1), (1, 0), (0, 0)]))
    if state != "ok": _all(P, r=(0, 0, -7)); P += _all(_flat_decal("Papers", "papers", .8, .8, 3), pos=(0, -1.5, .3))
    return P
asset("furniture/wall_mounted", "notice_board", 140, ("none",), "A 1.0 x 0.7 m cork notice board with pinned notes (blank lines, no words; hang its centre about 1.5 m up).", "uniform", ground=False)(lambda: _notice_board("ok"))
asset("furniture/wall_mounted", "notice_board_torn", 160, ("none",), "The notice board hanging crooked, notes torn down and scattered on the floor below.", "uniform", ground=False)(lambda: _notice_board("torn"))

# ================================================================== street decor
def _street_lamp(state):
    iron = mat("Iron", "paint_black_iron" if state in ("on", "off") else "steel_rusty"); on = state == "on"
    H = 5.5
    P = [lathe("Base", [(0, 0), (.2, 0), (.18, .3), (.1, .42), (0, .45)], 8, iron, 'y'), sweep("Pole", [(0, .4, 0), (0, H, 0)], [.07, .045], iron, 6, .4, False, True),
         sweep("Arm", [(0, H - .1, 0), (.3, H + .12, 0), (.85, H + .1, 0)], .035, iron, 5, .4, False, True),
         _bm(box("Lamp head", .5, .14, .28, iron, .02, .3)).at((.95, H + .06, 0)),
         _quad3("Lens", (.72, H - .015, -.12), (1.18, H - .015, -.12), (1.18, H - .015, .12), (.72, H - .015, .12), Mat("Lens", "#fff0c4" if on else "#8a8a80", None, "glow" if on else "glossy"), [(0, 0), (1, 0), (1, 1), (0, 1)])]
    P[-1].F = P[-1].F[:, ::-1]
    if state == "bent": _rot_about(P[1:], (0, 1.1, 0), (0, 0, -24))
    if state == "knocked": _rot_about(P, (0, 0, 0), (0, 0, -86)); P += _flat_decal("Glass", "glass_shards", .8, .8, 8)
    return P
for _st in ("on", "off", "bent", "knocked"):
    asset("outdoor/street", "street_lamp_%s" % _st, 300, ("cylinder", .2, 5.6), "A 5.5 m black iron street lamp with an arm and a lamp head: %s." % {"on": "lit (the lens glows; add a light)", "off": "dark", "bent": "rusting, the pole bent over by a crash", "knocked": "knocked flat, glass from its lens on the road"}[_st])(lambda st=_st: _street_lamp(st))

def _bench(col, state):
    wood = mat("Slats", "furn_wood_light" if state == "ok" else "wood_rotten"); iron = mat("Iron", "paint_%s_iron" % col if state == "ok" else "paint_green_iron_rusty")
    P = []
    for x in (-.75, .75):
        P.append(sweep("Frame", [(x, 0, .22), (x, .44, .2), (x, .44, -.2), (x, .9, -.28)], .025, iron, 4, .3, False, True))
        P.append(sweep("Leg", [(x, 0, -.2), (x, .44, -.18)], .025, iron, 4, .3, False, True))
    gone = {1, 4} if state == "broken" else set()
    for k, z in enumerate((-.15, -.05, .05, .15)):
        if k in gone: continue
        P.append(B("Seat slat %d" % (k + 1), 1.7, .03, .08, wood, (0, .46, z), bev=.006))
    for k, y in enumerate((.62, .76)):
        if k + 4 in gone: continue
        P.append(B("Back slat %d" % (k + 1), 1.7, .1, .03, wood, (0, y, -.23 - (y - .62) * .1), (-12, 0, 0), .006))
    if state == "broken":
        rng = np.random.default_rng(6)
        for k in range(2): P.append(B("Slat on the ground", .9, .03, .08, wood, (rng.uniform(-.6, .6), .015, rng.uniform(.4, .7)), (0, rng.uniform(-30, 30), 0), .006))
        _rot_about(P, (-.75, 0, 0), (0, 0, 5))
    return P
for _c in ("green", "black"):
    asset("outdoor/street", "bench_%s" % _c, 340, ("box", 1.7, .9, .5), "A park bench, 1.7 m, wooden slats on %s cast-iron ends." % _c)(lambda c=_c: _bench(c, "ok"))
asset("outdoor/street", "bench_broken", 340, ("box", 1.7, .9, .7), "A park bench gone grey and rusty: slats missing, two on the ground, leaning.")(lambda: _bench("green", "broken"))

def _billboard(kind, torn):
    steel = mat("Steel", "steel_rusty" if torn else "steel"); face = mat("Advert", "ad_%s%s" % (kind, "_torn" if torn else ""))
    W, H = 6.0, 3.0; y0 = 3.0
    P = [_bm(box("Post", .25, y0 + H, .25, steel, 0, .5), .5, True).at((x, (y0 + H) / 2, 0)) for x in (-2, 2)]
    P += [_bm(box("Board back", W + .2, H + .2, .1, steel, 0, .5)).at((0, y0 + H / 2, 0)), _quad3("Advert", (-W / 2, y0, .055), (W / 2, y0, .055), (W / 2, y0 + H, .055), (-W / 2, y0 + H, .055), face, [(0, 1), (1, 1), (1, 0), (0, 0)])]
    P += [_bm(box("Ladder rail", .03, y0 - .5, .03, steel, 0, .3), .3, True).at((-2.0 + s_ * .22, .4 + (y0 - .5) / 2, .3)) for s_ in (-1, 1)]       # detail pass: service ladder
    P += [_bm(box("Ladder rung", .44, .025, .025, steel, 0, .3)).at((-2.0, y, .3)) for y in np.arange(.6, y0 - .2, .45)]
    P += [_bm(box("Lamp hood", .3, .08, .2, steel, 0, .3)).at((x, y0 - .08, 1.25)) for x in (-1.5, 1.5)]
    P += [_bm(box("Catwalk", W, .05, .6, steel, 0, .5)).at((0, y0 - .1, .35))] + [sweep("Lamp arm", [(x, y0 - .1, .3), (x, y0 - .3, 1.0), (x, y0 - .1, 1.2)], .02, steel, 4, .3, False, True) for x in (-1.5, 1.5)]
    return P
for _k in ("drink", "motel", "diner"):
    asset("outdoor/street", "billboard_%s" % _k, 360, ("box", 6.2, 6.0, .3), "A 6 x 3 m roadside billboard on two posts, 3 m up, made-up '%s' advert (placeholder copy, no real brand)." % {"drink": "ICE COLD SODA", "motel": "MOTEL VACANCY", "diner": "EAT, OPEN 24 HRS"}[_k])(lambda k=_k: _billboard(k, False))
asset("outdoor/street", "billboard_torn", 360, ("box", 6.2, 6.0, .3), "A billboard left for years: the advert peeling off in strips, the frame rusting.")(lambda: _billboard("motel", True))

def _poster_pillar(torn):
    m = mat("Posters", "ad_diner_torn" if torn else "ad_drink"); cap = mat("Cap", "paint_green_iron" if not torn else "paint_green_iron_rusty")
    col = lathe("Pillar", [(0, 0), (.45, 0), (.45, 2.4), (0, 2.4)], 12, m, 'y', 1.0, False)
    col.UV = np.stack([np.arange(len(col.V)) * 0 + (np.arctan2(col.V[:, 2], col.V[:, 0]) / math.pi + 1) * 1.0, 1 - col.V[:, 1] / 2.4], 1)
    return [col, lathe("Cap", [(0, 2.4), (.52, 2.4), (.5, 2.55), (.2, 2.75), (0, 2.8)], 12, cap, 'y'), lathe("Plinth", [(0, 0), (.5, 0), (.5, .2), (0, .2)], 12, cap, 'y')]
asset("outdoor/street", "poster_pillar", 260, ("cylinder", .5, 2.8), "A round advertising pillar, 2.8 m, pasted with posters.")(lambda: _poster_pillar(False))
asset("outdoor/street", "poster_pillar_torn", 260, ("cylinder", .5, 2.8), "The advertising pillar, its posters peeling and torn.")(lambda: _poster_pillar(True))

def _bus_shelter(state):
    steel = mat("Steel", "paint_grey" if state == "ok" else "steel_rusty"); gl = mat("Glass", "glass_clean" if state == "ok" else "glass_dirty", alpha="blend"); ad = mat("Advert", "ad_drink" if state == "ok" else "ad_drink_torn")
    W, D, H = 3.0, 1.3, 2.4
    P = [_bm(box("Post", .08, H, .08, steel, 0, .5), .5, True).at((x, H / 2, z)) for x in (-W / 2, W / 2) for z in (-D / 2, D / 2)]
    P.append(_bm(box("Roof", W + .2, .08, D + .2, steel, 0, .5)).at((0, H + .04, 0)))
    if state == "ok": P.append(_quad3("Back glass", (-W / 2, .2, -D / 2), (W / 2, .2, -D / 2), (W / 2, H - .1, -D / 2), (-W / 2, H - .1, -D / 2), gl, [(0, 1), (1, 1), (1, 0), (0, 0)]))
    else:
        for k, (x0, x1) in enumerate(((-W / 2, -.3), (.4, W / 2))):
            P.append(_quad3("Back glass", (x0, .2, -D / 2), (x1, .2, -D / 2), (x1, .9 + k * .5, -D / 2), (x0, 1.2 - k * .3, -D / 2), gl, [(0, 1), (1, 1), (1, .4), (0, .3)]))
        P += _all(_flat_decal("Glass", "glass_shards", 1.6, 1.0, 9), pos=(0, 0, -.1))
    P.append(_quad3("Advert", (W / 2 + .01, .3, -D / 2 + .1), (W / 2 + .01, .3, D / 2 - .1), (W / 2 + .01, 2.0, D / 2 - .1), (W / 2 + .01, 2.0, -D / 2 + .1), ad, [(0, 1), (1, 1), (1, 0), (0, 0)]))
    P.append(_quad3("Advert back", (W / 2 - .01, .3, D / 2 - .1), (W / 2 - .01, .3, -D / 2 + .1), (W / 2 - .01, 2.0, -D / 2 + .1), (W / 2 - .01, 2.0, D / 2 - .1), ad, [(0, 1), (1, 1), (1, 0), (0, 0)]))
    P += [B("Seat", 2.0, .04, .35, mat("Seat", "steel" if state == "ok" else "steel_rusty"), (0, .45, -D / 2 + .25))] + [B("Seat leg", .04, .45, .04, steel, (x, .225, -D / 2 + .25)) for x in (-.9, .9)]
    return P
asset("outdoor/street", "bus_shelter", 380, ("box", 3.2, 2.5, 1.5), "A bus shelter, 3 m: steel frame, glass back, bench, an advert panel at one end.")(lambda: _bus_shelter("ok"))
asset("outdoor/street", "bus_shelter_smashed", 420, ("box", 3.2, 2.5, 1.5), "The bus shelter rusting, its glass smashed out (glass on the ground), the advert peeling.")(lambda: _bus_shelter("smashed"))

def _crosswalk(faded):
    m = mat("Crosswalk", "crosswalk_faded" if faded else "crosswalk", alpha=True)
    q = _quad3("Crosswalk", (0, .026, -RW / 2), (3.0, .026, -RW / 2), (3.0, .026, RW / 2), (0, .026, RW / 2), m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    q.F = q.F[:, ::-1]
    stop = [_quad3("Stop line", (-.5, .026, -RW / 2), (-.1, .026, -RW / 2), (-.1, .026, 0), (-.5, .026, 0), Mat("Paint", "#d8d6cc" if not faded else "#8a8880", None, "matte"), [(0, 0), (1, 0), (1, 1), (0, 1)])]
    stop[0].F = stop[0].F[:, ::-1]
    return [q] + stop
asset("roads", "crosswalk", 10, ("none",), "Zebra crossing stripes 3 m wide across the full 7.2 m road, with a stop line: lay over any road piece (its pivot at the road's centre line, stripes running along +X).", "none", ground=False)(lambda: _crosswalk(False))
asset("roads", "crosswalk_faded", 10, ("none",), "The zebra crossing, worn half away.", "none", ground=False)(lambda: _crosswalk(True))

def _sidewalk(state, corner=False):
    m = mat("Pavement", "sidewalk" if state == "intact" else "sidewalk_cracked"); conc = mat("Concrete", "ground_concrete")
    P = []
    if state == "broken":
        rng = np.random.default_rng(3)
        for k in range(2):
            slab = _bm(box("Slab", 1.0, .1, 2.0, m, .01, 1.0)).at((.5 + k, .05, -1.0))
            if k == 1: _rot_about([slab], (1.0, .1, -1.0), (0, 0, -9)); _rot_about([slab], (1.0, .1, -1.0), (6, 0, 0))
            P.append(slab)
        P += _all(_cards("Weeds", "grass_dry", .4, .3, 2, 6, 3), pos=(1.0, .1, -1.4))
    else:
        top = B("Pavement", 2.0, .1, 2.0, m, (1.0, .05, -1.0), bev=.01)
        top.UV = np.stack([top.V[:, 0], top.V[:, 2]], 1) if True else top.UV
        P.append(top)
    P.append(B("Curb", 2.0, .18, .2, conc, (1.0, .07, .1), bev=.012))
    if corner:
        P.append(B("Curb", .2, .18, 2.0, conc, (2.1, .07, -1.0), bev=.012))
    return P
asset("roads", "sidewalk_2m", 120, ("box", 2.0, .16, 2.2), "A 2 x 2 m concrete pavement section with its curb along the road side (+Z). Chain along +X beside a road.", "length")(lambda: _sidewalk("intact"))
asset("roads", "sidewalk_2m_cracked", 120, ("box", 2.0, .16, 2.2), "The pavement cracked and stained, weeds in the joints.", "length")(lambda: _sidewalk("cracked"))
asset("roads", "sidewalk_2m_broken", 220, ("box", 2.0, .25, 2.2), "The pavement broken: one slab heaved up by roots, dry weeds.", "length")(lambda: _sidewalk("broken"))
asset("roads", "sidewalk_corner", 160, ("box", 2.2, .16, 2.2), "A pavement corner: curbs on two sides, for a street corner.")(lambda: _sidewalk("intact", True))

def _traffic_light(state):
    pole_m = mat("Pole", "paint_grey" if state != "knocked" else "steel_rusty"); housing = mat("Housing", "paint_yellow" if state in ("red", "green") else "paint_yellow_rusty")
    H = 3.2
    P = [sweep("Pole", [(0, 0, 0), (0, H, 0)], .07, pole_m, 6, .4, False, True), lathe("Base", [(0, 0), (.16, 0), (.12, .15), (0, .16)], 8, pole_m, 'y'),
         _bm(box("Housing", .34, .95, .26, housing, .02, .3)).at((0, H + .45, .05))]
    for k, (col, lit_) in enumerate((("#d0201a", state == "red"), ("#e0a020", False), ("#20c060", state == "green"))):
        y = H + .76 - k * .31
        lens = lathe("Lamp %d" % (k + 1), [(0, 0), (.11, 0), (.1, .02), (0, .03)], 10, Mat("Lens %d" % (k + 1), col if lit_ else "#2a2a28", None, "glow" if lit_ else "glossy"), 'z')
        P += [lens.at((0, y, .185)), _bm(box("Visor", .26, .02, .12, housing, 0, .2)).at((0, y + .13, .23))]
    if state == "knocked": _rot_about(P, (0, 0, 0), (0, 0, 84)); _all(P, r=(0, 20, 0))
    return P
for _st in ("red", "green", "dead", "knocked"):
    asset("outdoor/street", "traffic_light_%s" % _st, 340, ("cylinder", .16, 4.2), "A traffic light on a 3.2 m pole, three lamps facing +Z: %s." % {"red": "showing red (glowing)", "green": "showing green (glowing)", "dead": "dead: no power, housing faded and rusty", "knocked": "knocked flat, rusting"}[_st])(lambda st=_st: _traffic_light(st))

def _hydrant(state):
    m = mat("Paint", "paint_red" if state == "ok" else "paint_red_rusty2")
    P = [lathe("Hydrant", [(0, 0), (.16, 0), (.15, .06), (.11, .1), (.11, .55), (.13, .58), (.09, .68), (.04, .75), (0, .76)], 8, m, 'y')]
    for s in (-1, 1): P.append(lathe("Outlet", [(0, 0), (.05, 0), (.05, .1), (0, .1)], 6, m, 'x').at((0, 0, 0), (0, 0 if s > 0 else 180, 0)).at((s * .16, .45, 0)))
    if state == "broken":
        _rot_about(P, (0, 0, 0), (0, 0, 80)); P += _all(_flat_decal("Water", "blood_pool", 1.2, 1.2, 2), pos=(0, 0, 0))
        P[-1].mat = Mat("Puddle", "#2a3036", None, "glossy")
    return P
asset("outdoor/street", "fire_hydrant", 220, ("cylinder", .16, .76), "A red fire hydrant, 0.76 m.")(lambda: _hydrant("ok"))
asset("outdoor/street", "fire_hydrant_broken", 220, ("none",), "A fire hydrant knocked off its base, rusting, lying in a dark puddle.")(lambda: _hydrant("broken"))

def _street_bin(state):
    m = mat("Bin", "paint_green_iron" if state == "ok" else "paint_green_iron_rusty")
    P = [lathe("Bin", [(0, 0), (.24, 0), (.27, .85), (.25, .9), (0, .9)], 10, m, 'y'), lathe("Lid", [(0, 0), (.28, 0), (.27, .05), (.12, .12), (0, .13)], 10, m, 'y').at((0, .9, 0))]
    if state == "knocked":
        _rot_about(P[:1], (0, 0, 0), (0, 0, 90)); P[1].at((0, -.9, 0)); P[1].at((0, 0, 0), (0, 0, 120)); P[1].at((-.6, .15, .5))
        P += _trash_bag(9, True)[2:]
    return P
asset("outdoor/street", "street_bin", 180, ("cylinder", .28, 1.0), "A green metal street litter bin with a domed lid, 1 m.")(lambda: _street_bin("ok"))
asset("outdoor/street", "street_bin_knocked", 380, ("none",), "A street bin knocked over, lid off, rubbish spilled.")(lambda: _street_bin("knocked"))

# ================================================================== mock buildings (cosmetic, no interiors): pivot at the base centre, front faces +Z
def _q(name, pts, uv, m, out):
    """A quad whose winding faces the 'out' direction."""
    P = np.asarray(pts, float); n = np.cross(P[1] - P[0], P[2] - P[0])
    q = Part(name, P, [(0, 1, 2), (0, 2, 3)], uv, m, False)
    if np.dot(n, out) < 0: q.F = q.F[:, ::-1]
    return q

def fbox(name, x0, x1, y0, y1, z0, z1, m, us=6.0, vs=6.4, top=None, sides="nsew"):
    """A building mass: facade quads (u along the face / us, v up the face / vs, so one texture spans us x vs metres) and an optional roof."""
    P = []
    def uv(a0, a1): return [(a0 / us, 1), (a1 / us, 1), (a1 / us, 1 - (y1 - y0) / vs), (a0 / us, 1 - (y1 - y0) / vs)]
    if "s" in sides: P.append(_q(name, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], uv(0, x1 - x0), m, (0, 0, 1)))
    if "n" in sides: P.append(_q(name, [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], uv(0, x1 - x0), m, (0, 0, -1)))
    if "e" in sides: P.append(_q(name, [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], uv(0, z1 - z0), m, (1, 0, 0)))
    if "w" in sides: P.append(_q(name, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], uv(0, z1 - z0), m, (-1, 0, 0)))
    if top is not None:
        P.append(_q(name + " roof", [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], [(x0 / 4, z1 / 4), (x1 / 4, z1 / 4), (x1 / 4, z0 / 4), (x0 / 4, z0 / 4)], top, (0, 1, 0)))
    H = y1 - y0
    if H >= 2.4 and DETAIL_TRIM:                                    # detail pass: cornice, plinth, string courses, downpipes
        w, d, cx, cz = x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
        P.append(B(name + " cornice", w + .24, .2, d + .24, TRIM, (cx, y1 - .06, cz), bev=0))
        if y0 < .05: P.append(B(name + " plinth", w + .08, .45, d + .08, PLINTH, (cx, y0 + .225, cz), bev=0))
        y = y0 + 6.4
        while y < y1 - 1.5:
            P.append(B(name + " string course", w + .08, .12, d + .08, TRIM, (cx, y, cz), bev=0)); y += 6.4
        if y1 < 14 and "s" in sides and w > 3:
            for x in (x0 + .14, x1 - .14):
                P.append(sweep(name + " downpipe", [(x, y0 + .05, z1 + .1), (x, y1 - .25, z1 + .1), (x, y1 - .1, z1 + .02)], .045, PIPE, 4, .3, False, True))
    return P
DETAIL_TRIM = True
TRIM = Mat("Trim", "#a8a296", None, "matte"); PLINTH = Mat("Plinth", "#55524c", None, "matte"); PIPE = Mat("Downpipe", "#6a6c6e", None, "metal")

def _gable(name, x0, x1, z0, z1, y, rise, roof, wall, over=.4, axis="x", us=6.0, vs=6.4):
    """A pitched roof (ridge along x or z) with its gable-end triangles; both roof faces two-sided."""
    P = []
    if axis == "x":
        zm = (z0 + z1) / 2; L = math.hypot(rise, (z1 - z0) / 2 + over)
        for zz, sgn in ((z1 + over, 1), (z0 - over, -1)):
            pts = [(x0 - over, y - over * rise / ((z1 - z0) / 2), zz), (x1 + over, y - over * rise / ((z1 - z0) / 2), zz), (x1 + over, y + rise, zm), (x0 - over, y + rise, zm)]
            uvq = [(0, L / 3), ((x1 - x0 + 2 * over) / 3, L / 3), ((x1 - x0 + 2 * over) / 3, 0), (0, 0)]
            P += [_q(name, pts, uvq, roof, (0, 1, sgn)), _q(name + " under", pts, uvq, roof, (0, -1, -sgn))]
        for xx, sgn in ((x0, -1), (x1, 1)):
            t = Part(name + " gable", [(xx, y, z0), (xx, y, z1), (xx, y + rise, zm)], [(0, 1, 2)], [(z0 / us, 1), (z1 / us, 1), (zm / us, 1 - rise / vs)], wall, False)
            if np.dot(np.cross(t.V[1] - t.V[0], t.V[2] - t.V[0]), (sgn, 0, 0)) < 0: t.F = t.F[:, ::-1]
            P.append(t)
    else:
        P = _gable(name, z0, z1, x0, x1, y, rise, roof, wall, over, "x", us, vs)
        for p in P: p.V = p.V[:, [2, 1, 0]]; p.F = p.F[:, ::-1]
    return P

def _rooftop(x0, x1, z0, z1, y, seed, tank=False, ac=2, parapet=.6, pm=None):
    rng = np.random.default_rng(seed); P = []
    metal = Mat("Rooftop units", "#8a8c8a", None, "metal")
    if parapet and pm is not None:
        P += fbox("Parapet", x0, x1, y, y + parapet, z0, z1, pm, 6, 6.4) + fbox("Parapet inner", x0 + .25, x1 - .25, y, y + parapet, z0 + .25, z1 - .25, pm, 6, 6.4)
        for p in P[-4:]: p.F = p.F[:, ::-1]
        P += [_q("Parapet cap", [(x0, y + parapet, z1), (x1, y + parapet, z1), (x1, y + parapet, z0), (x0, y + parapet, z0)], [(0, 0), (1, 0), (1, 1), (0, 1)], Mat("Cap", "#6a6a66", None, "matte"), (0, 1, 0))]
    for k in range(ac):
        P.append(B("AC unit", rng.uniform(1.2, 2.0), rng.uniform(.8, 1.2), rng.uniform(1.0, 1.6), metal, (rng.uniform(x0 + 2, x1 - 2), y + .5, rng.uniform(z0 + 2, z1 - 2)), (0, rng.uniform(0, 90), 0), 0))
    P.append(B("Stair hut", 2.4, 2.4, 2.4, Mat("Hut", "#7c7a74", None, "matte"), (x0 + 2.0, y + 1.2, z0 + 2.0), bev=0))
    if tank:
        wood = mat("Tank", "wood_rotten"); tx_, tz_ = x1 - 3.0, z0 + 3.0
        P += [sweep("Tank leg", [(tx_ + dx, y, tz_ + dz), (tx_ + dx, y + 2.2, tz_ + dz)], .08, metal, 4, .3, False, True) for dx in (-1, 1) for dz in (-1, 1)]
        P += [lathe("Water tank", [(0, 0), (1.5, 0), (1.45, 2.6), (1.55, 2.6), (.4, 3.6), (0, 3.7)], 10, wood, 'y').at((tx_, y + 2.2, tz_))]
    return P

def _awning(x0, x1, y, z, m, depth=1.4):
    return [_q("Awning", [(x0, y, z), (x1, y, z), (x1, y - .6, z + depth), (x0, y - .6, z + depth)], [(0, 0), ((x1 - x0) / 2, 0), ((x1 - x0) / 2, 1), (0, 1)], m, (0, 1, .5)),
            _q("Awning under", [(x0, y, z), (x1, y, z), (x1, y - .6, z + depth), (x0, y - .6, z + depth)], [(0, 0), ((x1 - x0) / 2, 0), ((x1 - x0) / 2, 1), (0, 1)], m, (0, -1, -.5))]

def _fac(key, fn):
    TEXTURES[key] = fn
    return mat("Facade", key)

TEXTURES.update({
    "roof_tar": lambda: mk.tex_tar_roof(), "roof_tin_red": lambda: mk.tex_corrugated((150, 50, 36), .5, seed=200), "roof_tin_grey": lambda: mk.tex_corrugated((140, 144, 146), .25, seed=201),
    "roof_tin_green": lambda: mk.tex_corrugated((60, 96, 70), .2, seed=202), "shingle_brown": lambda: mk.tex_shingles((96, 70, 54), seed=203), "shingle_grey": lambda: mk.tex_shingles((84, 84, 88), seed=204),
    "shingle_black": lambda: mk.tex_shingles((50, 50, 54), seed=205), "shingle_green": lambda: mk.tex_shingles((60, 84, 66), seed=206), "shingle_red_worn": lambda: mk.tex_shingles((130, 60, 48), "worn", seed=207),
    "shingle_brown_worn": lambda: mk.tex_shingles((96, 70, 54), "worn", seed=208), "stone_grey": lambda: mk.tex_stone_wall((140, 132, 118), seed=209),
    "garage_white": lambda: mk.tex_garage_door((214, 210, 200)), "garage_brown": lambda: mk.tex_garage_door((120, 90, 64), seed=210), "garage_rusty": lambda: mk.tex_garage_door((120, 126, 130), seed=211, rust=True),
    "scaffold_net": lambda: mk.tex_scaffold_net(), "hoarding_blue": lambda: mk.tex_hoarding(), "hoarding_green": lambda: mk.tex_hoarding((60, 100, 64), seed=212),
    "veh_yellow": lambda: mk.tex_vehicle_paint((214, 168, 30), seed=213), "veh_orange": lambda: mk.tex_vehicle_paint((214, 110, 30), seed=214), "veh_yellow_rusty": lambda: mk.tex_vehicle_paint((190, 150, 40), .5, .55, seed=215),
    "veh_white": lambda: mk.tex_vehicle_paint((212, 210, 204), .35, seed=216, stripe=(170, 40, 34)), "veh_red": lambda: mk.tex_vehicle_paint((150, 34, 30), .3, seed=217), "veh_blue": lambda: mk.tex_vehicle_paint((50, 76, 120), .3, .15, seed=218),
    "dirt_pad": lambda: mk.tex_ground("mud", 64, 219), "lattice_yellow": lambda: _lattice((214, 168, 30)), "lattice_rusty": lambda: _lattice((140, 84, 44)),
    "lumber": lambda: mk.tex_planks("light", seed=220), "concrete_bare": lambda: mk.tex_facade("concrete", (150, 150, 146), "none", seed=221)})

def _lattice(col):
    from PIL import ImageDraw
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x in (0, 63): d.line([(x, 0), (x, 63)], fill=col + (255,), width=4)
    d.line([(0, 0), (63, 63)], fill=col + (255,), width=3); d.line([(0, 63), (63, 31)], fill=col + (255,), width=3)
    d.line([(0, 0), (63, 0)], fill=col + (255,), width=3); d.line([(0, 32), (63, 32)], fill=col + (255,), width=2)
    return im

# ------------------------------------------------------------------ downtown
DT = {  # key: (wall, color, win, wear, floors, w, d, shop, sign, roof extras, note)
    "downtown_brick_shops":   ("brick", (150, 66, 48), "punched", "clean", 3, 12, 12, (60, 30, 24), (150, 40, 34), dict(ac=2), "A three-storey red-brick block with two shops under an awning."),
    "downtown_stucco_tower":  ("stucco", (210, 196, 160), "tall", "worn", 6, 12, 14, (50, 46, 40), (40, 70, 110), dict(tank=True, ac=1), "A six-storey cream stucco building, tall windows, a wooden water tank on the roof."),
    "downtown_narrow_shop":   ("brick", (100, 70, 54), "pair", "worn", 2, 6, 10, (40, 60, 52), (210, 170, 40), dict(ac=1), "A narrow two-storey brown-brick shop with a big blank sign."),
    "downtown_office_block":  ("concrete", (156, 156, 150), "ribbon", "clean", 9, 18, 16, (40, 40, 44), (60, 60, 64), dict(ac=4), "A nine-storey grey concrete office block with ribbon windows."),
    "downtown_corner_hotel":  ("stucco", (96, 128, 108), "shutters", "worn", 7, 14, 14, (36, 34, 32), (120, 30, 30), dict(tank=True, ac=2, sign=True), "A seven-storey green corner hotel with shutters and a tall blank vertical sign."),
    "downtown_abandoned":     ("brick", (110, 60, 44), "punched", "boarded", 4, 10, 12, (50, 46, 42), (70, 64, 60), dict(ac=0), "A four-storey dark-brick block, boarded up, its shopfronts smashed and boarded."),
    "downtown_stone_bank":    ("stone", (176, 168, 150), "tall", "clean", 4, 16, 14, None, None, dict(ac=2, columns=True), "A four-storey pale stone building with a columned front and steps (no shops)."),
}
def _downtown(key):
    wall, col, win, wear, fl, W, D, shopcol, sign, ex, note = DT[key]
    FH = 3.2; GH = 4.0 if shopcol is not None or ex.get("columns") else 3.2
    fm = _fac("fac_" + key, lambda: mk.tex_facade(wall, col, win, wear, .15, seed=zlib.crc32(key.encode()) % 997))
    x0, x1, z0, z1 = -W / 2, W / 2, -D / 2, D / 2; H = GH + (fl - 1) * FH
    P = fbox("Upper floors", x0, x1, GH, H, z0, z1, fm, 6, 2 * FH, mat("Roof", "roof_tar"))
    if shopcol is not None:
        sm = _fac("shop_" + key, lambda: mk.tex_shopfront(shopcol, sign, "boarded" if wear == "boarded" else wear, seed=zlib.crc32(key.encode()) % 991))
        P += fbox("Shopfronts", x0, x1, 0, GH, z0, z1, sm, 6, GH, None, "se")
        P += fbox("Ground floor", x0, x1, 0, GH, z0, z1, fm, 6, 2 * FH, None, "nw")
        P += _awning(x0 + .5, x1 - .5, GH - .3, z1, Mat("Awning", "#%02x%02x%02x" % tuple(int(c * .9) for c in sign), None, "matte"))
    else:
        P += fbox("Ground floor", x0, x1, 0, GH, z0, z1, fm, 6, 2 * FH)
    stone = Mat("Cornice", "#%02x%02x%02x" % tuple(min(255, int(c * .8 + 40)) for c in col), None, "matte")
    P.append(B("Cornice", W + .6, .5, D + .6, stone, (0, H + .1, 0), bev=0))
    P.append(B("Floor band", W + .2, .25, D + .2, stone, (0, GH, 0), bev=0))
    P += _rooftop(x0, x1, z0, z1, H + .35, zlib.crc32(key.encode()) % 89, ex.get("tank", False), ex.get("ac", 2), .5, None)
    if ex.get("sign"):
        P.append(B("Vertical sign", .4, 6.0, 1.2, Mat("Sign", "#a02a24", None, "glossy"), (x1 - 1.0, GH + 4.0, z1 + .7), bev=0))
        for k in range(5): P.append(B("Sign letter", .42, .7, .7, Mat("Letters", "#f0e0b0", None, "glow" if False else "matte"), (x1 - 1.0, GH + 6.0 - k * 1.1, z1 + .7), bev=0))
        P.append(B("Fire escape", 3.0, H - GH, .8, Mat("Fire escape", "#2a2a2c", None, "metal"), (x0 + 2.5, GH + (H - GH) / 2, z1 + .4), bev=0))
    if ex.get("columns"):
        for k in range(6): P.append(lathe("Column", [(0, 0), (.45, 0), (.4, .3), (.35, 3.6), (.45, 3.9), (0, 4.0)], 8, stone, 'y').at((x0 + 1.6 + k * (W - 3.2) / 5, .6, z1 + 1.2)))
        P.append(B("Portico", W - 1.2, .6, 2.8, stone, (0, 4.9, z1 + 1.0), bev=0))
        for k in range(3): P.append(B("Step", W - 1.6 - k * .6, .2, 3.2 - k * .7, stone, (0, .1 + k * .2, z1 + 1.4 - k * .1), bev=0))
    if wear == "boarded":
        rng = np.random.default_rng(4); P += _rubble("Rubble", mat("Brick", "brick_peeling" if "brick_peeling" in TEXTURES else "rock"), 10, (W / 2, 2), 41, (.15, .4))
        for p in P[-10:]: p.at((0, 0, z1 + 1.2))
    return P
for _k in DT:
    asset("buildings/downtown", _k, 1400, ("box",), DT[_k][-1] + " Cosmetic: a shell with no interior.")(lambda k=_k: _downtown(k))

# ------------------------------------------------------------------ suburban houses
def _house(name, W, D, floors, wall, col, win, roof, wear="clean", garage=None, porch=False, chimney=False, hip=False, seed=0, door="#5a3020", lit=.1):
    FH = 2.9
    fm = _fac("fac_" + name, lambda: mk.tex_facade(wall, col, win, wear, lit, seed=seed))
    x0, x1, z0, z1 = -W / 2, W / 2, -D / 2, D / 2; H = floors * FH + .4
    P = fbox("Walls", x0, x1, .4, H, z0, z1, fm, 6, 2 * FH)
    P += fbox("Foundation", x0 - .05, x1 + .05, 0, .4, z0 - .05, z1 + .05, Mat("Foundation", "#7a766e", None, "matte"), 6, 6.4)
    rm = mat("Roof", roof)
    P += _gable("Roof", x0, x1, z0, z1, H, min(W, D) * .32, rm, fm, .5, "x" if W >= D else "z", 6, 2 * FH)
    P.append(B("Front door", 1.0, 2.1, .1, Mat("Door", door, None, "matte"), (0, .4 + 1.05, z1 + .03), bev=0))
    if porch:
        wood = Mat("Porch", "#c8c0b0", None, "matte")
        P.append(B("Porch deck", W * .6, .2, 2.0, wood, (0, .35, z1 + 1.0), bev=0))
        P += [B("Porch post", .15, 2.6, .15, wood, (x * W * .28, 1.75, z1 + 1.9), bev=0) for x in (-1, -.33, .33, 1)]
        P += _gable("Porch roof", -W * .32, W * .32, z1, z1 + 2.1, 3.05, .6, rm, fm, .15, "x", 6, 2 * FH)[:2]
        P += [B("Step", 1.6, .15, .35, wood, (0, .08 + k * .15, z1 + 2.3 - k * .3), bev=0) for k in range(2)]
    if garage:
        gw, gm = 3.6, mat("Garage door", garage)
        gx0, gx1 = x1, x1 + gw
        P += fbox("Garage", gx0, gx1, 0, 2.8, z0 + 1.0, z1, fm, 6, 2 * FH, None, "nse")
        P += _gable("Garage roof", gx0, gx1, z0 + 1.0, z1, 2.8, 1.1, rm, fm, .3, "z", 6, 2 * FH)
        P.append(_q("Garage door", [(gx0 + .4, 0, z1 + .02), (gx1 - .4, 0, z1 + .02), (gx1 - .4, 2.3, z1 + .02), (gx0 + .4, 2.3, z1 + .02)], [(0, 1), (1, 1), (1, 0), (0, 0)], gm, (0, 0, 1)))
        P.append(_flat_decal("Driveway", "ground_concrete", gw, 6.0, 3, .01)[0].at((gx0 + gw / 2, 0, z1 + 3.0)))
    if chimney:
        P.append(B("Chimney", .8, 2.4, .8, mat("Brick", "brick_clean" if "brick_clean" in TEXTURES else "rock"), (x0 + 1.2, H + 1.0, 0), bev=0))
    return P

SUB = {
    "suburb_ranch_white": dict(W=12, D=8, floors=1, wall="siding", col=(222, 218, 204), win="shutters", roof="shingle_grey", garage="garage_white", seed=301, note="A long single-storey white ranch house with an attached garage and driveway."),
    "suburb_colonial_blue": dict(W=10, D=8, floors=2, wall="siding", col=(98, 124, 156), win="shutters", roof="shingle_black", porch=True, chimney=True, seed=302, note="A two-storey blue colonial with shutters, a front porch and a chimney."),
    "suburb_bungalow_brick": dict(W=9, D=9, floors=1, wall="brick", col=(140, 80, 60), win="pair", roof="shingle_brown", porch=True, chimney=True, seed=303, door="#2a4a3a", note="A brick bungalow with a deep porch and chimney."),
    "suburb_split_yellow": dict(W=11, D=8, floors=2, wall="siding", col=(214, 192, 120), win="punched", roof="shingle_green", garage="garage_brown", seed=304, note="A two-storey pale yellow house with a garage."),
    "suburb_stucco_pink": dict(W=10, D=9, floors=1, wall="stucco", col=(214, 170, 156), win="tall", roof="shingle_red_worn", garage="garage_white", seed=305, door="#7a2a24", note="A faded pink stucco house with a worn red roof and garage."),
    "suburb_abandoned_grey": dict(W=10, D=8, floors=2, wall="siding", col=(150, 150, 144), win="shutters", roof="shingle_brown_worn", wear="boarded", porch=True, seed=306, door="#3a3430", lit=0, note="A two-storey grey house left to rot: windows boarded, siding peeling, roof losing shingles."),
}
for _k, _v in SUB.items():
    asset("buildings/suburban", _k, 900, ("box",), _v["note"] + " Cosmetic shell.")(lambda k=_k, v=_v: _house(k, **{a: b for a, b in v.items() if a != "note"}))

# ------------------------------------------------------------------ rural
def _barn(name, col, roofk, worn):
    fm = _fac("fac_" + name, lambda: mk.tex_facade("planks", col, "none", "worn" if worn else "clean", 0, seed=311))
    W, D, H = 10, 16, 4.5
    P = fbox("Barn walls", -W / 2, W / 2, 0, H, -D / 2, D / 2, fm, 6, 6.4)
    rm = mat("Roof", roofk)
    prof = [(-W / 2 - .3, H - .2), (-W / 2 + 1.0, H + 2.2), (0, H + 3.4), (W / 2 - 1.0, H + 2.2), (W / 2 + .3, H - .2)]
    for a, b in zip(prof[:-1], prof[1:]):
        pts = [(a[0], a[1], D / 2 + .3), (b[0], b[1], D / 2 + .3), (b[0], b[1], -D / 2 - .3), (a[0], a[1], -D / 2 - .3)]
        P += [_q("Roof", pts, [(0, 0), (1, 0), (1, 5), (0, 5)], rm, (0, 1, 0)), _q("Roof under", pts, [(0, 0), (1, 0), (1, 5), (0, 5)], rm, (0, -1, 0))]
    for z, sgn in ((D / 2, 1), (-D / 2, -1)):
        pts = [(-W / 2, H), (-W / 2 + 1.0, H + 2.2), (0, H + 3.4), (W / 2 - 1.0, H + 2.2), (W / 2, H)]
        for a, b in zip(pts[:-1], pts[1:]):
            t = Part("Gable", [(a[0], a[1], z), (b[0], b[1], z), (0, H, z)], [(0, 0)] * 3, [((a[0] + 5) / 6, 1 - (a[1]) / 6.4), ((b[0] + 5) / 6, 1 - b[1] / 6.4), (5 / 6, 1 - H / 6.4)], fm, False)
            P += [t, Part("Gable back", t.V.copy(), t.F[:, ::-1].copy(), t.UV.copy(), fm, False)]   # two-sided: the gable reads from inside and out
        P.append(B("Gable beam", W + .1, .25, .2, Mat("Beam", "#3a2a20", None, "matte"), (0, H, z + sgn * .1), bev=0))
    trim = Mat("Trim", "#e8e4da" if not worn else "#a8a49a", None, "matte")
    P += [B("Barn door", 3.6, 3.8, .12, Mat("Door", "#%02x%02x%02x" % tuple(int(c * .8) for c in col), None, "matte"), (0, 1.9, D / 2 + .06), (0, 0, 0) if not worn else (0, 0, 0), 0)]
    P += [B("Door X", 5.2, .2, .05, trim, (0, 1.9, D / 2 + .14), (0, 0, a), 0) for a in (46, -46)]
    P += [B("Loft door", 1.8, 1.6, .1, trim, (0, H + 1.3, D / 2 + .06), bev=0)]
    if worn: _rot_about(P[-4:-3], (1.8, 0, D / 2), (0, -35, 0))
    return P
asset("buildings/rural", "barn_red", 400, ("box",), "A big red barn, 10 x 16 m, gambrel roof, white trim, a hayloft door.")(lambda: _barn("barn_red", (150, 44, 34), "roof_tin_grey", False))
asset("buildings/rural", "barn_weathered", 400, ("box",), "An old grey weathered barn, rusting tin roof, a door hanging open.")(lambda: _barn("barn_weathered", (120, 112, 100), "roof_tin_red", True))

def _shack(name, col, roofk, lean):
    fm = _fac("fac_" + name, lambda: mk.tex_facade("planks", col, "pair", "worn", .05, seed=321))
    W, D = 6, 5
    P = fbox("Walls", -W / 2, W / 2, .3, 2.8, -D / 2, D / 2, fm, 6, 5.8)
    P += [B("Stilt", .25, .4, .25, mat("Wood", "wood_rotten"), (x, .15, z), bev=0) for x in (-2.7, 2.7) for z in (-2.2, 2.2)]
    rm = mat("Roof", roofk)
    pts = [(-W / 2 - .4, 3.4, -D / 2 - .4), (W / 2 + .4, 3.4, -D / 2 - .4), (W / 2 + .4, 2.6, D / 2 + .6), (-W / 2 - .4, 2.6, D / 2 + .6)]
    P += [_q("Roof", pts, [(0, 0), (2, 0), (2, 2), (0, 2)], rm, (0, 1, 0)), _q("Roof under", pts, [(0, 0), (2, 0), (2, 2), (0, 2)], rm, (0, -1, 0))]
    P += fbox("Back wall top", -W / 2, W / 2, 2.8, 3.4, -D / 2, -D / 2 + .01, fm, 6, 5.8, None, "n")
    P.append(B("Door", .9, 2.0, .08, Mat("Door", "#4a3a2a", None, "matte"), (1.4, 1.3, D / 2 + .04), bev=0))
    P += [B("Step", 1.0, .15, .4, mat("Wood", "wood_rotten"), (1.4, .1 + k * .14, D / 2 + .55 - k * .3), bev=0) for k in range(2)]
    if lean:
        _all(P, r=(0, 0, 4))
        P += [B("Woodpile", 2.0, .9, .8, mat("Logs", "lumber"), (-W / 2 - .6, .45, 0), (0, 90, 0), 0)]
        P += [lathe("Barrel", [(0, 0), (.3, 0), (.33, .45), (.3, .9), (0, .9)], 8, mat("Barrel", "rust"), 'y').at((W / 2 + .6, 0, 1.5))]
    return P
asset("buildings/rural", "shack_wood", 260, ("box",), "A small wooden shack on stilts, rusting tin lean-to roof, two windows.")(lambda: _shack("shack_wood", (130, 110, 84), "roof_tin_red", False))
asset("buildings/rural", "shack_leaning", 320, ("box",), "A grey shack leaning off true, with a woodpile and an old barrel.")(lambda: _shack("shack_leaning", (110, 108, 100), "roof_tin_grey", True))

asset("buildings/rural", "farmhouse_white", 900, ("box",), "A two-storey white farmhouse with a deep porch, chimney and green roof.")(lambda: _house("farmhouse_white", 11, 9, 2, "siding", (226, 222, 210), "tall", "roof_tin_green", porch=True, chimney=True, seed=331))
asset("buildings/rural", "cottage_stone", 700, ("box",), "A small stone cottage with a steep worn roof and chimney.")(lambda: _house("cottage_stone", 8, 6, 1, "stone", (150, 140, 122), "pair", "shingle_brown_worn", "worn", chimney=True, seed=332, door="#3a4a2a"))

def _trailer(name, col, rust):
    fm = _fac("fac_" + name, lambda: mk.tex_facade("metal", col, "punched", "worn" if rust else "clean", .1, frame=(180, 180, 176), seed=341))
    W, D = 14, 4
    P = fbox("Trailer", -W / 2, W / 2, .7, 3.4, -D / 2, D / 2, fm, 5, 5.6, mat("Roof", "roof_tin_grey"))
    P += [B("Block", .4, .7, .4, Mat("Blocks", "#7a7670", None, "matte"), (x, .35, z), bev=0) for x in (-5, 0, 5) for z in (-1.6, 1.6)]
    P.append(B("Skirt", W, .7, D - .2, Mat("Skirt", "#5a5650", None, "matte"), (0, .35, 0), bev=0))
    P.append(B("Door", .9, 2.0, .08, Mat("Door", "#d8d4c8", None, "matte"), (3.0, 1.75, D / 2 + .04), bev=0))
    P += [B("Deck", 2.4, .15, 1.6, mat("Wood", "wood_rotten"), (3.0, .7, D / 2 + .8), bev=0)]
    P += [B("Step", 1.0, .15, .35, mat("Wood", "wood_rotten"), (3.0, .1 + k * .2, D / 2 + 1.8 - k * .3), bev=0) for k in range(3)]
    if rust: P += [_tyre("Tyre", mat("Tyre", "tread"), .35, .2, 1.0, 8, True).at((-5.5, .1, D / 2 + 1.0))]
    return P
asset("buildings/rural", "trailer_home", 360, ("box",), "A single-wide mobile home on blocks, 14 m, with a wooden deck.")(lambda: _trailer("trailer_home", (214, 206, 180), False))
asset("buildings/rural", "trailer_home_rusted", 380, ("box",), "A rusting mobile home, a tyre in the yard.")(lambda: _trailer("trailer_home_rusted", (150, 160, 156), True))

def _silos(name, rusty):
    tm = mat("Silo", "roof_tin_grey" if not rusty else "roof_tin_red")
    P = []
    for k, (x, r, h) in enumerate(((-3.2, 2.6, 12), (2.6, 2.2, 10), (6.6, 1.4, 7))):
        P += [lathe("Silo", [(0, 0), (r, 0), (r, h), (r * .2, h + r * .6), (0, h + r * .62)], 12, tm, 'y', 1.0).at((x, 0, 0))]
    P += [sweep("Chute", [(-.6, 11, 0), (1.4, 8.5, 0), (2.6, 6, 0)], .25, Mat("Chute", "#7a7a76", None, "metal"), 5, .4, False, True)]
    P += [B("Ladder", .4, 11.5, .05, Mat("Ladder", "#4a4a4c", None, "metal"), (-3.2, 5.75, 2.65), bev=0)]
    return P
asset("buildings/rural", "grain_silos", 500, ("box",), "Three corrugated grain silos of different sizes with a chute and ladder.")(lambda: _silos("grain_silos", False))
asset("buildings/rural", "grain_silos_rusted", 500, ("box",), "The grain silos rusted red and streaked.")(lambda: _silos("grain_silos_rusted", True))

# ------------------------------------------------------------------ large company buildings
def _tower(name, W, D, floors, wall, col, win, tint, setback=0, base_floors=1, crown=False, seed=0, lit=.2, frame=(200, 204, 208)):
    FH = 3.6
    fm = _fac("fac_" + name, lambda: mk.tex_facade(wall, col, win, "clean", lit, frame, seed, tint))
    bm = _fac("base_" + name, lambda: mk.tex_facade("glass", (30, 34, 38), "curtain", "clean", .5, (60, 62, 64), seed + 1, (36, 46, 54)))
    P = []; x, z, y = W / 2, D / 2, 0.0
    P += fbox("Lobby", -x, x, 0, base_floors * FH + 1.0, -z, z, bm, 6, 2 * (base_floors * FH + 1.0) / 1.0 if False else 2 * FH)
    y = base_floors * FH + 1.0; tiers = [floors] if not setback else [floors - 2 * setback, setback, setback]
    for k, n in enumerate(tiers):
        h = n * FH; top = mat("Roof", "roof_tar")
        P += fbox("Tier %d" % (k + 1), -x, x, y, y + h, -z, z, fm, 6, 2 * FH, top)
        y += h; x -= 2.0 if setback else 0; z -= 2.0 if setback else 0
    P += _rooftop(-x, x, -z, z, y, seed % 97, False, 3, 0, None)
    if crown:
        P += [lathe("Mast", [(0, 0), (.4, 0), (.1, 12), (0, 12.2)], 6, Mat("Mast", "#b0b4b8", None, "metal"), 'y').at((0, y, 0))]
        P.append(B("Crown", 2 * x + .4, 2.0, 2 * z + .4, Mat("Crown", "#2a2e34", None, "metal"), (0, y + 1.0, 0), bev=0))
    P.append(B("Canopy", 8.0, .3, 3.0, Mat("Canopy", "#2a2c2e", None, "metal"), (0, 3.6, D / 2 + 1.5), bev=0))
    P.append(B("Blank company sign", 6.0, 1.2, .4, Mat("Sign", "#d8d8d4", None, "matte"), (0, 1.0, D / 2 + 5.0), bev=0))
    return P
asset("buildings/company", "corp_glass_tower_blue", 1200, ("box",), "A 20-storey blue glass office tower, 24 x 24 m, with a mast on top.")(lambda: _tower("corp_glass_tower_blue", 24, 24, 20, "glass", (40, 60, 90), "curtain", (50, 80, 120), crown=True, seed=401))
asset("buildings/company", "corp_stepped_green", 1200, ("box",), "A 22-storey green-glass tower stepping back in three tiers.")(lambda: _tower("corp_stepped_green", 28, 22, 22, "glass", (40, 80, 70), "curtain", (50, 110, 96), setback=4, seed=402, frame=(150, 170, 160)))
asset("buildings/company", "corp_concrete_slab", 1200, ("box",), "A 12-storey grey concrete office slab, 40 x 16 m, ribbon windows.")(lambda: _tower("corp_concrete_slab", 40, 16, 12, "concrete", (170, 166, 156), "ribbon", (46, 56, 66), seed=403, lit=.25, frame=(120, 120, 118)))
asset("buildings/company", "corp_brown_tower", 1200, ("box",), "A 16-storey brown-brick and glass headquarters with a dark crown.")(lambda: _tower("corp_brown_tower", 22, 22, 16, "brick", (120, 84, 60), "ribbon", (40, 50, 58), crown=True, seed=404, frame=(60, 50, 44)))

def _warehouse(name, col, rust, sawtooth=False, stack=False):
    fm = _fac("fac_" + name, lambda: mk.tex_facade("metal", col, "none", "worn" if rust else "clean", 0, seed=411))
    W, D, H = 40, 24, 9
    P = fbox("Walls", -W / 2, W / 2, 0, H, -D / 2, D / 2, fm, 6, 6.4, None if sawtooth else mat("Roof", "roof_tin_grey"))
    if sawtooth:
        rm = mat("Roof", "roof_tin_grey"); gl = Mat("Skylight", "#5a7080", None, "glossy")
        for k in range(5):
            x0 = -W / 2 + k * 8
            P += [_q("Roof", [(x0, H, D / 2), (x0 + 8, H + 3, D / 2), (x0 + 8, H + 3, -D / 2), (x0, H, -D / 2)], [(0, 0), (2, 0), (2, 6), (0, 6)], rm, (-1, 3, 0)),
                  _q("Skylight", [(x0 + 8, H, -D / 2), (x0 + 8, H, D / 2), (x0 + 8, H + 3, D / 2), (x0 + 8, H + 3, -D / 2)], [(0, 0), (1, 0), (1, 1), (0, 1)], gl, (1, 0, 0))]
            for zz, s in ((D / 2, 1), (-D / 2, -1)):
                t = Part("Gable", [(x0, H, zz), (x0 + 8, H, zz), (x0 + 8, H + 3, zz)], [(0, 1, 2)], [(0, 1), (1.3, 1), (1.3, .5)], fm, False)
                if np.dot(np.cross(t.V[1] - t.V[0], t.V[2] - t.V[0]), (0, 0, s)) < 0: t.F = t.F[:, ::-1]
                P.append(t)
    dm = mat("Loading door", "garage_rusty" if rust else "garage_white")
    for k in range(4):
        x = -W / 2 + 6 + k * 8
        P.append(_q("Loading door", [(x - 2, 1.2, D / 2 + .02), (x + 2, 1.2, D / 2 + .02), (x + 2, 5.2, D / 2 + .02), (x - 2, 5.2, D / 2 + .02)], [(0, 1), (1, 1), (1, 0), (0, 0)], dm, (0, 0, 1)))
    P.append(B("Loading dock", W - 4, 1.2, 3.0, mat("Concrete", "ground_concrete"), (0, .6, D / 2 + 1.5), bev=0))
    P.append(B("Office block", 10, 6.5, 6, Mat("Office", "#b8b4aa", None, "matte"), (W / 2 + 5, 3.25, D / 2 - 3), bev=0))
    if stack:
        P += [lathe("Smokestack", [(0, 0), (1.4, 0), (1.0, 26), (1.15, 26.5), (0, 26.6)], 10, mat("Brick", "brick_clean" if "brick_clean" in TEXTURES else "rock"), 'y').at((-W / 2 - 3, 0, -D / 2 + 4))]
        P += [lathe("Tank", [(0, 0), (3, 0), (3, 7), (0, 7.5)], 10, Mat("Tank", "#9a9a96", None, "metal"), 'y').at((-W / 2 - 4, 0, 6))]
    return P
asset("buildings/company", "warehouse_grey", 600, ("box",), "A 40 x 24 m grey metal warehouse with four loading doors, a dock and a side office.")(lambda: _warehouse("warehouse_grey", (140, 146, 150), False))
asset("buildings/company", "factory_sawtooth", 900, ("box",), "A rusting factory with a sawtooth skylit roof, a brick smokestack and a tank.")(lambda: _warehouse("factory_sawtooth", (120, 80, 60), True, True, True))

def _parking(name, decks, col):
    conc = Mat("Concrete", "#%02x%02x%02x" % col, None, "matte"); P = []
    W, D, FH = 30, 20, 3.0
    for k in range(decks + 1):
        P.append(B("Deck", W, .35, D, conc, (0, k * FH, 0), bev=0))
        if k: P += [B("Barrier", W, .9, .2, conc, (0, k * FH + .6, z), bev=0) for z in (-D / 2, D / 2)] + [B("Barrier", .2, .9, D, conc, (x, k * FH + .6, 0), bev=0) for x in (-W / 2, W / 2)]
    P += [B("Column", .6, decks * FH, .6, conc, (x, decks * FH / 2, z), bev=0) for x in (-12, -4, 4, 12) for z in (-8, 0, 8)]
    P.append(B("Ramp", 6, .3, 12, conc, (W / 2 + 3, FH / 2, 0), (atan_deg := -math.degrees(math.atan(FH / 12)), 0, 0) if False else (math.degrees(math.atan(FH / 12)), 0, 0), 0))
    P.append(B("Stair tower", 4, decks * FH + 2, 4, Mat("Stair tower", "#8a8478", None, "matte"), (-W / 2 - 2, (decks * FH + 2) / 2, -D / 2 + 2), bev=0))
    # detail pass: lamp posts on the roof deck, deck-edge drip lips, a ticket booth and barrier arm, a height bar, stair-tower windows
    steel = Mat("Lamp post", "#5a5e62", None, "metal"); lamp = Mat("Lamp", "#e8e0c0", None, "glow"); yel = Mat("Barrier arm", "#e0b020", None, "matte")
    top = decks * FH + .18
    for x in (-12, 0, 12):
        for z in (-8, 8):
            P += [sweep("Lamp post", [(x, top, z), (x, top + 4.5, z), (x + .6, top + 4.7, z)], .06, steel, 4, .3, False, True), B("Lamp head", .5, .12, .25, lamp, (x + .7, top + 4.62, z), bev=0)]
    P += [B("Drip lip", W + .1, .12, .1, conc, (0, k * FH - .2, z), bev=0) for k in range(1, decks + 1) for z in (-D / 2 - .1, D / 2 + .1)]
    P += [B("Ticket booth", 1.6, 2.4, 1.6, Mat("Booth", "#c8c0a8", None, "matte"), (W / 2 + 7.5, 1.2, -4), bev=.04), B("Booth window", 1.62, .8, 1.3, Mat("Glass", "#3a4a50", None, "glossy"), (W / 2 + 7.5, 1.6, -4), bev=0)]
    P += [B("Barrier post", .3, 1.0, .3, yel, (W / 2 + 6.4, .5, -2.6), bev=.02), B("Barrier arm", .08, .08, 5.0, yel, (W / 2 + 6.4, .95, .0), bev=0)]
    P += [B("Height bar", 6.4, .25, .2, yel, (W / 2 + 3, 2.4, -6.2), bev=0)] + [B("Height bar post", .2, 2.5, .2, steel, (W / 2 + 3 + s * 3.2, 1.25, -6.2), bev=0) for s in (-1, 1)]
    P += [B("Stair window", .9, 1.2, .05, Mat("Glass", "#3a4a50", None, "glossy"), (-W / 2 - 2, 1.8 + k * FH, -D / 2 + 4.03), bev=0) for k in range(decks)]
    return P
asset("buildings/company", "parking_garage", 1400, ("box",), "A four-deck open concrete parking garage with a ramp and stair tower.")(lambda: _parking("parking_garage", 4, (150, 148, 140)))

# ------------------------------------------------------------------ construction vehicles
# detail pass 2 (Dec 2026): the construction machines rebuilt with their working parts: track frames with sprockets, idlers,
# rollers and grousers; hydraulic rams with chrome rods and hoses; framed cabs with glazing, wipers, mirrors, lights and beacons;
# handrails, steps, grilles, exhausts; truck cabs with grilles, lamps, fenders, tanks, hubs; a hollow dump body; a mixer drum with fins.
STEEL_D = Mat("Steel", "#3a3a3a", None, "metal"); CHROME_R = Mat("Chrome rod", "#d8dcdf", None, "metal"); HOSE = Mat("Hose", "#151515", None, "matte")
GLASS_C = Mat("Cab glass", "#2a3238", None, "glossy"); LAMP_W = Mat("Lamp", "#f0ead0", None, "glow"); LAMP_R = Mat("Tail lamp", "#a01810", None, "glow")
BEACON = Mat("Beacon", "#f08a10", None, "glow"); RUBBER = Mat("Rubber", "#1a1a1a", None, "matte"); GRILLE = Mat("Grille", "#141414", None, "matte")

def _rod(name, p0, p1, r, m, sides=6):
    return sweep(name, [p0, p1], r, m, sides, .3, False, True)

def _ram(name, p0, p1, r, m=STEEL_D):
    """A hydraulic ram: painted barrel from p0, chrome rod out to p1, eyes at both ends."""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); mid = p0 + (p1 - p0) * .58
    return [_rod(name + " barrel", p0, mid, r, m), _rod(name + " rod", mid, p1, r * .55, CHROME_R),
            lathe(name + " eye", [(0, -r * .9), (r * 1.1, -r * .9), (r * 1.1, r * .9), (0, r * .9)], 6, m, 'z').at(tuple(p0)),
            lathe(name + " eye", [(0, -r * .7), (r * .9, -r * .7), (r * .9, r * .7), (0, r * .7)], 6, m, 'z').at(tuple(p1))]

def _hose(name, pts, r=.025):
    return sweep(name, pts, r, HOSE, 4, .3, False, False)

def _rail(name, pts, m, r=.022):
    P = [sweep(name, pts, r, m, 4, .3, False, True)]
    P += [_rod(name + " stanchion", (x, y - .45, z), (x, y, z), r, m, 4) for x, y, z in pts[::max(1, len(pts) - 1)]]
    return P

def _frame_cab(name, w, h, d, pos, pm, glass=GLASS_C, beacon=True, post=.06):
    """A cab as a frame of posts round glass panes, a roof with a lip, a wiper, a beacon and work lights."""
    x, y, z = pos; P = []
    P += [B(name + " floor", w, .12, d, pm, (x, y + .06, z), bev=.02), B(name + " roof", w + .1, .1, d + .1, pm, (x, y + h - .05, z), bev=.03)]
    for sx in (-1, 1):
        for sz in (-1, 1): P.append(B(name + " post", post, h - .2, post, pm, (x + sx * (w / 2 - post / 2), y + h / 2, z + sz * (d / 2 - post / 2)), bev=0))
    P.append(B(name + " lower panel", w - .02, h * .32, d - .02, pm, (x, y + .12 + h * .16, z), bev=.01))
    gy = y + .12 + h * .32 + (h - .3 - h * .32) / 2; gh = h - .3 - h * .32
    P += [B(name + " glass front", .02, gh, d - post * 2, glass, (x + w / 2 - .02, gy, z), bev=0), B(name + " glass back", .02, gh, d - post * 2, glass, (x - w / 2 + .02, gy, z), bev=0),
          B(name + " glass side", w - post * 2, gh, .02, glass, (x, gy, z + d / 2 - .02), bev=0), B(name + " glass side", w - post * 2, gh, .02, glass, (x, gy, z - d / 2 + .02), bev=0)]
    P.append(B(name + " mid rail", .04, .04, d - post, pm, (x + w / 2 - .02, gy, z), bev=0))
    P.append(B(name + " wiper", .015, gh * .55, .02, RUBBER, (x + w / 2 + .005, gy, z + d * .12), (25, 0, 0), 0))
    P.append(B(name + " door handle", .03, .03, .12, CHROME_R, (x + w * .2, y + h * .45, z + d / 2 + .02), bev=0))
    if beacon: P.append(lathe(name + " beacon", [(0, 0), (.07, 0), (.07, .1), (.05, .14), (0, .15)], 6, BEACON, 'y').at((x - w * .3, y + h, z)))
    P += [B(name + " work light", .14, .1, .1, STEEL_D, (x + w / 2 - .05, y + h + .02, z + s * d * .35), bev=0) for s in (-1, 1)]
    P += [B(name + " work lamp", .01, .07, .07, LAMP_W, (x + w / 2 + .021, y + h + .02, z + s * d * .35), bev=0) for s in (-1, 1)]
    return P

def _tracks(L, wd, gap, tm, h=.8):
    """Crawler tracks: a rounded track loop, a roller frame, drive sprocket, idler, bottom rollers and grouser bars."""
    P = []
    r = h / 2
    loop = [(-L / 2 + r + r * math.cos(math.radians(a)), r + r * math.sin(math.radians(a))) for a in range(90, 271, 30)] + \
           [(L / 2 - r + r * math.cos(math.radians(a)), r + r * math.sin(math.radians(a))) for a in range(-90, 91, 30)]
    tooth = [(r * .78 * (1 if k % 2 == 0 else .82) * math.cos(2 * math.pi * k / 18), r * .78 * (1 if k % 2 == 0 else .82) * math.sin(2 * math.pi * k / 18)) for k in range(18)]
    for sgn in (-1, 1):
        zc = sgn * gap
        P.append(extrude("Track", loop, wd, tm, .03, .4).at((0, 0, zc)))
        P.append(B("Track frame", L - h * 1.1, h * .5, .08, STEEL_D, (0, r, zc + sgn * (wd / 2 + .02)), bev=.02))
        P.append(extrude("Sprocket", tooth, .1, STEEL_D, .01, .3).at((-L / 2 + r, r, zc + sgn * (wd / 2 + .06))))
        P.append(lathe("Idler", [(0, -.05), (r * .7, -.05), (r * .72, 0), (r * .7, .05), (0, .05)], 10, STEEL_D, 'z').at((L / 2 - r, r, zc + sgn * (wd / 2 + .06))))
        for k in range(4):
            x = -L / 2 + h * 1.1 + k * (L - h * 2.2) / 3
            P.append(lathe("Bottom roller", [(0, -.04), (.13, -.04), (.13, .04), (0, .04)], 8, STEEL_D, 'z').at((x, .16, zc + sgn * (wd / 2 + .04))))
        for k in range(int((L - 2 * r) / .28)):
            P.append(B("Grouser", .05, .04, wd + .01, STEEL_D, (-L / 2 + r + .14 + k * .28, h + .02, zc), bev=0))
    P.append(B("Undercarriage", L * .55, h * .45, gap * 2 - wd, STEEL_D, (0, h * .62, 0), bev=.03))
    return P

def _bucket(pm, w=.9):
    prof = [(0, 0), (.35, -.05), (.75, .05), (.95, .35), (1.0, .75), (.85, .95), (.25, .85), (.05, .4)]
    P = [extrude("Bucket", prof, w, STEEL_D, .02, .3), B("Bucket wear strip", .06, .06, w + .04, pm, (.02, .02, 0), bev=0)]
    P += [extrude("Tooth", [(0, -.04), (.18, -.01), (.18, .01), (0, .04)], .07, STEEL_D, .005, .2).at((0, 0, 0), (0, 0, -170)).at((.01, .0, -w / 2 + .1 + k * (w - .2) / 4)) for k in range(5)]
    P += [B("Side cutter", .3, .5, .03, STEEL_D, (.5, .3, s * (w / 2 + .015)), bev=0) for s in (-1, 1)]
    P += [B("Bucket ear", .25, .2, .05, STEEL_D, (.85, .95, s * .2), bev=0) for s in (-1, 1)]
    return P

def _excavator(col, rust=False, dig=False):
    pm = mat("Paint", col); tm = mat("Track", "tread"); gl = Mat("Cab glass", "#2a3238" if not rust else "#101214", None, "glossy")
    lower = _tracks(4.2, .6, 1.1, tm)
    up = [lathe("Turntable", [(0, 0), (.9, 0), (.95, .12), (.95, .3), (.8, .34), (0, .34)], 16, STEEL_D, 'y').at((0, .83, 0))]
    house = [(-1.6, 0), (1.1, 0), (1.1, .9), (.4, 1.15), (-1.3, 1.15), (-1.6, .9)]
    up.append(extrude("House", house, 2.4, pm, .05, .4).at((0, 1.18, 0)))
    up.append(extrude("Counterweight", [(-.5, 0), (0, 0), (0, 1.0), (-.35, 1.0), (-.6, .7), (-.62, .3)], 2.5, pm, .06, .4).at((-1.6, 1.12, 0)))
    up += [B("Engine grille", .9, .5, .02, GRILLE, (-.7, 1.7, s * 1.21), bev=0) for s in (-1, 1)]
    up += [B("Grille slat", .9, .03, .02, pm, (-.7, 1.5 + k * .1, s * 1.225), bev=0) for s in (-1, 1) for k in range(5)]
    up += [lathe("Exhaust", [(0, 0), (.07, 0), (.07, .55), (.09, .6), (0, .6)], 6, STEEL_D, 'y').at((-.9, 2.33, -.7)),
           B("Rain cap", .2, .02, .14, STEEL_D, (-.88, 2.95, -.7), (0, 0, -20), 0),
           B("Air intake", .3, .25, .3, STEEL_D, (-.3, 2.45, -.8), bev=.03), B("Toolbox", .7, .4, .5, pm, (.6, 1.6, -1.0), bev=.03),
           B("Tank cap", .18, .06, .18, STEEL_D, (.6, 1.83, -1.0), bev=0)]
    up += _rail("Handrail", [(-1.4, 2.8, -1.15), (.2, 2.8, -1.15)], pm) + _rail("Handrail", [(-1.4, 2.8, 1.15), (-.2, 2.8, 1.15)], pm)
    up += [B("Step", .4, .05, .3, STEEL_D, (.9, 1.0 - k * .3, 1.35), bev=0) for k in range(2)]
    up += _frame_cab("Cab", 1.0, 1.55, 1.0, (.6, 2.33, .6), pm, gl, beacon=not rust)
    ang = (-20 if dig else 35); a2 = ang - (110 if not dig else 70)
    root = np.array((.9, 2.2, -.2)); u1 = np.array((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0)); n1 = np.array((-u1[1], u1[0], 0))
    tip = root + 3.6 * u1
    boom = extrude("Boom", [(0, -.2), (1.8, -.25), (3.6, -.15), (3.6, .15), (1.9, .32), (0, .2)], .4, pm, .03, .4).at((0, 0, 0), (0, 0, ang)).at(tuple(root))
    u2 = np.array((math.cos(math.radians(a2)), math.sin(math.radians(a2)), 0)); n2 = np.array((-u2[1], u2[0], 0)); tip2 = tip + 2.6 * u2
    arm = extrude("Arm", [(-.3, -.15), (2.6, -.12), (2.6, .12), (.2, .22), (-.3, .25)], .3, pm, .03, .4).at((0, 0, 0), (0, 0, a2)).at(tuple(tip))
    up += [boom, arm, lathe("Boom pin", [(0, -.28), (.08, -.28), (.08, .28), (0, .28)], 6, STEEL_D, 'z').at(tuple(root)),
           lathe("Arm pin", [(0, -.2), (.08, -.2), (.08, .2), (0, .2)], 6, STEEL_D, 'z').at(tuple(tip))]
    for s in (-1, 1):                                                        # two boom rams from the house to under the boom
        up += _ram("Boom ram", root + np.array((.3, -.5, s * .18)), root + u1 * 1.8 - n1 * .25 + np.array((0, 0, s * .18)), .09)
    up += _ram("Arm ram", root + u1 * 2.0 + n1 * .3, tip + n2 * .32 - u2 * .2, .08)
    up += _ram("Bucket ram", tip + u2 * .3 + n2 * .22, tip2 - u2 * .25 + n2 * .2, .065)
    up += [_rod("Link", tip2 - u2 * .25 + n2 * .2, tip2 + n2 * .05, .04, STEEL_D, 4)]
    up += [_hose("Hose", [tuple(root + np.array((.1, .1, z))), tuple(root + u1 * 1.9 + n1 * .36 + np.array((0, 0, z))), tuple(tip + n2 * .3 + np.array((0, 0, z)))]) for z in (-.08, .08)]
    up += [B("Boom light", .14, .1, .1, STEEL_D, tuple(root + u1 * 1.2 + n1 * .3), bev=0), B("Boom lamp", .01, .07, .07, LAMP_W, tuple(root + u1 * 1.2 + n1 * .3 + np.array((.075, 0, 0))), bev=0)]
    bk = _bucket(pm)
    _all(bk, r=(0, 0, a2 + 90)); _all(bk, pos=tuple(tip2 - (0, .4, .2)))
    up += bk
    if rust: _all(up, r=(0, 25, 0))
    return lower + up
asset("vehicles/construction", "excavator_yellow", 2600, ("box", 6.0, 3.8, 2.8), "A tracked excavator, yellow, boom raised: track frames, rams and hoses, framed cab with beacon and work lights, handrails.")(lambda: _excavator("veh_yellow"))
asset("vehicles/construction", "excavator_orange_digging", 2600, ("box", 6.0, 3.8, 2.8), "A tracked excavator, orange, bucket down digging.")(lambda: _excavator("veh_orange", dig=True))
asset("vehicles/construction", "excavator_rusted", 2600, ("box", 6.0, 3.8, 2.8), "A rusted, abandoned excavator, cab glass gone dark, the upper turned on its tracks.")(lambda: _excavator("veh_yellow_rusty", True))

def _bulldozer(col):
    pm = mat("Paint", col); tm = mat("Track", "tread")
    P = _tracks(3.6, .55, .95, tm, .9)
    P += [extrude("Engine hood", [(-1.0, 0), (1.3, 0), (1.3, .85), (1.15, 1.0), (-1.0, 1.0)], 1.5, pm, .05, .4).at((0, 1.0, 0)),
          B("Body", 1.6, .9, 2.0, pm, (-1.3, 1.45, 0), bev=.05), B("Radiator grille", .04, .7, 1.1, GRILLE, (1.31, 1.45, 0), bev=0)]
    P += [B("Grille bar", .03, .05, 1.1, pm, (1.33, 1.15 + k * .12, 0), bev=0) for k in range(6)]
    P += [B("Hood vent", .8, .03, .5, GRILLE, (.3, 2.01, 0), bev=0), lathe("Exhaust", [(0, 0), (.07, 0), (.07, .65), (.09, .7), (0, .7)], 6, STEEL_D, 'y').at((.7, 2.0, -.35)),
          lathe("Pre-cleaner", [(0, 0), (.1, 0), (.12, .15), (0, .2)], 6, STEEL_D, 'y').at((.7, 2.0, .35)), lathe("Fuel tank", [(0, -.5), (.32, -.5), (.32, .5), (0, .5)], 10, pm, 'z').at((-1.9, 1.6, 0))]
    P += _frame_cab("Cab", 1.3, 1.5, 1.4, (-1.2, 1.9, 0), pm)
    P += _rail("Handrail", [(-.3, 2.5, -.78), (1.1, 2.5, -.78)], pm) + [B("Step", .35, .05, .3, STEEL_D, (-.4, 1.05, s * 1.35), bev=0) for s in (-1, 1)]
    blade = [(0, 0), (.25, 0), (.3, .4), (.25, .8), (.15, 1.15), (0, 1.4), (-.12, 1.5), (-.05, 1.0), (-.1, .5)]
    P += [extrude("Blade", blade, 3.2, pm, .02, .4).at((2.25, .05, 0)), B("Cutting edge", .1, .12, 3.2, STEEL_D, (2.38, .08, 0), bev=0)]
    P += [B("End bit", .12, .3, .1, STEEL_D, (2.38, .17, s * 1.6), bev=0) for s in (-1, 1)]
    P += [B("Blade rib", .25, 1.2, .06, pm, (2.05, .75, z), bev=0) for z in (-1.0, -.35, .35, 1.0)]
    for s in (-1, 1):
        P += [extrude("Push arm", [(0, -.12), (1.7, -.1), (1.7, .1), (0, .14)], .18, STEEL_D, .02, .3).at((0, 0, 0), (0, 0, 9)).at((.4, .45, s * 1.15))]
        P += _ram("Lift ram", (1.2, 1.95, s * .62), (2.0, 1.2, s * .9), .08)
    P += _ram("Tilt ram", (1.6, .9, 1.05), (2.1, 1.35, 1.2), .06)
    P += [B("Ripper beam", .2, .2, 1.5, STEEL_D, (-2.4, .95, 0), bev=.02)] + [B("Ripper shank", .12, 1.0, .1, STEEL_D, (-2.5, .55, z), (0, 0, -12), .01) for z in (-.5, .5)]
    P += [extrude("Ripper tip", [(0, 0), (.15, -.05), (.12, .05)], .1, STEEL_D, .005, .2).at((-2.62, .04, z)) for z in (-.5, .5)]
    P += _ram("Ripper ram", (-1.8, 1.4, 0), (-2.35, 1.0, 0), .07)
    P += [B("Head lamp", .02, .12, .16, LAMP_W, (1.32, 1.95, s * .55), bev=0) for s in (-1, 1)]
    return P
asset("vehicles/construction", "bulldozer_yellow", 2400, ("box", 5.4, 3.5, 3.4), "A yellow tracked bulldozer: curved blade with push arms and lift rams, ripper at the back, framed cab, grille, exhaust and pre-cleaner.")(lambda: _bulldozer("veh_yellow"))

def _hub_wheel(name, tm, r, w, pos, outer=1):
    t = _tyre(name, tm, r, w, 1.0, 10, True).at((0, 0, 0), (90, 0, 0))
    hub = lathe(name + " hub", [(0, 0), (r * .5, 0), (r * .55, .02), (r * .55, .05), (r * .3, .08), (0, .09)], 10, Mat("Wheel hub", "#8a8c90", None, "metal"), 'z')
    if outer < 0: hub.at((0, 0, 0), (0, 180, 0))
    nuts = [B(name + " nut", .03, .03, .03, STEEL_D, (r * .38 * math.cos(2 * math.pi * k / 6), r * .38 * math.sin(2 * math.pi * k / 6), outer * .1), bev=0) for k in range(6)]
    return _all([t, hub.at((0, 0, outer * w * .35))] + nuts, pos=pos)

def _truck_cab(pm, x=0.0, w=2.4):
    tm = mat("Tyre", "tread"); chrome = Mat("Chrome", "#c8ccd0", None, "metal")
    side = [(-.9, 0), (.95, 0), (.95, .9), (.88, 1.05), (.7, 1.75), (-.9, 1.75)]
    P = [extrude("Cab", side, w, pm, .06, .5).at((x, 1.05, 0))]
    P += [B("Windscreen", .04, .62, w - .35, GLASS_C, (x + .8, 2.42, 0), (0, 0, 15), 0), B("Side window", .9, .55, w + .02, GLASS_C, (x - .1, 2.45, 0), bev=0)]
    P += [B("Grille", .05, .7, 1.3, GRILLE, (x + .97, 1.5, 0), bev=0)] + [B("Grille bar", .04, .04, 1.3, chrome, (x + .99, 1.22 + k * .12, 0), bev=0) for k in range(6)]
    P += [B("Head lamp", .04, .18, .3, LAMP_W, (x + .97, 1.25, s * (w / 2 - .3)), bev=0) for s in (-1, 1)]
    P += [B("Indicator", .04, .08, .12, BEACON, (x + .97, 1.48, s * (w / 2 - .12)), bev=0) for s in (-1, 1)]
    P += [B("Bumper", .25, .35, w + .1, STEEL_D, (x + 1.05, .78, 0), bev=.03), B("Chassis rail", 7.0, .28, .12, STEEL_D, (x - 2.6, .9, -.45), bev=0), B("Chassis rail", 7.0, .28, .12, STEEL_D, (x - 2.6, .9, .45), bev=0)]
    for s in (-1, 1):
        P += [sweep("Mirror arm", [(x + .7, 2.2, s * (w / 2)), (x + .85, 2.3, s * (w / 2 + .3))], .02, chrome, 4, .3, False, True), B("Mirror", .06, .4, .22, STEEL_D, (x + .85, 2.3, s * (w / 2 + .32)), bev=.01)]
        P += [B("Step", .4, .04, .25, STEEL_D, (x + .1, .55 + k * .35, s * (w / 2 + .05)), bev=0) for k in range(2)]
        P += [B("Door handle", .12, .03, .03, chrome, (x - .2, 1.9, s * (w / 2 + .01)), bev=0), B("Roof marker", .1, .05, .06, BEACON, (x + .5, 2.82, s * (w / 2 - .25)), bev=0)]
        P += [extrude("Fender", [(-.65, 0), (.65, 0), (.55, .25), (-.55, .25)], .45, STEEL_D, .02, .3).at((x + .3, 1.1, s * (w / 2 - .2)))]
    P += [lathe("Fuel tank", [(0, -.5), (.3, -.5), (.3, .5), (0, .5)], 10, chrome, 'x').at((x - 1.3, .8, -w / 2 + .3)), lathe("Air tank", [(0, -.35), (.15, -.35), (.15, .35), (0, .35)], 8, STEEL_D, 'x').at((x - 1.3, .75, w / 2 - .3))]
    P += [lathe("Exhaust stack", [(0, 0), (.08, 0), (.08, 2.0), (.1, 2.1), (0, 2.1)], 6, chrome, 'y').at((x - .98, 1.0, w / 2 - .25)), B("Air filter", .4, .6, .4, STEEL_D, (x - 1.0, 2.0, -w / 2 + .25), bev=.04)]
    for xx in (x + .3, x - 3.4, x - 4.6):
        for s in (-1, 1): P += _hub_wheel("Wheel", tm, .55, .4, (xx, .55, s * (w / 2 - .2)), s)
    P += [B("Mudflap", .03, .5, .5, RUBBER, (x - 5.3, .55, s * (w / 2 - .2)), bev=0) for s in (-1, 1)] + [B("Tail lamp", .03, .1, .2, LAMP_R, (x - 6.1, .95, s * .7), bev=0) for s in (-1, 1)]
    return P

def _dump_truck(col, tipped):
    pm = mat("Paint", col); P = _truck_cab(pm, 1.5)
    L, W, Hh = 4.4, 2.4, 1.4
    bed = [B("Bed floor", L, .12, W, pm, (0, -Hh / 2 + .06, 0), bev=.02)]
    bed += [B("Bed side", L, Hh, .08, pm, (0, 0, s * (W / 2 - .04)), bev=.02) for s in (-1, 1)] + [B("Bed front", .1, Hh + .3, W, pm, (L / 2 - .05, .15, 0), bev=.02)]
    bed += [B("Tailgate", .08, Hh, W, pm, (-L / 2 + .04, 0, 0), bev=.02), extrude("Cab guard", [(0, 0), (.9, 0), (.9, .12), (0, .3)], W, pm, .02, .4).at((L / 2 - .05, Hh / 2 + .3, 0))]
    bed += [B("Side rib", .1, Hh, .06, pm, (x, 0, s * (W / 2 + .03)), bev=0) for x in np.linspace(-L / 2 + .5, L / 2 - .5, 4) for s in (-1, 1)]
    bed += [B("Top rail", L, .1, .12, pm, (0, Hh / 2, s * (W / 2)), bev=.02) for s in (-1, 1)]
    bed += _all(_rubble("Load", mat("Dirt", "dirt_pad"), 6, (1.8, .9), 77, (.3, .6)), pos=(0, .1 if not tipped else -.3, 0))
    _all(bed, r=(0, 0, 45 if tipped else 0)); _all(bed, pos=(-1.6, 1.9 if not tipped else 2.9, 0))
    P += bed
    if tipped: P += _ram("Hoist", (-.3, 1.0, 0), (-.9, 3.3, 0), .12)
    else: P += [B("Hoist sleeve", .3, .5, .3, STEEL_D, (.5, 1.25, 0), bev=.02)]
    return P
asset("vehicles/construction", "dump_truck_orange", 3000, ("box", 8.0, 3.0, 2.6), "An orange dump truck: grilled cab with lamps, mirrors and exhaust stack, tanks, hubbed wheels, a ribbed dump body with a loaded bed.")(lambda: _dump_truck("veh_orange", False))
asset("vehicles/construction", "dump_truck_tipping", 3000, ("box", 8.0, 5.0, 2.6), "A yellow dump truck with its body tipped up on the hoist ram.")(lambda: _dump_truck("veh_yellow", True))

def _mixer(col):
    pm = mat("Paint", col); P = _truck_cab(pm, 1.5); dm = mat("Drum", "veh_white")
    prof = [(0, 0), (.6, 0), (.85, .5), (1.05, 1.1), (1.15, 1.6), (1.15, 2.4), (1.1, 3.2), (.85, 3.7), (.5, 4.2), (.3, 4.3), (0, 4.32)]
    drum = [lathe("Drum", prof, 14, dm, 'y')]
    drum += [lathe("Drum band", [(1.16, y), (1.2, y + .04), (1.2, y + .18), (1.16, y + .22)], 14, pm, 'y', .3, True, False) for y in (1.5, 2.6)]
    drum += [lathe("Roller track", [(1.12, 3.3), (1.15, 3.32), (1.15, 3.45), (1.1, 3.47)], 14, STEEL_D, 'y', .3, True, False)]
    _all(drum, r=(0, 0, 76)); _all(drum, pos=(1.5, 1.6, 0)); P += drum
    P += [B("Drum stand", .3, 1.6, .25, STEEL_D, (-4.0, 1.8, s * .7), bev=0) for s in (-1, 1)] + [B("Drum pedestal", .5, 1.2, 1.4, STEEL_D, (.9, 1.6, 0), bev=.02)]
    P += [lathe("Water tank", [(0, -.6), (.35, -.6), (.35, .6), (0, .6)], 10, pm, 'z').at((.4, 2.7, 0))]
    P += [extrude("Hopper", [(-.5, 0), (.5, 0), (.25, -.6), (-.25, -.6)], .7, STEEL_D, .02, .3).at((0, 0, 0), (0, 0, 0)).at((-4.3, 3.0, 0))]
    chute = extrude("Chute", [(-.25, .2), (-.2, 0), (.2, 0), (.25, .2), (.21, .2), (.17, .04), (-.17, .04), (-.21, .2)], 1.6, Mat("Steel", "#5a5a5a", None, "metal"), 0, .3)
    P.append(chute.at((0, 0, 0), (0, 90, 0)).at((0, 0, 0), (0, 0, -25)).at((-5.0, 1.9, 0)))
    P += [B("Ladder rail", .05, 2.4, .05, STEEL_D, (-4.5, 1.6, s * .25 + .9), bev=0) for s in (-1, 1)] + [B("Ladder rung", .05, .04, .5, STEEL_D, (-4.5, .6 + k * .32, .9), bev=0) for k in range(7)]
    return P
asset("vehicles/construction", "cement_mixer", 3200, ("box", 8.0, 3.6, 2.6), "A cement mixer truck: red cab, white drum with banding and a roller track, water tank, hopper, chute and ladder.")(lambda: _mixer("veh_red"))

def _pickup(col):
    pm = mat("Paint", col); tm = mat("Tyre", "tread"); chrome = Mat("Chrome", "#c8ccd0", None, "metal")
    side = [(-2.6, .45), (2.6, .45), (2.6, 1.05), (1.4, 1.1), (.9, 1.75), (-.6, 1.75), (-.7, 1.1), (-2.6, 1.1)]
    P = [extrude("Body", side, 1.8, pm, .05, .6), extrude("Windows", [(-.55, 1.15), (.85, 1.15), (.75, 1.65), (-.5, 1.65)], 1.82, GLASS_C, 0, .6)]
    P += [B("Bed floor", 1.85, .04, 1.6, STEEL_D, (-1.65, 1.06, 0), bev=0), B("Tailgate handle", .02, .05, .25, chrome, (-2.61, .95, 0), bev=0)]
    P += [B("Grille", .03, .3, 1.0, GRILLE, (2.61, .85, 0), bev=0), B("Bumper", .15, .2, 1.9, chrome, (2.68, .55, 0), bev=.03), B("Rear bumper", .15, .2, 1.9, chrome, (-2.68, .55, 0), bev=.03)]
    P += [B("Head lamp", .02, .14, .25, LAMP_W, (2.62, .88, s * .7), bev=0) for s in (-1, 1)] + [B("Tail lamp", .02, .25, .12, LAMP_R, (-2.62, .9, s * .82), bev=0) for s in (-1, 1)]
    for s in (-1, 1):
        P += [B("Mirror", .05, .18, .14, STEEL_D, (.85, 1.35, s * .98), bev=.01), B("Door handle", .12, .03, .02, chrome, (-.1, 1.05, s * .91), bev=0)]
        P += [B("Wheel arch", 1.0, .08, .12, RUBBER, (x, .95, s * .88), bev=0) for x in (-1.7, 1.7)]
    for x in (-1.7, 1.7):
        for s in (-1, 1): P += _hub_wheel("Wheel", tm, .4, .28, (x, .4, s * .78), s)
    P += [_rubble("Lumber", mat("Wood", "lumber"), 4, (.8, .5), 7, (.2, .3))[k].at((-1.6, 1.1, 0)) for k in range(4)]
    P += [B("Headache rack", .05, .5, 1.6, STEEL_D, (-.7, 1.35, 0), bev=0)]
    return P
asset("vehicles/construction", "pickup_truck_white", 1400, ("box", 5.4, 1.8, 2.0), "A white work pickup with lumber in the bed, a headache rack, chrome bumpers, hubbed wheels.")(lambda: _pickup("veh_white"))
asset("vehicles/construction", "pickup_truck_blue", 1400, ("box", 5.4, 1.8, 2.0), "A faded blue pickup truck.")(lambda: _pickup("veh_blue"))

def _tower_crane(lat, height=30, jib=24, rot_=0):
    lm = mat("Lattice", lat, alpha=True); pm = mat("Paint", "veh_yellow" if lat == "lattice_yellow" else "veh_yellow_rusty")
    P = []
    s = 1.0
    for (x0, z0, x1, z1, out) in ((-s, s, s, s, (0, 0, 1)), (s, -s, -s, -s, (0, 0, -1)), (s, s, s, -s, (1, 0, 0)), (-s, -s, -s, s, (-1, 0, 0))):
        q = _q("Mast", [(x0, 0, z0), (x1, 0, z1), (x1, height, z1), (x0, height, z0)], [(0, height / 2), (1, height / 2), (1, 0), (0, 0)], lm, out)
        P += [q, Part("Mast back", q.V.copy(), q.F[:, ::-1].copy(), q.UV.copy(), lm, False)]
    for (y0, y1, L0, L1) in ((height, height + 2, -8, jib),):
        for z, out in ((.8, (0, 0, 1)), (-.8, (0, 0, -1))):
            q = _q("Jib", [(L0, y0, z), (L1, y0, z), (L1, y1, z), (L0, y1, z)], [(0, 1), ((L1 - L0) / 2, 1), ((L1 - L0) / 2, 0), (0, 0)], lm, out)
            P += [q, Part("Jib back", q.V.copy(), q.F[:, ::-1].copy(), q.UV.copy(), lm, False)]
    P += [B("Mast corner", .1, height, .1, pm, (x, height / 2, z), bev=0) for x in (-s, s) for z in (-s, s)]
    P += [B("Jib chord", jib + 8, .12, .12, pm, ((jib - 8) / 2, height + yy, z), bev=0) for yy in (0, 2) for z in (-.8, .8)]
    P += [B("Slewing ring", 2.6, .5, 2.6, STEEL_D, (0, height - .25, 0), bev=.04), lathe("Slew bearing", [(0, 0), (1.3, 0), (1.3, .3), (0, .3)], 12, STEEL_D, 'y').at((0, height - .8, 0))]
    P += _frame_cab("Crane cab", 2.0, 2.0, 1.8, (1.8, height - 2.0, 1.9), pm, beacon=False)
    for k in range(4):                                                    # stacked concrete counterweight slabs
        P.append(B("Counterweight", .55, 2.0, 1.8, Mat("Concrete", "#8a8a86", None, "matte"), (-7.6 + k * .58, height - .8, 0), bev=.02))
    P += [B("Counter-jib walkway", 8, .05, .6, STEEL_D, (-4, height + .05, 1.2), bev=0)] + _rail("Walkway rail", [(-8, height + 1.0, 1.5), (0, height + 1.0, 1.5)], pm, .025)
    P += [sweep("Peak", [(0, height + 2, 0), (0, height + 7, 0)], .25, pm, 4, .3, False, True), lathe("Aviation light", [(0, 0), (.1, 0), (.1, .15), (0, .2)], 6, LAMP_R, 'y').at((0, height + 7, 0))]
    P += [_rod("Jib tie", (0, height + 7, z), (jib * .55, height + 2, z), .035, STEEL_D, 4) for z in (-.3, .3)] + [_rod("Counter tie", (0, height + 7, z), (-7.5, height + 2, z), .035, STEEL_D, 4) for z in (-.3, .3)]
    P += [B("Trolley", 1.0, .5, 1.4, pm, (14, height - .3, 0), bev=.03)] + [lathe("Trolley wheel", [(0, -.04), (.12, -.04), (.12, .04), (0, .04)], 8, STEEL_D, 'z').at((14 + dx, height + .02, dz)) for dx in (-.35, .35) for dz in (-.75, .75)]
    P += [sweep("Hook cable", [(14 + dx, height - .5, 0), (14 + dx, height - 14, 0)], .03, Mat("Cable", "#202020", None, "metal"), 4, .3, False, False) for dx in (-.15, .15)]
    P += [B("Hook block", .5, .8, .4, pm, (14, height - 14.4, 0), bev=.04), lathe("Sheave", [(0, -.06), (.22, -.06), (.22, .06), (0, .06)], 10, STEEL_D, 'z').at((14, height - 14.1, 0))]
    P += [sweep("Hook", [(14, height - 14.8, 0), (14, height - 15.2, 0), (14.15, height - 15.4, 0), (14.3, height - 15.2, 0)], .05, STEEL_D, 6, .3, False, True)]
    P += [B("Base", 5, 1.0, 5, Mat("Concrete", "#8a8a86", None, "matte"), (0, .5, 0), bev=.04)] + [B("Anchor plate", .5, .1, .5, STEEL_D, (x, 1.05, z), bev=0) for x in (-s, s) for z in (-s, s)]
    P += [B("Ladder rail", .05, height, .05, STEEL_D, (s + .08, height / 2, z), bev=0) for z in (-.25, .25)]
    return _all(P, r=(0, rot_, 0))
asset("vehicles/construction", "tower_crane", 1800, ("box", 5, 37, 5), "A 30 m yellow tower crane, 24 m jib: slewing ring, framed cab, stacked counterweights, walkway, tie bars, trolley with wheels, twin-fall hook with sheave, mast ladder, aviation light.")(lambda: _tower_crane("lattice_yellow"))
asset("vehicles/construction", "tower_crane_rusted", 1800, ("box", 5, 37, 5), "The tower crane rusting, abandoned.")(lambda: _tower_crane("lattice_rusty", rot_=40))

def _porta_potty(col):
    m = Mat("Plastic", col, None, "matte")
    P = [B("Toilet cabin", 1.1, 2.2, 1.1, m, (0, 1.1, 0), bev=.04), lathe("Roof", [(0, 0), (.62, 0), (.6, .08), (.4, .16), (0, .2)], 8, Mat("Roof", "#e0e0dc", None, "matte"), 'y').at((0, 2.2, 0)),
         B("Door", .8, 1.9, .04, Mat("Door", col, None, "matte"), (0, 1.05, .56), bev=.01)]
    P += [B("Door frame", .06, 2.0, .05, m, (s * .43, 1.05, .56), bev=0) for s in (-1, 1)] + [B("Hinge", .03, .1, .03, STEEL_D, (-.4, y, .59), bev=0) for y in (.4, 1.7)]
    P += [B("Latch", .1, .05, .04, STEEL_D, (.3, 1.1, .6), bev=0), B("Vacancy sign", .1, .04, .01, Mat("Sign", "#c03020", None, "matte"), (.3, 1.2, .59), bev=0), B("Door pull", .03, .15, .03, STEEL_D, (.3, .95, .6), bev=0)]
    P += [lathe("Vent pipe", [(0, 0), (.05, 0), (.05, .45), (.07, .5), (0, .52)], 6, Mat("Vent", "#2a2a2a", None, "matte"), 'y').at((-.35, 2.2, -.35))]
    P += [B("Skid", 1.1, .08, .12, m, (0, .04, z), bev=0) for z in (-.45, .45)] + [B("Wall rib", .04, 2.0, .04, m, (s * .56, 1.1, z), bev=0) for s in (-1, 1) for z in (-.2, .2)]
    return P
asset("vehicles/construction", "portable_toilet_blue", 400, ("box", 1.1, 2.5, 1.1), "A blue portable site toilet: domed roof, vent pipe, hinged door with latch and vacancy sign.")(lambda: _porta_potty("#2a5aa0"))
asset("vehicles/construction", "portable_toilet_green", 400, ("box", 1.1, 2.5, 1.1), "A green portable site toilet.")(lambda: _porta_potty("#3a7a44"))

# ------------------------------------------------------------------ construction sites (one model each: ground pad, structure, fencing, vehicles)
def _site_fence(W, D, hm, gap=6.0):
    P = []
    for (a, b, out) in (((-W / 2, D / 2), (-gap / 2, D / 2), (0, 0, 1)), ((gap / 2, D / 2), (W / 2, D / 2), (0, 0, 1)), ((W / 2, D / 2), (W / 2, -D / 2), (1, 0, 0)), ((W / 2, -D / 2), (-W / 2, -D / 2), (0, 0, -1)), ((-W / 2, -D / 2), (-W / 2, D / 2), (-1, 0, 0))):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        q = _q("Hoarding", [(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], 2.4, b[1]), (a[0], 2.4, a[1])], [(0, 1), (L / 2.4, 1), (L / 2.4, 0), (0, 0)], hm, out)
        P += [q, Part("Hoarding back", q.V.copy(), q.F[:, ::-1].copy(), q.UV.copy(), hm, False)]
    return P

def _site_frame(nx, nz, floors, sx, sz, fh, m, slabs=0, sm=None, skip=()):
    P = []; x0 = -(nx - 1) * sx / 2; z0 = -(nz - 1) * sz / 2
    for i in range(nx):
        for k in range(nz):
            if (i, k) in skip: continue
            P.append(B("Column", .35, floors * fh, .35, m, (x0 + i * sx, floors * fh / 2, z0 + k * sz), bev=0))
    for f in range(1, floors + 1):
        y = f * fh
        for k in range(nz): P.append(B("Beam", (nx - 1) * sx, .3, .25, m, (0, y, z0 + k * sz), bev=0))
        for i in range(nx): P.append(B("Beam", .25, .3, (nz - 1) * sz, m, (x0 + i * sx, y, 0), bev=0))
        if f <= slabs: P.append(B("Slab", (nx - 1) * sx + .6, .25, (nz - 1) * sz + .6, sm, (0, y - .1, 0), bev=0))
    return P

def _site(kind):
    rng = np.random.default_rng(zlib.crc32(kind.encode()) % 1000)
    pad = mat("Ground", "dirt_pad"); steel = Mat("Steel", "#5a5e62", None, "metal"); rust = mat("Rust", "rust"); conc = mat("Concrete", "concrete_bare")
    W, D = 40, 30
    P = [_q("Site ground", [(-W / 2, .02, D / 2), (W / 2, .02, D / 2), (W / 2, .02, -D / 2), (-W / 2, .02, -D / 2)], [(0, 0), (W / 6, 0), (W / 6, D / 6), (0, D / 6)], pad, (0, 1, 0))]
    def place(parts, pos, yaw=0): return _all(parts, r=(0, yaw, 0), pos=pos)
    if kind == "site_foundation":
        P += _site_fence(W, D, mat("Hoarding", "hoarding_blue"))
        P += [_q("Pit floor", [(-12, -1.5, 8), (12, -1.5, 8), (12, -1.5, -8), (-12, -1.5, -8)], [(0, 0), (4, 0), (4, 3), (0, 3)], conc, (0, 1, 0))]
        for (a, b, out) in (((-12, 8), (12, 8), (0, 0, -1)), ((12, -8), (-12, -8), (0, 0, 1)), ((12, 8), (12, -8), (-1, 0, 0)), ((-12, -8), (-12, 8), (1, 0, 0))):
            P.append(_q("Pit wall", [(a[0], -1.5, a[1]), (b[0], -1.5, b[1]), (b[0], .02, b[1]), (a[0], .02, a[1])], [(0, 1), (4, 1), (4, .7), (0, .7)], pad, out))
        P[0] = None; P = [p for p in P if p is not None]
        for (x0, x1, z0, z1) in ((-W / 2, -12, -D / 2, D / 2), (12, W / 2, -D / 2, D / 2), (-12, 12, 8, D / 2), (-12, 12, -D / 2, -8)):
            P.append(_q("Site ground", [(x0, .02, z1), (x1, .02, z1), (x1, .02, z0), (x0, .02, z0)], [(x0 / 6, z1 / 6), (x1 / 6, z1 / 6), (x1 / 6, z0 / 6), (x0 / 6, z0 / 6)], pad, (0, 1, 0)))
        P += [B("Rebar", 23, .05, .05, rust, (0, -1.2, z), bev=0) for z in np.arange(-7, 8, 1.5)] + [B("Rebar", .05, .05, 15, rust, (x, -1.15, 0), bev=0) for x in np.arange(-11, 12, 2)]
        P += place(_excavator("veh_yellow", dig=True), (-14, 0, 2), 90)
        P += [mk.blob("Dirt pile", 4.5, 2.6, 3.5, pad, 51, 7, (-40, 0, 40), .3).at((13, 1.0, -10))]
        P += place(_dump_truck("veh_orange", False), (14, 0, 10), 200)
    elif kind == "site_steel_frame":
        P += _site_fence(W, D, mat("Hoarding", "hoarding_green"))
        P += place(_site_frame(5, 4, 4, 5, 5, 3.6, steel, 2, conc, skip={(4, 3)}), (-4, 0, -2))
        P += place(_tower_crane("lattice_yellow"), (12, 0, -10), 160)
        P += [B("Beam stack", 6, .3, .3, steel, (14, .15 + k * .32, 8 + (k % 2) * .4), bev=0) for k in range(5)]
        P += place(_porta_potty("#2a5aa0"), (-17, 0, 12)) + place(_porta_potty("#2a5aa0"), (-15.6, 0, 12))
        P += place(_pickup("veh_white"), (6, 0, 11), 20)
    elif kind == "site_concrete_frame":
        P += _site_fence(W, D, mat("Hoarding", "hoarding_blue"))
        P += place(_site_frame(5, 3, 6, 5, 6, 3.2, conc, 5, conc), (-4, 0, -4))
        net = mat("Netting", "scaffold_net", alpha=True)
        for (z, out) in ((2.4, (0, 0, 1)),):
            q = _q("Scaffold netting", [(-15, 0, z), (7, 0, z), (7, 18, z), (-15, 18, z)], [(0, 9), (11, 9), (11, 0), (0, 0)], net, out)
            P += [q, Part("Scaffold netting back", q.V.copy(), q.F[:, ::-1].copy(), q.UV.copy(), net, False)]
        P += [B("Scaffold pole", .06, 18, .06, steel, (x, 9, 2.2), bev=0) for x in np.arange(-15, 8, 2.75)]
        P += place(_mixer("veh_red"), (12, 0, 8), -30) + place(_porta_potty("#3a7a44"), (16, 0, -12))
        P += [B("Pallet of blocks", 1.2, 1.0, 1.0, Mat("Blocks", "#9a968c", None, "matte"), (14 + (k % 3) * 1.4, .5, -4 - (k // 3) * 1.3), bev=0) for k in range(5)]
    elif kind == "site_house_frame":
        P += [_q("Site ground", [(-W / 2, .02, D / 2), (W / 2, .02, D / 2), (W / 2, .02, -D / 2), (-W / 2, .02, -D / 2)], [(0, 0), (W / 6, 0), (W / 6, D / 6), (0, D / 6)], pad, (0, 1, 0))]
        wood = mat("Lumber", "lumber")
        P.append(B("Slab", 12, .3, 9, conc, (0, .15, 0), bev=0))
        for x in np.arange(-5.8, 6, .6):
            for z in (-4.4, 4.4): P.append(B("Stud", .1, 2.6, .1, wood, (x, 1.6, z), bev=0))
        for z in np.arange(-4.4, 4.5, .6):
            for x in (-5.8, 5.8): P.append(B("Stud", .1, 2.6, .1, wood, (x, 1.6, z), bev=0))
        P += [B("Top plate", 12, .1, .12, wood, (0, 2.95, z), bev=0) for z in (-4.4, 4.4)] + [B("Top plate", .12, .1, 9, wood, (x, 2.95, 0), bev=0) for x in (-5.8, 5.8)]
        for x in np.arange(-5.6, 5.7, 1.2):
            P += [B("Rafter", .1, .15, 5.6, wood, (x, 4.0, s * 2.3), (s * 26, 0, 0) if False else (-s * 26, 0, 0), 0) for s in (-1, 1)]
        P += [B("Lumber stack", 4.0, .12, 1.0, wood, (9, .06 + k * .13, 6), bev=0) for k in range(6)]
        P += place(_pickup("veh_blue"), (-11, 0, 9), -15) + place(_porta_potty("#2a5aa0"), (13, 0, -9))
        P += [B("Ladder", .5, 3.4, .06, Mat("Ladder", "#b0a040", None, "metal"), (6.2, 1.6, 0), (0, 0, -12), 0)]
    elif kind == "site_abandoned":
        P += _site_fence(W, D, mat("Hoarding", "hoarding_green"))
        for p in P[-10:-6]: p.at((0, 0, 0), (0, 0, 0))
        fr = _site_frame(4, 3, 3, 6, 6, 3.6, rust, 1, conc, skip={(3, 2), (0, 0)})
        _rot_about(fr[-6:], (0, 7.2, 0), (0, 0, 9)); P += place(fr, (-6, 0, -4))
        P += place(_excavator("veh_yellow_rusty", True), (10, 0, 6), 40)
        P += place(_tower_crane("lattice_rusty"), (14, 0, -10), 220)
        P += _all(_cards("Weeds", "grass_dry", 1.2, .9, 6, 8, 5), pos=(-10, 0, 8)) + _all(_cards("Weeds", "grass_dry", 1.4, 1.0, 6, 8, 6), pos=(4, 0, 10))
        P += [B("Fallen scaffold", 6, .06, .06, rust, (rng.uniform(-14, 0), .1, rng.uniform(4, 12)), (0, rng.uniform(0, 180), 0), 0) for _ in range(8)]
    P += _site_clutter(rng, kind == "site_abandoned")
    return P

def _site_clutter(rng, old):
    """Detail pass: the small things on any site: traffic cones, oil drums, pallets, a wheelbarrow, a spool of cable."""
    cone = Mat("Cone", "#d8561c" if not old else "#8a4a2a", None, "matte"); band = Mat("Reflective band", "#e8e8e0", None, "glossy")
    drum = Mat("Drum", "#2a5aa0" if not old else "#5a4a3a", None, "metal"); wood = Mat("Pallet", "#a88a5a" if not old else "#6a5a44", None, "matte")
    P = []
    for k in range(6):                                                       # a line of cones along the front
        x, z = -16 + k * 2.2, 13.2
        c = [lathe("Traffic cone", [(.2, 0), (.2, .04), (.13, .06), (.03, .7), (0, .7)], 8, cone, 'y'), lathe("Cone band", [(.095, .32), (.07, .44)], 8, band, 'y', .3, True, False),
             B("Cone base", .42, .04, .42, cone, (0, .02, 0), bev=0)]
        P += _all(c, pos=(x, .02, z)) if not (old and k % 2) else _all(c, r=(0, 0, 90), pos=(x, .22, z))
    for k in range(3):                                                       # oil drums
        P.append(lathe("Oil drum", [(0, 0), (.29, 0), (.29, .88), (0, .88)], 8, drum, 'y').at((17 - k * .65, .02, -13.5 + (k % 2) * .3)))
    for k in range(2):                                                       # pallets
        pal = [B("Pallet board", 1.2, .025, .14, wood, (0, .13, z), bev=0) for z in (-.48, -.24, 0, .24, .48)] + [B("Pallet runner", 1.2, .1, .1, wood, (0, .06, z), bev=0) for z in (-.45, 0, .45)]
        P += _all(pal, r=(0, k * 30, 0), pos=(-17 + k * 1.5, .02, -12))
    wb = [extrude("Wheelbarrow tray", [(-.4, 0), (.4, 0), (.55, .3), (-.6, .3)], .6, Mat("Barrow", "#3a6a3a" if not old else "#5a4a3a", None, "metal"), .02, .3).at((0, .35, 0)),
          lathe("Barrow wheel", [(.0, -.04), (.18, -.04), (.18, .04), (0, .04)], 8, Mat("Tyre", "#1a1a1a", None, "matte"), 'z').at((.55, .18, 0))]
    wb += [sweep("Barrow handle", [(.5, .3, s * .22), (-.4, .4, s * .25), (-1.0, .45, s * .28)], .02, Mat("Handle", "#6a6c6e", None, "metal"), 4, .3, False, True) for s in (-1, 1)]
    P += _all(wb, r=(0, 35 + (60 if old else 0), 0), pos=(-9, .02, 11))
    spool = [lathe("Cable spool", [(0, -.4), (.6, -.4), (.6, -.34), (.25, -.34), (.25, .34), (.6, .34), (.6, .4), (0, .4)], 10, wood, 'z')]
    P += _all(spool, r=(0, 0 if not old else 0, 90 if old else 0), pos=(10, .62 if not old else .42, 13))
    return P

SITES = {"site_foundation": "A 40 x 30 m site at the dig stage: a pit with rebar, an excavator digging, a dump truck, a dirt pile, blue hoarding.",
         "site_steel_frame": "A site with a four-storey steel frame (two floors slabbed), a tower crane, beams stacked, site toilets, a pickup, green hoarding.",
         "site_concrete_frame": "A site with a six-storey concrete frame, scaffold and green netting on the front, a cement mixer, pallets of blocks.",
         "site_house_frame": "An open lot with a house in timber frame: studs, top plates and rafters on a slab, lumber stacked, a pickup and a ladder.",
         "site_abandoned": "A site left for years: a rusting frame with a sagging corner, a rusted excavator and crane, weeds and fallen scaffold."}
for _k, _n in SITES.items():
    asset("buildings/construction", _k, 4400, ("custom",), _n + " Cosmetic.")(lambda k=_k: _site(k))

# ------------------------------------------------------------------ more downtown and company variety
def fcyl(name, r, y0, y1, segs, m, us=6.0, vs=7.2, a0=0.0, a1=2 * math.pi, top=None):
    """A round (or part-round) facade: u runs around the wall in metres / us."""
    P = []; arc = 0.0
    for k in range(segs):
        t0 = a0 + (a1 - a0) * k / segs; t1 = a0 + (a1 - a0) * (k + 1) / segs; L = r * (t1 - t0)
        p0 = (r * math.cos(t0), y0, r * math.sin(t0)); p1 = (r * math.cos(t1), y0, r * math.sin(t1))
        mid = ((math.cos(t0) + math.cos(t1)) / 2, 0, (math.sin(t0) + math.sin(t1)) / 2)
        P.append(_q(name, [p0, p1, (p1[0], y1, p1[2]), (p0[0], y1, p0[2])], [(arc / us, 1), ((arc + L) / us, 1), ((arc + L) / us, 1 - (y1 - y0) / vs), (arc / us, 1 - (y1 - y0) / vs)], m, mid))
        arc += L
    if top is not None:
        pts = [(r * math.cos(a0 + (a1 - a0) * k / segs), y1, r * math.sin(a0 + (a1 - a0) * k / segs)) for k in range(segs + 1)]
        cap = Part(name + " roof", [(0, y1, 0)] + pts, [(0, k + 1, k + 2) for k in range(segs)], [(0, 0)] + [(p[0] / 4, p[2] / 4) for p in pts], top, False)
        if cap.V[cap.F[0]][1][0] * 0 == 0 and np.cross(cap.V[cap.F[0][1]] - cap.V[cap.F[0][0]], cap.V[cap.F[0][2]] - cap.V[cap.F[0][0]])[1] < 0: cap.F = cap.F[:, ::-1]
        P.append(cap)
    return P

def _fm(key, *a, **k):
    return _fac("fac_" + key, lambda: mk.tex_facade(*a, seed=zlib.crc32(key.encode()) % 997, **k))

def _art_deco():
    fm = _fm("downtown_art_deco", "stone", (196, 182, 150), "tall", "worn", .12)
    tar = mat("Roof", "roof_tar"); P = []
    for (w, d, y0, y1) in ((18, 16, 0, 22), (14, 12, 22, 31), (9, 8, 31, 38), (5, 5, 38, 42)):
        P += fbox("Setback", -w / 2, w / 2, y0, y1, -d / 2, d / 2, fm, 6, 7.2, tar)
    stone = Mat("Piers", "#c8bc9c", None, "matte")
    P += [B("Pier", .6, 22, .4, stone, (x, 11, 8.1), bev=0) for x in (-8.7, -3, 3, 8.7)]
    P += [lathe("Spire", [(0, 0), (.8, 0), (.1, 9), (0, 9.2)], 8, Mat("Spire", "#a8a090", None, "metal"), 'y').at((0, 42, 0))]
    P += _awning(-3, 3, 4.2, 8, Mat("Canopy", "#2a2a28", None, "metal"), 1.8)
    return P
asset("buildings/downtown", "downtown_art_deco", 1400, ("box",), "A 42 m stepped stone tower in four setbacks with vertical piers and a spire, 1930s style.")(_art_deco)

def _l_block():
    fa = _fm("downtown_l_block_a", "brick", (170, 120, 80), "pair", "clean", .15)
    sm = _fac("shop_downtown_l_block", lambda: mk.tex_shopfront((40, 60, 70), (40, 90, 140), seed=511))
    tar = mat("Roof", "roof_tar")
    P = fbox("Wing A upper", -12, 0, 4, 16.8, -6, 6, fa, 6, 6.4, tar) + fbox("Wing A shops", -12, 0, 0, 4, -6, 6, sm, 6, 4)
    P += fbox("Wing B upper", 0, 8, 4, 10.4, -6, 14, fa, 6, 6.4, tar) + fbox("Wing B shops", 0, 8, 0, 4, -6, 14, sm, 6, 4)
    P += _awning(-11.5, -.5, 3.7, 6, Mat("Awning", "#285a8c", None, "matte")) + _rooftop(-12, 0, -6, 6, 16.8, 5, True, 2, 0, None)
    return P
asset("buildings/downtown", "downtown_l_block", 1400, ("box",), "An L-shaped tan-brick block: a five-storey wing and a three-storey wing, shops along both, a water tank.")(_l_block)

def _row_shops():
    P = []; x = -9.0
    for k, (w, fl, wall, col, win, sign) in enumerate(((5, 3, "brick", (150, 66, 48), "punched", (40, 110, 60)), (4, 2, "stucco", (200, 170, 120), "pair", (140, 40, 40)),
                                                   (6, 4, "brick", (90, 90, 96), "tall", (200, 160, 40)), (4, 3, "stucco", (120, 150, 170), "shutters", (60, 50, 90)))):
        fm = _fm("downtown_row_%d" % k, wall, col, win, "worn", .12)
        sm = _fac("shop_downtown_row_%d" % k, lambda s=sign, k=k: mk.tex_shopfront((50, 44, 40), s, "worn", seed=520 + k))
        H = 3.8 + (fl - 1) * 3.2
        P += fbox("Shop %d upper" % (k + 1), x, x + w, 3.8, H, -5, 5, fm, 6, 6.4, mat("Roof", "roof_tar")) + fbox("Shop %d front" % (k + 1), x, x + w, 0, 3.8, -5, 5, sm, w, 3.8)
        P.append(B("Cornice", w + .2, .4, 10.4, Mat("Cornice", "#%02x%02x%02x" % tuple(int(c * .7) for c in col), None, "matte"), (x + w / 2, H + .2, 0), bev=0))
        x += w
    return P
asset("buildings/downtown", "downtown_row_shops", 1400, ("box",), "A row of four attached shops, 19 m long, each a different height, material and colour.")(_row_shops)

def _glass_corner():
    fm = _fm("downtown_glass_corner", "glass", (30, 40, 44), "curtain", "clean", .3, frame=(90, 96, 100), tint=(60, 80, 90))
    cm = _fm("downtown_glass_corner_c", "concrete", (200, 196, 186), "ribbon", "clean", .2, tint=(50, 70, 80))
    P = fbox("Block", -10, 4, 0, 18, -8, 8, cm, 6, 7.2, mat("Roof", "roof_tar"))
    P += _all(fcyl("Round corner", 5, 0, 21, 10, fm, 6, 7.2, -math.pi / 2, math.pi, mat("Roof", "roof_tar")), pos=(4, 0, 3))
    P += _rooftop(-10, 4, -8, 8, 18, 9, False, 3, 0, None)
    return P
asset("buildings/downtown", "downtown_glass_corner", 1400, ("box",), "A 1960s-style concrete block with a round glass corner tower.")(_glass_corner)

def _warehouse_loft():
    fm = _fm("downtown_warehouse_loft", "brick", (130, 56, 40), "pair", "broken", .05)
    P = fbox("Loft", -14, 14, 0, 19.2, -9, 9, fm, 6, 6.4, mat("Roof", "roof_tar"))
    P += [B("Painted sign band", 20, 2.0, .05, Mat("Faded sign", "#c8c0a4", None, "matte"), (0, 17.2, 9.03), bev=0)]
    P += [B("Loading bay", 4, 4, .1, mat("Door", "garage_rusty"), (x, 2, 9.05), bev=0) for x in (-8, 8)]
    P += [lathe("Smokestack", [(0, 0), (.9, 0), (.7, 10), (0, 10.1)], 8, mat("Brick", "rock"), 'y').at((10, 19.2, -5))]
    return P
asset("buildings/downtown", "downtown_warehouse_loft", 1400, ("box",), "A six-storey old brick warehouse, 28 m long, broken windows, a faded painted sign band, loading bays.")(_warehouse_loft)

def _cyl_tower():
    fm = _fm("corp_cylinder_tower", "glass", (40, 50, 60), "curtain", "clean", .25, frame=(170, 176, 180), tint=(80, 100, 120))
    P = _all(fcyl("Tower", 11, 4, 74, 16, fm, 6, 7.2, top=mat("Roof", "roof_tar")))
    P += _all(fcyl("Lobby", 13, 0, 4, 16, _fm("corp_cyl_lobby", "glass", (30, 34, 38), "curtain", "clean", .5, tint=(36, 46, 54)), 6, 8.0))
    P += [lathe("Crown", [(0, 0), (11.2, 0), (9, 3), (0, 3.2)], 16, Mat("Crown", "#c8ccd0", None, "metal"), 'y').at((0, 74, 0))]
    P += [lathe("Antenna", [(0, 0), (.3, 0), (.05, 14), (0, 14.1)], 6, Mat("Mast", "#b0b4b8", None, "metal"), 'y').at((0, 77, 0))]
    return P
asset("buildings/company", "corp_cylinder_tower", 1200, ("cylinder", 13, 91), "A round 20-storey silver-glass tower with a metal crown and an antenna.")(_cyl_tower)

def _twin():
    fm = _fm("corp_twin_towers", "concrete", (190, 186, 176), "ribbon", "clean", .2, tint=(46, 60, 72))
    P = []
    for x, h in ((-11, 60), (11, 52)):
        P += fbox("Tower", x - 7, x + 7, 0, h, -7, 7, fm, 6, 7.2, mat("Roof", "roof_tar")) + _rooftop(x - 7, x + 7, -7, 7, h, int(h), False, 2, 0, None)
    P += fbox("Skybridge", -4, 4, 30, 34, -3, 3, _fm("corp_twin_bridge", "glass", (40, 60, 80), "curtain", "clean", .3, tint=(60, 90, 120)), 6, 8, mat("Roof", "roof_tar"))
    P += fbox("Podium", -18, 18, 0, 6, -9, 9, _fm("corp_twin_podium", "glass", (30, 34, 38), "curtain", "clean", .4, tint=(36, 46, 54)), 6, 12, mat("Roof", "roof_tar"))
    return P
asset("buildings/company", "corp_twin_towers", 1200, ("box",), "Two pale concrete towers of different heights (60 and 52 m) on a glass podium, joined by a glass skybridge.")(_twin)

def _brutal():
    fm = _fm("corp_brutalist", "concrete", (130, 128, 120), "punched", "worn", .1, frame=(110, 108, 100))
    P = fbox("Core", -8, 8, 0, 8, -8, 8, _fm("corp_brutal_core", "concrete", (110, 108, 102), "none", "worn", 0), 6, 7.2)
    for k, (w, y0, y1) in enumerate(((22, 8, 14), (28, 14, 22), (34, 22, 32))):
        P += fbox("Tier", -w / 2, w / 2, y0, y1, -w / 2 + 4, w / 2 - 4, fm, 6, 7.2, mat("Roof", "roof_tar"))
    P += [B("Pilotis", 1.2, 8, 1.2, Mat("Concrete", "#7a7872", None, "matte"), (x, 4, z), bev=0) for x in (-10, 10) for z in (-6, 6)]
    return P
asset("buildings/company", "corp_brutalist", 1200, ("box",), "A grey concrete brutalist office, wider at each floor going up, standing on a core and pillars.")(_brutal)

def _campus():
    fm = _fm("corp_campus", "concrete", (226, 222, 212), "ribbon", "clean", .25, frame=(200, 200, 196), tint=(60, 84, 96))
    tar = mat("Roof", "roof_tar"); P = []
    for (x0, x1, z0, z1) in ((-30, 30, 10, 20), (-30, -20, -20, 10), (20, 30, -20, 10)):
        P += fbox("Wing", x0, x1, 0, 11, z0, z1, fm, 6, 7.4, tar)
    P += _all(fcyl("Atrium", 8, 0, 14, 12, _fm("corp_campus_atrium", "glass", (40, 60, 70), "curtain", "clean", .3, tint=(60, 100, 110)), 6, 9.0, top=tar), pos=(0, 0, 4))
    P += _flat_decal("Lawn", "ground_grass", 36, 26, 4, .02)
    P[-1].at((0, 0, -6)); P.append(B("Blank company sign", 8, 1.4, .5, Mat("Sign", "#d8d8d4", None, "matte"), (0, .7, -24), bev=0))
    return P
asset("buildings/company", "corp_campus", 1200, ("box",), "A low white three-storey office campus in a U around a lawn, with a round glass atrium.")(_campus)

def _wedge_top():
    fm = _fm("corp_wedge_top", "glass", (20, 24, 30), "curtain", "clean", .15, frame=(40, 44, 50), tint=(28, 34, 44))
    P = fbox("Tower", -12, 12, 0, 66, -10, 10, fm, 6, 7.2)
    rm = _fm("corp_wedge_roof", "glass", (20, 24, 30), "curtain", "clean", .05, frame=(40, 44, 50), tint=(28, 34, 44))
    P += [_q("Slanted crown", [(-12, 66, 10), (12, 66, 10), (12, 82, -10), (-12, 82, -10)], [(0, 1), (4, 1), (4, -2), (0, -2)], rm, (0, 1, 1))]
    for x, s in ((-12, -1), (12, 1)):
        t = Part("Crown side", [(x, 66, 10), (x, 66, -10), (x, 82, -10)], [(0, 1, 2)], [(0, 1), (3.3, 1), (3.3, -1.2)], rm, False)
        if np.cross(t.V[1] - t.V[0], t.V[2] - t.V[0])[0] * s < 0: t.F = t.F[:, ::-1]
        P.append(t)
    P += fbox("Crown back", -12, 12, 66, 82, -10, -10, rm, 6, 7.2, None, "n")
    P.append(B("Canopy", 10, .3, 3.0, Mat("Canopy", "#1a1c1e", None, "metal"), (0, 4.0, 11.5), bev=0))
    return P
asset("buildings/company", "corp_wedge_top", 1200, ("box",), "An 82 m dark-glass tower with a sharply slanted crown.")(_wedge_top)

# ================================================================== cars: 12 types x 3 colours. Front at +X, pivot on the ground at the centre.
def _loft(name, stations, ring, m, cap=True, uscale=1.0):
    """Join cross-sections: stations [(x, params)], ring(params) -> [(y, z), ...] the same count each time."""
    R = [ring(*s[1:]) for s in stations]; n = len(R[0]); V = []; UV = []; F = []
    for i, (s, r) in enumerate(zip(stations, R)):
        for j, (y, z) in enumerate(r):
            V.append((s[0], y, z)); UV.append((s[0] / uscale, j / (n - 1) if n > 1 else 0))
    for i in range(len(R) - 1):
        for j in range(n):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            F += [(a, b, c), (a, c, d)]
    if cap:
        for i, flip in ((0, True), (len(R) - 1, False)):
            ctr = len(V); cy = np.mean([p[0] for p in R[i]]); V.append((stations[i][0], cy, 0)); UV.append((.5, .5))
            for j in range(n):
                f = (ctr, i * n + j, i * n + (j + 1) % n); F.append(f[::-1] if flip else f)
    p = Part(name, V, F, UV, m, False); return p.fix_winding()

def _body_ring(yb, yt, hw, tuck=.1, crown=.04):
    """Lower-body section: chamfered sill, straight side, rounded shoulder."""
    return [(yb, -hw * .86), (yb + tuck, -hw), (yt - crown * 2, -hw), (yt, -hw * .9), (yt + crown * .5, 0) if False else (yt, hw * .9), (yt - crown * 2, hw), (yb + tuck, hw), (yb, hw * .86)]

def _gh_ring(y0, y1, hw0, hw1):
    return [(y0, -hw0), (y1, -hw1), (y1, hw1), (y0, hw0)]

def _wheel(tm, rim, r, w, x, z, hub=None):
    t = lathe("Tyre", [(r * .62, -w / 2), (r * .97, -w / 2), (r, 0), (r * .97, w / 2), (r * .62, w / 2)], 10, tm, 'z', .3, False, False)
    face = lathe("Rim", [(0, w / 2 - .01), (r * .4, w / 2 + .004), (r * .62, w / 2 - .005)], 10, rim, 'z', .3, False, False)
    if z < 0: face.at((0, 0, 0), (0, 180, 0))
    P = [t.at((x, r, z)), face.at((x, r, z))]
    if hub is not None: P.append(lathe("Hub", [(0, w / 2 + .01), (r * .18, w / 2 + .01), (r * .18, w / 2 - .01)], 6, hub, 'z', .3, False, False).at((0, 0, 0), (0, 180 if z < 0 else 0, 0)).at((x, r, z)))
    return P

CHROME = Mat("Chrome", "#c8ccd0", None, "metal"); BLACK = Mat("Black trim", "#1c1c1e", None, "matte"); GLASS = Mat("Car glass", "#1e262e", None, "glossy")
HEAD = Mat("Headlights", "#e8e4c8", None, "glossy"); TAIL = Mat("Taillights", "#a01c18", None, "glossy"); PLATE = Mat("Plate", "#d8d6c8", None, "matte")

def _car_base(c, paint):
    """Shared car builder. c: dict with L, W, wheels (xr, xf), r, body [(x, yb, yt, hw)], gh [(x, y0, y1, hw0, hw1)] (or None), pillars, extras."""
    pm = mat("Paint", paint); tm = mat("Tyre", "tread"); rim = c.get("rim", CHROME); hw = c["W"] / 2
    P = [_loft("Body", c["body"], lambda yb, yt, w: _body_ring(yb, yt, w, c.get("tuck", .1)), pm, uscale=1.0)]
    if c.get("gh"):
        P.append(_loft("Windows", c["gh"], _gh_ring, GLASS))
        g = c["gh"]; rt = [(s[0], s[2] + .012, s[4] + .012) for s in g[c.get("roof_from", 1):c.get("roof_to", len(g) - 1) + 1]]
        if len(rt) >= 2:
            V = []; F = []
            for i, (x, y, w) in enumerate(rt): V += [(x, y, -w), (x, y, w)]
            for i in range(len(rt) - 1): F += [(2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1)]
            roof = Part("Roof", V, F, [(v[0], v[2]) for v in V], c.get("roof_mat", pm), False)
            if np.cross(roof.V[F[0][1]] - roof.V[F[0][0]], roof.V[F[0][2]] - roof.V[F[0][0]])[1] < 0: roof.F = roof.F[:, ::-1]
            P.append(roof)
        for idx in c.get("pillars", range(len(g))):
            x, y0, y1, w0, w1 = g[idx]
            nx = g[min(idx + 1, len(g) - 1)][0] - g[max(idx - 1, 0)][0]
            for s in (-1, 1):
                P.append(sweep("Pillar", [(x, y0 - .02, s * (w0 + .012)), (x, y1 + .01, s * (w1 + .012))], .035, pm, 4, .2, False, True))
    for x in c["wheels"]:
        for s in (-1, 1):
            zz = s * (hw - c.get("track_in", .12))
            P.append(lathe("Arch", [(0, 0), (c["r"] + .07, 0)], 10, BLACK, 'z', .3, False, False).at((0, 0, 0), (0, 0 if s > 0 else 180, 0)).at((x, c["r"] + .02, s * (hw + .004))))
            P += _wheel(tm, rim, c["r"], c.get("tw", .22), x, zz + s * (c.get("tw", .22) / 2 - .06), c.get("hub"))
    L = c["L"]; fb = c["body"][-1]; rb = c["body"][0]
    bm = c.get("bumper", CHROME)
    P += [B("Front bumper", .14, .16, 2 * fb[3] + .06, bm, (fb[0] + .03, fb[1] + .16, 0), bev=.02), B("Rear bumper", .14, .16, 2 * rb[3] + .06, bm, (rb[0] - .03, rb[1] + .16, 0), bev=.02)]
    hy = c.get("head_y", fb[2] - .14)
    if c.get("round_lights"):
        P += [lathe("Headlight", [(0, 0), (.1, 0), (.1, .03), (0, .04)], 8, HEAD, 'x').at((fb[0] + .005, hy, s * fb[3] * .7)) for s in (-1, 1)]
    else:
        P += [B("Headlight", .04, c.get("head_h", .12), c.get("head_w", .32), HEAD, (fb[0] + .01, hy, s * fb[3] * .68), bev=0) for s in (-1, 1)]
    P += [B("Grille", .04, c.get("grille_h", .14), fb[3] * c.get("grille_w", .8), c.get("grille", CHROME), (fb[0] + .012, hy - .01, 0), bev=0)]
    P += [B("Taillight", .04, .12, c.get("tail_w", .3), TAIL, (rb[0] - .01, rb[2] - .14, s * rb[3] * .7), bev=0) for s in (-1, 1)]
    P += [B("Plate", .02, .12, .3, PLATE, (rb[0] - .07, rb[1] + .32, 0), bev=0)]
    if c.get("gh"):
        mx = c["gh"][0][0] + .1
        P += [B("Mirror", .1, .08, .14, BLACK, (mx, c["gh"][0][1] + .05, s * (c["gh"][0][3] + .1)), bev=.01) for s in (-1, 1)]
    return P, pm

def _sedan_full(paint):
    c = dict(L=5.4, W=2.0, r=.36, wheels=(-1.45, 1.6), tw=.23,
             body=[(-2.7, .3, .82, .96), (-2.55, .28, .9, 1.0), (-1.0, .27, .92, 1.0), (1.2, .27, .92, 1.0), (2.55, .3, .86, .98), (2.7, .34, .8, .94)],
             gh=[(1.1, .92, .94, .94, .9), (.35, .92, 1.42, .92, .8), (-.9, .92, 1.43, .92, .8), (-1.55, .92, .95, .94, .9)], pillars=(1, 2), head_w=.4, grille_w=1.0)
    P, pm = _car_base(c, paint)
    P += [B("Vinyl roof", 1.3, .02, 1.62, Mat("Vinyl roof", "#2c2a28", None, "matte"), (-.3, 1.445, 0), bev=0)]
    return P
def _muscle(paint):
    c = dict(L=4.8, W=1.9, r=.36, wheels=(-1.3, 1.45), tw=.28, rim=Mat("Mag rims", "#8a8c90", None, "metal"),
             body=[(-2.4, .3, .84, .9), (-2.2, .28, .9, .95), (-.6, .27, .86, .95), (1.4, .27, .86, .93), (2.3, .3, .82, .9), (2.4, .34, .76, .86)],
             gh=[(.95, .86, .88, .86, .82), (.2, .86, 1.3, .84, .7), (-.6, .86, 1.3, .84, .7), (-1.9, .88, .9, .88, .86)], pillars=(1,), grille=BLACK, head_w=.24, round_lights=True, grille_w=.9)
    P, pm = _car_base(c, paint)
    P += [B("Hood scoop", .7, .08, .4, pm, (1.6, .91, 0), bev=.02), B("Spoiler", .12, .06, 1.6, BLACK, (-2.3, .98, 0), bev=0)] + [B("Spoiler post", .04, .08, .04, BLACK, (-2.3, .92, s * .7), bev=0) for s in (-1, 1)]
    P += [B("Racing stripe", 4.0, .005, .3, Mat("Stripes", "#f0ece0", None, "matte"), (-.1, .905, 0), bev=0)]
    return P
def _hatch(paint):
    c = dict(L=3.9, W=1.65, r=.3, wheels=(-1.2, 1.25), tw=.18, rim=Mat("Steel wheels", "#9a9a98", None, "metal"),
             body=[(-1.95, .3, .86, .8), (-1.85, .28, .9, .82), (1.4, .27, .86, .82), (1.9, .3, .78, .8), (1.95, .34, .72, .76)],
             gh=[(1.35, .86, .88, .8, .76), (.55, .86, 1.36, .79, .68), (-1.2, .88, 1.37, .8, .68), (-1.9, .9, .96, .82, .78)], pillars=(1, 2), bumper=BLACK, grille=BLACK, head_w=.26, round_lights=False)
    return _car_base(c, paint)[0]
def _wagon(paint):
    c = dict(L=4.8, W=1.75, r=.32, wheels=(-1.4, 1.35), tw=.2,
             body=[(-2.4, .3, .86, .85), (-2.3, .28, .9, .87), (1.5, .27, .9, .87), (2.35, .3, .82, .86), (2.4, .34, .76, .82)],
             gh=[(1.35, .9, .92, .85, .8), (.65, .9, 1.42, .84, .72), (-.4, .9, 1.43, .84, .72), (-2.25, .9, 1.42, .85, .74), (-2.35, .9, .95, .86, .82)], pillars=(1, 2, 3), head_w=.36, grille_w=.95, roof_to=3)
    P, pm = _car_base(c, paint)
    P += [B("Roof rail", 2.6, .05, .04, CHROME, (-.8, 1.47, s * .66), bev=0) for s in (-1, 1)]
    return P
def _pickup2(paint):
    c = dict(L=5.3, W=2.0, r=.4, wheels=(-1.75, 1.55), tw=.26, rim=Mat("Steel wheels", "#a0a09c", None, "metal"),
             body=[(-.6, .45, 1.06, .98), (1.6, .45, 1.06, 1.0), (2.55, .45, 1.0, .98), (2.65, .5, .95, .94)],
             gh=[(1.45, 1.06, 1.08, .96, .92), (.85, 1.06, 1.72, .95, .84), (-.45, 1.06, 1.73, .95, .84), (-.55, 1.06, 1.08, .96, .92)], pillars=(1, 2), head_w=.4, grille_w=1.1, head_y=.88)
    P, pm = _car_base(c, paint)
    P = [p for p in P if p.name not in ("Rear bumper", "Taillight", "Plate")]
    P += [B("Bed side", 2.05, .55, .06, pm, (-1.65, .8, s * .97), bev=.01) for s in (-1, 1)]
    P += [B("Bed floor", 2.05, .05, 1.9, BLACK, (-1.65, .55, 0), bev=0), B("Tailgate", .06, .55, 1.94, pm, (-2.66, .8, 0), bev=.01), B("Rear bumper", .14, .16, 2.0, CHROME, (-2.72, .5, 0), bev=.02)]
    P += [B("Taillight", .04, .3, .1, TAIL, (-2.68, .85, s * .92), bev=0) for s in (-1, 1)] + [B("Bed under", 2.05, .3, 1.9, pm, (-1.65, .4, 0), bev=0)]
    return P
def _suv(paint):
    c = dict(L=4.5, W=1.95, r=.4, wheels=(-1.3, 1.3), tw=.28, rim=Mat("Steel wheels", "#d0d0cc", None, "metal"), bumper=Mat("Bumper", "#2a2a2a", None, "matte"),
             body=[(-2.25, .5, 1.12, .94), (1.85, .5, 1.12, .96), (2.25, .52, 1.06, .94)],
             gh=[(1.25, 1.12, 1.14, .94, .9), (.75, 1.12, 1.85, .93, .86), (-2.1, 1.12, 1.86, .93, .86), (-2.2, 1.12, 1.15, .94, .9)], pillars=(1, 2), round_lights=True, grille=BLACK, head_y=.92, grille_h=.22, roof_mat=Mat("White top", "#e8e6de", None, "matte"))
    P, pm = _car_base(c, paint)
    P += _wheel(mat("Tyre", "tread"), Mat("Spare cover", "#2a2a2a", None, "matte"), .38, .26, 0, 0)
    for p in P[-2:]: p.at((0, -.38, 0), (0, 90, 0)).at((-2.42, .95, 0))
    return P
def _minivan(paint):
    c = dict(L=4.9, W=1.9, r=.33, wheels=(-1.45, 1.45), tw=.21, bumper=Mat("Bumper", "#5a5a5c", None, "matte"), grille=Mat("Grille", "#5a5a5c", None, "matte"),
             body=[(-2.45, .32, .98, .93), (-2.3, .3, 1.0, .94), (1.7, .3, .98, .94), (2.45, .34, .8, .9)],
             gh=[(1.9, .82, .86, .9, .86), (.7, .98, 1.72, .92, .82), (-2.3, 1.0, 1.75, .93, .82), (-2.42, .98, 1.1, .93, .88)], pillars=(1, 2), head_y=.66, head_w=.34)
    P, pm = _car_base(c, paint)
    P += [B("Sliding door track", 1.4, .03, .02, BLACK, (-.1, 1.0, .95), bev=0)]
    if paint.endswith("_c"): P += [B("Wood-look side trim", 4.0, .16, .02, Mat("Woodgrain", "#7a4e2c", None, "matte"), (-.2, .62, s * .955), bev=0) for s in (-1, 1)]
    return P
def _bug(paint):
    def ring(yb, yt, w, *_):
        return [(yb, -w * .8), (yb + .15, -w), (yt - .2, -w * .96), (yt - .05, -w * .75), (yt, -w * .3), (yt, w * .3), (yt - .05, w * .75), (yt - .2, w * .96), (yb + .15, w), (yb, w * .8)]
    pm = mat("Paint", paint); tm = mat("Tyre", "tread")
    body = [(-2.0, .4, .7, .5), (-1.85, .32, .98, .7), (-1.3, .3, 1.1, .76), (-.3, .3, 1.12, .76), (.9, .3, .98, .76), (1.6, .34, .86, .7), (2.0, .42, .7, .5)]
    P = [_loft("Body", body, lambda yb, yt, w: ring(yb, yt, w), pm)]
    gh = [(-1.4, 1.02, 1.08, .7, .66), (-1.05, 1.02, 1.42, .7, .5), (.0, 1.04, 1.5, .7, .52), (.55, 1.04, 1.1, .72, .66)]
    P.append(_loft("Windows", gh, _gh_ring, GLASS))
    P.append(_loft("Roof", [(-1.0, 1.4, 1.43, .52, .44), (-.05, 1.47, 1.52, .53, .45)], _gh_ring, pm))
    for x in (-1.2, 1.2):
        for s in (-1, 1):
            arc = [(.46 * math.cos(math.radians(a)), .42 * math.sin(math.radians(a))) for a in range(0, 181, 30)]
            P.append(extrude("Fender", arc + [(-.3, -.02), (.3, -.02)][::-1] if False else arc, .3, pm, .03, .3).at((x, .34, s * .7)))
            P += _wheel(tm, Mat("Hubcaps", "#d0d4d8", None, "metal"), .32, .18, x, s * .7)
    P += [lathe("Headlight", [(0, 0), (.09, 0), (.08, .05), (0, .06)], 8, HEAD, 'x').at((1.72, .78, s * .55)) for s in (-1, 1)]
    P += [B("Bumper", .06, .08, 1.5, CHROME, (x, .45, 0), bev=.01) for x in (2.02, -2.02)] + [B("Taillight", .05, .14, .08, TAIL, (-1.75, .86, s * .6), bev=0) for s in (-1, 1)]
    P += [B("Engine lid vents", .2, .02, .3, BLACK, (-1.7, .97, 0), (0, 0, 35), 0)]
    return P
def _van(paint):
    c = dict(L=5.4, W=2.0, r=.38, wheels=(-1.6, 1.75), tw=.24, rim=Mat("Steel wheels", "#a0a09c", None, "metal"),
             body=[(-2.7, .4, 2.05, .98), (1.45, .4, 2.05, .99), (1.6, .42, 2.0, .99), (2.55, .42, 1.05, .98), (2.7, .46, .98, .94)],
             gh=[(2.45, 1.05, 1.08, .97, .94), (1.62, 1.05, 1.82, .97, .9), (1.4, 1.05, 1.83, .98, .9), (1.3, 1.05, 1.1, .99, .96)], pillars=(), head_y=.84, head_w=.3, grille_w=1.0)
    P, pm = _car_base(c, paint)
    for s in (-1, 1):
        P += [B("Side door seam", .02, 1.5, .01, BLACK, (x, 1.15, s * .99), bev=0) for x in (-.4, .8)] + [B("Side door seam", 1.2, .02, .01, BLACK, (.2, y, s * .99), bev=0) for y in (.4, 1.9)]
        P.append(B("Door handle", .12, .03, .02, CHROME, (.65, 1.15, s * 1.0), bev=0))
    P += [B("Rear door seam", .01, 1.5, .02, BLACK, (-2.71, 1.15, 0), bev=0)]
    P += [B("Rear window", .02, .4, .7, GLASS, (-2.71, 1.62, s * .4), bev=0) for s in (-1, 1)]
    return P
def _sports(paint):
    c = dict(L=4.4, W=1.85, r=.33, wheels=(-1.3, 1.25), tw=.27, rim=Mat("Alloys", "#b0b4b8", None, "metal"), bumper=Mat("Bumper", "#26262a", None, "matte"),
             body=[(-2.2, .25, .78, .92), (-1.9, .24, .82, .93), (.0, .24, .76, .93), (1.6, .25, .62, .92), (2.2, .26, .52, .86)],
             gh=[(.75, .74, .76, .84, .8), (-.05, .77, 1.18, .82, .64), (-.85, .78, 1.18, .82, .64), (-1.75, .8, .84, .86, .82)], pillars=(1,), grille=BLACK, head_y=.48, head_w=.5, head_h=.05, grille_h=.06)
    P, pm = _car_base(c, paint)
    P += [B("Pop-up light", .3, .05, .3, pm, (1.7, .62, s * .55), (0, 0, -8), 0) for s in (-1, 1)] + [B("Side vent", .4, .1, .01, BLACK, (.65, .55, s * .935), bev=0) for s in (-1, 1)]
    return P
def _jeep(paint):
    pm = mat("Paint", paint); tm = mat("Tyre", "tread")
    P = [B("Tub", 2.6, .7, 1.5, pm, (-.45, .95, 0), bev=.03), B("Hood", 1.4, .5, 1.3, pm, (1.5, 1.05, 0), bev=.04), B("Grille", .05, .55, 1.0, pm, (2.21, 1.02, 0), bev=0)]
    P += [B("Grille slot", .02, .38, .05, BLACK, (2.24, 1.04, z), bev=0) for z in np.arange(-.32, .33, .13)]
    P += [lathe("Headlight", [(0, 0), (.1, 0), (.1, .03), (0, .04)], 8, HEAD, 'x').at((2.235, 1.05, s * .43)) for s in (-1, 1)]
    P += [B("Fender", 1.0, .06, .36, BLACK if False else pm, (x, 1.08, s * .92), bev=.01) for x in (1.45, -1.2) for s in (-1, 1)]
    P += [B("Windscreen frame", .05, .55, 1.4, pm, (.75, 1.6, 0), (0, 0, 12), 0), B("Windscreen", .02, .45, 1.3, GLASS, (.76, 1.6, 0), (0, 0, 12), 0)]
    P += [sweep("Roll bar", [(-.2, 1.25, s * .68), (-.2, 1.85, s * .68)], .04, BLACK, 4, .3, False, True) for s in (-1, 1)] + [sweep("Roll bar", [(-.2, 1.85, -.68), (-.2, 1.85, .68)], .04, BLACK, 4, .3, False, True)]
    P += [B("Seat", .5, .6, .5, BLACK, (-.1, 1.4, s * .35), bev=.03) for s in (-1, 1)]
    for x in (-1.2, 1.45):
        for s in (-1, 1): P += _wheel(tm, Mat("Steel wheels", "#2a2a2a", None, "metal"), .4, .3, x, s * .8)
    sp = _wheel(tm, Mat("Steel wheels", "#2a2a2a", None, "metal"), .38, .26, 0, 0)
    for p in sp: p.at((0, -.38, 0), (0, 90, 0)).at((-1.92, 1.05, 0))
    P += sp + [B("Bumper", .14, .14, 1.7, BLACK, (x, .6, 0), bev=0) for x in (2.28, -1.82)] + [B("Taillight", .03, .1, .08, TAIL, (-1.76, 1.0, s * .68), bev=0) for s in (-1, 1)]
    return P
def _compact(paint):
    c = dict(L=4.4, W=1.7, r=.3, wheels=(-1.3, 1.3), tw=.19, rim=Mat("Hubcaps", "#b8bcc0", None, "metal"), bumper=None,
             body=[(-2.2, .28, .82, .82), (-2.05, .26, .86, .84), (1.3, .25, .82, .85), (2.1, .27, .7, .83), (2.2, .32, .64, .78)],
             gh=[(1.2, .8, .82, .82, .78), (.45, .84, 1.36, .81, .66), (-.85, .85, 1.37, .81, .66), (-1.55, .86, .88, .83, .8)], pillars=(1, 2), grille=BLACK, head_w=.38, head_h=.1)
    c["bumper"] = Mat("Bumper", "#3a3a3c", None, "matte")
    return _car_base(c, paint)[0]

CARS = {  # key: (builder, colours (rgb, dirt), budget, note)
    "car_sedan_fullsize": (_sedan_full, (((22, 30, 60), .2), ((210, 206, 196), .3), ((110, 26, 30), .25)), 1200, "A big four-door sedan with a long hood and trunk, chrome bumpers and a vinyl roof (inspired by 80s-90s American full-size sedans)."),
    "car_muscle_coupe": (_muscle, (((200, 120, 20), .1), ((30, 80, 50), .15), ((20, 20, 22), .1)), 1200, "A late-60s style muscle coupe: long hood with a scoop, fastback roof, rear spoiler, racing stripes, wide tyres."),
    "car_hatchback": (_hatch, (((220, 210, 60), .2), ((60, 110, 150), .2), ((180, 40, 30), .25)), 1200, "A small boxy three-door hatchback (inspired by 70s-80s European hatches), black bumpers, steel wheels."),
    "car_station_wagon": (_wagon, (((150, 130, 90), .25), ((90, 40, 34), .3), ((70, 100, 90), .2)), 1200, "A long square-backed station wagon with roof rails (inspired by 80s Swedish wagons)."),
    "car_pickup": (_pickup2, (((180, 30, 28), .35), ((40, 60, 110), .35), ((230, 228, 220), .4)), 1200, "A full-size 90s pickup with an open bed, tailgate and chrome grille."),
    "car_suv_boxy": (_suv, (((30, 60, 40), .4), ((200, 120, 40), .35), ((90, 30, 34), .35)), 1200, "A boxy two-door 4x4 with a white top, round headlights and a spare wheel on the back (inspired by 70s-80s full-size 4x4s)."),
    "car_minivan": (_minivan, (((80, 30, 40), .25), ((170, 170, 166), .25), ((40, 60, 80), .25)), 1200, "A 90s one-box minivan with a sliding door; the third colour has wood-look side trim."),
    "car_beetle": (_bug, (((140, 190, 200), .2), ((220, 200, 120), .2), ((150, 30, 26), .25)), 1200, "A small rounded rear-engined bug with separate round fenders and chrome bumpers (inspired by the classic air-cooled bug)."),
    "car_panel_van": (_van, (((230, 228, 220), .4), ((60, 70, 80), .35), ((120, 90, 50), .4)), 1200, "A full-size panel van with no rear side windows, double rear doors (inspired by 80s American work vans)."),
    "car_sports_wedge": (_sports, (((200, 20, 20), .1), ((230, 230, 226), .1), ((20, 20, 22), .1)), 1200, "A low wedge-shaped sports car with pop-up headlights and a long glass hatch (inspired by 80s sports cars)."),
    "car_jeep": (_jeep, (((60, 80, 50), .45), ((200, 180, 120), .4), ((30, 30, 34), .4)), 1200, "An open-top off-roader: flat fenders, seven-slot grille, round lights, roll bar, spare wheel (inspired by military-descended utility 4x4s)."),
    "car_compact_sedan": (_compact, (((160, 160, 166), .2), ((40, 90, 70), .2), ((150, 40, 60), .2)), 1200, "A 90s compact four-door sedan with smooth body-coloured lines and hubcaps."),
}
for _k, (_fn, _cols, _bud, _note) in CARS.items():
    for _i, ((_rgb, _dirt), _suffix) in enumerate(zip(_cols, "abc")):
        _tk = "paint_%s_%s" % (_k, _suffix)
        TEXTURES[_tk] = (lambda rgb=_rgb, d=_dirt, s=_i: mk.tex_vehicle_paint(rgb, d, 0.0, seed=600 + s))
        _cname = "#%02x%02x%02x" % _rgb
        asset("vehicles/cars", "%s_%s" % (_k, _suffix), _bud, ("box",), _note + " Colour %s (%s)." % (_suffix.upper(), _cname))(lambda fn=_fn, tk=_tk: fn(tk))

# ================================================================== gameplay props. Moving parts are separate nodes ("Door", "Door L", "Lid" ...) so the game can swing them;
# each note gives the hinge line in model space.
TEXTURES.update({"locker_grey": lambda: mk.tex_paint((112, 122, 128), .1, seed=700, scratches=8), "locker_green_rusty": lambda: mk.tex_paint((70, 100, 84), .5, seed=701),
                 "dumpster_green": lambda: mk.tex_paint((40, 84, 56), .35, seed=702), "dumpster_blue": lambda: mk.tex_paint((40, 64, 110), .3, seed=703),
                 "safe_black": lambda: mk.tex_paint((34, 36, 38), .05, seed=704, scratches=4), "safe_green": lambda: mk.tex_paint((50, 70, 60), .2, seed=705, scratches=6),
                 "lockbox_red": lambda: mk.tex_paint((150, 40, 34), .2, seed=706), "cloth_white": lambda: mk.tex_paint((214, 208, 196), 0, seed=707, scratches=0)})
FLAME = Mat("Flame", "#ffcc66", None, "glow"); FLAME_RED = Mat("Flare flame", "#ff4030", None, "glow")

def _hollow(name, W, H, D, m, inner, back=True):
    """An open-fronted box (front at +Z) with a dark inside, so a player fits in it."""
    t = .025
    P = [B(name + " side", t, H, D, m, (s * (W / 2 - t / 2), H / 2, 0), bev=0) for s in (-1, 1)]
    P += [B(name + " top", W, t, D, m, (0, H - t / 2, 0), bev=0), B(name + " floor", W, t, D, m, (0, t / 2, 0), bev=0)]
    if back: P.append(B(name + " back", W, H, t, m, (0, H / 2, -D / 2 + t / 2), bev=0))
    P += [_q("Inside", [(-W / 2 + t, t, -D / 2 + t + .002), (W / 2 - t, t, -D / 2 + t + .002), (W / 2 - t, H - t, -D / 2 + t + .002), (-W / 2 + t, H - t, -D / 2 + t + .002)], [(0, 1), (1, 1), (1, 0), (0, 0)], inner, (0, 0, 1))]
    return P

def _closet(state, fin):
    w = mat("Wood", "furn_wood_" + fin); dark = Mat("Inside", "#141210", None, "matte"); knob = Mat("Knob", "#8a7444", None, "metal")
    W, H, D = 1.2, 2.3, .9
    P = _hollow("Closet", W, H, D, w, dark)
    P += [B("Face frame", .08, H, .04, w, (s * (W / 2 - .04), H / 2, D / 2), bev=.008) for s in (-1, 1)] + [B("Face frame top", W, .12, .04, w, (0, H - .06, D / 2), bev=.008)]
    P += [B("Hinge", .02, .08, .03, knob, (-W / 2 + .07, y, D / 2 + .03), bev=0) for y in (.3, 1.15, 2.0)] + [B("Kick plate", W - .16, .1, .02, w, (0, .05, D / 2 + .01), bev=.006)]
    P += [sweep("Rail", [(-.5, 1.95, 0), (.5, 1.95, 0)], .012, knob, 5, .2, False, True)]
    cloth = [mat("Coat", "fabric_brown"), mat("Coat", "fabric_blue"), mat("Coat", "fabric_red")]
    P += [mk.blob("Hanging coat", .2, .5, .09, cloth[k], 60 + k, 7, (-50, 0, 50), .15).at((-.35 + k * .3, 1.42, -.05)) for k in range(3)]
    door = [B("Door", 1.04, 2.14, .035, w, (0, 0, 0), bev=.004)] + [B("Door slat", .9, .03, .02, Mat("Slat shadow", "#1a1612", None, "matte"), (0, y, .02), bev=0) for y in np.arange(.2, .95, .09)]
    door += [B("Knob", .03, .05, .04, knob, (.44, 0, .03), bev=0)]
    for p in door: p.name = "Door" if p.name != "Knob" else "Door knob"; p.at((W / 2 - .08 - .52 + 0, 1.13, D / 2 + .02))
    for p in door: p.at((0, 0, 0)); p.V[:, 0] -= 0
    door[-1].at((0, -1.13 + 1.05, 0)) if False else None
    if state == "open": _rot_about(door, (-.52, 0, D / 2 + .02), (0, 105, 0))
    return P + door
for _st in ("closed", "open"):
    for _f in ("light", "dark"):
        asset("gameplay/hiding", "hide_closet_%s_%s" % (_f, _st), 600, ("custom",), "A walk-in closet the player can hide in (1.2 x 2.3 x 0.9 m, 1.0 m clear inside), louvred door to see out, coats hanging. %s, door %s. The 'Door' node hinges on the vertical line x = -0.52, z = 0.47." % (_f.capitalize() + " wood", _st))(lambda st=_st, f=_f: _closet(st, f))

def _locker(state, paint, n=1):
    m = mat("Locker", paint); dark = Mat("Inside", "#121416", None, "matte"); P = []
    W, H, D = .6, 1.9, .55
    for i in range(n):
        x = (i - (n - 1) / 2) * W
        body = _hollow("Locker", W, H, D, m, dark)
        dr = [B("Door", W - .04, H - .1, .02, m, (0, 0, 0), bev=.003)] + [B("Vent", .3, .015, .01, BLACK, (0, y, .012), bev=0) for y in (.7, .74, .78, .82)] + [B("Handle", .03, .12, .03, CHROME, (.22, 0, .02), bev=.004)]
        dr += [B("Number plate", .08, .04, .004, CHROME, (0, .55, .012), bev=0), B("Hasp", .03, .05, .012, CHROME, (.22, .12, .016), bev=0),
               lathe("Hasp loop", [(0, 0), (.008, 0), (.008, .02), (0, .022)], 4, CHROME, 'z').at((.22, .15, .02))]
        dr += [B("Hinge", .015, .1, .02, CHROME, (-W / 2 + .03, y, .0), bev=0) for y in (-.6, .6)]
        for p in dr: p.name = "Door %d" % (i + 1) if p.name == "Door" else ("Door %d %s" % (i + 1, p.name.lower())); p.at((x, H / 2, D / 2 + .01))
        hide = state == "open" and i == (n // 2)
        if hide or (state == "dented" and i == 0): _rot_about(dr, (x - W / 2 + .02, 0, D / 2 + .01), (0, -100 if hide else -25, 0))
        if state == "dented" and i == n - 1: _rot_about(dr, (x, H / 2, D / 2), (0, 0, 4))
        P += _all(body, pos=(x, 0, 0)) + dr
    P += [B("Vent bank top", n * W, .04, D, m, (0, H + .02, 0), bev=0)]
    return P
asset("gameplay/hiding", "hide_locker_single", 300, ("box", .6, 1.95, .55), "A tall grey metal locker a player fits in, door with vents to see out. 'Door 1' hinges at x = -0.28, z = 0.285.")(lambda: _locker("closed", "locker_grey"))
asset("gameplay/hiding", "hide_locker_row", 800, ("box", 1.8, 1.95, .55), "A row of three grey lockers; the middle one is the hiding spot. 'Door N' nodes hinge on their left edge.")(lambda: _locker("closed", "locker_grey", 3))
asset("gameplay/hiding", "hide_locker_row_open", 800, ("box", 1.8, 1.95, .55), "The locker row with the middle door open.")(lambda: _locker("open", "locker_grey", 3))
asset("gameplay/hiding", "hide_locker_row_rusty", 800, ("box", 1.8, 1.95, .55), "A rusting green locker row, one door sprung, one bent.")(lambda: _locker("dented", "locker_green_rusty", 3))

def _bed_high(state, col):
    iron = Mat("Iron", "#26262a", None, "metal"); P = []
    for x in (-.75, .75):
        P += [sweep("Head post", [(x, 0, -1.0), (x, 1.25, -1.0)], .025, iron, 5, .2, False, True), sweep("Foot post", [(x, 0, 1.0), (x, .95, 1.0)], .025, iron, 5, .2, False, True)]
    P += [sweep("Head rail", [(-.75, y, -1.0), (.75, y, -1.0)], .018, iron, 4, .2, False, True) for y in (.7, 1.2)] + [sweep("Foot rail", [(-.75, y, 1.0), (.75, y, 1.0)], .018, iron, 4, .2, False, True) for y in (.6, .9)]
    P += [sweep("Head bar", [(x, .7, -1.0), (x, 1.2, -1.0)], .01, iron, 4, .2, False, True) for x in np.linspace(-.6, .6, 6)]
    P += [B("Frame", 1.5, .06, 2.0, iron, (0, .55, 0), bev=0), B("Mattress", 1.42, .2, 1.94, mat("Mattress", "mattress"), (0, .68, 0), bev=.04)]
    q = mat("Blanket", col)
    P.append(B("Blanket", 1.56, .05, 1.7, q, (0, .8, .15), bev=.02))
    drop = .55 if state == "down" else .25
    P += [B("Blanket side", .02, drop, 1.7, q, (s * .78, .8 - drop / 2, .15), bev=0) for s in (-1, 1)]
    P += [mk.blob("Pillow", .3, .07, .18, mat("Pillow", "pillow"), 7, 7, (-40, 0, 40), .1).at((0, .82, -.78))]
    return P
asset("gameplay/hiding", "hide_bed_iron_quilt", 700, ("box", 1.56, 1.25, 2.05), "A tall iron bed with 0.52 m clear underneath to crawl under and hide, a short quilt so the player can look out.")(lambda: _bed_high("short", "quilt"))
asset("gameplay/hiding", "hide_bed_iron_blanket", 700, ("box", 1.56, 1.25, 2.05), "The iron bed with a dark blanket hanging almost to the floor, hiding whoever is under it.")(lambda: _bed_high("down", "fabric_blue"))

def _dumpster(state, paint):
    m = mat("Dumpster", paint); dark = Mat("Inside", "#141614", None, "matte")
    W, H, D = 1.9, 1.25, 1.2
    P = _hollow("Bin", W, H, D, m, dark, True)
    P = [p for p in P if "top" not in p.name]
    P += [B("Front", W, H, .03, m, (0, H / 2, D / 2), bev=0)] + [_tyre("Caster", mat("Tyre", "tread"), .08, .06, 1.0, 6, True).at((0, 0, 0), (90, 0, 0)).at((x, .08, z)) for x in (-.8, .8) for z in (-.45, .45)]
    for p in P[:-5]: p.at((0, .12, 0))
    P += [B("Ribs", .06, H - .1, .04, m, (x, .12 + H / 2, D / 2 + .03), bev=0) for x in (-.6, 0, .6)]
    for s, nm in ((-1, "Lid L"), (1, "Lid R")):
        lid = B(nm, W / 2 - .02, .04, D + .06, Mat("Lid", "#2a2e2a", None, "matte"), (s * W / 4, H + .14, 0), bev=.01); lid.name = nm
        if state == "open" and s > 0: _rot_about([lid], (0, H + .14, -D / 2 - .03), (-110, 0, 0))
        if state == "ajar" and s < 0: _rot_about([lid], (0, H + .14, -D / 2 - .03), (-18, 0, 0))
        P.append(lid)
    P += _all(_trash_bag(31), pos=(0, .14, 0))[:2] if state == "open" else []
    return P
asset("gameplay/hiding", "hide_dumpster_green", 420, ("box", 1.9, 1.45, 1.3), "A big green dumpster to climb into and hide, lids shut ('Lid L' / 'Lid R' hinge along the back top edge, z = -0.63, y = 1.39).")(lambda: _dumpster("shut", "dumpster_green"))
asset("gameplay/hiding", "hide_dumpster_green_open", 520, ("box", 1.9, 1.45, 1.3), "The green dumpster with one lid flung open, bags inside.")(lambda: _dumpster("open", "dumpster_green"))
asset("gameplay/hiding", "hide_dumpster_blue_ajar", 420, ("box", 1.9, 1.45, 1.3), "A blue dumpster with one lid propped a crack open (to peek out).")(lambda: _dumpster("ajar", "dumpster_blue"))

# ------------------------------------------------------------------ barricades (for the 1.0 x 2.2 m doorway and the 1.0 x 1.2 m window; pivot = the opening's bottom-left, like the doors)
def _plank(name, L, m, pos, ang, rng):
    p = B(name, L, .14, .025, m, (0, 0, 0), bev=.004); p.at((0, 0, 0), (0, 0, ang)); p.at(pos)
    return p

def _nails(p, rng):
    return []

def _barricade(kind, state, wood):
    rng = np.random.default_rng(zlib.crc32((kind + state + wood).encode()) % 1000)
    m = mat("Planks", wood); nail = Mat("Nails", "#5a5a5c", None, "metal")
    H = 2.2 if kind == "door" else 1.2
    n = {"loose": 0, "half": 2, "full": 5 if kind == "door" else 3, "broken": 5 if kind == "door" else 3}[state]
    ys = np.linspace(.35, H - .3, max(n, 2)) if kind == "door" else np.linspace(.2, H - .2, max(n, 2))
    P = []
    for k in range(n):
        ang = rng.uniform(-14, 14); y = ys[k] if n > 1 else H / 2
        if state == "broken" and k in (1, 2):
            for side, xm in ((-1, .22), (1, .82)):
                half = B("Plank broken", .45, .14, .025, m, (0, 0, 0), bev=.004); half.at((0, 0, 0), (0, 0, ang + side * rng.uniform(10, 25))); half.at((xm, y, .08))
                P.append(half)
            continue
        P.append(_plank("Plank %d" % (k + 1), 1.3, m, (.5, y, .08), ang, rng))
        P += [B("Nail", .02, .02, .02, nail, (x, y + (x - .5) * math.tan(math.radians(ang)), .095), bev=0) for x in (-.05, 1.05)]
    if state in ("loose", "half"):
        for k in range(3 if state == "loose" else 2):
            p = B("Loose plank", 1.3, .14, .025, m, (0, 0, 0), bev=.004); p.at((0, 0, 0), (90, rng.uniform(-30, 30), 0)); p.at((.5 + rng.uniform(-.2, .2), .015 + k * .028, .5 + rng.uniform(0, .3)))
            P.append(p)
        P += [B("Hammer head", .12, .03, .035, nail, (.1, .02, .9), (0, 30, 0), 0), B("Hammer handle", .03, .025, .3, mat("Wood", "furn_wood_light"), (.17, .015, 1.03), (0, 30, 0), 0)]
        P += [B("Nail", .05, .006, .006, nail, (rng.uniform(.2, .8), .004, rng.uniform(.6, 1.0)), (0, rng.uniform(0, 180), 0), 0) for _ in range(4)]
    if state == "broken":
        P += [B("Splinter", rng.uniform(.1, .25), .012, .03, mat("Break", "raw_wood"), (rng.uniform(0, 1), .006, rng.uniform(.3, 1.0)), (0, rng.uniform(0, 180), 0), 0) for _ in range(6)]
    if kind == "window": _all(P, pos=(0, 0, 0))
    return P
for _kind in ("door", "window"):
    for _st in ("loose", "half", "full", "broken"):
        for _w in ("planks_light_worn", "wood_rotten"):
            _wn = "pale" if _w == "planks_light_worn" else "grey"
            asset("gameplay/barricades", "barricade_%s_%s_%s" % (_kind, _st, _wn), 420, ("box", 1.3, 2.2 if _kind == "door" else 1.2, .1) if _st in ("full",) else ("none",),
                  "Boards for the %s opening (%s wood): %s. Pivot = the opening's bottom-left, %s." % (_kind, _wn, {"loose": "a pile of boards, a hammer and nails on the floor, ready to nail up", "half": "two boards nailed across, the rest on the floor with the hammer", "full": "fully boarded and nailed", "broken": "boarded, then smashed through: the middle boards snapped and hanging, splinters on the floor"}[_st],
                  "same as the doors" if _kind == "door" else "same as the windows (y = 0.9 on the wall)"), "none", False)(lambda k=_kind, st=_st, w=_w: _barricade(k, st, w))

# ------------------------------------------------------------------ breakable door (four damage stages sharing one frame, to swap as it takes hits)
def _door_breakable(stage, col):
    trim = mat("Frame", "trim_white" if col == "white" else "trim_dark"); leaf_m = mat("Door", "door_" + col + ("" if stage == "intact" else "_worn"))
    brass = Mat("Brass", "#a8883e", None, "metal"); dark = Mat("Crack", "#0e0c0a", None, "matte"); raw = mat("Break", "raw_wood")
    P = _door_frame(trim); W, H, T, x0 = .9, 2.12, .045, .05
    P += [B("Hinge", .025, .1, .05, brass, (x0 - .004, y, 0), bev=0) for y in (.3, 1.06, 1.85)]          # detail pass: hinges and pins
    P += [B("Hinge pin", .012, .12, .012, brass, (x0 - .014, y, 0), bev=0) for y in (.3, 1.06, 1.85)]
    if stage in ("intact", "cracked"):
        P += [B("Lock plate", .035, .16, .004, brass, (x0 + W - .07, 1.0, s * (T / 2 + .002)), bev=0) for s in (-1, 1)]
        P += [lathe("Knob", [(0, 0), (.012, 0), (.012, .03), (.028, .045), (.026, .065), (0, .07)], 4, brass, 'z').at((0, 0, 0), (0, 0 if s > 0 else 180, 0)).at((x0 + W - .07, 1.03, s * T / 2)) for s in (-1, 1)]
    def slab(name, pts):
        q = extrude(name, pts, T, leaf_m, .003, .5); q.at((x0, .02, 0)); q.UV = np.stack([(q.V[:, 0] - x0) / W, 1 - (q.V[:, 1] - .02) / H], 1); return q
    rng = np.random.default_rng(zlib.crc32((stage + col).encode()) % 1000)
    if stage in ("intact", "cracked"):
        P.append(slab("Door", [(0, 0), (W, 0), (W, H), (0, H)]))
        if stage == "cracked":
            pts = [(.75, 1.0)]
            for k in range(7): pts.append((pts[-1][0] - rng.uniform(.05, .12), pts[-1][1] + rng.uniform(-.15, .2)))
            for s in (-1, 1): P += [sweep("Crack", [(x0 + a, .02 + b, s * (T / 2 + .002)) for a, b in pts], .008, dark, 3, .2, False, False)]
            P += [B("Splinter", .1, .01, .02, raw, (x0 + .7, .01, .3 + k * .1), (0, rng.uniform(0, 180), 0), 0) for k in range(2)]
    elif stage == "splintered":                                     # a ragged hole punched through beside the lock
        hole = [(.45, .85), (.55, .75), (.72, .82), (.8, 1.0), (.74, 1.2), (.62, 1.3), (.5, 1.22), (.42, 1.05)]
        P.append(slab("Door lower", [(0, 0), (W, 0), (W, .8), (.8, .8), (.72, .82), (.55, .75), (.45, .85), (0, .85)]))
        P.append(slab("Door upper", [(0, 1.25), (.5, 1.22), (.62, 1.3), (.74, 1.2), (W, 1.22), (W, H), (0, H)]))
        P.append(slab("Door left", [(0, .85), (.45, .85), (.42, 1.05), (.5, 1.22), (0, 1.25)]))
        P.append(slab("Door right", [(.8, .8), (W, .8), (W, 1.22), (.74, 1.2), (.8, 1.0)]))
        P += [B("Splinter", rng.uniform(.08, .2), .01, .03, raw, (x0 + rng.uniform(.3, .9), .006, rng.uniform(.2, .9)), (0, rng.uniform(0, 180), 0), 0) for _ in range(5)]
    else:
        return _door("white" if col == "white" else "dark", "broken")
    for s in (-1, 1): P.append(lathe("Knob", [(0, 0), (.012, 0), (.012, .03), (.028, .045), (.02, .065), (0, .068)], 6, brass, 'z').at((0, 0, 0), (0, 0 if s > 0 else 180, 0)).at((.83, 1.0, s * T / 2)))
    P += [_bm(box("Hinge", .03, .1, .05, Mat("Hinge", "#3c3a38", None, "metal"), 0, .2)).at((.06, y, 0)) for y in (.3, 1.9)]
    return P
for _col in ("white", "dark"):
    for _i, _stg in enumerate(("intact", "cracked", "splintered", "smashed")):
        asset("gameplay/doors", "door_breakable_%s_%d_%s" % (_col, _i + 1, _stg), 520, ("box", 1.0, 2.2, .17) if _stg != "smashed" else ("custom",),
              "Breakable %s door, stage %d of 4 (%s). All four stages share one frame and pivot, so the game can swap them as the door takes hits. Place like the doors (x = 0.5 on a doorway wall)." % (_col, _i + 1,
              {"intact": "whole", "cracked": "cracked across beside the lock", "splintered": "a ragged hole punched through by the lock", "smashed": "kicked in, the leaf split and hanging"}[_stg]), "none")(lambda c=_col, s=_stg: _door_breakable(s, c))

def _door_chained(col):
    P = _door("white" if col == "white" else "dark", "closed"); steel = Mat("Chain", "#6a6a6e", None, "metal")
    for k in range(12):
        t = k / 11.0; x = .8 + .4 * t; y = 1.05 - .25 * math.sin(math.pi * t)
        P.append(lathe("Chain link", [(.02, -.005), (.035, 0), (.02, .005)], 6, steel, 'z' if k % 2 else 'x', .3, False, False).at((x, y, .06)))
    P += [B("Padlock", .07, .09, .03, Mat("Padlock", "#a8883e", None, "metal"), (1.0, .82, .08), bev=.008), sweep("Shackle", [(.975, .86, .08), (.975, .92, .08), (1.025, .92, .08), (1.025, .86, .08)], .007, steel, 4, .2, False, False)]
    P += [B("Hasp", .08, .12, .02, steel, (1.07, 1.0, .095), bev=0)]
    return P
asset("gameplay/doors", "door_chained_white", 700, ("box", 1.1, 2.2, .2), "A white door chained shut across the frame with a padlock: needs a key or bolt cutters.")(lambda: _door_chained("white"))
asset("gameplay/doors", "door_chained_dark", 700, ("box", 1.1, 2.2, .2), "A dark wood door chained shut with a padlock.")(lambda: _door_chained("dark"))

# ------------------------------------------------------------------ light sources (lit versions glow; add an OmniLight at the 'Flame' node)
def _candle(state, h=.15, r=.022):
    wax = Mat("Wax", "#e8e0c8", None, "matte")
    if state == "stub": h = .04
    P = [lathe("Candle", [(0, 0), (r, 0), (r, h), (r * .7, h + .005), (0, h)], 8, wax, 'y'), sweep("Wick", [(0, h, 0), (0, h + .015, 0)], .002, BLACK, 3, .1, False, False)]
    if state == "lit": P.append(lathe("Flame", [(0, 0), (.008, .012), (.006, .03), (0, .045)], 6, FLAME, 'y').at((0, h + .012, 0)))
    if state != "lit": P.append(lathe("Drips", [(0, 0), (r * 1.6, 0), (r * 1.3, .006), (0, .008)], 8, wax, 'y'))
    return P
for _st in ("lit", "out", "stub"):
    asset("gameplay/lights", "candle_%s" % _st, 130, ("none",), "A single wax candle: %s." % {"lit": "burning (glowing flame node 'Flame')", "out": "blown out, wax pooled at the base", "stub": "burned down to a stub"}[_st])(lambda st=_st: _candle(st))

def _candles_plate(lit):
    P = [lathe("Plate", [(0, 0), (.14, 0), (.16, .02), (.13, .015), (0, .012)], 10, mat("Plate", "porcelain"), 'y')]
    for k, (x, z, h) in enumerate(((0, 0, .2), (.07, .04, .12), (-.06, .05, .08), (.02, -.07, .16))):
        P += _all(_candle("lit" if lit and k != 2 else "out", h, .018), pos=(x, .012, z))
    return P
asset("gameplay/lights", "candles_plate_lit", 600, ("none",), "Four candles of different heights on a plate, three burning.")(lambda: _candles_plate(True))
asset("gameplay/lights", "candles_plate_out", 600, ("none",), "The candles on their plate, all out.")(lambda: _candles_plate(False))

def _oil_lantern(lit, rusty=False):
    m = Mat("Tin", "#5a5650" if not rusty else "#6a4a34", None, "metal"); gl = Mat("Chimney glass", "#f0d8a0" if lit else "#c0c4bc", None, "glow" if lit else "glossy")
    P = [lathe("Fount", [(0, 0), (.08, 0), (.085, .05), (.06, .07), (0, .07)], 10, m, 'y'), lathe("Chimney", [(.03, .07), (.055, .1), (.055, .2), (.035, .23)], 10, gl, 'y', .3, True, False),
         lathe("Cap", [(.035, .23), (.06, .24), (.03, .29), (0, .3)], 8, m, 'y'), sweep("Bail", [(-.07, .1, 0), (-.08, .3, 0), (0, .38, 0), (.08, .3, 0), (.07, .1, 0)], .004, m, 3, .2, False, False)]
    P += [sweep("Guard", [(.06 * math.cos(a), .075, .06 * math.sin(a)), (.06 * math.cos(a), .23, .06 * math.sin(a))], .004, m, 3, .2, False, False) for a in (0, 2.1, 4.2)]
    if lit: P.append(lathe("Flame", [(0, 0), (.012, .015), (.01, .04), (0, .06)], 6, FLAME, 'y').at((0, .09, 0)))
    return P
asset("gameplay/lights", "lantern_oil_lit", 300, ("none",), "A tin hurricane oil lantern, lit: the glass chimney glows ('Flame' node for the light).")(lambda: _oil_lantern(True))
asset("gameplay/lights", "lantern_oil_out", 300, ("none",), "The oil lantern, out.")(lambda: _oil_lantern(False))
asset("gameplay/lights", "lantern_oil_rusty_out", 300, ("none",), "An old rusted oil lantern, out, glass dirty.")(lambda: _oil_lantern(False, True))

def _camp_lantern(lit, col):
    m = Mat("Plastic", col, None, "matte"); gl = Mat("Diffuser", "#f4f0d8" if lit else "#b8bcb8", None, "glow" if lit else "glossy")
    P = [lathe("Base", [(0, 0), (.07, 0), (.07, .06), (.05, .07), (0, .07)], 10, m, 'y'), lathe("Diffuser", [(.045, .07), (.045, .18)], 10, gl, 'y', .3, True, False),
         lathe("Top", [(0, .18), (.06, .18), (.05, .21), (0, .215)], 10, m, 'y'), sweep("Handle", [(-.04, .21, 0), (-.04, .27, 0), (.04, .27, 0), (.04, .21, 0)], .006, m, 4, .2, False, False),
         B("Switch", .02, .015, .03, BLACK, (.07, .04, 0), bev=0)]
    return P
asset("gameplay/lights", "lantern_camping_lit", 260, ("none",), "A battery camping lantern, green plastic, on.")(lambda: _camp_lantern(True, "#3a6a44"))
asset("gameplay/lights", "lantern_camping_out", 260, ("none",), "The camping lantern, green, off.")(lambda: _camp_lantern(False, "#3a6a44"))
asset("gameplay/lights", "lantern_camping_orange_lit", 260, ("none",), "A battery camping lantern, orange plastic, on.")(lambda: _camp_lantern(True, "#c06a20"))

def _flare(lit):
    P = [B("Flare", .22, .03, .03, Mat("Flare tube", "#b02a22", None, "matte"), (0, .016, 0), (0, 20, 0), 0)]
    if lit: P += [lathe("Flame", [(0, 0), (.02, .02), (.015, .06), (0, .09)], 6, FLAME_RED, 'y').at((.1, .02, -.036))] + [B("Glow", .06, .004, .06, FLAME_RED, (.1, .002, -.036), bev=0)]
    else: P += [B("Burnt end", .04, .032, .032, BLACK, (.11, .016, -.04), (0, 20, 0), 0)]
    return P
asset("gameplay/lights", "road_flare_lit", 120, ("none",), "A road flare burning red on the ground.")(lambda: _flare(True))
asset("gameplay/lights", "road_flare_spent", 60, ("none",), "A spent road flare, its end burnt black.")(lambda: _flare(False))

# ------------------------------------------------------------------ pickup spots and containers
def _pedestal(kind):
    if kind == "crate":
        P = [B("Crate", .6, .6, .6, mat("Wood", "wood_rotten"), (0, .3, 0), bev=.01)] + [B("Slat", .62, .08, .02, mat("Wood", "wood_rotten"), (0, y, .31), bev=0) for y in (.12, .48)]
        P += [B("Cloth", .5, .01, .4, mat("Cloth", "cloth_white"), (0, .605, 0), (0, 12, 0), 0)]
        return P
    if kind == "stool":
        wd = mat("Wood", "furn_wood_dark")
        return [lathe("Seat", [(0, 0), (.18, 0), (.18, .03), (0, .03)], 10, wd, 'y').at((0, .55, 0))] + [sweep("Leg", [(.12 * math.cos(a), 0, .12 * math.sin(a)), (.1 * math.cos(a), .55, .1 * math.sin(a))], .015, wd, 4, .2, False, True) for a in (0, 2.1, 4.2)]
    if kind == "marker":
        return [_flat_decal("Chalk circle", "papers", .5, .5, 2, .006)[0]] + [B("Rag", .2, .01, .15, mat("Cloth", "cloth_white"), (.15, .01, .1), (0, 30, 0), 0)]
    return []
asset("gameplay/pickups", "pickup_crate_cloth", 80, ("box", .6, .62, .6), "A crate with a white cloth on top: a clear place to put a pickup (top at 0.61 m).")(lambda: _pedestal("crate"))
asset("gameplay/pickups", "pickup_stool", 120, ("cylinder", .18, .58), "A small three-legged stool to set a pickup on (top at 0.58 m).")(lambda: _pedestal("stool"))
asset("gameplay/pickups", "pickup_floor_marker", 30, ("none",), "A faint mark and a rag on the floor where something lies, to draw the eye to a pickup.", "uniform", False)(lambda: _pedestal("marker"))

def _lockbox(state):
    m = mat("Box", "lockbox_red"); dark = Mat("Inside", "#1a1410", None, "matte")
    P = [B("Box", .36, .14, .24, m, (0, .07, 0), bev=.008), B("Inside", .33, .01, .21, dark, (0, .141, 0), bev=0), B("Handle", .12, .02, .02, BLACK, (0, .25, 0), bev=0) if False else B("Latch", .05, .04, .015, CHROME, (0, .11, .125), bev=0)]
    lid = B("Lid", .37, .04, .25, m, (0, .16, 0), bev=.008); lid.name = "Lid"
    if state == "open": _rot_about([lid], (0, .14, -.125), (-105, 0, 0))
    if state == "forced": _rot_about([lid], (0, .14, -.125), (-40, 0, 12)); P[2].at((.1, -.1, .2))
    return P + [lid]
for _st in ("closed", "open", "forced"):
    asset("gameplay/pickups", "lockbox_%s" % _st, 80, ("box", .37, .2, .25), "A small red metal lockbox: %s. 'Lid' hinges along the back top edge (y = 0.14, z = -0.125)." % {"closed": "shut and latched", "open": "open, empty inside for a pickup", "forced": "pried open, the lid bent, the latch torn off"}[_st])(lambda st=_st: _lockbox(st))

def _safe(state, paint):
    m = mat("Safe", paint); dark = Mat("Inside", "#121212", None, "matte")
    P = _hollow("Safe", .6, .7, .55, m, dark)
    P += [B("Shelf", .52, .02, .45, m, (0, .35, 0), bev=0), B("Plinth", .62, .05, .57, BLACK, (0, .025, 0), bev=0)]
    door = [B("Door", .56, .66, .08, m, (0, 0, 0), bev=.01), lathe("Dial", [(0, 0), (.06, 0), (.055, .02), (0, .025)], 12, CHROME, 'z').at((.0, .1, .04)), B("Handle", .14, .02, .03, CHROME, (.0, -.05, .05), bev=0)]
    for p in door: p.name = "Door" if p.name == "Door" else "Door " + p.name.lower(); p.at((0, .36, .315))
    if state == "open": _rot_about(door, (-.28, 0, .275), (0, 110, 0))
    return P + door
asset("gameplay/pickups", "safe_black_closed", 260, ("box", .62, .72, .66), "A heavy black floor safe with a combination dial, shut. 'Door' hinges at x = -0.28, z = 0.275.")(lambda: _safe("closed", "safe_black"))
asset("gameplay/pickups", "safe_black_open", 260, ("box", .62, .72, 1.0), "The black safe standing open, a shelf inside for pickups.")(lambda: _safe("open", "safe_black"))
asset("gameplay/pickups", "safe_green_closed", 260, ("box", .62, .72, .66), "An old green-painted safe, worn, shut.")(lambda: _safe("closed", "safe_green"))

# ------------------------------------------------------------------ one-use hazards (item idea 8) and a calm save spot (idea 10)
TEXTURES.update({"propane_white": lambda: mk.tex_paint((222, 222, 216), .15, seed=720, scratches=6), "propane_rusty": lambda: mk.tex_paint((200, 196, 186), .55, seed=721),
                 "drum_red": lambda: mk.tex_paint((150, 40, 30), .3, seed=722), "drum_blue": lambda: mk.tex_paint((40, 70, 120), .35, seed=723),
                 "genset_yellow": lambda: mk.tex_paint((210, 160, 30), .2, seed=724), "fusebox_grey": lambda: mk.tex_paint((130, 134, 130), .3, seed=725)})
SPARK = Mat("Sparks", "#fff0a0", None, "glow"); SOOT = Mat("Soot", "#141210", None, "matte")

def _propane(state):
    m = mat("Tank", "propane_white" if state != "rusty" else "propane_rusty"); steel = Mat("Valve", "#a8acb0", None, "metal")
    P = [lathe("Tank", [(0, 0), (.15, 0), (.18, .05), (.19, .15), (.19, .8), (.17, .95), (.1, 1.02), (0, 1.03)], 12, m, 'y'), lathe("Foot ring", [(.16, 0), (.18, 0), (.18, .08), (.16, .08)], 12, m, 'y', .3, True, False)]
    P += [lathe("Collar", [(.1, 1.0), (.12, 1.0), (.12, 1.16), (.1, 1.16)], 10, m, 'y', .3, True, False), lathe("Valve", [(0, 1.0), (.03, 1.0), (.03, 1.1), (.05, 1.12), (0, 1.13)], 8, steel, 'y')]
    if state == "ruptured":
        _all(P, r=(0, 0, 80)); _all(P, pos=(0, .2, 0))
        P += [lathe("Rupture", [(0, 0), (.12, 0), (.08, .03), (0, .04)], 8, SOOT, 'y').at((0, 0, 0), (90, 0, 0)).at((-.3, .2, .19))]
        P += _all(_flat_decal("Scorch", "burnt", 2.4, 2.4, 3, .01), pos=(0, 0, 0)) + _rubble("Debris", mat("Tank", "propane_rusty"), 6, (1.2, 1.2), 9, (.04, .1))
    return P
for _st in ("intact", "rusty", "ruptured"):
    asset("gameplay/hazards", "propane_tank_%s" % _st, 620, ("cylinder", .19, 1.16), "A 100 lb propane cylinder, 1.16 m: %s." % {"intact": "clean white, valve shut (one shot sets it off)", "rusty": "old and rusting", "ruptured": "after it blew: lying on its side, split open, a scorch mark and debris"}[_st])(lambda st=_st: _propane(st))

def _drum(state, paint):
    m = mat("Drum", paint)
    P = [lathe("Drum", [(0, 0), (.29, 0), (.29, .88), (0, .88)], 12, m, 'y')] + [lathe("Rib", [(.29, y), (.3, y + .01), (.3, y + .03), (.29, y + .04)], 12, m, 'y', .3, True, False) for y in (.27, .57)]
    P += [lathe("Bung", [(0, .88), (.03, .88), (.03, .9), (0, .9)], 6, Mat("Bung", "#5a5a5c", None, "metal"), 'y').at((.16, 0, 0))]
    if state == "leaking":
        _all(P, r=(0, 0, 90)); _all(P, pos=(.44, .29, 0))
        P += _all(_flat_decal("Spill", "blood_pool", 1.8, 1.2, 4, .006), pos=(-.6, 0, 0)); P[-1].mat = Mat("Fuel spill", "#2a2620", None, "glossy")
    if state == "burnt":
        for p in P: p.mat = SOOT if p.name != "Bung" else p.mat
        P += _all(_flat_decal("Scorch", "burnt", 2.0, 2.0, 5, .01))
    return P
asset("gameplay/hazards", "fuel_drum_red", 260, ("cylinder", .3, .9), "A red 55-gallon fuel drum, upright and full.")(lambda: _drum("full", "drum_red"))
asset("gameplay/hazards", "fuel_drum_blue_leaking", 280, ("cylinder", .3, .9), "A blue fuel drum knocked over and leaking a dark pool (a spark would light it).")(lambda: _drum("leaking", "drum_blue"))
asset("gameplay/hazards", "fuel_drum_burnt", 280, ("cylinder", .3, .9), "A fuel drum after it went up: blackened, on a scorch mark.")(lambda: _drum("burnt", "drum_red"))

def _generator(state):
    m = mat("Body", "genset_yellow" if state != "blown" else "burnt"); frame = Mat("Frame", "#2a2a2c", None, "metal"); P = []
    for x in (-.35, .35):
        P += [sweep("Frame", [(x, 0, -.25), (x, .55, -.25), (x, .55, .25), (x, 0, .25)], .015, frame, 4, .2, False, False)]
    P += [B("Tank", .5, .16, .4, m, (0, .5, 0), bev=.03), B("Engine", .38, .3, .3, Mat("Engine", "#3a3a3c", None, "metal"), (-.1, .2, 0), bev=.02), B("Alternator", .22, .22, .24, m, (.2, .19, 0), bev=.02)]
    P += [lathe("Muffler", [(0, 0), (.05, 0), (.05, .2), (0, .2)], 8, Mat("Muffler", "#5a4a40", None, "metal"), 'x').at((-.1, .38, .18)), B("Panel", .12, .12, .02, Mat("Panel", "#1c1c1e", None, "matte"), (.33, .26, 0), (0, 90, 0), 0)]
    if state == "running": P += [B("Running light", .03, .03, .01, Mat("Lamp", "#40ff60", None, "glow"), (.341, .3, .03), (0, 90, 0), 0)] + [sweep("Cable", [(.34, .22, .0), (.6, .02, .2), (1.4, .02, .4)], .01, Mat("Cable", "#c06a20", None, "matte"), 4, .2, False, False)]
    if state == "blown":
        P += _all(_flat_decal("Scorch", "burnt", 1.8, 1.8, 6, .01)) + [B("Panel blown off", .12, .01, .12, Mat("Panel", "#1c1c1e", None, "matte"), (.8, .005, .3), (0, 40, 0), 0)]
    return P
for _st in ("off", "running", "blown"):
    asset("gameplay/hazards", "generator_%s" % _st, 300, ("box", .75, .6, .55), "A portable yellow petrol generator in a tube frame: %s." % {"off": "off, fuel in the tank", "running": "running (green light; an extension cable runs off), noisy", "blown": "blown: burnt black, panel blown off, on a scorch mark"}[_st])(lambda st=_st: _generator(st))

def _fusebox(state):
    m = mat("Box", "fusebox_grey"); dark = Mat("Inside", "#141416", None, "matte"); P = [B("Box", .4, .55, .12, m, (0, .275, .06), bev=.01)]
    door = B("Door", .4, .55, .015, m, (0, .275, .127), bev=.006); door.name = "Door"
    if state == "closed": P += [door, B("Warning plate", .14, .06, .005, Mat("Warning", "#e0c030", None, "matte"), (0, .42, .137), bev=0)]
    else:
        _rot_about([door], (-.2, 0, .127), (0, -110, 0)); P += [door, B("Inside", .36, .5, .01, dark, (0, .275, .121), bev=0)]
        for k in range(8):
            x, y = -.1 + (k % 2) * .2, .12 + (k // 2) * .1
            P.append(B("Breaker", .05, .07, .03, Mat("Breaker", "#2a2a2c" if state == "open" else "#0e0e0e", None, "matte"), (x, y, .135), bev=0))
        if state == "sparking": P += [B("Spark", .01, .06, .01, SPARK, (.05 + .03 * k, .3 + .02 * k, .16), (0, 0, 30 * k), 0) for k in range(4)] + [B("Scorch", .4, .3, .002, SOOT, (0, .42, .14), bev=0)]
    P += [sweep("Conduit", [(0, .55, .06), (0, 1.4, .06)], .02, Mat("Conduit", "#8a8c90", None, "metal"), 5, .2, False, True)]
    return P
for _st in ("closed", "open", "sparking"):
    asset("gameplay/hazards", "fuse_box_%s" % _st, 260, ("none",), "A grey wall fuse box (pivot on the wall, about 1.2 m up for its base): %s. 'Door' hinges at x = -0.2." % {"closed": "shut, a yellow warning plate", "open": "door open, a row of breakers", "sparking": "door open, shorting: sparks and a scorch mark (shock hazard)"}[_st], "uniform", False)(lambda st=_st: _fusebox(st))


# ------------------------------------------------------------------ places to find pills (the existing healing pills; no new healing system)
AMBER = Mat("Bottle", "#c8661a", None, "glossy"); CAPW = Mat("Cap", "#f1f1ec", None, "matte"); RXLAB = Mat("Label", "#f4f2ea", None, "matte"); TABY = Mat("Tablets", "#e8c840", None, "matte")
def _rx(pos=(0, 0, 0), r=(0, 0, 0), h=.07, cap=True):
    P = [lathe("Rx bottle", [(0, 0), (.019, 0), (.019, h), (0, h)], 8, AMBER, 'y'), lathe("Rx label", [(.0195, h * .2), (.0195, h * .75)], 8, RXLAB, 'y', .3, True, False)]
    if cap: P.append(lathe("Rx cap", [(0, h), (.021, h), (.021, h + .018), (0, h + .018)], 8, CAPW, 'y'))
    return _all(P, pos=pos, r=r)
def _spill(n, c, rad, seed, y=.004):
    rng = np.random.default_rng(seed); return [B("Tablet", .009, .004, .009, TABY, (c[0] + rng.uniform(-rad, rad), y + c[1], c[2] + rng.uniform(-rad, rad)), (0, rng.uniform(0, 90), 0), 0) for _ in range(n)]

def _med_cabinet(state):
    frame = mat("Cabinet", "enamel_white" if "enamel_white" in TEXTURES else None, "#e6e4dc"); inner = Mat("Inside", "#d8d4c8", None, "matte")
    mirror = Mat("Mirror", "#b8c8cc", None, "glossy"); P = [B("Back", .5, .62, .01, inner, (0, .31, .005), bev=0), B("Side", .02, .62, .12, frame, (-.24, .31, .06), bev=0), B("Side", .02, .62, .12, frame, (.24, .31, .06), bev=0),
         B("Top", .5, .02, .12, frame, (0, .61, .06), bev=0), B("Bottom", .5, .02, .12, frame, (0, .01, .06), bev=0)]
    P += [B("Shelf", .46, .008, .1, frame, (0, y, .07), bev=0) for y in (.2, .4)]
    door = [B("Door", .5, .62, .02, frame, (0, .31, .13), bev=.004), B("Mirror", .46, .58, .004, mirror if state != "ransacked" else Mat("Mirror cracked", "#8a9aa0", None, "glossy"), (0, .31, .142), bev=0)]
    door.append(lathe("Door knob", [(0, 0), (.008, 0), (.008, .012), (.014, .02), (0, .026)], 6, Mat("Knob", "#b0b4b8", None, "metal"), 'z').at((.21, .31, .142)))
    door += [B("Hinge", .012, .06, .02, Mat("Hinge", "#b0b4b8", None, "metal"), (-.25, y, .13), bev=0) for y in (.08, .54)]
    for q in door: q.name = "Door" if q.name == "Door" else ("Door knob" if q.name == "Door knob" else ("Door hinge" if q.name == "Hinge" else "Door mirror"))
    if state == "closed": return P + door
    _rot_about(door, (-.25, 0, .13), (0, -115, 0)); P += door
    if state == "stocked":
        P += _rx((-.14, .208, .06)) + _rx((-.08, .208, .06), h=.06) + _rx((.06, .408, .06)) + [B("Toothpaste", .16, .03, .04, Mat("Tube", "#e0e8f0", None, "matte"), (.1, .224, .06), (0, 0, 0), .01)]
    if state == "ransacked":
        P += _rx((.1, .208, .06), (0, 0, 90)) + _spill(5, (.1, .208, .05), .04, 31)
    return P
for _st in ("closed", "stocked", "ransacked"):
    asset("gameplay/pill_spots", "medicine_cabinet_%s" % _st, 500, ("box", .5, .62, .14), "A bathroom mirror cabinet (hang its pivot about 1.2 m up, back against the wall): %s. 'Door' hinges at x = -0.25." % {"closed": "mirror door shut", "stocked": "mirror door open, amber prescription bottles on the shelves (a pickup spot for the healing pills)", "ransacked": "the mirror cracked, door open, one bottle tipped over and a few tablets left"}[_st], "uniform", False)(lambda st=_st: _med_cabinet(st))

def _organizer(state):
    base = Mat("Organizer", "#7a9ac0", None, "glossy"); lid = Mat("Lids", "#b0c8e0", None, "glossy", True); P = [B("Tray", .21, .025, .045, base, (0, .0125, 0), bev=.004)]
    rng = np.random.default_rng(7)
    for i in range(7):
        x = -.09 + i * .03; full = state == "full" or (state == "part" and i in (2, 4, 5))
        if full: P += [B("Tablet", .009, .004, .009, TABY, (x + rng.uniform(-.004, .004), .026, rng.uniform(-.008, .008)), (0, rng.uniform(0, 90), 0), 0) for _ in range(2)]
        op = (state == "part" and not full) or (state == "full" and i in (0, 1))
        L = B("Lid", .028, .004, .045, lid, (x, .027, 0), bev=.001)
        if op: _rot_about([L], (x, .027, -.0225), (-100, 0, 0))
        P.append(L)
    return P
asset("gameplay/pill_spots", "pill_organizer_full", 420, ("box", .21, .03, .05), "A seven-day pill organizer, every day still full: a find for the healing pills.")(lambda: _organizer("full"))
asset("gameplay/pill_spots", "pill_organizer_part", 420, ("box", .21, .05, .06), "The pill organizer half used: four days open and empty, three still full.")(lambda: _organizer("part"))

def _rx_bag():
    paper = Mat("Pharmacy bag", "#d8c8a8", None, "matte"); P = [B("Bag", .16, .22, .07, paper, (0, .11, 0), bev=.002), B("Folded top", .16, .03, .072, Mat("Fold", "#c8b898", None, "matte"), (0, .225, 0), bev=.002)]
    P += [B("Receipt", .07, .11, .002, Mat("Receipt", "#f4f2ea", None, "matte"), (.02, .17, .037), (0, 0, 6), 0), B("Staple", .012, .002, .002, Mat("Staple", "#b0b4b8", None, "metal"), (.02, .228, .039), bev=0)]
    return P + _rx((.11, 0, .02))
asset("gameplay/pill_spots", "pharmacy_bag", 220, ("box", .2, .25, .1), "A paper pharmacy bag folded shut, a receipt stapled on (blank), a new amber prescription bottle standing beside it.")(lambda: _rx_bag())

def _rx_spill(seed):
    rng = np.random.default_rng(seed); P = []
    for k in range(3):
        x, z = rng.uniform(-.15, .15), rng.uniform(-.1, .1)
        P += _rx((x, .019, z), (90, rng.uniform(0, 360), 0), cap=(k == 0)) if k else _rx((x, 0, z))
    P += [lathe("Rx cap", [(0, 0), (.021, 0), (.021, .018), (0, .018)], 8, CAPW, 'y').at((.12, 0, .12))]
    return P + _spill(10, (0, 0, 0), .16, seed)
asset("gameplay/pill_spots", "rx_bottles_spilled", 440, ("none",), "Three amber prescription bottles on the floor or a counter, two tipped over with their caps off and tablets scattered.")(lambda: _rx_spill(41))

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
        if only and not (a["sub"].startswith(only) or only in a["sub"].split("/") or only == a["key"]): continue
        _TX.clear() if False else None
        parts = a["fn"]()
        if a.get("ground", True): _ground(parts)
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
    for g in ("mud", "grass", "forest", "asphalt", "concrete"):
        if "ground_" + g in tex: tres("ground_" + g, "ground_" + g, "uv1_triplanar = true\nuv1_world_triplanar = true\nuv1_scale = Vector3(0.4, 0.4, 0.4)\n")
    for st in ("clean", "cracked", "ruined"):
        if "road_" + st in tex: tres("road_" + st, "road_" + st, "")

def previews(results):
    os.makedirs(PREV, exist_ok=True)
    groups = {}
    for a in ASSETS:
        if "parts_cache" not in a: continue
        groups.setdefault(a["sub"].split("/")[-1], []).append(a)
    for gname, items in groups.items():
        cols = 3 if gname == "end_tables" else (4 if len(items) > 6 else 3); rows = (len(items) + cols - 1) // cols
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
           "player_height_m": PLAYER_H, "textures": tex, "materials": {os.path.splitext(n)[0]: "assets/map models/materials/" + n for n in sorted(os.listdir(os.path.join(OUT, "materials"))) if n.endswith(".tres")},
           "assets": results}
    json.dump(idx, open(os.path.join(OUT, "index.json"), "w"), indent=1)

def write_markdown(results, tex):
    cats = [("foliage/bushes", "Bushes"), ("foliage/trees", "Trees"), ("ground/grass", "Grass, weeds and reeds"), ("ground/litter", "Leaf litter and twigs"), ("ground/deadwood", "Dead wood: logs, stumps, branches, dead trees"), ("rocks", "Rocks"), ("roads", "Roads and curbs"), ("outdoor/signs", "Signs, mailboxes and utility poles"), ("outdoor/barriers", "Barriers"), ("outdoor/wrecks", "Wrecks"), ("fences", "Fences and gates"), ("wall_decor", "Wall decor"), ("building/walls", "Walls"), ("building/doors", "Doors"), ("building/windows", "Windows"), ("building/floors", "Floors"), ("building/ceilings", "Ceilings"), ("building/stairs", "Stairs and railings"), ("building/trim", "Trim"), ("furniture/end_tables", "End tables (indoor)"), ("furniture/seating", "Seating"), ("furniture/tables", "Tables"), ("furniture/bedroom", "Bedroom"), ("furniture/storage", "Storage"), ("furniture/kitchen", "Kitchen"), ("furniture/bathroom", "Bathroom"), ("clutter/lights", "Lights"), ("clutter/wall", "On the walls: prints, clocks, curtains"), ("clutter/rugs", "Rugs"), ("clutter/containers", "Boxes, crates, bottles, cans"), ("clutter/trash", "Trash and papers"), ("clutter/decals", "Debris and decals"), ("furniture/wall_mounted", "Wall-mounted"), ("outdoor/street", "Street decor"), ("buildings/downtown", "Downtown buildings"), ("buildings/rural", "Rural buildings"), ("buildings/suburban", "Suburban houses"), ("buildings/company", "Company buildings"), ("buildings/construction", "Construction sites"), ("vehicles/construction", "Construction vehicles"), ("vehicles/cars", "Cars"), ("gameplay/hiding", "Hiding spots"), ("gameplay/barricades", "Barricades"), ("gameplay/doors", "Breakable and chained doors"), ("gameplay/lights", "Light sources"), ("gameplay/pickups", "Pickup spots and containers"), ("gameplay/hazards", "One-use hazards"), ("gameplay/pill_spots", "Places to find pills")]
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
