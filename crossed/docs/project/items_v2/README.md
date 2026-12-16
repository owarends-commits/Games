# v2 item models

Real low-poly 3D meshes for the items Norah finds, built by `tools/build_items_v2.py` (shapes in `tools/propkit.py`).
Rebuild with `python3 tools/build_items_v2.py [weapons|essentials|story]`, then `python3 tools/write_items_v2_catalog.py`, then Godot `--import`.

- **In the game:** `ItemModels.USE_V2` in `scripts/items/item_models.gd`. A v2 model with `replaces` stands in for that v1 item; set it false to get the Item Modeler models back.
- **Conventions:** metres, +Y up, long items along X with the front toward -X, models centred. PS1 item shader; 32-64 px textures with nearest filtering.
- **Files:** models `assets/meshes/items_v2/<key>.glb`, new textures `assets/textures/items_v2/`, data `data/items/items_v2.json`, previews here (`<key>.png`, `sheet_<group>.png`).
- **Overrides** (ItemModels.build(key, {"Part": {"tex": t}})): `Print` (photo, frames), `Page` / `Page right` (notebook), `Note` (notes), `Cover` / `Strap` (journal).

## Weapons

![Weapons](sheet_weapons.png)

| Key | Name | Replaces | Tris | Parts | Size (cm) | Status |
|---|---|---|---|---|---|---|
| `revolver` | Old Revolver | `revolver` | 1560 | 28 | 20.8 x 12 x 3.7 | in the game |
| `kitchen_knife` | Kitchen Knife | (new) | 712 | 11 | 33.3 x 4.8 x 1.9 | not placed yet |
| `claw_hammer` | Claw Hammer | (new) | 1224 | 8 | 32.6 x 12.8 x 2.9 | not placed yet |
| `tire_iron` | Tire Iron | (new) | 452 | 5 | 41.4 x 14.7 x 2.6 | not placed yet |
| `baseball_bat` | Baseball Bat | (new) | 450 | 2 | 83.8 x 6.5 x 6.6 | not placed yet |
| `pump_shotgun` | Pump Shotgun | (new) | 1347 | 15 | 102.9 x 14.4 x 4.3 | not placed yet |
| `rifle_22` | .22 Rifle | (new) | 1134 | 17 | 100.4 x 13.4 x 6 | not placed yet |
| `crowbar` | Crowbar | (new) | 400 | 4 | 59.9 x 9.6 x 2.1 | not placed yet |
| `hatchet` | Hatchet | (new) | 380 | 5 | 33.4 x 10.8 x 2.2 | not placed yet |
| `flare_gun` | Flare Gun | (new) | 844 | 12 | 19.6 x 11.7 x 6.6 | not placed yet |
| `lead_pipe` | Lead Pipe | (new) | 528 | 6 | 41.4 x 2.8 x 2.8 | not placed yet |

### Old Revolver (`revolver`)

![](revolver.png)

- **Model:** `assets/meshes/items_v2/revolver.glb`
- **Description:** Five shots. It has never been fired outside the store.
- **Materials:** Blued steel, Bore, Walnut grip, Worn steel
- **Textures:** `assets/textures/items_v2/v2_blued_worn.png`, `assets/textures/items_v2/v2_polished.png`, `assets/textures/items_v2/v2_walnut_check.png`
- **Examine (Muzzle wear):** A five-shot .38. The bluing is worn pale at the muzzle.
- **Examine (Cylinder):** Five chambers. The cylinder turns with a dry little click.
- **Examine (Grip):** Wood grips, old and dark. Worn smooth where a thumb sits.

### Kitchen Knife (`kitchen_knife`)

![](kitchen_knife.png)

- **Model:** `assets/meshes/items_v2/kitchen_knife.glb`
- **Description:** An eight-inch kitchen knife. Better than nothing.
- **Materials:** Blade, Edge, Handle, Rivet
- **Textures:** `assets/textures/items/b_black_plastic.png`, `assets/textures/items/b_brushed_metal.png`, `assets/textures/items_v2/v2_polished.png`
- **Examine (Edge):** The edge is nicked in two places but still sharp.
- **Examine (Handle):** Three rivets through a black handle.
- **Note:** New weapon. Not placed in the game yet; the name and lines are placeholders.

### Claw Hammer (`claw_hammer`)

![](claw_hammer.png)

