"""The ACROSS high-detail sculpt, built from blended anatomical forms (signed distance fields).

Every form (skull, eye sockets, ribs, clavicles, muscle strands, finger bones...) is a primitive that belongs to a
bone of the rig. They are blended with smooth unions and carved with smooth subtractions, sampled on a 2 mm grid,
and turned into a mesh with marching cubes. Veins and leathery skin are then displaced into the surface.

Coordinates match build_across.py: metres, +Z up, the creature faces -Y, +X is its left.
Run on its own to write across_sculpt.npz (mesh + per-vertex colour + bone ownership), or import it.
"""
import math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# face type: 'wendigo' (the default model, across.glb) or 'grin' (across_grin.glb). Set ACROSS_FACE to build another.
FACE = os.environ.get('ACROSS_FACE', 'wendigo')
SUF = '' if FACE == 'wendigo' else '_' + FACE
GRIN_DARK = []      # the grin face's cavities (mouth, nose holes): their surfaces are painted dark
GRIN_EYES = []      # the grin face's eye centres: the dilated pupils are painted onto the eyeballs
VOX = 0.002
rng = np.random.default_rng(11)

# ----------------------------------------------------------------------------------------------------------------
# primitives
# ----------------------------------------------------------------------------------------------------------------
PRIMS = []      # dicts: kind, params, op ('add'|'sub'), k (blend radius), bone, tag, bound (centre, radius)

def V(*a):
    return np.array(a, dtype=np.float64)

# v0.3: arms about 7% shorter. Upper arm and forearm shrink toward the shoulder; the hand moves up unchanged.
SHOULDER_Z, ARM_K, WRIST_Z = 2.10, 0.93, 0.98
ARM_DZ = (SHOULDER_Z - WRIST_Z) * (1 - ARM_K)

def arm_xf(p, bone):
    """moves a point that belongs to an arm bone to its place on the shortened arm"""
    p = np.array(p, dtype=np.float64)
    if bone.startswith(('upperarm', 'forearm')):
        p[2] = SHOULDER_Z - (SHOULDER_Z - p[2]) * ARM_K
    elif bone.startswith(('hand', 'finger', 'thumb')):
        p[2] = p[2] + ARM_DZ
    return p

def cone(a, b, ra, rb=None, bone='hips', k=0.010, op='add', tag='skin'):
    rb = ra if rb is None else rb
    a, b = arm_xf(a, bone), arm_xf(b, bone)
    c = (a + b) / 2
    PRIMS.append(dict(kind='cone', a=a, b=b, ra=ra, rb=rb, op=op, k=k, bone=bone, tag=tag,
                      bc=c, br=np.linalg.norm(b - a) / 2 + max(ra, rb)))

def tube(pts, radii, bone, k=0.008, op='add', tag='skin'):
    """one smooth tube along a polyline: its segments join with a hard union inside the prim, so only the
    tube as a whole blends into the body (a chain of separate cones beads at every joint)"""
    P = np.array([arm_xf(q, bone) for q in pts]); r = np.array(radii, float)
    lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2
    PRIMS.append(dict(kind='tube', pts=P, rads=r, op=op, k=k, bone=bone, tag=tag, c=c,
                      bc=c, br=np.linalg.norm(hi - lo) / 2 + r.max()))

def chain(pts, radii, bone, k=0.008, op='add', tag='skin'):
    bones = bone if isinstance(bone, (list, tuple)) else [bone] * (len(pts) - 1)
    for i in range(len(pts) - 1):
        cone(pts[i], pts[i + 1], radii[i], radii[i + 1], bones[i], k, op, tag)

def ell(c, r, bone='hips', k=0.010, op='add', tag='skin', rot=None):
    c = arm_xf(c, bone); r = V(*r)
    if bone.startswith(('upperarm', 'forearm')): r[2] *= ARM_K
    R = np.eye(3) if rot is None else rot
    PRIMS.append(dict(kind='ell', c=c, r=r, R=R, op=op, k=k, bone=bone, tag=tag, bc=c, br=float(r.max())))

def box(c, half, rr, bone='hips', k=0.010, op='add', tag='skin', rot=None):
    """rounded box: half extents, corner radius rr"""
    c = arm_xf(c, bone); h = V(*half)
    R = np.eye(3) if rot is None else rot
    PRIMS.append(dict(kind='box', c=c, h=h, rr=rr, R=R, op=op, k=k, bone=bone, tag=tag, bc=c, br=float(np.linalg.norm(h))))

# the v0.3 torso: a wide, shallow, squared cage (centre, half width, half depth, half height; superellipse power)
TC = (0.0, -0.016, 1.900)
RIB_JAG = np.random.default_rng(12).uniform(-0.0015, 0.0025, size=(11, 2))   # some ribs stand further out than others
RIB_SLANT = np.random.default_rng(11).uniform(-0.045, 0.030, size=(11, 2)) + np.array([0.0, -0.012])   # metres of tilt at the front end
TX, TY, TZ, TN = 0.160, 0.122, 0.235, 2.0     # v0.7: a deep, round barrel of a ribcage

def torso_w(z):
    zz = min(0.999, abs((z - TC[2]) / TZ))
    return (1 - zz ** 4) ** 0.25

def back_round(z):
    """how far the upper back bulges out at height z: the cage curves round through the back in profile
    (the front stays where it is). Peaks a little above the middle of the cage."""
    t = (z - 1.68) / (2.18 - 1.68)
    return 0.012 * max(0.0, math.sin(math.pi * t)) ** 1.2 if 0 < t < 1 else 0.0

def cage_cy(z):                      # centre (y) of the cage's section at height z
    return TC[1] + back_round(z)

def cage_ry(z):                      # half depth of the cage's section at height z
    return TY * torso_w(z) + back_round(z)

def torso_xy(phi, z, pad=0.0):
    """point on the cage's section at height z; phi = pi at the spine, 0 at the sternum"""
    w = torso_w(z)
    sn, cs = math.sin(phi), math.cos(phi)
    x = (TX * w + pad) * math.copysign(abs(sn) ** (2 / TN), sn)
    y = cage_cy(z) - (cage_ry(z) + pad) * math.copysign(abs(cs) ** (2 / TN), cs)
    return abs(x), y

def torso_back(x, z):
    """y of the back of the cage at (x, z)"""
    w = torso_w(z)
    ax = min(0.999, abs(x) / (TX * w + 1e-6))
    return cage_cy(z) + cage_ry(z) * (1 - ax ** TN) ** (1 / TN)

def torso_front(x, z):
    w = torso_w(z)
    ax = min(0.999, abs(x) / (TX * w + 1e-6))
    return cage_cy(z) - cage_ry(z) * (1 - ax ** TN) ** (1 / TN)

def rot_z(deg):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def rot_x(deg):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])

def rot_y(deg):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

def sd_cone(p, a, b, r1, r2):
    """round cone (capsule with two radii)"""
    ba = b - a
    l2 = float(ba @ ba)
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    x = pa * l2 - np.outer(y, ba)
    x2 = np.einsum('ij,ij->i', x, x)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    d_mid = (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1
    d_b = np.sqrt(x2 + z2) * il2 - r2
    d_a = np.sqrt(x2 + y2) * il2 - r1
    d = np.where(np.sign(z) * a2 * z2 > k, d_b, np.where(np.sign(y) * a2 * y2 < k, d_a, d_mid))
    return d

def sd_ell(p, c, r, R):
    q = (p - c) @ R
    k0 = np.linalg.norm(q / r, axis=1)
    k1 = np.linalg.norm(q / (r * r), axis=1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)

def sd_prim(P, pr):
    if pr['kind'] == 'cone':
        return sd_cone(P, pr['a'], pr['b'], pr['ra'], pr['rb'])
    if pr['kind'] == 'tube':
        P_, r_ = pr['pts'], pr['rads']
        return np.min([sd_cone(P, P_[i], P_[i + 1], r_[i], r_[i + 1]) for i in range(len(P_) - 1)], axis=0)
    if pr['kind'] == 'box':
        q = np.abs((P - pr['c']) @ pr['R']) - pr['h'] + pr['rr']
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - pr['rr']
    return sd_ell(P, pr['c'], pr['r'], pr['R'])

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)

def ssub(base, cut, k):
    h = np.clip(0.5 - 0.5 * (base + cut) / k, 0, 1)
    return base + (-cut - base) * h + k * h * (1 - h)

