# ACROSS: v0.2 (sculpted)

The most common monster: a pale, stretched, 2.55 m human. The face stays relaxed and blank,
the movement is slow, steady and calculated. Design brief and concept sheet: see the
"ACROSS concept sheet" artifact. v0.1 (the first low-poly tube model) is kept in `v0.1/`.

## What's here

| File | What it is |
| --- | --- |
| `sculpt_across.py` | The high-detail sculpt, built from anatomy shapes (ribs, sternum, tendons, muscle strands, skull, hands with the extra finger joint). It adds veins, skin ridges, pores, muscle fibres and colour, plus the clothing and extras. Writes `across_sculpt.npz` (about 1.6 M triangles for the body; not committed, rebuild it). |
| `build_across.py` | Makes the game model: decimates the sculpt, bakes colour, normal and AO maps from it, skins it to the skeleton, adds hitboxes and animations, and exports `across.glb` and `across.blend`. |
| `rig_across.py` | The shared 51-bone skeleton and the animations. |
| `render_check.py` | Renders views of the sculpt or the glb, for checking. |
| `across.glb` | The game model, for Godot. |
| `across.blend` | The same in Blender, with the high-poly sculpt kept in the `sculpt_highpoly` collection and hitboxes in `hitboxes`. |
| `textures/` | Baked maps: `*_albedo`, `*_normal` (and `*_ao`, not committed). |
| `hitboxes.json` | Hitbox capsules (bone, zone, damage, ends, radius). |
| `godot/across_hitboxes.gd` | Builds the hitboxes on a Godot instance from `hitboxes.json`. |
| `godot/across_variant.gd` | Clothes, extras, skin undertone and height, set by hand or randomised. |

## Skeleton

51 bones: `hips`, `spine`, `spine_mid`, `chest`, `neck`, `head`, `jaw`; and on each side (`.L`, `.R`)
`shoulder`, `upperarm`, `forearm`, `hand`, four fingers with three bones each (`finger0_1` to `finger3_3`),
`thumb_1`, `thumb_2`, `thigh`, `shin`, `foot`, `toe`. `spine_mid` is there so the torso can shift
underneath, and `jaw` drops the mouth slack without the rest of the face moving.

## Animations (30 fps)

`idle_still`, `walk_pursuit`, `scan`, `turn_staged`, `reach_grab`, `jaw_open`, `hit_absorb`.
Still to make: `duck_door`, `step_over`, `grab_tear`, `knockdown`, `rise_precise`, `death`.

## Hitboxes

Capsules a little larger than the thin limbs, so they can be hit at low resolution.

| Zone | Parts | Damage |
| --- | --- | --- |
| head | head | ×3.0 |
| neck | neck | ×1.5 |
| torso | chest, ribs, belly, pelvis | ×1.0 |
| leg | thighs, shins | ×0.7 |
| arm | upper arms, forearms | ×0.6 |
| hand, foot | hands, feet | ×0.4 |

In Godot, add a `Node3D` with `across_hitboxes.gd` under the instanced `across.glb`. Hits land on
`Area3D`s on collision layer 5; read `get_meta("zone")` and `get_meta("damage")`.

## Variations

All share one skeleton, so every animation works on every variant.

- Clothes: bare, trousers (too short, torn), or trousers and shirt (split, ridden up over the ribs).
- Extras: a wedding ring (right ring finger), a hospital wristband (left wrist).
- Skin undertone: neutral pale, grey-blue, sickly yellow, bruised violet.
- Height: 2.30 to 2.80 m.

`across_variant.gd` has these as editor settings, and `randomize_look(seed)` picks a mix.

## Rebuilding

Needs Blender 5.x as the `bpy` Python module (Python 3.13) with numpy, scipy, scikit-image and pillow.

```bash
python sculpt_across.py
```

```bash
python build_across.py
```
