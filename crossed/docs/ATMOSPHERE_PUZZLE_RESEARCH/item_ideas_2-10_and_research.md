# Crossed: item ideas 2-10, in more detail (rough, Dec 2026)

These are rough ideas for the team to reshape. Item 1 (pills and a rare first aid kit) is already covered by the game's pills and health readout, so it is not expanded here. Every number below is a *starting point to tune*, not a decision. Names, chapters and counts are left open. The research behind each idea is in the appendix at the end of this file.

Facts about what Crossed does today come from `docs/project/chapter1-playtest-notes.md`, `docs/project/stealth-design.md` and `docs/project/combat-design.md`. I did not audit the Godot scripts. Setting rule: late 1990s, no cell phones.

Stealth noise radii used below (from `stealth-design.md`): gunshot 25 m, running 7 m, walking 2.5 m, crouch-walking 0.8 m, reload 2.5 m, opening a door 4 m, slamming a door 12 m, pushing furniture 6 m, breaking glass 15 m. Noise through walls carries half as far.

---

## 2. Mixable remedies

**Idea.** Household items combine into a heal stronger than either alone. A wrong pair is wasted, so the player has to plan, not just press a button.

**How it could play.**
- Combining happens on the items screen (the game already pauses there), so it is safe thinking time, not a real-time scramble.
- Two or three base items, for example a bandage, antiseptic and painkillers, with one clear "good" pairing. Resident Evil's herbs use exactly this shape: green heals, green plus red heals fully, three greens heal fully but waste three items.
- Keep the recipe discoverable. A note in the world or the item description should hint at the pairing so the player is not guessing.

**Hooks in Crossed.** Pills and the FINE / CAUTION / DANGER readout already exist. Louis's pills in his fridge already act as a found heal.

**Risks.** Too many recipes turns it into a menu game. Resident Evil changed or removed its mixing rules several times (blue herbs dropped from RE4, tablets in RE6), which shows the rule is easy to change without breaking the genre, so start small.

**Open questions.** Does mixing need a safe place, or work anywhere? Should the combined item be visible in the inventory as its own icon? How many base items are too many for a short game?

## 3. Boards and nails

**Idea.** A limited supply of boards that permanently block a window or door, at a cost in noise and time. There are more openings than boards, so the player chooses which route to protect.

**How it could play.**
- Reuse the PUSH! meter style used for the wardrobe and bookshelf, but as a hammering meter: the longer it takes, the more noise it makes.
- Hammering is loud. A starting point is the furniture-push radius (6 m) or louder, shown to the player before they commit.
- A boarded opening stays blocked. An unboarded one is a route for enemies, who may be waiting inside if the player returns. Resident Evil 2 (2019) works this way.
- Enemies that bash a board can wear it down over time (an option, not a requirement).

**Hooks in Crossed.** Chapter One already has Norah pushing a bookshelf across a door and a wardrobe across a window, and the noise of the wardrobe is what brings Louis. Furniture already has weight and enemies push it.

**Risks.** The noise cost must be visible before the player commits, or it feels like a trap. One source says guides advise boarding only windows near zombies and in tight corridors, which means players will optimize; make sure the choice is still real.

**Open questions.** Can enemies break boards, and how fast? Do boards work on Louis, who smashes through shut doors? (The notes say he forces through doors, so boards may need to slow him, not stop him.)

## 4. Kerosene or lamp oil

**Idea.** A scarce fuel that burns a downed enemy so it cannot get back up, or burns out a hallway for good.

**How it could play.**
- Resident Evil's remake made downed zombies that were not burned or beheaded return as faster, tougher Crimson Heads. Kerosene was limited, so the player chose which corpses to burn, which sometimes closed off routes.
- For Crossed, the tiers already differ (Fresh, Patient and so on). A downed enemy could rise again stronger if left, and fuel is the answer, but only for some tiers (a design choice).
- Fire as light: a burning corpse or hall also lights the area, which affects the stealth visibility value.

**Hooks in Crossed.** A 1990s rural house would plausibly keep kerosene or lamp oil. Signalis uses a similar idea with incendiaries that permanently clear frequently used halls.

**Risks.** Fire needs clear rules about spread, light and sound. Fire in a wooden house can be a very strong tool or a way to lock the player out of areas.

**Open questions.** Should returning enemies be a general rule or only for chosen tiers? Does fire hurt Norah? Does it attract enemies?

## 5. Portable radio

