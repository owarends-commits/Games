"""Builds the ACROSS (rough draft v0.1) in Blender: low-poly mesh, skeleton, skin weights, a painted texture with
lighting baked in, and the core animations. Writes across.blend, across.glb and across_albedo.png next to this file.

Run with Blender's Python (bpy module, Blender 5.x):
    python build_across.py            (bpy installed as a module)
    blender -b -P build_across.py     (or inside Blender)

Units are metres. Blender axes: +Z up, the creature faces -Y, +X is its left. The glTF export converts to +Y up.
"""
import math, os, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = 1024          # painting resolution
TEX_OUT = 256       # game texture (style reference: low resolution, soft sampling)
rng = random.Random(4)

# ----------------------------------------------------------------------------------------------------------------
# Skeleton (51 bones). Head and tail positions in metres.
# ----------------------------------------------------------------------------------------------------------------
BONES = []   # (name, head, tail, parent)

def bone(name, head, tail, parent=None):
    BONES.append((name, Vector(head), Vector(tail), parent))

bone('hips', (0, 0.00, 1.40), (0, 0.00, 1.55))
bone('spine', (0, 0.00, 1.55), (0, 0.00, 1.74), 'hips')
bone('spine_mid', (0, 0.00, 1.74), (0, -0.01, 1.93), 'spine')          # the torso's shifting bone
bone('chest', (0, -0.01, 1.93), (0, -0.04, 2.12), 'spine_mid')
bone('neck', (0, -0.04, 2.12), (0, -0.10, 2.33), 'chest')
bone('head', (0, -0.10, 2.33), (0, -0.12, 2.55), 'neck')
bone('jaw', (0, -0.075, 2.435), (0, -0.17, 2.32), 'head')
for s, S in ((1, 'L'), (-1, 'R')):
    bone('shoulder.' + S, (s * 0.03, -0.04, 2.10), (s * 0.20, -0.05, 2.11), 'chest')
    bone('upperarm.' + S, (s * 0.20, -0.05, 2.10), (s * 0.24, -0.03, 1.52), 'shoulder.' + S)
    bone('forearm.' + S, (s * 0.24, -0.03, 1.52), (s * 0.235, -0.05, 0.98), 'upperarm.' + S)
    bone('hand.' + S, (s * 0.235, -0.05, 0.98), (s * 0.23, -0.05, 0.85), 'forearm.' + S)
    for i, fy in enumerate((-0.022, -0.007, 0.008, 0.022)):
        x = s * 0.228
        p0 = (x, -0.05 + fy, 0.85)
        p1 = (x - s * 0.004, -0.05 + fy * 1.25, 0.74)
        p2 = (x - s * 0.010, -0.05 + fy * 1.4, 0.64)
        p3 = (x - s * 0.018, -0.05 + fy * 1.5, 0.48)
        bone('finger%d_1.%s' % (i, S), p0, p1, 'hand.' + S)
        bone('finger%d_2.%s' % (i, S), p1, p2, 'finger%d_1.%s' % (i, S))
        bone('finger%d_3.%s' % (i, S), p2, p3, 'finger%d_2.%s' % (i, S))
    bone('thumb_1.' + S, (s * 0.225, -0.075, 0.93), (s * 0.215, -0.095, 0.86), 'hand.' + S)
    bone('thumb_2.' + S, (s * 0.215, -0.095, 0.86), (s * 0.205, -0.10, 0.79), 'thumb_1.' + S)
    bone('thigh.' + S, (s * 0.075, 0.00, 1.40), (s * 0.09, -0.02, 0.75), 'hips')
    bone('shin.' + S, (s * 0.09, -0.02, 0.75), (s * 0.085, 0.02, 0.08), 'thigh.' + S)
    bone('foot.' + S, (s * 0.085, 0.02, 0.08), (s * 0.088, -0.12, 0.02), 'shin.' + S)
    bone('toe.' + S, (s * 0.088, -0.12, 0.02), (s * 0.09, -0.22, 0.01), 'foot.' + S)

BONE_POS = {n: (h, t) for n, h, t, p in BONES}

# ----------------------------------------------------------------------------------------------------------------
# Mesh: lofted tubes of rings. Each ring: centre, radii, per-side offsets, bone weights.
# Angle 0 is the BACK of a tube (the UV seam); the front is u = 0.5.
# ----------------------------------------------------------------------------------------------------------------
class Part:
    def __init__(self, name, n, rect, up_ref=None):
        self.name, self.n, self.rect, self.rings, self.up_ref = name, n, rect, [], up_ref
        self.cap_start = self.cap_end = False
        self.v_of = []   # normalized v per ring, filled by build

    def ring(self, c, rx, ry, w, offs=None, flat=None):
        self.rings.append(dict(c=Vector(c), rx=rx, ry=ry, w=w, offs=offs or {}))
        return self

PARTS = []
def part(*a, **k):
    p = Part(*a, **k); PARTS.append(p); return p

def blend(a, b, t):
    t = max(0.0, min(1.0, t))
    return {a: 1 - t, b: t} if t not in (0.0, 1.0) else ({a: 1.0} if t == 0 else {b: 1.0})

# UV atlas rects (u0, v0, u1, v1) in 0..1, v up
R_HEAD = (0.00, 0.56, 0.44, 1.00)
R_TORSO = (0.44, 0.40, 1.00, 1.00)
R_NECK = (0.00, 0.46, 0.44, 0.56)
R_ARM = {'L': (0.00, 0.00, 0.10, 0.46), 'R': (0.10, 0.00, 0.20, 0.46)}
R_LEG = {'L': (0.20, 0.00, 0.32, 0.40), 'R': (0.32, 0.00, 0.44, 0.40)}
R_FOOT = {'L': (0.44, 0.28, 0.58, 0.40), 'R': (0.58, 0.28, 0.72, 0.40)}

