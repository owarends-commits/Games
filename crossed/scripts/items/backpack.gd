class_name Backpack
extends RefCounted
## Norah's backpack: what fits, what stacks, what each weapon does.
## The director keeps the contents in `inv` ({key: count}); this file only knows the rules.
##   12 slots. Every kind of item takes one slot; stackable items (rounds, shells, pills...) pile up in theirs.
##   Keys, codes, files and valuables don't take slots (they have their own tabs).
##   One weapon is equipped: it's what she holds, what Aim / Fire use, and what the Shove key swings.

const SLOTS := 12

## Weapons. type gun: ammo (item key), capacity, damage (1 = one revolver body shot), range (m), pause (s between shots).
##          type melee: damage, reach (m), swing (s from swing to swing). knock: the hit also knocks them back.
## dmg / reach / speed (0..1) are the bars on the backpack screen.
const WEAPONS := {
	"revolver": {"type": "gun", "ammo": "ammo", "capacity": 5, "damage": 1.0, "range": 11.0, "pause": 1.15, "sound": 0.93},
	"pump_shotgun": {"type": "gun", "ammo": "shells", "capacity": 4, "damage": 2.6, "range": 6.5, "pause": 1.6, "sound": 0.72, "knock": true},
	"rifle_22": {"type": "gun", "ammo": "rounds_22", "capacity": 10, "damage": 0.75, "range": 18.0, "pause": 0.85, "sound": 1.25},
	"flare_gun": {"type": "gun", "ammo": "flares", "capacity": 1, "damage": 1.4, "range": 12.0, "pause": 2.2, "sound": 0.6, "knock": true, "flare": true},
	"kitchen_knife": {"type": "melee", "damage": 0.55, "reach": 1.25, "swing": 0.5},
	"claw_hammer": {"type": "melee", "damage": 0.95, "reach": 1.35, "swing": 0.8},
	"hatchet": {"type": "melee", "damage": 1.3, "reach": 1.4, "swing": 0.9},
	"tire_iron": {"type": "melee", "damage": 1.0, "reach": 1.5, "swing": 0.85},
	"lead_pipe": {"type": "melee", "damage": 1.05, "reach": 1.5, "swing": 0.9},
	"crowbar": {"type": "melee", "damage": 1.15, "reach": 1.6, "swing": 0.95},
	"baseball_bat": {"type": "melee", "damage": 1.25, "reach": 1.8, "swing": 1.05, "knock": true},
}

## Items the Chapter One tables don't have: [name, description]. Names and lines are placeholders until the story places them.
const EXTRA := {
	"pump_shotgun": ["Pump Shotgun", "A 12-gauge pump. Worn walnut and blued steel."],
	"rifle_22": [".22 Rifle", "A bolt-action .22. A farm gun, light and quiet."],
	"flare_gun": ["Flare Gun", "An orange signal pistol."],
	"kitchen_knife": ["Kitchen Knife", "An eight-inch kitchen knife. Better than nothing."],
	"claw_hammer": ["Claw Hammer", "A framing hammer from a garage. Heavy at the head."],
	"hatchet": ["Hatchet", "A camp hatchet from the woodpile."],
	"tire_iron": ["Tire Iron", "An L-shaped lug wrench. Flaked black paint over rust."],
	"lead_pipe": ["Lead Pipe", "A length of old plumbing pipe with a coupling on the end."],
	"crowbar": ["Crowbar", "A two-foot wrecking bar. The red paint is mostly gone."],
	"baseball_bat": ["Baseball Bat", "A 33-inch wooden bat with friction tape on the handle."],
	"shells": ["12-Gauge Shells", "Red plastic shotgun shells."],
	"rounds_22": [".22 Rounds", "A small box of .22 long rifle cartridges."],
	"flares": ["Flares", "12-gauge signal flares, for the flare gun."],
}

## Items that never leave her: the story needs them.
const KEEP := ["revolver", "flashlight", "flashlight_dead", "rosary"]

static func is_weapon(k: String) -> bool:
	return WEAPONS.has(k)

static func weapon(k: String) -> Dictionary:
	return WEAPONS.get(k, {})

static func is_gun(k: String) -> bool:
	return WEAPONS.get(k, {}).get("type", "") == "gun"

static func is_melee(k: String) -> bool:
	return WEAPONS.get(k, {}).get("type", "") == "melee"

## The gun that fires this ammo, or "".
static func gun_for(ammo: String) -> String:
	for k in WEAPONS:
		if WEAPONS[k].get("ammo", "") == ammo: return k
	return ""

static func is_ammo(k: String) -> bool:
	return gun_for(k) != ""

## Slots in use: one per kind of item in the bag (valuables don't count).
static func used(inv: Dictionary, treasures: Dictionary) -> int:
	var n := 0
	for k in inv:
		if String(k).begins_with("__") or treasures.has(k) or int(inv[k]) <= 0: continue
		n += 1
	return n

## Room for this item? Stacking onto a kind she already carries always fits.
static func fits(inv: Dictionary, treasures: Dictionary, k: String) -> bool:
	if treasures.has(k) or inv.get(k, 0) > 0: return true
	return used(inv, treasures) < SLOTS

## 0..1 bars for the screen: damage, reach (melee) or range (guns), speed.
static func bars(k: String) -> Array:
	var w := weapon(k)
	if w.is_empty(): return []
	var dmg := clampf(float(w["damage"]) / 2.6, 0.08, 1.0)
	var reach := clampf((float(w.get("reach", 0.0)) - 1.0) / 0.9, 0.08, 1.0) if w["type"] == "melee" else clampf(float(w["range"]) / 18.0, 0.08, 1.0)
	var pause := float(w.get("swing", w.get("pause", 1.0)))
	var speed := clampf(1.0 - (pause - 0.45) / 1.8, 0.08, 1.0)
	return [["Damage", dmg], ["Reach" if w["type"] == "melee" else "Range", reach], ["Speed", speed]]
