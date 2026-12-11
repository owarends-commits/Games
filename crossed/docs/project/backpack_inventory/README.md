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
