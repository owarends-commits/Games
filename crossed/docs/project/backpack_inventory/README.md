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

## Pass 4 (side straps, three-square kit, clicks at a hand's pace)
- Side straps: two straps on the bag's sides, each holding one long item. Items marked `"side": true` in `data/inventory/backpack_inventory.json` (pump shotgun, crowbar, baseball bat, .22 rifle) go only there, never in the pocket grid. The bat and rifle were added from the model catalogue; their lines are the catalogue's placeholders.
  - On the Supplies page the two strap slots sit under the grid. Click to select (Inspect shows it), click again to lift it, click the other strap to move it; or drag from one strap to the other.
  - On the bag each item stands in a canvas boot with two leather straps, turned `SIDE_TURN` (65°) toward the side.
  - Test keys: 6 crowbar, 7 pump shotgun, 8 bat, 9 .22 rifle, 0 kitchen knife.
- Crafting Kit: three input squares in a row, an arrow, and the output square.
- A click on a pocket plays its opening at a hand's pace (`HAND_TIME`: 1.6 s lid, 1.0 s zip, 0.8 s snap), then the pocket opens. Dragging still works by hand.
- New shots: `04b_side_straps.png`, `04c_bag_with_long_weapons.png`, `04d_bag_side_view.png`.

## Long arms: rules
- Picking up any long arm (an item marked `"side": true`: pump shotgun, .22 rifle, baseball bat, crowbar) puts it on a free side strap. Long arms never go in the Supplies grid.
- There are two straps. When both hold something, you are full on long arms: the pickup is refused and the item stays where it was.
- Strapped long arms hang muzzle / head down, at their real length (`length` in the item data, metres, taken from the models): the top end sits just above the bag (`HANG_TOP`) and the rest hangs past the bottom of the bag. A model whose heavy end points up can be turned over with `"strapFlip": true`.
- The bag shrinks to keep the longest strapped item on screen (`FIT_HOME`, `FIT_SIDE`).

## Picking things up: rules
- A picked-up item goes into an open place: first onto stacks of the same item that have room, then into the first free space in the Supplies grid it fits (any turn). A long arm goes onto a free side strap.
- If no place is open, or no free space is big enough, the pickup is not refused outright: the pack opens on Supplies with the new item held, and the player chooses:
  - **Make space**: drop the held item onto a packed item to swap them (now holding that one), and keep shuffling until something fits.
  - **Drop one to make room**: after a swap, press **Leave it** (or Esc) to leave the swapped-out item behind.
  - **Leave the new item**: press **Leave it** (or Esc) while holding it.
  - Long arms with both straps full: click a strap to strap the new one there and leave the old one, or **Leave it**.
- Keys and puzzle items (`noDrop`) can't be left.
- For now "left behind" means removed: there is no world to put it down in yet. When there is, leave it where the player stands.
- In code: `_pickup(id, qty)` in `scripts/inventory/backpack_inventory.gd`; the test-bench keys 1–0 go through it.

## Pass 5 (turned bag, connected straps and pockets)
- The bag is turned `BAG_YAW` (26°) with its front toward the right, shut and beside the book, so its left side, depth and that side's long arm show.
- Side straps are sewn to the side panels: a canvas sleeve near the bottom and two leather straps, each with stitched anchor patches on the panel, legs out to the item (`SIDE_LOOP`, 66 mm) and a buckled band across it. Long arms lie flat along the panel (`SIDE_TURN` 90°).
- The zip strip and front pocket reach back under the body's padding to its edge line, and a canvas gusset fills the gap under the lid's hinge, so nothing floats when seen from the side.
- The Crafting Kit no longer shows any text under the squares (no "Makes", "Missing" or Clear button); drag a part off the kit to take it back.
- New shot: `04e_side_strap_closeup.png`.

