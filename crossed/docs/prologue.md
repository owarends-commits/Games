# Prologue notes

All four prologue passes in build order.

## Pass 1: Blockout (the building)

_Merged from `docs/BLOCKOUT_NOTES.md`._


Convention: 1 unit = 1 metre, Y up, north = −Z, east = +X. The main entrance threshold is at (0, 0, 0) and the building extends north. The party room lies west of the hallway.

### Built to the debrief (established)

**Layout**
- **Foyer:** 4.4 m wide × 3.5 m deep, with the 2.8 m main entrance in the south wall.
- **Hallway:** 2.3 m wide, from z −3.5 to z −16.0.
- **Party room:** 13.9 × 10.0 m interior (x −15.2 to −1.3, z −18.0 to −8.0). Ceiling 3.2 m throughout.
- **Party-room doorway:** 2.0 m wide, in the hallway's west wall, z −15.5 to −13.5. The player walks the hallway and turns left into the party room.

**Windows and banner**
- Six windows, 1.4 × 1.3 m, sill at 0.95 m:
  - north wall at x −11.5 and −5.0
  - south wall at x −11.5 and −5.0
  - west wall at z −15.5 and −10.5
- **The breach window** is the west wall window at z −15.5. Its glass is `Geometry/Windows/WindowWestBreach/BreachGlass`.
- The **"HAPPY BIRTHDAY AMELIA" banner** is on the west wall at z −13, between the two west windows. This follows the debrief; the old 2D maps had it on the north wall.

**Outside**
- Kenneth's BMW is at (−6.5, 0, 5.5), its front facing the street (+Z).
- Parking lot with two rows of stalls and an aisle, sidewalk, curb, hedge, street, five lamp posts, rain.

**Cameras and zones**

| Camera | Debrief # | Trigger |
|---|---|---|
| Cam1_LotArrival | 1 | Zone_Exterior (lowest priority, covers the lot) |
| CamF_Foyer | (added) | Zone_Foyer |
| Cam2_Hallway | 2 | Zone_HallSouth (z −12 to −3.4) |
| Cam6_EscapeHall | 6 | Zone_HallNorth (z −16 to −11.8) |
| Cam3_PartyOverview | 3 | Zone_PartyEast (x −8 to −1.15) |
| Cam3b_PartyWest | (added) | Zone_PartyWest (x −15.2 to −7.8) |
| Cam4_Breach | 4 | Scripted: `Cameras.push_override()` |
| Cam5_CrowdInspection | 5 | Scripted |
| Cam7_LotAftermath | 7 | Scripted |

Zones overlap slightly. The most recently entered zone wins ties, so standing on a seam doesn't make the camera flicker. In camera-relative mode, the player keeps the old camera's direction through a cut until the stick is released.

**ACROSS breach staging (`ACROSSBreach` node)**
- `BreachWindow`
- `LandingPoint` (−13.7, 0, −15.4)
- `LandingClearArea`: x −15.1 to −12.2, z −17.2 to −13.6. The walkthrough test checks it stays free of furniture.
- `CrowdSpot1` to `CrowdSpot4`
- `FirstLungeTarget`

`StoryMarkers` holds:
- `PlayerSpawn_Exterior`
- `BMW_DriverDoor`
- `PunchTableSpot`
- `KennethSmallTalk`
- `AdalineMats`
- `ParentGroupA` to `ParentGroupD`

### My assumptions (change freely)

**Geometry**
- Wall thicknesses: 0.25 m exterior, 0.2 m interior.
- Window size and sill height. The debrief gives positions only.
- Entrance doors are outward-opening commercial doors, propped open against the façade.
- Restroom, storage and office doors along the hallway are decorative and closed, with no collision.

**Party room**
- Furniture layout:
  - cake table and gift table along the north wall
  - punch and snack tables along the east wall
  - craft table, a 4 × 3 play-mat grid
  - ball pit in the south-west corner
  - chair rows along the south and west walls
- The landing area under the breach window is kept clear on purpose.

**Outside**
- The hedge, street layout and positions of the other nine cars. The debrief only fixes the BMW.

**Lighting**
- Party room: warm and bright.
- Hallway: dim, with one flickering fluorescent tube and a red emergency light.
- Lot: sodium street lights and a moonlit fill.

