# Characters: models and portraits

Where the model notes and the style reference disagree, the model notes win.

## Model construction

_Merged from `docs/project/character-model-notes.md`._


This replaces the box-segment models. Where it differs from earlier notes, this file wins.

### How the people are built now

`tools/build_humans.py` builds every character on the MakeHuman base body, which is **CC0** (public domain, free for commercial use). The data is copied into `tools/mh_data/`, the source is github.com/makehumancommunity/makehuman, and the licence sits next to the data. Rerun `python3 tools/build_humans.py [ids]` after any change; the whole cast takes about 40 seconds.

(Note for this repository: `tools/mh_data/` is left out because of its size, 126 MB. Get it from the MakeHuman repository above to rebuild characters.)

- **Anatomy:** a real skull, eye sockets, a nose with nostrils, lips, a jaw and ears. Hands have fingers. Bodies have proper proportions. About 30–40k triangles per character.
- **Build per character:** the `macro` sliders set gender, age, muscle, weight, height and ethnicity. The `targets` reshape the face and body: jaw, chin, nose, cheeks, brows, lips, eye bags, head shape and more. Every character is then scaled to their exact height.
- **Smooth skinning:** each vertex is weighted to up to 4 bones, so shoulders, elbows and knees bend without seams. It uses the same 17-bone skeleton plus a jaw, with the same rest pose, so every existing animation still fits.
- **Textures (512×512):**
  - The skin is painted with the face: brows, lash lines, lips, blush, freckles, stubble or beard, eye-socket shadow and baked light.
  - Close-fitting clothes are painted on by body region: shirts, jeans, socks, belts and buttons. Patterns (denim, plaid, stripes, knit, puffer quilting) run continuously across seams.
- **3D clothes, where thickness shows:**
  - **Jackets, coats, cardigans and the puffer:** shells over the body with folded-back cuffs, hems and collars.
  - **Skirts, dresses and coat tails:** built on MakeHuman's skirt helper.
  - **Shoes:** shells with toes smoothed away and flat soles.
- **3D hair:**
  - A cap over the skull with a hairline, with strands flowing from the crown.
  - Long hair from MakeHuman's hair volume, cut to length and kept clear of the face, with ragged alpha tips.
  - Ponytails and pigtails as tubes with ties. Bangs as a lower hairline over the forehead.
- **Also:** eyeballs with irises, teeth, tongue, lashes and a dark mouth interior (seen when the jaw opens). Glasses, caps and party hats.
- **Louis:** the Brute arm is the real arm inflated three times, lumpy and swelling into the shoulder. It's drawn in the moving-flesh material, and the cardigan is torn open around it.
- **The ACROSS:** an emaciated body with ribs and spine pushed out, a hollowed stomach, white eyes, and a brand on the hip.
- **The photo cast** (`assets/characters/photo/`) is built the same way. Re-shoot the photos with `tests/photo_studio.tscn`, then run `tools/frame_photos.py`.
- **Old builder:** `tools/build_characters.py` no longer touches these models. Use `--legacy` to rebuild the old box versions.

### Talking instead of portraits

- **The dialogue box** shows only the speaker's name.
- **The speaker talks:** `TalkModifier` (`scripts/characters/talk_modifier.gd`) runs on every character model.
  - **Jaw:** opens and closes with the text as it types out. Wide on vowels, closed on b/m/p and pauses.
  - **Head:** nods and tilts, harder on "!" and "?".
- **Hands, while standing,** depend on the line's `mood`:

| Mood | Gesture |
|---|---|
| neutral | an open hand turning out |
| angry or shout | chopping beats |
| scared or panic | hands up and shaking |
| cry or sad | a hand to the face, shoulders shaking |
| happy | both hands |

- **Matching speakers to models:** the speaker id is matched to the model id (`norah_worn` speaks as `norah`). Set `speaker` on a CharacterModel to override it.

### Still to model: Bellemood (a CROSS)

- **Who:** a CROSS named "Bellemood", its demon name. He stands at the head of the chapel, on the altar stage.
- **Look:** a white priest's alb under a red chasuble. A large cross has burnt through the robe and chasuble, showing the burning cross on the centre of his chest, with a little steam rising from it.
- **Status:** to be added to `CAST` in `tools/build_humans.py`.

### Norah: dropping off ledges (Oct 27)

- **airborne:** knees tucked, arms out for balance. It plays once she has been falling for a moment.
- **land_hard:** about 1 s. She buckles into a deep crouch with a hand to the floor, then pushes back up. Controls lock for 0.85–1.4 s depending on the height.
- **The rule:** any drop over 0.45 m (`stun_drop` in `player.gd`). Steps don't trigger it.

## Target model style

_Merged from `docs/project/model-style-reference.md`._


The user shared a reference image of a zombie in a torn grey jacket, dark tee and jeans: a late PS1 / early PS2 survival-horror model (Resident Evil / Silent Hill era). **This is the target look for character models, the ACROSS above all.**

### What defines the look
- **The texture carries the detail, not the mesh.** Low-poly body (roughly 800–1,500 triangles); folds, seams, tears, grime and the face are painted in.
- **Photo-like, hand-painted textures** with baked lighting: shadows under the collar, in folds, around the eyes and mouth.
- **Clothes are simple shells** that hang stiffly: an open jacket as flat panels, a hem that sits off the body, a rigid collar.
- **Grime everywhere:** dirt, blood streaks and stains layered on the cloth and skin, with worn, bleached edges.
- **Muted, desaturated palette:** greys, browns, faded denim; skin a sickly, blotchy tone.
- **The face is mostly texture:** sunken painted eye sockets, a dark mouth, sharp painted cheekbones on a simple head.
- **Slightly soft texture sampling** at a low resolution, so it reads as a rough painting rather than crisp pixels.

