# The ACROSS: 3D model v0.1 (rough draft)

The common enemy for Crossed, built from the rough draft concept sheet. It's a first pass to judge the proportions and movement, not final art.

![Front, side, back and face](preview.png)

## Files
| File | What it is |
|---|---|
| `across.glb` | The model for Godot 4: mesh, skeleton, skin weights, texture and animations in one file |
| `across.blend` | The same model as a Blender 5.3 file, to open and keep working on (texture packed in) |
| `across_albedo.png` | The game texture: 256×256, lighting and ambient occlusion painted in |
| `across_paint_1024.png` | The painted texture at 1024×1024, before lighting: the source to repaint from |
| `build_across.py` | The script that builds all of the above |

## Build
| | |
|---|---|
| Height | 2.55 m standing, with legs about 55% of the height and fingertips at mid-shin |
| Triangles | 1,768 |
| Skeleton | 51 bones, including a jaw bone and a mid-torso bone. Each finger has three bones and four visible segments; the last one hooks inward. |
| Texture | One 256×256 texture with lighting baked in, meant to be drawn unlit or with the game's PS1 shader |
| Facing | +Z in Godot (the glTF default) |

## Animations
| Clip | Length | What it does |
|---|---|---|
| `idle_still` | 6 s loop | Near-motionless: a slow rise of the torso, and something shifting under the skin |
| `walk_pursuit` | 1.6 s loop | The steady, placed walk, in place. Arms still, head level. About 1.3 m/s when moved forward. |
| `scan` | 6 s loop | Stands in a doorway; the head turns, holds, turns the other way |
| `turn_staged` | 3 s | Head first, a pause, then the shoulders, then the hips |
| `reach_grab` | 2 s | One exact reach, quick only over the last stretch; the fingers close |
| `jaw_open` | 2 s | The jaw falls slack, far wider than a human's. The face stays relaxed. |
| `hit_absorb` | 1.6 s | A pause and a steady reset; no flinch |

## Using it in Godot
Drop `across.glb` into the project. In the import settings, keep the animations, and set the looping clips (`idle_still`, `walk_pursuit`, `scan`) to loop. The texture already contains its lighting, so give the mesh an unshaded material or the PS1 shader.

## Rebuilding
The model is built by script, so changes to proportions, the texture or the animations are made in `build_across.py` and rebuilt:

```bash
pip install bpy numpy pillow
```

```bash
python build_across.py
```

`bpy` is Blender as a Python module (Blender 5.3 needs Python 3.13). The script can also be run inside Blender: `blender -b -P build_across.py`.

## Known rough edges in v0.1
- The open jaw is a dark slot with no inner mouth, teeth or tongue.
- The hands are simple, and closing them for the grab makes a rough fist.
- No clothing variants yet: the bare body only.
- The jaw and mid-torso layers are full-body clips, not additive layers yet.