# ----------------------------------------------------------------------------------------------------------------
# anatomy
# ----------------------------------------------------------------------------------------------------------------
def _grin_head(H):
    """the 'grin' face type: a flat, rounded, mask-like face. A wide grin full of teeth that never goes away,
    a jutting chin, almond eyes slanted up toward the middle with a blank, dilated stare, no nose (two upright
    oval holes), and skin in folds as if stretched and dragged upward."""
    GRIN_DARK.clear(); GRIN_EYES.clear()
    centre = np.array(H(0, -0.010, 0.000))
    K = 0.012
    def skin_fold(pts, rise=0.0018, width=0.0065):
        """a soft swell of bunched skin, not a tube: a wide, low ridge set into the face, its ends tapering and
        sinking away so it blends into the face on all sides. pts lie on the skin surface."""
        pts = [np.array(q) for q in pts]
        dense = []
        for a, b in zip(pts[:-1], pts[1:]):                   # a smoother path: more, shorter segments
            for t in np.linspace(0, 1, 4)[:-1]:
                dense.append(a + (b - a) * t)
        dense.append(pts[-1])
        n = len(dense); out, radii = [], []
        for i, q in enumerate(dense):
            prof = math.sin(math.pi * (i + 0.5) / n) ** 0.8    # 0 at the ends, 1 in the middle
            r = width * (0.55 + 0.45 * prof)
            h = 1.4 * rise * prof - 0.0008 * (1 - prof) - 0.10 * K   # the ends sink; minus part of the swell the blend adds
            inward = (centre - q) / (np.linalg.norm(centre - q) + 1e-9)
            out.append(tuple(q + inward * (r - h))); radii.append(r)
        chain(out, radii, 'head', K, tag='fold')
    ell(H(0, 0.010, 0.045), (0.074, 0.096, 0.100), 'head', 0.02)                         # cranium, round
    ell(H(0, -0.040, -0.012), (0.062, 0.062, 0.088), 'head', 0.050)                      # broad face
    ell(H(0, -0.072, -0.010), (0.058, 0.030, 0.080), 'head', 0.030)                      # flat front, like a mask
    ell(H(0, -0.080, -0.088), (0.044, 0.032, 0.036), 'jaw', 0.030)                       # lower face, pushed forward
    box(H(0, -0.099, -0.113), (0.019, 0.011, 0.013), 0.007, 'jaw', 0.014)              # jutting chin: a firm, squarish pad
    for s in (-1, 1):                                                                    # the grin pushes the cheeks up
        ell(H(s * 0.045, -0.090, -0.014), (0.016, 0.013, 0.016), 'head', 0.012)
    # folds of stretched skin first, so the eye sockets and nose holes below cut cleanly through them
    for s in (-1, 1):
        # under each eye: one fold, swept up and out toward the temple as if the skin is dragged upward
        skin_fold([H(s * 0.012, -0.101, 0.002), H(s * 0.030, -0.102, 0.000), H(s * 0.048, -0.095, 0.010),
                   H(s * 0.058, -0.086, 0.024)], 0.0016, 0.0068)
        # above each eye, curving down toward the nose
        skin_fold([H(s * 0.054, -0.086, 0.040), H(s * 0.036, -0.094, 0.050), H(s * 0.018, -0.097, 0.044),
                   H(s * 0.010, -0.099, 0.024), H(s * 0.009, -0.101, 0.004)], 0.0020, 0.0075)
    for i, z in enumerate((0.054, 0.068)):                                               # the forehead, bunched and pulled up
        w = 0.040 - 0.006 * i                                                            # (gently: no mound where they meet)
        skin_fold([H(-w, -0.078, z - 0.010), H(-w * 0.45, -0.087, z - 0.002), H(0, -0.089, z + 0.002),
                   H(w * 0.45, -0.087, z - 0.002), H(w, -0.078, z - 0.010)], 0.0011, 0.0058)
    for s in (-1, 1):
        ell(H(s * 0.064, 0.000, -0.010), (0.008, 0.015, 0.022), 'head', 0.008)          # small ears
        ell(H(s * 0.071, -0.002, -0.010), (0.004, 0.010, 0.015), 'head', 0.005, 'sub')
        # almond eyes, slanted so the inner corners are pulled up toward the middle
        rot = rot_y(30 * s)
        ell(H(s * 0.032, -0.099, 0.022), (0.022, 0.014, 0.0080), 'head', 0.004, 'sub', rot=rot)
        ell(H(s * 0.032, -0.0895, 0.022), (0.0135, 0.0135, 0.0135), 'head', 0.002, tag='eye')    # nearly flush: the almond lid opening shapes it
        GRIN_EYES.append(np.array(H(s * 0.032, -0.0895, 0.022)))                       # pupils are painted on (body_detail)
        # no nose: two upright oval openings
        cav = ell(H(s * 0.011, -0.103, -0.020), (0.0045, 0.012, 0.0105), 'head', 0.003, 'sub', rot=rot_y(-16 * s))   # bottom leans outward
        GRIN_DARK.append(PRIMS[-1])
    # the grin: very wide, wrapping around toward the cheeks and curving up the face, lips drawn back off the teeth
    W = 0.054
    def curve(x, dz=0.0, dy=0.0):
        t = x / W
        return H(x, -0.107 + 0.0255 * t * t + dy, -0.060 + 0.012 * t * t + 0.014 * t ** 4 + dz)   # follows the face, corners swept up
    def tangent(x):
        e = 1e-4
        d = np.array(curve(x + e)) - np.array(curve(x - e))
        return d / np.linalg.norm(d)
    for x in np.linspace(-0.038, 0.038, 13):        # the opening tapers shut just past the outer teeth
        t = x / W
        ell(curve(x, dy=0.012), (0.0070, 0.022, 0.011 * (1 - 0.75 * t * t)), 'head', 0.004, 'sub', tag='mouthcav')
        GRIN_DARK.append(PRIMS[-1])
    xs = np.linspace(-W, W, 15)
    chain([curve(x, dz=0.0115 * (1 - 0.45 * (x / W) ** 2) + 0.002, dy=-0.001) for x in xs],
          [0.0022] * len(xs), 'head', 0.008, tag='lip')                                  # upper lip, a subtle edge
    chain([curve(x, dz=-0.0115 * (1 - 0.45 * (x / W) ** 2) - 0.002, dy=-0.001) for x in xs],
          [0.0024] * len(xs), 'jaw', 0.008, tag='lip')                                   # lower lip, a subtle edge
    # teeth: rectangular, even, with normal small gaps, following the grin's curve around and up the face
    for bone, zc, hh in (('head', 0.0043, 0.0041), ('jaw', -0.0040, 0.0037)):
        n = 12
        hw = np.array([0.0035 * (1 - 0.25 * ((k - (n - 1) / 2) / ((n - 1) / 2)) ** 2) for k in range(n)])   # half widths
        gap = 0.0007
        xs_t = np.cumsum(2 * hw + gap) - hw - gap
        xs_t = xs_t - xs_t.mean()
        gx = np.linspace(xs_t[0], xs_t[-1], 24)       # gums just behind the row: the gaps read as shallow shadow
        chain([curve(x, dz=zc * (1 - 0.15 * (x / W) ** 2), dy=0.0078) for x in gx], [0.0042] * len(gx),
              bone, 0.0005, tag='gum')
        for x, w in zip(xs_t, hw):
            t = x / W
            ax = tangent(x)                                   # the tooth's width runs along the curve
            up = np.array([0.0, 0.0, 1.0]); up = up - ax * (up @ ax); up /= np.linalg.norm(up)
            rot = np.stack([ax, np.cross(up, ax), up], axis=1)
            box(curve(x, dz=zc * (1 - 0.15 * t * t), dy=0.0030), (w, 0.0022, hh * (1 - 0.15 * t * t)), 0.0007,
                bone, 0.0005, tag='tooth', rot=rot)