### What it means for the current models
- The MakeHuman bodies (30–40k tris, procedural painters) are far more detailed in geometry and cleaner in texture than this. Moving to this style means:
  - decimating to a low-poly mesh while keeping the skeleton and animations
  - baking light, ambient occlusion and grime into larger, dirtier textures
  - adding torn, stained variants of the clothing painters
- **Keep the ACROSS lore:** pale, starved skin over bone, full-bright white eyes, the smoking hip brand. Take the *rendering style* (painted, grimy, low-poly, clothing torn and bloodied) from the reference, not the rotting-zombie flesh, unless the user says otherwise.

### Hero characters: RE4 / Silent Hill 3 look (user, 2026-11-04)

For Norah (and likely the other leads), the user shared RE4 cutscene stills (Leon, Ashley) and a Silent Hill 3 still (Heather) and asked for "this style of model". What defines it, as distinct from the zombie reference:
- **Mid-poly PS2 hero model** (roughly 5–10k tris), smooth-shaded, with a detailed head; still far below MakeHuman's 30–40k.
- **Hair as layered alpha-card clumps:** chunky, painted strands with soft ragged edges, bangs falling across the face.
- **Photo-sourced face texture:** realistic skin with baked soft shadow under the brows, nose and jaw; heavy-lidded, slightly tired eyes; subtle lip colour.
- **Clothes:** knit and fabric textures with baked folds; stiff collars (turtleneck, vest collar); straps, belts and buckles as modelled detail.
- **Lighting and grade:** low-key, warm-green or sodium cast, strong rim or bloom light, desaturated; soft focus.
- Should still sit in the game's 320×240 PS1 pipeline, so detail must read at low resolution; texture over geometry.

Status: logged. First attempt on Norah requested 2026-11-04; blocked because that session had no copy of the game project (the build tools and MakeHuman data weren't in the workspace).

## Portrait spec

_Merged from `docs/project/portrait-spec.md`._


Whenever portraits are requested for a character, deliver all 12 frames:

| Expression | Closed | Talking |
|---|---|---|
| Neutral | ✓ | ✓ |
| Happy | ✓ | ✓ |
| Scared | ✓ | ✓ |
| Screaming | ✓ | ✓ |
| Crying | ✓ | ✓ |
| Brave / determined | ✓ | ✓ |

### Photo-based portraits (decided 2026-11-04)

The user sends a real photo for each character, and the portrait is built from it.

**Style:**
- **Realistic.** Keep the photo's own shading, features and skin texture. Don't posterize or smooth them away; a flat 4-tone ramp was tried and rejected as going too far.
- **Format:**
  - 96×112 px, facing left (mirrored)
  - up to about 48 colours
  - dark brown outline
  - transparent background

**Matching the character's design:**
- The photo is adjusted to match the written design rather than the other way round. For Kenneth that meant:
  - hair cut short
  - beard trimmed to stubble
  - irises tinted blue
  - black puffer collar added
- Where the photo has longer hair than the design, the short cut is mostly filled in by hand and can read a bit like a cap. Photos with hair already close to the design come out best.

**Expressions:**
- **How they're made:** each one is a warp of the same photo, so the real features move instead of being repainted. For scared: brows raised and pulled in, eyes stretched taller, jaw dropped with the lips parted.
- **Planned warps for the others:**
  - Happy: cheeks up, eyes narrowed, mouth corners up.
  - Screaming: a big jaw drop, brows pushed up hard, eyes wide.
  - Crying: inner brows lifted, eyes narrowed and wet, mouth corners down.
  - Brave: brows lowered and pulled together, jaw set, lips pressed.
  - Talking frames: the closed frame with the jaw dropped a few pixels.
- **Limit:** big expressions (screaming, smiling) look stretched from a single photo. Photos of the person actually making each face give better results.

**Tool:** `kenneth_real.py <photo> <out.png> [mood]`. It's still Kenneth-specific: the crop and the eye, mouth and face coordinates are set by hand per photo.

**Status:**
- Kenneth: neutral and scared are done and approved (2026-11-04). The other 10 frames are not made yet.

### In game

- Portraits are currently **not shown** in the dialogue box. Since 2026-11-02 the box shows the speaker's name only, and the 3D character talks. Where photo portraits will be used is still to be decided.
- The earlier layout, kept for reference:
  - busts in the bottom corners with name plates
  - the right-hand speaker mirrored
  - "Stranger" on the plate for unnamed characters
- ACROSS brands are the only bright colour in any portrait.

### Old generator

- `tools/make_portraits.py` makes the older pixel-art busts (about 96×112, three-quarter view, cluster shading, dark brown outlines). It's deterministic.

### Notes from the prologue cast

- **The Stranger (an upper demon):**
  - He has a small cross burned through his sweater on the back of his right shoulder. It moved there from his left thigh on 2026-10-26.
  - It's visible on his in-game model and smokes during the drive.
  - Adaline asks about it; he never answers.
  - It doesn't appear in the bust portraits.
