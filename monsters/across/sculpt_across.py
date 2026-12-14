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
VOX = 0.002
rng = np.random.default_rng(11)

# ----------------------------------------------------------------------------------------------------------------
# primitives
# ----------------------------------------------------------------------------------------------------------------
PRIMS = []      # dicts: kind, params, op ('add'|'sub'), k (blend radius), bone, tag, bound (centre, radius)

def V(*a):
    return np.array(a, dtype=np.float64)

def cone(a, b, ra, rb=None, bone='hips', k=0.010, op='add', tag='skin'):
    rb = ra if rb is None else rb
    a, b = V(*a), V(*b)
    c = (a + b) / 2
    PRIMS.append(dict(kind='cone', a=a, b=b, ra=ra, rb=rb, op=op, k=k, bone=bone, tag=tag,
                      bc=c, br=np.linalg.norm(b - a) / 2 + max(ra, rb)))

def chain(pts, radii, bone, k=0.008, op='add', tag='skin'):
    bones = bone if isinstance(bone, (list, tuple)) else [bone] * (len(pts) - 1)
    for i in range(len(pts) - 1):
        cone(pts[i], pts[i + 1], radii[i], radii[i + 1], bones[i], k, op, tag)

def ell(c, r, bone='hips', k=0.010, op='add', tag='skin', rot=None):
    c = V(*c); r = V(*r)
    R = np.eye(3) if rot is None else rot
    PRIMS.append(dict(kind='ell', c=c, r=r, R=R, op=op, k=k, bone=bone, tag=tag, bc=c, br=float(r.max())))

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
def build_body():
    PRIMS.clear()
    # ------------------------------------------------ torso: ribcage barrel, caved-in belly, pelvis
    ell((0, -0.010, 1.925), (0.128, 0.098, 0.205), 'spine_mid', 0.03)
    ell((0, -0.015, 2.060), (0.150, 0.082, 0.070), 'chest', 0.03)
    cone((0, 0.030, 1.50), (0, 0.022, 1.78), 0.050, 0.056, 'spine', 0.05)             # the column the belly hangs on
    ell((0, -0.004, 1.610), (0.058, 0.052, 0.085), 'spine', 0.05)
    ell((0, -0.112, 1.660), (0.085, 0.058, 0.100), 'spine', 0.035, 'sub')               # hollowed stomach
    ell((0, 0.000, 1.430), (0.100, 0.082, 0.085), 'hips', 0.05)
    ell((0, -0.030, 1.345), (0.058, 0.055, 0.050), 'hips', 0.025)                       # smooth, featureless groin
    for s in (-1, 1):
        ell((s * 0.050, -0.012, 1.560), (0.024, 0.040, 0.110), 'spine', 0.030, tag='muscle', rot=rot_y(s * 10))   # obliques, pulled thin
        cone((s * 0.020, -0.060, 1.750), (s * 0.024, -0.072, 1.440), 0.010, 0.012, 'spine', 0.014, tag='cord')   # rectus strands
        for k in range(4):
            z = 1.92 - k * 0.045
            cone((s * 0.112, -0.050, z + 0.02), (s * 0.128, 0.000, z - 0.01), 0.008, 0.006, 'spine_mid', 0.010, tag='muscle')  # serratus
    for s in (-1, 1):
        ell((s * 0.052, 0.058, 1.385), (0.050, 0.040, 0.065), 'hips', 0.025)            # wasted buttocks
        chain([(s * 0.074, -0.066, 1.462), (s * 0.090, -0.025, 1.495), (s * 0.080, 0.028, 1.505), (s * 0.042, 0.060, 1.490)],
              [0.006, 0.007, 0.007, 0.006], 'hips', 0.022, tag='bone')                  # iliac crest
    # ribs: eleven pairs; the lower ones stop short of the front (the costal arch)
    for i in range(11):
        zs = 2.075 - i * 0.041
        drop = 0.085 + 0.004 * i
        end = 0.10 if i < 7 else 0.10 + (i - 6) * 0.22
        bone = 'chest' if zs > 1.95 else ('spine_mid' if zs > 1.76 else 'spine')
        for s in (-1, 1):
            pts, rads = [], []
            for j in range(8):
                f = j / 7
                phi = math.pi - (math.pi - end) * f                       # pi = spine, 0 = sternum
                z = zs - drop * f
                zz = max(-0.999, min(0.999, (z - 1.925) / 0.215))
                a = 0.128 * math.sqrt(1 - zz * zz) + 0.008
                b = 0.098 * math.sqrt(1 - zz * zz) + 0.008
                pts.append((s * a * math.sin(phi), -0.010 - b * math.cos(phi), z))
                rads.append(0.0085 - 0.002 * f)
            chain(pts, rads, bone, 0.010, tag='bone')
    # sternum, splitting in two at the bottom
    cone((0, -0.108, 2.085), (0, -0.112, 1.900), 0.013, 0.011, 'chest', 0.012, tag='bone')
    for s in (-1, 1):
        cone((0, -0.112, 1.900), (s * 0.024, -0.110, 1.795), 0.010, 0.006, 'spine_mid', 0.010, tag='bone')
    # knots pressing out between the ribs
    for (x, z, r) in [(-0.045, 1.865, 0.011), (0.052, 1.840, 0.009), (-0.025, 1.790, 0.008), (0.068, 1.775, 0.007), (-0.070, 1.815, 0.008)]:
        zz = (z - 1.925) / 0.215
        y = -0.010 - 0.098 * math.sqrt(1 - zz * zz) * math.cos(math.asin(min(0.99, abs(x) / 0.13)))
        ell((x, y - 0.004, z), (r, r * 0.8, r * 1.1), 'spine_mid', 0.008, tag='knot')
    # tendon cords lashing the torso together
    for s in (-1, 1):
        pts = []
        for f in np.linspace(0, 1, 7):
            x = s * (0.125 - 0.22 * f)
            z = 2.00 - 0.29 * f
            zz = max(-0.99, min(0.99, (z - 1.925) / 0.215))
            b = 0.098 * math.sqrt(1 - zz * zz) + 0.012
            ax = min(0.99, abs(x) / (0.128 * math.sqrt(1 - zz * zz) + 0.02))
            pts.append((x, -0.010 - b * math.sqrt(1 - ax * ax), z))
        chain(pts, [0.0038] * 7, 'spine_mid', 0.010, tag='cord')
    # spine: vertebrae pushed out down the back
    for i in range(22):
        z = 2.14 - i * 0.032
        zz = max(-0.99, min(0.99, (z - 1.925) / 0.215))
        y = (-0.010 + 0.098 * math.sqrt(1 - zz * zz) + 0.004) if z > 1.73 else 0.072 + 0.01 * math.sin((z - 1.5) * 9)
        bone = 'chest' if z > 1.95 else ('spine_mid' if z > 1.76 else ('spine' if z > 1.55 else 'hips'))
        ell((0, y, z), (0.010, 0.011, 0.012), bone, 0.007, tag='bone')
    # shoulder blades
    for s in (-1, 1):
        ell((s * 0.082, 0.072, 1.995), (0.052, 0.014, 0.070), 'chest', 0.015, rot=rot_y(s * 12))
        chain([(s * 0.045, 0.088, 2.035), (s * 0.120, 0.078, 2.065), (s * 0.170, 0.040, 2.090)], [0.007, 0.008, 0.010], 'chest', 0.008, tag='bone')
        cone((s * 0.120, 0.080, 1.940), (s * 0.068, 0.084, 1.930), 0.006, 0.005, 'chest', 0.006, tag='bone')
        # clavicles, with hollows above and below
        chain([(s * 0.022, -0.104, 2.105), (s * 0.075, -0.112, 2.118), (s * 0.130, -0.090, 2.125), (s * 0.180, -0.040, 2.115)],
              [0.010, 0.009, 0.009, 0.011], 'chest', 0.009, tag='bone')
        ell((s * 0.078, -0.080, 2.150), (0.040, 0.030, 0.022), 'chest', 0.012, 'sub')
        ell((s * 0.090, -0.098, 2.075), (0.045, 0.012, 0.022), 'chest', 0.012, 'sub')
        ell((s * 0.072, -0.080, 2.015), (0.055, 0.022, 0.045), 'chest', 0.03)          # wasted pectoral
        ell((s * 0.085, 0.020, 2.125), (0.080, 0.040, 0.026), 'chest', 0.03, rot=rot_y(-s * 14))   # trapezius
        ell((s * 0.185, -0.035, 2.105), (0.020, 0.022, 0.018), 'shoulder.' + ('L' if s > 0 else 'R'), 0.010, tag='bone')  # acromion
    # ------------------------------------------------ neck, pushed forward
    cone((0, -0.030, 2.100), (0, -0.090, 2.340), 0.040, 0.034, 'neck', 0.02)
    cone((0, -0.080, 2.120), (0, -0.120, 2.290), 0.012, 0.011, 'neck', 0.01, tag='cord')         # trachea
    for s in (-1, 1):
        cone((s * 0.050, -0.090, 2.385), (s * 0.016, -0.106, 2.110), 0.011, 0.009, 'neck', 0.008, tag='cord')   # SCM
        cone((s * 0.020, -0.004, 2.120), (s * 0.020, -0.070, 2.360), 0.012, 0.010, 'neck', 0.010, tag='cord')
    # ------------------------------------------------ head: a long skull, skin shrunk onto it, a relaxed face
    HC = V(0, -0.115, 2.425)
    def H(x, y, z): return tuple(HC + V(x, y, z))
    ell(H(0, 0.012, 0.045), (0.071, 0.097, 0.097), 'head', 0.02)                         # cranium
    ell(H(0, -0.036, -0.005), (0.052, 0.062, 0.060), 'head', 0.055)                      # face
    ell(H(0, -0.056, -0.068), (0.036, 0.046, 0.045), 'jaw', 0.03)                         # narrow lower face
    for s in (-1, 1):
        chain([H(s * 0.052, -0.008, -0.035), H(s * 0.046, -0.022, -0.095), H(s * 0.022, -0.070, -0.118), H(0, -0.084, -0.117)],
              [0.008, 0.009, 0.008, 0.008], 'jaw', 0.016, tag='bone')                   # mandible
        chain([H(s * 0.054, -0.010, -0.010), H(s * 0.052, -0.050, -0.004), H(s * 0.040, -0.080, -0.008)],
              [0.004, 0.007, 0.006], 'head', 0.018, tag='bone')                         # cheekbone and arch
        ell(H(s * 0.076, -0.018, 0.040), (0.016, 0.030, 0.030), 'head', 0.028, 'sub')   # temple hollow
        ell(H(s * 0.052, -0.083, -0.058), (0.024, 0.030, 0.034), 'head', 0.018, 'sub')  # sunken cheek
        ell(H(s * 0.033, -0.094, 0.020), (0.022, 0.022, 0.019), 'head', 0.014, 'sub')   # deep eye socket
        ell(H(s * 0.033, -0.073, 0.018), (0.0135, 0.0135, 0.0135), 'head', 0.002, tag='eye')
        ell(H(s * 0.033, -0.077, 0.025), (0.0185, 0.0125, 0.0105), 'head', 0.004, tag='lid', rot=rot_x(-12))  # lowered lid
        cone(H(s * 0.025, -0.084, 0.006), H(s * 0.041, -0.081, 0.007), 0.0025, 0.0025, 'head', 0.008)       # lower lid
        cone(H(s * 0.014, -0.091, 0.042), H(s * 0.046, -0.082, 0.044), 0.004, 0.0035, 'head', 0.022, tag='bone')  # brow bone, hairless
        ell(H(s * 0.064, 0.000, -0.010), (0.008, 0.015, 0.022), 'head', 0.006)                               # small shrunken ears
        ell(H(s * 0.071, -0.002, -0.010), (0.004, 0.010, 0.015), 'head', 0.004, 'sub')
        ell(H(s * 0.007, -0.106, -0.029), (0.0045, 0.0045, 0.004), 'head', 0.003, 'sub')                    # nostril
    ell(H(0, -0.082, -0.114), (0.018, 0.013, 0.015), 'jaw', 0.016, tag='bone')           # chin
    cone(H(0, -0.094, 0.030), H(0, -0.103, -0.012), 0.005, 0.007, 'head', 0.012)       # shrunken nose
    ell(H(0, -0.103, -0.019), (0.010, 0.007, 0.0075), 'head', 0.012)
    cone(H(-0.017, -0.099, -0.050), H(0.017, -0.099, -0.050), 0.0032, 0.0032, 'head', 0.014, tag='lip')   # thin lips
    cone(H(-0.016, -0.097, -0.060), H(0.016, -0.097, -0.060), 0.0038, 0.0038, 'jaw', 0.014, tag='lip')
    cone(H(-0.021, -0.104, -0.0552), H(0.021, -0.104, -0.0552), 0.0018, 0.0018, 'head', 0.004, 'sub')     # relaxed, barely parted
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
def build_trousers():
    """work trousers that now end at mid-shin: a loose shell, split at the outer seam, torn at the hem"""
    PRIMS.clear()
    ell((0, -0.005, 1.480), (0.112, 0.092, 0.090), 'hips', 0.03)
    ell((0, 0.000, 1.420), (0.108, 0.094, 0.080), 'hips', 0.03)
    for s, S in ((1, 'L'), (-1, 'R')):
        cone((s * 0.072, 0.000, 1.400), (s * 0.090, -0.020, 0.770), 0.060, 0.050, 'thigh.' + S, 0.03)
        cone((s * 0.090, -0.020, 0.770), (s * 0.088, -0.004, 0.360), 0.050, 0.046, 'shin.' + S, 0.03)
        ell((s * 0.090, -0.050, 0.760), (0.040, 0.020, 0.045), 'shin.' + S, 0.03)              # baggy at the knee
    return PRIMS