def build_body():
    PRIMS.clear()
    # ------------------------------------------------ torso (v0.3): a wide, shallow, boxy cage, set low and close
    # to the pelvis so the figure reads compact. Squared from the front, thin from the side.
    for z in np.linspace(TC[2] - TZ + 0.030, TC[2] + TZ - 0.020, 16):                  # the cage: deep and round, full,
        w = torso_w(z)                                                                   # filled right out to the ribs
        ell((0, cage_cy(z), z), (TX * w - 0.003, cage_ry(z) - 0.003, 0.034), 'chest' if z > 1.98 else 'spine_mid', 0.022)
    ell((0, cage_cy(2.06) - 0.002, 2.060), (TX + 0.004, TY - 0.008 + back_round(2.06), 0.078), 'chest', 0.03)   # upper chest
    cone((0, 0.026, 1.50), (0, 0.022, 1.70), 0.056, 0.060, 'spine', 0.05)              # the column the belly hangs on
    ell((0, -0.012, 1.605), (0.124, 0.088, 0.110), 'spine', 0.05)                     # lower torso: full and round, still packed with organs
    box((0, 0.000, 1.445), (0.128, 0.068, 0.075), 0.045, 'hips', 0.05)                 # squared pelvis, wide
    ell((0, -0.030, 1.345), (0.058, 0.055, 0.050), 'hips', 0.025)                       # smooth, featureless groin
    for s in (-1, 1):
        box((s * 0.098, -0.006, 1.560), (0.030, 0.046, 0.090), 0.025, 'spine', 0.035, tag='muscle', rot=rot_y(s * 6))   # flank flesh, squared
    for s in (-1, 1):
        ell((s * 0.052, 0.050, 1.385), (0.050, 0.036, 0.062), 'hips', 0.025)            # wasted buttocks
        hz = 0.012 if s > 0 else 0.0                                                    # the left crest sits higher: uneven hips
        chain([(s * 0.100, -0.064, 1.478 + hz), (s * 0.136, -0.024, 1.512 + hz), (s * 0.126, 0.026, 1.520 + hz), (s * 0.060, 0.054, 1.502 + hz)],
              [0.008, 0.010, 0.010, 0.008], 'hips', 0.022, tag='bone')                  # iliac crest, wide hip bones
        ell((s * 0.112, -0.062, 1.462 + hz), (0.016, 0.014, 0.016), 'hips', 0.016, tag='bone')   # hip point
        ell((s * 0.132, 0.000, 1.420), (0.034, 0.050, 0.060), 'hips', 0.035)            # flesh over the hip
    # ribcage (v0.5, anatomical): twelve-rib layout on the boxy section. Each rib runs from the spine around the
    # side, sloping down to the front; costal cartilage then turns up and in. Ribs 1-7 (i 0-6) reach the sternum,
    # 8-9 join the cartilage above and so form the costal arch, the last two float. Thin skin: the ribs show as
    # low ridges, the spaces between them sink in.
    ends, carts = [], {}
    BASE = list(PRIMS)                                                 # the body's mass before any surface anatomy
    def surf_at(phi, z, inset):
        """point on the body's surface at height z, direction phi around the torso (pi = spine, 0 = front)"""
        d = np.array([math.sin(phi), -math.cos(phi)])
        t = np.linspace(0.30, 0.0, 301)
        P = np.stack([d[0] * t, TC[1] + d[1] * t, np.full_like(t, z)], 1)
        hit = float(t[np.argmax(sdf(P, BASE) < 0)])
        return abs(d[0] * (hit - inset)), TC[1] + d[1] * (hit - inset)
    for i in range(11):
        zs = TC[2] + TZ - 0.035 - i * 0.040
        drop = 0.050 + 0.004 * i
        floating = i >= 9
        phi_e = (1.35 + 0.25 * (i - 9)) if floating else (0.62 + 0.05 * max(0, i - 4))
        bone = 'chest' if zs > 1.98 else ('spine_mid' if zs > 1.76 else 'spine')
        for s in (-1, 1):
            slant = 0.9 * RIB_SLANT[i, 0 if s > 0 else 1]              # each rib tilts its own way: jagged
            jag = RIB_JAG[i, 0 if s > 0 else 1]
            pts, rads = [], []
            for j in range(19):
                f = j / 18
                phi = math.pi - (math.pi - phi_e) * f                     # pi = spine, 0 = sternum
                z = zs - drop * math.sin(f * math.pi / 2) + slant * f
                x, y = torso_xy(phi, z, -0.0045 + jag * math.sin(f * math.pi))   # mostly buried: skin pulled tight over them
                pts.append((s * x, y, z))
                rads.append((0.0095 - 0.0016 * f) * (0.8 if floating else 1.0))
            tube(pts, rads, bone, 0.012, tag='bone')                # a wide blend: the skin spans the gaps like a sheet
            ends.append((i, s, pts[-1]))
    yf = torso_xy(0.0, 2.0, 0.010)[1]
    def front_y(x, z):
        ys = np.linspace(-0.26, 0.06, 321)
        inside = sdf(np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], 1), BASE) < 0
        return float(ys[np.argmax(inside)]) if inside.any() else None
    def fy(x, z, off=0.0, miss=-0.030):
        """y on the front of the body's mass at (x, z), plus off (+ = into the body)"""
        y = front_y(x, z)
        return (miss if y is None else y) + off
    def cart(i, s, a, b, n=6, r=0.0052):
        """costal cartilage from a to b, hugging the front of the cage"""
        pts = []
        for f in np.linspace(0, 1, n):
            x = a[0] + (b[0] - a[0]) * f
            z = a[2] + (b[2] - a[2]) * f + 0.010 * math.sin(f * math.pi)      # a slight upward bow
            yi = a[1] + (b[1] - a[1]) * f
            fy = front_y(x, z)
            pts.append((x, yi if fy is None else max(min(yi, fy + 0.004), fy + 0.001), z))
        tube(pts, [r] * n, 'spine_mid' if a[2] < 1.98 else 'chest', 0.006, tag='bone')
        carts[(i, s)] = pts
    for i, s, e in ends:                                               # true ribs: up and in to the sternum
        if i <= 6:
            cart(i, s, e, (s * 0.017, fy(0.017, 2.085 - i * 0.031, 0.004), 2.085 - i * 0.031))
    for i, s, e in ends:                                               # false ribs: onto the cartilage above
        if i in (7, 8):
            above = carts[(i - 1, s)]
            cart(i, s, e, above[3], n=6, r=0.0050)
    # sternum: manubrium, body, a small xiphoid tip; a notch at the top between the collarbones
    box((0, fy(0, 2.085, 0.004), 2.085), (0.024, 0.006, 0.028), 0.006, 'chest', 0.010, tag='bone')  # manubrium
    cone((0, yf + 0.010, 2.055), (0, yf + 0.012, 1.885), 0.012, 0.011, 'chest', 0.010, tag='bone')  # body
    cone((0, yf + 0.012, 1.885), (0, yf + 0.016, 1.860), 0.008, 0.004, 'spine_mid', 0.008, tag='bone')  # xiphoid
    ell((0, fy(0, 2.118, -0.004), 2.118), (0.016, 0.012, 0.010), 'chest', 0.008, 'sub')           # jugular notch
    ell((0, yf + 0.012, 1.845), (0.024, 0.010, 0.020), 'spine_mid', 0.016, 'sub')                 # a small dip under the arch
    # pectoralis major, wasted thin: a fan of strands from the sternum and inner collarbone converging on the
    # armpit; its lower edge is the front fold of the armpit
    for s in (-1, 1):
        ins = (s * 0.168, -0.050, 2.040)
        for (ox, oz, r) in ((0.060, 2.118, 0.0060), (0.026, 2.090, 0.0065), (0.024, 2.040, 0.0070),
                            (0.024, 1.990, 0.0070), (0.030, 1.950, 0.0075)):
            o = (s * ox, front_y(s * ox, oz) + 0.003, oz)
            mx, mz = ox + 0.62 * (0.168 - ox), oz * 0.45 + 2.040 * 0.55
            mid = (s * mx, front_y(s * mx, mz) + 0.002, mz)
            chain([o, mid, ins], [r * 0.7, r, r * 1.15], 'chest', 0.022, tag='muscle')
        # serratus anterior: small finger-like slips on the side of the cage under the armpit
        for k in range(4):
            z = 1.985 - k * 0.042
            ax_, ay_ = surf_at(1.10, z + 0.010, 0.002)
            bx_, by_ = surf_at(1.55, z - 0.012, 0.002)
            cone((s * ax_, ay_, z + 0.010), (s * bx_, by_, z - 0.012), 0.0050, 0.0042, 'spine_mid', 0.010, tag='muscle')
    # abdomen: placed on the belly's actual surface
    def surf_y(x, z):
        ys = np.linspace(-0.26, 0.06, 321)
        d = sdf(np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], 1), PRIMS)
        return float(ys[np.argmax(d < 0)])
    segs = ((1.855, 1.800), (1.792, 1.732), (1.724, 1.664), (1.656, 1.560), (1.552, 1.410))   # tendinous intersections between
    for s in (-1, 1):
        for zt, zb in segs:                                            # rectus abdominis, wasted: low pads in two columns
            zc = (zt + zb) / 2
            x = s * (0.036 - 0.010 * max(0.0, (1.66 - zc) / 0.25))
            yy = surf_y(x, zc)
            bone = 'spine_mid' if zc > 1.76 else ('spine' if zc > 1.50 else 'hips')
            ell((x, yy + 0.0040, zc), (0.025, 0.009, (zt - zb) / 2 + 0.001), bone, 0.010, tag='muscle')
        # inguinal groove: from the hip point down and in to the pubis
        a, b = (s * 0.110, None, 1.462), (s * 0.030, None, 1.372)
        pts = [(a[0] + (b[0] - a[0]) * f, 0.0, a[2] + (b[2] - a[2]) * f) for f in np.linspace(0, 1, 6)]
        pts = [(x, surf_y(x, z) + 0.001, z) for x, _, z in pts]
        chain([(x, y - 0.0022, z) for x, y, z in pts], [0.0042] * 6, 'hips', 0.012, 'sub')
    ell((0, surf_y(0, 1.612) + 0.001, 1.612), (0.0055, 0.008, 0.0075), 'spine', 0.003, 'sub')   # navel
    # spine: vertebrae pushed out down the back
    for i in range(22):
        z = 2.14 - i * 0.032
        y = (torso_xy(math.pi, z, 0.004)[1]) if z > TC[2] - TZ + 0.04 else 0.066 + 0.01 * math.sin((z - 1.5) * 9)
        bone = 'chest' if z > 1.95 else ('spine_mid' if z > 1.76 else ('spine' if z > 1.55 else 'hips'))
        xs = 0.008 * math.sin((z - 1.45) * 6.5)                         # a slight sideways S in the spine
        ell((xs, y, z), (0.010, 0.011, 0.012), bone, 0.007, tag='bone')
    # shoulder blades: flat plates on the squared back
    yb = torso_xy(math.pi, 1.995, 0.0)[1]
    for s in (-1, 1):
        bz = 0.016 if s < 0 else 0.0                                     # the right shoulder blade rides higher
        # shoulder blades lie on the rounded back: each plate turned to follow the curve
        sx, sz = 0.090, 1.995 + bz
        e = 0.004
        ang = math.degrees(math.atan2(torso_back(sx + e, sz) - torso_back(sx - e, sz), 2 * e))
        ell((s * sx, torso_back(sx, sz) - 0.004, sz), (0.050, 0.008, 0.070), 'chest', 0.022,
            rot=rot_z(s * ang) @ rot_y(s * 12))                                         # a soft plate, no hard edges
        chain([(s * 0.045, torso_back(0.045, 2.035) + 0.008, 2.035), (s * 0.120, torso_back(0.120, 2.065) + 0.004, 2.065),
               (s * 0.178, 0.020, 2.090)], [0.007, 0.008, 0.010], 'chest', 0.010, tag='bone')          # spine of the blade
        cone((s * 0.125, torso_back(0.125, 1.935) + 0.004, 1.935), (s * 0.070, torso_back(0.070, 1.928) + 0.006, 1.928),
             0.006, 0.005, 'chest', 0.006, tag='bone')
        # clavicles, with hollows above and below
        chain([(s * 0.022, fy(0.022, 2.110, -0.003), 2.110), (s * 0.080, fy(0.080, 2.122, -0.003), 2.122),
               (s * 0.140, fy(0.140, 2.128, -0.002, -0.050), 2.128), (s * 0.185, -0.040, 2.115)],
              [0.010, 0.009, 0.009, 0.011], 'chest', 0.009, tag='bone')
        ell((s * 0.085, 0.012, 2.145), (0.072, 0.034, 0.034), 'chest', 0.03, rot=rot_y(-s * 16))   # trapezius, hunched up the neck
        ell((s * 0.190, -0.035, 2.105), (0.020, 0.022, 0.018), 'shoulder.' + ('L' if s > 0 else 'R'), 0.010, tag='bone')  # acromion
        if s > 0:
            ell((0.112, fy(0.112, 2.128, -0.006, -0.050), 2.128), (0.014, 0.010, 0.011), 'chest', 0.008, tag='bone')   # a healed kink in the left collarbone
            ell((0.040, torso_back(0.040, 2.060) + 0.004, 2.060), (0.010, 0.008, 0.012), 'chest', 0.006, tag='knot')   # a knot beside the spine
    # ------------------------------------------------ neck, pushed forward
    cone((0, -0.030, 2.100), (0, -0.090, 2.340), 0.046, 0.034, 'neck', 0.03)
    cone((0, -0.080, 2.120), (0, -0.120, 2.290), 0.012, 0.011, 'neck', 0.01, tag='cord')         # trachea
    for s in (-1, 1):
        cone((s * 0.050, -0.090, 2.385), (s * 0.016, -0.106, 2.110), 0.011, 0.009, 'neck', 0.008, tag='cord')   # SCM
        cone((s * 0.020, -0.004, 2.120), (s * 0.020, -0.070, 2.360), 0.012, 0.010, 'neck', 0.010, tag='cord')
    # ------------------------------------------------ head: a long skull, skin shrunk onto it, a relaxed face
    HC = V(0, -0.115, 2.425)
    def H(x, y, z): return tuple(HC + V(x, y, z))
    if FACE == 'grin':
        _grin_head(H)
    else:
        # v0.4: modelled on the Hannibal Wendigo's face: long and narrow, skin pulled tight over the skull,
        # high cheekbones standing out to the sides with a sunken (not hollowed-out) shadow beneath, a heavy brow
        # over deep sockets, a thin, sharp nose, thin lips, a defined jaw line. Relaxed, blank expression.
        ell(H(0, 0.010, 0.045), (0.070, 0.096, 0.102), 'head', 0.02)                         # cranium, long
        ell(H(0, -0.034, -0.008), (0.050, 0.064, 0.070), 'head', 0.045)                      # face, narrow
        ell(H(0, -0.052, -0.066), (0.038, 0.046, 0.054), 'jaw', 0.035)                        # lower face, narrow
        for s in (-1, 1):
            chain([H(s * 0.050, -0.008, -0.030), H(s * 0.044, -0.020, -0.100), H(s * 0.020, -0.070, -0.122), H(0, -0.084, -0.124)],
                  [0.006, 0.007, 0.006, 0.006], 'jaw', 0.024, tag='bone')                   # mandible: a defined jaw line
            chain([H(s * 0.056, -0.016, -0.006), H(s * 0.058, -0.042, 0.000), H(s * 0.046, -0.070, 0.004), H(s * 0.030, -0.084, 0.008)],
                  [0.005, 0.0085, 0.0085, 0.0055], 'head', 0.020, tag='bone')               # cheekbone: high, standing out
            ell(H(s * 0.040, -0.078, -0.028), (0.012, 0.010, 0.014), 'head', 0.020)          # what little cheek is left
            ell(H(s * 0.076, -0.018, 0.040), (0.012, 0.026, 0.026), 'head', 0.030, 'sub')   # temple, sunken
            ell(H(s * 0.052, -0.078, -0.064), (0.016, 0.018, 0.022), 'head', 0.030, 'sub')  # sunken under the cheekbone, skin intact
            ell(H(s * 0.033, -0.094, 0.020), (0.021, 0.022, 0.019), 'head', 0.015, 'sub')   # eye socket, deep
            ell(H(s * 0.033, -0.070, 0.018), (0.0135, 0.0135, 0.0135), 'head', 0.002, tag='eye')
            ell(H(s * 0.033, -0.074, 0.025), (0.0185, 0.0125, 0.0105), 'head', 0.006, tag='lid', rot=rot_x(-12))  # lowered lid
            cone(H(s * 0.025, -0.081, 0.006), H(s * 0.041, -0.078, 0.007), 0.0025, 0.0025, 'head', 0.012)       # lower lid
            chain([H(s * 0.008, -0.098, 0.036), H(s * 0.030, -0.096, 0.043), H(s * 0.050, -0.082, 0.036)],
                  [0.006, 0.006, 0.0042], 'head', 0.022, tag='bone')                        # heavy brow, arched
            ell(H(s * 0.064, 0.000, -0.010), (0.008, 0.015, 0.022), 'head', 0.008)                               # small ears
            ell(H(s * 0.071, -0.002, -0.010), (0.004, 0.010, 0.015), 'head', 0.005, 'sub')
            ell(H(s * 0.006, -0.104, -0.027), (0.0036, 0.0036, 0.0034), 'head', 0.004, 'sub')                   # nostril
        ell(H(0, -0.075, -0.110), (0.016, 0.013, 0.018), 'jaw', 0.020)                        # narrow chin
        cone(H(0, -0.092, 0.034), H(0, -0.108, -0.018), 0.0045, 0.0065, 'head', 0.012)     # nose: thin, sharp bridge
        ell(H(0, -0.106, -0.020), (0.0085, 0.0085, 0.0080), 'head', 0.010)                    # small tip
        cone(H(-0.015, -0.094, -0.050), H(0.015, -0.094, -0.050), 0.0030, 0.0030, 'head', 0.018, tag='lip')   # thin lips, set in
        cone(H(-0.014, -0.092, -0.061), H(0.014, -0.092, -0.061), 0.0034, 0.0034, 'jaw', 0.018, tag='lip')
    # relaxed, lips together: the parting is a soft painted line (see body_detail), not cut into the shape
    # ------------------------------------------------ arms: cable-thin, strands of wasted muscle, knotted joints
    for s, S in ((1, 'L'), (-1, 'R')):
        up, fo, ha = 'upperarm.' + S, 'forearm.' + S, 'hand.' + S
        X = lambda x: s * x
        for (y0, x0), r in zip([(-0.060, 0.170), (-0.035, 0.190), (-0.010, 0.195), (0.015, 0.180)], [0.011, 0.012, 0.012, 0.010]):
            cone((X(x0), y0, 2.105), (X(0.226), -0.030, 1.905), r, 0.005, up, 0.007, tag='muscle')    # deltoid strands
        cone((X(0.198), -0.038, 2.070), (X(0.240), -0.028, 1.560), 0.023, 0.017, up, 0.03)               # flesh
        cone((X(0.240), -0.030, 1.520), (X(0.236), -0.045, 1.000), 0.018, 0.014, fo, 0.03)
        cone((X(0.200), -0.040, 2.080), (X(0.240), -0.030, 1.540), 0.018, 0.017, up, 0.01, tag='bone')  # humerus
        cone((X(0.207), -0.060, 1.990), (X(0.236), -0.052, 1.590), 0.011, 0.007, up, 0.008, tag='muscle')
        cone((X(0.214), -0.008, 2.000), (X(0.247), -0.004, 1.610), 0.011, 0.008, up, 0.008, tag='muscle')
        cone((X(0.200), -0.020, 1.960), (X(0.236), -0.012, 1.620), 0.009, 0.006, up, 0.008, tag='muscle')
        ell((X(0.243), -0.002, 1.535), (0.012, 0.011, 0.016), fo, 0.012, tag='bone')                  # olecranon
        ell((X(0.224), -0.030, 1.532), (0.008, 0.009, 0.010), up, 0.012, tag='bone')
        ell((X(0.259), -0.030, 1.532), (0.008, 0.009, 0.010), up, 0.012, tag='bone')
        cone((X(0.240), -0.046, 1.500), (X(0.234), -0.060, 0.995), 0.011, 0.012, fo, 0.009, tag='bone')  # radius
        if s < 0:                                                                                    # right ulna bowed outward
            chain([(X(0.244), -0.014, 1.505), (X(0.256), -0.022, 1.250), (X(0.238), -0.034, 0.995)], [0.012, 0.011, 0.009], fo, 0.009, tag='bone')
        else:
            cone((X(0.244), -0.014, 1.505), (X(0.238), -0.034, 0.995), 0.012, 0.009, fo, 0.009, tag='bone')  # ulna
        for dx, dy in [(-0.010, -0.058), (0.0, -0.064), (0.012, -0.056)]:
            cone((X(0.240 + dx), dy + 0.01, 1.420), (X(0.235 + dx * 0.6), dy, 1.010), 0.0055, 0.004, fo, 0.004, tag='cord')
        cone((X(0.243), -0.030, 1.480), (X(0.238), -0.040, 1.250), 0.014, 0.008, fo, 0.008, tag='muscle')
        ell((X(0.252), -0.040, 1.400), (0.019, 0.020, 0.075), fo, 0.022, tag='muscle', rot=rot_y(-s * 3))     # forearm extensors, wasted
        ell((X(0.229), -0.050, 1.410), (0.015, 0.016, 0.065), fo, 0.022, tag='muscle')                         # flexors
        ell((X(0.225), -0.058, 1.800), (0.013, 0.013, 0.085), up, 0.022, tag='muscle')                         # biceps, a stringy belly
        ell((X(0.232), -0.010, 1.820), (0.013, 0.013, 0.100), up, 0.022, tag='muscle')                         # triceps
        ell((X(0.205), -0.030, 2.040), (0.026, 0.028, 0.048), up, 0.024, tag='muscle', rot=rot_y(-s * 18))    # deltoid cap
        ell((X(0.241), -0.032, 0.988), (0.015, 0.014, 0.015), fo, 0.006, tag='bone')                   # ulnar head
        ell((X(0.235), -0.050, 0.955), (0.016, 0.028, 0.028), ha, 0.010)                               # wrist
        ell((X(0.232), -0.050, 0.895), (0.011, 0.034, 0.040), ha, 0.010)                               # thin palm
        fys = (-0.022, -0.007, 0.008, 0.022)
        for i, fy in enumerate(fys):
            p0 = V(X(0.228), -0.05 + fy, 0.85)
            p1 = V(X(0.228) - s * 0.004, -0.05 + fy * 1.25, 0.74)
            p2 = V(X(0.228) - s * 0.010, -0.05 + fy * 1.4, 0.64)
            p3 = V(X(0.228) - s * 0.018, -0.05 + fy * 1.5, 0.48)
            mid = p2 + (p3 - p2) * 0.55
            hook = p3 + V(-s * 0.012, 0, 0.012)
            b1, b2, b3 = ('finger%d_%d.%s' % (i, j, S) for j in (1, 2, 3))
            cone((X(0.234), -0.05 + fy * 0.5, 0.945), tuple(p0), 0.006, 0.008, ha, 0.006, tag='bone')  # metacarpal
            ell(tuple(p0), (0.011, 0.010, 0.011), ha, 0.006, tag='bone')                                # knuckle
            r = 0.0085 if i in (1, 2) else 0.0078
            cone(tuple(p0), tuple(p1), r, r * 0.88, b1, 0.005)
            ell(tuple(p1), (r * 1.15, r * 1.12, r * 1.2), b1, 0.005, tag='bone')
            cone(tuple(p1), tuple(p2), r * 0.88, r * 0.78, b2, 0.005)
            ell(tuple(p2), (r * 1.02, r, r * 1.1), b2, 0.005, tag='bone')
            cone(tuple(p2), tuple(mid), r * 0.78, r * 0.7, b3, 0.004)
            ell(tuple(mid), (r * 0.9, r * 0.88, r), b3, 0.004, tag='bone')                             # the extra joint
            cone(tuple(mid), tuple(hook), r * 0.7, r * 0.32, b3, 0.003)
            nail_c = mid + (hook - mid) * 0.55 + V(s * 0.0045, 0, 0)
            ell(tuple(nail_c), (0.0032, 0.0062, 0.0160), b3, 0.002, tag='nail', rot=rot_y(-s * 25))
        t0 = V(X(0.225), -0.075, 0.930); t1 = V(X(0.215), -0.095, 0.860); t2 = V(X(0.205), -0.100, 0.790)
        cone((X(0.232), -0.060, 0.950), tuple(t0), 0.010, 0.010, ha, 0.008)
        cone(tuple(t0), tuple(t1), 0.010, 0.008, 'thumb_1.' + S, 0.006)
        ell(tuple(t1), (0.009, 0.009, 0.010), 'thumb_1.' + S, 0.005, tag='bone')
        cone(tuple(t1), tuple(t2 + V(-s * 0.006, 0, 0.004)), 0.008, 0.003, 'thumb_2.' + S, 0.004)
        ell(tuple(t1 + (t2 - t1) * 0.6 + V(s * 0.004, -0.002, 0)), (0.003, 0.006, 0.012), 'thumb_2.' + S, 0.002, tag='nail')
        # ------------------------------------------------ legs
        th, sh, ft, to = 'thigh.' + S, 'shin.' + S, 'foot.' + S, 'toe.' + S
        cone((X(0.074), 0.002, 1.390), (X(0.090), -0.018, 0.790), 0.046, 0.028, th, 0.04)                # flesh
        cone((X(0.090), -0.012, 0.740), (X(0.087), 0.005, 0.110), 0.032, 0.020, sh, 0.035)
        cone((X(0.075), 0.000, 1.400), (X(0.090), -0.020, 0.770), 0.032, 0.024, th, 0.02, tag='bone')   # femur
        for dx, r0 in [(-0.018, 0.020), (0.004, 0.022), (0.024, 0.018)]:
            cone((X(0.080 + dx), -0.045, 1.330), (X(0.090 + dx * 0.4), -0.050, 0.830), r0, 0.010, th, 0.012, tag='muscle')
        for dx in (-0.015, 0.016):
            cone((X(0.072 + dx), 0.035, 1.320), (X(0.090 + dx * 0.5), 0.018, 0.840), 0.018, 0.009, th, 0.012, tag='muscle')
        cone((X(0.035), -0.010, 1.360), (X(0.075), -0.012, 0.900), 0.016, 0.007, th, 0.012, tag='muscle')
        ell((X(0.090), -0.056, 0.770), (0.021, 0.011, 0.025), sh, 0.008, tag='bone')                      # kneecap
        if s > 0:
            ell((X(0.104), -0.046, 0.712), (0.011, 0.009, 0.012), sh, 0.008, tag='bone')                  # a bony lump below the left knee
        ell((X(0.068), -0.020, 0.748), (0.015, 0.017, 0.018), th, 0.016, tag='bone')
        ell((X(0.112), -0.020, 0.748), (0.015, 0.017, 0.018), th, 0.016, tag='bone')
        ell((X(0.084), -0.030, 1.150), (0.034, 0.032, 0.170), th, 0.030, tag='muscle')                     # quadriceps, wasted
        ell((X(0.070), -0.035, 0.855), (0.020, 0.020, 0.045), th, 0.020, tag='muscle')                     # teardrop above the knee
        ell((X(0.088), 0.020, 1.120), (0.028, 0.026, 0.150), th, 0.030, tag='muscle')                      # hamstrings
        ell((X(0.090), -0.044, 0.700), (0.013, 0.010, 0.014), sh, 0.008, tag='bone')
        cone((X(0.090), -0.038, 0.720), (X(0.087), -0.014, 0.100), 0.017, 0.013, sh, 0.010, tag='bone')  # tibia ridge
        cone((X(0.112), 0.000, 0.700), (X(0.109), 0.014, 0.110), 0.009, 0.008, sh, 0.008, tag='bone')    # fibula
        cone((X(0.090), 0.020, 0.660), (X(0.088), 0.025, 0.300), 0.026, 0.011, sh, 0.014, tag='muscle')  # wasted calf
        cone((X(0.087), 0.034, 0.300), (X(0.086), 0.045, 0.060), 0.009, 0.010, sh, 0.008, tag='cord')    # Achilles
        ell((X(0.064), 0.004, 0.088), (0.012, 0.013, 0.014), sh, 0.006, tag='bone')                      # ankle bones
        ell((X(0.110), 0.008, 0.080), (0.012, 0.013, 0.014), sh, 0.006, tag='bone')
        ell((X(0.086), 0.042, 0.035), (0.024, 0.030, 0.030), ft, 0.012)                                  # heel
        ell((X(0.087), -0.055, 0.036), (0.034, 0.085, 0.018), ft, 0.014)
        for j, (dx, r) in enumerate([(-0.022, 0.011), (-0.008, 0.008), (0.004, 0.0075), (0.014, 0.007), (0.023, 0.0065)]):
            base = V(X(0.086 + dx * 0.6), 0.000, 0.055)
            ball = V(X(0.086 + dx), -0.150 + abs(dx) * 0.6, 0.020)
            tip = ball + V(X(dx * 0.15), -0.045 + (0.0 if j == 0 else 0.006 * j), -0.008)
            cone(tuple(base), tuple(ball), 0.006, r, ft, 0.008, tag='bone')                            # metatarsals
            ell(tuple(ball), (r * 1.1, r, r), to, 0.006, tag='bone')
            cone(tuple(ball), tuple(tip), r, r * 0.75, to, 0.004)
            ell(tuple(tip + V(0, -0.002, 0.004)), (r * 0.6, r * 0.7, 0.002), to, 0.002, tag='nail')
    for pr in PRIMS:
        small = any(t in pr['bone'] for t in ('finger', 'thumb', 'toe', 'head', 'jaw'))
        if pr['tag'] in ('bone', 'muscle', 'cord', 'knot') and not small:
            pr['k'] *= 1.8
    return PRIMS

