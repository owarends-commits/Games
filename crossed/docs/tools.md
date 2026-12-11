# Browser tools

Combat Playground, Map Designer, Item Modeler and Character Creator. Page copies live in `tools/`.

## Combat Playground, Map Designer, Item Modeler

_Merged from `docs/project/tools-roadmap.md`._


### Combat Playground (https://claude.ai/artifact/FzEykM1KVDwwpKjrgcwXzv) — v2, Nov 4 (now v14)

A browser sandbox for testing combat outside the game code, playable on the Chromebook. It re-implements the rules in combat-design.md rather than running the Godot scripts, so values tuned here have to be carried into the game by hand ("Copy changed values" gives the JSON).

- **Fighting:**
  - **Norah:** aim with feet planted, a 5-chamber revolver with a hammer delay, per-round reload, shove, dodge roll with i-frames, stumbling when hit.
  - **Enemies:**
    - ACROSS: erratic quadruped with a lunge.
    - Louis (Brute): haymaker; rake once the big arm is gone; no flinch mid-swing except from a head shot, a leg shot or losing a limb.
    - Dummy: Brute stats, no AI.
  - **Hit zones and crippling:** limbs blow off at the joint above the hit; one leg gone means dragging, both means crawling.
- **Repeatable tests:**
  - **Scenarios:** 9, seeded so each run plays out the same way. Louis in the open; Louis at 2 m with 2 bullets; Louis in the bedroom; hold the door; 3 ACROSS in a corridor; Louis + 2 ACROSS; no bullets; chapel with 5 ACROSS; the imported map's own markers.
  - **Ammo budget mode:** the Chapter One supply, 5 loaded + 7 spare.
  - **Run stats:** time, shots, accuracy, head shots, limbs taken, damage taken, dodges and how many saved her, shoves, ammo left. A result card shows at the end, and the last 20 runs are kept in a table you can copy.
- **Seeing what's happening:**
  - **Overlays:** attack reach rings (yellow while winding up, red on the hit frame), the aim-assist cone, a dodge timeline marking where an attack landed, and a log of every attack check.
  - **Time controls:** pause (P), step one frame (.), slow motion (T).
  - **Replay:** the last 10 seconds, from a free camera (Y).
- **Matching the game:**
  - **Camera modes:** over the shoulder; fixed cameras with tank controls; fixed cameras with camera-relative movement that keeps its heading through a cut. In the fixed modes, aiming auto-targets and W/S aims high or low.
  - **Rooms:** open arena; Norah's house (bedroom + living room); corridor with side rooms; chapel nave.
  - **Map Designer import:** walls with door and window openings, floors, stages, furniture-sized props, cameras, lights and spawn/enemy markers.
  - **Doors:** E opens, slams and closes them. Louis bashes a closed door (3 hits) and the ACROSS scratch at it. Wardrobes, bookshelves and crates are pushed with E presses.
  - **Pathing:** enemies route through doorways.
  - **Sound:** all synthesized. Shot, hammer click, reload, Louis's wind-up grunt and footsteps, the ACROSS shriek and chitter, flesh and limb hits, doors.
- **Quality of life:**
  - **Saved settings:** named slots for the whole panel.
  - **Controller:** sticks, LT/RT aim and fire, X/Y/B/A, Start pause, Back replay.
  - **Touch:** a stick and buttons.
- **Tested:** since v14 (Nov 5), headless against the real three.js r128 with software WebGL, so Claude can screenshot it. three.js is fetched by a sparse git clone of mrdoob/three.js at tag r128, because the CDN and npm are blocked here. The game repo is github.com/owarends-commits/Games (`crossed/`).
- **Not yet in it:** accurate character models, a notes section, BCROSS variants other than the Brute, CCROSS, bosses, and an attack for a legless ACROSS.

#### v14 polish (Nov 5)
- **Norah's model:** the user chose to keep the playground's box Norah. `norah.glb` from the repo was tried and then removed.
- **Settings panel:**
  - **Tabs:** Play, Norah, Enemies, Stealth, World. Within each, sections are smaller (for example ACROSS movement, attacks, grabs, and body & wounds). The first section of a tab starts open and the rest are collapsed.
  - **Search:** "Find a setting…" filters every tab.
  - **Reset:** double-click a slider's label to put it back to its default.
  - **Remembered:** the open tab and sections.
  - **Narrow screens:** the panel starts hidden below 1100 px wide.
- **HUD:**
  - **Log:** 5 lines that fade after about 5 s. A scenario load no longer spams "Spawned …".
  - **Run stats line:** smaller and dimmer.
  - **Live enemy list:** moved to World → Time & debugging.
