# Chaos Chess: Feelings System

Pieces have a **Mood meter** (-3 Despair … 0 Fine … +3 Euphoria) and can carry up to **2 status effects** at once.
Effects last 2-3 turns unless marked *(sticky)*. Columns: **P**awn, k**N**ight, **B**ishop, **R**ook, **Q**ueen, **K**ing.

## Part 1: The 50 Status Effects

### A. Mood Swings (10)
| # | Effect | Trigger | P | N | B | R | Q | K |
|---|---|---|---|---|---|---|---|---|
| 1 | **Anxious** | Undefended 2+ turns | Won't advance | Only moves back/sideways | Max 2 squares | Won't leave corner | Moves 1 square, loudly | Can't castle |
| 2 | **Grieving** | Friendly piece captured adjacent | Freezes 1 turn | Moves only L-shapes toward the dead square | Prays: skips turn, blesses neighbors (+1 mood) | Blocks file, can't move | Rage: next capture is free | Hides behind nearest piece |
| 3 | **Euphoric** | Mood hits +3 | Moves 2 squares | Double-jumps | Teleports along diagonal | Slides through 1 friend | Moves like Q+N (once) | May swap with any adjacent ally |
| 4 | **Smug** | Captured without loss | Refuses to be protected | Ignores check from pawns | Can't be attacked by pawns | Cannot be blocked-in | Taunts: enemy must target her | Struts: +1 square once |
| 5 | **Jealous** | Ally gets promoted/buffed | Copies that ally's move | Follows the ally | Mirrors ally's diagonal | Slides toward ally | Steals ally's buff | Demotes 1 ally's mood |
| 6 | **Hangry** | No capture for 4 turns | Captures sideways | Captures 2 squares out | Captures any piece on diagonal | Captures ahead aggressively | Must capture if possible | Eats own pawn (+mood, -pawn) |
| 7 | **Sleepy** | Idle 3 turns | Stays put | 50% chance to snooze | Can't move diagonally | Slides 1 square | Must be woken by a friend | Naps: immune to check 1 turn |
| 8 | **Hyper** | Rapid turn timer | Moves twice | Random bonus hop | Zig-zag diagonals | Extra 2-square dash | Random direction bonus | Moves 1 square away from threats |
| 9 | **Brooding** | Lost 2 pieces in a row | Moves backward only | Only L toward the board edge | Hugs edges | Hugs files | Silent: can't be "polite" | Writes poetry: skips turn |
| 10 | **Hopeful** | Mood +1 after bad streak | Sneaks a double step | Hops over friendly pieces | Slips past one blocker | Slides through a pawn | Reveals hidden potential: +1 range | Whistles: nearby allies +1 mood |

### B. Social Drama (10)
| # | Effect | Trigger | P | N | B | R | Q | K |
|---|---|---|---|---|---|---|---|---|
| 11 | **In Love** | Adjacent to opposing piece 2 turns | Won't capture it | Orbits it | Slides toward it | Defends it | Defects if it asks nicely | Abdicates for it |
| 12 | **Friendzoned** | Love is unreturned | Moves sadly sideways | Skips next jump | Can't capture that color | Locks door | Rage-captures a pawn | Sulks: skips turn |
| 13 | **Gossiping** | 2 allies adjacent | Spreads Anxious to neighbor | Whispers: reveals traitor odds | Passes mood to a friend | Silent (immune) | Leaks next mutation | Cannot keep secrets |
| 14 | **Cancelled** | Rude capture ("Per my last move…") | Isolated: no ally support | Cannot be protected | Treated as enemy-colored | Loses file | Hated: all take her first | Impeached: 1 turn |
| 15 | **Admired** | Great move / smug capture | Pawn gets a fan club (+1 range) | Followers move with it | Spreads +1 mood | Becomes landmark | Inspires: all allies +1 | Crowned again: +1 mood all |
| 16 | **Co-dependent** | Linked to an ally | Moves only if buddy did | Must stay a knight's move away | Must stay on the same diagonal | Must stay on the same rank | Tethered to King | Tethered to Queen |
| 17 | **Ghosted** | Ignored 3 turns | Becomes invisible to AI hints | Moves unseen (no preview) | Hides in shadows | Fades off-board edge | Leaves the group chat | Forgotten: can't be moved for 1 turn |
| 18 | **Rivalry** | Same-type enemy nearby | Duels pawn (coin flip) | Staredown: both frozen | Feud: ignore other targets | Race down the file | Catfight: both lose a turn | Royal feud: stalemate danger |
| 19 | **Mentoring** | Senior next to junior | Learns bishop move | Learns rook move | Teaches pawn to capture back | Teaches castling | Teaches a knight to slide | Waves from afar |
| 20 | **Peer-Pressured** | 3+ allies moved same direction | Must follow | Must follow | Must follow | Must follow | Must follow (but complains) | Leads (ignores) |