## Pass 6 (fixed framing, fuller bag)
- The bag no longer shrinks for strapped long arms; they may run off the screen.
- Shut: the bag is centred at full size (scale 1.0).
- Open: the bag stands just left of the book (`BAG_OPEN_X` -0.31, scale `BAG_OPEN_S` 0.68, 0.1 m behind it so an opened flap tucks under the book) and the book sits at `BOOK_X` 0.17 at full size; the pair is centred on screen.
- Fuller body: `BODY_DEPTH` 0.14 -> 0.17 m, `BODY_PUFF` 0.018 -> 0.026 m, and a new `BODY_SAG` (0.03 m) that adds fullness toward the bottom; the zip strip and front pocket move forward with the bulge so they stay sewn on.
- Shut, the bag faces straight forward, centred and a little closer (`BAG_HOME_S` 1.08). Opening a pocket turns it `BAG_YAW` (14°, front to the right) as it slides and shrinks beside the book; closing plays the same move back. Position, scale and turn animate together.

## Pass 7 (Keepsakes flap rolls down, slower overlapped bag move)
- The Keepsakes flap is hinged along its bottom edge (`FrontHinge`) and rolls down and out in three rows; the snap tab is on its top edge and a drag pulls it downward. It hangs below the pocket, clear of the book.
- The bag starts sliding aside, shrinking and turning the moment a flap starts to open (click or drag), and comes back to the middle as soon as a flap starts to close. A drag let go before it opens sends the bag back.
- Bag move: `BAG_MOVE_OPEN` 0.65 s (was 0.45), `BAG_MOVE_CLOSE` 0.6 s (was 0.4). Page turns: `PAGE_TURN_SPEED` 1.6 per second (was 2.4).
- The open bag stands further back: `BAG_OPEN_Z` -0.2 (was -0.1), at `BAG_OPEN_S` 0.74 and `BAG_OPEN_X` -0.33.
- Shot `06a_opening_midway.png` is taken partway through opening the Keepsakes pocket.

## Pass 8 (worn, bottom-heavy bag)
- The main compartment is a new mesh (`BackpackMesh.sack`): rounded cross-sections lofted from the top to the base. Boxy at the top (`TOP_ROUND` 5) and close to an oval at the base (`BASE_ROUND` 2.4). Each side is `BASE_SPREAD` (3 cm) wider at the base. The front sags out `BODY_SAG` (4.5 cm) low down, the base curls under, and seeded lumps up to `LUMP` (1.4 cm) push out on the lower body and sides. They are held back where the pockets are sewn on. The body is now `BODY_H` 0.48 m, so its base shows below the front pocket, wrapped in a leather band.
- Dirt is baked into vertex colours by `BackpackMesh.dirt_at()` from two seeded noise fields. Patches start `DIRT_LINE` (35%) down the body and thicken toward the base, with splashes, a few faint smudges higher up, grime along the side seams and faded rubs on the upper body. `DIRT_AMOUNT` scales it all. The canvas shader (`shaders/backpack_canvas.gdshader`) reads that colour as a tint plus a "caked" amount, which flattens the weave's bump and makes the mud fully matte. The body, zip strip, front pocket and its flap use it.
- Fixed: the padded fronts of every pocket faced inward and never drew (only the flat slab behind them showed). They now render, so the pockets look stuffed.
- New shots: `01a_three_quarter.png` and `01d_side.png`.