- **Model:** `assets/meshes/items_v2/claw_hammer.glb`
- **Description:** A framing hammer from a garage. Heavy at the head.
- **Materials:** Forged steel, Hickory, Polished face, Rubber grip
- **Textures:** `assets/textures/items/b_rubber_grip.png`, `assets/textures/items/b_wood.png`, `assets/textures/items_v2/v2_forged.png`, `assets/textures/items_v2/v2_polished.png`
- **Examine (Face):** The striking face is polished bright from use.
- **Examine (Grip):** A cracked rubber grip, taped where it splits.
- **Note:** New weapon. Not placed in the game yet; the name and lines are placeholders.

### Tire Iron (`tire_iron`)

![](tire_iron.png)

- **Model:** `assets/meshes/items_v2/tire_iron.glb`
- **Description:** An L-shaped lug wrench. Flaked black paint over rust.
- **Materials:** Rusted steel, Socket bore
- **Textures:** `assets/textures/items_v2/v2_rust_paint.png`
- **Examine (Socket):** A lug socket on the short end.
- **Examine (Pry end):** The other end is flattened for prying off hubcaps.
- **Note:** New weapon. Not placed in the game yet; the name and lines are placeholders.

### Baseball Bat (`baseball_bat`)

![](baseball_bat.png)

- **Model:** `assets/meshes/items_v2/baseball_bat.glb`
- **Description:** A 33-inch wooden bat with friction tape on the handle.
- **Materials:** Ash, Grip tape
- **Textures:** `assets/textures/items_v2/v2_ash.png`, `assets/textures/items_v2/v2_tape.png`
- **Examine (Bat):** Dents and scuffs along the barrel.
- **Examine (Tape):** Black friction tape, wound tight.
- **Note:** New weapon. Not placed in the game yet; the name and lines are placeholders.

### Pump Shotgun (`pump_shotgun`)

![](pump_shotgun.png)

- **Model:** `assets/meshes/items_v2/pump_shotgun.glb`
- **Description:** A 12-gauge pump. Worn walnut and blued steel.
- **Materials:** Blued steel, Bore, Brass bead, Forend, Recoil pad, Walnut stock
- **Textures:** `assets/textures/items/b_brass.png`, `assets/textures/items_v2/v2_blued_worn.png`, `assets/textures/items_v2/v2_grooved.png`, `assets/textures/items_v2/v2_pad.png`, `assets/textures/items_v2/v2_walnut.png`
- **Examine (Forend):** Rack it to chamber a shell.
- **Examine (Stock):** Oiled walnut, scratched along the comb.
- **Note:** New weapon. Not placed in the game yet; the name and lines are placeholders.

### .22 Rifle (`rifle_22`)

![](rifle_22.png)

- **Model:** `assets/meshes/items_v2/rifle_22.glb`
- **Description:** A bolt-action .22. A farm gun, light and quiet.
- **Materials:** Blued steel, Bore, Butt plate, Stock
- **Textures:** `assets/textures/items_v2/v2_birch.png`, `assets/textures/items_v2/v2_blued_worn.png`
- **Examine (Bolt knob):** Work the bolt to chamber a round.
- **Examine (Magazine):** A small box magazine.
- **Note:** New weapon. Not placed in the game yet; the name and lines are placeholders.

### Crowbar (`crowbar`)

![](crowbar.png)

- **Model:** `assets/meshes/items_v2/crowbar.glb`
- **Description:** A two-foot wrecking bar. The red paint is mostly gone.
- **Materials:** Painted steel, Slot
- **Textures:** `assets/textures/items_v2/v2_red_chipped.png`
- **Examine (Claw):** A split claw for nails, curled into a hook.
- **Examine (Chisel end):** The flat end is worn bright from prying.
- **Note:** New weapon. Not placed in the game yet; the name and lines are placeholders.

### Hatchet (`hatchet`)

![](hatchet.png)

- **Model:** `assets/meshes/items_v2/hatchet.glb`
- **Description:** A camp hatchet from the woodpile.
- **Materials:** Edge, Forged steel, Handle
- **Textures:** `assets/textures/items/b_wood.png`, `assets/textures/items_v2/v2_forged.png`, `assets/textures/items_v2/v2_polished.png`
- **Examine (Edge):** Sharpened by hand. The edge is uneven.
- **Examine (Handle):** Smooth hickory, dark where it's been held.
- **Note:** New weapon. Not placed in the game yet; the name and lines are placeholders.

### Flare Gun (`flare_gun`)

