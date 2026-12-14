class_name PGData
extends RefCounted
## The Combat Playground's tables: weapons, the creatures (what each one does, from the browser playground's AI and its CFG
## numbers), and the Simulations choices. Damage and health use the browser playground's scale (a revolver round does 1).

const WEAPONS := {
	"revolver": {"name": "Revolver", "kind": "gun", "dmg": 1.0, "pellets": 1, "spread": 0.6, "mag": 5, "rate": 0.55, "reload": 2.2, "range": 40.0, "noise": 1.0, "ammo": "revolver"},
	"pistol": {"name": "9mm pistol", "kind": "gun", "dmg": 0.9, "pellets": 1, "spread": 1.0, "mag": 12, "rate": 0.22, "reload": 1.7, "range": 40.0, "noise": 0.9, "ammo": "9mm"},
	"shotgun": {"name": "Pump shotgun", "kind": "gun", "dmg": 0.9, "pellets": 8, "spread": 6.0, "mag": 4, "rate": 1.1, "reload": 2.6, "range": 22.0, "noise": 1.3, "ammo": "shells", "two_hands": true},
	"rifle": {"name": "Hunting rifle", "kind": "gun", "dmg": 4.0, "pellets": 1, "spread": 0.2, "mag": 5, "rate": 1.6, "reload": 2.6, "range": 60.0, "noise": 1.4, "ammo": "rifle", "two_hands": true},
	"flaregun": {"name": "Flare gun", "kind": "gun", "dmg": 2.0, "pellets": 1, "spread": 0.5, "mag": 1, "rate": 0.6, "reload": 1.9, "range": 40.0, "noise": 0.8, "ammo": "flares", "burn": 14.0},
	"hatchet": {"name": "Hatchet", "kind": "melee", "dmg": 2.5, "reach": 1.6, "time": 1.3, "hit_at": 0.5, "arc": 70.0},
	"crowbar": {"name": "Crowbar", "kind": "melee", "dmg": 2.0, "reach": 1.8, "time": 1.4, "hit_at": 0.55, "arc": 80.0},
	"knife": {"name": "Kitchen knife", "kind": "melee", "dmg": 1.2, "reach": 1.15, "time": 1.0, "hit_at": 0.3, "arc": 50.0},
}
const WEAPON_ORDER := ["revolver", "pistol", "shotgun", "rifle", "flaregun", "hatchet", "crowbar", "knife"]

## Where a shot lands: damage multipliers per zone (the browser playground's "where you hit matters").
const ZONE_MULT := {"head": 2.5, "neck": 1.4, "torso": 1.0, "arm": 0.6, "leg": 0.7, "weak": 3.0}

