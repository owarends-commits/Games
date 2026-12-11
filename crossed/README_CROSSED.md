# Crossed (working title: The Extrecated)

**Reset on 2026-12-10.** The Godot project (scripts, scenes, tests, audio, fonts, generated materials) was removed from the working tree at the user's direction. It is still in git history (last full version: commit `6a6163d`). The beginning of the game is being redesigned; the previous prologue and Chapter One were judged too linear and story-driven.

## What was kept
| What | Where |
|---|---|
| Story | `docs/narrative_sheet.txt`, `docs/project/story-fundamentals.md`, `dialogue/` (written lines only) |
| Maps | `data/maps/`, `tools/map_designer.html`, `tools/designer_library.py`, `tools/make_default_chapel.py` |
| Characters and monsters | `assets/characters/`, `assets/portraits/`, `data/characters/`, `tools/creator/`, and the character builders in `tools/` (`build_humans.py`, `hb_*.py`, `mh_human.py`, `glb_writer.py`, `lowpoly.py`, and others) |
| Items | `data/items/`, `assets/textures/items/`, `tools/item_modeler.html`, `tools/import_items.py` |
| Textures | `assets/textures/` |
| PS1 look | `shaders/` |
| Design records | `docs/project/` (combat, stealth, game direction, model style, tools). They describe the old build and are reference only. |
| Combat sandbox | `tools/combat_playground.html` |

## Not kept
All Godot code and scenes, the prologue and Chapter One levels, the audio and fonts, and the builders that generated them.

## Notes
- Character models are 29–41k triangles and look too zombie-like for the intended style. A restyle is expected (see `docs/project/model-style-reference.md`).
- `tools/mh_data/` (MakeHuman base data, 126 MB) was never in the repo; character builders need it.

## Rebuild status (groundwork first, story second)

Engine: Godot 4.4.1, GL Compatibility. The project was rebuilt from scratch in `crossed/`; the old systems are only in git history (`6a6163d`).

- **A1 Project setup: done.** `project.godot`, modular `scenes/` and `scripts/` folders, `scripts/systems/look_presets.gd` (restored), and `scenes/test/ps1_test.tscn`, which renders the 320x240 PS1 pipeline. Verified by running it in Godot 4.4.1 with software GL: no errors, screenshot checked. Run it with `godot --path . res://scenes/test/ps1_test.tscn`.
- **A2 Asset intake: done (v1).**
  - Model contract and checker: `docs/project/model-contract.md`, `tests/model_check.gd` (28 of 29 models pass).
  - Map importer: `scripts/systems/map_importer.gd` builds floors, walls with openings, props (with collision, asset lights and searchables), lights, cameras, markers, stairs, stages, ceilings and roofs. Verified by rendering both the Chapter One map and the chapel map in Godot 4.4.1 (software GL), top-down only. View with `scenes/test/map_view.tscn -- map=res://data/maps/<file>.json`.
  - Item loader: `scripts/items/item_models.gd` builds all 12 items; `tests/item_check.gd` runs it (no failures).
  - Unverified guesses: camera yaw sign, stair and roof orientation, texture tile sizes, item sizes under rotation. Not built: floor holes under stairs, true hip roofs, item examine pins and poses.
- **A3 Character art:** current models are kept as placeholders (decided 2026-12-10).
- **Perspective: first person (decided 2026-12-11).** Fixed cameras, camera zones and tank controls are dropped. The map's CAM_xx cameras are still imported as nodes but are unused; the old over-the-shoulder and fixed-camera docs in `docs/project/` are historical.
- **A4 Core systems: done (v1, keyboard and mouse only).** Autoloads: `GameSettings` (input actions, mouse look), `Inventory`, `HUD` (crosshair, prompt, subtitles, toasts, fades), `Dialogue` (plays `dialogue/*.json` as subtitles), `Menus` (pause, items screen with a spinning 3D item preview). Modules: `Player` (walk, run, crouch, mouse look, flashlight unlocked by the flashlight item, interaction ray), `Interactable`, `Door` (hinged, lockable with a key item), `Searchable`. Test room: `scenes/test/core_test.tscn`. `godot --headless --path . res://scenes/test/core_test.tscn -- autotest` runs 15 checks (all pass).
  - A4 gaps closed (2026-12-11): map doors become working `Door` nodes; searchable props become `Searchable` bodies whose contents come from `data/maps/ch1_map_contents.json` (derived from your Map Designer notes, editable); the player spawns at the map's player figure; `AudioDirector` plays synthesized placeholder sounds (footsteps, doors, pickups); the player has health; medicine heals from the items screen (Use / E). Walk the real map with `scenes/test/map_walk.tscn` (6 checks with `-- autotest`, all pass).
  - Still not built: gamepad, save/load, reading notes and entering codes, head bob, real audio.
- **Browser playtest (2026-12-11).** `tools/web/build_web.sh <godot> <out>` makes a Godot web build (no threads) that runs from an artifact page; the engine and game data ship as base64 `.js` files decoded by `tools/web/shim.html`. It opens on a launcher (`scenes/test/launcher.tscn`, now the main scene) with the test room, the Chapter One map and the PS1 look test. Character models and portraits are left out of the web build to keep it small. Verified in local headless Chromium (software WebGL); not verified inside the claude.ai viewer, whose check had WebGL off.
- **A5-A7:** combat and enemy foundations, test and video tooling, vertical slice room.
- **Gate B (story):** prologue, Chapter One, Chapter Two, after Gate A.