# ----------------------------------------------------------------------------------------------------------------
# clothing and extras: separate meshes on the same skeleton
# ----------------------------------------------------------------------------------------------------------------
def build_shirt():
    """a shirt stretched until it split: rides up over the ribs, sleeves stop above the elbow"""
    PRIMS.clear()
    box((0, TC[1], 1.950), (TX + 0.026, TY + 0.024, 0.185), 0.050, 'spine_mid', 0.03)
    box((0, TC[1] - 0.004, 2.075), (TX + 0.044, TY + 0.018, 0.065), 0.045, 'chest', 0.03)
    for s, S in ((1, 'L'), (-1, 'R')):
        cone((s * 0.150, -0.030, 2.080), (s * 0.232, -0.030, 1.700), 0.050, 0.036, 'upperarm.' + S, 0.03)
    cone((0, -0.050, 2.110), (0, -0.075, 2.170), 0.060, 0.054, 'neck', 0.02)                    # collar
    return PRIMS

def build_ring():
    PRIMS.clear()
    c = V(-0.228 + 0.004, -0.05 - 0.007 * 1.25, 0.735)       # right hand, ring finger, sunk into the swollen knuckle
    for a in np.linspace(0, 2 * math.pi, 13)[:-1]:
        p = c + V(math.cos(a) * 0.0105, math.sin(a) * 0.0105, 0)
        q = c + V(math.cos(a + 0.55) * 0.0105, math.sin(a + 0.55) * 0.0105, 0)
        cone(tuple(p), tuple(q), 0.0022, 0.0022, 'finger2_1.R', 0.001, tag='metal')
    return PRIMS