# -- torso (10 sides)
T = part('torso', 10, R_TORSO)
torso_rings = [  # z, half width, half depth, y centre, sternum push, spine push
    (1.30, 0.060, 0.050, 0.000, 0.000, 0.000),
    (1.36, 0.115, 0.090, 0.000, 0.000, 0.005),
    (1.44, 0.118, 0.096, 0.000, 0.000, 0.008),
    (1.53, 0.098, 0.082, 0.000, 0.000, 0.010),
    (1.61, 0.072, 0.066, 0.000, 0.004, 0.012),
    (1.69, 0.085, 0.074, -0.004, 0.008, 0.012),
    (1.78, 0.118, 0.095, -0.008, 0.012, 0.012),
    (1.88, 0.142, 0.112, -0.012, 0.016, 0.014),
    (1.98, 0.152, 0.118, -0.018, 0.014, 0.018),
    (2.06, 0.168, 0.110, -0.026, 0.010, 0.022),
    (2.12, 0.190, 0.088, -0.036, 0.004, 0.026),
    (2.16, 0.075, 0.060, -0.045, 0.000, 0.010),
]
def torso_w(z):
    if z < 1.50: return {'hips': 1.0}
    if z < 1.60: return blend('hips', 'spine', (z - 1.50) / 0.10)
    if z < 1.70: return {'spine': 1.0}
    if z < 1.78: return blend('spine', 'spine_mid', (z - 1.70) / 0.08)
    if z < 1.88: return {'spine_mid': 1.0}
    if z < 1.96: return blend('spine_mid', 'chest', (z - 1.88) / 0.08)
    if z < 2.13: return {'chest': 1.0}
    return blend('chest', 'neck', (z - 2.13) / 0.05)
for z, hw, hd, yc, st, sp in torso_rings:
    T.ring((0, yc, z), hw, hd, torso_w(z), {5: st, 0: sp, 4: st * 0.3, 6: st * 0.3})
T.cap_start = T.cap_end = True

# -- neck (8 sides), pushed forward
N = part('neck', 8, R_NECK)
for t in np.linspace(0, 1, 4):
    z = 2.10 + 0.25 * t
    y = -0.035 - 0.075 * t
    w = blend('chest', 'neck', t * 3) if t < 0.34 else (blend('neck', 'head', (t - 0.66) * 3) if t > 0.66 else {'neck': 1.0})
    N.ring((0, y, z), 0.047 - 0.004 * t, 0.050 - 0.004 * t, w)

# -- head (10 sides): a long skull, sunken cheeks, shrunken nose, a mouth slit made of two rings
H = part('head', 10, R_HEAD)
HC = Vector((0, -0.115, 2.425))     # head centre
def hw_(jaw_front):
    """weights for a lower-face ring: front sides follow the jaw, back follows the head"""
    return jaw_front
head_rings = [  # dz from centre, half width, half depth, y shift, offsets, weight rule
    (-0.120, 0.022, 0.026, -0.030, {}, 'jaw'),
    (-0.100, 0.046, 0.052, -0.016, {}, 'jaw'),
    (-0.070, 0.058, 0.070, -0.006, {4: -0.010, 6: -0.010}, 'jaw'),       # hollow cheeks
    (-0.045, 0.063, 0.078, -0.002, {4: -0.012, 6: -0.012}, 'lower_lip'),
    (-0.045, 0.063, 0.078, -0.002, {4: -0.012, 6: -0.012}, 'upper_lip'),   # same place: the closed mouth
    (-0.015, 0.071, 0.084, 0.000, {5: 0.012, 4: -0.004, 6: -0.004}, 'head'),   # nose
    (0.025, 0.076, 0.088, 0.002, {4: -0.010, 6: -0.010}, 'head'),         # eye sockets
    (0.065, 0.079, 0.094, 0.006, {}, 'head'),
    (0.105, 0.074, 0.092, 0.010, {}, 'head'),
    (0.140, 0.056, 0.074, 0.014, {}, 'head'),
    (0.160, 0.028, 0.040, 0.016, {}, 'head'),
]
for dz, hw, hd, ys, offs, rule in head_rings:
    H.ring((0, HC.y + ys, HC.z + dz), hw, hd, rule, offs)
H.cap_start = H.cap_end = True

def head_weight(rule, k, n):
    # k: side index, 0 = back of head, n/2 = front of face
    front = 1 - abs(k - n / 2) / (n / 2)     # 1 at the front, 0 at the back
    if rule == 'head':
        return {'head': 1.0}
    if rule == 'upper_lip':
        return {'head': 1.0} if front > 0.55 else blend('head', 'jaw', 0.5 * (front / 0.55))
    if rule == 'lower_lip':
        return {'jaw': 1.0} if front > 0.55 else blend('head', 'jaw', 0.5 * (front / 0.55))
    # jaw: front and sides with the jaw, back of the skull stays
    return {'jaw': 1.0} if front > 0.35 else blend('head', 'jaw', 0.25 + 0.75 * front / 0.35)

