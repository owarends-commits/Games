"""Prop kit: real low-poly 3D item meshes for Crossed (v2 items), written as static .glb files.

Shapes (all in metres, built at the origin, then placed with .at()):
  extrude(profile, depth, bevel)      a 2D outline (x, y) pushed out along Z, with chamfered edges
  lathe(points, segs, axis)            a turned shape from (radius, height) points, around X / Y / Z
  sweep(path, radius, sides)           a round bar bent along a 3D path (guards, wrenches, wire)
  box(w, h, d, bevel)                  a chamfered block
  card(w, h, ...)                      a flat sheet, optionally bent / crumpled (paper, photos)

Each Part holds one material. write_glb() packs parts as one node each (named), with textures embedded.
render_preview() is a tiny numpy rasteriser so models can be checked without Godot.
Conventions match data/items: +Y up, long items along X, the front (muzzle, blade tip) toward -X.
"""
import io, json, math, struct
import numpy as np
from PIL import Image

# ------------------------------------------------------------------ 2D helpers
def _area(p):
    p = np.asarray(p, float)
    return 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])

def _ccw(p):
    p = [tuple(map(float, q)) for q in p]
    if len(p) > 2 and p[0] == p[-1]: p = p[:-1]
    return p if _area(p) > 0 else p[::-1]

def _inside(a, b, c, p):
    def s(p1, p2, p3): return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = s(p, a, b), s(p, b, c), s(p, c, a)
    return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))

def triangulate(poly):
    """Ear clipping for a simple CCW polygon -> list of index triples."""
    idx = list(range(len(poly))); tris = []; guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1; n = len(idx); found = False
        for k in range(n):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % n]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12: continue
            if any(_inside(a, b, c, poly[j]) for j in idx if j not in (i0, i1, i2)): continue
            tris.append((i0, i1, i2)); idx.pop(k); found = True; break
        if not found: break
    if len(idx) == 3: tris.append(tuple(idx))
    return tris

def inset(poly, d):
    """Move each edge of a CCW polygon inward by d (mitred, clamped)."""
    p = np.asarray(poly, float); n = len(p); out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        e1 = b - a; e2 = c - b
        n1 = np.array([-e1[1], e1[0]]) / (np.linalg.norm(e1) + 1e-12)
        n2 = np.array([-e2[1], e2[0]]) / (np.linalg.norm(e2) + 1e-12)
        m = n1 + n2; ml = np.linalg.norm(m)
        m = n1 if ml < 1e-9 else m / ml
        k = d / max(0.35, float(np.dot(m, n1)))
        out.append(tuple(b + m * k))
    return out

def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

