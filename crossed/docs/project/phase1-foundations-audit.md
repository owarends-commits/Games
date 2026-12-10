# Phase 1: foundations audit (2026-12-10)

Read-only audit for the beginning-of-game remake. No code or assets were changed. Method: file sizes, autoloads, grep for chapter and character coupling, and reading `character_model.gd` and the character manifest. Godot was not run, so nothing here is runtime-verified.

## 1. Keep / rework / retire

Total: 11,183 lines of GDScript in `scripts/`.

### Keep (reusable systems, little story coupling)
| Area | Files | Notes |
|---|---|---|
| Cameras | `camera_director.gd` (autoload), `camera_zone.gd`, `follow_camera.gd`, `tracking_camera.gd`, `ots_camera.gd` | Zero Louis/chapter references. |
| UI | `hud.gd` (autoload), `compass.gd`, `pause_menu.gd`, `item_viewer.gd` | No story coupling. |
| Items | `item_models.gd`, `items_screen.gd` | Data driven by `data/items/items.json`. `items_screen.gd` mentions chapter 1 (needs a look). |
| Player and combat | `player.gd`, `norah_combat.gd` | `norah_combat.gd` has 3 Louis/chapter refs. |
| Interaction | `interactable.gd`, `door.gd` | Light coupling. |
| Characters | `character_model.gd`, `actor.gd`, `talk_modifier.gd`, `body_sweep.gd` | The model seam; see section 2. |
| Systems | `game_settings.gd` (autoload), `look_presets.gd`, `audio_director.gd` | `audio_director.gd` has 13 Louis refs to generalise. |
| Dialogue | `dialogue_manager.gd` (autoload) | Has one chapter reference. Dialogue JSON content is remake material. |
| Enemy core | `cross_body.gd`, `louis_ai.gd` | The Brute AI is reusable; the "Louis" naming and story hooks are not. |
| Look | `shaders/*` (22 files incl. `ps1_*`) | The PS1 look. Keep as is. |

### Rework (keep ideas, rebuild structure)
- `kennedy_city.gd` (280 lines): town backdrop and drive scenery; redo with the prologue.
- `louis_stalker.gd` (185 lines): built around v14 Chapter One beats; depends on the unresolved "does Louis die in the house?" decision.

### Retire with the remake (story-specific, replaced by new versions)
- `chapter1_director.gd`: 3,706 lines, about 230 Louis/chapter references, 298 `await` calls, in a single file. The narrative sheet asks for the opposite ("avoid concentrating the entire prologue in a single large script"), so a rebuild should split it by beat.
- `prologue_director.gd` (590), `breach_sequence.gd` (741), `drive_sequence.gd` (414).
- Scenes: `scenes/prologue/*`, `scenes/chapter1/chapter1.tscn`, `community_center.tscn`, `louis_house.tscn`, `norah_house.tscn`, `norah_house_review.tscn`.
- Data: `data/ch1_layout.json`, `data/ch1_road.json`, `data/maps/ch1_map.json`, `dialogue/prologue.json`, `dialogue/chapter1.json`.
- Generators: `build_prologue.py`, `build_community_center.py`, `build_ch1_map.py`, `build_louis_house.py`, `build_norah_house.py`.
- Tests: of 23 test scenes, 11 scripts reference Chapter One (`ots_check`, `cam_shots`, `dial_check`, `door_check`, `ui_check`, `pause_check`, `recoil_check`, `v10_check`, `road_flicker`, `v11_world`, `qte_check`). Retire or retarget them with the chapter. `tests/ledge_drop`, `items_check` and `pose_check` look system-level and are worth keeping.

Retiring means "not carried into the remake". Nothing is deleted. The old files stay in git history, and I suggest moving them to a `legacy/` folder only after you approve.

### Keep outside the game folder
`tools/map_designer.html`, `item_modeler.html`, `combat_playground.html` and `creator/`. The docs in `docs/project/` stay as design records; `story-fundamentals.md` is the story reference.

## 2. Character model swap seam

Models load through one class, `CharacterModel` (`character_model.gd`), which takes a `model_id` string and loads `res://assets/characters/<model_id>.glb`. That makes swapping models mostly a matter of dropping in new files. A replacement model must meet this contract:

- **Files:** `<id>.glb`, plus textures named `<id>.png` (body), `_cloth`, `_skirt`, `_hair`, `_eyes`, `_detail`, `_face`.
- **Material slots:** each surface's material name must end in `_body`, `_cloth`, `_skirt`, `_hair`, `_eyes`, `_detail`, `_face`, `_glow` or `_flesh`. Anything else falls back to `body`.
- **Skeleton and animation:** an `AnimationPlayer` and a `Skeleton3D`. Code attaches to bones `hips`, `chest`, `head` and `hand.R`.
- **Animation names:** scripts call about 47 distinct names (`idle`, `walk`, `run`, `talk`, `lunge`, `die`, `reload`, and so on). The manifest shows Norah with 52 animations and the ACROSS with 10. A new model that lacks a name simply does nothing when it is called, with no warning.
- **One-shot names:** a hard-coded `ONE_SHOTS` list decides which animations don't loop.
- **Talking:** `TalkModifier` drives the jaw from dialogue text.

### Gaps found
1. The contract above is only in code. Nothing documents it or checks a new model against it.
2. Special cases are hard-coded by id. For example, Louis's orange eye glow lives in `character_model.gd`.
3. Variant ids are stringly typed: `norah_worn` and the `_morph` suffix are stripped by hand to find the speaker name.
4. Models are heavy: 85 MB in `assets/characters`, with 29–41k triangles per human. This is the "too zombie-like" look you flagged, and the cause is mesh and texture density, not just styling.
5. Style experiments already exist in the manifest: `_bold`, `_storybook`, `_gritty` and `_lp`. The `_lp` set (`kenneth_lp` 13k, `norah_lp` 13k, `stranger_lp` 11k triangles) is the closest to the target PS1 range, but it has only 1 animation each.
6. I found no check that a model has the animations the story needs.

## 3. Proposed Phase 1 work still to do (needs your approval)
1. **Swap contract and checker:** a `docs/project/model-contract.md`, plus a small test scene that loads each `model_id`, lists missing animations, bones and material slots, and prints a report. New file only, no change to game code.
2. **Move per-id special cases to data** (for example `data/characters/models.json`: glow colour, speaker name, scale). This edits `character_model.gd`, so it needs your OK.
3. **Move retired files to `legacy/`** after you confirm the retire list.

## 4. Exit criteria
Phase 1 is done when you have agreed the keep / rework / retire lists above and decided whether items 1–3 go ahead.