- **Lighting:**
  - **Lighting strength slider:** default 1.6. It scales the ambient, moon and room lights, but not the stealth light values.
  - **Fill light:** a soft light above Norah so she reads.
  - **Fog:** 0.045 → 0.03.
  - **Flashlight:** on L, adding +0.3 to her visibility.
- **Frame rate:**
  - **Merged meshes:** body boxes on the same joint are merged into one mesh, so draw calls drop from about 600–900 to 250–360 in the busy scenarios.
  - **Particles:** blood pools, sprays and brand smoke are instanced (one draw call each, no per-puff allocation), which fixes a geometry leak from the smoke.
  - **HUD updates:** only when text changes.
  - **Readout:** optional, under World → Look.
- **ACROSS movement, calmer by default:**
  - **Sliders:** turn 520 → 300 °/s, heading wander 0.8 → 0.35, bursts 0.8–1.7 s, stalls 0.2–0.5 s, and they shuffle at 30% speed during a stall instead of stopping dead. Trips 0.4 → 0.22, falling after a lunge 0.4 → 0.3, jerkiness 1.0 → 0.5.
  - **Smoothing:** heading wander now eases in and retargets every 0.35–0.95 s. Body twitch retargets every 0.15–0.6 s and eases in more slowly.
- **Settings storage:** only values that differ from the defaults are saved. A one-time v14 migration resets the changed ACROSS movement values and the fog for existing browsers.
- **Camera:** the shoulder offset shrinks when a wall is on that side, and the lens stays 0.25 m off walls. The clinic scenario now starts inside the hallway (z 3.1), not in the entrance.
- **Push:** checked against v13. Shove, furniture push (E) and the grab push-off behave the same.

### Map Designer (https://claude.ai/artifact/7jF5UaMLE7bqX1BqxHfUhk)

Lay out maps in plan or 3D: walls, floors, props, cameras with trigger zones, lights and notes for Claude.

#### Version 6 (Oct 27)
- **Default start: the chapel.** This is the user's "Sample cabin" export (kept in `data/maps/exports/`), with everything their notes asked for. Built by `tools/make_default_chapel.py`.
  - **Walls:** worn white boards inside, ruined white boards outside.
  - **Stairs:** both flights are concrete, and the second one goes down to a new dark Basement (with a few searchable things in it).
  - **Bellemood:** the figure on the stage.
  - **Stage:** 0.6 m, at the head of the chapel, with steps at both front corners. The altar and the Mass things sit on it.
  - **Roofs and ceiling:** a ceiling and a gable roof over the chapel, and a shed roof over the upstairs room.
  - **On first open:** if the browser's autosave holds only their original objects, the chapel opens in its place (Undo brings the old copy back). Otherwise their map is kept, and MAP → "Load the default chapel" loads it.
- **Textures:** the game's own textures are embedded (`designer_library.py`), 132 in all.
  - **md:** the designer basics in their game versions.
  - **v11:** woods, tiles, ground, exteriors.
  - **v12:** church, office, graveyard, plants, fabrics, storage, and the whitewash set.
  - **Size:** some textures cover more than a metre (`assets/textures/v12/sizes.json`). `whitewash_ruined` spans 8 × 2.5 m, so its 3–4 torn sections don't repeat often.
- **Asset library:** 206 assets in `tools/designer_library.py`, which also writes `data/maps/designer_assets.json` for the game. The old ones were rebuilt with textures and more detail.
  - **Categories:** indoor, storage (searchable), church, Mass and altar items, office, outdoor, shrubs and flowers (dead ones too), graveyard.
  - **Browsing:** there's a search box and collapsible groups.
  - **SEARCH tag:** Norah can search the asset. Props get "Searchable" and "What's inside", the plan marks them with a gold magnifier, and the export lists them.
  - **LIGHT tag:** the asset glows (lamps, candles, the cemetery lamp post, the grave lantern, church sconce, pendant, chandelier, candelabra, and the red sanctuary lamp). It lights the 3D view and becomes an OmniLight in the game.
- **New tools:**
  - **Stage / platform (P):** height, top and side textures, and sets of steps on any edge. The open edges are a ledge.
  - **Ceiling (I):** has a height.
  - **Roof (O):** gable, hip, shed or flat, with pitch, ridge direction or high side, overhang and gable-end texture. In the plan, roofs and ceilings are picked by their outline; the 3D view has a "Roofs & ceilings" toggle.
  - **Quick roofs and ceilings:** a selected floor, or several selected walls, has "Add roof / ceiling over this".
- **Stairs:**
  - **Up or down:** "Goes to" can pick a basement. The floor they start on gets the hole.
  - **Texture:** stairs have their own texture setting.
  - **Shortcut:** "Make them go down to a new basement".