**Cameras**
- Two cameras that aren't in the debrief: **CamF_Foyer** and **Cam3b_PartyWest**. One overview couldn't show the whole 14 m room while keeping the doorway readable.

**Player**
- 1.78 m tall, walk 1.7 m/s, run 3.8 m/s, turn 170°/s.

### Known limits of this pass

- The player is a box-figure placeholder. Kenneth, Adaline, the Stranger, NPCs and the ACROSS aren't modeled yet; sprite sheets were deliberately not used as 3D characters.
- No encounter logic yet. The markers and scripted cameras are in place for the breach state machine.
- Windows don't shatter yet: `BreachGlass` is a single quad, ready to be swapped for a breakable mesh.
- No doors open, there's no interaction, and there's no audio.
- The level is built from CSG boxes. For the final art, convert it to meshes, or rebuild it in Blender, using the same measurements.

### Next steps

1. Breach encounter state machine:
   - CALM → IMPACT → LANDING → CROWD_INSPECTION → FIRST_LUNGE → PANIC → ESCAPE
   - drive it with the markers and scripted cameras
2. Low-poly models: Kenneth, Adaline, the ACROSS, then NPCs.
3. Breakable glass and the window-impact effect.
4. Swap the placeholder player for Kenneth, rigged, with tank-control animations.

## Pass 2: Story (models, first story pass)

_Merged from `docs/STORY_PASS_NOTES.md`._


> Parts of this are superseded by `ENDING_PASS_NOTES.md`: the cameras, the dialogue layout (every line now goes in the box with a portrait), "Stranger" naming, the hallway chase and the full ending.

This pass adds characters, a dialogue system and the prologue story, scripted from the opening shot to the BMW leaving the lot. The town drive (Phase 6) is the next milestone.

### How to play it

- **Run (F5):** opens `scenes/prologue/prologue.tscn`, the main scene.
- **Skip ahead:** add a user arg to the run command:
  - `-- start=party` jumps to the party with Kenneth inside
  - `-- start=breach` starts the window breach
  - `-- start=lot` starts outside, after the escape
  - In the editor, set these under Project → Project Settings → Run → "Main Run Args".
- **F5 in game** restarts the prologue.
- **Controls:**
  - E / Space: interact and advance dialogue
  - F1: switch control scheme
  - F3: debug readout

### Characters (`assets/characters/`)

The models are built by `tools/build_characters.py` as rigid-skinned glTF:
- every body segment is bound 100% to one bone, the way late-90s survival-horror characters were made
- about 450 triangles each, 704 for the ACROSS
- one 128×128 texture atlas each
- a 17-bone humanoid skeleton

Open any `.glb` in Blender to refine it; Godot re-imports on save. Re-running the script overwrites the files, so once someone starts editing models by hand, stop using the script for that character.

| Model | Who | Source of the look |
|---|---|---|
| `kenneth` | Kenneth Martin | Narrative sheet: black puffer, slim jeans, brown belt, short brown hair, blue eyes, stubble |
| `adaline` | Adaline | Yellow party dress, red shoes, long brown hair (debrief + asset manifest) |
| `stranger` | The Stranger | Bald, plump, white/green knit sweater, khakis, brown belt; small burned cross on the left thigh (asset manifest) |
| `rachel` | Rachel, Amelia's mom | Blonde ponytail, pink cardigan, jeans (manifest) |
| `marcus`, `denise` | Supporting parents | Manifest descriptions |
| `dad2`, `mom2`, `dad3` | Background parents | dad2 from the manifest; mom2 and dad3 are **new filler designs** |
| `amelia`, `kid_boy`, `kid_girl` | Kids | Manifest descriptions |
| `across` | The base ACROSS | Debrief: gaunt, ribs and vertebrae, white eyes (full-bright), patchy hair, smoking hip brand |

**Human animations:**
- `idle`, `walk`, `run`, `walk_hand`, `idle_hand`
- `talk`, `listen`, `hold_cup`, `scared`, `lean_look`, `cower`, `panic_run`
- `fall`, `down`, `cry`, `play`, `wave`, `hug`, `beg`, `shout`

**ACROSS animations:**
- `land`, `folded`, `awaken` (a 0.18 s snap with no wind-up)
- `quad_idle`, `crawl`, `lunge`, `attack`, `swipe`, `shamble`, `still`

