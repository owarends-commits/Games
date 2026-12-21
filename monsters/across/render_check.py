import os
"""Clay renders of a mesh saved as .npz (v, f[, col]) or of a .glb, for checking the sculpt. Cycles, CPU.
python render_check.py <mesh.npz|.glb> <out.png> [views=front,side,three,face,back] [size=520]"""
import sys, math, os
import numpy as np
import bpy
from mathutils import Vector

src, out = sys.argv[1], sys.argv[2]
views = (sys.argv[3] if len(sys.argv) > 3 else 'front,side,three,face').split(',')
size = int(sys.argv[4]) if len(sys.argv) > 4 else 520
keys = sys.argv[5].split(',') if len(sys.argv) > 5 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 28
scene.cycles.use_denoising = True
scene.render.film_transparent = False
world = bpy.data.worlds.new('w'); scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.013, 0.016, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0

objs = []
if src.endswith('.npz'):
    d = np.load(src)
    groups = [k[:-3] for k in d.files if k.endswith('__v')] or ['']
    for g in groups:
        if keys and g not in keys: continue
        pre = (g + '__') if g else ''
        v, f = d[pre + 'v'], d[pre + 'f']
        me = bpy.data.meshes.new(g or 'm')
        me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
        me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
        me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', (np.arange(len(f)) * 3).astype(np.int32))
        me.polygons.foreach_set('loop_total', np.full(len(f), 3, np.int32))
        me.update(); me.validate()
        me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
        ob = bpy.data.objects.new(g or 'm', me); scene.collection.objects.link(ob)
        mat = bpy.data.materials.new('clay'); mat.use_nodes = True
        bsdf = mat.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Roughness'].default_value = 0.75
        if (pre + 'col') in d.files:
            ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT')
            c = np.concatenate([d[pre + 'col'], np.ones((len(v), 1), np.float32)], 1)
            ca.data.foreach_set('color', c.ravel())
            node = mat.node_tree.nodes.new('ShaderNodeVertexColor'); node.layer_name = 'col'
            mat.node_tree.links.new(node.outputs['Color'], bsdf.inputs['Base Color'])
        else:
            bsdf.inputs['Base Color'].default_value = (0.55, 0.56, 0.54, 1)
        me.materials.append(mat)
        objs.append(ob)
else:
    bpy.ops.import_scene.gltf(filepath=src)
    # optional blend shape values, e.g. SHAPES="torso_wide=1,deform_rib_shift=0.8"
    shp = dict(kv.split('=') for kv in os.environ.get('SHAPES', '').split(',') if '=' in kv)
    # optional pants texture laid over the body's skin, as across_skin.gdshader does, e.g. PANTS=pants/jeans.png
    if os.environ.get('PANTS') and 'across_body' in bpy.data.objects:
        mat = bpy.data.objects['across_body'].active_material
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        skin = bsdf.inputs['Base Color'].links[0].from_socket
        pt = nt.nodes.new('ShaderNodeTexImage'); pt.image = bpy.data.images.load(os.path.abspath(os.environ['PANTS']))
        uvn = nt.nodes.new('ShaderNodeUVMap'); nt.links.new(uvn.outputs['UV'], pt.inputs['Vector'])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        nt.links.new(pt.outputs['Alpha'], mix.inputs['Factor'])
        nt.links.new(skin, mix.inputs[6]); nt.links.new(pt.outputs['Color'], mix.inputs[7])
        nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    for ob in list(bpy.data.objects):
        if keys and ob.type == 'MESH' and ob.name not in keys:
            bpy.data.objects.remove(ob); continue
        if ob.type == 'MESH' and ob.data.shape_keys:
            # bake the chosen blend shapes into the vertices (a changed key value is not re-evaluated here)
            kbs = ob.data.shape_keys.key_blocks
            basis = np.array([v.co[:] for v in kbs[0].data])
            co = basis.copy()
            for kb in kbs[1:]:
                if kb.name in shp:
                    co += (np.array([v.co[:] for v in kb.data]) - basis) * float(shp[kb.name])
            ob.shape_key_clear()
            ob.data.vertices.foreach_set('co', co.astype(np.float32).ravel()); ob.data.update()

def light(name, kind, loc, energy, size=1.0, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == 'AREA': ld.size = size
    lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 1.3)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return lo
light('key', 'AREA', (-1.6, -2.4, 3.0), 70, 1.2)
light('fill', 'AREA', (2.0, -1.8, 1.4), 14, 2.0, (0.75, 0.82, 1.0))
light('rim', 'AREA', (0.6, 2.2, 2.8), 90, 1.0, (0.9, 0.95, 1.0))
light('low', 'AREA', (0.0, -1.5, 0.2), 12, 2.0)
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'

cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); scene.collection.objects.link(cam)
scene.camera = cam
VIEWS = {
    'front': ((0, -6.2, 1.30), (0, 0, 1.28), 26),
    'side': ((6.2, -0.05, 1.30), (0, -0.05, 1.28), 26),
    'back': ((0, 6.2, 1.30), (0, 0, 1.28), 26),
    'three': ((3.6, -4.8, 1.75), (0, -0.02, 1.30), 26),
    'face': ((0.32, -1.05, 2.47), (0, -0.14, 2.43), 22),
    'face3': ((0.75, -0.85, 2.45), (0, -0.13, 2.42), 22),
    'facefront': ((0.0, -1.10, 2.44), (0, -0.13, 2.42), 16),
    'faceside': ((1.05, -0.13, 2.44), (0, -0.13, 2.42), 16),
    'torso': ((0.25, -1.9, 1.95), (0, -0.05, 1.88), 30),
    'hand': ((0.75, -0.9, 0.80), (0.23, -0.05, 0.72), 28),
    'foot': ((0.6, -0.9, 0.35), (0.09, -0.05, 0.12), 28),
    'backtorso': ((-0.25, 1.9, 1.95), (0, 0.05, 1.88), 30),
    'torso3': ((1.2, -1.5, 1.95), (0, -0.03, 1.78), 30),
    'torsoside': ((1.9, -0.05, 1.85), (0, -0.02, 1.78), 30),
    'back3': ((-1.2, 1.5, 1.95), (0, 0.03, 1.78), 30),
    'arm': ((1.3, -1.1, 1.25), (0.24, -0.02, 1.22), 30),
}
scene.render.resolution_x = size
scene.render.resolution_y = int(size * 1.5)
tiles = []
for vname in views:
    loc, tgt, lens_deg = VIEWS[vname]
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.angle = math.radians(lens_deg)
    p = out.replace('.png', '_%s.png' % vname)
    scene.render.filepath = p
    bpy.ops.render.render(write_still=True)
    tiles.append(p)
from PIL import Image
ims = [Image.open(p) for p in tiles]
sheet = Image.new('RGB', (sum(i.width for i in ims), max(i.height for i in ims)))
x = 0
for i in ims:
    sheet.paste(i, (x, 0)); x += i.width
sheet.save(out)
for p in tiles: os.remove(p)
print('wrote', out)