- **Levels:** levels can be marked "Dark (no light)". The 3D view then shows them dimmed, and the export lists them.
- **Walls:** the inspector now names the face that actually looks into the room. The Room tool winds walls so face A is inside; it used to put the outside texture on the inside.
- **Bellemood figure:** a stand-in for the CROSS (see character-model-notes).

#### Floors and basements (v5)
- **Floor stack:** top right of the view, with **+ Floor** and **+ Basement**. Switch floors with PageUp / PageDown or `[` / `]`.
- **OTHER FLOORS:** controls the ghosting in the plan.
- **3D cutaway:** hides the floors above the one you're editing.
- **Copy walls:** in the MAP tab.

**Game side:** `tools/build_ch1_map.py`.
- **Levels:** walls, floors and props sit at their level's elevation, and upper floors get collision.
- **Stairs:** up or down, textured, with a walkable ramp. Stairwell holes are cut.
- **Stages:** box plus collision, with steps that have ramps.
- **Ceilings:** built from the map.
- **Roofs:** written as .obj files in `assets/meshes/designer_roofs`.
- **Lamps:** asset lights become OmniLights. Chapter One's hand-lit lamp, nightstand and streetlight stay as they were unless set lit.
- **Searchables:** they get Marker3Ds under Map/Searchables.
- **Textures:** they resolve from md, then v11, then v12.

#### The ledge drop (game)
- **The rule:** any drop of more than 0.45 m (`stun_drop` in `player.gd`) ends in a hard landing.
- **The animations:** Norah's `airborne` pose while falling, then `land_hard`: a crouch with a hand to the floor and a woozy beat.
- **The stun:** controls are locked for about 0.9–1.4 s, with a thud and a small shake.
- **Steps:** walking down steps never triggers it.
- **Test:** `tests/ledge_drop.tscn`.

### Item Modeler (https://claude.ai/artifact/AsEEzP48H6wrtQ46HVig25)

A 3D tool for the items Norah finds.

- **Starter items:** all 12 Chapter One items: flashlight (and the dead one), D batteries, half battery, revolver, .38 rounds, pills, rosary, house keys, truck keys, journal, photo.
- **Shapes:** box, cylinder, cone, sphere, ring, tube, wedge, card/paper and capsule.
- **Editing:** move / rotate / size gizmo (W/E/R) with snapping, multi-select (Shift), duplicate, mirror, delete, sizes in cm, a hand for scale.
- **Surfaces:** finishes (matte / metal / glossy / glass / glow), 20 built-in item textures, a pixel painter, picture import.
- **Pins:** PIN NOTE (P): a **note for Claude** or an **examine point** (text the player reads).
- **PLAYER VIEW:** previews the inspection. "Save this pose" sets how the item first faces the player.
- **Saving:** undo/redo, autosave, "Send to Claude" downloads JSON.

#### In the game (added Oct 27, from the user's export of 17:34)
- **Import:** `python3 tools/import_items.py <export.json>`, then Godot `--import`.
  - It writes `data/items/items.json` and bakes the textures to `assets/textures/items/`.
  - It prints any "notes for Claude".
- **Builder:** `scripts/items/item_models.gd` (`ItemModels`), with the shaders `ps1_item` and `ps1_item_glass`.
- **Viewer:** `scripts/ui/item_viewer.gd` (`ItemViewer`).
  - Arrows turn the item, Shift+Up/Down zooms, and the mouse drags.
  - X (pad Y) steps through the examine points.
- **Where it shows:** the pickup card, the items screen preview (ITEMS / KEYS / FILES), and the X inspect view.
- **Photos and Louis's journal:** photos use the photo model with the real picture printed on it. Louis's journal is the journal model with a black leather cover.
- **Text:** item names and descriptions come from the export.

**Still to do:** the new in-game inventory UI. The user will send a picture of the layout they want. (Built since: the items screen, `scripts/ui/items_screen.gd`.)

Copies of both tools' HTML are kept in `tools/map_designer.html` and `tools/item_modeler.html`.

## Character Creator

_Merged from `docs/project/character-creator.md`._


Link: https://claude.ai/artifact/KYV7huwhLpmzP3A186gA7t
(A copy of the page is in `tools/creator/character_creator.html`.)

Builds and dresses characters on the game's own MakeHuman body, so what it shows is what the game builds.

### Tabs
- **START:** the whole cast as starting points (Norah, Kenneth, Adaline, the Stranger, Rachel, Marcus, Denise, the parents and kids, Louis, the ACROSS, the photo versions), a blank average person, Randomize, name / game id / height, and characters saved in this browser.
- **BODY:**
  - 12 body types: Average, Slim, Athletic, Muscular, Heavyset, Stocky, Curvy, Lanky, Frail elder, Child, Teen, Gaunt.
  - Build: female ↔ male, age, muscle, weight, proportions; heritage mix (European / African / Asian).
  - 33 sculpting sliders: torso (shoulders, V-shape, length, chest, muscle, bust, belly, tone), hips and neck, arms, legs, hands and feet.