### Dialogue (`dialogue/prologue.json`, `scripts/dialogue/`)

- **Format:** conversations are lists of lines. Each line has a speaker (`who`), a mood that picks the portrait, and `text`.
- **Portraits:** your 12-frame portraits drive the box. The `<mood>` frame shows while idle, and `<mood>_talk` alternates with it as mouth flaps while the text types out.
- **Barks:** one-line captions for crowd voices and Kenneth's shouts. They don't stop play.
- **Optional keys:**
  - `auto` advances the line by itself
  - `cut` interrupts a line partway through; Marcus is cut off by the breaking window this way
- **Speakers without portraits:** background parents and kids show a name only.
- **Display:** the HUD draws at 2× over the 320×240 game view, so portraits land 1:1 on screen pixels and text stays chunky.
- **Font:** DejaVu (free license, included) as a stand-in until a real pixel font is chosen.

**All dialogue wording is a draft.** The beats follow the narrative sheet, but every line is a proposal to edit.

### The prologue, beat by beat (`scripts/cutscenes/`)

1. **Opening:** title, then a crane shot from high over Kennedy down to the BMW in the rain. Caption: "PROLOGUE — Kennedy, Washington".
2. **Arrival:** the car conversation plays over the BMW. Kenneth and Adaline get out, and she takes his hand. Kenneth walks at a walk while she holds it, and she follows at his left.
3. **Hallway:** a short exchange when they enter the dark hallway.
4. **Party entry:** Rachel greets them, Adaline runs off to the mats, and the objective becomes "Get some punch."
5. **Party:**
   - Kenneth can talk to Rachel, Denise, the Stranger, Adaline and the kids.
   - Getting punch gives him a cup.
   - Talking to Marcus after the punch starts the small talk that the window interrupts.
6. **The breach** (`breach_sequence.gd`) runs the debrief's state machine:
   - **WINDOW_IMPACT:** Cam4, crash and thump, a 3-frame white flash, camera shake, glass burst, a chair knocked over.
   - **CREATURE_LANDED:** the body lies folded and completely still, and everyone freezes and turns. Cuts to Cam3, with murmurs.
   - **CROWD_INSPECTION:** Cam5. Three adults edge in, Rachel pulls the kids back, the brand starts smoking, and the "Is that a person?" barks play.
   - **NEAR_SILENCE:** about 5.5 s of near-nothing. A shard rolls to a stop and a balloon sways.
   - **ACROSS_AWAKENS:** a 0.18 s snap to all fours with a shriek, no camera cut and no musical sting.
   - **FIRST_LUNGE:** it takes down the nearest adult, with a wide cut to Cam3 on the hit.
   - **PANIC_AND_ESCAPE:** control comes back to Kenneth.
     - The crowd bottlenecks at the doorway.
     - The ACROSS chases and knocks down a father, then a mother and child.
     - It swipes Kenneth aside if he gets close. There's no fail state; he's shoved and loses a moment.
     - Kenneth shouts for Adaline.
7. **Escape to the lot:** Cam7 establishes the aftermath: fires, a crashed car, debris, distant screams, and ACROSS converging from the street and the alley.
8. **Reunion:** Adaline and the Stranger wait by the BMW. Kenneth and Adaline hug, the Stranger begs, and Kenneth agrees.
9. **Drive-off:** car doors, headlights, the engine. The BMW pulls forward through the empty stall, jumps the curb through a gap in the hedge, and takes the street east. Then fade out and the end card.

### Decisions I made (change freely)

**Panic and the escape**
- **The Stranger takes Adaline out of the room** at the start of the panic. It's easy to miss from the overview camera, and Adaline later says "The man held my hand. He found me." This explains how she gets to the car without deciding who he is. Cut it if it says too much.
- **No fail state in the panic.** The ACROSS shoves Kenneth aside instead of killing him, in line with the debrief's "readable, don't take control away for long".
- **Victims:**
  - Dad in glasses: the first lunge, attacked on the floor.
  - Dad in a hoodie: knocked down.
  - A mother and her daughter: knocked unconscious.
  - The violence is suggested, not shown.

**Parking lot and the drive**
- A **gap in the lot hedge** at x −8.6 to −4.4, so "jumps the curb" is a straight line from the BMW's empty stall.
- **Town backdrop:** low building blocks south of the street and on either side of the lot, with lit windows, so the lot isn't floating in the dark. Placeholder until `city_drive.png` is turned into real streets.

