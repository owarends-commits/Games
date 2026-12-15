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
