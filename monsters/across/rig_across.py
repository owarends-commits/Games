"""The ACROSS rig: the 51-bone skeleton and the keyframed animations, shared by every model version.

Coordinates: metres, +Z up, the creature faces -Y, +X is its left (Blender's axes; glTF export turns them +Y up).
A pose is {bone: (rx, ry, rz) degrees about these armature axes, applied down the chain} plus 'root': (x, y, z) metres.
+X rotation swings a hanging limb backward and nods the head forward. +Z turns toward the creature's left.
"""
import math
import bpy  # noqa: F401  (loads mathutils)
from mathutils import Vector

BONES = []   # (name, head, tail, parent)

from sculpt_across import arm_xf    # v0.3: shortened arms, shared with the sculpt and the hitboxes

def bone(name, head, tail, parent=None):
    BONES.append((name, Vector(tuple(arm_xf(head, name))), Vector(tuple(arm_xf(tail, name))), parent))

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
# animations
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