**Opening and presentation**
- **The America → Washington map zoom is not built yet.** No map asset is available here, so the opening uses a crane shot over the town instead.
- **Sound is all synthesized placeholder** (`tools/make_audio.py`): rain, babble, glass, the shriek, screams, engine. It's enough to time the beats, especially the near-silence. Swap any `.wav` for a real recording with the same name.

## Pass 3: Ending (cameras, dialogue, chase, ending)

_Merged from `docs/ENDING_PASS_NOTES.md`._


This pass follows your notes on the first playable prologue. Where it differs from `STORY_PASS_NOTES.md`, this file wins.

### Cameras you can navigate by

Every fixed camera now shows the way out of the space it covers.

| Area | Walking in | During the panic (`Cameras.escape_mode`) |
|---|---|---|
| Foyer | `CamF_Foyer`, from the hallway mouth: front doors always in frame | same |
| Hallway, south half | `Cam2a_HallSouth`, looking north | `Cam6b_EscapeHallSouth`, looking at the foyer and front doors |
| Hallway, north half | `Cam2b_HallNorth`: the lit party doorway on the left is the focus | `Cam6a_EscapeHallNorth`, looking down the hall to the exit |
| Party room, east half | `Cam3a_PartyEast`: doorway and punch table with its bowl both in frame | same (it already faces the door) |
| Party room, west half | `Cam3b_PartyWest`: banner and breach window | `Cam3c_PartyWestExit`, facing the doorway |

**Making the exits readable:**
- green EXIT signs over the party doorway (both sides) and the front entrance
- pale trim around the party doorway
- brighter warm light spilling out of the party room into the hall

**Party entry cutscene:** it now looks from inside the room toward the door. Kenneth and Adaline walk in, Rachel meets them, and the Stranger waves from the snack table.

### Dialogue

- **One speaker at a time, always in the box, always with a portrait.** That includes the window-break lines, the panic shouts and the voices in the lot.
- **Layout follows the portrait spec:**
  - the bust sits in a bottom corner with a name plate underneath
  - Kenneth speaks from the left, everyone else from the right, mirrored
  - the box has a solid dark background; the objective line and the "[E]" prompt have their own backing
- **How lines advance:**
  - Cutscene lines, like the breach, move on by themselves.
  - Lines during gameplay, like shouts in the panic, also move on by themselves, never stop Kenneth, and wait their turn.
- **"Stranger":** every speaker without a real name is now called Stranger, including the man in the sweater.
- **New portrait sets, 12 frames each:** the dad in the grey hoodie, the mom in the green sweater, the dad with glasses and a beard, the boy in the dinosaur shirt, and the girl in overalls.
  - They come from `tools/make_portraits.py`, which is your existing portrait generator moved into the project and extended.
  - Amelia still has no portrait; she has no lines.
- **The Stranger at the party:**
  - He stands near the doorway and the snack table, where Kenneth sees him on the way in.
  - Talk to him and he's warm: the deacon at Kennedy Community Church. He remembers Adaline finding the golden egg at the church's Easter egg hunt.
  - He never learns Kenneth's name at the party; that matters later.

### The ACROSS chase

- The first ACROSS finishes its first victim, knocks down a father, then **hunts Kenneth through the doorway, down the hallway and out the front doors**.
- **A second ACROSS** comes through the other west window a few seconds into the panic, takes down a mother and child, and joins the chase.
- **On the way:** they knock down stragglers they run into.
- **If one catches Kenneth:** he's shoved toward the exit with a red flash and loses a moment. There's still no fail state.
- **Speed:** they're slightly slower than Kenneth's run and faster than his walk.
- **At the doors:** they burst out after him and fall on the families still coming out.

### The ending

1. **The lot:**
   - fires, a car alarm, distant sirens
   - a man trying to start a car that won't start, until he gives up and runs
   - the chasers coming out of the doors
   - more ACROSS closing in from the street
2. **Reunion and boarding.** Unchanged.
3. **The drive.** Built as real 3D streets laid out from `city_drive.png`:
   - Main Street runs east to a T-junction
   - turning south, the church is on the left, with its lit cross and stained glass
   - then a burning store, a cross street with a bus on fire, and the utility pole on the last corner
