# Backpack inventory (Godot)

The 3D version of the browser prototype in `tools/inventory_prototype/`.

- **Play it:** open `scenes/inventory/backpack_test.tscn` and press F6. `scenes/inventory/backpack_inventory.tscn` is the same thing without the debug keys, for use in the game.
- **Files:**
  - `scripts/inventory/backpack_mesh.gd`: the bag, built in code. It has thick flaps, a generated worn-nylon texture, the date/weather plate, the heartbeat window, the zipper and the snap pocket.
  - `scripts/inventory/inventory_model.gd`: the rules (grid, shapes, stacks, swaps, crafting, keepsakes).
  - `scripts/inventory/backpack_inventory.gd`: the scene, input and pages.
  - `shaders/inventory_ecg.gdshader`: the heartbeat trace.
  - `data/inventory/backpack_inventory.json`: every item, stack cap, recipe, keepsake and chapter, exported from the prototype's `CONFIG`.
  - `assets/textures/inventory/*.svg`: icons for the dish rag, rubbing alcohol and bandage, which have no models.
- **Controls:**
  - **Bag:** drag the flap up (Supplies), the zipper across (Crafting Kit) or the front pocket to the right (Keepsakes), or click them. Let go part way and it snaps open or shut.
  - **Pages:** ← → or drag a page's bottom corner. Esc closes the pack.
  - **Supplies:** click an item to select it and click again to pick it up. Click to put it down; it stacks or swaps where it can. R, right click or the wheel turn it. Double-click turns it where it sits. Esc puts it back.
  - **Inspect and Examine:** drag to turn the model any way. Double-click or F flips it, Q / E turn it and W / S tilt it (in Examine).
  - **Debug keys (test scene):** 1-9 add the bench items, K finds a keepsake, H takes a hit, C goes to the next chapter, U opens the BAG row, Backspace resets.
- **Checks:** `-- --selftest` drives the scene with real mouse and key events (15 checks). `-- --shots <folder>` renders the images in this folder.
- **Placeholders:** chapter dates (`??·??·9?`). The kitchen knife, hatchet, crowbar, pump shotgun and flare gun lines come from the model catalogue and aren't placed in the game yet.

## Bag build pass 2 (padded bag, zipper, buckle, hand cursor)
- Thicknesses (metres, `backpack_mesh.gd`): body 0.14 deep + 0.018 padding; buckle lid 0.016 + 0.006 puff; zip strip 0.012, tape 0.0025; front pocket 0.04 deep, front flap 0.006; leather strap 0.004.
- Zipper: 2 x 48 teeth in one MultiMesh. Teeth behind the pull part, ahead of it stay meshed; closing meshes them again.
- Supplies lid: the first 35% of the drag (`UNBUCKLE`) is the unbuckle — strap tugs, prong swings free, strap slides out of the frame — then the lid hinges up. Closing plays it backwards. A click plays it through.
- Cursor: small pale hand drawn by `tools/build_hand_cursor.py` from the back-of-hand skin in `assets/characters/norah.png` (read only). Poses: point, open (over something clickable), grab (dragging).
- Close-ups: `01b_unbuckling.png`, `01c_zipper_half_open.png`.

## Pass 3 (canvas, split strap, folding flaps, crafting grid)
- Canvas: `BackpackMesh.fabric_texture()` draws a plain cotton-duck weave (8-texel over-under threads with slubs), grime and scuffs, with a matching normal map; nearest filtering with mipmaps.
- Buckle: the strap is two halves. The billet (with rivets, stitching and a keeper loop) and the buckle frame stay on the bag; only the tongue on the lid pulls free.
- Folding: the lid is `LID_SEGS` (3) padded rows and the front flap `FRONT_SEGS` (3) columns, each joined at a hinge. The row by the hinge leads; the others start later (`*_LAG`), trail mid-swing (`*_CURL`) and settle at `*_FOLD` degrees. This is a fixed curve, not a physics simulation, so shots and tests are repeatable.
- Crafting Kit: a parts tray (what Supplies holds), a 3 x 3 grid and an output square. Drag parts from the tray onto the grid, between cells, or off the grid to put them back; a click is the fallback. While the grid holds a recipe, the result turns faintly in the output square; click or drag it to craft. Recipes stay shapeless and the recipe data is unchanged.
- New shots: `02b_flaps_folding.png` (both flaps mid-fold, from the side), `05_crafting_kit.png` (grid with the faded bandage).
