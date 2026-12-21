# ACROSS: v0.4 (sculpted)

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
| `godot/across_variant.gd` | Pants, shirt, extras, skin undertone, height, torso width and deformations, set by hand or randomised. |
| `godot/across_skin.gdshader` | The body's skin, with the pants slot. |
| `pants/` | Pants textures and the tools to make more (see Pants below). |

## v0.3 changes

- Torso: wide, shallow and boxy (squared from the front, thin from the side), set lower and closer to the pelvis.
- Hips: wider hip bones and a fleshy, squared lower torso, so there is no thin stalk between ribs and pelvis.
- Ribs: each tilts at its own uneven angle, and they stop well short of the front.
- Arms: about 7% shorter (upper arm and forearm). Hands unchanged. Skeleton and hitboxes follow.
- Small permanent deformities: a slight sideways S in the spine, the right shoulder blade higher, a healed
  kink in the left collarbone, a knot beside the spine, uneven hip crests, a bowed right ulna, a bony lump
  below the left knee.
- Face unchanged.

## v0.4 changes: the face

- The face is modelled on the Hannibal Wendigo's (no antlers): long and narrow, skin pulled tight over the
  skull, high cheekbones standing out to the sides with a sunken, not hollowed-out, shadow beneath, a heavy
  arched brow over deep sockets, a thin sharp nose, thin lips, a defined jaw line, sunken temples. It is still
  the most intact part of the body: no veins on it, and smooth, taut skin.
- Smoother skin on the face: fewer ridges and pores.
- The game mesh keeps the head dense (about 3,600 triangles of the 16,000), so the bone structure holds up.
- The expression is unchanged: relaxed, lids half lowered, lips resting together. The parting between the lips
  is a soft painted line (a cut slit baked into the normal map as a black slot).
- Eleven face blend shapes, so each ACROSS you meet has a slightly different face (below).

## Torso (v0.8)

A deep, round barrel of a ribcage, rounded through the back as well (the back curves out in profile,
peaking a little above mid-cage, and the ribs wrap round it),  with the skin pulled tight over it like a sheet: the ribs sit mostly
below the skin and only their rounded outer faces show, the skin spanning the gaps in shallow, taut runs. Filled out, with a full belly beneath it
(still packed with organs, not sunken). Eleven rib pairs run from the spine around the sides, sloping down
to the front, each one smooth piece, a little jagged: each tilts its own way and some stand further out.
Costal cartilage turns up to the sternum (upper seven), joins the cartilage above (next two, forming the
costal arch) or the rib floats (last two). Sternum with manubrium, notch and xiphoid; collarbones and
shoulder blades lie on the rounded surface; a wasted pectoral fan into the front armpit fold; serratus
slips; segmented rectus abdominis, navel, inguinal grooves. The deformity blend shapes still apply.
Comparisons: `torso_barrel.png`, `torso_taut.png`, `torso_back_round.png`.

## Skin

- Skin detail: built with the HEAVY add-ons (many pores, dark moles, thin black veins; black veins stay off
  the face). `ACROSS_SKIN_ADDONS=none|medium|heavy` picks the level when building. Every build also saves
  `textures/across_body[_grin]_albedo_<level>.jpg`; the medium and none albedos are kept as variations: drop
  one into `skin_detail` on `across_variant.gd` (or list them in `skin_library` for random picks). All levels
  share one UV layout. Comparison: `skin_addons.png`.
- Colour: a soft grey; open, unshaded skin bakes to about #9ea59e (`SKIN` in `sculpt_across.py` is the
  linear value). The Godot `undertone` setting tints it.
- Baked shading in the colour texture, so the body's brutal shape reads even under flat game lighting:
  occlusion from the sculpt itself darkens deep places (between the ribs, under the cage, the eye sockets,
  under the cheekbones, armpits), grooves and creases darken, and bone ridges catch a little light.
  Open skin stays pale. See `body_shading()`.
- Porous skin: a sparse scatter of tiny dark pores everywhere, and a barely-visible web of fine capillaries
  (only a trace on the face). The larger raised veins stay off the face.

## Face types

The face type is chosen at build time with `ACROSS_FACE` (default `wendigo`). Each face type is its own model
file with the same skeleton, animations, hitboxes, blend shapes (except the face ones) and clothing, so it
drops in wherever `across.glb` is used.

| Face type | Model | What it is |
| --- | --- | --- |
| `wendigo` | `across.glb` | The default: modelled on the Hannibal Wendigo's face. Relaxed, blank, eyes hidden. |
| `grin` | `across_grin.glb` | Rough draft. A flat, rounded, mask-like face: a wide grin full of teeth that never goes away, a jutting chin, almond eyes slanted up toward the middle with a blank stare and dilated pupils, no nose (two upright oval holes), skin in folds as if stretched and dragged upward. |