**Idea.** A handheld radio whose static rises when enemies are close, and which can also give Norah away.

**How it could play.**
- Silent Hill's radio warns of enemies beyond the flashlight's reach. In Signalis a radio tuner also decodes signals into clues.
- Crossed could use the same device for two jobs: threat warning and puzzle clues (the dial and frequency puzzle type in the research).
- The risk side: turning it up makes noise. A starting point is a small radius (about walking noise, 2.5 m) that grows with volume, so the player trades warning against exposure.

**Hooks in Crossed.** The emergency broadcast, the landline static and the TV are already part of Chapter One, and `radio_omen`, `tv_static_loop`, `phone_static` and `eas_tones` exist as placeholder audio.

**Risks.** Recent Silent Hill entries have moved away from the radio (Silent Hill f makes it less useful, Townfall replaces it with a handheld CRT TV), which suggests a warning device needs a fresh twist to stay interesting.

**Open questions.** Does it need batteries? Does it only warn about some tiers? Can it be used to lure?

## 6. Flashlight as a risk (plus batteries)

**Idea.** Light shows clues and the way, but also makes Norah easier to see, and batteries run out.

**How it could play.**
- Silent Hill's flashlight can be turned off to slip past enemies; Alien: Isolation's lit flare raises detection as if the player stood in a lit room; Outlast's night vision drains a battery; Amnesia ties darkness to sanity.
- Crossed already calculates visibility from how lit Norah's spot is (ambient 0.1 plus nearby lights). The flashlight can add to that value.
- Keep a clear "light on / light off" decision: off is safer but hides clues.

**Hooks in Crossed.** Chapter One already requires the flashlight and batteries, and the stealth light value exists.

**Risks.** Amnesia's sanity system adds a lot of design; for Crossed a simple battery drain plus visibility is enough.

**Open questions.** Does battery drain only when on? Is there a weak backup light? How many batteries per chapter?

## 7. Household noisemaker

**Idea.** A thrown bottle, wind-up toy or alarm clock that pulls an enemy toward a sound, letting the player slip past.

**How it could play.**
- Alien: Isolation uses noisemakers and flares to lure the alien while the player moves unseen. A developer frames the loop as exploring, finding things to build, then deciding whether to use them or hold them until the threat arrives.
- Crossed can attach this to the noise table: the item makes a noise at its landing point, and enemies respond with the existing suspicious behavior (turn toward the sound, walk over, look around, give up after about 3.5-10 s).
- Different objects could make different sounds (glass is already a 15 m noise).

**Hooks in Crossed.** The stealth AI already has a suspicious state that reacts to sound.

**Risks.** If enemies always take the bait, the item becomes a free pass. Louis hunts by sound and sight, so decide whether he ignores distractions or checks them first.

**Open questions.** Can the player craft one, or only find them? Do some enemy tiers ignore noise?

## 8. One-use hazards

**Idea.** A propane tank, fuse box or generator that damages everything near it once, to buy space or time.

**How it could play.**
- Resident Evil 3's red barrels explode once and mostly wipe out nearby enemies; guides recommend using them to buy space or time. Dead Space uses environmental tools to slow a door or throw objects.
- In Crossed it should be placed deliberately in a room, readable at a fixed camera angle, and noisy (a gunshot is already 25 m).
- A hazard that also harms Norah if she is too close keeps it from being free.

**Hooks in Crossed.** Doors, furniture and the safe are already interactive; the Combat Playground can test hazard placement.

**Risks.** Players can learn to shoot every barrel; keep hazards rare and tied to a specific set piece.

**Open questions.** Should hazards work on Louis (he is much tougher than an ACROSS)? Can enemies set them off?

## 9. Notes catalog and optional hints

**Idea.** Every note Norah reads is kept in one place, with an optional hint for stuck puzzles.

**How it could play.**
- Crow Country keeps a catalog of collected notes at each save point and has a generous hint system; its reviewer still found a few puzzles near-obtuse and wanted map icons.
- Crossed already has notes (the narrative sheet includes diaries and a code on a note), so a catalog is mostly interface work.
- Make hints optional and escalating (a nudge first, then more), and tell the player the hint exists.

**Hooks in Crossed.** The items screen already exists; `docs/ATMOSPHERE_PUZZLE_RESEARCH/PS1_horror_research_and_puzzle_proposals.md` sets a fairness rule that clues must be findable in the same area.