4. **Inside the car.** A separate interior set: dashboard, seats, rain on the windshield, the wiper, streetlights sweeping through. The camera cuts to whoever is speaking.
   - **`car_1`:** "What were those?" Adaline asks to call Mommy; there's no signal; "We'll drive straight to her."
   - **`car_church`:** passing the church. "That's my church... Twenty-two years I've kept the lights on in that building. And tonight there's nobody home." Then Adaline: "Daddy... he stopped crying."
   - **The windshield:** at the store, an ACROSS throws itself onto the hood and cracks the glass.
   - **`car_reveal`, in the rear-view mirror:**
     - Kenneth notices smoke at the Stranger's leg.
     - "You can slow down now, Kenneth." / "I never told you my name." / "You didn't have to." / "I know all of their names."
     - His neck stretches and his arms lengthen. On a cut, his skin drains grey and the grin appears.
     - His portrait steps through your morph frames, `stranger_m1` to `m5`.
5. **The lunge and the crash.** He comes over the seat, Adaline screams, the BMW swerves into the pole, and it cuts to black.
6. **The last shot:**
   - Rain, and the BMW burning against the pole.
   - Kenneth lies unconscious on the sidewalk, lit by the fire.
   - Both rear doors are open and the back seat is empty. Adaline and the Stranger are nowhere in the shot.
   - Amelia's present, which Adaline left in the car, lies wrapped in the road.
   - The camera pushes in slowly.
7. **End card:** END OF THE PROLOGUE, then CHAPTER ONE: NORAH.

### Decisions to check

- **Kenneth on the concrete:** I read "lit on fire" as lit by the fire, not burning.
- **Adaline left the present in the car:** a new line in the hallway exchange. It explains why the present is in the wreck.
- **The deacon's lines** (the Easter egg hunt, the golden egg, "Twenty-two years") are invented details for you to keep or cut.
- **"I know all of their names"** is deliberately ambiguous: the town, the faithful, anyone.
- **What his arc gives away:** the Stranger's tears stop and he goes quiet in the car. Together with his church's "nobody home", this hints at what happened to the faithful without explaining who or what he is.
- **His transformation** uses a texture swap plus bone stretching on his existing model, not a separate model.

### Opening and polish pass (2026-10-26)

- **Following cameras:** the lot camera and the party room cameras slide along a rail and turn to keep Kenneth in frame (`scripts/cameras/follow_camera.gd`). They're weighted toward something important: the entrance, the doorway, the banner.
- **Kenneth stands out:** a soft light travels with him, and his jacket is a shade lighter.
- **Models:** heads, necks, torsos and arms are slimmer. The sides of each head now get the hair texture the right way round, so no more patches of bare skin at the back of the head.
- **Portraits:**
  - Kenneth's collar (and the matching dads' collars) now joins the jacket.
  - The portrait generator is deterministic now, so re-running it gives the same hair every time.
- **Kennedy from the sky** (`scripts/environments/kennedy_city.gd`, built procedurally):
  - **Town:** a grid of neighborhoods, a downtown of taller lit buildings, and a winding river with bridges.
  - **Landmarks and roads:** a grain elevator by the railroad, a water tower, a highway with lights, and a radio mast blinking out in the fields.
  - **Surroundings:** miles of patchwork farmland with farmsteads and yard lights.
  - **The opening:** a 26-second flight from high above, tipping down and sinking to the BMW, then inside the car with Kenneth and Adaline for the arrival conversation.
- **Cars:** bumpers, grilles (twin grille on the BMW), plates, mirrors, wheel arches, hubcaps, door seams and handles, plus sedan, SUV, hatchback, pickup and wagon bodies.
  - The interior adds a console, gear stick, glowing radio and gauges, vents, visors, seatbelts, door panels, a dome light and an air freshener.
  - The interior set now sits underground so nothing of the town shows through the windows.
- **Party:**
  - After the punch, Kenneth has a minute to mingle and explore (`PARTY_FREE_TIME` in `prologue_director.gd`; it was 30 seconds); Marcus is now a normal conversation.
  - Then the window goes, wherever Kenneth is and whatever anyone is saying. The crash is two stacked glass smashes plus impacts, the party audio cuts instantly, and the shake is harder.