def build_wristband():
    PRIMS.clear()
    c = V(0.236, -0.042, 1.020)
    for a in np.linspace(0, 2 * math.pi, 17)[:-1]:
        p = c + V(math.cos(a) * 0.0215, math.sin(a) * 0.0235, 0)
        q = c + V(math.cos(a + 0.4) * 0.0215, math.sin(a + 0.4) * 0.0235, 0)
        cone(tuple(p), tuple(q), 0.0025, 0.0025, 'forearm.L', 0.002, tag='band')
    ell(tuple(c + V(0.020, -0.004, 0)), (0.003, 0.012, 0.009), 'forearm.L', 0.002, tag='band')
    return PRIMS

# ----------------------------------------------------------------------------------------------------------------
# sampling
# ----------------------------------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------------------------------
# variation: unexplained deformations and torso width, each a blend shape on the game mesh (0..1)
# ----------------------------------------------------------------------------------------------------------------
TORSO_BONES = ('chest', 'spine_mid', 'spine', 'hips')

def _scale_torso(prims, sx):
    out = []
    for pr in prims:
        pr = dict(pr)
        if pr['bone'] in TORSO_BONES or (pr['bone'].startswith('shoulder') and pr['tag'] == 'bone'):
            S = np.array([sx, 1.0, 1.0])
            for k in ('a', 'b', 'c', 'bc', 'pts'):
                if k in pr: pr[k] = pr[k] * S
            if pr['kind'] == 'ell': pr['r'] = pr['r'] * np.array([sx if abs(pr['R'][0, 0]) > 0.7 else 1.0, 1, 1])
            if pr['kind'] == 'box': pr['h'] = pr['h'] * np.array([sx, 1, 1])
        out.append(pr)
    return out

def _deform(extra_fn):
    def f(prims):
        PRIMS.clear(); extra_fn()
        return list(prims) + [dict(p) for p in PRIMS]
    return f

def _sunken_flank():                      # a deep, smooth hollow in the left side of the cage, as if something was taken out
    ell((0.150, -0.030, 1.820), (0.050, 0.070, 0.080), 'spine_mid', 0.030, 'sub')

def _rib_shift():                         # a block of right ribs pushed out and down, out of line with the rest
    for i in range(3):
        z = 1.930 - i * 0.040
        chain([(-0.090, torso_front(-0.090, z) - 0.010, z), (-0.140, -0.050, z - 0.025), (-0.168, 0.000, z - 0.040)],
              [0.009, 0.009, 0.008], 'spine_mid', 0.010, tag='bone')
    ell((-0.135, -0.040, 1.975), (0.040, 0.050, 0.014), 'spine_mid', 0.010, 'sub')       # a crease where the block broke away

def _chest_mound():                       # something pressing up under the skin of the upper chest, skin pulled tight over it
    ell((-0.055, -0.090, 2.010), (0.045, 0.032, 0.052), 'chest', 0.020, tag='knot')
    ell((-0.040, -0.108, 2.030), (0.016, 0.012, 0.018), 'chest', 0.010, tag='knot')

def _hip_bulge():                         # the right hip swollen out of shape
    ell((-0.112, -0.010, 1.470), (0.048, 0.052, 0.072), 'hips', 0.030)

def _back_plate():                        # the left shoulder blade forced out from the back
    box((0.098, torso_back(0.098, 1.985) + 0.004, 1.985), (0.052, 0.012, 0.066), 0.010, 'chest', 0.020, rot=rot_y(16))

def _belly_twist():                       # the waist pulled to one side, a deep fold above the hip
    ell((0.062, -0.060, 1.600), (0.045, 0.030, 0.016), 'spine', 0.012, 'sub', rot=rot_x(-12))
    ell((-0.050, -0.030, 1.590), (0.030, 0.040, 0.060), 'spine', 0.025)

def _spine_curve(prims):                  # the spine bent hard to one side
    out = []
    for pr in prims:
        pr = dict(pr)
        if pr['kind'] == 'ell' and pr['tag'] == 'bone' and abs(pr['c'][0]) < 0.02 and pr['c'][1] > 0.04 and float(pr['r'].max()) < 0.013:
            z = pr['c'][2]
            pr['c'] = pr['c'] + np.array([0.030 * math.sin((z - 1.40) * 4.2), 0, 0]); pr['bc'] = pr['c']
        out.append(pr)
    return out

def _shoulder_hitch():                    # the left shoulder hitched up, the muscle bunched under it
    ell((0.120, 0.010, 2.170), (0.060, 0.034, 0.030), 'chest', 0.025, tag='muscle')

def _knee_knob():                         # a hard knob growing on the inside of the right knee
    ell((-0.066, -0.040, 0.745), (0.018, 0.016, 0.020), 'shin.R', 0.010, tag='bone')

def _elbow_spur():                        # a bone spur pushing out of the back of the left elbow
    cone((0.243, 0.004, 1.520), (0.246, 0.024, 1.500), 0.010, 0.004, 'forearm.L', 0.006, tag='bone')

# ---- face variation: small differences between individuals, all keeping the same relaxed, blank expression
HEAD_C = np.array([0, -0.115, 2.425])
def Hp(x, y, z): return tuple(HEAD_C + np.array([x, y, z]))
HEAD_BONES = ('head', 'jaw')

def _move_head(prims, test, fn):
    out = []
    for pr in prims:
        pr = dict(pr)
        if pr['bone'] in HEAD_BONES and test(pr):
            for k in ('a', 'b', 'c'):
                if k in pr: pr[k] = fn(pr[k].copy())
            pr['bc'] = pr['c'] if 'c' in pr else (pr['a'] + pr['b']) / 2
        out.append(pr)
    return out

def _face_wide(prims):                     # a broader face and skull
    def f(p): p[0] *= 1.10; return p
    return _move_head(prims, lambda pr: True, f)

def _face_asym(prims):                     # the left eye and cheek sit a little lower
    def f(p): p[2] -= 0.009; return p
    def t(pr):
        c = pr['c'] if 'c' in pr else (pr['a'] + pr['b']) / 2
        return c[0] > 0.012 and HEAD_C[2] - 0.07 < c[2] < HEAD_C[2] + 0.05 and c[1] < HEAD_C[1] - 0.03
    return _move_head(prims, t, f)

def _pc(pr):
    return pr['c'] if 'c' in pr else (pr['a'] + pr['b']) / 2

def _edit_head(prims, edits):
    """edits: list of (point near a head prim's centre, fn(prim dict)). Resizes or moves the face's own shapes,
    so a variant blends exactly like the base face does."""
    out = []
    for pr in prims:
        pr = dict(pr)
        if pr['bone'] in HEAD_BONES:
            for pt, fn in edits:
                if np.linalg.norm(_pc(pr) - np.array(pt)) < 0.004:
                    fn(pr)
                    pr['bc'] = _pc(pr)
                    pr['br'] = float(np.max(pr['r'])) if 'r' in pr else \
                        float(np.linalg.norm(pr['b'] - pr['a']) / 2 + max(pr['ra'], pr['rb']))
        out.append(pr)
    return out

