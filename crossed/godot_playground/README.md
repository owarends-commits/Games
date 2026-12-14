# The Combat Playground, in Godot

A Godot 4.4 version of the browser Combat Playground (`tools/previews/combat_playground.html`). It is part of the main Godot project in `crossed/`.

## Run it
1. Open `crossed/project.godot` in Godot 4.4.
2. Open `scenes/playground/combat_playground.tscn` and press **F6** (Run Current Scene).

The main menu has three tabs:
- **SIMULATIONS:** pick a room, an enemy, how many (1–10) and how they start (hunting, unaware and wandering, or unaware and standing still). The goal is to clear the room.
- **MAPS:** the browser playground's preset maps, including the three-storey house with a basement and an upstairs.
- **CONTROLS.**

Press **Esc** to pause. From the pause menu you can spawn any creature in front of Norah, clear the creatures, turn god mode on or off, restart, or go back to the menu.

| Key | Action |
|---|---|
| WASD | Move (camera-relative) |
| Shift | Run |
| C | Crouch |
| Mouse | Look |
| Right mouse | Aim |
| Left mouse | Fire, or swing a melee weapon |
| R | Reload |
| 1–8 / B | Choose a weapon / next weapon |
| V | Shove, or swing a melee weapon |
| Space | Dodge (beside a broken window: climb through) |
| F | Flashlight |
| E | Open or close doors, search furniture, pick things up |
| Space / E (mashed) | Break free of a grab |

**From the command line**, after `--`:
- `sim=<room> kind=<creature> count=<n> start=<hunting|wander|still>` starts a simulation.
- `map=<key>` starts a map.
- `shot=<file.png> after=<seconds>` saves a screenshot and quits. The checks use this.
- `hobattack=mouth|throne` makes the Hob use that grab every time; `hp=<n>` starts Norah hurt.

## In the browser
The playground also runs as a web page: https://claude.ai/artifact/N1s5c5xcTZiY4YPJ89aReC (private to its owner until shared).
- **Open the playground** starts at the menu; **Fight the Hob** goes straight into the forest clearing with the Hob hunting her.
- The first load downloads about 43 MB. It needs WebGL 2 and a keyboard and mouse.
- A link can carry the same options as the command line after `#`, for example `#sim=forest&kind=hob&count=1`.