- **The Stranger:**
  - The deacon detail is only heard if you talk to him at the party.
  - His burn is on the back of his right shoulder, smoking the whole drive.
  - In the car Adaline asks about it ("Is that a burn? ... It looks like a cross."); he answers only with silence.
- **HUD:** an objective bar in the top right that slides in when the goal changes, and a heavier frame on the dialogue box.

## Pass 4: Models (3D clothes, heads, hair, the feeding chase)

_Merged from `docs/MODEL_PASS_NOTES.md`._


This pass follows your notes after the opening and polish pass. Where it differs from earlier notes, this file wins.

`docs/model_lineup.png` shows every character from the front, the side and the back.

### How the models are built now

Everything still comes from `tools/build_characters.py`, so rerun it after any change. The models are still rigid-skinned: each piece follows one bone, the way late-90s survival horror characters were built.

- **Rounded surfaces.** Bodies, heads and hair are built from stacks of rounded cross-sections instead of boxes, with smooth shading. Each model is about 1,500 to 2,000 triangles, up from about 600.
- **Texture atlases.** These grow to 256×256 when a character needs more swatches. Pixel density is unchanged.
- **Shape is set per character.** The `face`, `nose` and `hairdo` settings in `CAST` control it (widths at chin, jaw, cheek, brow and crown, squareness, double chin), so you can tweak each one.

### Heads

Every head is now a 3D skull with a real jaw and chin, a nose, and ears where the hair doesn't cover them.

| Character | Head |
|---|---|
| Kenneth | long and narrow, strong chin, longer nose |
| The Stranger | round and wide, full cheeks, double chin, broad nose |
| Marcus | broad and square-jawed |
| Rachel, Denise, the mom in green | oval, narrow chins |
| The dad with glasses | rounder jaw under a full 3D beard and moustache |
| The kids | rounder heads, small chins and noses |
| The ACROSS | stretched skull with sunken cheeks, a jutting chin and a shrunken nose |

### Hair

Hair is now a 3D shell over the skull, with a hairline that sits higher at the forehead and lower at the nape.

| Character | Hair |
|---|---|
| Kenneth | short, swept up at the front |
| The Stranger | bald on top, with a horseshoe fringe around the sides and back |
| Rachel | ponytail tied at the back-left and falling past her shoulder, as in her portrait |
| Marcus | close buzz |
| Denise | bob with full bangs |
| The mom in green | long hair down her back |
| Adaline | long hair and bangs |
| Amelia | curly volume with curl clusters, party hat on top |
| The boy | short, with a cowlick |
| The girl | pigtails with red ties, and bangs |
| The ACROSS | a few dead tufts |

### Clothes

The clothes are built as separate shapes on top of the body, so they read as garments rather than paint.

| Character | Clothes |
|---|---|
| Kenneth | puffer jacket with quilted baffles in the body and sleeves, a tall stand collar, a zip line, elastic cuffs and hem |
| The Stranger | striped sweater with a ribbed crew collar, cuffs and hem, hanging untucked over his belly; the burned cross is still on the back of his right shoulder |
| Rachel | open cardigan with raised front edges over a white V-neck top, ribbed hem |
| Marcus | flannel shirt with collar points, two chest pockets and an untucked hem |
| Denise | top tucked into a skirt with a waistband |
| The dad in grey | hoodie with the hood bunched behind his neck, drawstrings, a kangaroo pocket, ribbed cuffs and hem |
| The dad with glasses | polo with collar points and short sleeves, tucked in, with a belt and buckle |
| Adaline, Amelia | dresses with puffed sleeves, white collars, a waist sash and a pleated skirt with a hem band |
| The girl | short-sleeved shirt under overalls with a bib, straps over the shoulders and brass buttons |
| The boy | T-shirt with a crew collar and short sleeves, shorts with open legs |

**Throughout the cast:**
- **Shoulders:** they round over the tops of the arms.
- **Sleeves:** they open around the wrist or arm.
- **Trousers:** they break over the shoe.
- **Shoes:** each has its own sole: white for sneakers, dark for boots and dress shoes.
- **Hands:** each has a palm, a finger block and a thumb. The ACROSS has long claws.
- **The ACROSS's trousers:** they end in torn, ragged legs.

### The breach: feeding, the hallway chase, flicker