# -- arms (6 sides) and palms, fingers (4 sides), thumbs
FINGER_PARTS = []
for s, S in ((1, 'L'), (-1, 'R')):
    A = part('arm.' + S, 6, R_ARM[S])
    sh, el = BONE_POS['upperarm.' + S]
    _, wr = BONE_POS['forearm.' + S]
    _, kn = BONE_POS['hand.' + S]
    def lerp(a, b, t): return a + (b - a) * t
    A.ring(lerp(sh, el, -0.02) + Vector((-s * 0.02, 0, 0.02)), 0.030, 0.036, {'shoulder.' + S: 1.0})
    A.ring(lerp(sh, el, 0.04), 0.044, 0.046, blend('shoulder.' + S, 'upperarm.' + S, 0.6))
    A.ring(lerp(sh, el, 0.20), 0.034, 0.036, {'upperarm.' + S: 1.0})
    A.ring(lerp(sh, el, 0.60), 0.027, 0.029, {'upperarm.' + S: 1.0})
    A.ring(lerp(sh, el, 0.92), 0.028, 0.030, {'upperarm.' + S: 1.0})
    A.ring(el, 0.034, 0.033, blend('upperarm.' + S, 'forearm.' + S, 0.5), {0: 0.008})      # knotted elbow
    A.ring(lerp(el, wr, 0.10), 0.026, 0.027, {'forearm.' + S: 1.0})
    A.ring(lerp(el, wr, 0.55), 0.021, 0.024, {'forearm.' + S: 1.0})
    A.ring(lerp(el, wr, 0.92), 0.019, 0.021, {'forearm.' + S: 1.0})
    A.ring(wr, 0.025, 0.026, blend('forearm.' + S, 'hand.' + S, 0.5))                      # knotted wrist
    A.ring(lerp(wr, kn, 0.45), 0.016, 0.040, {'hand.' + S: 1.0})                            # flat palm
    A.ring(kn, 0.013, 0.042, {'hand.' + S: 1.0})
    A.cap_end = True
    # fingers: 4 visible segments on 3 bones; the last segment hooks inward
    for i in range(4):
        u0 = 0.72 + 0.035 * i + (0 if s > 0 else 0.14)
        F = part('finger%d.%s' % (i, S), 4, (u0, 0.0, u0 + 0.033, 0.28))
        b1, b2, b3 = ('finger%d_%d.%s' % (i, j, S) for j in (1, 2, 3))
        p0, p1 = BONE_POS[b1]; _, p2 = BONE_POS[b2]; _, p3 = BONE_POS[b3]
        mid3 = lerp(p2, p3, 0.55)
        hook = p3 + Vector((-s * 0.012, 0, 0.012))
        r = 0.0085
        F.ring(p0 + Vector((0, 0, 0.012)), r * 1.15, r * 1.0, {'hand.' + S: 1.0})
        F.ring(p0, r * 1.25, r * 1.1, blend('hand.' + S, b1, 0.5))
        F.ring(lerp(p0, p1, 0.5), r, r * 0.9, {b1: 1.0})
        F.ring(p1, r * 1.1, r, blend(b1, b2, 0.5))
        F.ring(lerp(p1, p2, 0.5), r * 0.85, r * 0.8, {b2: 1.0})
        F.ring(p2, r * 0.95, r * 0.9, blend(b2, b3, 0.5))
        F.ring(mid3, r * 0.75, r * 0.72, {b3: 1.0})
        F.ring(lerp(mid3, p3, 0.8), r * 0.70, r * 0.68, {b3: 1.0})
        F.ring(hook, r * 0.3, r * 0.3, {b3: 1.0})
        F.cap_end = True
        FINGER_PARTS.append(F)
    u0 = 0.72 + 0.035 * 4 + (0 if s > 0 else 0.14)
    TH = part('thumb.' + S, 4, (u0, 0.0, u0 + 0.033, 0.16))
    t0, t1 = BONE_POS['thumb_1.' + S]; _, t2 = BONE_POS['thumb_2.' + S]
    TH.ring(t0 + Vector((s * 0.008, 0.01, 0.02)), 0.010, 0.011, {'hand.' + S: 1.0})
    TH.ring(t0, 0.011, 0.011, blend('hand.' + S, 'thumb_1.' + S, 0.5))
    TH.ring(t1, 0.009, 0.009, blend('thumb_1.' + S, 'thumb_2.' + S, 0.5))
    TH.ring(lerp(t1, t2, 0.7), 0.007, 0.007, {'thumb_2.' + S: 1.0})
    TH.ring(t2 + Vector((-s * 0.006, 0, 0.004)), 0.003, 0.003, {'thumb_2.' + S: 1.0})
    TH.cap_end = True
    FINGER_PARTS.append(TH)

    # legs (7 sides)
    L = part('leg.' + S, 7, R_LEG[S])
    hp, kn_ = BONE_POS['thigh.' + S]
    _, an = BONE_POS['shin.' + S]
    L.ring(lerp(hp, kn_, -0.05), 0.070, 0.080, {'hips': 1.0})
    L.ring(lerp(hp, kn_, 0.05), 0.068, 0.074, blend('hips', 'thigh.' + S, 0.7))
    L.ring(lerp(hp, kn_, 0.35), 0.054, 0.058, {'thigh.' + S: 1.0})
    L.ring(lerp(hp, kn_, 0.75), 0.042, 0.044, {'thigh.' + S: 1.0})
    L.ring(kn_, 0.044, 0.046, blend('thigh.' + S, 'shin.' + S, 0.5), {3: 0.010, 4: 0.010})   # knee knob, kneecap
    L.ring(lerp(kn_, an, 0.12), 0.036, 0.040, {'shin.' + S: 1.0})
    L.ring(lerp(kn_, an, 0.35), 0.035, 0.040, {'shin.' + S: 1.0})
    L.ring(lerp(kn_, an, 0.75), 0.026, 0.028, {'shin.' + S: 1.0})
    L.ring(an + Vector((0, 0, 0.02)), 0.028, 0.030, blend('shin.' + S, 'foot.' + S, 0.5))
    # foot: heel to toe, flattened, along -Y
    FT = part('foot.' + S, 6, R_FOOT[S], up_ref=Vector((0, 0, 1)))
    ax, ay, az = an
    FT.ring((ax, ay + 0.055, 0.035), 0.024, 0.030, {'foot.' + S: 1.0})
    FT.ring((ax, ay + 0.02, 0.045), 0.030, 0.042, blend('shin.' + S, 'foot.' + S, 0.7))
    FT.ring((ax + s * 0.002, ay - 0.06, 0.035), 0.036, 0.034, {'foot.' + S: 1.0})
    FT.ring((ax + s * 0.004, ay - 0.14, 0.022), 0.040, 0.021, blend('foot.' + S, 'toe.' + S, 0.5))
    FT.ring((ax + s * 0.005, ay - 0.215, 0.013), 0.034, 0.012, {'toe.' + S: 1.0})
    FT.ring((ax + s * 0.005, ay - 0.235, 0.010), 0.020, 0.008, {'toe.' + S: 1.0})
    FT.cap_start = FT.cap_end = True

# ----------------------------------------------------------------------------------------------------------------
def frame_for(axis, up_ref):
    """front and side unit vectors perpendicular to the tube axis"""
    if up_ref is not None:      # feet run horizontally: 'front' of the ring is up
        fwd = up_ref - axis * up_ref.dot(axis)
    else:
        ref = Vector((0, -1, 0))
        fwd = ref - axis * ref.dot(axis)
        if fwd.length < 1e-4:
            fwd = Vector((0, 0, 1)) - axis * axis.z
    fwd.normalize()
    side = axis.cross(fwd).normalized()
    return fwd, side