### C. Body & Mind Weirdness (10)
| # | Effect | Trigger | P | N | B | R | Q | K |
|---|---|---|---|---|---|---|---|---|
| 21 | **Tipsy** | Chaos "Drunk Knights" | 20% sideways | 33% random L | Wobbly diagonals | Slides at an angle | Hiccups: forfeits direction | Stumbles one square at random |
| 22 | **Caffeinated** | Euphoria + Hyper | Moves 2, captures 2 | Triple hop | Reaches end of diagonal | Passes through pieces (once) | Free extra move (once) | Jitters: -1 safety |
| 23 | **Hungover** | After Tipsy ends | Slow: 1 turn delay | Delayed L | Can't move on odd turns | Frozen | Whines (no capture) | Can't castle |
| 24 | **Vertigo** | Gravity Reversal | Walks backward | Falls to nearest edge | Slides to the board edge | Falls down the file | Floats up | Seeks high ground |
| 25 | **Overconfident** | Won 3 trades | Moves like a queen once | Jumps further | Longer diagonal | Moves diagonally once | Ignores attackers | Marches into center |
| 26 | **Imposter Syndrome** | Promoted piece | Doubts: moves as pawn | Moves as pawn | Moves as pawn | Moves as pawn | Behaves as pawn | n/a |
| 27 | **Allergic** | Near enemy pawn | Sneezes (skip) | Sneezes mid-jump | Sneezes diagonally off | Wheezes 1 square | Sneezes: captures random neighbor | Sneezes: 1 turn invulnerable |
| 28 | **Stage Fright** | Surrounded by 3+ enemies | Freezes | Freezes | Freezes | Freezes | Faints (-1 mood) | Panics: moves randomly |
| 29 | **Lucky Socks** | Random start-of-game | Immune to first capture | Rerolls bad moves | Free bounce | Blocks check | +1 mood regen | Ignores first check |
| 30 | **Haunted** | Piece captured here earlier | Spooked off square | Avoids square | Avoids square | Avoids file | Avoids rank | Avoids diag |

### D. Chaos-Linked (10)
| # | Effect | Trigger | P | N | B | R | Q | K |
|---|---|---|---|---|---|---|---|---|
| 31 | **Mutinous** | Betrayal mode: traitor flagged | Suspicious allies refuse to defend | Moves randomly | Blocks king | Blocks queen | Eyes the king | Can't trust anyone |
| 32 | **Paranoid** | Accusation made | Checks neighbors | Bounces between allies | Scans diagonals | Locks the file | Demands proof | Refuses help |
| 33 | **Remorseful** | Traitor exposed | Apologizes | Returns home | Returns home | Opens door | Sulks | Pardon (king only) |
| 34 | **Over-Polite** | Passive-Aggressive menu | "After you": swaps order | Bows (skip) | Offers diag to ally | "Please, you first" blocks | Over-apologizes | Sends fruit basket |
| 35 | **Seething** | Passive-Aggressive: ignored apology | Next capture is ruthless | Steals a move | Slashes diagonals | Slams the file | Next capture +1 value | Declares "fine." |
| 36 | **Gaslit** | Enemy lies about the board | Doubts own position | Jumps wrong square (preview off) | Takes wrong diagonal | Slides off | Targets wrong piece | Believes it's checkmate |
| 37 | **Unionized** | 3 pawns share a row | Strikes: cannot be moved | Pickets | Pickets | Pickets | Mediates | Negotiates |
| 38 | **Rebelling** | Pawn Uprising mutation | Talks back: ignores one move | Joins rebels | Joins rebels | Defends king | Executes rebels | Begs |
| 39 | **Sabbatical** | Bishop's Day Off | Takes leave | Takes leave | Frozen | Subs in for bishop | Covers the bishop | Signs off |
| 40 | **Inflamed** | Mutation triggers | Mood -1 | Mood -1 | Mood -1 | Mood -1 | Mood -1 | Mood -1 |

