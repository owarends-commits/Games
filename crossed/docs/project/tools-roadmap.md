# Tools

## Combat Playground (https://claude.ai/artifact/FzEykM1KVDwwpKjrgcwXzv) — v2, Nov 4 (now v14)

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

### v14 polish (Nov 5)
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

## Map Designer (https://claude.ai/artifact/7jF5UaMLE7bqX1BqxHfUhk)

Lay out maps in plan or 3D: walls, floors, props, cameras with trigger zones, lights and notes for Claude.

### Version 6 (Oct 27)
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

### Floors and basements (v5)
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

### The ledge drop (game)
- **The rule:** any drop of more than 0.45 m (`stun_drop` in `player.gd`) ends in a hard landing.
- **The animations:** Norah's `airborne` pose while falling, then `land_hard`: a crouch with a hand to the floor and a woozy beat.
- **The stun:** controls are locked for about 0.9–1.4 s, with a thud and a small shake.
- **Steps:** walking down steps never triggers it.
- **Test:** `tests/ledge_drop.tscn`.

## Item Modeler (https://claude.ai/artifact/AsEEzP48H6wrtQ46HVig25)

A 3D tool for the items Norah finds.

- **Starter items:** all 12 Chapter One items: flashlight (and the dead one), D batteries, half battery, revolver, .38 rounds, pills, rosary, house keys, truck keys, journal, photo.
- **Shapes:** box, cylinder, cone, sphere, ring, tube, wedge, card/paper and capsule.
- **Editing:** move / rotate / size gizmo (W/E/R) with snapping, multi-select (Shift), duplicate, mirror, delete, sizes in cm, a hand for scale.
- **Surfaces:** finishes (matte / metal / glossy / glass / glow), 20 built-in item textures, a pixel painter, picture import.
- **Pins:** PIN NOTE (P): a **note for Claude** or an **examine point** (text the player reads).
- **PLAYER VIEW:** previews the inspection. "Save this pose" sets how the item first faces the player.
- **Saving:** undo/redo, autosave, "Send to Claude" downloads JSON.

### In the game (added Oct 27, from the user's export of 17:34)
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

## v2 item models (Dec 10)
Real low-poly 3D meshes replace the Item Modeler's primitive stacks: `python3 tools/build_items_v2.py [weapons|essentials|story]`, then Godot `--import`.
- Output: `assets/meshes/items_v2/*.glb`, `assets/textures/items_v2/`, `data/items/items_v2.json`; previews and contact sheets in `docs/project/items_v2/`.
- `ItemModels.USE_V2` (scripts/items/item_models.gd) switches them on; off brings back the v1 models. v1 `items.json` is untouched.
- Story props take their words or pictures from overrides: `Print` (photo, picture frames), `Page` / `Page right` (notebook), `Note` (torn / crumpled / folded notes), `Cover` / `Strap` (journal). The built-in writing is placeholder scribble.
- New items with no place in the game yet: kitchen knife, claw hammer, tire iron, baseball bat, pump shotgun, .22 rifle, crowbar, hatchet, flare gun, lead pipe, picture frame (whole and broken), notebook, three notes.
- Full catalogue (every model, file, budget, examine lines): `docs/project/items_v2/README.md`.

## Items screen upgrade (Dec 10)
`scripts/ui/items_screen.gd`, using the v2 models. Screenshots in `docs/project/items_v2/ui/`.
- **Layout:** Norah's status and an EQUIPPED card on the left. In the middle is a lit 3D turntable (spotlight, backdrop glow, pool of light, examine markers and a detail count). On the right is an info card: a category tag (WEAPON / SUPPLY / KEY / CODE / KEEPSAKE / FILE / VALUABLE), the name, the description and facts. Facts include cylinder pips, spare rounds, flashlight charge, size, worth and the number of examine points.
- **Grid icons** are stills rendered from the 3D models, made once and kept for the session. The 2D pictures are the fallback.
- **Motion:** the panel settles in when opened, the tab underline slides, the selected slot lifts and glows, and the info fades in.
- **Tabs** show item counts. A scanline, vignette and grain pass sits over the whole screen (`shaders/ui_screen_fx.gdshader`).
- **Unchanged:** all controls and actions (use, load, combine, inspect, read) and the mouse.
- **Video:** `docs/project/items_v2/ui/items_screen_demo.mp4` (19 s), recorded from `tests/ui/items_screen_demo.tscn` with `--write-movie out.avi --fixed-fps 30`.
- **Screenshots without a level:** `xvfb-run -a godot --path . --rendering-driver opengl3 res://tests/ui/items_screen_shots.tscn -- out=<dir>`.