def build_mesh():
    me = bpy.data.meshes.new('across')
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new('UVMap')
    dvert = bm.verts.layers.deform.verify()
    names = [b[0] for b in BONES]
    gi = {n: i for i, n in enumerate(names)}
    for P in PARTS:
        cs = [r['c'] for r in P.rings]
        L = [0.0]
        for i in range(1, len(cs)):
            L.append(L[-1] + max((cs[i] - cs[i - 1]).length, 0.004))
        tot = L[-1] or 1
        P.v_of = [l / tot for l in L]
        u0, v0, u1, v1 = P.rect
        rows = []
        for i, r in enumerate(P.rings):
            a = (cs[min(i + 1, len(cs) - 1)] - cs[max(i - 1, 0)])
            if a.length < 1e-6:
                a = cs[-1] - cs[0]
            axis = a.normalized()
            fwd, side = frame_for(axis, P.up_ref)
            row = []
            for k in range(P.n):
                th = math.pi + 2 * math.pi * k / P.n     # k=0: back
                off = r['offs'].get(k, 0.0)
                pos = r['c'] + fwd * (math.cos(th) * -(r['ry'] + off)) * -1 + side * (math.sin(th) * (r['rx'] + off))
                v = bm.verts.new(pos)
                w = head_weight(r['w'], k, P.n) if isinstance(r['w'], str) else r['w']
                for bn, wt in w.items():
                    v[dvert][gi[bn]] = wt
                row.append(v)
            rows.append(row)
        def uv(i, k):
            return (u0 + (u1 - u0) * (k / P.n), v0 + (v1 - v0) * (1 - P.v_of[i]) if P.name != 'foot' else 0)
        for i in range(len(rows) - 1):
            for k in range(P.n):
                k2 = (k + 1) % P.n
                f = bm.faces.new((rows[i][k], rows[i][k2], rows[i + 1][k2], rows[i + 1][k]))
                uvs = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]
                for loop, (ii, kk) in zip(f.loops, uvs):
                    loop[uv_layer].uv = (u0 + (u1 - u0) * (kk / P.n), v1 - (v1 - v0) * P.v_of[ii])
        for cap, i in ((P.cap_start, 0), (P.cap_end, len(rows) - 1)):
            if not cap:
                continue
            c = bm.verts.new(P.rings[i]['c'] + (cs[i] - cs[1 if i == 0 else i - 1]).normalized() * 0.0)
            w = rows[i][0][dvert]
            for gidx, wt in w.items():
                c[dvert][gidx] = wt
            if isinstance(P.rings[i]['w'], str):
                c[dvert].clear()
                for bn, wt in head_weight(P.rings[i]['w'], P.n // 2, P.n).items():
                    c[dvert][gi[bn]] = wt
            for k in range(P.n):
                k2 = (k + 1) % P.n
                f = bm.faces.new((rows[i][k], rows[i][k2], c))
                vv = v1 - (v1 - v0) * P.v_of[i]
                for loop, kk in zip(f.loops, (k, k + 1, None)):
                    loop[uv_layer].uv = ((u0 + (u1 - u0) * (kk / P.n)) if kk is not None else (u0 + (u1 - u0) * (k + 0.5) / P.n), vv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return me

# ----------------------------------------------------------------------------------------------------------------
# Texture painting (albedo, in UV space). Lighting and AO are baked by Blender afterwards and multiplied in.
# ----------------------------------------------------------------------------------------------------------------
SKIN = np.array([222, 225, 219], float)
VEIN = (104, 100, 150)

def to_px(u, v):
    return (u * TEX, (1 - v) * TEX)

def part_by(name):
    return next(p for p in PARTS if p.name == name)

def part_uv(P, k_frac, ring_t):
    """k_frac: 0..1 around (0.5 = front); ring_t: 0..1 along (0 = first ring). Returns pixel coords."""
    u0, v0, u1, v1 = P.rect
    return to_px(u0 + (u1 - u0) * k_frac, v1 - (v1 - v0) * ring_t)

def ring_t_at(P, z):
    """the along-tube parameter at height z for vertical parts (by interpolating ring centres)"""
    zs = [r['c'].z for r in P.rings]
    for i in range(len(zs) - 1):
        a, b = zs[i], zs[i + 1]
        if (a - z) * (b - z) <= 0 and a != b:
            t = (z - a) / (b - a)
            return P.v_of[i] + (P.v_of[i + 1] - P.v_of[i]) * t
    return 0.0 if abs(z - zs[0]) < abs(z - zs[-1]) else 1.0

def paint():
    img = Image.new('RGB', (TEX, TEX), tuple(int(c) for c in SKIN))
    px = np.array(img, float)
    # blotchy, sickly mottling
    yy, xx = np.mgrid[0:TEX, 0:TEX]
    mott = np.zeros((TEX, TEX))
    for _ in range(260):
        cx, cy, r = rng.uniform(0, TEX), rng.uniform(0, TEX), rng.uniform(6, 40)
        mott += rng.uniform(-1, 1) * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))
    mott = mott / (np.abs(mott).max() + 1e-6)
    px += mott[..., None] * np.array([-6, -4, 5])          # blue-grey blotches
    grain = np.random.default_rng(3).normal(0, 2.2, (TEX, TEX))
    px += grain[..., None]
    img = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))
    ov = Image.new('RGBA', (TEX, TEX), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    def line(pts, col, w, a):
        d.line([tuple(p) for p in pts], fill=col + (a,), width=max(1, int(w)), joint='curve')

    def ellipse(c, rx, ry, col, a):
        d.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], fill=col + (a,))

    def vein(P, kf, t, ang, length, w=2.0, depth=0):
        x, y = part_uv(P, kf, t)
        pts = [(x, y)]
        for _ in range(int(length / 5)):
            ang += rng.uniform(-0.45, 0.45)
            x += math.cos(ang) * 5; y += math.sin(ang) * 5
            pts.append((x, y))
            if depth < 2 and rng.random() < 0.12:
                bx, by = x, y
                sub = [(bx, by)]
                a2 = ang + rng.choice((-1, 1)) * rng.uniform(0.5, 1.1)
                for _ in range(int(length * 0.35 / 5)):
                    a2 += rng.uniform(-0.4, 0.4); bx += math.cos(a2) * 5; by += math.sin(a2) * 5; sub.append((bx, by))
                line(sub, VEIN, w * 0.7, 120)
        line(pts, VEIN, w, 150)

    # ---------------- torso: ribs that run past the waist, a split sternum, knots, tendon cords, spine, blades
    T = part_by('torso')
    for i in range(11):
        z = 2.04 - i * 0.042
        t = ring_t_at(T, z)
        span = 0.20 - max(0, i - 5) * 0.022
        for sgn in (-1, 1):
            pts, hi = [], []
            for j in range(9):
                f = j / 8
                kf = 0.5 + sgn * (0.02 + span * f)
                tt = t + 0.035 * f * f
                pts.append(part_uv(T, kf, tt))
                hi.append(part_uv(T, kf, tt - 0.010))
            line(hi, (250, 251, 246), 4, 120)
            line(pts, (120, 126, 142), 4, 150)
    # sternum, splitting in two below the chest
    top, mid, low = ring_t_at(T, 2.10), ring_t_at(T, 1.90), ring_t_at(T, 1.74)
    line([part_uv(T, 0.5, top), part_uv(T, 0.5, mid)], (96, 100, 116), 5, 150)
    for sgn in (-1, 1):
        line([part_uv(T, 0.5, mid), part_uv(T, 0.5 + sgn * 0.035, low)], (96, 100, 116), 5, 140)
    # knots between the ribs
    for kf, z, r in [(0.44, 1.86, 9), (0.57, 1.83, 7), (0.47, 1.76, 7), (0.60, 1.74, 6), (0.40, 1.80, 6)]:
        c = part_uv(T, kf, ring_t_at(T, z))
        ellipse((c[0] + 2, c[1] + 3), r, r * 0.8, (60, 64, 82), 90)
        ellipse((c[0] - 2, c[1] - 2), r * 0.55, r * 0.45, (250, 251, 246), 150)
    # tendon cords lashing across the ribs
    for sgn in (-1, 1):
        pts = [part_uv(T, 0.5 + sgn * 0.20 * (1 - f) - sgn * 0.15 * f, ring_t_at(T, 2.00 - 0.30 * f)) for f in np.linspace(0, 1, 12)]
        line(pts, (248, 249, 243), 6, 140)
        line([(x + 2, y + 3) for x, y in pts], (90, 94, 110), 2, 110)
    # pelvis lines and a smooth, featureless groin
    for sgn in (-1, 1):
        line([part_uv(T, 0.5 + sgn * 0.16, ring_t_at(T, 1.50)), part_uv(T, 0.5 + sgn * 0.05, ring_t_at(T, 1.36))], (110, 114, 128), 4, 110)
    c = part_uv(T, 0.5, ring_t_at(T, 1.33))
    ellipse(c, 26, 14, (246, 247, 242), 90)
    # spine bumps on the back (the seam runs down the back centre: paint both edges)
    for i in range(20):
        t = ring_t_at(T, 2.12 - i * 0.034)
        for kf in (0.005, 0.995):
            c = part_uv(T, kf, t)
            ellipse((c[0], c[1] + 3), 6, 5, (70, 74, 90), 110)
            ellipse((c[0], c[1] - 1), 4.5, 3.5, (250, 251, 246), 170)
    # shoulder blades
    for kf in (0.13, 0.87):
        a = part_uv(T, kf - 0.05, ring_t_at(T, 2.08)); b = part_uv(T, kf + 0.05, ring_t_at(T, 2.08)); c = part_uv(T, kf, ring_t_at(T, 1.92))
        line([a, b, c, a], (96, 100, 116), 4, 120)
    # back ribs, fainter
    for i in range(8):
        t = ring_t_at(T, 2.0 - i * 0.045)
        for sgn in (-1, 1):
            line([part_uv(T, 0.5 + sgn * (0.5 - 0.03 - 0.16 * f), t + 0.02 * f) for f in np.linspace(0, 1, 7)], (130, 136, 150), 3, 90)
    # clavicles and stretch marks at the shoulders and hips
    for sgn in (-1, 1):
        line([part_uv(T, 0.5 + sgn * (0.03 + 0.2 * f), ring_t_at(T, 2.13) - 0.02 * f) for f in np.linspace(0, 1, 6)], (98, 102, 118), 5, 120)
        for j in range(5):
            a = part_uv(T, 0.5 + sgn * (0.23 + j * 0.012), ring_t_at(T, 2.11)); line([a, (a[0] + 3, a[1] + 10)], (252, 252, 248), 2, 170)
            a = part_uv(T, 0.5 + sgn * (0.26 + j * 0.01), ring_t_at(T, 1.46)); line([a, (a[0] + 2, a[1] + 12)], (252, 252, 248), 2, 160)
    for kf, z, ang in [(0.3, 1.95, 1.4), (0.7, 1.92, 1.7), (0.25, 1.70, 1.5), (0.78, 1.66, 1.6), (0.36, 1.50, 1.9)]:
        vein(T, kf, ring_t_at(T, z), ang, 70)

    # ---------------- head: a relaxed, blank face
    Hd = part_by('head')
    def hz(dz):  # ring parameter for a height relative to the head centre (rings run chin → crown)
        zs = [r['c'].z - HC.z for r in Hd.rings]
        for i in range(len(zs) - 1):
            if zs[i] <= dz <= zs[i + 1] and zs[i + 1] != zs[i]:
                return Hd.v_of[i] + (Hd.v_of[i + 1] - Hd.v_of[i]) * (dz - zs[i]) / (zs[i + 1] - zs[i])
        return Hd.v_of[4]
    eye_t = hz(0.022)
    for sgn in (-1, 1):
        c = part_uv(Hd, 0.5 + sgn * 0.085, eye_t)
        ellipse(c, 30, 20, (80, 84, 100), 70)          # soft socket shadow
        ellipse(c, 20, 13, (70, 74, 92), 70)
        # relaxed, half-lowered lids over milky eyes
        ellipse((c[0], c[1] + 2), 13, 4.5, (232, 234, 228), 255)
        ellipse((c[0], c[1] + 2), 6, 3, (205, 210, 208), 200)
        d.rectangle([c[0] - 14, c[1] - 6, c[0] + 14, c[1] + 0.5], fill=(206, 209, 203, 255))   # upper lid, lowered
        line([(c[0] - 14, c[1] + 0.5), (c[0], c[1] - 1), (c[0] + 14, c[1] + 0.5)], (40, 40, 48), 3, 230)
        line([(c[0] - 10, c[1] + 8), (c[0] + 10, c[1] + 8)], (120, 124, 138), 2, 110)
        # sunken cheeks and temples
        ch = part_uv(Hd, 0.5 + sgn * 0.13, hz(-0.06))
        ellipse(ch, 18, 34, (78, 82, 100), 60)
        tp = part_uv(Hd, 0.5 + sgn * 0.17, hz(0.06))
        ellipse(tp, 16, 26, (90, 94, 110), 45)
        hi = part_uv(Hd, 0.5 + sgn * 0.12, hz(-0.012))
        line([(hi[0] - 14, hi[1]), (hi[0] + 14, hi[1] - 3)], (252, 252, 248), 4, 110)   # cheekbone
    # shrunken nose
    n = part_uv(Hd, 0.5, hz(-0.012))
    for sgn in (-1, 1):
        ellipse((n[0] + sgn * 6, n[1] + 6), 2.5, 2, (40, 40, 48), 200)
    line([part_uv(Hd, 0.5, hz(0.02)), (n[0], n[1] - 2)], (150, 154, 166), 2, 90)
    # the mouth: a thin, slightly parted line on the closed slit. The slit's own faces are painted dark inside.
    m_lo = Hd.v_of[3]; m_hi = Hd.v_of[4]
    a = part_uv(Hd, 0.27, m_lo); b = part_uv(Hd, 0.73, m_hi)
    d.rectangle([a[0], a[1] - 3, b[0], b[1] + 3], fill=(36, 22, 28, 255))           # inside of the mouth
    lip = part_uv(Hd, 0.5, m_lo)
    line([(lip[0] - 30, lip[1] - 3), (lip[0], lip[1] - 2), (lip[0] + 30, lip[1] - 3)], (44, 30, 36), 9, 235)
    line([(lip[0] - 22, lip[1] + 9), (lip[0] + 22, lip[1] + 9)], (246, 247, 242), 3, 100)
    for kf, dz, ang in [(0.29, 0.07, -2.0), (0.71, 0.07, -1.1), (0.25, 0.0, 1.8), (0.75, 0.0, 1.3), (0.4, 0.12, -1.6), (0.6, 0.12, -1.5)]:
        vein(Hd, kf, hz(dz), ang, 45, 2.0)

    # ---------------- neck
    Nk = part_by('neck')
    for kf, ang in [(0.35, -1.6), (0.62, -1.5), (0.5, -1.4)]:
        vein(Nk, kf, 0.9, ang, 40, 2.2)
    for kf in (0.42, 0.58):
        line([part_uv(Nk, kf, 0.1), part_uv(Nk, kf + (0.04 if kf > 0.5 else -0.04), 0.9)], (120, 124, 140), 4, 90)

    # ---------------- arms, hands, fingers
    for S in 'LR':
        A = part_by('arm.' + S)
        for t, kf, ang in [(0.15, 0.55, 1.6), (0.42, 0.62, 1.5), (0.62, 0.45, 1.6), (0.25, 0.3, 1.5), (0.72, 0.7, 1.4)]:
            vein(A, kf, t, ang, 80, 2.0)
        for t in (A.v_of[5], A.v_of[9]):                     # knotted elbow and wrist shading
            for kf in np.linspace(0, 1, 7):
                c = part_uv(A, kf, t)
                ellipse(c, 10, 6, (250, 251, 246), 90)
        for j in range(5):                                   # tendon lines down the forearm
            pts = [part_uv(A, 0.30 + j * 0.1, A.v_of[6] + (A.v_of[9] - A.v_of[6]) * f) for f in np.linspace(0, 1, 6)]
            line(pts, (120, 126, 142), 2, 100)
        for j in range(4):                                   # stretch marks at the shoulder
            a = part_uv(A, 0.35 + j * 0.08, A.v_of[1]); line([a, (a[0] + 2, a[1] + 14)], (252, 252, 248), 2, 160)
        # grime and dried blood on the hand
        for _ in range(24):
            c = part_uv(A, rng.random(), rng.uniform(A.v_of[10], 1.0))
            ellipse(c, rng.uniform(2, 6), rng.uniform(2, 5), (92, 48, 44), rng.randint(40, 110))
    for F in FINGER_PARTS:
        u0, v0, u1, v1 = F.rect
        for i, t in enumerate(F.v_of):
            if 0 < i < len(F.v_of) - 1:
                c = part_uv(F, 0.5, t); line([(to_px(u0, 0)[0], c[1]), (to_px(u1, 0)[0], c[1])], (140, 144, 156), 3, 120)
        # thickened, hooked nails over the last segment
        a = to_px(u0, v1 - (v1 - v0) * F.v_of[-3])
        b = to_px(u1, v0)
        d.rectangle([a[0], a[1], b[0], b[1]], fill=(74, 68, 54, 235))
        for _ in range(6):                                   # blood worked into the fingertips
            c = part_uv(F, rng.random(), rng.uniform(0.55, 0.9))
            ellipse(c, 3, 4, (96, 42, 38), rng.randint(60, 140))

    # ---------------- legs and feet: grime gathers low
    for S in 'LR':
        Lg = part_by('leg.' + S)
        for t, kf, ang in [(0.1, 0.5, 1.6), (0.2, 0.35, 1.5), (0.55, 0.62, 1.5), (0.3, 0.75, 1.7)]:
            vein(Lg, kf, t, ang, 90, 2.2)
        c = part_uv(Lg, 0.5, Lg.v_of[4]); ellipse(c, 14, 12, (250, 251, 246), 120)   # kneecap
        for j in range(5):
            a = part_uv(Lg, 0.2 + j * 0.04, 0.05); line([a, (a[0] + 2, a[1] + 14)], (252, 252, 248), 2, 150)
        for _ in range(90):
            t = rng.uniform(0.55, 1.0) ** 0.6
            c = part_uv(Lg, rng.random(), t)
            ellipse(c, rng.uniform(1.5, 5), rng.uniform(1.5, 4), (88, 82, 70), int(40 + 120 * t))
        Ft = part_by('foot.' + S)
        u0, v0, u1, v1 = Ft.rect
        a, b = to_px(u0, v1), to_px(u1, v0)
        for _ in range(140):
            ellipse((rng.uniform(a[0], b[0]), rng.uniform(a[1], b[1])), rng.uniform(2, 6), rng.uniform(2, 5), (82, 76, 64), rng.randint(60, 160))
        for j, t in enumerate(Ft.v_of[3:5]):                  # toe creases and dark nails
            for kf in (0.35, 0.45, 0.55, 0.65):
                ellipse(part_uv(Ft, kf, Ft.v_of[-2]), 4, 3, (74, 68, 54), 200)

    img = Image.alpha_composite(img.convert('RGBA'), ov.filter(ImageFilter.GaussianBlur(0.9))).convert('RGB')
    return img