![](flare_gun.png)

- **Model:** `assets/meshes/items_v2/flare_gun.glb`
- **Description:** An orange signal pistol and one red flare.
- **Materials:** Black plastic, Bore, Brass base, Flare shell, Orange plastic
- **Textures:** `assets/textures/items/b_black_plastic.png`, `assets/textures/items/b_brass.png`, `assets/textures/items_v2/v2_orange_plastic.png`
- **Examine (Barrel):** It breaks open at the hinge to load a flare.
- **Examine (Spare flare):** One 12-gauge flare. It will burn bright for a few seconds.
- **Note:** New weapon. Not placed in the game yet; the name and lines are placeholders.

### Lead Pipe (`lead_pipe`)

![](lead_pipe.png)

- **Model:** `assets/meshes/items_v2/lead_pipe.glb`
- **Description:** A length of old plumbing pipe with a coupling on the end.
- **Materials:** Bore, Galvanised pipe
- **Textures:** `assets/textures/items_v2/v2_galvanised.png`
- **Examine (Coupling):** The coupling makes the end heavy.
- **Examine (Threads):** Threaded at the other end, crusted with rust.
- **Note:** New weapon. Not placed in the game yet; the name and lines are placeholders.

## Essential items

![Essential items](sheet_essentials.png)

| Key | Name | Replaces | Tris | Parts | Size (cm) | Status |
|---|---|---|---|---|---|---|
| `flashlight` | Flashlight | `flashlight` | 829 | 10 | 26.6 x 4.7 x 4.6 | in the game |
| `flashlight_dead` | Flashlight (no batteries) | `flashlight_dead` | 829 | 10 | 26.6 x 4.7 x 4.6 | in the game |
| `batteries` | D Batteries | `batteries` | 558 | 6 | 6.7 x 9.3 x 6.2 | in the game |
| `battery_half` | Battery (half charge) | `battery_half` | 279 | 3 | 4.1 x 6.5 x 3.3 | in the game |
| `ammo` | .38 Rounds | `ammo` | 2858 | 50 | 8.1 x 7.9 x 8.2 | in the game |
| `medicine` | Pills | `medicine` | 972 | 6 | 3.8 x 7.7 x 3.7 | in the game |
| `house_keys` | House keys | `house_keys` | 1056 | 9 | 8.7 x 6.5 x 0.6 | in the game |
| `truck_keys` | Truck keys | `truck_keys` | 1218 | 11 | 7.2 x 7.3 x 0.9 | in the game |
| `shells` | 12-Gauge Shells | (new) | 768 | 8 | 8 x 2.2 x 6.7 | not placed yet |
| `rounds_22` | .22 Rounds | (new) | 330 | 7 | 5.7 x 2.2 x 5.3 | not placed yet |
| `flares` | Flares | (new) | 360 | 4 | 9.1 x 2.4 x 5 | not placed yet |
| `dish_rag` | Dish Rag | (new) | 1108 | 13 | 23.2 x 3.5 x 10.5 | not placed yet |
| `alcohol` | Rubbing Alcohol | (new) | 825 | 4 | 6.4 x 18.1 x 6.4 | not placed yet |
| `bandage` | Bandage | (new) | 1224 | 6 | 6.2 x 5.2 x 13.5 | not placed yet |
| `beatemups` | Beat-em'-ups | (new) | 720 | 7 | 6.5 x 9.8 x 2.6 | not placed yet |
| `beatemups_pill` | Beat-em'-up Pill | (new) | 630 | 2 | 2.3 x 5.8 x 2.3 | not placed yet |
| `quetiapine` | Quetiapine | (new) | 867 | 3 | 4 x 9 x 4 | not placed yet |
| `quetiapine_tab` | Quetiapine Tablets | (new) | 480 | 2 | 2.1 x 0.3 x 1.5 | not placed yet |
| `uncle_elis` | Uncle Eli's Feel-Goods | (new) | 867 | 3 | 5.3 x 9.8 x 5.4 | not placed yet |
| `uncle_elis_capsule` | Uncle Eli's Capsules | (new) | 648 | 6 | 2.8 x 0.7 x 2.4 | not placed yet |

### Flashlight (`flashlight`)

![](flashlight.png)