## The Beat-em'-ups man (3D character) and its box art

- **Character:** `tools/pitchman_model.py` builds the man as a jointed low-poly model: a real head (rounded skull, nose, brow, cheekbones, lips, chin, ears) with the face photo projected onto its front, hair around the sides and back, no hat; then a body of segments with joints, in two builds ("old": thin, in a vest; "big": muscular, in a tank top). `python3 tools/pitchman_model.py` writes `assets/characters/beatemups_man_old.glb` and `beatemups_man_big.glb` (rest pose, about 1,600 and 1,700 triangles, 1.78 m tall).
- **Poses:** a pose is a table of joint angles (`POSES`): `old_hunch`, `old_brace`, `old_pill`, `big_stand`, `big_flex`, `big_stop`, `big_throw`. One 'photograph' of each (a software render on a flat key colour, cut out) is in `docs/project/items_v2/beatemups_man/`, with a turnaround of the head.
- **Box art:** `tools/pillbox_art.py` pastes those renders, dithered, onto the six faces of the box (256 x 376 front and back), with the car from `tools/pillbox_figure.py`. The box model is built by `tools/build_items_v2.py`. Older versions of the art are in `docs/project/items_v2/archive/`.
- **Face photo:** a 56 x 53 crop of a stock photograph, `tools/art_src/beatemups_head.png`. Confirm its licence covers this use.

## Quetiapine, Uncle Eli's Feel-Goods, and the second man

- **Items** (all in `tools/build_items_v2.py`, group essentials; files in `assets/meshes/items_v2/`):
  - `quetiapine`: a realistic amber pharmacy bottle with a ribbed white cap and a plain professional label. `quetiapine_tab`: two small flat round yellow tablets, one stamped 261. Meant to heal the player (amount not defined).
  - `uncle_elis`: Uncle Eli's Feel-Goods, a stout olive-glass bottle with a cartoon back-alley label; `uncle_elis_capsule`: three small white capsules. Meant to dampen incoming damage and impair vision (amounts not defined). Each item's `effect` field in `data/items/items_v2.json` says so; none of this is wired into the game yet.
  - All four are marked `stores_in: medicine`, like the Beat-em'-ups items.
