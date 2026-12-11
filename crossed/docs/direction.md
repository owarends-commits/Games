# Direction and working preferences

The look, camera and controls decisions, then how the user likes to work and the setting rules.

## Game direction

_Merged from `docs/project/game-direction.md`._


Replaces the earlier top-down 2D pixel-art direction.

- **Camera:** fixed-camera 3D in the style of classic Resident Evil. Each room has several fixed camera angles, switched by trigger zones.
- **Rooms:** real-time low-poly 3D rooms, not pre-rendered backgrounds, so cameras and props can be moved freely.
- **Look:** gritty PS1 graphics: 320×240 internal resolution scaled up with no smoothing, vertex snapping (wobble), affine texture mapping (warp), 32–64 px textures with nearest sampling, per-vertex lighting, 15-bit colour with ordered dithering, distance fog in dark spaces.
- **Mood contrast stays:** outside and the hallway are dark, desaturated and foggy; the party room is bright and saturated so it feels safe until the attack.
- **Controls:** tank controls by default; camera-relative movement as an option. In camera-relative mode the player's heading holds through a camera cut until the stick is released.
- **ACROSS eyes:** full-bright white (ignore lighting) so they read in any light.
- **Engine:** Godot 4, GDScript.
- **Carries over unchanged:** story, prologue script, ACROSS lore and designs, character designs, dialogue portraits (see portrait-spec.md), floor plans used as room blueprints.
- **Retired:** the 64×64 sprite sheets (kept only as colour and silhouette reference).

## Working preferences and setting

_Merged from `docs/project/working-preferences.md`._


- **Gameplay video with each build:** after every new iteration of the game code, ask whether to include a full gameplay video. Render it with Godot's Movie Maker mode (`--write-movie`, `--fixed-fps 30`) on an autoplay run, then convert it to MP4. The user plays on a Chromebook that can't run Godot builds, so the video is how they review a build.
- **Batched notes:** sometimes the user sends a run of notes and rejects tool calls that edit code. In that case, log the notes here as pending and don't touch the code until they say to update the game.
- **Long tests:** the user often interrupts long foreground test runs. Run full autoplay tests and renders in the background so the conversation stays free.

### Setting: late 1990s / early 2000s, no cell phones

The story is set in the late 1990s to early 2000s. Nobody has a cell phone: people use landlines, the car radio, the TV and answering machines at home. Keep all new dialogue, props and documents period-appropriate.

### Done in v11 (2026-10-27)

The ten queued changes are in:
- phones removed: "I'll call Kenneth's line when I get home"; Denise's line is about television
- the radio sting
- the near-black headlight blackout
- Louis faces Norah
- no teleport to the TV
- the truck-yard camera removed (the user confirmed that was the one)
- "Pills"
- Pruitt timing by distance
- a linear county road
- dense forest

Also done:
- the art pass (v11 textures, rounder characters with coats, vests, scarves and hats)
- the compass (top centre, objective markers, hidden in cutscenes and dialogue)
- the road flicker fix (single ribbon meshes at distinct heights)
- barricades need E mashing (`_mash_push`)

### Waiting on the user

- **Objective rewrites:** the user is rewriting the objective texts (list given in chat on 2026-10-27).
- **Inventory UI picture:** the user will send a picture of the in-game inventory UI.
