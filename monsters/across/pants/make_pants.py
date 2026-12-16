"""Makes pants textures for the ACROSS body's pants slot.

Each outfit in outfits.json becomes <name>.png: an RGBA image in the body's UV layout. Colour is the cloth,
alpha is where the cloth covers the skin. In Godot, across_variant.gd lays it over the skin (across_skin.gdshader).

The textures are made from body_position_map.npz (written by build_across.py), which says where on the body
each texel is, so an outfit is described in body heights (waist, hem) rather than painted onto the UV islands.
A hand-painted texture works too: paint over body_uv_layout.png, keep the alpha for coverage.

Run:  python make_pants.py            (all outfits)
      python make_pants.py jeans rags (just these)
Needs numpy and pillow.
"""
import json, math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))

def noise3(P, freqs, amps, seed):
    r = np.random.default_rng(seed)
    out = np.zeros(P.shape[:-1])
    for f, a in zip(freqs, amps):
        for _ in range(6):
            d = r.normal(size=3); d /= np.linalg.norm(d)
            out += a * np.sin(P @ d * f * 2 * math.pi + r.uniform(0, 6.3))
    return out / 6

def make(name, o, pos, inside):
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    ax = np.abs(x)
    seed = sum(map(ord, name))
    # coverage: from the waist (a little higher at the back) down to a hem that can be torn ragged
    rag = o.get('ragged', 0) * (0.012 * np.sin(np.arctan2(y, ax - 0.088) * 9 + seed) + 0.008 * np.sin(np.arctan2(y, ax - 0.088) * 23))
    waist = o['waist'] + 0.015 * (y > 0.02)
    cover = (z < waist) & (z > o['hem'] + rag) & (ax < 0.18)          # |x| < 0.18 keeps the hanging hands bare
    for hx, hy, hz, rx, ry, rz in o.get('holes', []):
        cover &= ((x - hx) / rx) ** 2 + ((y - hy) / ry) ** 2 + ((z - hz) / rz) ** 2 > 1
    # cloth colour: folds that run around the legs, wear at the knees, darker seams and waistband, frayed edges
    base = np.array(o['colour'], float)
    col = np.broadcast_to(base, pos.shape).copy()
    if 'stripes' in o:
        stripe = (np.mod(x + 1.0, o['stripe_period']) < o['stripe_width'])
        col[stripe] = o['stripes']
    folds = noise3(pos * np.array([1, 1, 0.25]), [14, 32], [1.0, 0.5], seed)
    col *= (1 + o.get('folds', 0) * folds)[..., None]
    knee = np.exp(-((z - 0.76) / 0.07) ** 2) * np.clip(-(y + 0.02) / 0.04, 0, 1)
    col = col + (0.75 - col) * (o.get('knee_wear', 0) * knee)[..., None]
    seam = (np.abs(y + 0.008) < 0.004) & (ax > 0.10) | (ax < 0.004) & (z > 1.30)
    col[seam] *= 1 - o.get('seam', 0)
    band = (z > waist - 0.035)
    col[band] *= 1 - o.get('waistband', 0)
    flat = name.startswith('test_')       # test_* outfits are one flat colour, to check the slot works
    if not flat:
        edge = cover & ~(z > o['hem'] + rag + 0.012)
        col[edge] = col[edge] * 0.6 + 0.4 * np.minimum(base * 1.5, 1)   # frayed threads at the hem
    if not flat:
        col *= (1 + 0.04 * noise3(pos, [140], [1.0], seed + 1))[..., None]  # weave
    a = cover.astype(float)
    rgba = np.concatenate([np.clip(col, 0, 1), a[..., None]], -1)
    rgba[~inside, 3] = a[~inside]       # padding keeps the coverage so filtering doesn't fringe the edges
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(HERE, name + '.png'))
    print('%-16s covers %.0f%% of the body texels' % (name, 100 * (cover & inside).sum() / inside.sum()))

def main(names):
    # ACROSS_FACE=grin (or another face type) writes that model's pants into pants/<face>/, from its own layout
    face = os.environ.get('ACROSS_FACE', 'wendigo')
    global HERE
    if face != 'wendigo':
        HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), face)
    d = np.load(os.path.join(HERE, 'body_position_map.npz'))
    pos, inside = d['pos'].astype(np.float64), d['inside']
    outfits = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'outfits.json'))).items() if not k.startswith('_')}
    for name, o in outfits.items():
        if not names or name in names:
            make(name, o, pos, inside)

if __name__ == '__main__':
    main(sys.argv[1:])