- **Model:** `assets/meshes/items_v2/flashlight.glb`
- **Description:** A heavy metal flashlight. The beam is yellow and doesn't reach far.
- **Materials:** Bezel, Head, Knurled body, Lens glass, Reflector, Rubber
- **Textures:** `assets/textures/items/b_brushed_metal.png`, `assets/textures/items/b_knurled.png`, `assets/textures/items/b_rubber_grip.png`, `assets/textures/items_v2/v2_polished.png`
- **Examine (Switch boot):** The switch clicks. Nothing, until there are batteries in it.
- **Examine (Lens):** A plain glass lens over a dented reflector.

### Flashlight (no batteries) (`flashlight_dead`)

![](flashlight_dead.png)

- **Model:** `assets/meshes/items_v2/flashlight_dead.glb`
- **Description:** A heavy metal flashlight. Clicks. Nothing.
- **Materials:** Bezel, Head, Knurled body, Lens dead glass, Reflector, Rubber
- **Textures:** `assets/textures/items/b_brushed_metal.png`, `assets/textures/items/b_knurled.png`, `assets/textures/items/b_rubber_grip.png`, `assets/textures/items_v2/v2_polished.png`
- **Examine (Switch boot):** The switch clicks. Nothing, until there are batteries in it.
- **Examine (Lens):** A plain glass lens over a dented reflector.

### D Batteries (`batteries`)

![](batteries.png)

- **Model:** `assets/meshes/items_v2/batteries.glb`
- **Description:** Two D batteries. A full charge for the flashlight.
- **Materials:** Cell wrap, Terminal
- **Textures:** `assets/textures/items_v2/v2_dcell.png`
- **Examine (Cell 1):** Size D, 1.5 volts. Still sealed in their wrap.

### Battery (half charge) (`battery_half`)

![](battery_half.png)

- **Model:** `assets/meshes/items_v2/battery_half.glb`
- **Description:** From Louis's coat pocket. Half a charge, maybe.
- **Materials:** Terminal, Worn cell wrap
- **Textures:** `assets/textures/items_v2/v2_dcell_worn.png`
- **Examine (Cell):** The wrapper is scuffed and peeling at the seam.

### .38 Rounds (`ammo`)

![](ammo.png)

- **Model:** `assets/meshes/items_v2/ammo.glb`
- **Description:** Loose .38 cartridges.
- **Materials:** Box label, Brass case, Cardboard, Lead, Primer, Tray
- **Textures:** `assets/textures/items/b_brass.png`, `assets/textures/items/b_cardboard.png`, `assets/textures/items_v2/v2_ammo_label.png`
- **Examine (Box label):** .38 Special. A cardboard box, half empty.
- **Examine (Round 1):** Round-nose lead bullets in brass cases.

### Pills (`medicine`)

![](medicine.png)

- **Model:** `assets/meshes/items_v2/medicine.glb`
- **Description:** An orange prescription bottle, a few left. Takes the edge off. (Heals a little.)
- **Materials:** Amber glass, Cap, Label, Pill
- **Textures:** `assets/textures/items_v2/v2_pill_label.png`
- **Examine (Label):** TAKE ONE AS NEEDED FOR PAIN. REFILLS: 0.

### House keys (`house_keys`)

![](house_keys.png)

- **Model:** `assets/meshes/items_v2/house_keys.glb`
- **Description:** Front door and back door. The brass one sticks.
- **Materials:** Brass key, Hole, Key groove, Nickel key, Split ring
- **Textures:** `assets/textures/items/b_brass.png`, `assets/textures/items/b_brushed_metal.png`
- **Examine (Brass key blade):** The brass one is bent a little at the tip.

### Truck keys (`truck_keys`)

![](truck_keys.png)

- **Model:** `assets/meshes/items_v2/truck_keys.glb`
- **Description:** A ring of keys on a red fob, from Louis's safe.
- **Materials:** Fob strap, Hole, Key groove, Nickel key, Red fob, Rubber head, Split ring
- **Textures:** `assets/textures/items/b_brushed_metal.png`, `assets/textures/items_v2/v2_fob.png`
- **Examine (Fob):** A red rubber fob, cracked with age. FERMIN in faded marker.

### 12-Gauge Shells (`shells`)

![](shells.png)

- **Model:** `assets/meshes/items_v2/shells.glb`
- **Description:** Red plastic shotgun shells.
- **Materials:** Brass base, Shell hull
- **Textures:** `assets/textures/items/b_brass.png`
- **Examine (Shell 1):** 12-gauge buckshot.
- **Note:** Ammo for the pump shotgun. Not placed in the game yet.