### E. Existential Crises (10)
| # | Effect | Trigger | P | N | B | R | Q | K |
|---|---|---|---|---|---|---|---|---|
| 41 | **Existential Dread** | Few pieces left | Questions the board | Stares at the void | Sees diagonals everywhere | Wonders about files | Considers retirement | Quits to a monastery |
| 42 | **Midlife Crisis** | King mood < 0 for 5 turns | n/a | n/a | n/a | n/a | Buys a convertible (moves 2) | Abandons throne |
| 43 | **Nostalgic** | Returns to home square | Back to home | +1 mood | +1 mood | Locks door | Remembers | Cries |
| 44 | **Chosen One** | Reaches row 7 | Promotes with fanfare | n/a | n/a | n/a | n/a | n/a |
| 45 | **Sacrificial** | Selected as sacrifice | Pawn becomes martyr: +2 mood to team | Heroic charge | Holy blast | Bar the gate | Last stand | Unthinkable |
| 46 | **Lost** | Surrounded by fog | Wanders | Hops randomly | Slides randomly | Wanders | Wanders | Asks for directions |
| 47 | **Delusional** | Mood +3 and losing | Believes it is a queen | Believes it is a queen | Believes it is a queen | Believes it is a queen | Believes she is winning | Believes he is winning |
| 48 | **Burnt Out** | 6+ moves in a row | Stops | Stops | Stops | Stops | Stops | Stops (reasonably) |
| 49 | **Zen** | Mood 0 for 3 turns | Immune to mood loss | Immune | Immune | Immune | Immune | Cannot be goaded |
| 50 | **Reborn** | Piece survives a near-death | Mood reset to 0 | Mood reset to 0 | Mood reset to 0 | Mood reset to 0 | Mood reset to 0 | Mood reset to 0 |

> Rows 40-50 collapse to the same effect on all six types intentionally. They are "meta" effects. Variation per piece is a feature of A-C only.

---

## Part 2: How Feelings Interact With the Other Modes

### Priority Rule (the "Ethics Stack")
When two systems disagree, resolve in this order:
1. **Betrayal / Traitor** (hidden loyalty always wins)
2. **Chaos mutation** (global rule change)
3. **Passive-Aggressive protocol** (politeness menu)
4. **Mood / status effect** (feelings are the softest rule)

### vs. Chaos Mutations (every 5 turns)
| Mutation | Effect on Feelings |
|---|---|
| **Drunk Knights** | Knights gain **Tipsy**. Every Euphoric piece nearby joins in. The turn after the mutation ends, drunk knights become **Hungover** (#23). |
| **Bishop's Day Off** | Bishops gain **Sabbatical** (#39). Adjacent allies get **Anxious** (-1 mood). Rooks may "cover" the bishop's diagonals once. |
| **Pawn Uprising** | All pawns gain **Rebelling** (#38). Pawns with Grieving join as martyrs. Hopeful pawns become unionized (#37). |
| **Gravity Reversal** | All pieces gain **Vertigo** (#24); anyone with Anxious or Stage Fright falls one extra square. Euphoric pieces float. |

### vs. Betrayal
- A **traitor** is hidden but has a **mood tell**: the traitor's mood swings are 1 point bigger than normal. Careful observers can spot this.
- Accusing a piece applies **Paranoid** (#32) to the accused's neighbors.
- A wrong accusation makes the accused **Cancelled** (#14) and **Gaslit** (#36) for the accuser's pieces.
- A correct accusation gives the traitor **Remorseful** (#33) and returns it to your side at mood -1.
- Pieces **In Love** (#11) with an enemy are treated as probable traitors (the AI has a 25% chance to flag them).

### vs. Passive-Aggressive Protocol
- Every capture requires a polite phrase. Polite phrases map to mood effects:
  - **"Per my last move…"** → target gains **Seething** (#35) unless Zen.
  - **"No worries if not!"** → target gains **Over-Polite** (#34).
  - **"Happy to take this offline."** → capturer gains **Smug** (#4).
  - **"As previously discussed."** → target gains **Gaslit** (#36).
- Picking a phrase that conflicts with the victim's mood is a **faux pas**: capturer gains **Cancelled**.
- A piece with **Over-Polite** will refuse to capture; it must roll a phrase success first.

### Mood Clamps (so the game stays playable)
- Mood max +3 / min -3; extremes always apply a status effect.
- **Zen** (#49) overrides all negative effects.
- **Burnt Out** (#48) can't trigger on the King.
- Any piece with 3+ effects loses the oldest one.

---

## Part 3: Moral Rulings (the funny bit)

A **Conscience** score tracks each player's behavior. It does not affect legality, only feelings.

| Action | Conscience | Consequences |
|---|---|---|
| Sacrificing a Grieving piece | -2 | All allies gain **Anxious** |
| Capturing an In Love piece | -1 | Neighbors gain **Gossiping** |
| Accusing wrongly | -2 | Accused gains **Cancelled** for 3 turns |
| Letting a Burnt Out piece rest | +1 | +1 mood to that piece |
| Saving a piece at cost of tempo | +2 | **Admired** (#15) on the rescuer |
| Using the Queen as bait | -3 | Queen becomes **Seething**; may defect |

- Conscience < -4: your pieces start **Mutinous** (#31).
- Conscience > +4: free **Reborn** (#50) once per game.
- Both players are scored; the pieces remember.