Build another face type:

```bash
ACROSS_FACE=grin python sculpt_across.py && ACROSS_FACE=grin python build_across.py && ACROSS_FACE=grin python pants/make_pants.py
```

Its textures get the face name (`textures/across_body_grin_*`) and its pants textures, made for its own UV
layout, go in `pants/<face>/`. The face blend shapes (`face_*`) are tuned to the wendigo face, so other face
types skip them for now.

## Blend shapes (variation)

On the body and both clothing pieces, each 0 to 1. `across_variant.gd` sets them, and `randomize_look(seed)`
gives each ACROSS a torso width and two to four deformations.

| Blend shape | What it does |
| --- | --- |
| `torso_wide` / `torso_narrow` | torso about 14% wider or narrower |
| `deform_sunken_flank` | a deep hollow in the left side of the cage |
| `deform_rib_shift` | a block of right ribs pushed out and down, out of line |
| `deform_chest_mound` | something pressing up under the upper chest |
| `deform_hip_bulge` | the right hip swollen |
| `deform_back_plate` | the left shoulder blade forced out |
| `deform_belly_twist` | the waist pulled to one side |
| `deform_spine_curve` | the spine bent hard to one side |
| `deform_shoulder_hitch` | the left shoulder hitched up |
| `deform_knee_knob` | a knob on the inside of the right knee |
| `deform_elbow_spur` | a bone spur at the back of the left elbow |
| `face_full` / `face_gaunt` | softer, fuller cheeks / leaner cheeks and temples (never fully hollow) |
| `face_wide` / `face_long` | a broader head / a longer, narrower head |
| `face_nose_long` / `face_nose_flat` | a longer nose / a short, flattened nose |
| `face_brow_heavy` | a heavier, lower brow |
| `face_eyes_deep` | eyes set deeper in the sockets |
| `face_chin_receding` | the chin set back |
| `face_jaw_round` | a rounder, more circular jaw that sits back instead of jutting forward |
| `face_asym` | the left eye and cheek sit a little lower |

In `across_variant.gd` the paired face shapes are one slider each (`face_fullness`, `face_shape`, `nose`,
from -1 to +1), so opposites can't be on together. `randomize_look()` keeps faces close to each other:
the three paired sliders within ±0.6, plus one or two of the other face traits at 0.2 to 0.7.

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

- Pants: none, or any pants texture (see below).
- Shirt: on or off (split, ridden up over the ribs).
- Extras: a wedding ring (right ring finger), a hospital wristband (left wrist).
- Skin undertone: neutral pale, grey-blue, sickly yellow, bruised violet.
- Height: 2.30 to 2.80 m.
- Face: slight differences in fullness, head shape, nose, brow, eye depth, chin and symmetry.

`across_variant.gd` has these as editor settings, and `randomize_look(seed)` picks a mix.

## Pants

**Some ACROSS wear pants and others don't.** Pants are not a separate mesh: they are a texture laid over the
body's own skin by `godot/across_skin.gdshader`. So they bend with every animation and blend shape, can never
clip, and cost nothing extra to draw.

- **Bare:** leave `pants` empty in `across_variant.gd`.
- **Wearing pants:** drop a pants texture into `pants`. For random spawns, put several into `pants_library`;
  `randomize_look()` gives about 65% of them pants (`pants_chance`) and shifts the colour a little each time
  (`pants_tint`), so one texture reads as several pairs.
- **A pants texture** is an RGBA PNG in the body's UV layout: colour is the cloth, alpha is where it covers.

Ready-made, in `pants/`:

| Texture | Look |
| --- | --- |
| `work_trousers.png` | drab work trousers, torn off at mid-shin, a hole at the knee |
| `jeans.png` | faded blue jeans to the ankle, worn knees |
| `hospital_pants.png` | pale green scrub pants, too short |
| `cutoff_shorts.png` | khaki cut down to ragged shorts |
| `pyjama_bottoms.png` | striped pyjama bottoms |
| `rags.png` | what is left of a pair: ragged, full of holes |

**Making more outfits.** `pants/outfits.json` describes each one in body terms (waist and hem heights, colour,
stripes, holes, wear); copy an entry, change it, and run `python pants/make_pants.py`. It uses
`pants/body_position_map.npz`, which `build_across.py` writes: where on the body each texel sits. To paint one
by hand instead, paint over `pants/body_uv_layout.png` (use `body_position_preview.png` to find the legs:
its colours are positions) and keep the alpha for coverage. If the model is rebuilt, its UVs change, so
regenerate the pants textures with `make_pants.py`.

## Rebuilding

Needs Blender 5.x as the `bpy` Python module (Python 3.13) with numpy, scipy, scikit-image and pillow.

```bash
python sculpt_across.py
```

```bash
python build_across.py
```

```bash
python pants/make_pants.py
```