### .22 Rounds (`rounds_22`)

![](rounds_22.png)

- **Model:** `assets/meshes/items_v2/rounds_22.glb`
- **Description:** A small box of .22 long rifle cartridges.
- **Materials:** Brass case, Lead, Small box
- **Textures:** `assets/textures/items/b_brass.png`, `assets/textures/items_v2/v2_box22.png`
- **Examine (Small box):** Fifty rounds when it was new.
- **Note:** Ammo for the .22 rifle. Not placed in the game yet.

### Flares (`flares`)

![](flares.png)

- **Model:** `assets/meshes/items_v2/flares.glb`
- **Description:** 12-gauge signal flares, for the flare gun.
- **Materials:** Brass base, Flare shell
- **Textures:** `assets/textures/items/b_brass.png`
- **Examine (Flare 1):** They burn bright red for a few seconds.
- **Note:** Ammo for the flare gun. Not placed in the game yet.

### Dish Rag (`dish_rag`)

![](dish_rag.png)

- **Model:** `assets/meshes/items_v2/dish_rag.glb`
- **Description:** A dish rag from the kitchen.
- **Materials:** Cloth, Threads
- **Textures:** `assets/textures/items_v2/v2_rag.png`
- **Examine (Rag top):** Soft cotton, washed thin, with two blue stripes. It's damp.
- **Examine (Lifted corner):** A corner is frayed where it was cut.

### Rubbing Alcohol (`alcohol`)

![](alcohol.png)

- **Model:** `assets/meshes/items_v2/alcohol.glb`
- **Description:** Half a bottle. Stings like hell. Combine with a rag to make a bandage.
- **Materials:** Bottle, Cap, Label, Rubbing alcohol
- **Textures:** `assets/textures/items_v2/v2_alcohol_label.png`
- **Examine (Label):** ISOPROPYL ALCOHOL 70%. FOR EXTERNAL USE ONLY.
- **Examine (Liquid):** About half left.

### Bandage (`bandage`)

![](bandage.png)

- **Model:** `assets/meshes/items_v2/bandage.glb`
- **Description:** A rag soaked in rubbing alcohol. Moves Caution back to Fine.
- **Materials:** Cloth, Tie strip
- **Textures:** `assets/textures/items_v2/v2_cloth.png`
- **Examine (Roll):** Rolled tight and knotted. It smells of rubbing alcohol.
- **Examine (Loose end):** The loose end is still damp.

### Beat-em'-ups (`beatemups`)

![](beatemups.png)

- **Model:** `assets/meshes/items_v2/beatemups.glb`
- **Description:** A small, old-fashioned box of strength tablets. The box promises a lot.
- **Materials:** Back, Bottom, Front, Inside, Side L, Side R, Top
- **Textures:** `assets/textures/items_v2/v2_bu_back.png`, `assets/textures/items_v2/v2_bu_bottom.png`, `assets/textures/items_v2/v2_bu_front.png`, `assets/textures/items_v2/v2_bu_side_l.png`, `assets/textures/items_v2/v2_bu_side_r.png`, `assets/textures/items_v2/v2_bu_top.png`
- **Examine (Front):** "TURNS NOODLE ARMS INTO WRECKING BALLS!"
- **Examine (Back):** "WARNING: MAY CAUSE EXTREME HANDSHAKES. NOT FOR ROBOTS."
- **Note:** The face on the front, back and right side is a stock photograph, cropped to a 56 x 53 texture (tools/art_src/beatemups_head.png) and put on a low-poly figure (tools/pillbox_figure.py). Confirm the stock licence covers this use.

### Beat-em'-up Pill (`beatemups_pill`)

![](beatemups_pill.png)

- **Model:** `assets/meshes/items_v2/beatemups_pill.glb`
- **Description:** One huge red capsule with a lightning bolt on it. It looks like it came from a gas station.
- **Materials:** Capsule
- **Textures:** `assets/textures/items_v2/v2_pill_bolt.png`
- **Examine (Pill body):** A big yellow lightning bolt on the side. Subtle.
- **Examine (Pill cap):** The two halves meet at a ridge in the middle.

### Quetiapine (`quetiapine`)

![](quetiapine.png)

