class_name BackpackTest
extends RefCounted
## The backpack, tested inside Chapter One's free roam with the real director, player and combat:
##   godot --headless --path . res://scenes/chapter1/chapter1.tscn -- start=louis autoplay backpack_test
## (add `shots` with a display to save pictures of what she's holding to tests/captures/).
## Prints one [backpack] PASS / FAIL line per check and a summary, then the game quits.

## A stand-in enemy in front of her: it takes hits and remembers them.
class Dummy:
	extends RefCounted
	var actor := Node3D.new()
	var dead := false
	var hp := 20.0
	var hits: Array = []
	var shoves := 0
	func take_hit_zone(_z: String, _l: String, _s: String, _dir: Vector3, power := 1.0) -> void:
		hp -= power
		hits.append(power)
	func take_hit(dmg: float, dir: Vector3) -> void:
		take_hit_zone("torso", "", "", dir, dmg)
	func shoved(_dir: Vector3) -> void:
		shoves += 1
	func would_kill(_z: String) -> bool:
		return false
	func can_see_point(_p: Vector3) -> bool:
		return true

static var _pass := 0
static var _fail := 0

static func check(ok: bool, what: String) -> void:
	if ok: _pass += 1
	else: _fail += 1
	print("[backpack] %s  %s" % ["PASS" if ok else "FAIL", what])

static func _find(d, key: String) -> WorldPickup:
	for c in d.get_node("Screen/World/Points").get_children():
		if c is WorldPickup and c.key == key and not c.is_queued_for_deletion(): return c
	return null

static func _held(d) -> String:
	for n in d._props:
		if is_instance_valid(n):
			for c in n.find_children("Held_*", "", true, false): return String(c.name).substr(5)
	return ""

static func _wait(d, t: float) -> void:
	await d.get_tree().create_timer(t, false).timeout