def _scale_r(k):
    def f(pr):
        if 'r' in pr: pr['r'] = pr['r'] * np.array(k)
        else: pr['ra'] *= k; pr['rb'] *= k
    return f

CHEEK = [Hp(s * 0.040, -0.078, -0.028) for s in (-1, 1)]
UNDER_CHEEK = [Hp(s * 0.052, -0.078, -0.064) for s in (-1, 1)]
TEMPLE = [Hp(s * 0.076, -0.018, 0.040) for s in (-1, 1)]
NOSE = Hp(0, -0.100, 0.008)
NOSE_TIP = Hp(0, -0.106, -0.020)

def _face_full(prims):                     # fuller, softer cheeks: the cheek pads grow, the hollows fill in
    return _edit_head(prims, [(c, _scale_r(1.20)) for c in CHEEK] + [(c, _scale_r(0.60)) for c in UNDER_CHEEK])

def _face_gaunt(prims):                    # hollower cheeks and temples: the pads shrink, the hollows deepen
    return _edit_head(prims, [(c, _scale_r(0.85)) for c in CHEEK] + [(c, _scale_r(1.20)) for c in UNDER_CHEEK]
                      + [(c, _scale_r(1.15)) for c in TEMPLE])

def _nose_long(prims):                     # a longer nose: the tip drops and comes forward
    d = np.array([0, -0.004, -0.008])
    def f(pr): pr['b'] = pr['b'] + d
    def g(pr): pr['c'] = pr['c'] + d
    return _edit_head(prims, [(NOSE, f), (NOSE_TIP, g)])

def _nose_flat(prims):                     # a short, flattened nose: the tip sits back and spreads
    d = np.array([0, 0.007, 0.003])
    def f(pr): pr['b'] = pr['b'] + d; pr['rb'] *= 1.15
    def g(pr): pr['c'] = pr['c'] + d; pr['r'] = pr['r'] * np.array([1.25, 0.8, 0.9])
    return _edit_head(prims, [(NOSE, f), (NOSE_TIP, g)])

def _jaw_round(prims):                     # a rounder, more circular jaw that sits back, chin less forward
    lower = Hp(0, -0.052, -0.066); chin = Hp(0, -0.075, -0.110)
    def lf(pr):
        pr['c'] = pr['c'] + np.array([0, 0.008, 0.004]); pr['r'] = np.array([0.048, 0.048, 0.048])
    def cf(pr):
        pr['c'] = pr['c'] + np.array([0, 0.012, 0.006]); pr['r'] = np.array([0.022, 0.018, 0.020])
    out = _edit_head(prims, [(lower, lf), (chin, cf)])
    # the mandible bends in a rounder arc: its front points pulled back and outward a little
    res = []
    for pr in out:
        if pr['bone'] == 'jaw' and pr['kind'] == 'cone' and pr.get('tag') == 'bone':
            pr = dict(pr)
            for key in ('a', 'b'):
                q = pr[key].copy(); fwd = np.clip((HEAD_C[1] - 0.040 - q[1]) / 0.04, 0, 1)
                q[1] += 0.010 * fwd; q[0] *= 1 + 0.10 * fwd
                pr[key] = q
            pr['bc'] = _pc(pr)
        res.append(pr)
    return res

def _face_long():                          # a longer lower face and chin
    ell(Hp(0, -0.060, -0.105), (0.034, 0.040, 0.046), 'jaw', 0.040)
    ell(Hp(0, -0.072, -0.130), (0.019, 0.014, 0.016), 'jaw', 0.030)

def _brow_heavy():                         # a heavier, overhanging brow
    for s in (-1, 1):
        cone(Hp(s * 0.010, -0.099, 0.038), Hp(s * 0.044, -0.090, 0.042), 0.0075, 0.0060, 'head', 0.025)

def _eyes_deep():                          # eyes set deeper under the brow
    for s in (-1, 1):
        ell(Hp(s * 0.033, -0.096, 0.024), (0.018, 0.012, 0.013), 'head', 0.018, 'sub')

def _chin_receding():                      # a weak, receding chin
    ell(Hp(0, -0.094, -0.114), (0.022, 0.012, 0.020), 'jaw', 0.025, 'sub')

VARIANTS = {   # blend shape name: function(base prims) -> prims
    'face_full': _face_full,
    'face_gaunt': _face_gaunt,
    'face_long': _deform(_face_long),
    'face_wide': _face_wide,
    'face_asym': _face_asym,
    'face_brow_heavy': _deform(_brow_heavy),
    'face_nose_long': _nose_long,
    'face_nose_flat': _nose_flat,
    'face_eyes_deep': _deform(_eyes_deep),
    'face_chin_receding': _deform(_chin_receding),
    'face_jaw_round': _jaw_round,
    'deform_spine_curve': _spine_curve,
    'deform_shoulder_hitch': _deform(_shoulder_hitch),
    'deform_knee_knob': _deform(_knee_knob),
    'deform_elbow_spur': _deform(_elbow_spur),
    'torso_wide': lambda P: _scale_torso(P, 1.14),
    'torso_narrow': lambda P: _scale_torso(P, 0.86),
    'deform_sunken_flank': _deform(_sunken_flank),
    'deform_rib_shift': _deform(_rib_shift),
    'deform_chest_mound': _deform(_chest_mound),
    'deform_hip_bulge': _deform(_hip_bulge),
    'deform_back_plate': _deform(_back_plate),
    'deform_belly_twist': _deform(_belly_twist),
}
if FACE != 'wendigo':      # the face shapes are tuned to the wendigo face; other face types skip them for now
    VARIANTS = {k: fn for k, fn in VARIANTS.items() if not k.startswith('face_')}

def sdf(P, prims, base=1.0):
    d = np.full(len(P), base, dtype=np.float64)
    for pr in prims:
        di = sd_prim(P, pr)
        d = smin(d, di, pr['k']) if pr['op'] == 'add' else ssub(d, di, pr['k'])
    return d

def game_prims():
    """the body for the game mesh: the sculpt minus the thin mouth slit (at 3 mm it opens a slot whose inner
    walls render black). The parting still shows through the baked normal map and the painted line."""
    # the grin's open mouth is closed over the front of the teeth on the game mesh: 3 mm is too coarse to follow
    # the teeth, so they are baked onto that surface (colour and normal map) from the sculpt instead
    return [dict(p) for p in build_body() if p.get('tag') not in ('mouthline', 'mouthcav')]