- **FACE:**
  - 8 face presets (Soft round, Long narrow, Square jaw, Sharp, Heart, Weathered, Wide-eyed, Heavy brow) and every cast member's face.
  - Head shape (7 shapes with a strength) and 53 sculpting sliders: head, brows and eyes, nose, mouth, cheeks / jaw / chin, ears.
  - Resting expression: the game's 8 moods (determined, worried, scared, warm, happy, stern, menace, feral), mixable.
  - Painted features: brow thickness, lash line, lip fullness and width, hollow eyes.
- **HAIR:** 16 presets (bald, horseshoe, buzz, short, fringe, kid's mop, curly, thinning, two bobs, shoulder, long, long with bangs, waist length, ponytail, pigtails), style details (hairline, length, tail length, bangs, hair tie), hair / brow / beard colours, stubble and beard.
- **SKIN:** skin tones, blush, pallor, freckles, eye colours, lip colours.
- **CLOTHES:**
  - 12 outfits (jeans & tee, flannel, winter puffer, cardigan & slacks, office, long coat, sundress, church clothes, pyjamas, work overalls, scrubs, ragged) plus every cast outfit.
  - Slots: top, trousers, jacket / coat, skirt / dress / coat tails, shoes, socks / tights. Each has types, fabric (cotton, denim, plaid, stripes, knit, puffer), colours and fit sliders (sleeves, hem, neckline, buttons, chest print, leg length, waist, belt, open front, collar, thickness, shoe height).
  - Accessories: glasses, baseball cap, party hat.
- **SEND:** notes for Claude, "Send to Claude" (stored in the artifact's database, collection `characters`), and the same character as copyable JSON.

The view has full body / upper / face / back cameras, a turntable and a PS1 look (low resolution plus vertex snapping). It also has undo / redo.

### How it's built
- `tools/build_creator_data.py` packs the MakeHuman data into `tools/creator/creator_data.wasm` (7.4 MB of binary data; the `.wasm` name is only so artifacts serve it) and `creator_meta.json`:
  - the mesh
  - per-vertex regions for the clothing masks
  - the 240 macro targets compressed to 56 PCA components (max error 1.5 cm)
  - the 270 targets behind the sliders and expression units
  - the cast as presets
- The page's shaders port the skin, face, scalp and clothing painters from `hb_paint.py`, so patterns and garment edges match the game.

### In the game
- Read what was sent with ArtifactData (`list`, collection `characters`), save each document's JSON, then run `python3 tools/import_character.py <file.json>`.
- It keeps characters in `data/characters/custom.json` and builds them with `tools/build_humans.py` like the cast (`assets/characters/<id>.glb`, all animations, in the manifest).
- Then run Godot `--import`. A built character still has to be placed in a scene by hand.
- Not in the creator: the cast's special painters (Louis's veins and burns, brands, dirt) and body mods (the Brute arm, the ribs). Loading Louis keeps his shape but not those.

## Artifact list and playtest status (Dec 11, 2026)

Page copies in `tools/` were loaded in headless Chromium, every tab and button in reach was clicked, and the console was checked. All four ran with no errors. The one fix: Item Modeler and Character Creator had no charset declaration, which showed "·" as "Â·"; both now declare UTF-8. The Character Creator needs to be served over HTTP (for example `python3 -m http.server` in `tools/`) because it fetches `creator_meta.json` and `creator_data.wasm`. All pages load three.js from a CDN, so they need internet.

| Artifact | Local copy | Status |
|---|---|---|
| Crossed Combat Playground | `tools/combat_playground.html` | Passed |
| Extrecated Map Designer | `tools/map_designer.html` | Passed |
| Extrecated Item Modeler | `tools/item_modeler.html` | Passed (charset fixed) |
| Extrecated Character Creator | `tools/creator/character_creator.html` | Passed over HTTP (charset fixed) |

Other Crossed artifacts in the claude.ai account, with no local copy (not tested): Crossed playtest, Crossed backpack gameplay demo, Crossed Backpack Inventory Prototype, Crossed Sandbox, Crossed Sketchboard, Norah's Inventory, Norah Weapons, Norah Player Animations, Encounter Score, the previews (Reacher, Split-Head Reacher, Contortionist, Hob Animation, Tactician, One-Arm Brute, Two-Armed Brute, Club-Fist Brute, ACROSS Attack, Runner Animation), ACROSS Lineup, ACROSS Concept Sheet, Hollow Pillars Fight Reel, and the Docs (Chapter One design package and dialogue transcript, Prologue Build Spec, Combat Mechanics Roadmap, PS1 horror research).
