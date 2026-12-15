# Combat Design Research: Keeping Horror Scary When the Player Has Weapons

Research on what makes Resident Evil and other horror games scary even though the player can destroy threats with weapons. It covers how combat is laid out, how it scales, when weapon use is rewarded or punished, and how play moves between fighting, defending and fleeing.

## How to read this document

Each claim carries a verification tag:

- **[Confirmed]** A web search returned a source that supports the claim. The source is linked.
- **[Partly confirmed]** A source supports part of the claim. The note says what was not found.
- **[Unverified]** The claim comes from background knowledge. The searches did not confirm it. Treat it as a lead to check, not a fact.
- **[Corrected]** The first draft said something the searches contradicted or did not support. The note gives the corrected version.

Search results often returned summaries and snippets rather than full pages. Where I could not read a full article, I say so. "Interpretation" marks my own reading of the evidence, which is not documented design intent.

---

## 1. Why armed horror still works

**Core principle (interpretation):** a weapon is a decision, not a solution. Every game below makes using the weapon cost something, so the player keeps weighing whether a fight is worth it.

| Technique | Examples | Status |
|---|---|---|
| Combat framed as a last resort | Resident Evil 4's rule that you cannot move while aiming. Critics describe the limits as part of a deliberate combat system, and say they teach players to treat combat as a last resort. No Capcom design-intent source was found. | [Partly confirmed]: [GamesRadar on RE combat evolution](https://gamesradar.com/evolution-of-resident-evil-combat), [Den of Geek](https://www.denofgeek.com/games/how-resident-evil-4-changed-horror-gaming) |
| Scarcity that forces choices | One analysis argues meaningful scarcity creates choices while tedious scarcity creates errands, and that it works by forcing decisions under incomplete information. | [Confirmed] as commentary: [Gamespace](https://gamespace.com/all-articles/news/bullets-backpacks-and-breaking-points-how-scarcity-defines-survival-horror/) |
| Combat that works against fear | A Game Developer essay argues that improving combat clashes with a core tenet of horror design: you don't want to be fighting. | [Confirmed] as commentary: [Game Developer](https://www.gamedeveloper.com/design/what-makes-the-survival-of-survival-horror-the-difference-between-scares-and-shooting) |
| Enemies that punish waste | REmake's Crimson Heads, Dead Space limb targeting (sections 2 and 4). | [Confirmed] |
| Threats weapons cannot solve | Alien: Isolation's xenomorph, Resident Evil 2's Mr. X (section 3). | [Confirmed] |
| Controls that make fighting awkward | Classic RE tank controls and fixed cameras. | [Unverified]: well known, no source pulled |

Other articles surfaced by the searches but not read in full: [Crow Country on designing clunky combat on purpose](https://gamedeveloper.com/design/designing-a-clunky-combat-system-on-purpose-in-crow-country), and a report on [Shinji Mikami's ammo formula for the original Resident Evil](https://mixed-news.com/en/resident-evil-shinji-mikami-original-ammo-formula-ink-ribbons/). Both are worth reading for primary-source detail on intentional awkwardness and ammo scarcity.

---

## 2. How combat should be laid out

### Encounter structure

- **Show the threat, then force a decision.** Players see enemies before contact, so they choose to fight, avoid or flee. [Unverified]: general pattern, interpretation.
- **Keep escape routes real but costly.** Doors, loops and hubs let the player flee. Stalkers punish this by following (Mr. X, Nemesis). [Unverified] for level-layout specifics.
- **Use safe zones as pacing.** Save rooms and item boxes give the player a place to count resources. [Partly confirmed]: for RE2 remake, a guide says the Tyrant will not enter a room containing both an item box and a typewriter ([Vandal guide](https://vandal.elespanol.com/en/resident-evil-2-remake/resident-evil-2-remake-how-to-escape-mr-x-and-stop-him-chasing-you.html)).
- **Mix enemy types in one space** so one tactic cannot clear the room. [Unverified]: general pattern.

### Systemic pacing

- **Left 4 Dead's AI Director.** Michael Booth's GDC 2009 slides list dramatic game pacing among the AI's goals and cover dramatic anticipation, structured unpredictability and adaptive dramatic pacing. [Confirmed]: [Booth, "The AI Systems of Left 4 Dead" (Valve PDF)](https://cdn.fastly.steamstatic.com/apps/valve/2009/ai_systems_of_l4d_mike_booth.pdf), [Replayable Cooperative Game Design (Valve PDF)](https://cdn.fastly.steamstatic.com/apps/valve/2009/GDC2009_ReplayableCooperativeGameDesign_Left4Dead.pdf). **[Partly confirmed]:** the search did not return text describing the build-up and relax cycle or how intensity is measured, so read the slides directly for that mechanism.
- **Alien: Isolation's two-layer AI.** A director ("macro") layer tracks the player and tells the alien how menacing to be. A separate behavior-tree layer ("micro") decides what the alien actually does. The director does not give the alien specific orders. The menace gauge rises with proximity, line of sight and reachability. At its peak the director pulls the alien back, for example into neighboring areas or the vents. [Confirmed]: [Game Developer, "The Perfect Organism"](https://www.gamedeveloper.com/design/the-perfect-organism-the-ai-of-alien-isolation), [TechRadar](https://www.techradar.com/news/gaming/design-nightmare-just-how-smart-is-alien-isolation-s-monster-1268919), [Game Informer retrospective](https://gameinformer.com/retrospective/2025/06/24/how-creative-assembly-built-its-perfectly-evolved-ai-xenomorph). Creative lead Alistair Hope said the aim was to use the randomness of the alien's movement to keep players on the back foot, and lead designer Gary Napper advised new players to treat the alien as another player trying to trap them. [Confirmed] via the search summary of the [Game Informer interview](https://gameinformer.com/b/features/archive/2014/11/14/afterwords-alien-isolation).
- **Resident Evil 4's hidden difficulty.** The game adjusts difficulty behind the scenes through a "Game Rank" system. [Confirmed]: [Engadget](https://www.engadget.com/2015-06-03-resident-evil-4-difficulty.html), fan analysis at [speedrun.com](https://www.speedrun.com/re4pc07/guides/qorc9). **[Corrected]:** my first draft said it adjusts "enemy aggression and drops". The search did not confirm those specifics. Coverage says only that the system adjusts challenge based on player performance. Check the fan rank analysis for details, and treat it as a fan source.

---

## 3. How interactions scale with stronger enemies and weapons

### Pattern (interpretation)

1. **Early:** weak enemies, weak weapons, fights winnable but costly.
2. **Mid:** upgrades arrive and enemy types arrive that counter them.
3. **Late:** threats that force and weapons cannot simply kill, such as stalkers and puzzle-bosses.

### Evidence

- **Dead Space.** The team treated strategic dismemberment as a core idea early. Ben Wanat describes each enemy's dismemberment as a puzzle, since shooting legs creates a different challenge than shooting arms or the head. Slashers' long arms exist to create dismemberment opportunities. Shooting legs slows an enemy and removing arms reduces its attacks. The Plasma Cutter fires lines that encourage limb-aiming. [Confirmed]: [GamesRadar](https://gamesradar.com/it-was-the-gory-dismemberments-that-helped-dead-space-become-a-true-survival-horror-classic), [Game Revolution interview with Wanat](https://www.gamerevolution.com/originals/443251-dead-space-creative-director-necromorph-design). The 2023 remake adds layered "peeling" damage: [PC Gamer](https://pcgamer.com/dead-space-reboot-shows-off-its-super-precise-alien-carving-technology).
- **Alien: Isolation.** Weapons deter but do not kill the alien. [Partly confirmed]: the sources describe the director pulling the alien back and the player as prey. The flamethrower's limited fuel and flare/noisemaker behavior were not checked, so [Unverified].
- **Resident Evil 2 remake's Mr. X.** Noise is the key trigger. A designer quote says "gunfire will catch his attention the most", and running also alerts him. [Confirmed]: [Vandal guide](https://vandal.elespanol.com/en/resident-evil-2-remake/resident-evil-2-remake-how-to-escape-mr-x-and-stop-him-chasing-you.html), [Destructoid](https://destructoid.com/?p=232665), [Game Rant](https://gamerant.com/resident-evil-2-remake-how-survive-mr-x-tyrant/). **[Corrected]:** my first draft said gunfire "stuns" him. The searches did not support that and showed the opposite emphasis, that gunfire draws him in. Guides conflict on whether he can be killed: some say he cannot, and one says fire kills him permanently while otherwise he revives. Check an official or in-depth source before relying on either.
- **Resident Evil 3.** In the 2020 remake, a successful dodge slows time, giving a window to hit Nemesis's weak point. Downing him while he chases you can make him drop a supply case containing handgun upgrades. Drops get weaker after you collect the key ones, and he can only be downed for roughly 30 seconds in story fights. [Confirmed]: [Vandal guide](https://vandal.elespanol.com/en/resident-evil-3-remake/nemesis-in-resident-evil-3-remake-how-to-beat-him-rewards-and-encounters.html), [TheGamer](https://www.thegamer.com/resident-evil-3-nemesis-drops/), [Push Square](https://pushsquare.com/guides/resident-evil-3-can-you-kill-nemesis). One source says stopping to fight him in the 1999 original offers some of the best weapons and items. [Partly confirmed]: the search did not confirm an original-game dodge mechanic.
- **Resident Evil 4 remake.** Parrying with the knife costs knife durability. The Krauser knife fight inspired the parry system, which replaces quick-time events. [Confirmed]: [Game Informer on the remake's directors](https://gameinformer.com/exclusive-feature/2023/02/08/how-resident-evil-4s-directors-approached-designing-the-remake), [Game Developer on the knife system](https://www.gamedeveloper.com/design/why-it-s-good-resident-evil-4-s-knife-system), [Shacknews](https://www.shacknews.com/article/133961/resident-evil-4-remake-wont-have-qtes). Exact durability numbers were not confirmed.
- **Power peaks and resets.** The idea that games let players feel strong, then restore vulnerability, is my interpretation. [Unverified].

---

## 4. When to reward and when to punish weapon use

| Reward | Punish |
|---|---|
| Efficient play: weak-point and limb shots. Dead Space shooting limbs slows or disarms enemies [Confirmed]. | Leaving kills incomplete. REmake's Crimson Heads: zombies revive as faster, deadlier versions after 20 minutes to an hour (sometimes less) unless burned [Confirmed]. |
| Skilled defense: RE3 remake dodge slow-motion window, RE4 remake parry [Confirmed]. | Noise: gunfire draws Mr. X [Confirmed]; Alien: Isolation rewards quiet play [Partly confirmed]. |
| Risky engagement that pays off: Fatal Frame deals more damage the closer the ghost and the more subjects in frame, and a timed "Fatal Frame" shot opens a follow-up window [Confirmed]. | Wasting limited tools: knife durability in RE2/RE4 remakes [Confirmed]. |
| Defeating a stalker in a supported way: RE3 Nemesis supply-case drops [Confirmed]. | Being grabbed. In RE2 remake a grab usually means a heavy bite, so a knife or grenade equipped as a defensive item is the counter [Confirmed]. |

Sources: [Evil Resource on Crimson Heads](https://www.evilresource.com/resident-evil-remake/enemies/crimson-head), [Game Developer on RE Remastered's design](https://www.gamedeveloper.com/design/multi-tiered-horror-design-with-resident-evil-remastered), [Game Wisdom on Crimson Heads](https://game-wisdom.com/critical/resident-evil-crimson-head-horror-design), [Koei Tecmo manual excerpt on Fatal Frame](https://www.koeitecmoamerica.com/manual/fatalframe-mobw/en/3300.html), [Fatal Frame II Remake review](https://bloody-disgusting.com/video-games/3939763/fatal-frame-ii-crimson-butterfly-remake-review/), [PC Gamer RE2 remake guide](https://pcgamer.com/resident-evil-2-remake-guide), [GamesRadar RE2 tips](https://gamesradar.com/resident-evil-2-remake-tips).

**Caveats:**
- Sources blur the 2002 REmake and the later HD Remaster when describing Crimson Heads, and one claims they exist only in the remaster. Treat the version attribution as unsettled.
- Fatal Frame sources mostly cover *Fatal Frame II Remake* and *Maiden of Black Water*, so numbers may differ across entries.
- A report linking Crimson Heads to a new game was speculation, not confirmed reporting.

**Interpretation:** reward skill and judgment, not volume of shooting, and punish waste and panic in ways the player can read afterward.

---

## 5. Flow between fighting, defending and fleeing

- **Defensive tools as a middle option.** In the RE2 remake, equipping the knife, a flash grenade or a hand grenade lets the player counter a zombie's grab with a prompt. The knife stays in the enemy, can be retrieved, wears down and can eventually break. A grenade can be shoved into a zombie's mouth. [Confirmed]: [Twinfinite](https://twinfinite.net/guides/resident-evil-2-get-zombies-off-you-how/), [GamesRadar](https://gamesradar.com/resident-evil-2-remake-tips), [PlayStation Blog](https://blog.playstation.com/2019/01/25/from-raccoon-city-with-love-14-tips-to-survive-resident-evil-2/). Some later enemies can kill outright on a grab, so keeping a defensive item equipped is advised.
- **Stalker loops.** Mr. X tracks you if you stay in one place too long [Confirmed, guide]. Alien: Isolation's director pushes the alien in and out of pressure [Confirmed]. Together these create hide, flee, brief fight-back, hide cycles. The cycle framing is interpretation.
- **Resource state drives the choice.** Low ammo pushes toward fleeing and full inventory toward fighting. [Unverified]: interpretation, though consistent with the scarcity commentary above.
- **Pacing waves.** Left 4 Dead automates pacing [Partly confirmed]. Handcrafted equivalents in RE are [Unverified].

---

## 6. Title comparison

| Game | Fear driver | Weapon constraint | Distinct approach | Status |
|---|---|---|---|---|
| Resident Evil (REmake) | Consequence of waste | Burn or finish kills | Crimson Heads | Confirmed |
| Resident Evil 2 remake | Persistent stalker, grabs | Defensive items wear out; noise draws Mr. X | Item-box/typewriter rooms as refuge | Confirmed |
| Resident Evil 3 remake | Pursuit | Nemesis can only be downed briefly | Dodge slow-time, supply-case drops | Confirmed |
| Resident Evil 4 | Crowds, pressure | Cannot move while aiming | Hidden difficulty; remake adds parry with durability | Partly confirmed |
| Dead Space | Positioning | Limb targeting | Strategic dismemberment | Confirmed |
| Alien: Isolation | Unkillable stalker | Weapons only deter | Director plus behavior-tree AI | Confirmed |
| Fatal Frame | Proximity risk | Camera as weapon | Closer shots do more damage | Confirmed |
| Left 4 Dead | Pacing | Co-op, limited supplies | AI Director | Partly confirmed |
| Silent Hill 2 remake | Atmosphere, unsuitable protagonist | See note | See note | Partly confirmed |

**Silent Hill note. [Corrected]:** my first draft said Silent Hill's combat is deliberately clumsy. No source supports that framing. What the searches found: Bloober made the Pyramid Head fight faster and more aggressive because the original "will not work with the new perspectives and systems"; a developer said he feared there might be "no good way" to rebuild the game without archaic mechanics; a PC Gamer review said arena-style monster clear-outs highlighted how unsuited the protagonist is for all-out combat; and a GamesRadar opinion piece praised the combat as simple yet punchy. Sources: [GamesRadar on the Pyramid Head fight](https://gamesradar.com/games/survival-horror/silent-hill-2-remake-director-had-no-choice-but-to-make-pyramid-head-more-aggressive-and-faster-during-his-iconic-fight-weve-been-losing-something-but-weve-been-gaining-something-too), [GamesRadar on archaic mechanics](https://gamesradar.com/games/silent-hill/silent-hill-2-remake-dev-says-he-was-afraid-there-might-be-no-good-way-to-rebuild-the-classic-game-without-archaic-solutions-and-mechanics), [PC Gamer review](https://pcgamer.com/games/horror/silent-hill-2-review), [PC Gamer on rebuilding the combat](https://pcgamer.com/silent-hill-2-remake-rebuilding-the-combat-wont-have-fixed-camera). Remake-era combat differs from the original's, so do not extrapolate between them.

**Still [Unverified]:** classic RE inventory limits (the six-slot case) and RE1's original ammo and ink-ribbon scarcity as a design rule. The games from my first pass that I had not searched are covered in section 6a below.

---

## 6a. Additional titles (second research pass)

These titles were searched after the first version of this document. The same verification tags apply. Most evidence here is reviews, previews and retrospectives, so design intent is thinner than in the sections above.

### The Last of Us

- **Sound as a combat mechanic.** Clickers find the player by echolocation, and Listen mode lets the player perceive Clickers through the noise they make. [Confirmed]: [Engadget](https://www.engadget.com/2013/05/17/the-last-of-us-bricks-bottles-and-a-few-bullets/), [Naughty Dog blog on Clicker sound design](https://naughtydog.com/blog/the_last_of_us_part_i_hbo_tv_show_clickers). Combined with the noise-draws-enemies pattern from Mr. X and the Alien, this is the same principle: loud weapon use costs the player.
- **Crafting as a scarcity loop.** An analysis describes collecting supplies, converting them into items in the crafting menu, then spending them to overcome situations, with scavenging as the reason to explore. [Partly confirmed]: [Medium analysis](https://medium.com/super-jump/the-brilliant-crafting-system-in-the-last-of-us-bb33f221f2c1), which is a critic's analysis, not a developer statement. The same piece speculates that supply and ammo spawns adjust to inventory and difficulty. I found no developer source, so treat that as [Unverified].
- **Real-time crafting.** The claim that crafting happens while the world keeps moving, so it exposes the player, is general knowledge about the game. [Unverified]: no source pulled in this pass.
- **Enemy tempo and strategy.** Game director Bruce Straley framed enemy pace as what shapes the player's strategy. [Partly confirmed]: [GamesBeat interview](https://gamesbeat.com/flamethrowers-and-super-hearing-the-gameplay-decisions-in-the-last-of-us-interview/); only a paraphrase of the interview was visible, so check the original wording.
- **Engineering constraint.** A combat designer said the original game's engine could handle only eight AI "brains" at once, even in larger fights. [Partly confirmed]: [Engadget interview](https://www.engadget.com/the-last-of-us-part-1-gameplay-design-interview-160017228.html), seen only via a search summary.
- **Further reading:** [Engadget on the creators defending the game's reliance on combat](https://www.engadget.com/2014/02/14/the-last-of-us-interview-dice-2014/) surfaced but was not read.

### The Evil Within

- **Designed to feel powerless.** Mikami said he designed the game so the player feels powerless: ammo is hard to find, enemies don't go down easily and corridors are narrow. [Confirmed] via press coverage: [Engadget on the protagonist having no extraordinary powers](https://www.engadget.com/2013-04-22-the-evil-within-protagonist-makes-do-without-extraordinary-powers.html), [PC Gamer hands-on](https://pcgamer.com/the-evil-within-hands-on-a-bloody-spiritual-successor-to-resident-evil-4). I am quoting the search summary, not the original wording.
- **Fire as a force multiplier.** Players can stun enemies and set them on fire with matches to conserve resources. [Confirmed]: [Giant Bomb review](https://www.giantbomb.com/reviews/the-evil-within-review/1900-681/) and an Edge preview excerpt on [Pressreader](https://www.pressreader.com/australia/edge/20141120/282286728560054). This resembles REmake's burn-the-body rule but serves a different purpose, because here fire saves ammo instead of preventing revival. That comparison is my interpretation.
- **Stealth kills as an alternative to gunfire.** Reviewers describe one-hit executions that require an unseen approach, and one says the lantern must be unlit. [Confirmed]: [GamesRadar review](https://gamesradar.com/the-evil-within-info). A Giant Bomb review calls the stealth cumbersome and shallow, so quality is disputed.
- **Mixed reception on horror versus action.** One review says it feels more like action than survival horror. [Destructoid review](https://www.destructoid.com/reviews/review-the-evil-within/). Useful as a warning that scarcity alone does not guarantee fear.
- **Tools.** Traps, flash bombs and freeze arrows are described as a tactical layer in reviews. [Partly confirmed], with no primary source.

### Resident Evil 7

- **Deliberate reset toward horror.** Producer Masachika Kawata said the game emphasizes horror and returns to the roots of survival horror. [Confirmed] via [GamingBolt interview](https://gamingbolt.com/?p=285073), [PC Gamer on how fan complaints led Capcom back to its roots](https://www.pcgamer.com/how-fan-complaints-led-to-capcom-taking-resident-evil-back-to-its-roots).
- **Enemies as threats, not fodder.** Director Koshi Nakanishi said enemies are not just fodder and are almost always stronger than you. [Confirmed] via [Wccftech](https://wccftech.com/capcom-enemies-resident-evil-7-arent-just-fodder-theyre-almost-always-stronger/), secondhand reporting of the interview.
- **Combat still exists.** A producer said the game definitely has combat, and a review calls it weighty with scarce ammo and enemies that take a lot of punishment. [Confirmed]: [GamesRadar](https://www.gamesradar.com/dont-worry-resident-evil-7-definitely-has-combat-says-producer), [God Is a Geek review](https://godisageek.com/reviews/resident-evil-7-biohazard-review/).
- **Baker encounters.** The team gave each family member a horror subgenre, and Jack is the slasher. Each Baker encounter was meant to create excitement through new mechanics, not just shooting. [Partly confirmed]: [Waypoint](https://waypoint.vice.com/en_us/article/family-matters-how-humans-became-the-real-horrors-of-resident-evil-7), seen via summary. I found no direct source for Jack's stalking behavior, so the "stalker" description from my first draft remains [Unverified].
- **A candid retrospective** surfaced but was not read: [GamesRadar on flaws present during development](https://www.gamesradar.com/au/games/resident-evil/resident-evil-7-dev-says-a-lot-of-the-horror-games-flaws-were-vividly-present-during-development-and-roundly-ignored/).

### Resident Evil Village

- **Theme-park structure.** Director Morimasa Sato said the game was built as a diverse "theme park" of horror, with distinct styles per area. [Confirmed]: [GamesRadar](https://www.gamesradar.com/with-resident-evil-village-capcom-is-mixing-the-old-and-new-to-tell-a-tall-tale-of-eastern-european-vampirism).
- **Combat as a pillar, with RE7 sanded down.** Sato named horror, combat, exploration and resource management as the series' pillars, and reporting says the team smoothed the sharp edges of RE7's combat system. [Partly confirmed]: [GamesRadar on balancing around RE7 being "too scary to play"](https://gamesradar.com/resident-evil-village-was-balanced-around-resident-evil-7-being-too-scary-to-play).
- **RE4 as the fun target.** Sato called recreating the fun of Resident Evil 4 a hidden theme. [Confirmed]: [GameSpot](https://www.gamespot.com/articles/resident-evil-village-is-heavily-inspired-by-re4/1100-6487539/).
- **Lesson (interpretation).** Village shows the dial between dread and power fantasy is a deliberate choice, and that scarier is not automatically better for players.
- **Villain design.** Dimitrescu's size was chosen as the "most simple yet powerful" idea. [Confirmed]: [Game Developer](https://www.gamedeveloper.com/design/-i-resident-evil-village-i-director-shares-the-process-behind-creating-its-imposing-antagonist).

### Original Silent Hill

- **Fog, darkness and static.** A retrospective says the game concealed PlayStation hardware limits with darkness and fog, and used radio static as a warning of nearby enemies. [Confirmed] as retrospective claims, not developer statements: [GameSpot 15th anniversary retrospective](https://www.gamespot.com/articles/silent-hill-15th-anniversary-retrospective/1100-6419889/), [Relyonhorror 20th anniversary retrospective](https://www.relyonhorror.com/articles/silent-hill-20th-anniversary-retrospective).
- **Ordinary protagonist.** The same retrospective says Harry Mason was a regular person, so each fight felt dangerous. [Confirmed] as commentary.
- **Clunky melee.** Described as clunky by one feature. [Partly confirmed]: [GamesRadar on Shattered Memories](https://gamesradar.com/making-silent-hill-shattered-memories). **[Corrected]/[Unverified]:** I found no Team Silent interview saying whether the clunkiness was deliberate or a result of PS1 limits. Do not claim intent.
- **Later series.** Silent Hill f's developers describe melee-only combat built around tension and anticipation, saying "the real fear lives in the anticipation and build-up". [Confirmed]: [PlayStation Blog](https://blog.playstation.com/?p=416547).

### Alien: Isolation tool details (follow-up to section 3)

Player guides and forum posts, so these are community findings and not official design documentation.

- **Fire tools deter for about the same time.** The flamethrower, pipe bomb and Molotov scare the alien off for similar durations, and a Molotov works as a last-ditch fuel substitute. [Partly confirmed]: [Prima Games](https://primagames.com/tips/alien-isolation-how-survive-alien), [Game Revolution crafting guide](https://www.gamerevolution.com/guides/65748-alien-isolation-crafting-guide).
- **Fuel is limited and wasteful use is punished.** Players report that spraying from a distance wastes fuel without scaring it, and a short burn at close range works better. [Partly confirmed] (forum reports).
- **Noisemakers and flares.** A flare distracts the alien but must be in its line of sight first, while a noisemaker draws it from anywhere. Repeated use has a cost: the alien eventually learns the noisemaker is a distraction and ignores it. [Partly confirmed] (guides and forums). This is a good example of a tool that loses value when overused.
- **Caveat.** One player reports the alien does not always back off from the flamethrower, and the flame's glow may attract enemies. Treat deterrence as probabilistic.

### Resident Evil 4's aiming restriction (follow-up to section 1)

No direct Mikami statement on why Leon cannot move while shooting turned up. What did surface: Mikami said the team simply chose a moving third-person view and that the camera was never meant to be groundbreaking ([VGC](https://videogameschronicle.com/news/shinji-mikami-says-resident-evil-4s-camera-wasnt-meant-to-be-groundbreaking)); fans and an Engadget essay argue the restriction was deliberate, but those are opinions; and the 2023 remake added movement while aiming. [Partly confirmed]. A [Game Developer postmortem of RE4](https://gamedeveloper.com/design/postmortem-i-resident-evil-4-i-) surfaced in the results but was not read, and is the best next lead. A GamesRadar piece title suggests Mikami tested action mechanics like charged attacks and sidesteps in RE1 and found they made killing zombies look silly and not scary. I saw only its headline, so read it before citing: [GamesRadar](https://www.gamesradar.com/games/resident-evil/resident-evil-1-devs-were-so-insistent-on-having-action-mechanics-like-charged-attacks-and-sidesteps-that-director-shinji-mikami-let-them-do-a-test-run-but-it-just-made-killing-zombies-look-silly-and-not-scary).

### What the added titles change

- **Fear can be tuned.** RE7 and Village show the same franchise moving the dial in both directions. [Interpretation]
- **Scarcity alone is not enough.** The Evil Within had scarce ammo yet drew criticism for feeling like action. Fear also depends on enemies and pacing. [Interpretation, supported by reviews]
- **Noise recurs as a cost** across Mr. X, the Alien, Clickers and Silent Hill's radio, which suggests a reusable pattern: make loud weapon use attract the threat. [Interpretation]
- **Tools that decay with overuse** (Alien noisemakers, knife durability) keep defensive options from becoming the new solution. [Interpretation]

---

## 7. Design principles for a combat designer

1. **Make every attack a spend.** Tie it to a finite resource or a vulnerability window. (Section 1 commentary, RE4 aiming restriction.)
2. **Give at least one threat the player cannot simply kill**, so fleeing stays a live option. (Alien: Isolation, Mr. X, Nemesis.)
3. **Escalate by countering the player's habits** with enemies whose weak points demand a different approach. (Dead Space limbs.)
4. **Let upgrades change costs, not remove them.** (Interpretation, consistent with RE3 drop tapering.)
5. **Offer a middle option between shooting and running**: parry, knife, grenade, fire, stun. (RE2 and RE4 remakes.)
6. **Make reward and punishment legible**, so players understand why a fight went well or badly. (Crimson Heads.)
7. **Use quiet spaces and pacing valleys**, whether handcrafted or system-driven. (L4D Director, Alien menace gauge.)
8. **Design levels with loops and escape routes** so fleeing is a real choice. (Interpretation.)
9. **Time power peaks** so vulnerability returns with impact. (Interpretation.)
10. **Test for ambiguity.** If a situation always has an obvious answer, it is not tense. (Interpretation.)

---

## Open items to verify

- The mechanism behind Left 4 Dead's build-up and relax cycle, from the Valve slides directly.
- What RE4's Game Rank actually changes (enemy behavior versus drops), from a developer source.
- Whether gunfire can stagger Mr. X, and whether he can be permanently killed.
- Original Resident Evil 3 dodge mechanics.
- Alien: Isolation tool behavior from a developer source (section 6a rests on player guides).
- Developer statements on RE4's can't-move-while-aiming decision. Start with the Game Developer RE4 postmortem and the GamesRadar RE1 charged-attack piece, both linked in section 6a.
- A developer source for The Last of Us's ammo and supply spawn adjustment, and for real-time crafting as a design choice.
- Jack Baker's stalking behavior in RE7 from a primary source.
- Whether Silent Hill's original combat clunkiness was intentional (Team Silent interviews, for example with Akira Yamaoka or Keiichiro Toyama).
- Classic RE inventory limits and the original ammo-scarcity rule (the Mikami ammo formula article is linked in section 1 but was not read).
