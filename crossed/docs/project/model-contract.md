# Model contract (A2)

Any character or monster model must satisfy this to drop into the game. `tests/model_check.gd` enforces it from `data/models/contract.json`.

```
godot --headless --path . -s res://tests/model_check.gd            # report, exit 1 on failure
godot --headless --path . -s res://tests/model_check.gd -- dump    # also list bones and animations
```

## Files
`assets/characters/<id>.glb`, with optional textures `<id>.png` (body), `_cloth`, `_skirt`, `_hair`, `_eyes`, `_detail`, `_face`.

## Required
- A `Skeleton3D` with bones `hips`, `chest`, `head` (the current rig also has `spine`, `neck`, `jaw`, `upperarm/forearm/hand.L/.R`, `thigh/shin/foot.L/.R`).
- An `AnimationPlayer`.
- Material names ending in a known slot: `body`, `cloth`, `skirt`, `hair`, `eyes`, `detail`, `face`, `glow`, `flesh`. Anything else is reported as a fallback.
- Animations by role:
  - **human** (default): `idle`, `walk`, `run`, `talk`.
  - **monster** (`across`, `louis`): `still`, `shamble`, `lunge`, `swipe`.
  - **variant** (`*_bold`, `*_storybook`, `*_gritty`, `*_lp`, `mh_test`): none required; failures are warnings.
- At most 60,000 triangles (a ceiling, not a target; the target PS1 look is far lower).

## Current result (placeholders, decided 2026-12-10)
28 of 29 models pass; `mh_test` warns (unnamed material slots). Triangle counts run 28k to 41k for the full models and 11k to 13k for the `_lp` variants. The monsters use a different animation vocabulary from the humans (`still`, `shamble`, `quad_idle`, `crawl`, `lunge`, `swipe`; Louis adds Brute moves).

## Not covered yet
Triangle target for the final style, per-character special cases (for example Louis's orange glow, which the old code hard-coded), and speaker names for dialogue. These belong in a data file once the character system exists (A4).