- **Labels:** `tools/pillbottle_art.py` draws them, wrapped once round the bottle (the middle of the picture is the front). The quetiapine label is placeholder text only (no real pharmacy, patient or prescriber). Uncle Eli's has the man with his arms crossed on the front, and on the back a sad face, a big yellow arrow and a smiley face, before and after, all from the same head.
- **Second man:** `tools/pitchman_model.py` now builds a second character, Uncle Eli, from `tools/art_src/eli_head.png` (a 53 x 50 crop of a stock photograph, cropped so none of the stock site's text is in it; confirm the licence). Same head builder, a different build (average, khaki shirt, dark trousers), a pose `eli_crossed`, and expressions (`express`: the same face painted sad, with tears, or happy, with a grin). `python3 tools/pitchman_model.py` also writes `assets/characters/uncle_eli.glb`.

## Map models (props for building levels)

- **Where:** `assets/map models/`, with `MAP_MODELS_INDEX.md` (every model, its triangle count and budget, size, height compared with the 1.78 m player, a suggested collider, and how to extend the set) and `index.json` (the same, for scripts).
- **What:** 3 bushes (one with cosmetic berries as a separate `Fruit` part), 9 rocks (boulder, slab and spire, each small, medium and large), 15 trees (oak, maple, birch, evergreen and sycamore, each sapling, grown and tall), 9 fence pieces (rotting wood with barbed wire, rusted metal tied with steel wire, and a tall steel fence with barbed wire and heavy cables; each as a repeatable segment, an end post and a broken piece), and a vine panel. Tileable textures for moss, gravel and dirt roads and vines (with transparency) are in `textures/`, with ready-made Godot materials in `materials/`.
- **How:** `python3 tools/build_map_models.py` builds everything (models, textures, materials, index, previews in `docs/project/map_models/`); `tools/mapkit.py` holds the shared textures and shape helpers. New assets are one decorated function each (`@asset`).
- **Indoor: end tables** (`assets/map models/furniture/end_tables/`): a Shaker table with a drawer and a round turned-leg table with a sunburst plank top (each in light and dark wood), and a dark stone pedestal table. Each comes upright, tipped over (`_tipped`) and destroyed (`_destroyed`): 15 models, 320 to 776 triangles.
- **Ground and terrain:** grass clumps, tall grass, weeds and reeds (green, dry, dead), leaf litter decals (autumn, green, brown) and twigs, logs and stumps (fresh, mossy, rotten or broken), fallen branches, dead trees (bare, dark, burned, snapped), and tileable mud, grass, forest-floor, asphalt and concrete textures with materials.
- **Roads and outdoors:** road straights, 90 degree curves and T-junctions (clean, cracked, ruined with real potholes in the mesh) and curbs; stop signs, blank road signs, mailboxes and utility poles (intact to knocked down); guardrails, traffic cones and sawhorse barricades; car shells (burnt, rusted red, rusted blue) and tyres; and a gate for each fence (closed, open, broken).
- **Building kit** (`assets/map models/building/`): 2 m wall modules (plain, doorway, window) in three finishes (cream paint over white siding, green wallpaper over brick, blue paint over grey siding), each clean, peeling or holed; doors (white, dark wood, green) closed, ajar or kicked in; windows (white, dark) intact, cracked, boarded or shattered; 2 x 2 m floors (light and dark boards, linoleum, carpet) clean, worn or broken through; plaster ceilings clean, stained or collapsed; stair flights, banisters and railings; skirting and crown trim. Doors and windows drop into their wall openings at x = 0.5.
- **Indoor furniture** (`assets/map models/furniture/`): dining chairs, armchairs, sofas and stools; dining and coffee tables; beds, dressers and wardrobes; bookshelves and cupboards; kitchen units with a sink, a fridge and a stove; a toilet, a clawfoot bath and a washbasin with mirror. Each in two or three finishes or fabrics, and clean, worn, ransacked, tipped or wrecked.
- **Clutter and set dressing** (`assets/map models/clutter/`): table and floor lamps and a hanging bulb (lit versions glow), framed prints, wall clocks, curtains, rugs, cardboard boxes, crates, bottles, cans, rubbish bags, newspapers and papers, rubble piles, broken glass and blood decals; each in a few colours and from intact to smashed.
- **Wall-mounted furniture and street decor** (`assets/map models/furniture/wall_mounted/`, `assets/map models/outdoor/street/`, plus crosswalks and sidewalks in `roads/`): shelves, wall cupboards, coat rack, wall phone, sconces, notice boards; street lamps, benches, billboards, poster pillars, bus shelters, traffic lights, hydrants, street bins. Preview: `docs/project/map_models/street_close.png`.
- **Mock buildings and construction** (`assets/map models/buildings/`, `assets/map models/vehicles/construction/`): cosmetic shells for downtown, rural, suburban and company areas, five construction sites and the site vehicles. Facades are textures (2 bays x 2 floors per tile, `mk.tex_facade`). Overview: `docs/project/map_models/buildings_overview.png`.
- **Cars** (`assets/map models/vehicles/cars/`): 12 era-inspired car types x 3 colours, built by `_car_base` (lofted body and glasshouse, pillars, wheels, lights). Sheet: `docs/project/map_models/cars_all.png`. More downtown and company buildings: `buildings_new_variety.png`.
- **Gameplay props** (`assets/map models/gameplay/`): hiding spots, barricades, breakable and chained doors, light sources, pickup spots and containers. Moving parts are separate nodes ("Door", "Lid L"...); hinge lines are in each note in `MAP_MODELS_INDEX.md`. Preview: `docs/project/map_models/gameplay_close.png`.
- Doc-based items (item_ideas_2-10): 11 new v2 items (boards and nails, kerosene, lamp oil, matches, lighter, radio, penlight, bottle, wind-up mouse, alarm clock), map models gameplay/hazards (propane, fuel drums, generator, fuse box) and gameplay/pill_spots (medicine cabinet, pill organizer, pharmacy bag, spilled bottles) as places to find the existing healing pills. Safe room deferred.
- 3D model catalogue: scenes/tools/model_catalogue.tscn (all v2 items and map models, search, orbit, info card). Browser build: python3 tools/export_catalogue.py <godot binary> -> build/catalogue/ (preset 'Model catalogue (Web)', feature tag 'catalogue').
- Detail pass (Dec 2026): every model regenerated with more detail (rounder lathes/tubes, chamfered box edges, cornices/plinths/downpipes on buildings, site clutter, hardware on doors/lockers/gates, rounder item outlines). Budgets raised in build_map_models.py (BUDGET_MUL). Before/after: docs/project/map_models/detail_pass_before_after.png.
- 2026-12-17: Detail pass 2 — trees get limbs reaching into each leaf clump (plus roots and evergreen tier limbs); construction machines rebuilt with tracks, rams, hoses, framed cabs, lamps, grilles, rails and hubbed wheels. See docs/project/map_models/construction_detail_pass.png.