def build_shirt():
    """a shirt stretched until it split: rides up over the ribs, sleeves stop above the elbow"""
    PRIMS.clear()
    ell((0, -0.012, 1.960), (0.146, 0.114, 0.180), 'spine_mid', 0.03)
    ell((0, -0.018, 2.080), (0.178, 0.098, 0.070), 'chest', 0.03)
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
def sdf(P, prims, base=1.0):
    d = np.full(len(P), base, dtype=np.float64)
    for pr in prims:
        di = sd_prim(P, pr)
        d = smin(d, di, pr['k']) if pr['op'] == 'add' else ssub(d, di, pr['k'])
    return d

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

def vein_curves(v, tags, seed=5):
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
    idx = r.choice(len(v), size=150, replace=False, p=w / w.sum())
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

SKIN = np.array([0.79, 0.80, 0.775])
VEIN = np.array([0.40, 0.38, 0.58])

def body_detail(v, f, prims):
    """displace veins and leathery skin into the surface; colour every vertex"""
    from scipy.spatial import cKDTree
    n = vertex_normals(v, f)
    owner, bones, bd = nearest_prims(v, prims)
    tags = np.array([prims[i]['tag'] for i in owner])
    # veins: raised, branching, blue-violet
    vp, vr = vein_curves(v, tags)
    vp = project_to_surface(vp, prims)
    dist, j = cKDTree(vp).query(v, distance_upper_bound=0.01)
    ok = np.isfinite(dist)
    rr = np.where(ok, vr[np.minimum(j, len(vr) - 1)], 1.0)
    vein = np.where(ok, np.clip(1 - dist / rr, 0, 1), 0.0) ** 0.8
    vein[np.isin(tags, ['eye', 'nail', 'lid', 'lip'])] = 0
    # leathery, fibrous skin: fine ridges stretched along the body, plus pores
    ridges = noise3(v * np.array([1.0, 1.0, 0.35]), [55, 110], [0.35, 0.18], 3)
    pores = noise3(v, [260], [0.12], 9)
    muscle = np.isin(tags, ['muscle', 'cord']).astype(float)
    fib = noise3(v * np.array([1, 1, 0.12]), [180], [0.25], 13) * muscle       # striated, stringy muscle
    disp = 0.0016 * vein + 0.0010 * ridges + 0.00035 * pores + 0.0008 * fib
    disp[np.isin(tags, ['eye', 'nail'])] = 0
    v2 = v + n * disp[:, None]
    # colour
    blot = noise3(v, [6, 13], [1.0, 0.6], 21)
    col = SKIN[None, :] + blot[:, None] * np.array([-0.020, -0.012, 0.020])
    col += noise3(v, [40], [1.0], 27)[:, None] * 0.012
    halo = np.where(ok, np.clip(1 - dist / (rr * 2.6), 0, 1), 0.0)                    # faint bruise-like spread around each vein
    col = col * (1 - 0.18 * halo[:, None]) + VEIN[None, :] * (0.18 * halo[:, None])
    col = col * (1 - 0.70 * vein[:, None]) + VEIN[None, :] * (0.70 * vein[:, None])
    col *= (1 + 0.05 * ridges)[:, None]                                                 # ridges catch a little tone
    stretch = np.clip(noise3(v * np.array([1, 1, 0.15]), [90], [1], 31) - 0.55, 0, 1) * 2.2
    zone = ((np.abs(v[:, 2] - 2.10) < 0.04) & (np.abs(v[:, 0]) > 0.16)) | ((np.abs(v[:, 2] - 1.46) < 0.05) & (np.abs(v[:, 0]) > 0.07))
    col = np.where(zone[:, None], col + stretch[:, None] * 0.06, col)               # pale stretch marks at shoulders and hips
    grime = np.clip((0.55 - v[:, 2]) / 0.55, 0, 1) ** 1.5 * (0.5 + 0.5 * noise3(v, [25], [1], 41))
    col = col * (1 - 0.45 * grime[:, None]) + np.array([0.33, 0.30, 0.25]) * (0.45 * grime[:, None])
    hand = (v[:, 2] < 0.95) & (v[:, 2] > 0.44) & (np.abs(v[:, 0]) > 0.19)
    blood = np.clip(noise3(v, [30, 70], [1, 0.5], 51) - 0.2, 0, 1) * hand * np.clip((0.80 - v[:, 2]) / 0.3, 0, 1)
    col = col * (1 - 0.7 * blood[:, None]) + np.array([0.34, 0.12, 0.10]) * (0.7 * blood[:, None])
    col[tags == 'nail'] = np.array([0.30, 0.27, 0.21])
    col[tags == 'eye'] = np.array([0.88, 0.90, 0.88])
    col[tags == 'lip'] = col[tags == 'lip'] * np.array([0.82, 0.78, 0.82])
    col[tags == 'lid'] = col[tags == 'lid'] * 0.96
    return v2, np.clip(col, 0, 1).astype(np.float32), owner, bones, bd