# ----------------------------------------------------------------------------------------------------------------
# Animations, in armature axes: X = the creature's left, -Y = its front, Z = up.
# A pose is {bone: (rx, ry, rz) degrees about armature axes, applied down the chain}, plus 'root': (x, y, z) metres.
# +X rotation swings a hanging limb backward and nods the head forward. +Z turns toward the creature's left.
# ----------------------------------------------------------------------------------------------------------------
def ease(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def S(x): return math.sin(x)
TAU = math.pi * 2

def hang():
    """the rest attitude: soft knees, rolled shoulders, fingers loosely curled"""
    p = {'thigh.L': (-4, 0, 0), 'thigh.R': (-4, 0, 0), 'shin.L': (8, 0, 0), 'shin.R': (8, 0, 0),
         'foot.L': (-4, 0, 0), 'foot.R': (-4, 0, 0), 'root': (0, 0, -0.012)}
    for s, X in ((1, 'L'), (-1, 'R')):
        for i in range(4):
            p['finger%d_1.%s' % (i, X)] = (0, s * 4, 0)
            p['finger%d_2.%s' % (i, X)] = (0, s * 6, 0)
            p['finger%d_3.%s' % (i, X)] = (0, s * 8, 0)
    return p

def merge(*ps):
    out = {}
    for p in ps:
        for k, v in p.items():
            if k in out:
                out[k] = tuple(a + b for a, b in zip(out[k], v))
            else:
                out[k] = tuple(v)
    return out

def idle_still(t):
    # stiller than a person can stand: only a slow rise of the torso, and something shifting under the skin
    b = S(TAU * t / 5.0)
    shift = 0.9 * S(TAU * t / 3.1) * max(0.0, S(TAU * t / 7.3))
    return merge(hang(), {'chest': (-0.5 * b, 0, 0), 'spine_mid': (0, shift, 0.6 * shift), 'head': (0.5 * b, 0, 0)})

def walk_pursuit(t, cyc=1.6):
    # a steady, placed walk: heel to toe, weight fully over before the next step; arms still, head locked level
    ph = TAU * t / cyc
    p = hang()
    for s, X, off in ((1, 'L', 0.0), (-1, 'R', math.pi)):
        a = ph + off
        swing = -16 * S(a)                                   # forward is negative X
        lift = max(0.0, S(a)) ** 1.2                          # knee bends on the swing
        p['thigh.' + X] = (swing - 4, 0, 0)
        p['shin.' + X] = (8 + 26 * lift + 3 * max(0.0, -S(a)), 0, 0)
        p['foot.' + X] = (-4 - 8 * lift + 10 * max(0.0, math.cos(a)) * (1 if S(a) < 0 else 0), 0, 0)
        p['upperarm.' + X] = (2.5 * S(a), 0, 0)              # arms barely move
    bob = 0.018 * math.cos(2 * ph)
    p['root'] = (0.010 * S(ph), 0, -0.012 - 0.012 + bob)
    p['hips'] = (0, 0, 3 * S(ph))
    p['chest'] = (2, 0, -3 * S(ph))                          # shoulders counter the hips
    p['neck'] = (-1, 0, 0)
    p['head'] = (0, 0, 0)                                    # the chain cancels out: the head stays on target
    return p

def scan(t):
    # stops in the doorway; the head turns slowly, holds, turns the other way. The body does not move.
    k = [(0, 0), (0.6, 0), (1.6, 42), (2.4, 42), (3.6, -38), (4.4, -38), (5.4, 0), (6.0, 0)]
    for (t0, a0), (t1, a1) in zip(k, k[1:]):
        if t0 <= t <= t1:
            yaw = a0 + (a1 - a0) * ease((t - t0) / (t1 - t0 + 1e-9))
            break
    else:
        yaw = 0
    return merge(hang(), {'neck': (0, 0, yaw * 0.35), 'head': (0, 0, yaw * 0.65)})

def turn_staged(t):
    # head first, a pause, then the shoulders, then the hips: a decision being made
    head = 70 * ease(t / 0.7)
    chest = 45 * ease((t - 1.1) / 0.8)
    hips = 70 * ease((t - 1.9) / 0.9)
    p = hang()
    p['hips'] = (0, 0, hips)
    p['spine'] = (0, 0, max(0.0, chest - hips) * 0.5)
    p['chest'] = (0, 0, max(0.0, chest - hips) * 0.5)
    p['neck'] = (0, 0, (head - max(chest, hips)) * 0.4)
    p['head'] = (0, 0, (head - max(chest, hips)) * 0.6)
    p['thigh.R'] = (-4 - 10 * S(math.pi * ease((t - 1.9) / 0.9)), 0, 0)
    return p

def reach_grab(t):
    # one exact, unhurried reach; quick only over the last stretch. Then the fingers close.
    slow = ease(t / 1.1) * 0.72
    fast = ease((t - 1.1) / 0.22) * 0.28
    r = slow + fast
    close = ease((t - 1.34) / 0.18)
    p = hang()
    p['spine_mid'] = (8 * r, 0, -4 * r)
    p['chest'] = (6 * r, 0, -6 * r)
    p['head'] = (-12 * r, 0, 8 * r)                          # head stays level and on target
    p['shoulder.R'] = (0, 0, 8 * r)
    p['upperarm.R'] = (-82 * r, 0, -6 * r)
    p['forearm.R'] = (-8 * r, 0, 0)
    p['hand.R'] = (10 * r, 0, 0)
    for i in range(4):
        p['finger%d_1.R' % i] = (0, -4 + 10 * r - 30 * close, 0)
        p['finger%d_2.R' % i] = (0, -6 + 10 * r - 45 * close, 0)
        p['finger%d_3.R' % i] = (0, -8 + 12 * r - 45 * close, 0)
    p['thumb_1.R'] = (0, 0, 30 * close)
    return p

def jaw_open(t):
    # the face stays relaxed: the jaw just falls slack, far past a human's
    o = ease(t / 1.2)
    p = hang()
    p['jaw'] = (30 * o, 0, 0)
    p['head'] = (-6 * o, 0, 0)
    return p

def hit_absorb(t):
    # a pause and a steady reset; no flinch
    k = ease(t / 0.12) * (1 - ease((t - 0.25) / 0.9))
    p = hang()
    p['chest'] = (-7 * k, 0, 3 * k)
    p['spine_mid'] = (-3 * k, 0, 0)
    p['head'] = (8 * k, 0, -3 * k)                          # the head holds its line
    p['root'] = (0, 0.03 * k, -0.024)
    return p

ANIMS = {
    'idle_still': (6.0, idle_still, True),
    'walk_pursuit': (1.6, walk_pursuit, True),
    'scan': (6.0, scan, True),
    'turn_staged': (3.0, turn_staged, False),
    'reach_grab': (2.0, reach_grab, False),
    'jaw_open': (2.0, jaw_open, False),
    'hit_absorb': (1.6, hit_absorb, False),
}
FPS = 30

# ----------------------------------------------------------------------------------------------------------------
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS

    # armature
    arm_data = bpy.data.armatures.new('across_rig')
    arm = bpy.data.objects.new('across_rig', arm_data)
    scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for name, h, t, par in BONES:
        eb = arm_data.edit_bones.new(name)
        eb.head, eb.tail = h, t
        eb.roll = 0
        if par:
            eb.parent = arm_data.edit_bones[par]
            eb.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')

    # mesh
    me = build_mesh()
    obj = bpy.data.objects.new('across', me)
    scene.collection.objects.link(obj)
    for name, *_ in BONES:
        obj.vertex_groups.new(name=name)
    obj.parent = arm
    mod = obj.modifiers.new('rig', 'ARMATURE')
    mod.object = arm
    for poly in me.polygons:
        poly.use_smooth = True
    print('triangles:', sum(len(p.vertices) - 2 for p in me.polygons), 'vertices:', len(me.vertices))

    # albedo, then bake AO and object-space normals to light it
    albedo = paint()
    albedo.save(os.path.join(HERE, 'across_paint_%d.png' % TEX))
    mat = bpy.data.materials.new('across_skin')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
    obj.data.materials.append(mat)

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 64
    bake_node = nt.nodes.new('ShaderNodeTexImage')
    nt.nodes.active = bake_node
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    def bake(kind, **kw):
        im = bpy.data.images.new('bake_' + kind, TEX, TEX, float_buffer=True)
        bake_node.image = im
        bpy.ops.object.bake(type=kind, margin=6, use_clear=True, **kw)
        a = np.empty(TEX * TEX * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(TEX, TEX, 4)[::-1, :, :3]
        return a
    ao = bake('AO')[..., 0]
    nrm = bake('NORMAL', normal_space='OBJECT') * 2 - 1
    L = np.array([-0.45, -0.55, 0.70]); L /= np.linalg.norm(L)
    lam = np.clip((nrm * L).sum(-1), 0, 1)
    top = np.clip(nrm[..., 2], -1, 1) * 0.5 + 0.5
    light = 0.50 + 0.50 * lam + 0.10 * top
    shade = light * (0.45 + 0.55 * ao)
    shade = np.clip(shade, 0.25, 1.15)
    base = np.asarray(albedo, np.float32) / 255.0
    cool = np.array([0.93, 0.95, 1.04])                      # shadows go cold and blue-grey
    lit = base * shade[..., None] * (cool + (1 - cool) * np.clip(shade, 0, 1)[..., None])
    final = Image.fromarray(np.clip(lit * 255, 0, 255).astype(np.uint8))
    final.save(os.path.join(HERE, 'across_lit_%d.png' % TEX))
    small = final.resize((TEX_OUT, TEX_OUT), Image.LANCZOS)
    tex_path = os.path.join(HERE, 'across_albedo.png')
    small.save(tex_path)

    # final material: the lit texture, sampled softly
    nt.nodes.remove(bake_node)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(tex_path)
    tex.image.pack()
    tex.interpolation = 'Linear'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])

    # animations
    arm.animation_data_create()
    pb = arm.pose.bones
    rest = {b.name: arm_data.bones[b.name].matrix_local.to_3x3() for b in pb}
    for b in pb:
        b.rotation_mode = 'QUATERNION'
    actions = []
    for an, (dur, fn, loop) in ANIMS.items():
        act = bpy.data.actions.new(an)
        arm.animation_data.action = act
        n = int(round(dur * FPS))
        for f in range(n + 1):
            t = f / FPS
            pose = fn(0.0 if (loop and f == n) else t)
            for b in pb:
                M = rest[b.name]
                e = pose.get(b.name, (0, 0, 0))
                R = Euler([math.radians(x) for x in e], 'XYZ').to_matrix()
                b.rotation_quaternion = (M.inverted() @ R @ M).to_quaternion()
                b.keyframe_insert('rotation_quaternion', frame=f + 1)
            rp = Vector(pose.get('root', (0, 0, 0)))
            pb['hips'].location = rest['hips'].inverted() @ rp
            pb['hips'].keyframe_insert('location', frame=f + 1)
        act.use_fake_user = True
        track = arm.animation_data.nla_tracks.new()
        track.name = an
        strip = track.strips.new(an, 1, act)
        track.mute = True
        actions.append(act)
        arm.animation_data.action = None
    # leave the rig in its rest attitude
    for b in pb:
        b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'across.blend'))
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'across.glb'), export_format='GLB', export_yup=True,
                              export_skins=True, export_animations=True, export_animation_mode='ACTIONS',
                              export_image_format='AUTO', export_apply=False)
    print('animations:', [a.name for a in actions])

if __name__ == '__main__':
    main()