def mesh_from(prims, vox=VOX, block=24, shell=None, cut=None):
    """marching cubes over a narrow band. shell: thickness for a hollow cloth shell. cut: fn(points) -> mask to remove"""
    from skimage.measure import marching_cubes
    lo = np.min([pr['bc'] - pr['br'] - pr['k'] for pr in prims], axis=0) - 0.02
    hi = np.max([pr['bc'] + pr['br'] + pr['k'] for pr in prims], axis=0) + 0.02
    n = np.ceil((hi - lo) / vox).astype(int) + 1
    nb = np.ceil(n / block).astype(int)
    n = nb * block + 1
    grid = np.full(n, 0.05, dtype=np.float32)
    half = block * vox * 0.5 * math.sqrt(3)
    centres = np.stack(np.meshgrid(*[lo[i] + (np.arange(nb[i]) + 0.5) * block * vox for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    def field(P, ps):
        d = sdf(P, ps)
        if shell is not None:
            d = np.abs(d) - shell
        return d
    dc = field(centres, prims)
    idx = np.stack(np.meshgrid(*[np.arange(nb[i]) for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    bcs = np.array([pr['bc'] for pr in prims]); brs = np.array([pr['br'] + pr['k'] for pr in prims])
    ax = np.arange(block + 1)
    for (bi, bj, bk), c, d0 in zip(idx, centres, dc):
        sl = (slice(bi * block, bi * block + block + 1), slice(bj * block, bj * block + block + 1), slice(bk * block, bk * block + block + 1))
        if abs(d0) > half + 0.01:
            grid[sl] = np.float32(np.clip(d0, -0.05, 0.05))
            continue
        near = np.linalg.norm(bcs - c, axis=1) < brs + half + 0.03
        ps = [pr for pr, m in zip(prims, near) if m]
        o = lo + np.array([bi, bj, bk]) * block * vox
        P = np.stack(np.meshgrid(o[0] + ax * vox, o[1] + ax * vox, o[2] + ax * vox, indexing='ij'), -1).reshape(-1, 3)
        d = field(P, ps) if ps else np.full(len(P), d0)
        if cut is not None:
            d = np.where(cut(P), np.maximum(d, 0.004), d)
        grid[sl] = d.reshape(block + 1, block + 1, block + 1).astype(np.float32)
    verts, faces, _, _ = marching_cubes(grid, 0.0, spacing=(vox, vox, vox), allow_degenerate=False)
    verts = verts + lo
    return verts, faces[:, ::-1].copy()

def vertex_normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    vn = np.zeros_like(v)
    for i in range(3):
        np.add.at(vn, f[:, i], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)

def nearest_prims(P, prims, chunk=40000):
    """for each point: index of the nearest 'add' primitive, and per-bone minimum distances (for skin weights)"""
    adds = [i for i, pr in enumerate(prims) if pr['op'] == 'add']
    bones = sorted(set(prims[i]['bone'] for i in adds))
    bi = {b: j for j, b in enumerate(bones)}
    owner = np.zeros(len(P), dtype=np.int32)
    bd = np.full((len(P), len(bones)), 9.0, dtype=np.float32)
    for s in range(0, len(P), chunk):
        Q = P[s:s + chunk]
        best = np.full(len(Q), 9.0)
        own = np.zeros(len(Q), dtype=np.int32)
        for i in adds:
            pr = prims[i]
            near = np.linalg.norm(Q - pr['bc'], axis=1) < pr['br'] + 0.06
            if not near.any():
                continue
            di = np.full(len(Q), 9.0)
            di[near] = sd_prim(Q[near], pr)
            better = di < best
            own[better] = i; best[better] = di[better]
            j = bi[pr['bone']]
            bd[s:s + chunk, j] = np.minimum(bd[s:s + chunk, j], di)
        owner[s:s + chunk] = own
    return owner, bones, bd

def skin_weights(bd, bones, sigma=0.010, top=4):
    """weights from per-bone distances: the nearest bone dominates, near neighbours blend in over about a centimetre"""
    dmin = bd.min(axis=1, keepdims=True)
    w = np.exp(-(bd - dmin) / sigma)
    order = np.argsort(-w, axis=1)[:, :top]
    wt = np.take_along_axis(w, order, axis=1)
    wt[wt < 0.02] = 0
    wt /= wt.sum(axis=1, keepdims=True)
    return order, wt

# ----------------------------------------------------------------------------------------------------------------
# surface detail and colour
# ----------------------------------------------------------------------------------------------------------------
def noise3(P, freqs, amps, seed):
    r = np.random.default_rng(seed)
    out = np.zeros(len(P))
    for f, a in zip(freqs, amps):
        for _ in range(6):
            d = r.normal(size=3); d /= np.linalg.norm(d)
            out += a * np.sin(P @ d * f * 2 * math.pi + r.uniform(0, 6.3))
    return out / 6

def vein_curves(v, tags, seed=5, n_seeds=150):
    """branching veins grown from many seeds on the skin. returns points (1.5 mm apart) and a radius per point"""
    r = np.random.default_rng(seed)
    ax = np.abs(v[:, 0]); z = v[:, 2]
    skin = np.isin(tags, ['skin', 'muscle', 'cord'])
    # where veins gather: forearms/hands, upper arms, neck, temples, flanks and lower belly, thighs, shins, feet
    w = np.zeros(len(v))
    w += 3.0 * ((ax > 0.19) & (z > 0.55) & (z < 1.56))
    w += 1.6 * ((ax > 0.17) & (z >= 1.56) & (z < 2.08))
    w += 2.0 * ((ax < 0.07) & (z > 2.15) & (z < 2.33))
    w += 1.5 * ((z > 2.40) & (ax > 0.045) & (v[:, 1] > -0.16))
    w += 1.4 * ((ax < 0.15) & (z > 1.36) & (z < 1.80))
    w += 0.8 * ((ax < 0.17) & (z >= 1.80) & (z < 2.12))
    w += 1.3 * ((ax < 0.16) & (z > 0.80) & (z <= 1.36))
    w += 1.2 * ((ax < 0.16) & (z > 0.10) & (z <= 0.80))
    w *= skin
    idx = r.choice(len(v), size=n_seeds, replace=False, p=w / w.sum())
    pts, rad = [], []
    step = 0.0015
    for i in idx:
        p = v[i].copy()
        down = 1.0 if r.random() < 0.8 else -1.0
        d = np.array([r.normal(scale=0.35), r.normal(scale=0.35), -down]); d /= np.linalg.norm(d)
        L = r.uniform(0.08, 0.30) * (1.4 if (ax[i] > 0.17 or z[i] < 1.36) else 1.0)
        stack = [(p, d, L, 0, r.uniform(0.0034, 0.0048))]
        while stack:
            p, d, L, depth, rr = stack.pop()
            n = int(L / step)
            for k in range(n):
                d = d + r.normal(scale=0.10, size=3) * np.array([1, 1, 0.35]); d /= np.linalg.norm(d)
                p = p + d * step
                taper = 1 - 0.55 * k / max(n, 1)
                pts.append(p.copy()); rad.append(rr * taper)
                if depth < 3 and r.random() < 0.012:
                    nd = d + r.normal(scale=0.9, size=3); nd /= np.linalg.norm(nd)
                    stack.append((p.copy(), nd, L * r.uniform(0.25, 0.5), depth + 1, rr * taper * 0.7))
    return np.array(pts), np.array(rad)

def project_to_surface(Q, prims, iters=6):
    for _ in range(iters):
        d = sdf(Q, prims)
        e = 0.0005
        g = np.stack([(sdf(Q + np.array(o) * e, prims) - d) / e for o in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], -1)
        g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
        Q = Q - g * d[:, None]
    return Q

# skin add-ons, for trying textures: none (the base skin), medium or heavy extra pores, moles and black veins
SKIN_ADDONS = os.environ.get('ACROSS_SKIN_ADDONS', 'heavy')     # heavy is the look; none/medium are variations
ADD = {'none': 0, 'medium': 1, 'heavy': 2}[SKIN_ADDONS]
SKIN = np.array([0.376, 0.413, 0.376])    # soft grey, open skin bakes to about #9ea59e (sRGB)
VEIN = np.array([0.40, 0.38, 0.58])

def _vertex_avg(f, n_verts):
    """row-normalised vertex adjacency: M @ x averages x over each vertex's neighbours"""
    import scipy.sparse as sp
    i = np.concatenate([f[:, 0], f[:, 1], f[:, 2], f[:, 1], f[:, 2], f[:, 0]])
    j = np.concatenate([f[:, 1], f[:, 2], f[:, 0], f[:, 0], f[:, 1], f[:, 2]])
    A = sp.csr_matrix((np.ones(len(i), np.float32), (i, j)), shape=(n_verts, n_verts))
    A.data[:] = 1
    return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A

def body_shading(v, n, f, prims, step=3):
    """baked shading so the brutal shape reads even under flat light. Returns (occlusion 0..1, cavity -1..1).
    occlusion: how buried each point is, sampled from the sculpt's own SDF along the normal (between the
    ribs, under the cage, the sockets, under the cheekbones, armpits, between the legs).
    cavity: small-scale concave (grooves, creases, tendon edges) vs convex (bone ridges) from the mesh."""
    from scipy.spatial import cKDTree
    M = _vertex_avg(f, len(v))
    # the mesh normals may face inward: orient them outward (a short step along them must leave the body)
    probe = np.arange(0, len(v), max(1, len(v) // 5000))
    if np.median(sdf(v[probe] + n[probe] * 0.002, prims)) < 0:
        n = -n
    idx = np.arange(0, len(v), step)
    occ_s = np.zeros(len(idx))
    for dist, w in ((0.006, 0.30), (0.015, 0.30), (0.030, 0.25), (0.055, 0.15)):
        d = np.concatenate([sdf(v[idx[c:c + 60000]] + n[idx[c:c + 60000]] * dist, prims)
                            for c in range(0, len(idx), 60000)])
        occ_s += w * np.clip((dist - np.maximum(d, 0)) / dist, 0, 1)
    occ = np.zeros(len(v)); occ[idx] = occ_s
    rest = np.setdiff1d(np.arange(len(v)), idx)
    occ[rest] = occ_s[cKDTree(v[idx]).query(v[rest])[1]]
    for _ in range(6):
        occ = M @ occ
    # cavity: the normal component of (neighbour average - vertex), at two scales, normalised by edge length
    elen = np.linalg.norm(M @ v - v, axis=1).mean() + 1e-9
    vs = v.copy(); cav = np.zeros(len(v))
    for scale, w in ((2, 0.5), (12, 0.5)):
        for _ in range(scale):
            vs = M @ vs
        c = np.einsum('ij,ij->i', vs - v, n) / (elen * np.sqrt(scale))
        cav += w * c
    for _ in range(2):
        cav = M @ cav
    return np.clip(occ, 0, 1), np.clip(cav * 1.6, -1, 1)

def body_detail(v, f, prims):
    """displace veins and leathery skin into the surface; colour every vertex"""
    from scipy.spatial import cKDTree
    n = vertex_normals(v, f)
    owner, bones, bd = nearest_prims(v, prims)
    tags = np.array([prims[i]['tag'] for i in owner])
    # veins: raised, branching, blue-violet
    vp, vr = vein_curves(v, tags)
    vp = project_to_surface(vp, prims)
    nb = cKDTree(vp).query_ball_point(vp, 0.004, return_length=True)
    keep = nb >= 5                                                                    # lone points show as specks
    vp, vr = vp[keep], vr[keep]
    dist, j = cKDTree(vp).query(v, distance_upper_bound=0.01)
    ok = np.isfinite(dist)
    rr = np.where(ok, vr[np.minimum(j, len(vr) - 1)], 1.0)
    vein = np.where(ok, np.clip(1 - dist / rr, 0, 1), 0.0) ** 0.8
    vein[np.isin(tags, ['eye', 'nail', 'lid', 'lip'])] = 0
    # the face stays the most natural, intact part of the body: no veins from the hairline to under the jaw,
    # back to the ears (veins remain on the crown, the back of the skull and the neck)
    on_face = np.clip((v[:, 2] - 2.30) / 0.02, 0, 1) * np.clip((-0.125 - v[:, 1]) / 0.02, 0, 1) \
        * np.clip((2.49 - v[:, 2]) / 0.02, 0, 1)
    on_head = np.clip((v[:, 2] - 2.33) / 0.02, 0, 1)                                     # no raised veins anywhere on the head
    vein = vein * (1 - np.maximum(on_face, on_head))
    # leathery, fibrous skin: fine ridges stretched along the body, plus pores
    ridges = noise3(v * np.array([1.0, 1.0, 0.35]), [55, 110], [0.35, 0.18], 3)
    pores = noise3(v, [260], [0.12], 9)
    muscle = np.isin(tags, ['muscle', 'cord']).astype(float)
    fib = noise3(v * np.array([1, 1, 0.12]), [180], [0.25], 13) * muscle       # striated, stringy muscle
    # the head stays soft: much less leathery ridging, and few veins across the face itself
    head = np.clip((v[:, 2] - 2.34) / 0.04, 0, 1)
    face = head * np.clip((-0.20 - v[:, 1]) / 0.03, 0, 1)
    ridges = ridges * (1 - 0.75 * head); pores = pores * (1 - 0.5 * head)
    vein = vein * (1 - 0.8 * face)
    disp = 0.0016 * vein + 0.0010 * ridges + 0.00035 * pores + 0.0008 * fib
    disp[np.isin(tags, ['eye', 'nail', 'tooth', 'gum'])] = 0
    v2 = v + n * disp[:, None]
    # colour
    blot = noise3(v, [6, 13], [1.0, 0.6], 21)
    col = SKIN[None, :] + blot[:, None] * np.array([-0.020, -0.012, 0.020])
    col += noise3(v, [40], [1.0], 27)[:, None] * 0.012
    halo = np.where(ok, np.clip(1 - dist / (rr * 2.6), 0, 1), 0.0)                    # faint bruise-like spread around each vein
    halo = halo * (1 - np.maximum(on_face, on_head))
    col = col * (1 - 0.18 * halo[:, None]) + VEIN[None, :] * (0.18 * halo[:, None])
    col = col * (1 - 0.70 * vein[:, None]) + VEIN[None, :] * (0.70 * vein[:, None])
    col *= (1 + 0.05 * ridges)[:, None]                                                 # ridges catch a little tone
    stretch = np.clip(noise3(v * np.array([1, 1, 0.15]), [90], [1], 31) - 0.55, 0, 1) * 2.2
    zone = ((np.abs(v[:, 2] - 2.10) < 0.04) & (np.abs(v[:, 0]) > 0.16)) | ((np.abs(v[:, 2] - 1.46) < 0.05) & (np.abs(v[:, 0]) > 0.07))
    col = np.where(zone[:, None], col + stretch[:, None] * 0.06, col)               # pale stretch marks at shoulders and hips
    grime = np.clip((0.55 - v[:, 2]) / 0.55, 0, 1) ** 1.5 * (0.5 + 0.5 * noise3(v, [25], [1], 41))
    col = col * (1 - 0.45 * grime[:, None]) + np.array([0.33, 0.30, 0.25]) * (0.45 * grime[:, None])
    hand = (v[:, 2] < 0.95 + ARM_DZ) & (v[:, 2] > 0.44 + ARM_DZ) & (np.abs(v[:, 0]) > 0.19)
    blood = np.clip(noise3(v, [30, 70], [1, 0.5], 51) - 0.2, 0, 1) * hand * np.clip((0.80 + ARM_DZ - v[:, 2]) / 0.3, 0, 1)
    col = col * (1 - 0.7 * blood[:, None]) + np.array([0.34, 0.12, 0.10]) * (0.7 * blood[:, None])
    col[tags == 'nail'] = np.array([0.30, 0.27, 0.21])
    if FACE == 'grin':
        col[tags == 'eye'] = np.array([0.62, 0.62, 0.57])          # a blank, dull stare
        # dilated pupils, painted onto the front of each eyeball (a separate pupil shape smeared dark
        # splotches around the eyes when baked onto the game mesh)
        for ec in GRIN_EYES:
            d = v2 - ec
            front = (tags == 'eye') & (d[:, 1] < -0.006)
            r = np.sqrt(d[:, 0] ** 2 + (d[:, 2] + 0.001) ** 2)
            pup = front * np.clip((0.0074 - r) / 0.0012, 0, 1)
            col = col * (1 - pup[:, None]) + np.array([0.02, 0.018, 0.018]) * pup[:, None]
        col[tags == 'tooth'] = np.array([0.58, 0.52, 0.38])        # stained, yellowed
        col[tags == 'gum'] = np.array([0.26, 0.21, 0.19])          # dim gums: the gaps read as a soft shadow
    else:
        col[tags == 'eye'] = SKIN * np.array([1.06, 1.05, 1.06])   # dim, just above the skin: the eyes stay hidden under the lids
    col[tags == 'lip'] = col[tags == 'lip'] * np.array([0.95, 0.93, 0.95])
    col[tags == 'lid'] = col[tags == 'lid'] * 0.96
    # baked shading (v0.4): deep places go dark, grooves darken, bone ridges catch a little light
    occ, cav = body_shading(v, n, f, prims)
    shade = 1 - 0.85 * occ ** 1.4 - 0.45 * np.clip(cav, 0, 1) ** 1.2 + 0.06 * np.clip(-cav, 0, 1)   # open skin stays pale, only deep places go dark
    if FACE == 'grin':
        shade[np.isin(tags, ['eye', 'pupil', 'tooth'])] = np.maximum(shade[np.isin(tags, ['eye', 'pupil', 'tooth'])], 0.9)
        for ec in GRIN_EYES:
            near = np.clip((0.034 - np.linalg.norm(v - ec, axis=1)) / 0.008, 0, 1)
            shade = shade * (1 - near) + np.maximum(shade, 0.72) * near
        shade[tags == 'gum'] = np.clip(shade[tags == 'gum'], 0.7, 1.0)
    col = col * np.clip(shade, 0.25, 1.08)[:, None]
    # porous skin: a sparse scatter of tiny dark pores, and a barely-there web of fine capillaries
    M = _vertex_avg(f, len(v))
    rng = np.random.default_rng(97)
    dens = (0.025 + 0.02 * (noise3(v, [8], [1], 101) > 0)) * (1.0, 2.2, 3.8)[ADD]          # patchy pore density
    pore = (rng.random(len(v)) < dens).astype(float)
    pore = 0.6 * pore + 0.4 * (M @ pore)                                                 # a dot of one or two texels
    pore[np.isin(tags, ['eye', 'nail', 'lid', 'lip', 'tooth', 'gum'])] = 0
    ps = (0.42, 0.52, 0.62)[ADD]
    col = col * (1 - ps * np.clip(pore, 0, 1))[:, None] + np.array([0.10, 0.09, 0.09]) * (ps * np.clip(pore, 0, 1))[:, None]
    def ridged(seed, freqs, amps, width):
        x = noise3(v, freqs, amps, seed); x = x / (x.std() + 1e-9)
        return np.clip(1 - np.abs(x) / width, 0, 1)
    cap = np.maximum(ridged(111, [60, 130], [1, 0.45], 0.10), 0.7 * ridged(113, [95, 200], [1, 0.4], 0.08))
    cap = cap * np.clip(noise3(v, [12], [1], 117) + 0.25, 0, 1)                           # in patches, not everywhere
    cap = cap * (1 - 0.7 * on_face)                                                       # only a trace on the face
    cap[np.isin(tags, ['eye', 'nail', 'lid', 'tooth', 'gum'])] = 0
    col = col * (1 - 0.11 * cap[:, None]) + VEIN[None, :] * (0.11 * cap[:, None])
    plain = np.isin(tags, ['eye', 'pupil', 'nail', 'lid', 'lip', 'tooth', 'gum'])
    if ADD:
        # black veins: thin, flat, dark branching lines under the skin, kept off the face
        bp, br = vein_curves(v, tags, seed=41, n_seeds=(0, 110, 260)[ADD])
        bp = project_to_surface(bp, prims)
        dist, j = cKDTree(bp).query(v2, distance_upper_bound=0.006)
        ok = np.isfinite(dist)
        rr = np.where(ok, 0.62 * br[np.minimum(j, len(br) - 1)], 1.0)
        bl = np.where(ok, np.clip(1 - dist / rr, 0, 1), 0.0) ** 0.7
        bl = bl * (1 - on_face) * ~plain * (0.75, 0.92)[ADD - 1]
        col = col * (1 - bl[:, None]) + np.array([0.035, 0.035, 0.045]) * bl[:, None]
        # moles: small dark brown spots, a few raised a touch in colour only
        mr = np.random.default_rng(53)
        cand = np.where(~plain & (np.isin(tags, ['skin', 'muscle', 'cord', 'fold'])))[0]
        mi = mr.choice(cand, size=(0, 140, 400)[ADD], replace=False)
        mrad = mr.uniform(0.0016, 0.0040, len(mi)) * np.where(mr.random(len(mi)) < 0.15, 1.7, 1.0)
        tree = cKDTree(v2)
        for c, rad in zip(v2[mi], mrad):
            ids = tree.query_ball_point(c, rad * 1.4)
            if not ids: continue
            dd = np.linalg.norm(v2[ids] - c, axis=1)
            a = np.clip((rad * 1.4 - dd) / (rad * 0.5), 0, 1) * 0.85
            col[ids] = col[ids] * (1 - a[:, None]) + np.array([0.11, 0.075, 0.065]) * a[:, None]
    # the parting between the lips: a soft darker line painted in (the game mesh has no slit, see game_prims)
    if FACE == 'grin' and GRIN_DARK:
        inside = np.min([sd_prim(v2, pr) for pr in GRIN_DARK], axis=0)                  # the mouth and nose holes
        dark = np.clip((0.0012 - inside) / 0.0012, 0, 1) * ~np.isin(tags, ['tooth', 'lip', 'eye', 'pupil', 'gum'])
        col = col * (1 - 0.85 * dark[:, None]) + np.array([0.035, 0.018, 0.018]) * (0.85 * dark[:, None])
    mz, my = 2.425 - 0.0555, -0.115 - 0.100
    line = np.clip(1 - np.abs(v2[:, 2] - mz) / 0.0026, 0, 1) * np.clip((0.019 - np.abs(v2[:, 0])) / 0.006, 0, 1) \
        * (v2[:, 1] < my + 0.012)
    col = col * (1 - (0.45 if FACE != 'grin' else 0.0) * line[:, None])
    return v2, np.clip(col, 0, 1).astype(np.float32), owner, bones, bd

def cloth_detail(v, f, kind):
    n = vertex_normals(v, f)
    folds = noise3(v * np.array([1, 1, 0.3]), [18, 40], [1.0, 0.4], 67)
    weave = noise3(v, [400], [1.0], 71)
    v2 = v + n * (0.0025 * folds + 0.00015 * weave)[:, None]
    if kind == 'shirt':
        base = np.array([0.56, 0.55, 0.51])
    elif kind == 'ring':
        base = np.array([0.62, 0.52, 0.30])
    else:
        base = np.array([0.80, 0.80, 0.76])
    col = base[None, :] * (1 + 0.06 * noise3(v, [12], [1], 73))[:, None]
    if kind == 'shirt':
        dirt = np.clip(noise3(v, [9, 22], [1, 0.6], 79) - 0.3, 0, 1)
        col = col * (1 - 0.5 * dirt[:, None]) + np.array([0.22, 0.20, 0.16]) * (0.5 * dirt[:, None])
        blood = np.clip(noise3(v, [14, 35], [1, 0.5], 83) - 0.75, 0, 1) * 3
        col = col * (1 - 0.8 * blood[:, None]) + np.array([0.30, 0.09, 0.08]) * (0.8 * blood[:, None])
    return v2, np.clip(col, 0, 1).astype(np.float32)

def shirt_cut(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    hem = z < 1.80 + 0.012 * np.sin(x * 80) + 0.008 * np.sin(x * 190)
    sleeve = (np.abs(x) > 0.19) & (z < 1.74 + 0.01 * np.sin(y * 120))
    split = (np.abs(x) < 0.008 + np.clip((2.06 - z) * 0.09, 0, 0.03)) & (y < -0.05) & (z < 2.09)
    neck = z > 2.155
    hole1 = ((x - 0.075) ** 2 / 0.0006 + (z - 1.95) ** 2 / 0.0011 < 1) & (y < -0.05)
    hole2 = ((x + 0.115) ** 2 / 0.0004 + (z - 2.02) ** 2 / 0.0007 < 1) & (y > 0.02)
    arms = (np.abs(x) > 0.215) & (z < 2.02) & (z > 1.71)   # open sleeve ends: arm holes stay open inside
    return hem | sleeve | split | neck | hole1 | hole2

def build_all(out=os.path.join(HERE, 'across_sculpt%s.npz' % SUF)):
    import time
    res = {}
    t = time.time()
    prims = build_body()
    v, f = mesh_from(prims)
    v, col, owner, bones, bd = body_detail(v, f, prims)
    order, wt = skin_weights(bd, bones)
    res['body'] = dict(v=v, f=f, col=col, bones=bones, jn=order, wt=wt)
    print('body', len(v), 'verts', len(f), 'tris', round(time.time() - t, 1), 's')
    body_prims = list(prims)
    for kind, builder, cut, shell in (('shirt', build_shirt, shirt_cut, 0.0020),
                                      ('ring', build_ring, None, None), ('wristband', build_wristband, None, None)):
        t = time.time()
        ps = [dict(p) for p in builder()]
        v, f = mesh_from(ps, vox=0.002 if shell else 0.0008, block=24, shell=shell, cut=cut)
        v, col = cloth_detail(v, f, kind)
        _, bones_c, bd_c = nearest_prims(v, ps)
        order, wt = skin_weights(bd_c, bones_c, sigma=0.02)
        res[kind] = dict(v=v, f=f, col=col, bones=bones_c, jn=order, wt=wt)
        print(kind, len(v), 'verts', len(f), 'tris', round(time.time() - t, 1), 's')
    flat = {}
    for k, d in res.items():
        for kk, vv in d.items():
            flat[k + '__' + kk] = np.array(vv)
    np.savez_compressed(out, **flat)
    return res

if __name__ == '__main__':
    build_all()