# ------------------------------------------------------------------ rotation
def rot(rx=0, ry=0, rz=0):
    x, y, z = map(math.radians, (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Rx @ Ry @ Rz

# ------------------------------------------------------------------ the part
class Part:
    def __init__(self, name, V, F, UV, mat, smooth=False):
        self.name, self.mat, self.smooth = name, mat, smooth
        self.V = np.asarray(V, float); self.F = np.asarray(F, np.int64).reshape(-1, 3); self.UV = np.asarray(UV, float)

    def at(self, pos=(0, 0, 0), r=(0, 0, 0), s=(1, 1, 1)):
        M = rot(*r) @ np.diag(s)
        self.V = self.V @ M.T + np.asarray(pos, float)
        if np.linalg.det(M) < 0: self.F = self.F[:, ::-1]
        return self

    def copy(self, name=None):
        return Part(name or self.name, self.V.copy(), self.F.copy(), self.UV.copy(), self.mat, self.smooth)

    def tris(self): return len(self.F)

    def fix_winding(self):
        """Closed shapes face outward (positive volume)."""
        v = self.V[self.F]
        vol = np.einsum('ij,ij->i', v[:, 0], np.cross(v[:, 1], v[:, 2])).sum()
        if vol < 0: self.F = self.F[:, ::-1]
        return self

def _uv_planar(V, axes, scale):
    return np.stack([V[:, axes[0]] / scale, V[:, axes[1]] / scale], 1)

# detail pass (Dec 2026): round parts and tubes get half again as many segments, and bevelled boxes
# chamfer their four long edges too, so silhouettes read rounder and edges catch the light.
LATHE_MUL = 1.5
SWEEP_MUL = 1.5
def eff_segs(segs):
    return max(segs, int(round(segs * LATHE_MUL)))

def extrude(name, profile, depth, mat, bevel=0.0, uvs=0.05, smooth=False):
    """profile (x, y) outline, extruded symmetrically along Z. bevel chamfers both faces."""
    P = _ccw(profile); n = len(P); h = depth / 2
    b = min(bevel, h * 0.9)
    rings = [(inset(P, b), -h), (P, -h + b), (P, h - b), (inset(P, b), h)] if b > 0 else [(P, -h), (P, h)]
    V = []; UV = []; F = []
    # sides: own vertices so the seams stay sharp and UVs run along the outline
    per = [0.0]
    for i in range(n): per.append(per[-1] + math.dist(P[i], P[(i + 1) % n]))
    base_rings = []
    for pts, z in rings:
        base_rings.append(len(V))
        for i in range(n + 1):
            q = pts[i % n]; V.append((q[0], q[1], z)); UV.append((per[i] / uvs, z / uvs))
    for r in range(len(rings) - 1):
        a0, a1 = base_rings[r], base_rings[r + 1]
        for i in range(n):
            F += [(a0 + i, a0 + i + 1, a1 + i + 1), (a0 + i, a1 + i + 1, a1 + i)]
    T = triangulate(P)
    for pts, z, flip in ((rings[0][0], -h, True), (rings[-1][0], h, False)):
        s = len(V)
        for q in pts: V.append((q[0], q[1], z)); UV.append((q[0] / uvs, q[1] / uvs))
        for t in T: F.append((s + t[0], s + t[2], s + t[1]) if flip else (s + t[0], s + t[1], s + t[2]))
    return Part(name, V, F, UV, mat, smooth).fix_winding()

def box(name, w, h, d, mat, bevel=0.0, uvs=0.05):
    c = min(bevel, w * 0.2, h * 0.2)
    if c > 1e-5:                                        # chamfer the four edges along Z as well
        x, y = w / 2, h / 2
        prof = [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]
    else:
        prof = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return extrude(name, prof, d, mat, bevel, uvs)

def lathe(name, pts, segs, mat, axis='y', uvs=0.05, smooth=True, cap=True, phase=0.0):
    """pts: [(radius, height)] bottom to top. Closed at radius-0 ends automatically; open ends get a flat cap."""
    segs = eff_segs(segs)
    V = []; UV = []; F = []; n = len(pts)
    run = [0.0]
    for j in range(1, n): run.append(run[-1] + math.dist(pts[j], pts[j - 1]))
    circ = 2 * math.pi * max(p[0] for p in pts)
    for i in range(segs + 1):
        a = 2 * math.pi * i / segs + phase
        for j, (r, y) in enumerate(pts):
            V.append((r * math.cos(a), y, r * math.sin(a))); UV.append((i / segs * circ / uvs, run[j] / uvs))
    for i in range(segs):
        for j in range(n - 1):
            a0 = i * n + j; b0 = (i + 1) * n + j
            F += [(a0, a0 + 1, b0 + 1), (a0, b0 + 1, b0)]
    if cap:
        for j in (0, n - 1):
            r, y = pts[j]
            if r < 1e-6: continue
            c = len(V); V.append((0, y, 0)); UV.append((0, 0))
            for i in range(segs):
                F.append((c, i * n + j, (i + 1) * n + j))
    p = Part(name, V, F, UV, mat, smooth)
    if axis == 'x': p.at(r=(0, 0, 90))      # +Y -> -X: the top of the profile points toward the front
    elif axis == 'z': p.at(r=(90, 0, 0))
    return p.fix_winding()

def sweep(name, path, radius, mat, sides=6, uvs=0.05, smooth=True, cap=True):
    if np.max(radius) >= 0.015: sides = max(sides, int(round(sides * SWEEP_MUL)))   # thin wire stays as it was: extra sides would not show
    path = np.asarray(path, float); n = len(path)
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    up = np.array([0, 1, 0]) if abs(t[0][1]) < 0.9 else np.array([1, 0, 0])
    nrm = np.cross(t[0], up); nrm /= np.linalg.norm(nrm)
    V = []; UV = []; F = []; run = 0.0
    for k in range(n):
        if k:
            run += np.linalg.norm(path[k] - path[k - 1])
            nrm = nrm - t[k] * np.dot(nrm, t[k]); nrm /= np.linalg.norm(nrm)   # parallel transport
        bin_ = np.cross(t[k], nrm)
        rr = radius[k] if hasattr(radius, '__len__') else radius
        for i in range(sides + 1):
            a = 2 * math.pi * i / sides
            V.append(path[k] + rr * (math.cos(a) * nrm + math.sin(a) * bin_)); UV.append((i / sides * 2 * math.pi * rr / uvs, run / uvs))
    m = sides + 1
    for k in range(n - 1):
        for i in range(sides):
            a = k * m + i; b = (k + 1) * m + i
            F += [(a, b, b + 1), (a, b + 1, a + 1)]
    if cap:
        for k in (0, n - 1):
            c = len(V); V.append(path[k]); UV.append((0, 0))
            for i in range(sides): F.append((c, k * m + i + 1, k * m + i) if k == 0 else (c, k * m + i, k * m + i + 1))
    return Part(name, V, F, UV, mat, smooth).fix_winding()

def card(name, w, h, mat, nx=1, ny=1, thick=0.0, bend=None, uv_rect=(0, 0, 1, 1)):
    """A sheet in the XY plane facing +Z, UV 0..1 across it (mapped into uv_rect).
    bend(x, y) -> z offset (curl, creases). thick > 0 adds a back face and edges."""
    V = []; UV = []; F = []
    u0, v0, u1, v1 = uv_rect
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = -w / 2 + w * i / nx; y = -h / 2 + h * j / ny
            V.append((x, y, (bend(x, y) if bend else 0.0) + thick / 2)); UV.append((u0 + (u1 - u0) * i / nx, v1 - (v1 - v0) * j / ny))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            F += [(a, a + 1, a + nx + 2), (a, a + nx + 2, a + nx + 1)]
    p = Part(name, V, F, UV, mat, smooth=True)
    if thick > 0:
        k = len(V)
        back = [(x, y, z - thick) for x, y, z in V]
        p.V = np.vstack([p.V, back]); p.UV = np.vstack([p.UV, p.UV])
        bf = [(a + k, c + k, b + k) for a, b, c in F]
        ring = [j * (nx + 1) for j in range(ny + 1)][::-1] + list(range(nx + 1)) + [ny * (nx + 1) + i for i in range(nx + 1)][::-1]
        edge = list(range(nx + 1)) + [j * (nx + 1) + nx for j in range(1, ny + 1)] + [ny * (nx + 1) + i for i in range(nx - 1, -1, -1)] + [j * (nx + 1) for j in range(ny - 1, 0, -1)]
        ef = []
        for q in range(len(edge)):
            a, b = edge[q], edge[(q + 1) % len(edge)]
            ef += [(a, b + k, b), (a, a + k, b + k)]
        p.F = np.vstack([p.F, np.array(bf), np.array(ef)])
    return p

def merge(name, parts, mat=None):
    V = []; F = []; UV = []; o = 0
    for p in parts:
        V.append(p.V); UV.append(p.UV); F.append(p.F + o); o += len(p.V)
    return Part(name, np.vstack(V), np.vstack(F), np.vstack(UV), mat or parts[0].mat, parts[0].smooth)

def mirror_z(p, name=None):
    q = p.copy(name); q.at(s=(1, 1, -1)); return q

# ------------------------------------------------------------------ materials and textures
class Mat:
    """kind: matte / metal / glossy (the PS1 item shader's finishes). tex: a PIL image or a res:// png path."""
    def __init__(self, name, color="#ffffff", tex=None, kind="matte", alpha=False):
        self.name, self.color, self.tex, self.kind, self.alpha = name, color, tex, kind, alpha

def hexrgb(h):
    h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]

def _load_tex(t, root):
    if t is None: return None
    if isinstance(t, Image.Image): return t.convert('RGBA')
    return Image.open(t.replace('res://', root + '/')).convert('RGBA')

# ------------------------------------------------------------------ normals / flat split
def _geometry(p):
    V, F, UV = p.V, p.F, p.UV
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if p.smooth:
        vn = np.zeros_like(V)
        for k in range(3): np.add.at(vn, F[:, k], fn)
        # weld by position so seams (lathe start/end) stay smooth
        key = {tuple(np.round(v, 6)): [] for v in V}
        for i, v in enumerate(V): key[tuple(np.round(v, 6))].append(i)
        for ids in key.values():
            if len(ids) > 1: vn[ids] = vn[ids].sum(0)
        # keep hard creases where faces meet at > 60 deg: split those corners flat
        vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
        fnu = fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12)
        PV = V[F].reshape(-1, 3); PUV = UV[F].reshape(-1, 2); PN = vn[F].reshape(-1, 3)
        fr = np.repeat(fnu, 3, axis=0)
        hard = np.einsum('ij,ij->i', PN, fr) < 0.5
        PN[hard] = fr[hard]
        return PV, PN, PUV
    fnu = fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12)
    return V[F].reshape(-1, 3), np.repeat(fnu, 3, axis=0), UV[F].reshape(-1, 2)