static func run(d) -> void:
	print("[backpack] start: %d / %d slots, weapon %s" % [d.backpack_used(), Backpack.SLOTS, d.weapon()])
	var n := 0
	for c in d.get_node("Screen/World/Points").get_children():
		if c is WorldPickup: n += 1
	check(n == 13, "13 pickups lie around her (%d)" % n)
	var p := _find(d, "hatchet")
	check(p != null and p.model != null, "the hatchet pickup shows its 3D model")

	# pick up
	var before: int = d.backpack_used()
	var ok: bool = await d._take_pickup(p)
	check(ok and d.inv.has("hatchet"), "picked up the hatchet")
	check(d.backpack_used() == before + 1, "it takes a slot (%d -> %d)" % [before, d.backpack_used()])
	check(_find(d, "hatchet") == null, "it's gone from the ground")

	# equip and hold
	d._equip("hatchet")
	check(d.weapon() == "hatchet", "equipped the hatchet")
	check(_held(d) == "hatchet", "she holds the hatchet's model in her hand (%s)" % _held(d))
	if d.shots: await d._snap("bp_hold_hatchet")

	# swing at a stand-in enemy in front of her
	var dm := Dummy.new()
	d.add_child(dm.actor)
	var fwd: Vector3 = -d.player.global_transform.basis.z
	dm.actor.global_position = d.player.global_position + Vector3(fwd.x, 0, fwd.z).normalized() * 1.0
	var keep: Array = d.combat.enemies
	d.combat.autoplay = false
	d.combat.enemies = [dm]
	d.combat.melee()
	await _wait(d, 1.0)
	check(dm.hits.size() == 1 and is_equal_approx(dm.hits[0], 1.3), "the swing hits for the hatchet's damage (%s)" % str(dm.hits))
	dm.actor.global_position = d.player.global_position + Vector3(fwd.x, 0, fwd.z).normalized() * 3.0
	d.combat.melee()
	await _wait(d, 1.0)
	check(dm.hits.size() == 1, "out of reach, the swing misses")

	# a gun with its own ammo
	await d._take_pickup(_find(d, "pump_shotgun"))
	await d._take_pickup(_find(d, "shells"))
	d._equip("pump_shotgun")
	check(d.weapon() == "pump_shotgun" and _held(d) == "pump_shotgun", "equipped and holding the shotgun")
	check(d.rounds("pump_shotgun") == 2 and d.inv.get("shells", 0) == 8, "found half loaded (2 / 4), 8 shells in the bag")
	d.combat.reload()
	await _wait(d, 2.0)
	check(d.rounds("pump_shotgun") == 4 and d.inv.get("shells", 0) == 6, "reload: 4 / 4, 6 shells left (%d, %d)" % [d.rounds("pump_shotgun"), d.inv.get("shells", 0)])
	if d.shots: await d._snap("bp_hold_shotgun")
	dm.actor.global_position = d.player.global_position + Vector3(fwd.x, 0, fwd.z).normalized() * 3.0
	d.combat.target = dm.actor
	d.combat.fire()
	await _wait(d, 1.8)
	check(d.rounds("pump_shotgun") == 3, "a shot spends a shell from the gun")
	check(dm.hits.size() == 2 and is_equal_approx(dm.hits[1], 2.6) and dm.shoves == 1, "it hits for 2.6 and knocks back (%s, %d)" % [str(dm.hits), dm.shoves])
	dm.actor.global_position = d.player.global_position + Vector3(fwd.x, 0, fwd.z).normalized() * 9.0
	d.combat.target = dm.actor
	d.combat.fire()
	await _wait(d, 1.8)
	check(dm.hits.size() == 2, "past its 6.5 m range the shotgun does nothing")

	# a full bag refuses more
	var fillers: Array = []
	var i := 0
	while d.backpack_used() < Backpack.SLOTS:
		var k := "__test_%d" % i
		k = k.substr(2)      # a key that doesn't start with __ (those don't count)
		d.inv[k] = 1
		fillers.append(k)
		i += 1
	var crow := _find(d, "crowbar")
	ok = await d._take_pickup(crow)
	check(not ok and not d.inv.has("crowbar") and is_instance_valid(crow), "a full bag (%d / %d) leaves the crowbar where it is" % [d.backpack_used(), Backpack.SLOTS])
	# drop the hatchet: a slot frees up and the hatchet is back on the ground
	d._drop("hatchet")
	check(not d.inv.has("hatchet") and _find(d, "hatchet") != null, "dropped the hatchet: it's on the ground again")
	ok = await d._take_pickup(crow)
	check(ok and d.inv.has("crowbar"), "with the slot free, the crowbar fits")
	for k in fillers: d.inv.erase(k)

	# a dropped gun keeps its rounds
	d._drop("pump_shotgun")
	var sg := _find(d, "pump_shotgun")
	check(sg != null and sg.rounds == 2, "the dropped shotgun keeps its 2 shells (%d)" % (sg.rounds if sg else -9))
	await d._take_pickup(sg)
	check(d.rounds("pump_shotgun") == 2, "picked up again: still 2")

	# the revolver still works as before
	d._equip("revolver")
	var before_r: int = d.loaded
	d.loaded = maxi(d.loaded, 1)
	before_r = d.loaded
	dm.actor.global_position = d.player.global_position + Vector3(fwd.x, 0, fwd.z).normalized() * 3.0
	d.combat.target = dm.actor
	d.combat.fire()
	await _wait(d, 1.6)
	check(d.loaded == before_r - 1 and dm.hits.size() == 3 and is_equal_approx(dm.hits[2], 1.0), "the revolver fires as before (%d -> %d)" % [before_r, d.loaded])
	check(_held(d) == "", "with the revolver equipped, no v2 model is in her hand (the old revolver prop is)")

	# empty hands shove
	d._unequip()
	check(d.weapon() == "", "put away: empty hands")
	dm.actor.global_position = d.player.global_position + Vector3(fwd.x, 0, fwd.z).normalized() * 1.0
	d.combat.melee()
	await _wait(d, 1.4)
	check(dm.shoves == 2 and dm.hits.size() == 3, "empty hands: the Shove key shoves")
	d.combat.enemies = keep
	dm.actor.queue_free()
	print("[backpack] done: %d passed, %d failed" % [_pass, _fail])