**Risks.** Hints can remove tension if they are too easy to reach.

**Open questions.** Should hints be in the game at all, or only in an accessibility menu?

## 10. Calm spot to save (optional)

**Idea.** A place where saving is allowed, which something can interrupt.

**How it could play.**
- Resident Evil's typewriter and ink ribbon made saving a scarce choice; Signalis saves only in safe rooms with a storage chest. Later Resident Evil games dropped or softened the ribbon.
- A softer option for Crossed is to limit where saving is possible and to make the calm musically distinct, then break it once. Signalis's save-room melody is violently interrupted when the save system fires.
- Saving as a consumable is left out because it frustrates some players and later games removed it.

**Hooks in Crossed.** Crossed currently restarts at the last checkpoint. The audio plan's phase C already proposes "calm that breaks".

**Risks.** Interrupting a save too often becomes a gimmick.

**Open questions.** Are there save places at all, and who or what interrupts them?

---

# Appendix: research gathered

The rest of this file is the full research doc on how survival horror items shape gameplay, exported from the working doc. Everything in it is from search summaries, not full pages.

## Summary

In the survival horror games researched, items change how the player decides, not just what they can do: a scarce heal, board, fuel or save forces a choice between spending now and holding for later. Crossed already has pills, pushable barricades, batteries and a noise system, so the best additions would add scarcity and cost to what exists.

- **Seventeen item rows across a dozen games and series** are tabulated by type: heal, barricade, burn, save, carry, sense, light, distract, weapon, environment and lock.
- **Strongest evidence:** the Resident Evil herb system, ink ribbons, and Silent Hill's radio and flashlight; the weakest is barricade design and environmental hazards as theory.
- **Crossed proposals** are mapped to what its docs already describe, as suggestions for you to choose from.
- **Evidence level:** search summaries and guides only, no full pages read.

## Item types and what they do

Every point comes from a search-result summary, not a full page, and many sources are guides and fan wikis, so "design intent" readings are commentary unless a designer is quoted.