- **Feeding:** after the panic starts, the first ACROSS knocks down a father and starts feeding on the bodies near the window.
- **The hallway chase:** about a second after Kenneth reaches the hallway, it leaves the body, shrieks, comes through the doorway and chases him down the hall and out the front doors.
  - The second ACROSS takes down a mother and child and keeps feeding.
  - If Kenneth goes back near either one while it feeds, it lashes out and shoves him away.
- **Flicker:** the party room and hallway lights flicker slightly from the moment the window breaks, through the cutscene and the whole chase. Now and then there's a short dip, sometimes one bulb, sometimes the whole room. It stops once Kenneth is outside.

### The crash after the first attack

I couldn't make it happen in testing, and the full autoplay run gets through the breach, the chase and the ending without errors.

**What I hardened:**
- If Kenneth stood still, repeated hits could shove him all the way out of the building. Each hit now has a cooldown, and the shove is aimed at the exit.
- Every attack now checks that the creature and Kenneth still exist before acting.

**If it happens again,** please send me the red text from Godot's Debugger panel (the Errors tab), or the newest file in the logs folder. To find that folder, use Project > Open User Data Folder, then open `logs`.

### Also in this pass

- **A minute at the party.** After the punch, Kenneth now has 60 seconds instead of 30 to talk to the parents and look around before the window breaks. To change it, set `PARTY_FREE_TIME` in `scripts/cutscenes/prologue_director.gd`.
- **The Stranger is back in the car.** The last pass hid him during the arrival drive, since he isn't in the car yet, but nothing showed him again for the drive. His rear-view mirror shots were showing an empty seat. He's visible again.
- **Wider mirror shot.** It's slightly wider and higher, so his stretching neck stays in frame during the reveal.
- **New test scenes:**
  - `tests/carcam.tscn` renders the in-car cameras with the three seated models. You can pass poses, for example `-- kenneth=sit_look_back stranger=morph_hold`.
  - `tests/lineup.tscn` takes `cam=` and `ids=` for close-ups.

## Playing the prologue and Chapter One (from the old README)

The playable prologue, from the rainy opening shot to the wreck on the last corner of Kennedy:
- the Kennedy, WA community center as true 3D: foyer, hallway, party room, parking lot, town backdrop
- low-poly, rigid-skinned PS1-style characters with 3D heads, hair and clothing: Kenneth, Adaline, the Stranger, Rachel, Marcus, Denise, background parents, kids and the ACROSS
- a dialogue box with your premade 12-frame portraits, mouth flaps included
- every story beat scripted, including the full ACROSS breach state machine from the debrief
- placeholder synthesized sound

### Running it

1. Install **Godot 4.4** (standard build, not .NET).
2. Choose **Import**, select `project.godot`, then **Run** (F5). The main scene is `scenes/prologue/prologue.tscn`.

The first open takes a little while as models, textures and sounds import. If the first run shows errors about textures, close Godot and open it again; a second import always cleans these up.

| Key | Action |
|---|---|
| W / S or ↑ / ↓ | Forward / back |
| A / D or ← / → | Turn (tank) or move (camera-relative) |
| Shift | Run |
| Q, or back + Shift | Quick turn (180°) |
| **E / Space** | Talk / use / advance dialogue |
| F1 | Switch between tank controls (default) and camera-relative |
| F3 | Debug readout: live camera, control scheme, position |
| F5 (in game) | Restart the prologue |

Gamepad: left stick or D-pad to move, B to run, X to quick turn, A to interact.

**Skip ahead while testing:** under Project → Project Settings → Run, set Main Run Args to `-- start=party`, `-- start=breach` or `-- start=lot`.

### Chapter One (separate scene)

Open `scenes/chapter1/chapter1.tscn` and press **F6** (Run Current Scene). It runs the whole chapter, from the drive home to the turn onto the chapel road and the CHAPTER TWO: THE OLD CHAPEL card.
- C or right mouse aims and F or left mouse fires (in the bathroom).
- Tab opens the items screen, which has ITEMS, KEYS (keys and the codes she has found) and FILES (every note and photo, to reread).
- Skip ahead with `-- start=sprint|inside|barricade|window|bathroom|after|louis|road`.

The beat list, controls and known placeholders are in `docs/CHAPTER1_PLAYTEST.md`.