## Pass 9 (base band, upward page flip, greener and lighter wear, speed)
- Base band: tan leather (`#7e5531`) standing 7 mm proud of the canvas, mostly clean (only 35% of the body's dirt, darker toward its bottom edge), with a row of pale stitches along its top edge.
- Page turn: a page now lifts from its bottom edge on a hinge along the book's top and swings up out of the way (going back, the earlier page swings down into place). It narrows slightly while it is up, so it stays over the book and never reaches over the bag. `PAGE_TURN_TIME` is 0.34 s with an ease-out. A soft shadow falls on the page underneath. Drag a bottom corner up to turn by hand (right corner forward, left corner back).
- Colour and wear: the canvas is green again (`#55633f`, lid and flaps `#62704a`). `DIRT_LINE` is 0.55 and `DIRT_AMOUNT` 0.6, with lighter stain tints, so mud sits near the base without covering the green. There's a darned patch of paler canvas on the left side and a short tear with loose threads low on the right.
- Speed:
  - Rivets, snaps and pins were Godot's default spheres and cylinders (about 4,000 triangles each); they are now 10–14 sided.
  - Stitches are flat quads, not boxes.
  - The bag only re-poses (96 zipper teeth) when a closure actually moved.
  - Small parts, page contents and strap slots cast no shadows.
  - The book's shaders are compiled at load instead of on the first opening.
  - `--perf` prints frame timings.

| Phase | Before: avg / worst | After: avg / worst | Triangles before → after | Draw calls before → after |
|---|---|---|---|---|
| Bag shut | 64.7 / 77.0 ms | 45.6 / 51.2 ms | 177k → 45k | 237 → 225 |
| Opening a pocket | 65.4 / 210.4 ms | 37.1 / 70.6 ms | 179k → 46k | 268 → 244 |
| Page turns | 69.0 / 102.7 ms | 50.1 / 74.8 ms | 181k → 47k | 330 → 279 |
| Page back | 76.3 / 138.5 ms | 59.9 / 93.3 ms | 193k → 53k | 533 → 385 |
| Dragging an item | 74.0 / 83.4 ms | 58.3 / 67.4 ms | 198k → 56k | 625 → 457 |

These timings come from a software renderer with no GPU, so the absolute numbers are far slower than a real machine. The before/after ratios, triangle counts and draw calls are what carry over.

## Pass 10
- Page turns go straight to the page asked for in one flip; they no longer pass through the middle page.
- Turning a page no longer opens or shuts any of the bag's flaps. Each flap opens only when it is clicked or dragged.
- While a page flips, everything on the pages (item models, the Inspect model, the rosary) lies flat on the paper, then stands back up as it lands.
- The canvas is forest green (`#30492a`, lid and flaps `#385431`) with a coarser duck weave that reads at normal viewing distance: deeper gaps between threads, occasional thicker slub threads and a stronger bump.

## Pass 11 (one pouch open at a time)
- The Combine button is gone from Inspect. Crafting is done on the Crafting Kit page.
- Only the pouch for the page you're on stays open. Clicking another pouch, the arrow keys or a page corner flips the page while that pouch opens and the last one closes, both at a hand's pace (`HAND_TIME`). Esc closes every pouch the same way.
- A clicked pouch shows its page partway through opening: at `REVEAL_AT` (half way) on first open, and at once when switching, so the flip and the flaps run together.
- Grabbing a flap while it is animating takes over from the animation.
- New shot `06b_switching_pouches.png`: the front flap rolling shut as the zipper starts to open and the Crafting Kit page appears.

## Pass 7 (pill bottle, bandages removed)
- New pills, copied with their models from branch `claude/affectionate-noether-9qvngq`
  (`assets/meshes/items_v2/quetiapine_tab.glb`, `uncle_elis_capsule.glb`, `beatemups_pill.glb`, their textures,
  and their entries in `data/items/items_v2.json`): Quetiapine Tablets, Uncle Eli's Capsules, Beat-em'-up Pill.
- Bandages are gone: the item, its recipe (rag + alcohol), its test-bench entry and its tests.
- "Pills" is now the Pill Bottle. A picked-up pill goes into the bottle (cap `bottleCap` 12, placeholder), never the grid.
- Use on the bottle: it rises out of its cell (`T_RISE` 0.35 s), the cap clicks open (`T_CAP` 0.6 s), the mouth turns
  to the camera and fills most of the screen (`T_FACE` 0.55 s). Exit or Esc plays it backwards. All in `scripts/inventory/pill_view.gd`.
- Inside, the pills lie in a loose pile, different each time. A pill longer than the bottle is wide (the Beat-em'-up
  capsule, 5.8 cm) is drawn smaller (`MAX_PILL` 2.4 cm) and lying down.
- Hover shows the name and one short line. Click takes the pill:
  Quetiapine heals one step (refused at full health), Uncle Eli's sets a `dampened` flag (no game effect yet),
  Beat-em'-up has no effect defined. All effect values are placeholders in `data/inventory/backpack_inventory.json` → `pills`.
- Pill rule: one of every kind in the bottle lies on top, evenly round a ring (`TOP_RING` 8.5 mm from the middle), lying
  along it so none covers another; a click on the top layer always picks the pill nearest the pointer. The rest of the
  pile spreads toward the glass (`SPREAD`). The Beat-em'-up capsule is drawn at 2.1 cm (`MAX_PILL`).