## The creatures baked out of the browser playground (assets/playground/creatures/<type>.glb and .json).
## gaits: [name, weight] the ways it moves (one is chosen per creature and kept, like the Contortionist's styles).
## attacks: clip, the distance band she must be in to start it, what its events do. "hit" events: [kind, damage, push m, knock-down s, reach m].
## grab: the event that catches her, hold damage, damage if she fails to break free. Distances are measured to where the clip's
## body is at that moment (its root motion), so a clip that lunges in reaches her.
const CREATURES := {
	# The Hob (pg_hob.gd runs it): it can't be killed; its grabs are escaped with shots to its crosses (hob-boss.md)
	"hob": {"label": "The Hob", "hp": 9999.0, "sight": 28.0, "radius": 1.1, "cool": 2.5, "stop_at": 2.4,
		"gaits": [["crawl", 1.0], ["fast", 0.0]], "attacks": []},
	"contortionist": {"label": "Contortionist", "hp": 9.0, "sight": 20.0, "radius": 0.4, "cool": 2.2, "stop_at": 0.9,
		"gaits": [["crawl", 0.45], ["bend", 0.25], ["walk", 0.3]], "rise": "fold",
		"attacks": [
			{"clip": "wrap", "band": [0.8, 1.7], "styles": ["crawl", "bend"], "w": 0.65, "grab": "wrap", "grab_dmg": 6.0, "fail_dmg": 16.0, "reach": 1.5},
			{"clip": "bite", "band": [0.9, 1.9], "w": 0.35, "hit": [["bite", 16.0, 1.6, 0.0, 1.4]]},
			{"clip": "strike", "band": [1.1, 2.1], "styles": ["walk"], "w": 0.6, "hit": [["strike", 18.0, 3.2, 0.5, 1.7]]}]},
	"reacher": {"label": "Reacher (long neck)", "hp": 11.0, "sight": 22.0, "radius": 0.38, "cool": 2.0, "stop_at": 2.4,
		"gaits": [["loom", 1.0]],
		"attacks": [
			{"clip": "whip", "band": [2.0, 3.4], "w": 0.55, "hit": [["whip", 25.0, 3.4, 0.8, 3.6]]},
			{"clip": "bite", "band": [0.6, 1.9], "w": 0.45, "hit": [["bite", 20.0, 0.6, 0.0, 2.0]]},
			{"clip": "coil", "band": [0.5, 1.4], "w": 0.6, "grab": "", "grab_at": 1.45, "grab_dmg": 8.0, "fail_dmg": 30.0, "reach": 1.7, "hold_hit": [["coilBite", 30.0]]}]},
	"reacher_arm": {"label": "Reacher (long arms)", "hp": 11.0, "sight": 22.0, "radius": 0.38, "cool": 2.0, "stop_at": 2.6,
		"gaits": [["loom", 1.0]],
		"attacks": [
			{"clip": "swipe", "band": [2.0, 3.6], "w": 0.45, "hit": [["swipe", 15.0, 3.0, 0.5, 3.8]]},
			{"clip": "snatch", "band": [2.0, 3.6], "w": 0.3, "grab": "snatch", "grab_dmg": 6.0, "fail_dmg": 25.0, "reach": 3.8},
			{"clip": "trip", "band": [2.0, 3.6], "w": 0.25, "hit": [["trip", 4.0, 0.0, 2.2, 3.8], ["pin", 10.0, 0.0, 1.8, 3.8]]}]},
	"brute_club": {"label": "Club-fist Brute", "hp": 16.0, "sight": 22.0, "radius": 0.55, "cool": 2.2, "stop_at": 1.1,
		"gaits": [["walk", 1.0]],
		"attacks": [
			{"clip": "jab", "band": [0.6, 1.6], "w": 0.6, "hit": [["jabHit", 10.0, 1.6, 0.0, 1.9]]},
			{"clip": "pound", "band": [0.6, 2.4], "w": 0.4, "grab": "seized", "grab_dmg": 4.0, "fail_dmg": 15.0, "reach": 2.0, "hold_hit": [["pound", 5.0]]},
			{"clip": "hammer", "band": [1.6, 2.6], "w": 0.5, "hit": [["hammer", 45.0, 2.0, 2.0, 2.6]]}]},
	"brute_onearm": {"label": "One-arm Brute", "hp": 18.0, "sight": 24.0, "radius": 0.45, "cool": 2.4, "stop_at": 0.9,
		"gaits": [["walk", 1.0]],
		"attacks": [
			{"clip": "swat", "band": [0.4, 1.3], "w": 1.0, "hit": [["swat", 30.0, 4.5, 0.6, 1.9]]},
			{"clip": "charge", "band": [4.0, 8.5], "w": 1.0, "line": true, "cool": 6.0, "hit": [["@2.7", 35.0, 4.0, 2.2, 1.6]]}]},
	"brute2": {"label": "Two-armed Brute", "hp": 20.0, "sight": 26.0, "radius": 0.75, "cool": 2.6, "stop_at": 2.0,
		"gaits": [["walk", 1.0]],
		"attacks": [
			{"clip": "sweep", "band": [1.0, 2.7], "w": 1.0, "hit": [["dmg", 22.0, 4.0, 0.8, 2.9]]},
			{"clip": "slam", "band": [2.9, 3.7], "w": 1.0, "hit": [["dmg", 25.0, 2.5, 1.6, 3.0]]},
			{"clip": "lunge", "band": [4.0, 4.8], "w": 1.0, "hit": [["dmg", 22.0, 3.0, 1.0, 2.0]]},
			{"clip": "punch", "band": [5.9, 6.9], "w": 0.8, "hit": [["dmg", 28.0, 3.5, 1.2, 1.6]]},
			{"clip": "pin", "band": [4.6, 8.5], "w": 0.6, "grab": "", "grab_at": -1.0, "grab_dmg": 6.0, "fail_dmg": 70.0, "reach": 2.0},
			{"clip": "charge", "band": [7.0, 15.5], "w": 0.5, "line": true, "cool": 9.0, "hit": [["dmg", 30.0, 5.0, 2.0, 1.8]]}]},
	"brute2_legless": {"label": "Legless Brute", "hp": 16.0, "sight": 26.0, "radius": 0.75, "cool": 2.6, "stop_at": 1.2,
		"gaits": [["crawl", 1.0]], "like": "brute2",
		"attacks": [
			{"clip": "wreck", "band": [0.5, 1.3], "w": 1.0, "hit": [["dmg", 30.0, 5.0, 1.6, 2.2]]},
			{"clip": "sweep", "band": [1.0, 2.7], "w": 1.0, "hit": [["dmg", 22.0, 4.0, 0.8, 2.9]]},
			{"clip": "lunge", "band": [4.0, 4.8], "w": 1.0, "hit": [["dmg", 22.0, 3.0, 1.0, 2.0]]},
			{"clip": "punch", "band": [5.9, 6.9], "w": 0.8, "hit": [["dmg", 28.0, 3.5, 1.2, 1.6]]},
			{"clip": "pin", "band": [4.6, 8.5], "w": 0.6, "grab": "", "grab_at": -1.0, "grab_dmg": 6.0, "fail_dmg": 70.0, "reach": 2.0}]},
	"brute2_split": {"label": "Split Brute", "hp": 18.0, "sight": 26.0, "radius": 0.75, "cool": 2.6, "stop_at": 2.0,
		"gaits": [["walk", 1.0]], "like": "brute2",
		"attacks": [
			{"clip": "sweep", "band": [1.0, 2.7], "w": 1.0, "hit": [["dmg", 22.0, 4.0, 0.8, 2.9]]},
			{"clip": "slam", "band": [2.9, 3.7], "w": 1.0, "hit": [["dmg", 25.0, 2.5, 1.6, 3.0]]},
			{"clip": "eat", "band": [3.0, 3.8], "w": 0.8, "grab": "", "grab_at": -1.0, "grab_dmg": 6.0, "fail_dmg": 80.0, "reach": 2.2},
			{"clip": "lunge", "band": [4.0, 4.8], "w": 1.0, "hit": [["dmg", 22.0, 3.0, 1.0, 2.0]]},
			{"clip": "punch", "band": [5.9, 6.9], "w": 0.8, "hit": [["dmg", 28.0, 3.5, 1.2, 1.6]]}]},
	"brute2_armored": {"label": "Armoured Brute", "hp": 18.0, "sight": 26.0, "radius": 0.75, "cool": 2.6, "stop_at": 2.0, "armour": 0.25,
		"gaits": [["walk", 1.0]], "like": "brute2",
		"attacks": [
			{"clip": "sweep", "band": [1.0, 2.7], "w": 1.0, "hit": [["dmg", 22.0, 4.0, 0.8, 2.9]]},
			{"clip": "slam", "band": [2.9, 3.7], "w": 1.0, "hit": [["dmg", 25.0, 2.5, 1.6, 3.0]]},
			{"clip": "splinter", "band": [3.9, 4.7], "w": 0.8, "hit": [["dmg", 20.0, 1.5, 0.4, 6.0]]},
			{"clip": "lunge", "band": [4.0, 4.8], "w": 1.0, "hit": [["dmg", 22.0, 3.0, 1.0, 2.0]]}]},
}