- **Model:** `assets/meshes/items_v2/quetiapine.glb`
- **Description:** A pharmacy bottle of quetiapine tablets. Prescription only.
- **Materials:** Cap, Glass, Label
- **Textures:** `assets/textures/items_v2/v2_quet_label.png`
- **Examine (Label):** QUETIAPINE 100 mg TABLETS. TAKE AS DIRECTED BY YOUR DOCTOR.
- **Note:** Heals the player (how much is not defined yet). The label text is placeholder: no real pharmacy, patient or prescriber.

### Quetiapine Tablets (`quetiapine_tab`)

![](quetiapine_tab.png)

- **Model:** `assets/meshes/items_v2/quetiapine_tab.glb`
- **Description:** Small, flat, round yellow tablets, stamped 261.
- **Materials:** Tablet, Tablet back
- **Textures:** `assets/textures/items_v2/v2_quet_tab.png`
- **Examine (Tablet A):** Stamped 261.
- **Note:** Heals the player (how much is not defined yet). Much smaller than the Beat-em'-up pill.

### Uncle Eli's Feel-Goods (`uncle_elis`)

![](uncle_elis.png)

- **Model:** `assets/meshes/items_v2/uncle_elis.glb`
- **Description:** A bottle from Uncle Eli. A back-alley treatment for those unlucky enough to need it.
- **Materials:** Cap, Glass, Label
- **Textures:** `assets/textures/items_v2/v2_elis_label.png`
- **Examine (Label):** "UNCLE ELI'S FEEL-GOODS. BACK-ALLEY RELIEF." A man with his arms crossed, staring right at you.
- **Examine (Label):** On the back: a sad face, a big yellow arrow, a smiley face. Before and after.
- **Note:** Dampens incoming damage and impairs the player's vision (amounts and duration not defined yet). The man on the label is a stock photograph on a 3D head (tools/pitchman_model.py); confirm its licence.

### Uncle Eli's Capsules (`uncle_elis_capsule`)

![](uncle_elis_capsule.png)

- **Model:** `assets/meshes/items_v2/uncle_elis_capsule.glb`
- **Description:** Small white capsules, no markings.
- **Materials:** Capsule, Capsule cap
- **Note:** Dampens incoming damage and impairs the player's vision (amounts and duration not defined yet).

## Story items

![Story items](sheet_story.png)

| Key | Name | Replaces | Tris | Parts | Size (cm) | Status |
|---|---|---|---|---|---|---|
| `picture_frame` | Picture Frame | (new) | 206 | 9 | 15 x 20 x 14.4 | not placed yet |
| `picture_frame_broken` | Picture Frame (broken) | (new) | 340 | 25 | 15 x 20.7 x 17.9 | not placed yet |
| `journal` | Norah's journal | `journal` | 272 | 4 | 13.3 x 1.8 x 23 | in the game |
| `notebook` | Notebook | (new) | 1402 | 22 | 22 x 0.8 x 15.3 | not placed yet |
| `note_torn` | Torn Note | (new) | 476 | 1 | 10.4 x 0.5 x 8.4 | not placed yet |
| `note_crumpled` | Crumpled Note | (new) | 1212 | 1 | 13.5 x 0.6 x 17 | not placed yet |
| `note_folded` | Folded Note | (new) | 780 | 1 | 11 x 1.9 x 14 | not placed yet |
| `photo` | Photo | `photo` | 168 | 2 | 8.8 x 0.5 x 10.7 | in the game |
| `rosary` | Louis's Rosary | `rosary` | 3322 | 64 | 10.3 x 1.1 x 11.7 | in the game |
| `roses_ring` | Rose's Wedding Band | `roses_ring` | 1968 | 4 | 6.6 x 2.4 x 6.8 | in the game |

### Picture Frame (`picture_frame`)

![](picture_frame.png)

- **Model:** `assets/meshes/items_v2/picture_frame.glb`
- **Description:** A wooden 5 x 7 frame with a photo behind the glass.
- **Materials:** Backing, Frame glass, Frame wood, Mat board, Print
- **Textures:** `assets/textures/items/b_cardboard.png`, `assets/textures/items/b_paper.png`, `assets/textures/items/b_photo.png`, `assets/textures/items_v2/v2_walnut.png`
- **Examine (Print):** A photo behind the glass. (Swap the print per story beat.)
- **Note:** Story prop. The print is a placeholder: override 'Print' with ItemModels.photo_print(...) per beat.

### Picture Frame (broken) (`picture_frame_broken`)

![](picture_frame_broken.png)