| Type | Game | The item | What it changes in play | Source |
| --- | --- | --- | --- | --- |
| Heal | Resident Evil series | Green, red and blue herbs | Green heals; green plus red heals fully; blue cures poison. Up to three can be combined. Mixing three greens wastes them, so players hold greens until a red turns up | [Push Square](https://www.pushsquare.com/guides/resident-evil-2-all-herb-combinations-and-their-effects), [Resident Evil wiki](https://residentevil.fandom.com/wiki/Herbs) |
| Heal | Silent Hill 2 | Health drink, first aid kit | Drink heals minor or medium injuries; the scarcer first aid kit heals everything. No HUD health bar, so low health is shown by controller heartbeat | [Silent Hill Heaven](https://silenthillheaven.com/sh2/sh2_items/), [Silent Hill Memories](https://silenthillmemories.net/sh1/playing_the_game_en.htm) |
| Barricade | Resident Evil 2 (2019) | Wooden boards | Placed on windows to stop zombies entering; the supply is limited and there are more windows than boards, so the player chooses which to protect | [Gamepressure](https://www.gamepressure.com/resident-evil-2/how-to-barricade-windows-and-what-for/zfbc6d), [Resident Evil wiki](https://residentevil.fandom.com/wiki/Wooden_Boards) |
| Burn | Resident Evil (2002 remake) | Kerosene | Downed zombies not burned or beheaded come back as faster, tougher Crimson Heads; kerosene is limited, so the player picks which corpses to burn, which can close off routes | [Game Informer](https://gameinformer.com/b/features/archive/2015/02/24/quot-it-39-s-a-monster-quot-the-evolution-of-resident-evil-39-s-zombies.aspx) |
| Burn | Signalis | Incendiaries | Burn corpses and permanently clear frequently used halls; supply is limited | [PC Gamer](https://www.pcgamer.com/signalis-review/) |
| Save | Resident Evil (1996) | Ink ribbon plus typewriter | Saving costs a scarce pickup, so players weigh safety against running out; later games dropped or softened it | [AV Club](https://www.avclub.com/in-the-original-resident-evil-nothing-was-scarier-than-1846498175), [Dread Central](https://www.dreadcentral.com/editorials/481588/dying-to-save-how-resident-evils-ink-ribbons-encourage-risk-taking-2/), [Giant Bomb](https://giantbomb.com/wiki/Concepts/Item_Based_Game_Save) |
| Carry | Resident Evil 4 | Attache case | Grid inventory that rewards rotating and packing items; cases can raise drop rates for certain items | [Gfinity](https://www.gfinityesports.com/guides/resident-evil-4-remake-inventory-system), [Destructoid](https://www.destructoid.com/how-to-customize-your-attache-case-in-resident-evil-4-remake/) |
| Carry | Signalis | Six-slot inventory | Six items, five with the flashlight; some puzzles need free slots; a storage chest in safe rooms forces trips back | [PC Gamer](https://www.pcgamer.com/signalis-review/) |
| Sense | Silent Hill | Radio | Static rises when enemies are near, warning beyond the flashlight's reach | [Silent Hill Memories](https://silenthillmemories.net/sh1/playing_the_game_en.htm), [Game Rant](https://gamerant.com/silent-hill-scary-analog-digital-technology-evolution/) |
| Light | Silent Hill | Flashlight | Lights the way, but turning it off briefly helps slip past enemies | [Silent Hill Memories](https://silenthillmemories.net/sh1/playing_the_game_en.htm) |
| Light | Amnesia: The Dark Descent | Oil lantern, tinderbox | Lantern burns oil; tinderboxes light candles and torches; darkness drains sanity but hiding in it avoids monsters | [Game Developer](https://www.gamedeveloper.com/design/game-design-deep-dive-i-amnesia-i-s-sanity-meter-), [Amnesia wiki](<https://amnesia.fandom.com/wiki/Lantern_(The_Dark_Descent)>) |
| Light | Outlast | Camcorder batteries | Night vision drains; a drained battery sharply cuts its range; starting batteries depend on difficulty | [Outlast wiki](https://outlast.fandom.com/wiki/Batteries) |
| Distract | Alien: Isolation | Noisemaker, flare, flashbang, molotov | Noisemakers and flares lure the alien; a lit flare also raises the player's detection; sources disagree on flashbangs against the alien | [Gamepressure](https://gamepressure.com/alien/crafting/z96a11), [Game Revolution](https://www.gamerevolution.com/guides/65748-alien-isolation-crafting-guide) |
| Weapon | Fatal Frame | Camera Obscura and film | Film types act as ammo with different power; stronger film is scarcer; a last-moment shot does extra damage | [Windows Central](https://www.windowscentral.com/fatal-frame-maiden-black-water-pc-review), [Giant Bomb](https://giantbomb.com/wiki/Objects/Camera_Obscura) |
| Environment | Resident Evil 3 (2020) | Explosive barrels, generators | One-use hazards used to buy space or time | [GamesRadar](https://www.gamesradar.com/uk/resident-evil-3-tips/) |
| Environment | Dead Space | Stasis, kinesis, explosive sacks | Stasis slows a target or a door for a limited charge; kinesis moves objects; explosive sacks can be thrown | [Wikipedia](<https://en.wikipedia.com/wiki/Dead_Space_(2008_video_game)>), [TV Tropes](https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/DeadSpace) |
| Lock | Resident Evil 3 (2020) | Safes and lockers | Combinations are found in clues elsewhere; a wrong entry resets the dial | [Vandal](https://vandal.elespanol.com/en/resident-evil-3-remake/safes-in-resident-evil-3-remake-all-codes-and-contents.html) |

## How each type changes play

Facts are from the sources in the table. Where a point is my reading of them, it is marked *inference*.

### Healing: a choice, not a button

- **Resident Evil's herbs make the player plan.** Because green plus red heals fully but three greens heal fully at triple cost, the best play is to hold greens until a red turns up. The inventory decision is the tension. *Inference:* the sources describe the mechanic, not the designers' intent.
- **Variation across the series.** Blue herbs were dropped from Resident Evil 4 onward and replaced by yellow herbs, only usable when combined; blue was also removed from the 2020 Resident Evil 3 remake with the poison status; Resident Evil 6 swapped herbs for tablets; Revelations 2 made mixing triple a green herb. Healing rules are easy to change without breaking the genre ([Game Rant](https://gamerant.com/resident-evil-colored-herbs-green-red-blue-lore-purpose/), [Resident Evil wiki](https://residentevil.fandom.com/wiki/Herbs)).
- **Silent Hill hides the number.** There is no health bar; health is checked in a menu and signalled by controller heartbeat. Healing items come in a common and a rare tier. *Inference:* hiding the number keeps the player uncertain, which suits a psychological tone.

### Barricades: spending a scarce item to change the map

- **Resident Evil 2 (2019)** gives a limited number of boards for more windows than boards, so each board is a decision about which route to protect. Guides advise boarding only windows in important places and near zombies, and tight west-side ground-floor corridors where zombies are hard to dodge. Unboarded windows let zombies in, and they wait if the player returns. No source I found says how Mr. X reacts to boards (a gap).
- **Alone in the Dark (1992)** is described as letting the player barricade, push objects, and open and close doors, but no source I found ties furniture pushing specifically to blocking enemies (a gap).
- *Inference:* a barricade works as a map edit with a price. It makes safe areas, and the cost is the item and the noise or time it takes.

### Saving as an item

- **Resident Evil's ink ribbons** were found only, never dropped, so there was a fixed supply. Commentators say this turned a reprieve into a dilemma, and Shinji Mikami is reported to have valued balancing tension against relief. Easy modes gave unlimited ink; Resident Evil 4 dropped ribbons; the Resident Evil 3 remake removed them; Resident Evil Requiem's "classic" difficulty reportedly brings them back ([GamesRadar](https://www.gamesradar.com/games/resident-evil/resident-evil-requiems-classic-difficulty-forces-grace-to-scrounge-for-ink-ribbons-to-save-and-the-ps1-sicko-in-me-couldnt-be-happier), [Mixed News](https://mixed-news.com/en/resident-evil-shinji-mikami-original-ammo-formula-ink-ribbons/)).
- **The cost of the system:** some players find it frustrating, and one source says the team could not remove the risk of a player running short.
- **Signalis** saves only in safe rooms with a storage chest, so saving also becomes a trip.

### Light, sound and sensing tools

- **Light is a resource and a risk.** Amnesia ties darkness to sanity, so the player must choose between safe darkness for hiding and sanity-restoring light; its designer called darkness an intended enemy. Outlast makes night vision a battery question. Alien: Isolation's lit flare raises detection as if the player stood in a lit room.
- **Silent Hill's radio** is both warning and signal: static warns of enemies beyond the flashlight, and the same noise can reveal the player. Recent entries moved away from it (Silent Hill f makes it less useful; Townfall replaces it with a handheld CRT TV) ([80.lv](https://80.lv/articles/silent-hill-townfall-uses-a-pocket-sized-crtv-to-replace-the-radio-as-a-core-game-mechanic)).
- **Alien: Isolation's distraction items** are framed by a developer as a loop of exploring, finding things to build, then deciding whether to use them or hold them until the alien arrives.

### Environmental features

- **One-use hazards** (Resident Evil 3's red barrels and generators) buy space or time and mostly wipe out nearby enemies.
- **Powers on the environment** (Dead Space): stasis slows a fast door so the player can pass, and kinesis opens wheel doors and throws debris.
- **Puzzle locks** (Resident Evil 3's safes) store rewards behind clues found elsewhere, and a wrong combination resets the dial.
- No source I found covered choke-point design or explosive barrels as a design theory (a gap).

## Fit with Crossed

These are proposals for you to choose from, not decisions. The "Crossed today" column comes from the project docs (`chapter1-playtest-notes.md`, `stealth-design.md`, `combat-design.md`); I did not audit the Godot scripts.

| Type | Crossed today | What the research suggests | Why it might fit |
| --- | --- | --- | --- |
| Heal | Pills used from the items screen (Tab, select, E), with the game paused; Louis's pills in his fridge heal; health shows as FINE, CAUTION or DANGER; a death restarts at the last checkpoint | Keep one common and one rare heal tier, as Silent Hill does, and consider a combine rule so healing is a planning choice, as in Resident Evil's herbs | The items screen and the three-state readout already hide exact numbers, like Silent Hill |
| Barricade | Norah pushes a bookshelf across a door and a wardrobe across a window with a PUSH! meter; furniture pushes are a 6 m noise; heavy bodies push furniture by weight | Make barricades a limited, chosen map edit, as with Resident Evil 2's boards: more openings than blockers, with a noise or time cost shown first | The physics and the noise table exist; the new part is scarcity and a lasting effect on the room |
| Burn | Not found in the docs | A one-use fuel item that stops a downed enemy returning, after Resident Evil's kerosene and Crimson Heads, or clears a hall, as Signalis's incendiaries do | Tiered enemies (Fresh, Patient) could return stronger if left, but this is a design decision for you |
| Save | Checkpoints; no item-based saving found | A save item is a hard dial: it adds dread but frustrates, and several later games removed it. A softer version is limiting where saving is possible | Matches the audio plan's "calm that breaks" idea |
| Carry | Items screen; the Chapter One ammo budget is 5 loaded plus 7 spare, with 4 more in Louis's safe | A small slot limit forces choices, as in Signalis, but its fiddliness was the main complaint | Scarcity is already part of the ammo design |
| Sense | Stealth noise radii and a SEEN readout; no warning-item found | A radio or a similar device whose static warns of nearby enemies, usable in both directions, as Silent Hill's does | The late-1990s setting has radios, TVs and landlines already in the audio plan |
| Light | Flashlight and batteries; the headlight is fixed with duct tape; visibility depends on how lit Norah's spot is | Make light a risk as well as a tool, as Amnesia and Alien: Isolation's flare do | Batteries and the stealth light value already exist |
| Distract | Throwing or making noise: glass breaking is a 15 m noise | A craftable noisemaker or a thrown item that pulls an enemy toward a sound, as in Alien: Isolation | The noise radius system is the foundation |
| Environment | Doors (a slam is a 12 m noise), vaulting, furniture, safes with codes | One-use hazards such as red barrels or a generator, and doors or locks that need an item or code | Chapter One already uses safe codes and a numbers lock |

**Where this overlaps your other research:** the puzzle types in the earlier doc (cipher locks, light and shadow, sound and silence, barricade and route-building) use the same systems, so item design and puzzle design should be planned together.

**Cultural and tonal note:** the setting is a Christian apocalypse, so items with religious meaning (a rosary, a crucifix, a Bible) should not become magic weapons, since the project already says the cross is a mark, not a weakness.

## Ten items for Crossed (rough picks)

These are rough ideas for you to reshape. Each uses the late-1990s setting (no phones, household objects), builds on something Crossed already has, and names the game it borrows from. Numbers, names and chapters are left open.

| # | Item idea | What it does | Borrowed from | Crossed hook |
| --- | --- | --- | --- | --- |
| 1 | **Pills and a rare first aid kit** | Pills heal a little; a scarce first aid kit heals fully | Silent Hill 2's drink and kit tiers | Pills and the FINE / CAUTION / DANGER readout already exist |
| 2 | **Mixable remedies** | Two household items combine into a stronger heal; using the wrong pair wastes both | Resident Evil's herbs | Items screen is the place to combine; keeps the heal a planning choice |
| 3 | **Boards and nails** | Blocks a window or door for good, at a noise and time cost; fewer boards than openings | Resident Evil 2's boards | Builds on the bookshelf and wardrobe pushes and the 6 m furniture noise |
| 4 | **Kerosene or lamp oil** | Burns a downed enemy so it cannot get back up, or clears a hall | Resident Evil's kerosene, Signalis's incendiaries | A rural 1990s house would have it; fits tiered enemies that can return |
| 5 | **Portable radio** | Static rises when enemies are near; the same noise can give Norah away | Silent Hill's radio | Radios and TVs are already in the audio plan |
| 6 | **Flashlight and batteries as a risk** | Light shows clues but raises visibility; batteries run out | Amnesia, Outlast, Alien: Isolation's flare | Flashlight, batteries and the stealth light value exist |
| 7 | **Household noisemaker** | A thrown bottle, clock or toy that pulls an enemy to a sound | Alien: Isolation's noisemaker | Glass breaking is already a 15 m noise |
| 8 | **One-use hazard** | A propane tank, fuse box or generator that damages everything near it once | Resident Evil 3's barrels and generators | Safe, doors and furniture are already interactive |
| 9 | **Notes catalog and optional hints** | Every note read is kept in one place, with an optional hint for stuck puzzles | Crow Country | Safe codes and notes already drive Chapter One; supports the puzzle fairness rule |
| 10 | **Calm spot to save (optional)** | A place where saving is allowed, which an enemy can interrupt | Resident Evil's typewriter and Signalis's safe rooms | Fits the audio plan's "calm that breaks"; saving as a consumable is left out because later games dropped it |

**Not picked, and why:** a slot-limited inventory (Signalis's fiddliness was the main complaint), Fatal Frame-style film ammo (changes the whole combat model), and religious items as weapons (the project says the cross is a mark, not a weakness).

**Questions this leaves open:** which of these are Chapter One versus later, how scarce each should be, and whether burning (4) should be the only way to stop returning enemies.

## Gaps and sources

**Gaps (not found):**

- How Mr. X interacts with boarded windows in Resident Evil 2.
- Whether Alone in the Dark (1992) used furniture to block enemies.
- The Evil Within's matches and traps, and Resident Evil's flash grenade design.
- Design theory for explosive barrels and choke points.
- Developer statements: most points are from guides, fan wikis and commentary, with few designer quotes.

**Sources (search summaries only; pages not read in full):**

- Resident Evil herbs: [Push Square](https://www.pushsquare.com/guides/resident-evil-2-all-herb-combinations-and-their-effects), [Resident Evil wiki](https://residentevil.fandom.com/wiki/Herbs), [Game Rant](https://gamerant.com/resident-evil-colored-herbs-green-red-blue-lore-purpose/)
- Boards and Crimson Heads: [Gamepressure](https://www.gamepressure.com/resident-evil-2/how-to-barricade-windows-and-what-for/zfbc6d), [Resident Evil wiki](https://residentevil.fandom.com/wiki/Wooden_Boards), [Game Informer](https://gameinformer.com/b/features/archive/2015/02/24/quot-it-39-s-a-monster-quot-the-evolution-of-resident-evil-39-s-zombies.aspx)
- Ink ribbons: [AV Club](https://www.avclub.com/in-the-original-resident-evil-nothing-was-scarier-than-1846498175), [Dread Central](https://www.dreadcentral.com/editorials/481588/dying-to-save-how-resident-evils-ink-ribbons-encourage-risk-taking-2/), [Giant Bomb](https://giantbomb.com/wiki/Concepts/Item_Based_Game_Save), [Mixed News](https://mixed-news.com/en/resident-evil-shinji-mikami-original-ammo-formula-ink-ribbons/), [GamesRadar](https://www.gamesradar.com/games/resident-evil/resident-evil-requiems-classic-difficulty-forces-grace-to-scrounge-for-ink-ribbons-to-save-and-the-ps1-sicko-in-me-couldnt-be-happier)
- Inventory: [Gfinity](https://www.gfinityesports.com/guides/resident-evil-4-remake-inventory-system), [Destructoid](https://www.destructoid.com/how-to-customize-your-attache-case-in-resident-evil-4-remake/), [PC Gamer on Signalis](https://www.pcgamer.com/signalis-review/)
- Silent Hill: [Silent Hill Memories](https://silenthillmemories.net/sh1/playing_the_game_en.htm), [Silent Hill Heaven](https://silenthillheaven.com/sh2/sh2_items/), [Game Rant](https://gamerant.com/silent-hill-scary-analog-digital-technology-evolution/), [80.lv](https://80.lv/articles/silent-hill-townfall-uses-a-pocket-sized-crtv-to-replace-the-radio-as-a-core-game-mechanic)
- Light and distraction: [Game Developer on Amnesia's sanity meter](https://www.gamedeveloper.com/design/game-design-deep-dive-i-amnesia-i-s-sanity-meter-), [Amnesia wiki](<https://amnesia.fandom.com/wiki/Lantern_(The_Dark_Descent)>), [Outlast wiki](https://outlast.fandom.com/wiki/Batteries), [Gamepressure on Alien: Isolation](https://gamepressure.com/alien/crafting/z96a11), [Game Revolution](https://www.gamerevolution.com/guides/65748-alien-isolation-crafting-guide)
- Weapons and environment: [Windows Central on Fatal Frame](https://www.windowscentral.com/fatal-frame-maiden-black-water-pc-review), [Giant Bomb](https://giantbomb.com/wiki/Objects/Camera_Obscura), [GamesRadar on Resident Evil 3](https://www.gamesradar.com/uk/resident-evil-3-tips/), [Vandal](https://vandal.elespanol.com/en/resident-evil-3-remake/safes-in-resident-evil-3-remake-all-codes-and-contents.html), [Wikipedia on Dead Space](<https://en.wikipedia.com/wiki/Dead_Space_(2008_video_game)>)
- Origins: [PC Gamer on Alone in the Dark](https://www.pcgamer.com/games/horror/the-original-alone-in-the-dark-did-more-than-invent-survival-horrorit-pioneered-new-ways-to-play-and-new-ways-to-fear)
- Crossed: `docs/project/chapter1-playtest-notes.md`, `docs/project/stealth-design.md`, `docs/project/combat-design.md`

