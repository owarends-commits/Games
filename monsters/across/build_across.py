"""Builds the ACROSS v0.2 game model from the sculpt (sculpt_across.py) in Blender 5.x.

  1. loads the high-detail sculpt and its clothing and extras (across_sculpt.npz; built first if missing)
  2. makes game meshes from them (decimated), UV-unwraps them
  3. bakes the sculpt onto them: colour, tangent-space normals and ambient occlusion
  4. rigs everything to the shared 51-bone skeleton (rig_across.py) with weights from the sculpt's anatomy
  5. adds the animations, the hitbox capsules (hitboxes.json, and shown in Blender), and exports

Writes across.glb, across.blend, textures/*.png|jpg and hitboxes.json next to this file.
Run:  python build_across.py        (Blender as the bpy module, Python 3.13)
"""
import json, math, os, sys, time
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rig_across as RIG
import sculpt_across as SC

TEXDIR = os.path.join(HERE, 'textures')
NPZ = os.path.join(HERE, 'across_sculpt%s.npz' % SC.SUF) if hasattr(SC, 'SUF') else os.path.join(HERE, 'across_sculpt.npz')

# game mesh budgets (triangles) and texture sizes
PIECES = {   # key in the npz: (object name, triangles, texture size, has normal map)
    'body': ('across_body', 16000, 2048),
    'shirt': ('clothes_shirt', 3000, 1024),
    'ring': ('extra_ring', 160, 256),
    'wristband': ('extra_wristband', 240, 256),
}

# hitboxes: capsules a bit larger than the thin limbs, so they can be hit at low resolution.
# (name, bone, zone, damage multiplier, end a, end b, radius) in metres, Blender axes
def hitboxes():
    H = [
        ('head', 'head', 'head', 3.0, (0, -0.110, 2.335), (0, -0.118, 2.525), 0.088),
        ('neck', 'neck', 'neck', 1.5, (0, -0.040, 2.130), (0, -0.095, 2.320), 0.050),
        ('chest', 'chest', 'torso', 1.0, (-0.085, -0.018, 2.030), (0.085, -0.018, 2.030), 0.125),
        ('ribs', 'spine_mid', 'torso', 1.0, (-0.085, -0.016, 1.840), (0.085, -0.016, 1.840), 0.125),
        ('belly', 'spine', 'torso', 1.0, (0, -0.012, 1.560), (0, -0.012, 1.700), 0.105),
        ('pelvis', 'hips', 'torso', 1.0, (0, 0.000, 1.360), (0, 0.000, 1.500), 0.115),
    ]
    for s, S in ((1, 'L'), (-1, 'R')):
        H += [
            ('upperarm.' + S, 'upperarm.' + S, 'arm', 0.6, (s * 0.205, -0.045, 2.060), (s * 0.240, -0.030, 1.540), 0.046),
            ('forearm.' + S, 'forearm.' + S, 'arm', 0.6, (s * 0.240, -0.030, 1.520), (s * 0.236, -0.048, 1.000), 0.040),
            ('hand.' + S, 'hand.' + S, 'hand', 0.4, (s * 0.234, -0.050, 0.970), (s * 0.215, -0.050, 0.520), 0.048),
            ('thigh.' + S, 'thigh.' + S, 'leg', 0.7, (s * 0.075, 0.000, 1.380), (s * 0.090, -0.020, 0.780), 0.072),
            ('shin.' + S, 'shin.' + S, 'leg', 0.7, (s * 0.090, -0.015, 0.740), (s * 0.087, 0.010, 0.110), 0.052),
            ('foot.' + S, 'foot.' + S, 'foot', 0.4, (s * 0.086, 0.040, 0.050), (s * 0.088, -0.200, 0.030), 0.048),
        ]
    return [(n, b, z, m, tuple(SC.arm_xf(a, b)), tuple(SC.arm_xf(e, b)), r) for (n, b, z, m, a, e, r) in H]

def to_gltf(p):
    """Blender (x, y, z) to glTF / Godot (x, z, -y)"""
    return [round(p[0], 5), round(p[2], 5), round(-p[1], 5)]