## Godot-made stand-ins for the creatures whose browser code isn't baked yet: the game's own models and animations.
const SIMPLE := {
	"across": {"label": "ACROSS", "model": "across", "hp": 3.0, "sight": 18.0, "speed": 1.7, "gait": "shamble",
		"attacks": [["lunge", 2.4, 15.0, 0.45], ["swipe", 1.4, 12.0, 0.4]]},
	"louis": {"label": "Louis (one-arm Brute)", "model": "louis", "hp": 18.0, "sight": 24.0, "speed": 1.4, "gait": "stride",
		"attacks": [["brute_swing", 1.8, 30.0, 0.55], ["shoulder_charge", 5.0, 35.0, 0.6]]},
}

## The Simulations menu: [key, label]. (The split-head isn't in the Godot version yet.)
static func sim_kinds() -> Array:
	var out := []
	for k in SIMPLE:
		out.append([k, SIMPLE[k]["label"]])
	for k in CREATURES:
		out.append([k, CREATURES[k]["label"]])
	return out

## The browser maps' enemy kinds, mapped onto what the Godot version has.
static func map_kind(k: String) -> String:
	if k.begins_with("across") or k == "runner" or k == "tactician":
		return "across"
	if k == "brute":
		return "louis"
	if k == "brute2_blender":
		return "brute2"
	if CREATURES.has(k) or SIMPLE.has(k):
		return k
	return "across"
