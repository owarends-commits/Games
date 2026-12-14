# Crossed: everything finished in the playground chat (Nov 13 – Dec 11, 2026)

One place for all the work done in this chat. Branch: `claude/crossed-playground-all`. The detailed design write-ups it points to are still the source of truth:
- `docs/project/animation-previews.md`: every animation, the playground, simulations, floors.
- `docs/project/hob-boss.md`: the Hob, its rework and the mouth-arm rules.
- `docs/project/combat-design.md`: combat rules.
- `tools/previews/README.md`, `tools/hob_preview/README.md`, `tools/blender/*/README.md`: how to run and rebuild each tool.
- `godot_playground/README.md` inside the Godot project: the Godot version of the Combat Playground (the last item below).

The published playground is the claude.ai artifact "Crossed Sandbox" (https://claude.ai/artifact/GhiYwZ5BsSTKi2AzjS4d6q, latest is v39). The Hob preview is at https://claude.ai/artifact/P9fmG7a3WDQx6pdG7BgvRA. Both are private to the owner.

---

## 1. Models (Nov 13–15)
- **All low-poly character models** went into `assets/characters/lowpoly/`:
  - the cast (Norah, Kenneth, Louis, Rachel, the Stranger);
  - the catalogue adults and the photo kids;
  - ACROSS: men, women, imposing and uncanny;
  - BCROSS: Brutes, the Contortionist, Reachers, the Runner, the Tactician.
- **The Hob**, the Chapter 2 final boss, as a look-development model (`bosses/hob/hob.glb`).
- Web copies for the browser tools are in `tools/previews/m/` (made by `src/glb2web.py`). The model files themselves are never edited: every fix is made at load time or as a separate derived build.

## 2. Animation previews (Nov 16–17)
One browser page per creature, each holding the approved animations. They're listed with every clip in `animation-previews.md`.
- **ACROSS:** marionette and lurcher walks, two-step grab, gut swipe, stumbling shoulder, bite, drag-down, marionette whip, trip and rise, bullet wounds.
- **Brutes:** two-armed (normal, legless, split, armoured), club-fist, one-arm and Louis.
- **Runner and Tactician.**
- **Contortionist:** spider crawl, backbend, upright fold, wall climb, drop from above, wrong-angle strike, leg wrap, neck-twist run.
- **Reachers:** three long-necked and two long-armed, plus the unique split-head Reacher.
- **Norah's player animations:** moving, the revolver and flashlight, dodge, shove, getting hurt, death.
- **Norah's weapons:** pump shotgun, hunting rifle, 9mm pistol, hatchet, crowbar, kitchen knife, road flare, flare gun.
- **The Hob preview:** its rig script (`tools/rig_hob.py`) and its design record.

## 3. The Combat Playground (`tools/previews/combat_playground.html`)
A browser sandbox. It has a map builder, every enemy with its AI, and Norah with all her weapons.

**Creatures driven by their own preview code.** Each preview page is wrapped whole into a module, so in the playground every creature moves exactly as it was approved:
- **Contortionist:** including a wall hang that drops onto her.
- **Reachers:** neck and arm.
- **Split-head Reacher:** the body sits in the next room and the neck runs out through the doorway.
- **The Hob:** cannot be killed. The cross and eye shots free her from its grabs.
- **Brutes:** every Brute model plays as itself:
  - two-armed: normal, legless, split, armoured;
  - club-fist;
  - one-arm.

**Norah**
- Her approved player animations are posed from her real state every frame.
- **Death:** her knees give, she keels flat on her face and blood spreads; the camera keeps her in shot.
- **Weapons:**
  - found as items and chosen on the weapon wheel (T);
  - each gun has a real spread and its own reticle;
  - the crowbar pries locked doors; the hatchet has a flurry; the knife stabs free of a grab;
  - flares burn where they land.

**World**
- **Pathfinding:** a navigation grid around furniture. Creatures break or scratch through closed doors.
- **Windows:** they break, and Norah can vault through them.
- **Stun grace** after Norah is knocked down.
- **Quality pass:** every creature was checked frame by frame (`ckall.js`), and pops, teleports, floor clipping and NaN poses were fixed. Every model piece stays joined to its body.
- **Simulations:** ten themed rooms. You pick the enemy type, the count (1–10) and how they start: unaware, standing or hunting.
- **Also added:** roofs and the Roof tool, a simpler main menu and a first-person test view.
- **Floors:** second floors and basements (detailed in section 5).

## 4. Blender pipeline (Nov 24)
**Two-armed Brute trial** (`tools/blender/brute_trial/`)
1. Its approved walk and sweep were recorded from the playground, every bone, every frame.
2. They were re-weighted and smoothed in Blender, then exported as ordinary animation clips.
3. The playground plays the result back, crossfading the clips and hitting on the recorded frame.

**Creature batch (stopped)**
- The upgrade pass (weld, subdivide, smooth weights, smooth 60 fps curves) was run on the two-armed Brute's walk and sweep, and before/after clips were rendered.
- The batch for every creature was stopped at your request ("hold off, I'm going to rework most enemies").
- Unreal wasn't usable here (no Epic sign-in, about 100 GB, no computer attached), so Blender was used instead, as you chose.

## 5. Second floors and basements (Nov 24)
- **Levels:** a basement at −3.2 m and upstairs at +3.2 m, with more possible either way.
- **Floors:** slab floors with stairwell holes.
- **Stairs:** walkable steps with rails.
- **Collision and pathfinding:** separate for each level.
- **Hunting:** a creature that was hunting Norah follows her up or down the stairs.
- **Builder:** a level picker (+↑/+↓) and a Stairs tool (J).
- **Example map:** "Three-storey house: basement and upstairs".
- Code: `tools/previews/src/levels_rt.js`.

## 6. The Hob rework (Nov 25–26)
Built in Blender from the rigged Hob by `tools/blender/hob_v2/`; the original `hob.glb` is untouched. The preview is `tools/hob_preview/` and loads `hob2.glb`.

**Sharper model**
- A 2048 texture atlas, with pores, veins, grime and a normal map.
- Seams welded and one subdivision level added.
- The face texture now covers the whole face, with no photo background at the cheeks.

**Fetal body**
- Skinny, with a curled spine, long bony limbs and fingers.
- Ribs jut over the skin and the vertebrae are seated along the spine. The butt is joined with no gap.
- Shoulder blades and leg bumps removed.
- A translucent torso with squirming guts and organs.

**Hair:** greasy, stringy clumps draped over the head and across the left side of the face. They end above the floor.

**The mouth arm** replaces the hand tongues and the one-handed grabs:
- **Coughed up:** the gut convulses, it retches, the jaw unhinges, and bile and foam spit from the gut and pour from the mouth into a puddle.
- **Look:** cream skin glossy with bile, skinny, with small thin flesh arms reaching off it.
- **Eyes:** a yellow snake eye in the palm (upright slit, upper and lower lids), plus three smaller eyes along the arm. They open when it spots Norah.
- **Slow snaking reach:** about 3 s, palm and eye held toward her while she backs away.
- **Snatch:** it arcs over and grips her, palm on her front and fingers round her side and back. It never passes through her.

**Grab endings**
- **Bite:** it reels her to its mouth and bites.
- **Cheek-cross escape:** a burning cross on the lower right cheek. Two shots break the grab. It drops her, writhes on the floor, sucks the arm back in and crawls after her.
- **Swallowed:** it feeds her in head first and gulps her down. Her shape squirms in the translucent gut, darkens and shrinks away.

**Rules:**
- She can escape only twice per encounter. A third grab, or any grab while she's under 25% health, means she's swallowed.
- Assumption still to confirm: a grab with no cross shots ends in the bite, not death.

**Showcase video:** `tools/hob_preview/showcase/hob_showcase.mp4`, 82 s. Crawl, fast crawl, screech, bite grab, cheek-cross escape, swallowed, throne grab.

## 7. Repository housekeeping
- The remote moved to `github.com/owarends-commits/games`.
- False "unpushed commit" warnings came from stale remote-tracking refs and were cleared each time.

## 8. The Combat Playground in Godot (Dec 11)
See `godot_playground/README.md` in the Godot project (`crossed/`) for what is in it, how to run it and what is still to port.

## 9. The Hob in Godot, and the playground in the browser (Dec 14)
- The reworked Hob is baked into the Godot playground: crawl, fast crawl, screech, the mouth-arm grab with the cheek-cross escape, the writhe, the swallow, and the throne grab. The rules are the ones agreed for it: two escapes, then (or below 25 health) it swallows her.
- The Godot playground runs in the browser as a claude.ai artifact: https://claude.ai/artifact/N1s5c5xcTZiY4YPJ89aReC. How to rebuild it is in `godot_playground/README.md`.
- Fixed on the way: after a throne bite she could be left under the floor and fall out of the world; the clip's scripted escape lines no longer show when she didn't escape.

## Still open
- Confirm whether a Hob grab with no cross shots should be fatal.
- The reworked Hob is in the Hob preview and the Godot playground, not in the browser (HTML) playground.
- Known Hob visual issues:
  - Norah is faint inside the gut at camera distance, and her pose there is stiff.
  - The arm sometimes humps sharply over the head while reeling.
  - The hair doesn't sway.
  - The face is still the placeholder.
- The enemy-wide Blender batch is paused until the enemy rework.