# ----------------------------------------------------------------------------------------------------------------
def mesh_obj(name, v, f, col=None, coll=None):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', (np.arange(len(f)) * 3).astype(np.int32))
    me.polygons.foreach_set('loop_total', np.full(len(f), 3, np.int32))
    me.update(); me.validate()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if col is not None:
        ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT')
        ca.data.foreach_set('color', np.concatenate([col, np.ones((len(col), 1), np.float32)], 1).ravel())
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob

def select_only(*obs, active=None):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or obs[-1]

def emission_material(name):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'col'
    em = nt.nodes.new('ShaderNodeEmission')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(vc.outputs['Color'], em.inputs['Color'])
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return mat

def image_pixels(im, size):
    a = np.empty(size * size * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(size, size, 4)

def save_image(arr, path, quality=None):
    from PIL import Image
    im = Image.fromarray(np.clip(arr * 255 + 0.5, 0, 255).astype(np.uint8)[::-1])
    if path.endswith('.jpg'):
        im.convert('RGB').save(path, quality=quality or 92)
    else:
        im.save(path)

def write_position_map(ob, size):
    """rasterise the body's UV triangles: for each texel, the 3D rest position it shows. Saved as a 16-bit PNG
    (RGB = x, y, z scaled into the box in the .json) with alpha = 1 inside a UV island. Same orientation as the
    albedo PNG, so a texture made from it drops straight into the body's UVs."""
    from PIL import Image, ImageDraw
    me = ob.data
    uvl = me.uv_layers.active.data
    co = np.array([v.co[:] for v in me.vertices])
    tris = []
    for poly in me.polygons:
        li = list(poly.loop_indices)
        for k in range(1, len(li) - 1):
            tris.append((li[0], li[k], li[k + 1]))
    loops_v = np.array([l.vertex_index for l in me.loops])
    uv = np.array([d.uv[:] for d in uvl])
    pix = np.stack([uv[:, 0] * size, (1 - uv[:, 1]) * size], 1)
    pos = np.zeros((size, size, 3)); inside = np.zeros((size, size), bool)
    for (a, b, c) in tris:
        P = pix[[a, b, c]]; X = co[loops_v[[a, b, c]]]
        x0, y0 = np.floor(P.min(0)).astype(int); x1, y1 = np.ceil(P.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (P[1, 1] - P[2, 1]) * (P[0, 0] - P[2, 0]) + (P[2, 0] - P[1, 0]) * (P[0, 1] - P[2, 1])
        if abs(d) < 1e-12: continue
        l0 = ((P[1, 1] - P[2, 1]) * (gx - P[2, 0]) + (P[2, 0] - P[1, 0]) * (gy - P[2, 1])) / d
        l1 = ((P[2, 1] - P[0, 1]) * (gx - P[2, 0]) + (P[0, 0] - P[2, 0]) * (gy - P[2, 1])) / d
        l2 = 1 - l0 - l1
        m = (l0 >= -0.01) & (l1 >= -0.01) & (l2 >= -0.01)
        if not m.any(): continue
        p3 = l0[..., None] * X[0] + l1[..., None] * X[1] + l2[..., None] * X[2]
        sub = pos[y0:y1 + 1, x0:x1 + 1]; sub[m] = p3[m]
        inside[y0:y1 + 1, x0:x1 + 1] |= m
    # pad past the island edges so filtering never pulls in empty texels
    from scipy.ndimage import distance_transform_edt
    _, (iy, ix) = distance_transform_edt(~inside, return_indices=True)
    pos = pos[iy, ix]
    pdir = os.path.join(HERE, 'pants'); os.makedirs(pdir, exist_ok=True)
    if SC.SUF:   # another face type has its own UV layout: its pants textures live in pants/<face>/
        pdir = os.path.join(pdir, SC.FACE); os.makedirs(pdir, exist_ok=True)
    np.savez_compressed(os.path.join(pdir, 'body_position_map.npz'), pos=pos.astype(np.float32), inside=inside,
                        note=np.array('pos[row, col] = rest position in metres (Blender axes: +Z up, faces -Y, +X is '
                                      'its left) of that texel of the body UVs; inside = texel is on a UV island. '
                                      'Row 0 is the top of the image, as in the albedo PNG.'))
    lo, hi = co.min(0), co.max(0)
    Image.fromarray((np.clip((pos - lo) / (hi - lo), 0, 1) * 255 * inside[..., None]).astype(np.uint8)).save(
        os.path.join(pdir, 'body_position_preview.png'))
    lay = Image.new('RGB', (size, size), (24, 24, 28)); dr = ImageDraw.Draw(lay)
    for (a, b, c) in tris:
        dr.polygon([tuple(pix[a]), tuple(pix[b]), tuple(pix[c])], outline=(90, 90, 100))
    lay.save(os.path.join(pdir, 'body_uv_layout.png'))
    print('  position map: %.1f%% of the texture is body' % (100 * inside.mean()))

# ----------------------------------------------------------------------------------------------------------------
def main():
    t0 = time.time()
    os.makedirs(TEXDIR, exist_ok=True)
    if not os.path.exists(NPZ):
        SC.build_all(NPZ)
    data = np.load(NPZ, allow_pickle=False)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = RIG.FPS
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    hi_coll = bpy.data.collections.new('sculpt_highpoly'); scene.collection.children.link(hi_coll)
    hb_coll = bpy.data.collections.new('hitboxes'); scene.collection.children.link(hb_coll)

    # --------------------------------------------------------------------------- armature
    arm_data = bpy.data.armatures.new('across_rig')
    arm = bpy.data.objects.new('across_rig', arm_data)
    scene.collection.objects.link(arm)
    select_only(arm)
    bpy.ops.object.mode_set(mode='EDIT')
    for name, h, t, par in RIG.BONES:
        eb = arm_data.edit_bones.new(name)
        eb.head, eb.tail, eb.roll = h, t, 0
        if par:
            eb.parent = arm_data.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT')
    arm_data.display_type = 'STICK'

    from scipy.spatial import cKDTree
    lows = {}
    for key, (name, tris, tex) in PIECES.items():
        t1 = time.time()
        v = data[key + '__v']; f = data[key + '__f']; col = data[key + '__col']
        bones = [str(b) for b in data[key + '__bones']]
        jn = data[key + '__jn']; wt = data[key + '__wt']
        hi = mesh_obj(name + '_sculpt', v, f, col, hi_coll)
        hi.data.materials.append(emission_material(name + '_sculpt_mat'))

        # game mesh: decimated copy, symmetric. Cloth is a thin two-walled shell in the sculpt; the game mesh keeps
        # only the outer wall (one layer, drawn double-sided), or the two walls cross each other once decimated.
        if key == 'shirt':
            builder = SC.build_shirt
            cps = [dict(p) for p in builder()]
            d = SC.sdf(v, cps)
            keep = d[f].mean(1) > 0
            # face every cloth triangle outward (marching cubes on the shell gives mixed winding)
            c = v[f].mean(1); e = 0.0005
            g = np.stack([SC.sdf(c + np.array(o) * e, cps) - SC.sdf(c - np.array(o) * e, cps) for o in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], -1)
            g *= np.sign(d[f].mean(1))[:, None]                     # the shell's outside is away from its middle surface
            fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            flip = (fn * g).sum(1) < 0
            f = f.copy(); f[flip] = f[flip][:, ::-1]
            print('  %s: flipped %.0f%% of faces outward' % (key, 100 * flip.mean()))
            bpy.data.objects.remove(hi); hi = mesh_obj(name + '_sculpt', v, f, col, hi_coll)
            hi.data.materials.append(emission_material(name + '_sculpt_mat'))
            used = np.unique(f[keep]); remap = -np.ones(len(v), int); remap[used] = np.arange(len(used))
            lo = mesh_obj(name, v[used], remap[f[keep]])
            print('  %s: outer wall %d of %d faces' % (key, keep.sum(), len(f)))
        elif key == 'body':
            # the game mesh comes from the sculpt's forms without the fine skin noise (veins, pores, ridges),
            # which the decimator otherwise turns into flaps; that detail lives in the baked maps instead
            bvl, bfl = SC.mesh_from(SC.game_prims(), vox=0.003)
            lo = mesh_obj(name, bvl, bfl)
        else:
            lo = mesh_obj(name, v, f)
        select_only(lo)
        dec = lo.modifiers.new('decimate', 'DECIMATE')
        dec.ratio = min(1.0, tris / len(lo.data.polygons))
        if key == 'body':
            # keep the face dense (about 3,000 triangles) so its soft forms and the face blend shapes hold up.
            # A decimate vertex group of weight 1 reduces fully; the head's tiny weight makes it collapse last.
            lv0 = np.array([vv.co[:] for vv in lo.data.vertices])
            wgt = np.round(1 - 0.015 * np.clip((lv0[:, 2] - 2.30) / 0.04, 0, 1), 3)
            vg = lo.vertex_groups.new(name='decimate_weight')
            for val in np.unique(wgt):
                vg.add(np.nonzero(wgt == val)[0].tolist(), float(val), 'REPLACE')
            dec.vertex_group = 'decimate_weight'
        dec.use_symmetry = False          # v0.3 is asymmetric: a forced symmetric collapse tears thin features into flaps
        dec.symmetry_axis = 'X'
        bpy.ops.object.modifier_apply(modifier=dec.name)
        if key == 'body':
            lo.vertex_groups.remove(lo.vertex_groups['decimate_weight'])
            print('  head triangles: %d' % sum(1 for pp in lo.data.polygons if pp.center[2] > 2.33))
        tri = lo.modifiers.new('tri', 'TRIANGULATE')
        bpy.ops.object.modifier_apply(modifier=tri.name)
        lo.data.polygons.foreach_set('use_smooth', np.ones(len(lo.data.polygons), bool))

        # UVs
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, area_weight=0.0, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode='OBJECT')

        # bake target material
        mat = bpy.data.materials.new(name + '_mat')
        nt = mat.node_tree
        bsdf = nt.nodes['Principled BSDF']
        bsdf.inputs['Roughness'].default_value = 0.85 if key != 'ring' else 0.35
        if key == 'ring':
            bsdf.inputs['Metallic'].default_value = 1.0
        target = nt.nodes.new('ShaderNodeTexImage')
        nt.nodes.active = target
        lo.data.materials.append(mat)

        # bakes: sculpt -> game mesh
        rb = scene.render.bake
        rb.use_selected_to_active = True
        rb.cage_extrusion = 0.006 if key in ('body',) else 0.008
        rb.max_ray_distance = 0.03 if key == 'body' else 0.06
        rb.margin = 6
        select_only(hi, lo, active=lo)
        def bake(kind, colorspace='sRGB', **kw):
            im = bpy.data.images.new('%s_%s' % (name, kind.lower()), tex, tex, float_buffer=True)
            im.colorspace_settings.name = 'Non-Color' if colorspace != 'sRGB' else 'Linear Rec.709'
            target.image = im
            bpy.ops.object.bake(type=kind, **kw)
            return image_pixels(im, tex)
        scene.cycles.samples = 1
        colour = bake('EMIT')[..., :3]
        nrm = bake('NORMAL', 'Non-Color', normal_space='TANGENT')[..., :3]
        # ambient occlusion from the game mesh itself (selected-to-active AO comes back black here)
        rb.use_selected_to_active = False
        select_only(lo, active=lo)
        scene.cycles.samples = 32
        ao = bake('AO', 'Non-Color')[..., 0]
        rb.use_selected_to_active = True
        ao = np.ones_like(ao)   # the AO bake is unreliable here (empty, or half-dark on open cloth): shading comes from the normal map
        # pixels the bake rays missed come back black: fill them from the nearest good pixel
        from scipy.ndimage import distance_transform_edt
        miss = colour.sum(-1) < 0.02
        if miss.any() and (~miss).any():
            _, (iy, ix) = distance_transform_edt(miss, return_indices=True)
            colour = colour[iy, ix]; nrm = nrm[iy, ix]
            print('  filled %.1f%% missed pixels' % (100 * miss.mean()))
        print('  bakes: colour mean %.3f, AO mean %.3f' % (colour.mean(), ao.mean()))
        # albedo: baked colour, darkened in the creases by the ambient occlusion; linear -> sRGB
        alb = colour * (0.45 + 0.55 * ao[..., None])
        alb = np.where(alb <= 0.0031308, alb * 12.92, 1.055 * np.power(np.maximum(alb, 0), 1 / 2.4) - 0.055)
        cpath = os.path.join(TEXDIR, '%s%s_albedo.%s' % (name, SC.SUF, 'jpg' if tex >= 1024 else 'png'))
        npath = os.path.join(TEXDIR, '%s%s_normal.png' % (name, SC.SUF))
        save_image(alb, cpath)
        if name == 'across_body':                                       # keep each skin level's albedo for variation
            save_image(alb, os.path.join(TEXDIR, '%s%s_albedo_%s.jpg' % (name, SC.SUF, SC.SKIN_ADDONS)))
        save_image(nrm, npath)
        save_image(np.repeat(ao[..., None], 3, -1), os.path.join(TEXDIR, '%s_ao.png' % name))

        # final material
        nt.nodes.remove(target)
        ct = nt.nodes.new('ShaderNodeTexImage'); ct.image = bpy.data.images.load(cpath)
        nt.links.new(ct.outputs['Color'], bsdf.inputs['Base Color'])
        ntex = nt.nodes.new('ShaderNodeTexImage'); ntex.image = bpy.data.images.load(npath)
        ntex.image.colorspace_settings.name = 'Non-Color'
        nmap = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(ntex.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])

        # skin weights: from the nearest sculpt vertices (each knows which bone its anatomy belongs to)
        lv = np.array([vv.co[:] for vv in lo.data.vertices])
        dist, idx = cKDTree(v).query(lv, k=4)
        w_inv = 1.0 / np.maximum(dist, 1e-5)
        acc = {}
        for c in range(4):
            for j in range(jn.shape[1]):
                b = jn[idx[:, c], j]; w = wt[idx[:, c], j] * w_inv[:, c]
                for bidx in np.unique(b):
                    m = b == bidx
                    acc.setdefault(int(bidx), np.zeros(len(lv)))[m] += w[m]
        tot = sum(acc.values())
        for bidx, w in acc.items():
            w = w / np.maximum(tot, 1e-9)
            vg = lo.vertex_groups.get(bones[bidx]) or lo.vertex_groups.new(name=bones[bidx])
            for vi in np.nonzero(w > 0.01)[0]:
                vg.add([int(vi)], float(w[vi]), 'REPLACE')
        lo.parent = arm
        mod = lo.modifiers.new('rig', 'ARMATURE'); mod.object = arm
        hi.hide_render = True
        lows[key] = lo
        print('%-10s %7d -> %6d tris  %.0fs' % (key, len(f), len(lo.data.polygons), time.time() - t1))

    hi_coll.hide_viewport = True
    hi_coll.hide_render = True

    # --------------------------------------------------------------------------- variation blend shapes
    # each low body vertex is moved onto the deformed sculpt's surface; clothing follows the body beneath it
    from scipy.spatial import cKDTree as _KD
    base = SC.game_prims()      # a copy: the variant builders reuse the shared PRIMS list
    body = lows['body']
    bv = np.empty(len(body.data.vertices) * 3); body.data.vertices.foreach_get('co', bv); bv = bv.reshape(-1, 3)
    d0 = SC.sdf(bv, base)
    body.shape_key_add(name='Basis')
    offsets = {}
    for vname, fn in SC.VARIANTS.items():
        prims = fn([dict(p) for p in base])
        p = bv.copy()
        for _ in range(4):
            dv = SC.sdf(p, prims)
            e = 0.0007
            g = np.stack([(SC.sdf(p + np.array(o) * e, prims) - SC.sdf(p - np.array(o) * e, prims)) / (2 * e) for o in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], -1)
            g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
            step = np.clip(dv - d0, -0.03, 0.03)
            p = p - g * step[:, None]
        off = p - bv
        off[np.linalg.norm(off, axis=1) < 0.0004] = 0
        offsets[vname] = off
        sk = body.shape_key_add(name=vname, from_mix=False)
        sk.data.foreach_set('co', (bv + off).astype(np.float32).ravel())
        print('  blend shape %s: %d vertices moved, max %.1f mm' % (vname, (np.abs(off).sum(1) > 0).sum(), 1000 * np.linalg.norm(off, axis=1).max()))
    tree = _KD(bv)
    for key in [k for k in ('shirt',) if k in lows]:
        ob = lows[key]
        cv = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', cv); cv = cv.reshape(-1, 3)
        dist, idx = tree.query(cv, k=6)
        w = 1 / np.maximum(dist, 1e-4); w /= w.sum(1, keepdims=True)
        ob.shape_key_add(name='Basis')
        for vname, off in offsets.items():
            co = cv + (off[idx] * w[..., None]).sum(1) * 1.05
            ob.shape_key_add(name=vname, from_mix=False).data.foreach_set('co', co.astype(np.float32).ravel())

    # --------------------------------------------------------------------------- trousers slot: position map
    # Trousers are a texture layer on the body (see pants/), not a mesh. To make one, every texel of the body's
    # UV layout needs to know where on the body it is: this writes that map (rest pose, metres) and a UV layout.
    write_position_map(lows['body'], 1024)

    # --------------------------------------------------------------------------- hitboxes
    hb_json = []
    hb_mat = bpy.data.materials.new('hitbox'); hb_mat.diffuse_color = (0.85, 0.25, 0.2, 0.35)
    for name, bone, zone, mult, a, b, r in hitboxes():
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=L)
        cyl = bpy.context.active_object
        for end, sign in ((a, -1), (b, 1)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=r, location=(0, 0, sign * L / 2))
            sph = bpy.context.active_object
            select_only(cyl, sph, active=cyl); bpy.ops.object.join()
        cyl.name = 'hitbox_' + name
        cyl.matrix_world = Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
        for c in list(cyl.users_collection):
            c.objects.unlink(cyl)
        hb_coll.objects.link(cyl)
        cyl.data.materials.append(hb_mat)
        cyl.display_type = 'WIRE'
        mw = cyl.matrix_world.copy()
        cyl.parent = arm; cyl.parent_type = 'BONE'; cyl.parent_bone = bone
        cyl.matrix_world = mw
        cyl.hide_render = True
        hb_json.append(dict(name=name, bone=bone, zone=zone, damage=mult, radius=round(r, 4),
                            a=to_gltf(a), b=to_gltf(b)))
    with open(os.path.join(HERE, 'hitboxes.json' if not SC.SUF else 'hitboxes%s.json' % SC.SUF), 'w') as fh:
        json.dump(dict(note='Capsules in model rest space (metres, +Y up, model faces +Z). '
                            'Each follows its bone. damage multiplies a hit on that zone.',
                       hitboxes=hb_json), fh, indent=1)

    # --------------------------------------------------------------------------- animations
    arm.animation_data_create()
    pb = arm.pose.bones
    rest = {b.name: arm_data.bones[b.name].matrix_local.to_3x3() for b in pb}
    for b in pb:
        b.rotation_mode = 'QUATERNION'
    for an, (dur, fn, loop) in RIG.ANIMS.items():
        act = bpy.data.actions.new(an)
        arm.animation_data.action = act
        n = int(round(dur * RIG.FPS))
        for fr in range(n + 1):
            pose = fn(0.0 if (loop and fr == n) else fr / RIG.FPS)
            for b in pb:
                M = rest[b.name]
                R = Euler([math.radians(x) for x in pose.get(b.name, (0, 0, 0))], 'XYZ').to_matrix()
                b.rotation_quaternion = (M.inverted() @ R @ M).to_quaternion()
                b.keyframe_insert('rotation_quaternion', frame=fr + 1)
            pb['hips'].location = rest['hips'].inverted() @ Vector(pose.get('root', (0, 0, 0)))
            pb['hips'].keyframe_insert('location', frame=fr + 1)
        act.use_fake_user = True
        tr = arm.animation_data.nla_tracks.new(); tr.name = an
        tr.strips.new(an, 1, act); tr.mute = True
        arm.animation_data.action = None
    for b in pb:
        b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)

    # --------------------------------------------------------------------------- save and export
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'across%s.blend' % SC.SUF), compress=True)
    select_only(arm, *lows.values(), active=arm)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'across%s.glb' % SC.SUF), export_format='GLB', use_selection=True,
                              export_yup=True, export_skins=True, export_animations=True,
                              export_animation_mode='ACTIONS', export_image_format='AUTO', export_apply=False,
                              export_morph=True, export_morph_normal=True, export_morph_animation=False)
    print('done in %.0fs' % (time.time() - t0))

if __name__ == '__main__':
    main()