To rebuild it: `GODOT=<godot 4.4.1> godot_playground/web/make_web.sh` (it needs Godot's Web export templates). It exports
the "Combat Playground (Web)" preset in `export_presets.cfg`, which leaves out the chapter scenes and the unused character
models, and packs the result into `build/artifact/` for publishing. `web/crossed_playground.html` is the page: it joins and
unzips the engine parts in the browser, because the artifact host serves files of at most 15 MB.

## How it's built
**The creatures move exactly as approved.** Their clips aren't re-animated by hand. Each one is played in the browser playground, by that creature's own approved code, and recorded bone by bone:
- `tools/previews/src/godot_bake.js <type>` writes `assets/playground/creatures/<type>.glb` and `<type>.json`.
  - The `.glb` holds the model and one animation per clip.
  - The `.json` holds each clip's length, its root motion (how far and which way the body travels), the frames where its hits land, and when Norah is held.
  - **Gaits** (walk, crawl, loom) are cut to one stride that loops, in place, with their travel speed.
  - **Grabs** are baked twice: one take where she fails to break free, and one (`<clip>_free`) where she breaks free.
  - `<type>_held.json` holds where Norah is during each grab.

**Maps** are exported from the browser playground by `tools/previews/src/godot_maps.js` into `data/playground/maps/`. That covers the ten Simulations rooms, the preset maps, and the size of every furniture model. Godot builds each map at run time:
- floors (slabs with stairwell holes on multi-level maps);
- walls with doors, windows and gaps;
- furniture, as boxes the size of each model;
- pillars, lights, roofs and stairs.

**Scripts** are in `scripts/playground/`:
- `pg_main.gd`: menus, HUD, runs, spawning and results.
- `pg_map.gd`: the map builder, doors, windows, levels, and a path grid per level.
- `pg_player.gd`: Norah.
- `pg_creature.gd`: the creatures. Their AI uses the browser playground's own numbers: sight, distance bands for each attack, damage, cooldowns.
- `pg_data.gd`: the tables.

## What's in it

**Baked creatures (exact approved animation)**
- **Contortionist:** its crawl, backbend or upright style, kept per creature. Wrap with break-free, bite, wrong-angle strike, fold.
- **Reacher (long neck):** loom, whip, bite, coil with break-free.
- **Reacher (long arms):** loom, swipe, snatch with break-free, trip and pin.
- **Club-fist Brute:** walk, jab, overhead hammer, grab and pound with break-free.
- **One-arm Brute:** walk, swat, charge.
- **Two-armed Brutes:**
  - normal: sweep, double slam, lunge, stretching punch, crushing hug, barrel charge;
  - legless: the wrecking-ball swing;
  - split: the eat grab;
  - armoured: the splinter burst.

**The Hob** (baked from `tools/hob_preview/` with `tools/hob_preview/tools/godot_bake_hob.js`):
- Its crawl, fast crawl and screech, with the body's breathing and the squirming insides (20 blend shapes).
- **Mouth-arm grab:** the arm is coughed up with bile and foam, snakes toward her with the palm eye open, catches her and reels her to its mouth.
  - Shoot the **cross on its lower right cheek** twice: it drops her, writhes on the floor, sucks the arm back in and comes after her again.
  - She gets only **two escapes** a fight. A third catch, or any catch while she's under 25 health, ends with her **swallowed** (death).
  - If she doesn't shoot in time, the bite does 40 damage and she's dropped.
- **Throne grab:** it leaps and pins her in both hands. Two hits on the cross on its right arm, or one on each eye, make it let go; otherwise the bite does 40.
- While held she can only aim, shoot and reload (no mashing). It can't be killed; shooting a cross while it crawls makes it screech.

**Game-model stand-ins:** the ACROSS and Louis use the game's own models and animations (`assets/characters/across.glb` and `louis.glb`) until their browser code is baked.

**Norah**
- Over-the-shoulder camera; aim and fire with spread.
- Revolver, 9mm pistol, pump shotgun (pellets), hunting rifle, flare gun, hatchet, crowbar and kitchen knife.
- Reloading from spare ammo, the shove, dodging with i-frames, and the flashlight.
- Searching furniture for the items and weapons each map holds, and picking things up.
- Doors and breakable windows she can climb through.
- Getting hurt, pushed and knocked down, with stun grace.
- Grabs with a mash-to-break-free meter. Death ends the run with "YOU DIED".
- Her model and animations are the game's own (`norah.glb`).

**Creatures**
- They notice her by sight (about 1 s in plain view, closer when she's crouched, farther when her light is on), when she's right beside them, or by noise.
- They hunt by line of sight, then go to where she was last seen along a path grid.
- They batter down closed doors.
- One that was hunting her follows her up or down the stairs to her level.
- **Where you hit matters:**
  - head ×2.5, neck ×1.4, arms ×0.6, legs ×0.7;
  - the Brutes' lumps and little arms ×3;
  - the armoured Brute's plates take a quarter.

## Not in the Godot version yet
These are still in the browser playground only.
- **Creatures:**
  - the split-head Reacher;
  - the Runner and the Tactician;
  - the ACROSS's own approved animations, and Louis's.
  - The way to add each is to bake it with `godot_bake.js`.
- **Norah's approved player and weapon animations** from the browser (the Godot version uses the game's existing ones).
- **Creature behaviours:** the Contortionist's wall climb and drop; shooting off a Reacher's arm; breaking off armour plates.
- **Furniture:** drawn as sized boxes, not their models.
- **Tools:** the map editor and the tuning panel.