def cloth_detail(v, f, kind):
    n = vertex_normals(v, f)
    folds = noise3(v * np.array([1, 1, 0.3]), [18, 40], [1.0, 0.4], 61 if kind == 'trousers' else 67)
    weave = noise3(v, [400], [1.0], 71)
    v2 = v + n * (0.0025 * folds + 0.00015 * weave)[:, None]
    if kind == 'trousers':
        base = np.array([0.36, 0.34, 0.29])
    elif kind == 'shirt':
        base = np.array([0.56, 0.55, 0.51])
    elif kind == 'ring':
        base = np.array([0.62, 0.52, 0.30])
    else:
        base = np.array([0.80, 0.80, 0.76])
    col = base[None, :] * (1 + 0.06 * noise3(v, [12], [1], 73))[:, None]
    if kind in ('trousers', 'shirt'):
        dirt = np.clip(noise3(v, [9, 22], [1, 0.6], 79) - 0.3, 0, 1)
        col = col * (1 - 0.5 * dirt[:, None]) + np.array([0.22, 0.20, 0.16]) * (0.5 * dirt[:, None])
        blood = np.clip(noise3(v, [14, 35], [1, 0.5], 83 if kind == 'shirt' else 89) - 0.75, 0, 1) * 3
        col = col * (1 - 0.8 * blood[:, None]) + np.array([0.30, 0.09, 0.08]) * (0.8 * blood[:, None])
    return v2, np.clip(col, 0, 1).astype(np.float32)