- **Model:** `assets/meshes/items_v2/picture_frame_broken.glb`
- **Description:** The glass is smashed out of the frame. The photo is still inside.
- **Materials:** Backing, Frame glass, Frame wood, Mat board, Print
- **Textures:** `assets/textures/items/b_cardboard.png`, `assets/textures/items/b_paper.png`, `assets/textures/items/b_photo.png`, `assets/textures/items_v2/v2_walnut.png`
- **Examine (Glass shard 1):** Cracked out from one point, like something struck it.
- **Examine (Print):** A photo behind the broken glass. (Swap the print per story beat.)
- **Note:** Story prop. The print is a placeholder: override 'Print' with ItemModels.photo_print(...) per beat.

### Norah's journal (`journal`)

![](journal.png)

- **Model:** `assets/meshes/items_v2/journal.glb`
- **Description:** Addie's week, Pickle, work, Louis and the porch step.
- **Materials:** Cover, Page edges, Ribbon, Strap
- **Textures:** `assets/textures/items/b_leather.png`, `assets/textures/items_v2/v2_page_edges.png`
- **Examine (Strap):** An elastic strap holds it shut. The leather is soft at the corners.

### Notebook (`notebook`)

![](notebook.png)

- **Model:** `assets/meshes/items_v2/notebook.glb`
- **Description:** A small spiral notebook, lying open.
- **Materials:** Notebook cover, Page, Page edges, Page right, Spiral wire
- **Textures:** `assets/textures/items/b_cardboard.png`, `assets/textures/items_v2/v2_notebook_page.png`, `assets/textures/items_v2/v2_notebook_page2.png`, `assets/textures/items_v2/v2_page_edges.png`
- **Examine (Page):** Handwriting fills the page. (Placeholder: override 'Page' / 'Page right'.)
- **Note:** Story prop. Pages show placeholder scribble: override 'Page' and 'Page right' with the real writing.

### Torn Note (`note_torn`)

![](note_torn.png)

- **Model:** `assets/meshes/items_v2/note_torn.glb`
- **Description:** A scrap torn from a lined pad.
- **Materials:** Note
- **Textures:** `assets/textures/items_v2/v2_note_torn.png`
- **Examine (Note):** Hurried handwriting. (Placeholder: override 'Note'.)
- **Note:** Story prop. Writing is placeholder scribble: override 'Note'.

### Crumpled Note (`note_crumpled`)

![](note_crumpled.png)

- **Model:** `assets/meshes/items_v2/note_crumpled.glb`
- **Description:** A page that was balled up and smoothed out again.
- **Materials:** Note
- **Textures:** `assets/textures/items_v2/v2_note_crumpled.png`
- **Examine (Note):** Creases run through the words. (Placeholder: override 'Note'.)
- **Note:** Story prop. Writing is placeholder scribble: override 'Note'.

### Folded Note (`note_folded`)

![](note_folded.png)

- **Model:** `assets/meshes/items_v2/note_folded.glb`
- **Description:** A note folded in half, half open.
- **Materials:** Note
- **Textures:** `assets/textures/items_v2/v2_note_folded.png`
- **Examine (Note):** Written in pencil. (Placeholder: override 'Note'.)
- **Note:** Story prop. Writing is placeholder scribble: override 'Note'.

### Photo (`photo`)

![](photo.png)

- **Model:** `assets/meshes/items_v2/photo.glb`
- **Description:** An instant photo, a little curled.
- **Materials:** Print, Print back
- **Textures:** `assets/textures/items/b_photo.png`

### Louis's Rosary (`rosary`)

![](rosary.png)

- **Model:** `assets/meshes/items_v2/rosary.glb`
- **Description:** Worn smooth. A paper tag: "Rose's. For keeping."
- **Materials:** Bead, Chain, Our Father bead, Paper tag, String
- **Textures:** `assets/textures/items_v2/v2_rosary_tag.png`
- **Examine (Paper tag):** A paper tag on the cross, in Louis's hand: "Rose's. For keeping."

### Rose's Wedding Band (`roses_ring`)

![](roses_ring.png)

- **Model:** `assets/meshes/items_v2/roses_ring.glb`
- **Description:** Gold, worn thin, a small garnet. Inside: "L. & R. Forever." On the chain Louis wore it on, snapped.
- **Materials:** Chain, Garnet, Gold
- **Examine (Band):** Engraved inside: "L. & R. Forever."
- **Examine (Garnet):** A small garnet, deep red.
- **Examine (Chain):** The chain Louis wore it on. One link is snapped open.