# ------------------------------------------------------------------ glb
def write_glb(path, name, parts, root, extras=None):
    buf = bytearray(); views = []; accs = []
    def view(data, target=None):
        while len(buf) % 4: buf.append(0)
        v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(data)}
        if target: v['target'] = target
        buf.extend(data); views.append(v); return len(views) - 1
    def acc(arr, ctype, typ, minmax=False, target=34962):
        arr = np.ascontiguousarray(arr)
        a = {'bufferView': view(arr.tobytes(), target), 'componentType': ctype, 'count': int(arr.shape[0]), 'type': typ}
        if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1
    mats = []; mi = {}; images = []; textures = []; ti = {}
    for p in parts:
        m = p.mat
        if m.name in mi: continue
        pm = {'name': m.name, 'pbrMetallicRoughness': {'baseColorFactor': hexrgb(m.color) + [1.0],
              'metallicFactor': 1.0 if m.kind == 'metal' else 0.0,
              'roughnessFactor': {'metal': 0.32, 'glossy': 0.3}.get(m.kind, 1.0)}}
        if m.tex is not None:
            key = m.tex if isinstance(m.tex, str) else id(m.tex)
            if key not in ti:
                b = io.BytesIO(); _load_tex(m.tex, root).save(b, 'PNG')
                images.append({'bufferView': view(b.getvalue()), 'mimeType': 'image/png', 'name': m.name})
                textures.append({'source': len(images) - 1, 'sampler': 0}); ti[key] = len(textures) - 1
            pm['pbrMetallicRoughness']['baseColorTexture'] = {'index': ti[key]}
        if m.kind == 'glossy': pm['extras'] = {'finish': 'glossy'}
        if m.kind == 'glow':
            pm['emissiveFactor'] = hexrgb(m.color)
            if m.tex is not None: pm['emissiveTexture'] = {'index': ti[m.tex if isinstance(m.tex, str) else id(m.tex)]}
        if getattr(m, 'alpha', False) == 'blend': pm['alphaMode'] = 'BLEND'; pm['doubleSided'] = True
        elif getattr(m, 'alpha', False): pm['alphaMode'] = 'MASK'; pm['alphaCutoff'] = 0.5; pm['doubleSided'] = True
        mats.append(pm); mi[m.name] = len(mats) - 1
    meshes = []; nodes = []
    for p in parts:
        PV, PN, PUV = _geometry(p)
        prim = {'attributes': {'POSITION': acc(PV.astype(np.float32), 5126, 'VEC3', True),
                               'NORMAL': acc(PN.astype(np.float32), 5126, 'VEC3'),
                               'TEXCOORD_0': acc(PUV.astype(np.float32), 5126, 'VEC2')},
                'indices': acc(np.arange(len(PV), dtype=np.uint32), 5125, 'SCALAR', target=34963),
                'material': mi[p.mat.name]}
        meshes.append({'name': p.name, 'primitives': [prim]})
        nodes.append({'name': p.name, 'mesh': len(meshes) - 1})
    nodes.append({'name': name, 'children': list(range(len(parts))), 'extras': extras or {}})
    g = {'asset': {'version': '2.0', 'generator': 'crossed propkit'}, 'scene': 0,
         'scenes': [{'nodes': [len(nodes) - 1]}], 'nodes': nodes, 'meshes': meshes, 'materials': mats,
         'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
    if images:
        g['images'] = images; g['textures'] = textures
        g['samplers'] = [{'magFilter': 9728, 'minFilter': 9728, 'wrapS': 10497, 'wrapT': 10497}]
    js = json.dumps(g, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    while len(buf) % 4: buf.append(0)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
    open(path, 'wb').write(out)

def centre(parts):
    lo = np.min([p.V.min(0) for p in parts], 0); hi = np.max([p.V.max(0) for p in parts], 0)
    c = (lo + hi) / 2
    for p in parts: p.V = p.V - c
    return c, hi - lo

# ------------------------------------------------------------------ preview
def render_preview(parts, root, size=(360, 260), yaw=-30, pitch=22, bg=(24, 22, 26), title=None, ext=None):
    W, H = size
    R = rot(pitch, 0, 0) @ rot(0, yaw, 0)
    allv = np.vstack([p.V for p in parts]); ext = ext or np.abs(allv).max() * 2.1
    img = np.zeros((H, W, 3)); img[:] = bg; zb = np.full((H, W), np.inf)
    L = np.array([-0.4, 0.75, 0.55]); L /= np.linalg.norm(L)
    sc = min(W, H) / ext
    for p in parts:
        tex = _load_tex(p.mat.tex, root)
        ta = np.asarray(tex, float)[..., :3] if tex else None
        tal = np.asarray(tex, float)[..., 3] if (tex and getattr(p.mat, 'alpha', False)) else None      # cut-out materials: skip see-through texels
        if tal is not None and getattr(p.mat, 'alpha', False) == 'blend': tal = np.where(tal > 0, 255.0, 0.0)
        col = np.array(hexrgb(p.mat.color)) * 255
        PV, PN, PUV = _geometry(p)
        v = PV @ R.T; nrm = PN @ R.T
        sx = W / 2 + v[:, 0] * sc; sy = H / 2 - v[:, 1] * sc; sz = -v[:, 2]
        for t in range(0, len(v), 3):
            xs, ys, zs = sx[t:t + 3], sy[t:t + 3], sz[t:t + 3]
            x0, x1 = int(max(0, xs.min())), int(min(W - 1, xs.max() + 1)); y0, y1 = int(max(0, ys.min())), int(min(H - 1, ys.max() + 1))
            if x0 > x1 or y0 > y1: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(d) < 1e-9: continue
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not m.any(): continue
            z = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= z < sub
            if not m.any(): continue
            n = w0[..., None] * nrm[t] + w1[..., None] * nrm[t + 1] + w2[..., None] * nrm[t + 2]
            n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
            if (n[..., 2][m]).mean() < 0: n = -n
            sh = 0.35 + 0.75 * np.clip(n @ L, 0, 1)
            if p.mat.kind == 'glow': sh = np.full_like(sh, 1.25)
            spec = np.clip(n @ (L + np.array([0, 0, 1])) / np.linalg.norm(L + np.array([0, 0, 1])), 0, 1) ** 24 * (0.6 if p.mat.kind in ('metal', 'glossy') else 0)
            if ta is not None:
                uv = w0[..., None] * PUV[t] + w1[..., None] * PUV[t + 1] + w2[..., None] * PUV[t + 2]
                tw, th = ta.shape[1], ta.shape[0]
                iy = (np.floor(uv[..., 1] * th) % th).astype(int); ix = (np.floor(uv[..., 0] * tw) % tw).astype(int)
                c = ta[iy, ix] * (col / 255)
                if tal is not None:
                    m &= tal[iy, ix] >= 128
                    if not m.any(): continue
            else:
                c = np.broadcast_to(col, n.shape)
            out = c * sh[..., None] + spec[..., None] * 255
            reg = img[y0:y1 + 1, x0:x1 + 1]; reg[m] = out[m]; sub[m] = z[m]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    if title:
        from PIL import ImageDraw
        ImageDraw.Draw(im).text((6, 4), title, fill=(220, 210, 190))
    return im
