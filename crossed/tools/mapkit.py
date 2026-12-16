#!/usr/bin/env python3
"""Shared building blocks for the map models: tileable textures with painted relief, and low-poly geometry helpers.

Textures
  Every texture is tileable, small (32 - 128 px) and carries its 3D look in painted light and shadow (a height map lit from the
  top left), because the game's lighting is flat. `lit(height, albedo)` is the trick used throughout.

Geometry (metres, +Y up, pivots at the base)
  blob()        a faceted, jittered ellipsoid: leaf clumps, bush masses, rocks
  trunk()       a tapered, slightly curved trunk with a root flare
  branch()      a short tapered limb
  rock()        a boulder, a layered slab or a spire, sitting flat on the ground
  wire()        a sagging wire, with or without barbs
"""
import math
import numpy as np
from PIL import Image, ImageDraw

from propkit import Mat, Part, extrude, lathe, sweep, box, card, merge, rot

# ------------------------------------------------------------------ tileable noise and lighting
def _smooth(t): return t * t * (3 - 2 * t)

def wrap_noise(size, freq, seed):
    """Tileable value noise, 0..1, size x size (size may be (w, h); freq may be (fx, fy))."""
    w, h = (size, size) if isinstance(size, int) else size
    fx, fy = (freq, freq) if isinstance(freq, int) else freq
    r = np.random.default_rng(seed); g = r.random((fy, fx))
    x = np.arange(w) * fx / w; y = np.arange(h) * fy / h
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    tx = _smooth(x - x0)[None, :]; ty = _smooth(y - y0)[:, None]
    x0 %= fx; y0 %= fy; x1 = (x0 + 1) % fx; y1 = (y0 + 1) % fy
    a = g[y0][:, x0]; b = g[y0][:, x1]; c = g[y1][:, x0]; d = g[y1][:, x1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty

def fbm(size, base, seed, octaves=3):
    w, h = (size, size) if isinstance(size, int) else size
    out = np.zeros((h, w)); amp = 1.0; tot = 0.0
    for o in range(octaves):
        out += wrap_noise(size, (base * 2 ** o if isinstance(base, int) else (base[0] * 2 ** o, base[1] * 2 ** o)), seed + o * 17) * amp
        tot += amp; amp *= 0.5
    return out / tot

def lit(height, albedo, gain=2.2, ambient=1.0):
    """Paint light into a tiling height map: lit from the top left, so bumps get a bright upper edge and a dark lower one."""
    dx = np.roll(height, -1, 1) - np.roll(height, 1, 1); dy = np.roll(height, -1, 0) - np.roll(height, 1, 0)
    shade = np.clip(ambient + gain * (-(dx + dy)) * 6.0 + 0.30 * (height - 0.5), 0.45, 1.6)
    return np.clip(albedo * shade[..., None], 0, 255)

def _grad(t, a, b):
    t = np.clip(t, 0, 1)[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t

def _img(a): return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def cells(size, n, seed):
    """Tiling Voronoi: for each pixel the nearest and second-nearest seed distance, and the nearest seed's index."""
    w, h = (size, size) if isinstance(size, int) else size
    r = np.random.default_rng(seed); P = r.random((n, 2)) * (w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    D = np.empty((n, h, w))
    for i, (px, py) in enumerate(P):
        dx = (xx - px + w / 2) % w - w / 2; dy = (yy - py + h / 2) % h - h / 2
        D[i] = np.hypot(dx, dy)
    idx = D.argmin(0); S = np.sort(D, 0)
    return S[0], S[1], idx

# ------------------------------------------------------------------ the textures
def tex_moss(size=128, seed=3):
    h = fbm(size, 5, seed, 3) * .55 + fbm(size, 14, seed + 5, 2) * .45
    h = np.clip((h - .25) * 1.7, 0, 1)
    alb = _grad(h, (38, 60, 26), (132, 158, 62))
    alb += (wrap_noise(size, 32, seed + 9)[..., None] - .5) * 36
    spot = wrap_noise(size, 20, seed + 11) > .83
    alb[spot] = alb[spot] * .55 + np.array((168, 176, 70)) * .45                                # sporey highlights
    return _img(lit(h, alb, 1.6))

def tex_gravel(size=128, seed=5, tint=0):
    d1, d2, idx = cells(size, 70, seed)
    dome = np.clip(1 - 2 * d1 / (d1 + d2 + 1e-6), 0, 1) ** .42                                      # each stone is a rounded bump, the gaps are low
    pal = np.array([(112, 108, 100), (140, 128, 110), (92, 90, 88), (156, 144, 122), (120, 104, 84), (84, 80, 74)], float)
    base = pal[idx % len(pal)] * (0.86 + 0.28 * ((idx * 7) % 5) / 4)[..., None]
    if tint: base *= np.array((1.08, .96, .82))
    grime = _grad(dome, (44, 38, 30), (255, 255, 255)) / 255.0
    alb = base * grime + (wrap_noise(size, 40, seed + 3)[..., None] - .5) * 22
    return _img(lit(dome * .8 + fbm(size, 12, seed + 7) * .2, alb, 1.9))

def tex_dirt(size=128, seed=8):
    h = fbm(size, 7, seed, 4)
    alb = _grad(h, (74, 52, 34), (132, 100, 66)) + (wrap_noise(size, 48, seed + 4)[..., None] - .5) * 26
    d1, d2, idx = cells(size, 22, seed + 2)
    stone = (d1 < 3.2 + 2.4 * ((idx * 3) % 4) / 3)
    sh = np.clip(1 - d1 / 6.0, 0, 1)
    alb[stone] = (np.array((126, 116, 102)) * (0.7 + 0.5 * sh[stone][:, None]))
    hh = np.where(stone, .6 + .4 * sh, h * .5)
    ruts = (np.sin(np.arange(size) / size * 2 * math.pi * 2)[None, :] * .5 + .5) * .25                 # two faint wheel ruts running across the tile
    return _img(lit(hh - ruts * .3, alb * (1 - ruts[..., None] * .25), 1.7))

def tex_vine(size=128, seed=4):
    """Vines and leaves on a transparent ground, tiling, with a soft shadow and a light edge so they stand off the wall (RGBA)."""
    rng = np.random.default_rng(seed)
    W = size
    layer = Image.new("RGBA", (W * 3, W * 3), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    stems, leaves = [], []
    for k in range(6):
        x = rng.uniform(0, W); y = rng.uniform(-10, 0)
        pts = []
        ph = rng.uniform(0, 6.28); amp = rng.uniform(5, 11); fr = rng.uniform(.04, .08); vx = rng.uniform(-.25, .25)
        for t in range(0, W + 24, 3):
            pts.append((x + math.sin(t * fr + ph) * amp + vx * t, y + t))
        stems.append(pts)
        for i in range(2, len(pts) - 1, 2):
            if rng.random() < .8:
                ang = rng.uniform(0, 6.28); sz = rng.uniform(5, 9)
                leaves.append((pts[i][0], pts[i][1], ang, sz, rng.random()))
    for ox in (0, W, 2 * W):
        for oy in (0, W, 2 * W):
            for (dx, dy, col, wd) in ((2, 2, (10, 18, 8, 150), 3), (0, 0, (52, 44, 28, 255), 2), (-1, -1, (92, 84, 52, 255), 1)):
                for pts in stems: d.line([(px + ox + dx, py + oy + dy) for px, py in pts], fill=col, width=wd)
            for (lx, ly, ang, sz, c) in leaves:
                dxv, dyv = math.cos(ang) * sz, math.sin(ang) * sz; nx, ny = -dyv * .85, dxv * .85
                cx, cy = lx + ox, ly + oy
                poly = [(cx - dxv, cy - dyv), (cx + nx, cy + ny), (cx + dxv, cy + dyv), (cx - nx, cy - ny)]
                d.polygon([(px + 2, py + 2) for px, py in poly], fill=(8, 16, 8, 150))
                dark = (34 + int(30 * c), 70 + int(40 * c), 28, 255); light = (88 + int(40 * c), 130 + int(40 * c), 52, 255)
                d.polygon(poly, fill=dark); d.polygon([(cx - dxv * .9, cy - dyv * .9), (cx + nx * .8, cy + ny * .8), (cx, cy)], fill=light)
                d.line([(cx - dxv, cy - dyv), (cx + dxv, cy + dyv)], fill=(28, 52, 22, 255), width=1)
    return layer.crop((W, W, 2 * W, 2 * W))

def tex_leaf(species, size=32, seed=1):
    base = {"oak": ((38, 62, 28), (96, 128, 52)), "maple": ((70, 62, 26), (186, 104, 34)), "birch": ((86, 118, 44), (170, 190, 86)),
            "evergreen": ((22, 44, 36), (58, 88, 66)), "sycamore": ((70, 92, 30), (178, 176, 70)), "bush": ((34, 64, 30), (92, 128, 50)),
            "berry": ((40, 70, 34), (104, 138, 58))}[species]
    h = fbm(size, 4, seed, 3) * .6 + fbm(size, 9, seed + 3, 2) * .4
    alb = _grad(h, *base) + (wrap_noise(size, 16, seed + 5)[..., None] - .5) * 30
    return _img(lit(h, alb, 0.9))

def tex_bark(species, size=(32, 64), seed=2):
    w, hgt = size
    if species == "birch":
        a = np.zeros((hgt, w, 3)); a[:] = (214, 210, 198)
        n = fbm(size, (3, 6), seed, 2)
        a *= (0.85 + 0.2 * n)[..., None]
        r = np.random.default_rng(seed)
        for _ in range(16):                                                                          # the dark horizontal scars
            y, x, L = r.integers(0, hgt), r.integers(0, w), r.integers(5, 14)
            for k in range(L): a[y % hgt, (x + k) % w] = (44, 40, 38); a[(y + 1) % hgt, (x + k) % w] *= .8
        return _img(lit(n * .4, a, 1.0))
    if species == "sycamore":
        d1, d2, idx = cells(size, 16, seed)
        pal = np.array([(150, 140, 120), (176, 160, 130), (118, 116, 96), (140, 130, 100), (170, 150, 120)], float)
        a = pal[idx % len(pal)] * (0.86 + .2 * wrap_noise(size, (4, 8), seed + 2)[..., None])
        return _img(lit(np.clip(d1 / (d2 + 1e-6), 0, 1) * .5, a, 1.2))
    cols = {"oak": ((38, 30, 24), (102, 84, 64)), "maple": ((72, 62, 54), (136, 118, 98)), "evergreen": ((74, 44, 32), (146, 90, 62))}[species]
    h = fbm(size, (4, 12) if species != "evergreen" else (3, 8), seed, 3)
    ridge = np.abs(np.sin(h * 14 + np.arange(w)[None, :] * (2 * math.pi / w) * 3)) ** 1.5
    a = _grad(ridge, *cols) + (wrap_noise(size, (8, 16), seed + 4)[..., None] - .5) * 20
    return _img(lit(ridge * .7, a, 1.5))

def tex_rock(size=64, seed=6):
    d1, d2, idx = cells(size, 14, seed)
    h = fbm(size, 4, seed + 1, 3)
    crack = np.clip(1 - np.abs(d2 - d1) / 2.2, 0, 1)
    alb = _grad(h, (84, 82, 78), (158, 154, 146)) * (1 - crack[..., None] * .55)
    moss = (fbm(size, 5, seed + 9, 2) > .6)
    alb[moss] = alb[moss] * .45 + np.array((72, 96, 40)) * .55                                     # moss in the low places
    return _img(lit(h * .8 - crack * .3, alb, 1.0))

def tex_rust(size=64, seed=7):
    h = fbm(size, 5, seed, 4)
    streak = fbm(size, (3, 14), seed + 3, 3)
    alb = _grad(h, (86, 40, 22), (176, 98, 44)) * (0.78 + 0.4 * streak[..., None])
    flake = wrap_noise(size, 36, seed + 6) > .88
    alb[flake] = np.array((52, 36, 28))
    paint = wrap_noise(size, 12, seed + 8) > .82
    alb[paint] = alb[paint] * .4 + np.array((90, 104, 98)) * .6                                     # old paint, flaking
    return _img(lit(h * .6 + streak * .2, alb, 1.5))

def tex_wood(size=(64, 32), seed=9):
    w, hgt = size
    g = fbm(size, (2, 14), seed, 3)                                                                 # grain runs along x
    alb = _grad(g, (60, 50, 40), (138, 124, 104)) * (0.9 + .2 * wrap_noise(size, (8, 3), seed + 2)[..., None])
    rot_ = fbm(size, (4, 4), seed + 5, 2) > .66
    alb[rot_] = alb[rot_] * .48 + np.array((22, 24, 16)) * .52                                      # rotten, dark patches
    green = fbm(size, (3, 3), seed + 8, 2) > .74
    alb[green] = alb[green] * .6 + np.array((60, 78, 34)) * .4
    return _img(lit(g * .5, alb, 1.3))

def tex_steel(size=32, seed=10):
    n = fbm(size, (2, 10), seed, 3)
    alb = _grad(n, (70, 74, 80), (132, 138, 146)) + (wrap_noise(size, 24, seed + 3)[..., None] - .5) * 16
    r = np.random.default_rng(seed)
    for _ in range(10):
        y, x, L = r.integers(0, size), r.integers(0, size), r.integers(4, 12)
        for k in range(L): alb[y, (x + k) % size] *= 1.2
    return _img(lit(n * .5, alb, 1.0))

# ------------------------------------------------------------------ geometry
def _jit(rng, a): return 1 + a * (rng.random() * 2 - 1)

def blob(name, rx, ry, rz, mat, seed=0, segs=7, lat=(-55, 0, 55), jitter=0.2, uv=(2.0, 1.4)):
    """A faceted ellipsoid centred on the origin: rings of jittered points between two poles. Flat-shaded."""
    segs = max(segs, int(round(segs * 1.4)))                                           # detail pass: lumpier, rounder masses
    rng = np.random.default_rng(seed)
    V = [(0, -ry * _jit(rng, jitter * .5), 0)]; UV = [(0.5 * uv[0], 0.0)]
    for j, la in enumerate(lat):
        c, sn = math.cos(math.radians(la)), math.sin(math.radians(la))
        for i in range(segs):
            a = 2 * math.pi * (i + .5 * (j % 2)) / segs; k = _jit(rng, jitter)
            V.append((rx * c * math.cos(a) * k, ry * sn * _jit(rng, jitter * .6), rz * c * math.sin(a) * k))
            UV.append(((i / segs) * uv[0], (j + 1) / (len(lat) + 1) * uv[1]))
    V.append((0, ry * _jit(rng, jitter * .5), 0)); UV.append((0.5 * uv[0], uv[1]))
    F = []; n = len(lat); top = len(V) - 1
    for i in range(segs): F.append((0, 1 + (i + 1) % segs, 1 + i))
    for j in range(n - 1):
        for i in range(segs):
            a0 = 1 + j * segs + i; a1 = 1 + j * segs + (i + 1) % segs; b0 = a0 + segs; b1 = a1 + segs
            F += [(a0, a1, b1), (a0, b1, b0)]
    for i in range(segs):
        a0 = 1 + (n - 1) * segs + i; a1 = 1 + (n - 1) * segs + (i + 1) % segs
        F.append((a0, a1, top))
    return Part(name, V, F, UV, mat, False).fix_winding()

def trunk(name, base_r, top_r, h, mat, lean=(0.0, 0.0), sides=6, segs=4, flare=1.45, seed=0, uvs=1.0):
    """A tapered trunk from the origin up, bending a little and swelling at the roots."""
    rng = np.random.default_rng(seed)
    path = []; rad = []
    for k in range(segs + 1):
        t = k / segs
        path.append((lean[0] * t * t + rng.uniform(-.015, .015) * h * (0 < k < segs), h * t, lean[1] * t * t + rng.uniform(-.015, .015) * h * (0 < k < segs)))
        rad.append((base_r * flare if k == 0 else base_r + (top_r - base_r) * t) * (1.0 if k else 1.0))
    rad[1] = base_r * (1 + (flare - 1) * .35)
    return sweep(name, path, rad, mat, sides, uvs, smooth=False, cap=True)

def branch(name, p0, p1, r0, r1, mat, sides=5, bend=0.05):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); m = (p0 + p1) / 2 + np.array((0, bend, 0))
    return sweep(name, [p0, m, p1], [r0, (r0 + r1) / 2, r1], mat, sides, 1.0, smooth=False, cap=True)

def cone(name, r, h, mat, segs=7, y0=0.0, droop=0.0, seed=0, uv=(2.0, 1.5)):
    """A rough spruce tier: a jittered cone with a slightly sagging skirt."""
    segs = int(round(segs * 1.5))                                                       # detail pass: a raggeder skirt
    rng = np.random.default_rng(seed)
    V = [(0, y0 + h, 0)]; UV = [(0.5 * uv[0], 0)]
    for i in range(segs):
        a = 2 * math.pi * i / segs; k = _jit(rng, .16)
        V.append((r * k * math.cos(a), y0 - droop, r * k * math.sin(a))); UV.append((i / segs * uv[0], uv[1]))
    V.append((0, y0 + h * .2, 0)); UV.append((0.5 * uv[0], uv[1] * .6))
    F = [(0, 1 + i, 1 + (i + 1) % segs) for i in range(segs)] + [(len(V) - 1, 1 + (i + 1) % segs, 1 + i) for i in range(segs)]
    return Part(name, V, F, UV, mat, False).fix_winding()

def rock(name, kind, w, h, d, mat, seed=0, segs=8, rings=4, uvs=0.6):
    """A rock sitting flat on y = 0, centred on x = z = 0. kind: 'boulder', 'slab' (layered) or 'spire' (tapering)."""
    segs = int(round(segs * 1.25)); rings += 1                                          # detail pass: more facets and ledges
    rng = np.random.default_rng(seed)
    lat = np.linspace(-62, 62, rings)
    V = [(0, 0.0, 0)]
    ring_rows = []
    for j, la in enumerate(lat):
        t = (la + 62) / 124.0                                                            # 0 at the base, 1 at the top
        c = math.cos(math.radians(la)); y = h * (0.04 + 0.96 * t) if kind != "slab" else h * round(t * 3) / 3 * .96 + h * .04
        taper = (1.0 - 0.72 * t) if kind == "spire" else 1.0
        row = []
        for i in range(segs):
            a = 2 * math.pi * (i + .5 * (j % 2)) / segs; k = _jit(rng, .26 if kind != "slab" else .18)
            row.append((w / 2 * c * math.cos(a) * k * taper, y * _jit(rng, .10), d / 2 * c * math.sin(a) * k * taper))
        ring_rows.append(row)
    for row in ring_rows: V += row
    top_y = h * (1.0 if kind != "spire" else 1.05)
    V.append((rng.uniform(-.05, .05) * w, top_y, rng.uniform(-.05, .05) * d))
    V = np.array(V, float)
    V[:, 1] = np.maximum(V[:, 1], 0.0)
    base_n = 1 + 0
    for i in range(segs): V[1 + i, 1] = 0.0                                              # the lowest ring is the flat bottom
    F = []; n = len(lat)
    for i in range(segs): F.append((0, 1 + (i + 1) % segs, 1 + i))
    for j in range(n - 1):
        for i in range(segs):
            a0 = 1 + j * segs + i; a1 = 1 + j * segs + (i + 1) % segs; b0 = a0 + segs; b1 = a1 + segs
            F += [(a0, a1, b1), (a0, b1, b0)]
    top = len(V) - 1
    for i in range(segs):
        a0 = 1 + (n - 1) * segs + i; a1 = 1 + (n - 1) * segs + (i + 1) % segs
        F.append((a0, a1, top))
    F = np.array(F); tri = V[F]                                                      # unshare the vertices: each face gets its own UVs
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ax = np.abs(nrm).argmax(1)
    uvs_ = np.zeros((len(F), 3, 2))
    for k in range(len(F)):
        t = tri[k]
        uvs_[k] = {0: t[:, [2, 1]], 1: t[:, [0, 2]], 2: t[:, [0, 1]]}[int(ax[k])] / uvs
    return Part(name, tri.reshape(-1, 3), np.arange(len(F) * 3).reshape(-1, 3), uvs_.reshape(-1, 2), mat, False).fix_winding()

def wire(name, p0, p1, sag, mat, r=0.004, n=9, barbs=0, barb_mat=None, seed=0, sides=3):
    """A wire strung from p0 to p1, hanging by `sag` in the middle. With barbs>0 it also returns the barb stars (merged into one part)."""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    pts = []
    for k in range(n + 1):
        t = k / n; pts.append(p0 + (p1 - p0) * t - np.array((0, 4 * sag * t * (1 - t), 0)))
    parts = [sweep(name, pts, r, mat, sides, 1.0, smooth=False, cap=False)]
    if barbs:
        rng = np.random.default_rng(seed); V = []; F = []; UV = []
        for b in range(barbs):
            t = (b + .5) / barbs; c = p0 + (p1 - p0) * t - np.array((0, 4 * sag * t * (1 - t), 0))
            L = 0.05; a = rng.uniform(0, math.pi)
            for rot_a in (a, a + math.pi / 2):
                u = np.array((math.cos(rot_a) * .5, math.sin(rot_a), math.cos(rot_a + 1) * .5)); u /= np.linalg.norm(u)
                q = np.cross(u, (p1 - p0) / (np.linalg.norm(p1 - p0) + 1e-9)); q /= np.linalg.norm(q) + 1e-9
                i0 = len(V); V += [c - u * L, c + u * L, c + q * 0.006]; UV += [(0, 0), (1, 0), (.5, 1)]
                F += [(i0, i0 + 1, i0 + 2), (i0, i0 + 2, i0 + 1)]
        parts.append(Part(name + " barbs", V, F, UV, barb_mat or mat, False))
    return parts

# ------------------------------------------------------------------ furniture: finished wood, a sunburst top, dark marble, fresh breaks
FURN = {"light": ((188, 140, 88), (232, 194, 134)), "light2": ((212, 172, 112), (244, 214, 160)),
        "dark": ((48, 30, 20), (104, 66, 42)), "dark2": ((72, 46, 30), (132, 92, 58))}

def tex_furn_wood(kind, size=(64, 64), seed=1):
    """Planed, oiled wood: grain running along x, fine pores, a soft sheen."""
    w, h = size
    g = fbm(size, (2, 10), seed, 3)
    yy = np.arange(h)[:, None] * np.ones((1, w))
    stripe = np.sin(yy * .9 + g * 9) * .5 + .5
    alb = _grad(stripe * .55 + g * .45, *FURN[kind])
    alb *= (0.94 + .12 * wrap_noise(size, (24, 48), seed + 3)[..., None])
    return _img(lit(g * .25, alb, .6))

def tex_parquet(kind, size=64, seed=2):
    """A round top laid as a sunburst: 16 wedges of planks from the centre, each a slightly different tone, and a border band."""
    c0, c1 = FURN[kind]
    yy, xx = np.mgrid[0:size, 0:size] + .5
    dx, dy = xx - size / 2, yy - size / 2
    r = np.hypot(dx, dy) / (size / 2); th = (np.arctan2(dy, dx) + math.pi) / (2 * math.pi)
    wedge = np.floor(th * 16).astype(int)
    rng = np.random.default_rng(seed); tone = rng.uniform(.25, .9, 16)
    within = th * 16 - wedge                                                           # 0..1 across each wedge: the grain runs along it, out from the centre
    grain = (np.sin(within * 2 * math.pi * 2.5 + fbm(size, 6, seed, 2) * 5 + r * 3) * .5 + .5)
    t = tone[wedge] * .7 + grain * .3
    alb = _grad(t, c0, c1)
    edge = np.abs((th * 16) - np.round(th * 16)) < .05 * np.maximum(1, 1 / (r + .05))
    alb[edge & (r < .86)] *= .62                                                       # the seams between wedges
    band = (r > .86)
    alb[band] = _grad(np.full(band.sum(), .45), c0, c1) * (0.9 + .1 * grain[band][:, None])
    alb[(r > .84) & (r < .88)] *= .6
    alb[r < .07] *= .8
    return _img(lit(grain * .15, alb, .5))

def tex_stone_dark(size=64, seed=3):
    """Dark marble: charcoal with pale and tan veins, polished."""
    a = fbm(size, 3, seed, 4)
    v1 = 1 - np.abs(2 * fbm(size, 3, seed + 5, 3) - 1)                                 # ridged noise makes the veins
    v2 = 1 - np.abs(2 * fbm(size, 6, seed + 9, 2) - 1)
    alb = _grad(a, (30, 30, 34), (76, 72, 74))
    alb = np.where((v1 > .965)[..., None], _grad((v1 - .965) / .035, (128, 124, 120), (214, 210, 204)), alb)
    alb = np.where(((v2 > .975) & (v1 <= .965))[..., None], alb * .55 + np.array((150, 120, 92)) * .45, alb)
    return _img(lit(a * .2, alb, .5))

def tex_raw(kind, size=32, seed=4):
    """The inside of a break: fresh, pale wood fibres, or rough pale stone."""
    if kind == "wood":
        g = fbm(size, (2, 10), seed, 3); alb = _grad(g, (176, 140, 96), (232, 204, 156))
    else:
        g = fbm(size, 6, seed, 3); alb = _grad(g, (96, 94, 96), (160, 156, 152))
    return _img(lit(g, alb, 1.4))

def boxmap(part, scale=0.25, vertical=False):
    """Give a part per-face UVs: each face takes the texture along its own plane, so the grain runs along the piece.
    vertical=True puts the grain up the part (legs); otherwise along x (tops, aprons)."""
    V, F = part.V, part.F
    tri = V[F]; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); ax = np.abs(n).argmax(1)
    UV = np.zeros((len(F), 3, 2))
    for k in range(len(F)):
        t = tri[k]; a = int(ax[k])
        if a == 1: u, v = t[:, 0], t[:, 2]
        elif a == 0: u, v = (t[:, 1], t[:, 2]) if vertical else (t[:, 2], t[:, 1])
        else: u, v = (t[:, 1], t[:, 0]) if vertical else (t[:, 0], t[:, 1])
        UV[k, :, 0], UV[k, :, 1] = u / scale, v / scale
    return Part(part.name, tri.reshape(-1, 3), np.arange(len(F) * 3).reshape(-1, 3), UV.reshape(-1, 2), part.mat, False)

# ------------------------------------------------------------------ ground and outdoor textures
GRASS = {"green": ((40, 84, 26), (122, 164, 58)), "dry": ((126, 108, 52), (210, 190, 112)), "dead": ((86, 70, 46), (152, 130, 92)),
         "reed": ((46, 74, 36), (112, 138, 70))}

def tex_grass(kind, size=64, seed=1, n=30):
    """Blades of grass on a transparent ground (RGBA), roots at the bottom edge: for crossed cards."""
    rng = np.random.default_rng(seed); W = H = size
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lo, hi = GRASS[kind]
    for k in range(n):
        x = rng.uniform(3, W - 3); ht = rng.uniform(.45, .98) * H; bend = rng.uniform(-.35, .35) * ht; w = rng.uniform(1.6, 3.2)
        t = k / n; col = tuple(int(lo[i] + (hi[i] - lo[i]) * rng.uniform(.2, 1)) for i in range(3)) + (255,)
        pts_l, pts_r = [], []
        for s in range(7):
            u = s / 6; y = H - u * ht; cx = x + bend * u * u
            ww = w * (1 - u) + .4
            pts_l.append((cx - ww, y)); pts_r.append((cx + ww, y))
        d.polygon(pts_l + pts_r[::-1], fill=col)
        d.line([pts_l[0], (x + bend * .5, H - ht * .7)], fill=tuple(int(c * .7) for c in col[:3]) + (255,), width=1)
    if kind == "reed":
        pass
    a = np.asarray(im, float)
    shade = np.linspace(1.08, .55, H)[::-1][:, None, None]                     # darker toward the roots
    a[..., :3] *= np.clip(shade, .55, 1.1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def tex_weeds(kind, size=64, seed=2):
    """Broad-leaved weeds with small flowers (yellow or white), RGBA."""
    rng = np.random.default_rng(seed); W = H = size
    im = tex_grass("green", size, seed + 7, 10); d = ImageDraw.Draw(im)
    for k in range(9):
        x = rng.uniform(6, W - 6); y = rng.uniform(H * .35, H - 4); L = rng.uniform(7, 13); a = rng.uniform(-2.4, -.7)
        dx, dy = math.cos(a) * L, math.sin(a) * L; nx, ny = -dy * .45, dx * .45
        d.polygon([(x, y), (x + dx * .5 + nx, y + dy * .5 + ny), (x + dx, y + dy), (x + dx * .5 - nx, y + dy * .5 - ny)], fill=(54 + int(rng.integers(0, 40)), 98 + int(rng.integers(0, 40)), 34, 255))
    fc = (238, 206, 40) if kind == "yellow" else (236, 234, 226)
    for k in range(10):
        x = rng.uniform(6, W - 6); y = rng.uniform(4, H * .55)
        d.line([(x, y + 2), (x + rng.uniform(-2, 2), H - 6)], fill=(60, 100, 40, 255), width=1)
        d.ellipse([x - 2.5, y - 2.5, x + 2.5, y + 2.5], fill=fc + (255,)); d.point((x, y), fill=(200, 150, 30, 255))
    return im

LITTER = {"autumn": [(176, 84, 30), (204, 140, 40), (150, 48, 28), (120, 84, 44), (190, 168, 64)], "green": [(70, 104, 36), (96, 130, 50), (58, 86, 34), (120, 140, 60)],
          "brown": [(96, 70, 44), (120, 90, 56), (74, 56, 38), (140, 108, 70)]}
def tex_litter(kind, size=128, seed=3, n=90, twigs=8):
    """Fallen leaves and a few twigs on a transparent ground (RGBA): a decal for floors, roads and the forest."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(twigs):
        x, y = rng.uniform(0, size, 2); a = rng.uniform(0, 6.28); L = rng.uniform(14, 34)
        d.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], fill=(58, 44, 30, 255), width=2)
        d.line([(x + math.cos(a) * L * .5, y + math.sin(a) * L * .5), (x + math.cos(a) * L * .5 + math.cos(a + .7) * 8, y + math.sin(a) * L * .5 + math.sin(a + .7) * 8)], fill=(66, 50, 34, 255), width=1)
    pal = LITTER[kind]
    for k in range(n):
        x, y = rng.uniform(4, size - 4, 2); a = rng.uniform(0, 6.28); L = rng.uniform(3.5, 7)
        dx, dy = math.cos(a) * L, math.sin(a) * L; nx, ny = -dy * .6, dx * .6
        col = pal[int(rng.integers(0, len(pal)))]; col = tuple(int(c * rng.uniform(.8, 1.1)) for c in col)
        poly = [(x - dx, y - dy), (x + nx, y + ny), (x + dx, y + dy), (x - nx, y - ny)]
        d.polygon([(px + 1.5, py + 1.5) for px, py in poly], fill=(20, 16, 10, 120))
        d.polygon(poly, fill=col + (255,)); d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=tuple(int(c * .65) for c in col) + (255,), width=1)
    return im

def tex_ground(kind, size=128, seed=4):
    """Tileable ground: mud, grass, forest floor, asphalt, concrete."""
    if kind == "mud":
        h = fbm(size, 5, seed, 4); alb = _grad(h, (42, 30, 20), (104, 80, 54))
        wet = fbm(size, 4, seed + 3, 2) < .38
        alb[wet] = alb[wet] * .55 + np.array((70, 76, 82)) * .25                  # standing water in the low places
        return _img(lit(h, alb, 1.3))
    if kind == "grass":
        h = fbm(size, 6, seed, 3); bl = (wrap_noise(size, (64, 16), seed + 5) > .55)
        alb = _grad(h, (46, 72, 28), (112, 140, 56)); alb[bl] *= 1.15
        dry = fbm(size, 3, seed + 8, 2) > .62; alb[dry] = alb[dry] * .5 + np.array((150, 134, 72)) * .5
        dirt = fbm(size, 4, seed + 9, 2) < .28; alb[dirt] = alb[dirt] * .4 + np.array((96, 74, 50)) * .6
        return _img(lit(h * .6 + bl * .2, alb, 1.2))
    if kind == "forest":
        h = fbm(size, 6, seed, 3); alb = _grad(h, (38, 28, 20), (92, 70, 46))
        base = _img(lit(h, alb, 1.2)).convert("RGBA")
        lit_ = tex_litter("brown", size, seed + 2, 140, 12); base.alpha_composite(lit_)
        return base.convert("RGB")
    if kind == "asphalt":
        h = fbm(size, 10, seed, 3); alb = _grad(h, (44, 44, 46), (86, 84, 82))
        sp = wrap_noise(size, 64, seed + 2) > .7; alb[sp] *= 1.35
        return _img(lit(h * .3, alb, .8))
    # concrete: slabs with joints, cracks and stains
    h = fbm(size, 5, seed, 3); alb = _grad(h, (122, 120, 114), (176, 172, 164))
    yy, xx = np.mgrid[0:size, 0:size]
    joint = (xx % (size // 2) < 1) | (yy % (size // 2) < 1)
    d1, d2, idx = cells(size, 6, seed + 3); crack = np.abs(d2 - d1) < 1.0
    st = fbm(size, 3, seed + 5, 2) > .65
    alb[st] *= .78; alb[joint] *= .45; alb[crack & (fbm(size, 4, seed + 6, 2) > .5)] *= .5
    return _img(lit(h * .3 - joint * .3, alb, 1.0))

def tex_road(state, size=128, seed=5):
    """A two-lane road, tiling along its length (v): white edge lines, a dashed yellow centre line. state: clean / cracked / ruined."""
    a = np.asarray(tex_ground("asphalt", size, seed), float).copy()
    yy, xx = np.mgrid[0:size, 0:size]
    paint = .95 if state == "clean" else (.6 if state == "cracked" else .28)
    fade = fbm(size, 6, seed + 9, 2)
    def stripe(mask, col):
        m = mask & (fade < .45 + paint * .55)
        a[m] = a[m] * (1 - paint) + np.array(col) * paint
    stripe((np.abs(xx - size * .07) < 1.5), (226, 224, 214)); stripe((np.abs(xx - size * .93) < 1.5), (226, 224, 214))
    stripe((np.abs(xx - size * .5) < 1.3) & ((yy % (size // 2)) < size // 4), (214, 170, 40))
    if state != "clean":
        d1, d2, idx = cells(size, 9 if state == "cracked" else 16, seed + 4)
        crack = (np.abs(d2 - d1) < (0.9 if state == "cracked" else 1.4)) & (fbm(size, 4, seed + 6, 2) > (.45 if state == "cracked" else .3))
        a[crack] *= .35
        patch = (fbm(size, 3, seed + 7, 2) > .7); a[patch] = a[patch] * .7
    if state == "ruined":
        for k, (u, v, r) in enumerate(POTHOLES):
            d = np.hypot(((xx - u * size + size / 2) % size) - size / 2, ((yy - v * size + size / 2) % size) - size / 2)
            hole = d < r * size; rim = (d >= r * size) & (d < r * size + 2)
            a[hole] = np.array((40, 34, 28)) * (0.8 + .4 * (d[hole] / (r * size))[:, None]); a[rim] *= .6
            water = d < r * size * .5; a[water] = a[water] * .4 + np.array((70, 80, 90)) * .6
        weeds = (fbm(size, 8, seed + 11, 2) > .72) & (a.sum(2) < 150)
        a[weeds] = a[weeds] * .3 + np.array((70, 100, 40)) * .7
    return _img(a)
POTHOLES = [(.30, .22, .07), (.68, .63, .09), (.22, .80, .05)]                   # (u, v, radius): the ruined road dips its mesh at the same places

def tex_paint(color, rust=0.0, size=64, seed=6, scratches=12, holes=0):
    """Painted metal: a base colour, scratches, rust taking over by `rust` (0..1), and optional bullet holes."""
    h = fbm(size, 5, seed, 3)
    alb = np.zeros((size, size, 3)); alb[:] = color; alb *= (0.88 + .2 * h[..., None])
    r = np.random.default_rng(seed)
    for _ in range(scratches):
        y, x, L = r.integers(0, size), r.integers(0, size), r.integers(4, 16)
        for k in range(L): alb[(y + k // 3) % size, (x + k) % size] = alb[(y + k // 3) % size, (x + k) % size] * .6 + 100
    if rust > 0:
        rm = fbm(size, 4, seed + 3, 3) < rust * .75
        rust_tex = np.asarray(tex_rust(size, seed + 4), float)
        alb[rm] = rust_tex[rm]
    for _ in range(holes):
        y, x = r.integers(3, size - 3, 2)
        yy, xx = np.mgrid[0:size, 0:size]; dd = np.hypot(yy - y, xx - x)
        alb[dd < 3.5] = alb[dd < 3.5] * .5 + np.array((140, 70, 30)) * .5; alb[dd < 1.8] = (16, 14, 12)
    return _img(lit(h * .2, alb, .6))

def tex_burnt(size=64, seed=7):
    h = fbm(size, 5, seed, 4)
    alb = _grad(h, (16, 14, 14), (70, 64, 60))
    rust = fbm(size, 4, seed + 2, 3) > .6; alb[rust] = alb[rust] * .4 + np.array((120, 62, 30)) * .6
    ash = wrap_noise(size, 28, seed + 4) > .82; alb[ash] = np.array((128, 124, 118))
    return _img(lit(h, alb, 1.0))

def tex_rings(kind="fresh", size=32, seed=8):
    """A cut log end: growth rings, a crack, and the bark at the edge."""
    yy, xx = np.mgrid[0:size, 0:size] + .5; r = np.hypot(xx - size / 2, yy - size / 2) / (size / 2)
    n = fbm(size, 4, seed, 2)
    ring = np.sin((r + n * .08) * 38) * .5 + .5
    lo, hi = {"fresh": ((176, 136, 86), (226, 190, 132)), "old": ((92, 84, 72), (140, 130, 112)), "burnt": ((20, 18, 16), (60, 46, 34))}[kind]
    alb = _grad(ring * .6 + n * .4, lo, hi)
    alb[r > .9] = (64, 48, 36); alb[(np.abs(np.arctan2(yy - size / 2, xx - size / 2) - .7) < .05) & (r < .8)] *= .5
    return _img(alb)

def tex_bark_variant(kind, size=(32, 64), seed=9):
    """Bark that has seen weather: 'mossy', 'rotten', 'dead' (grey and bare) or 'burnt'."""
    base = np.asarray(tex_bark("oak", size, seed), float)
    if kind == "dead":
        g = base.mean(2, keepdims=True); base = g * np.array((1.05, 1.02, 1.0)) * 1.12 + 18
    elif kind == "burnt":
        base = base * .28; ember = fbm(size, (3, 8), seed + 1, 2) > .78; base[ember] = base[ember] * .5 + np.array((120, 50, 20)) * .5
    else:
        moss = np.asarray(tex_moss(64, seed + 3), float)[:size[1], :size[0]]
        m = fbm(size, (2, 5), seed + 4, 2) > (.5 if kind == "mossy" else .62)
        base[m] = moss[m]
        if kind == "rotten":
            base *= .72; spots = wrap_noise(size, (10, 20), seed + 6) > .86; base[spots] = (196, 170, 120)
    return _img(base)

# ------------------------------------------------------------------ signs, cones, barricades, tyres
def _font(size):
    from PIL import ImageFont
    try: return ImageFont.load_default(size=size)
    except TypeError: return ImageFont.load_default()

def _weather(im, state, seed):
    """Age a painted sign: 'clean' leaves it, 'rusty' fades it, rusts the edges and adds bullet holes."""
    if state == "clean": return im
    a = np.asarray(im, float).copy(); size = a.shape[0]
    a = a * .78 + np.array((120, 110, 96)) * .22                                   # sun-faded
    rust = np.asarray(tex_rust(size, seed), float); yy, xx = np.mgrid[0:size, 0:size]
    edge = np.minimum(np.minimum(xx, size - 1 - xx), np.minimum(yy, size - 1 - yy)) < size * .1
    m = (fbm(size, 5, seed + 2, 2) > .55) & (edge | (fbm(size, 3, seed + 3, 2) > .72))
    a[m] = rust[m]
    r = np.random.default_rng(seed)
    for _ in range(5):
        y, x = r.integers(size * .2, size * .8, 2); dd = np.hypot(yy - y, xx - x)
        a[dd < 3.2] = a[dd < 3.2] * .4 + np.array((150, 70, 30)) * .6; a[dd < 1.6] = (14, 12, 10)
    return _img(a)

def tex_stop(state="clean", size=64, seed=50):
    im = Image.new("RGB", (size, size), (190, 190, 186)); d = ImageDraw.Draw(im)
    oct_ = lambda r: [(size / 2 + r * math.cos(math.radians(22.5 + 45 * k)), size / 2 + r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    d.polygon(oct_(size * .5), fill=(236, 234, 228)); d.polygon(oct_(size * .45), fill=(184, 26, 30))
    d.text((size / 2, size / 2), "STOP", font=_font(size // 4), fill=(242, 240, 236), anchor="mm")
    return _weather(im, state, seed)

def tex_sign_blank(state="clean", size=64, seed=51, color=(30, 104, 62)):
    im = Image.new("RGB", (size, size), color); d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, size - 4, size - 4], radius=5, outline=(232, 232, 226), width=2)
    return _weather(im, state, seed)

def tex_cone(state="new", size=32, seed=52):
    """Orange with two white reflective bands (v: 0 at the top of the cone, 1 at the bottom)."""
    orange = (232, 96, 24) if state == "new" else (198, 116, 70)
    a = np.zeros((size, size, 3)); a[:] = orange
    for v0, v1 in ((.30, .42), (.55, .64)): a[int(v0 * size):int(v1 * size)] = (236, 236, 230) if state == "new" else (190, 186, 172)
    if state != "new":
        g = fbm(size, 4, seed, 2); a *= (0.75 + .3 * g[..., None]); a[int(size * .8):] *= .7                      # grime, thickest at the bottom
    return _img(a * (0.92 + .1 * wrap_noise(size, 8, seed + 1)[..., None]))

def tex_stripes(state="new", size=64, seed=53):
    """Diagonal orange and white barricade stripes."""
    yy, xx = np.mgrid[0:size, 0:size]
    band = ((xx + yy) // (size // 4)) % 2 == 0
    a = np.where(band[..., None], np.array((230, 104, 26) if state == "new" else (186, 112, 66)), np.array((238, 236, 228) if state == "new" else (186, 180, 164))).astype(float)
    if state != "new":
        a *= (0.72 + .35 * fbm(size, 4, seed, 2)[..., None])
        chip = wrap_noise(size, 20, seed + 2) > .8; a[chip] = (120, 96, 70)
    return _img(a)

def tex_tread(size=32, seed=54):
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.zeros((size, size, 3)); a[:] = (34, 34, 36)
    a[(yy % 8 < 2) | ((xx + yy) % 11 < 1)] = (20, 20, 22)
    a *= (0.9 + .2 * wrap_noise(size, 8, seed)[..., None])
    return _img(a)

# ------------------------------------------------------------------ building surfaces (64 px per metre; wear: clean / peeling (or worn) / holed)
def _age_wall(a, wear, seed, size):
    """Peeling paint, water stains running down from the top, grime along the bottom."""
    if wear == "clean": return a
    plaster = np.zeros_like(a); plaster[:] = (196, 190, 176); plaster *= (0.85 + .2 * fbm(size, 8, seed + 1, 2)[..., None])
    flake = fbm(size, 6, seed + 2, 3) > .62
    a[flake] = plaster[flake]
    edge = (fbm(size, 6, seed + 2, 3) > .58) & ~flake; a[edge] *= .7                        # the curled edge of the flakes
    yy, xx = np.mgrid[0:size, 0:size]
    drip = (wrap_noise((size, size), (12, 2), seed + 3) > .62)
    a[drip] = a[drip] * np.array((.78, .70, .56))
    a *= (1 - .25 * np.clip((yy / size - .75) * 4, 0, 1))[..., None]                     # grime toward the floor
    return a

def tex_wall_paint(color, wear="clean", size=64, seed=60):
    a = np.zeros((size, size, 3)); a[:] = color
    a *= (0.93 + .1 * fbm(size, (3, 12), seed, 2)[..., None])
    return _img(lit(fbm(size, 10, seed + 9, 2) * .1, _age_wall(a, wear, seed, size), .5))

def tex_wallpaper(color, accent, wear="clean", size=64, seed=61):
    a = np.zeros((size, size, 3)); a[:] = color
    yy, xx = np.mgrid[0:size, 0:size]
    a[(xx % 16) < 2] = np.array(color) * .82                                                # stripes
    im = _img(a); d = ImageDraw.Draw(im)
    for cx, cy in ((8, 8), (8, 40), (24, 24), (24, 56), (40, 8), (40, 40), (56, 24), (56, 56)):     # a small flower motif on a diamond grid
        for k in range(5):
            ang = k * 2 * math.pi / 5; d.ellipse([cx + 3 * math.cos(ang) - 1.6, cy + 3 * math.sin(ang) - 1.6, cx + 3 * math.cos(ang) + 1.6, cy + 3 * math.sin(ang) + 1.6], fill=accent)
        d.ellipse([cx - 1, cy - 1, cx + 1, cy + 1], fill=(220, 196, 120))
    a = np.asarray(im, float).copy()
    if wear != "clean":                                                                      # torn, hanging strips show the plaster
        torn = (wrap_noise((size, size), (4, 1), seed + 5) > .7) & (yy > size * .25)
        a[torn] = (190, 184, 170)
    return _img(lit(fbm(size, 10, seed + 9, 2) * .1, _age_wall(a, wear, seed, size), .5))

def tex_siding(color, wear="clean", size=64, seed=62):
    """Clapboard siding: horizontal boards with a shadow under each lap (8 boards a metre)."""
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.zeros((size, size, 3)); a[:] = color
    a *= (0.9 + .12 * fbm(size, (2, 16), seed, 2)[..., None])
    lap = yy % 8; a[lap == 7] *= .55; a[lap == 0] *= 1.08
    if wear != "clean":
        bare = fbm(size, 5, seed + 2, 3) > .58; a[bare] = (142, 132, 116)
        a *= (1 - .3 * np.clip((yy / size - .7) * 3, 0, 1))[..., None]
        moss = (fbm(size, 4, seed + 4, 2) > .62) & (yy > size * .65); a[moss] = a[moss] * .5 + np.array((70, 92, 40)) * .5
    return _img(a)

def tex_brick(wear="clean", size=64, seed=63):
    yy, xx = np.mgrid[0:size, 0:size]
    row = yy // 8; off = (row % 2) * 8
    mortar = (yy % 8 == 0) | (((xx + off) % 16) == 0)
    r = np.random.default_rng(seed); tone = r.uniform(.8, 1.15, (size // 8 + 1, size // 16 + 2))
    a = np.zeros((size, size, 3)); a[:] = (150, 66, 48)
    a *= tone[row, (xx + off) // 16][..., None]
    a *= (0.9 + .15 * wrap_noise(size, 32, seed + 1)[..., None])
    a[mortar] = (176, 170, 156)
    if wear != "clean":
        soot = fbm(size, 4, seed + 2, 2) > .55; a[soot] *= .6
        gone = mortar & (wrap_noise(size, 20, seed + 3) > .6); a[gone] = (60, 52, 46)
        moss = (fbm(size, 4, seed + 4, 2) > .65); a[moss] = a[moss] * .5 + np.array((70, 92, 40)) * .5
    return _img(lit(1 - mortar * 1.0, a, .5))

def tex_lath(size=32, seed=64):
    """What's inside a broken plaster wall: wooden lath strips with crumbling plaster between them."""
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.zeros((size, size, 3)); a[:] = (196, 188, 170)
    strip = (yy % 6) < 4
    a[strip] = (140, 108, 70); a[strip] *= (0.85 + .3 * fbm(size, (2, 8), seed, 2)[strip][:, None])
    chunks = fbm(size, 6, seed + 2, 2) > .62; a[chunks] = (210, 204, 190)
    return _img(lit(strip * .6, a, .8))

def tex_door(kind, wear="clean", size=64, seed=65):
    """A four-panel door, mapped once across the leaf (u across, v down)."""
    if kind == "dark": a = np.asarray(tex_furn_wood("dark", (size, size), seed), float).copy()
    else:
        a = np.zeros((size, size, 3)); a[:] = {"white": (226, 222, 210), "green": (92, 120, 96)}[kind]
        a *= (0.94 + .08 * fbm(size, (2, 8), seed, 2)[..., None])
    sh = np.zeros((size, size))
    for (x0, y0, x1, y1) in ((8, 6, 29, 28), (35, 6, 56, 28), (8, 34, 29, 58), (35, 34, 56, 58)):
        sh[y0:y1, x0:x1] = .5; sh[y0:y0 + 2, x0:x1] = 0; sh[y0:y1, x0:x0 + 2] = 0; sh[y1 - 2:y1, x0:x1] = 1; sh[y0:y1, x1 - 2:x1] = 1
    a[sh == .5] *= .93; a[sh == 0] *= .68; a[sh == 1] = np.minimum(255, a[sh == 1] * 1.12)
    if wear != "clean":
        chip = fbm(size, 7, seed + 3, 2) > .66; a[chip] = a[chip] * .5 + np.array((120, 96, 70)) * .5
        a *= (0.8 + .2 * fbm(size, 3, seed + 4, 2)[..., None])
        hand = (np.hypot(np.arange(size)[None, :] - 52, np.arange(size)[:, None] - 32) < 7); a[hand] *= .75   # grime round the handle
    return _img(a)

def tex_glass(state="clean", size=32, seed=66):
    """Window glass (RGBA, see-through): a pale tint and streaks; 'dirty' is greyer; 'cracked' adds a spider-web crack."""
    a = np.zeros((size, size, 4)); a[..., :3] = (170, 196, 206); a[..., 3] = 70
    streak = fbm(size, (2, 6), seed, 2); a[..., :3] *= (0.9 + .2 * streak[..., None]); a[..., 3] += streak * 40
    if state in ("dirty", "cracked"): a[..., :3] = a[..., :3] * .7 + np.array((110, 104, 90)) * .3; a[..., 3] += 50
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    if state == "cracked":
        d = ImageDraw.Draw(im); cx, cy = size * .6, size * .4; r = np.random.default_rng(seed)
        for k in range(9):
            ang = k * 2 * math.pi / 9 + r.uniform(-.2, .2); L = r.uniform(.4, .9) * size
            d.line([(cx, cy), (cx + math.cos(ang) * L, cy + math.sin(ang) * L)], fill=(236, 240, 240, 230), width=1)
        for rr in (4, 9): d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(230, 236, 236, 200))
    return im

def tex_planks(kind, wear="clean", size=64, seed=67):
    """Floorboards, running along x: 8 boards a metre, butt joints staggered."""
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.asarray(tex_furn_wood("light" if kind == "light" else "dark", (size, size), seed), float).copy()
    board = yy // 8; r = np.random.default_rng(seed); tone = r.uniform(.85, 1.12, size // 8 + 1); a *= tone[board][..., None]
    a[(yy % 8) == 7] *= .5
    joint = ((xx + board * 23) % 64) == 0; a[joint] *= .55
    if wear != "clean":
        scuff = fbm(size, (3, 8), seed + 2, 2); a *= (0.75 + .3 * scuff[..., None])
        stain = fbm(size, 3, seed + 3, 2) > .66; a[stain] *= np.array((.7, .62, .5))
    return _img(a)

def tex_lino(wear="clean", size=64, seed=68):
    yy, xx = np.mgrid[0:size, 0:size]
    chk = ((xx // 16) + (yy // 16)) % 2 == 0
    a = np.where(chk[..., None], np.array((214, 210, 196), float), np.array((44, 44, 48), float))
    a *= (0.94 + .1 * fbm(size, 6, seed, 2)[..., None])
    if wear != "clean":
        yel = fbm(size, 3, seed + 2, 2); a = a * (1 - .25 * yel[..., None]) + np.array((150, 120, 60)) * .25 * yel[..., None]
        torn = fbm(size, 5, seed + 3, 3) > .7; a[torn] = (120, 104, 84)
    return _img(a)

def tex_carpet(color, wear="clean", size=64, seed=69):
    a = np.zeros((size, size, 3)); a[:] = color
    a *= (0.82 + .3 * wrap_noise(size, 32, seed)[..., None])
    if wear != "clean":
        st = fbm(size, 3, seed + 2, 2) > .6; a[st] *= np.array((.62, .5, .42))
        worn = fbm(size, 4, seed + 3, 2) > .66; a[worn] = a[worn] * .6 + np.array((150, 140, 120)) * .4
    return _img(a)

def tex_ceiling(wear="clean", size=64, seed=70):
    a = np.zeros((size, size, 3)); a[:] = (218, 214, 204); a *= (0.92 + .1 * fbm(size, 8, seed, 2)[..., None])
    if wear != "clean":
        yy, xx = np.mgrid[0:size, 0:size]
        for cx, cy, rr in ((20, 26, 15), (46, 44, 11)):                                     # water stains: brown rings
            d = np.hypot(xx - cx, yy - cy) + fbm(size, 6, seed + 3, 2) * 6
            a[d < rr] *= np.array((.86, .78, .62)); a[np.abs(d - rr) < 1.5] *= np.array((.6, .48, .32))
        mold = fbm(size, 6, seed + 4, 2) > .7; a[mold] *= .55
    return _img(a)

# ------------------------------------------------------------------ furniture fabrics, bedding, porcelain, appliances, books, mirror
def tex_fabric(color, wear="clean", size=64, seed=90):
    """Upholstery: a woven texture; 'torn' adds stains and rips showing the yellowed stuffing."""
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.zeros((size, size, 3)); a[:] = color
    a *= (0.9 + .08 * (((xx + yy) % 2) == 0)[..., None] + .1 * fbm(size, 6, seed, 2)[..., None])
    if wear != "clean":
        st = fbm(size, 3, seed + 2, 2) > .6; a[st] *= np.array((.66, .58, .48))
        rip = (wrap_noise((size, size), (3, 9), seed + 3) > .8); a[rip] = (214, 198, 150)
        a[(wrap_noise((size, size), (3, 9), seed + 3) > .77) & ~rip] *= .5
    return _img(lit(fbm(size, 8, seed + 5, 2) * .2, a, .5))

def tex_quilt(color, size=64, seed=91):
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.zeros((size, size, 3)); a[:] = color
    patch = ((xx // 16) + (yy // 16)) % 2 == 0; a[patch] *= .82
    seam = (xx % 16 == 0) | (yy % 16 == 0); a[seam] = (226, 220, 200)
    a *= (0.9 + .15 * fbm(size, 5, seed, 2)[..., None])
    return _img(lit(fbm(size, 4, seed + 1, 2) * .4, a, .8))

def tex_mattress(wear="clean", size=64, seed=92):
    xx = np.arange(size)[None, :] * np.ones((size, 1))
    a = np.zeros((size, size, 3)); a[:] = (226, 222, 210); a[(xx % 8) < 3] = (132, 150, 176)
    if wear != "clean":
        st = fbm(size, 3, seed, 3); a = a * (1 - .4 * (st[..., None] > .55)) * np.where((st > .55)[..., None], np.array((1.0, .86, .6)), 1)
        yy, xx2 = np.mgrid[0:size, 0:size]
        for cx, cy, r in ((22, 30, 12), (44, 18, 8)):
            d = np.hypot(xx2 - cx, yy - cy) + fbm(size, 5, seed + 2, 2) * 5; a[np.abs(d - r) < 1.4] *= np.array((.6, .5, .38))
    return _img(a)

def tex_porcelain(wear="clean", size=32, seed=93):
    a = np.zeros((size, size, 3)); a[:] = (236, 236, 230); a *= (0.95 + .06 * fbm(size, 4, seed, 2)[..., None])
    if wear != "clean":
        g = fbm(size, 4, seed + 1, 3); a = a * (1 - .45 * g[..., None]) + np.array((120, 96, 50)) * .45 * g[..., None]
        yy = np.arange(size)[:, None] * np.ones((1, size)); drip = wrap_noise((size, size), (10, 2), seed + 2) > .7; a[drip] *= np.array((.78, .7, .5))
    return _img(a)

def tex_enamel(wear="clean", size=32, seed=94):
    a = np.zeros((size, size, 3)); a[:] = (226, 224, 214); a *= (0.95 + .06 * fbm(size, 4, seed, 2)[..., None])
    if wear != "clean":
        rust = np.asarray(tex_rust(size, seed + 1), float); m = fbm(size, 4, seed + 2, 3) > .58; a[m] = rust[m]
        a *= (0.8 + .2 * fbm(size, 3, seed + 3, 2)[..., None])
    return _img(a)

def tex_books(size=64, seed=95):
    """Rows of book spines (u across a shelf, v up a shelf's height)."""
    r = np.random.default_rng(seed); a = np.zeros((size, size, 3)); x = 0
    pal = [(120, 30, 28), (34, 60, 92), (40, 80, 52), (150, 120, 60), (70, 50, 40), (100, 90, 110), (180, 160, 130), (50, 50, 56)]
    while x < size:
        w = int(r.integers(3, 7)); c = np.array(pal[int(r.integers(0, len(pal)))], float) * r.uniform(.8, 1.1); top = int(r.integers(0, 14))
        a[top:, x:x + w] = c; a[top:, x] *= .6; a[top + 6:top + 8, x:x + w] = np.minimum(255, c * 1.5)
        a[size - 12:size - 10, x:x + w] = np.minimum(255, c * 1.4); x += w
    return _img(a)

def tex_mirror(state="clean", size=32, seed=96):
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.zeros((size, size, 3)); a[:] = (150, 162, 168); a += ((xx + yy) / (2 * size))[..., None] * 40
    a[(np.abs(xx - yy - 4) < 2)] += 50
    im = _img(a)
    if state != "clean":
        d = ImageDraw.Draw(im); cx, cy = size * .4, size * .55; rng = np.random.default_rng(seed)
        for k in range(8):
            ang = k * .8 + rng.uniform(-.2, .2); L = rng.uniform(.4, .9) * size
            d.line([(cx, cy), (cx + math.cos(ang) * L, cy + math.sin(ang) * L)], fill=(40, 40, 44), width=1)
        a2 = np.asarray(im, float); a2 *= (0.7 + .3 * fbm(size, 4, seed + 1, 2)[..., None]); im = _img(a2)
    return im

# ------------------------------------------------------------------ clutter: prints, clock, rugs, cardboard, labels, paper, decals
def tex_painting(kind, size=(64, 48), seed=110):
    """A framed print: 'landscape' (hills, a lake, trees under a dusky sky) or 'botanical' (a flower study on cream)."""
    w, h = size; im = Image.new("RGB", size); d = ImageDraw.Draw(im)
    if kind == "landscape":
        for y in range(h):
            t = y / h; d.line([(0, y), (w, y)], fill=(int(210 - 90 * t), int(160 - 40 * t), int(120 + 40 * t)) if t < .55 else (int(60 + 30 * t), int(84 + 20 * t), 52))
        d.polygon([(0, h * .55), (w * .3, h * .35), (w * .55, h * .5), (w * .8, h * .32), (w, h * .5), (w, h * .6), (0, h * .62)], fill=(70, 86, 92))
        d.ellipse([w * .35, h * .65, w * .85, h * .82], fill=(110, 140, 156))
        for k, x in enumerate((6, 12, 52, 58)): d.polygon([(x, h * .85), (x + 4, h * .5), (x + 8, h * .85)], fill=(36, 52, 34))
    else:
        d.rectangle([0, 0, w, h], fill=(226, 216, 190))
        d.line([(w / 2, h * .9), (w / 2 + 2, h * .35)], fill=(70, 100, 50), width=2)
        for a in range(0, 360, 45): d.ellipse([w / 2 + 8 * math.cos(math.radians(a)) - 5, h * .3 + 8 * math.sin(math.radians(a)) - 5, w / 2 + 8 * math.cos(math.radians(a)) + 5, h * .3 + 8 * math.sin(math.radians(a)) + 5], fill=(170, 60, 70))
        d.ellipse([w / 2 - 4, h * .3 - 4, w / 2 + 4, h * .3 + 4], fill=(220, 180, 60))
        for s in (-1, 1): d.ellipse([w / 2 + s * 8 - 5, h * .6, w / 2 + s * 8 + 5, h * .7], fill=(80, 120, 60))
    a = np.asarray(im, float) * (0.9 + .12 * fbm(size, 4, seed, 2)[..., None])
    return _img(a)

def tex_clock(state="ok", size=64, seed=111):
    im = Image.new("RGB", (size, size), (236, 230, 214)); d = ImageDraw.Draw(im); c = size / 2
    for k in range(12):
        a = math.radians(k * 30); d.line([(c + math.cos(a) * c * .78, c + math.sin(a) * c * .78), (c + math.cos(a) * c * .92, c + math.sin(a) * c * .92)], fill=(30, 30, 30), width=2 if k % 3 == 0 else 1)
    hh, mm = (math.radians(-90 + 10 * 30 + 10), math.radians(-90 + 10 * 6)) if state == "ok" else (math.radians(-90 + 3 * 30), math.radians(-90 + 17 * 6))
    d.line([(c, c), (c + math.cos(hh) * c * .45, c + math.sin(hh) * c * .45)], fill=(20, 20, 20), width=3); d.line([(c, c), (c + math.cos(mm) * c * .72, c + math.sin(mm) * c * .72)], fill=(20, 20, 20), width=2)
    if state != "ok":
        for k in range(7):
            a = k * .9 + .3; d.line([(c * .7, c * 1.2), (c * .7 + math.cos(a) * size * .5, c * 1.2 + math.sin(a) * size * .5)], fill=(90, 90, 90), width=1)
        a2 = np.asarray(im, float) * (0.75 + .25 * fbm(size, 4, seed, 2)[..., None]); return _img(a2)
    return im

def tex_rug(kind, wear="clean", size=64, seed=112):
    yy, xx = np.mgrid[0:size, 0:size] + .5
    if kind == "braided":
        r = np.hypot(xx - size / 2, yy - size / 2); band = (r // 3).astype(int)
        pal = np.array([(126, 76, 50), (168, 128, 80), (92, 60, 46), (140, 104, 70), (110, 88, 60)], float); a = pal[band % len(pal)]
        a *= (0.88 + .2 * (np.sin(np.arctan2(yy - size / 2, xx - size / 2) * 18 + band) * .5 + .5))[..., None]
    else:
        base, accent = ((140, 36, 36), (214, 176, 110)) if kind == "red" else ((48, 70, 110), (200, 190, 150))
        a = np.zeros((size, size, 3)); a[:] = base
        e = np.minimum(np.minimum(xx, size - xx), np.minimum(yy, size - yy))
        a[(e > 3) & (e < 6)] = accent; a[(e > 8) & (e < 9.5)] = accent
        dm = np.abs(xx - size / 2) + np.abs(yy - size / 2); a[(dm > 12) & (dm < 15)] = accent; a[dm < 6] = accent
        a *= (0.9 + .15 * wrap_noise(size, 32, seed)[..., None])
    if wear != "clean":
        st = fbm(size, 3, seed + 2, 2) > .58; a[st] *= np.array((.6, .52, .42))
        worn = fbm(size, 4, seed + 3, 2) > .66; a[worn] = a[worn] * .55 + np.array((130, 118, 100)) * .45
    return _img(a)

def tex_cardboard(size=32, seed=113, tape=True):
    a = np.zeros((size, size, 3)); a[:] = (182, 144, 98); a *= (0.88 + .15 * fbm(size, (2, 8), seed, 2)[..., None])
    if tape: a[:, size // 2 - 3:size // 2 + 3] = (204, 184, 140)
    return _img(a)

def tex_can_label(kind, size=(32, 16), seed=114):
    w, h = size; col = {"red": (176, 40, 36), "green": (60, 110, 60), "blue": (50, 80, 140)}[kind]
    a = np.zeros((h, w, 3)); a[:] = col; a[h // 2 - 2:h // 2 + 2] = (236, 226, 200); a[:2] = a[-2:] = (180, 180, 184)
    return _img(a * (0.9 + .1 * fbm(size, 4, seed, 2)[..., None]))

def tex_newspaper(size=64, seed=115, yellow=.15):
    """Newsprint: a masthead bar, a headline bar and columns of grey lines (no readable words), yellowed with age."""
    a = np.zeros((size, size, 3)); a[:] = (220, 214, 196); a *= (1 - yellow * fbm(size, 3, seed, 2)[..., None])
    a[3:7, 4:size - 4] = (40, 40, 40); a[10:14, 4:size * 2 // 3] = (70, 70, 70)
    r = np.random.default_rng(seed)
    for col in range(3):
        x0 = 4 + col * (size - 8) // 3
        for y in range(18, size - 4, 3):
            L = (size - 8) // 3 - 3 - int(r.integers(0, 4)); a[y, x0:x0 + L] = (120, 118, 112)
    a[30:44, 36:58] = (96, 96, 96)
    return _img(a)

def tex_paper_scatter(size=128, seed=116, n=14):
    """Loose sheets of paper on a transparent ground (RGBA): some lined, some printed, some crumpled grey."""
    rng = np.random.default_rng(seed); im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(n):
        cx, cy = rng.uniform(10, size - 10, 2); a = rng.uniform(0, math.pi); w, h = rng.uniform(14, 24), rng.uniform(18, 30)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(cx + ca * x - sa * y, cy + sa * x + ca * y) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        d.polygon([(px + 1.5, py + 1.5) for px, py in pts], fill=(20, 18, 14, 110))
        tone = int(rng.uniform(200, 240)); d.polygon(pts, fill=(tone, tone - 4, tone - 16, 255))
        for j in range(4):
            t = -.3 + j * .2; y = h * t
            p0 = (cx + ca * (-w * .38) - sa * y, cy + sa * (-w * .38) + ca * y); p1 = (cx + ca * (w * .38) - sa * y, cy + sa * (w * .38) + ca * y)
            d.line([p0, p1], fill=(150, 150, 160, 255), width=1)
    return im

def tex_blood(kind, size=128, seed=117):
    """Blood on a transparent ground (RGBA): 'pool', 'smear' (a drag), 'splatter'."""
    rng = np.random.default_rng(seed); yy, xx = np.mgrid[0:size, 0:size] + .5
    if kind == "pool":
        d = np.hypot((xx - size / 2) * 1.1, yy - size / 2) + (fbm(size, 4, seed, 3) - .5) * 40; m = d < size * .32
    elif kind == "smear":
        band = np.abs(yy - size / 2 - 10 * np.sin(xx / 20)) < (8 + 6 * fbm(size, 6, seed, 2)) * (1 - xx / size * .6); m = band & (xx > 8) & (xx < size - 6)
        streak = (wrap_noise((size, size), (2, 24), seed + 1) > .55); m &= ~(streak & (xx > size * .5))
    else:
        m = np.zeros((size, size), bool)
        for k in range(26):
            cx, cy = size / 2 + rng.normal(0, size * .18, 2); r = rng.uniform(1.2, 6) if k else 12
            m |= np.hypot(xx - cx, yy - cy) < r
    a = np.zeros((size, size, 4)); a[..., :3] = (96, 12, 10); a[..., :3] *= (0.6 + .5 * fbm(size, 5, seed + 2, 2)[..., None])
    a[..., 3] = m * 255
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

def tex_glass_shards(size=64, seed=118, n=26):
    rng = np.random.default_rng(seed); im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(n):
        cx, cy = size / 2 + rng.normal(0, size * .2, 2); r = rng.uniform(1.5, 5); a = rng.uniform(0, 6.28)
        pts = [(cx + math.cos(a + t) * r * rng.uniform(.5, 1.2), cy + math.sin(a + t) * r * rng.uniform(.5, 1.2)) for t in (0, 2.1, 4.0)]
        d.polygon(pts, fill=(200, 222, 228, 200)); d.line(pts[:2], fill=(250, 252, 252, 255), width=1)
    return im

# ------------------------------------------------------------------ street: adverts, notice board, crosswalk, sidewalk
AD_COPY = {"drink": ("ICE COLD", "SODA", (200, 40, 36), (250, 236, 200)), "motel": ("MOTEL", "VACANCY", (30, 60, 110), (240, 210, 80)),
           "diner": ("EAT", "OPEN 24 HRS", (40, 110, 80), (246, 240, 220))}
def tex_ad(kind, torn=False, size=(128, 64), seed=140):
    """A made-up roadside advert (placeholder copy, no real brands); torn=True: weathered, peeling and ripped in strips."""
    w, h = size; top, bottom, bg, fg = *AD_COPY[kind][:2], *AD_COPY[kind][2:]
    im = Image.new("RGB", size, bg); d = ImageDraw.Draw(im)
    d.rectangle([3, 3, w - 4, h - 4], outline=fg, width=2)
    if kind == "drink": d.ellipse([w * .7, h * .2, w * .9, h * .8], fill=(236, 236, 236)); d.rectangle([w * .74, h * .32, w * .86, h * .7], fill=(150, 30, 26))
    if kind == "motel": d.polygon([(w * .76, h * .75), (w * .82, h * .25), (w * .88, h * .75)], fill=fg)
    if kind == "diner": d.ellipse([w * .72, h * .25, w * .9, h * .7], fill=(236, 230, 210)); d.ellipse([w * .77, h * .37, w * .85, h * .58], fill=(170, 120, 60))
    d.text((w * .36, h * .36), top, font=_font(h // 4), fill=fg, anchor="mm"); d.text((w * .36, h * .68), bottom, font=_font(h // 6), fill=fg, anchor="mm")
    if not torn: return im
    a = np.asarray(im, float) * .8 + np.array((120, 112, 96)) * .2
    strips = wrap_noise((w, h), (12, 2), seed) > .62; a[strips] = (176, 166, 140)
    edge = (wrap_noise((w, h), (12, 2), seed) > .58) & ~strips; a[edge] *= .6
    stain = fbm((w, h), (4, 2), seed + 1, 2) > .6; a[stain] *= np.array((.75, .7, .6))
    return _img(a)

def tex_cork(torn=False, size=64, seed=141):
    a = np.zeros((size, size, 3)); a[:] = (176, 132, 86); a *= (0.85 + .3 * wrap_noise(size, 32, seed)[..., None])
    im = _img(a); d = ImageDraw.Draw(im); r = np.random.default_rng(seed)
    for k in range(7):
        x, y = r.integers(4, size - 20, 2); ww, hh = r.integers(10, 18), r.integers(12, 20)
        if torn and k % 2: hh = hh // 2
        tone = int(r.integers(200, 240)); d.rectangle([x, y, x + ww, y + hh], fill=(tone, tone, tone - 14))
        for j in range(3): d.line([(x + 2, y + 4 + j * 4), (x + ww - 2, y + 4 + j * 4)], fill=(120, 120, 130))
        d.ellipse([x + ww / 2 - 1.5, y - 1, x + ww / 2 + 1.5, y + 2], fill=(190, 40, 40))
    return im

def tex_crosswalk(faded=False, size=128, seed=142):
    """Zebra stripes running across the road (RGBA): u along the road, v across it."""
    a = np.zeros((size, size, 4)); yy, xx = np.mgrid[0:size, 0:size]
    stripe = ((xx // 8) % 2 == 0) & (yy > 2) & (yy < size - 3)
    a[..., :3] = (232, 230, 220); a[..., 3] = stripe * 255
    if faded:
        f = fbm(size, 6, seed, 3) > .42; a[..., 3] *= f; a[..., :3] *= .82
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

def tex_sidewalk(state="intact", size=64, seed=143):
    """Concrete pavement slabs, 1 m square, joints and a brushed finish; 'cracked' adds cracks and weeds in the joints."""
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.zeros((size, size, 3)); a[:] = (164, 160, 152); a *= (0.92 + .1 * fbm(size, (2, 16), seed, 2)[..., None])
    joint = (xx % 64 < 1) | (yy % 64 < 1) | (xx % 32 == 0) & False; a[joint] = (90, 88, 84)
    if state != "intact":
        d1, d2, idx = cells(size, 5, seed + 1); cr = np.abs(d2 - d1) < .9; a[cr] *= .45
        st = fbm(size, 3, seed + 2, 2) > .6; a[st] *= .8
        weed = (joint | cr) & (wrap_noise(size, 16, seed + 3) > .55); a[weed] = (70, 100, 44)
    return _img(lit(fbm(size, 8, seed + 4, 2) * .2, a, .5))

# ------------------------------------------------------------------ mock buildings: facades (one texture = 2 bays x 2 floors, 64 px per bay and floor)
def _tile2(im):
    im = im.convert("RGB").resize((64, 64)); t = Image.new("RGB", (128, 128))
    for x in (0, 64):
        for y in (0, 64): t.paste(im, (x, y))
    return np.asarray(t, float).copy()

def tex_corrugated(color, rust=0.0, size=64, seed=170):
    xx = np.mgrid[0:size, 0:size][1]
    a = np.zeros((size, size, 3)); a[:] = color
    a *= (0.78 + .3 * (0.5 + 0.5 * np.sin(xx / size * math.pi * 16)))[..., None]
    a *= (0.9 + .12 * fbm(size, (8, 2), seed, 2)[..., None])
    if rust:
        r = fbm(size, 5, seed + 1, 3) > 1 - rust * .8
        a[r] = a[r] * .3 + np.array((120, 60, 30)) * .7
        streak = (fbm(size, (16, 2), seed + 2, 2) > .62); a[streak] *= .75
    return _img(a)

def tex_shingles(color, wear="clean", size=64, seed=171):
    yy, xx = np.mgrid[0:size, 0:size]
    row = yy // 8; off = (row % 2) * 6
    a = np.zeros((size, size, 3)); a[:] = color
    r = np.random.default_rng(seed); tone = r.uniform(.8, 1.15, (size // 8 + 1, size // 12 + 2))
    a *= tone[row, (xx + off) // 12][..., None]
    a[(yy % 8) == 7] *= .5; a[((xx + off) % 12) == 0] *= .7
    a *= (0.9 + .15 * fbm(size, 8, seed + 1, 2)[..., None])
    if wear != "clean":
        miss = (wrap_noise(size, (6, 8), seed + 3) > .78); a[miss] = (60, 48, 36)
        moss = fbm(size, 4, seed + 4, 2) > .6; a[moss] = a[moss] * .5 + np.array((70, 90, 40)) * .5
    return _img(a)

def tex_tar_roof(size=64, seed=172):
    a = np.zeros((size, size, 3)); a[:] = (70, 70, 72)
    a *= (0.75 + .4 * fbm(size, 16, seed, 2)[..., None])
    stain = fbm(size, 3, seed + 1, 3) > .6; a[stain] *= .7
    return _img(a)

def tex_stone_wall(color=(140, 132, 118), size=64, seed=173):
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.random.default_rng(seed)
    a = np.zeros((size, size, 3)); a[:] = color
    row = yy // 11; off = (row % 3) * 7
    tone = r.uniform(.7, 1.2, (size // 11 + 2, size // 14 + 3))
    a *= tone[row, (xx + off) // 14][..., None]
    a[(yy % 11) == 0] *= .45; a[((xx + off) % 14) == 0] *= .5
    a *= (0.85 + .2 * fbm(size, 8, seed + 1, 2)[..., None])
    return _img(a)

def _wall_base(kind, color, wear, seed):
    if kind == "brick":
        a = _tile2(tex_brick("clean" if wear == "clean" else "peeling", seed=seed))
        g = a.mean(2, keepdims=True) / 88.0                                      # brick pattern as light/dark, recoloured
        a = np.clip(g, .4, 1.6) * np.array(color, float)
    elif kind == "siding": a = _tile2(tex_siding(color, wear, seed=seed))
    elif kind == "stucco": a = _tile2(tex_wall_paint(color, "clean", seed=seed))
    elif kind == "concrete":
        a = np.zeros((128, 128, 3)); a[:] = color
        a *= (0.88 + .16 * fbm(128, 8, seed, 3)[..., None])
        a[np.arange(128) % 64 == 63] *= .6; a[:, np.arange(128) % 64 == 0] *= .75
    elif kind == "stone": a = _tile2(tex_stone_wall(color, seed=seed))
    elif kind == "planks":
        a = _tile2(tex_wood(seed=seed)) * np.array(color) / 120.0
    elif kind == "metal": a = _tile2(tex_corrugated(color, .3 if wear != "clean" else 0, seed=seed))
    elif kind == "glass": a = np.zeros((128, 128, 3)); a[:] = color
    return a

def _glass_pane(a, x0, y0, x1, y1, rng, lit_p, state, tint=(56, 70, 88)):
    h = y1 - y0
    if state == "boarded":
        a[y0:y1, x0:x1] = (112, 90, 62)
        for yy in range(y0, y1, 5): a[yy, x0:x1] *= .6
        return
    if state == "broken" and rng.random() < .6:
        a[y0:y1, x0:x1] = (14, 14, 16)
        for k in range(3):
            xx = int(rng.integers(x0, x1)); a[y0:y0 + int(rng.integers(1, max(2, h // 2))), xx:xx + 1] = (120, 130, 136)
        return
    if rng.random() < lit_p:
        a[y0:y1, x0:x1] = (214, 180, 96); a[y0:y0 + 2, x0:x1] = (240, 214, 140)
        return
    g = np.linspace(1.25, .7, h)[:, None, None]
    a[y0:y1, x0:x1] = np.array(tint) * g
    a[y0:y0 + max(1, h // 6), x0:x1] = np.array(tint) * 1.6                   # sky reflection at the top

def tex_facade(wall, color, win="punched", wear="clean", lit_p=0.12, frame=(214, 208, 196), seed=180, tint=(56, 70, 88)):
    """A tileable facade: 2 bays x 2 floors (each bay and floor 64 px). win: punched, tall, pair, ribbon, curtain, shutters, none.
    wear: clean, worn, broken (some panes smashed), boarded."""
    rng = np.random.default_rng(seed)
    a = _wall_base(wall, color, "clean" if wear == "clean" else "worn", seed)
    state = {"clean": "ok", "worn": "ok", "broken": "broken", "boarded": "boarded"}[wear]
    for by in (0, 64):
        for bx in (0, 64):
            st = state if (state == "ok" or rng.random() < .7) else "ok"
            if win == "curtain":
                for k in range(2):
                    _glass_pane(a, bx + 2 + k * 31, by + 2, bx + 31 + k * 31, by + 58, rng, lit_p, st, tint)
                a[by + 58:by + 64, bx:bx + 64] = np.array(frame) * .6                # spandrel
                a[by:by + 64, bx:bx + 2] = frame; a[by:by + 64, bx + 32:bx + 33] = frame
            elif win == "ribbon":
                _glass_pane(a, bx, by + 18, bx + 64, by + 44, rng, lit_p, st, tint)
                for x in range(bx, bx + 64, 16): a[by + 18:by + 44, x:x + 1] = frame
            elif win in ("punched", "tall", "shutters"):
                w, y0, y1 = (22, 14, 48) if win != "tall" else (18, 8, 54)
                x0 = bx + 32 - w // 2
                a[y0 + by - 2:y1 + by + 3, x0 - 2:x0 + w + 2] = frame
                _glass_pane(a, x0, by + y0, x0 + w, by + y1, rng, lit_p, st, tint)
                a[by + (y0 + y1) // 2, x0:x0 + w] = frame; a[by + y0:by + y1, x0 + w // 2] = frame
                a[by + y1 + 3:by + y1 + 5, x0 - 3:x0 + w + 3] = np.array(frame) * .8     # sill
                if win == "shutters":
                    sc = np.array(frame) * .45 if wall != "siding" else np.array((40, 52, 44))
                    a[by + y0 - 2:by + y1 + 3, x0 - 10:x0 - 3] = sc; a[by + y0 - 2:by + y1 + 3, x0 + w + 3:x0 + w + 10] = sc
                    for yy in range(by + y0, by + y1, 4):
                        a[yy, x0 - 10:x0 - 3] *= .7; a[yy, x0 + w + 3:x0 + w + 10] *= .7
            elif win == "pair":
                for k in (-1, 1):
                    x0 = bx + 32 + k * 14 - 7
                    a[by + 12:by + 50, x0 - 2:x0 + 16] = frame
                    _glass_pane(a, x0, by + 14, x0 + 14, by + 48, rng, lit_p, st, tint)
    if wear != "clean":
        streak = fbm(128, (16, 2), seed + 9, 2) > .6; a[streak] *= .8
        dirt = np.clip((np.arange(128)[:, None] % 64) / 64.0, 0, 1)
        a *= (1 - .12 * dirt)[..., None]
    return _img(a)

def tex_shopfront(color, sign=(150, 40, 34), wear="clean", seed=190, lit_p=.3, frame=(40, 38, 36)):
    """Ground-floor shopfront, 2 bays x 1 floor (128 x 64): sign band, display windows, a door."""
    rng = np.random.default_rng(seed)
    a = np.zeros((64, 128, 3)); a[:] = color
    a *= (0.9 + .1 * fbm(64, 8, seed, 2)[..., None]).repeat(2, 1)
    a[2:14] = sign; a[2:3] *= 1.3; a[13:14] *= .6
    for k in range(4):                                                     # blank lettering blocks, no words
        x = 12 + k * 28; a[6:10, x:x + int(rng.integers(10, 20))] = np.array(sign) * .4 + 140
    state = {"clean": "ok", "worn": "ok", "broken": "broken", "boarded": "boarded"}[wear]
    a[16:62, 2:126] = frame
    for x0, x1 in ((4, 46), (64, 124)):
        _glass_pane(a, x0, 18, x1, 60, rng, lit_p, state if rng.random() < .8 else "ok", (48, 58, 66))
    a[18:62, 48:62] = (70, 48, 34) if state != "boarded" else (112, 90, 62)      # door
    a[22:40, 50:60] = (40, 50, 60) if state == "ok" else (16, 16, 18)
    a[61:64] = (90, 88, 84)
    if wear != "clean":
        streak = fbm(128, (16, 2), seed + 9, 2)[:64] > .62; a[streak] *= .75
    return _img(a)

def tex_garage_door(color, size=64, seed=191, rust=False):
    yy, xx = np.mgrid[0:size, 0:size]
    a = np.zeros((size, size, 3)); a[:] = color
    a[(yy % 16) == 0] *= .55; a[(yy % 16) == 1] *= 1.15
    if rust:
        r = fbm(size, 5, seed, 3) > .6; a[r] = a[r] * .3 + np.array((120, 64, 34)) * .7
    return _img(a)

def tex_scaffold_net(size=64, seed=192):
    """Green debris netting for scaffolds (RGBA, partly see-through)."""
    a = np.zeros((size, size, 4)); a[..., :3] = (40, 96, 60); a[..., 3] = 170
    yy, xx = np.mgrid[0:size, 0:size]
    a[((xx + yy) % 4 == 0) | ((xx - yy) % 4 == 0), 3] = 230
    a[..., :3] *= (0.8 + .3 * fbm(size, 4, seed, 2)[..., None])
    tear = fbm(size, 5, seed + 1, 2) > .7; a[tear, 3] = 0
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

def tex_hoarding(color=(60, 84, 120), size=64, seed=193):
    """Painted plywood site hoarding with a blank notice panel."""
    a = np.zeros((size, size, 3)); a[:] = color
    a *= (0.85 + .2 * fbm(size, (4, 8), seed, 2)[..., None])
    a[:, ::32] *= .5
    a[20:44, 8:24] = (224, 220, 206); a[24:26, 10:22] = (60, 60, 60); a[30:31, 10:20] = (90, 90, 90); a[34:35, 10:21] = (90, 90, 90)
    graffiti = fbm(size, 6, seed + 2, 2) > .7; a[graffiti] = (190, 60, 150)
    return _img(a)

def tex_vehicle_paint(color, dirt=.3, rust=0.0, size=64, seed=194, stripe=None):
    a = np.asarray(tex_paint(color, rust, size, seed, 6), float).copy()
    yy = np.mgrid[0:size, 0:size][0]
    a *= (1 - dirt * np.clip((yy / size - .55) * 2.2, 0, 1))[..., None]
    if stripe is not None:
        a[(yy > size * .42) & (yy < size * .5)] = stripe
    return _img(a)