def trousers_cut(P):
    """open the waist and the hems, the ragged split up the outer seam, and a few tears"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    rag = 0.015 * np.sin(np.arctan2(y, np.abs(x) - 0.09) * 9) + 0.01 * np.sin(np.arctan2(y, np.abs(x) - 0.09) * 23)
    hem = z < 0.40 + rag
    waist = z > 1.545
    crotch = (np.abs(x) < 0.03) & (z < 1.36) & (z > 0.3)
    seam = (np.abs(np.abs(x) - 0.150) < 0.010 + 0.006 * np.sin(z * 60)) & (z > 1.02) & (z < 1.24) & (y > -0.03) & (y < 0.02)
    tear = ((np.abs(x) - 0.09) ** 2 / 0.0005 + (y + 0.065) ** 2 / 0.0006 + (z - 0.62) ** 2 / 0.0012) < 1
    return hem | waist | crotch | seam | tear

def shirt_cut(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    hem = z < 1.80 + 0.012 * np.sin(x * 80) + 0.008 * np.sin(x * 190)
    sleeve = (np.abs(x) > 0.19) & (z < 1.71 + 0.01 * np.sin(y * 120))
    split = (np.abs(x) < 0.008 + np.clip((2.06 - z) * 0.09, 0, 0.03)) & (y < -0.05) & (z < 2.09)
    neck = z > 2.155
    hole1 = ((x - 0.075) ** 2 / 0.0006 + (z - 1.95) ** 2 / 0.0011 < 1) & (y < -0.05)
    hole2 = ((x + 0.115) ** 2 / 0.0004 + (z - 2.02) ** 2 / 0.0007 < 1) & (y > 0.02)
    arms = (np.abs(x) > 0.215) & (z < 2.02) & (z > 1.71)   # open sleeve ends: arm holes stay open inside
    return hem | sleeve | split | neck | hole1 | hole2

def build_all(out=os.path.join(HERE, 'across_sculpt.npz')):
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
    for kind, builder, cut, shell in (('trousers', build_trousers, trousers_cut, 0.0022), ('shirt', build_shirt, shirt_cut, 0.0020),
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
