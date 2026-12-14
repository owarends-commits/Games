class_name PGPlayer
extends CharacterBody3D
## Norah in the Godot Combat Playground: over-the-shoulder camera, the weapons she finds (PGData.WEAPONS), aim and fire,
## reload, melee and the shove, a dodge, the flashlight, doors, searching furniture, picking things up, getting hurt,
## knocked down, grabbed (mash to break free) and killed. Her model and animations are the game's own (norah.glb).
##
## Move WASD · run Shift · crouch C · aim right mouse · fire left mouse · reload R · weapon 1–8 or B (next)
## shove / melee V · dodge Space (with a direction) · flashlight F · use E (doors, search, pick up) · break free: mash Space or E

signal died

var game
var model: CharacterModel
var cam_yaw := 0.0
var cam_pitch := -0.15
var spring: SpringArm3D
var cam: Camera3D
var flash: SpotLight3D

var hp := 100.0
var dead := false
var aiming := false
var crouching := false
var flashlight_on := true
var noise := 0.0                   ## how loud she is right now (0..1.5): shots, running

var weapon := "revolver"
var owned := {"revolver": true}
var mag := {"revolver": 5}
var spare := {"revolver": 15, "9mm": 0, "shells": 0, "rifle": 0, "flares": 0}
var _fire_cool := 0.0
var _reload_t := 0.0
var _melee_t := 0.0
var _melee_hit := false
var spread_bloom := 0.0

var grabbed_by: PGCreature = null
var mash := 0.0
var grab_label := ""
var down_t := 0.0                  ## knocked down
var stun_grace := 0.0
var _dodge_t := 0.0
var _dodge_dir := Vector3.ZERO
var _iframes := 0.0
var _push := Vector3.ZERO
var _last_floor := Vector3.ZERO     ## where she last stood, if something drops her through the world
var _act := ""                     ## a one-shot animation playing
var _act_t := 0.0
var _death_t := 0.0
var _gravity := 9.8
var swallowed := 0.0               ## inside the Hob (0..1 as she fades): the camera pulls out
var _dark_mat: StandardMaterial3D

func setup(g: Node) -> void:
	game = g
	collision_layer = 2
	collision_mask = 1
	floor_snap_length = 0.35
	floor_max_angle = deg_to_rad(50)
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.28
	cap.height = 1.7
	cs.shape = cap
	cs.position.y = 0.85
	add_child(cs)
	model = CharacterModel.new()
	model.model_id = "norah"
	model.start_animation = "idle_light"
	model.start_offset_random = false
	add_child(model)
	model.rotation.y = PI          # the game's models face -z; here +z is ahead
	var pivot := Node3D.new()
	pivot.name = "CamPivot"
	pivot.top_level = true
	add_child(pivot)
	spring = SpringArm3D.new()
	spring.spring_length = 2.3
	spring.collision_mask = 1
	spring.margin = 0.15
	pivot.add_child(spring)
	cam = Camera3D.new()
	cam.fov = 62
	cam.near = 0.05
	spring.add_child(cam)
	cam.current = true
	flash = SpotLight3D.new()
	flash.light_color = Color(1.0, 0.95, 0.85)
	flash.light_energy = 3.0
	flash.spot_range = 16.0
	flash.spot_angle = 24.0
	flash.spot_attenuation = 0.8
	flash.shadow_enabled = true
	add_child(flash)
	flash.position = Vector3(0.15, 1.35, 0.25)

func place(pos: Vector3, yaw: float) -> void:
	global_position = pos
	rotation.y = yaw
	cam_yaw = yaw + PI

# ---------------------------------------------------------------- input
func _unhandled_input(e: InputEvent) -> void:
	if game == null or get_tree().paused:
		return
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var s := 0.0022 * (0.6 if aiming else 1.0)
		cam_yaw -= e.relative.x * s
		cam_pitch = clamp(cam_pitch - e.relative.y * s, -1.1, 0.7)
	if dead:
		return
	if grabbed_by and grabbed_by.mashable:
		if (e is InputEventKey and e.pressed and not e.echo and e.keycode in [KEY_SPACE, KEY_E]) or (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT):
			mash += 0.11
			if mash >= 1.0:
				_break_free()
		return
	if grabbed_by:
		# held by the Hob: no mashing out of it, but her gun hand is free: shoot the cross
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and PGData.WEAPONS[weapon]["kind"] == "gun":
			fire()
		elif e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_R:
			reload()
		return
	if e is InputEventKey and e.pressed and not e.echo:
		match e.keycode:
			KEY_R: reload()
			KEY_F: flashlight_on = not flashlight_on
			KEY_E: game.interact()
			KEY_V: melee()
			KEY_B: _cycle_weapon()
			KEY_C: crouching = not crouching
			KEY_SPACE: _dodge()
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8:
				var w: String = PGData.WEAPON_ORDER[e.keycode - KEY_1]
				if owned.has(w):
					_equip(w)
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		if PGData.WEAPONS[weapon]["kind"] == "melee":
			melee()
		else:
			fire()

func _equip(w: String) -> void:
	if w == weapon:
		return
	weapon = w
	_reload_t = 0.0
	if not mag.has(w):
		mag[w] = 0
	game.say("Norah takes out the %s" % PGData.WEAPONS[w]["name"])

func _cycle_weapon() -> void:
	var i := PGData.WEAPON_ORDER.find(weapon)
	for k in range(1, PGData.WEAPON_ORDER.size() + 1):
		var w: String = PGData.WEAPON_ORDER[(i + k) % PGData.WEAPON_ORDER.size()]
		if owned.has(w):
			_equip(w)
			return

# ---------------------------------------------------------------- every frame
func _physics_process(delta: float) -> void:
	if game == null:
		return
	_fire_cool -= delta
	noise = max(0.0, noise - delta * 1.5)
	spread_bloom = max(0.0, spread_bloom - delta * 3.0)
	stun_grace = max(0.0, stun_grace - delta)
	_iframes = max(0.0, _iframes - delta)
	if game._args.has("auto") and not dead:
		_autopilot()
	_place_camera(delta)
	flash.visible = flashlight_on and not bool(PGData.WEAPONS[weapon].get("two_hands", false)) and not dead
	if flash.visible:
		flash.global_transform = Transform3D(Basis.from_euler(Vector3(cam_pitch * 0.8, cam_yaw + PI, 0)), global_position + Vector3(0, 1.35, 0) + _facing() * 0.3)
	if dead:
		_death_t += delta
		velocity = Vector3(0, velocity.y - _gravity * delta, 0)
		move_and_slide()
		return
	if grabbed_by and not grabbed_by.mashable:
		# the Hob carries her (hold_full); she aims and shoots
		velocity = Vector3.ZERO
		if _reload_t > 0.0:
			_reload_t -= delta
			if _reload_t <= 0.0:
				_finish_reload()
		if _act == "":
			model.play("aim", 0.2)
		else:
			_act_t += delta
			if model.anim and (not model.anim.is_playing() or model.anim.current_animation != _act):
				_act = ""
		return
	if grabbed_by:
		mash = max(0.0, mash - delta * 0.35)
		velocity = Vector3.ZERO
		model.play("hurt" if fmod(_act_t, 1.2) < 0.6 else "scared", 0.2)
		_act_t += delta
		return
	if _reload_t > 0.0:
		_reload_t -= delta
		if _reload_t <= 0.0:
			_finish_reload()
	if _melee_t > 0.0:
		_melee_t -= delta
		var w: Dictionary = PGData.WEAPONS.get(weapon, {})
		var hit_at: float = float(w.get("time", 1.0)) - float(w.get("hit_at", 0.4))
		if not _melee_hit and _melee_t <= hit_at:
			_melee_hit = true
			_melee_strike()
	var move := Vector3.ZERO
	if down_t > 0.0:
		down_t -= delta
		if down_t <= 0.0:
			stun_grace = 0.4
			model.play("idle_light", 0.3)
	else:
		var inp := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
		inp = Vector2(float(Input.is_key_pressed(KEY_D)) - float(Input.is_key_pressed(KEY_A)), float(Input.is_key_pressed(KEY_S)) - float(Input.is_key_pressed(KEY_W))) if inp == Vector2.ZERO else inp
		aiming = Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT) and PGData.WEAPONS[weapon]["kind"] == "gun"
		var running := Input.is_key_pressed(KEY_SHIFT) and not aiming and not crouching
		var basis := Basis(Vector3.UP, cam_yaw + PI)
		move = basis * Vector3(inp.x, 0, inp.y)
		move.y = 0
		var speed := 3.8 if running else (0.7 if aiming else (0.9 if crouching else 1.7))
		if hp < 30.0:
			speed *= 0.65
		elif hp < 60.0:
			speed *= 0.82
		move = move.normalized() * speed * min(1.0, inp.length())
		if running and move.length() > 0.1:
			noise = max(noise, 0.25)
		if aiming:
			rotation.y = lerp_angle(rotation.y, cam_yaw + PI, min(1.0, delta * 14.0))
		elif move.length() > 0.05:
			rotation.y = lerp_angle(rotation.y, atan2(move.x, move.z), min(1.0, delta * 10.0))
		if _dodge_t > 0.0:
			_dodge_t -= delta
			move = _dodge_dir * (3.0 / 0.55)
		_animate(move, running)
	_push = _push.lerp(Vector3.ZERO, min(1.0, delta * 5.0))
	velocity.x = move.x + _push.x
	velocity.z = move.z + _push.z
	velocity.y = 0.0 if is_on_floor() else velocity.y - _gravity * delta
	move_and_slide()
	if is_on_floor():
		_last_floor = global_position
	if global_position.y < _last_floor.y - 30.0:   # nothing in the playground is that deep: she slipped through a floor
		push_warning("player fell through the world at %s; back to %s" % [global_position, _last_floor])
		global_position = _last_floor + Vector3.UP * 0.3
		velocity = Vector3.ZERO

func _facing() -> Vector3:
	return Vector3(sin(rotation.y), 0, cos(rotation.y))

func _place_camera(delta: float) -> void:
	var pivot: Node3D = spring.get_parent()
	var shoulder := Vector3(0.42 if not dead else 0.0, 1.55 if not crouching else 1.1, 0).rotated(Vector3.UP, cam_yaw + PI)
	if dead:
		shoulder.y = 2.2
	if swallowed > 0.0:
		shoulder = Vector3(0, 1.3, 0)
	pivot.global_position = pivot.global_position.lerp(global_position + shoulder, min(1.0, delta * 12.0))
	if swallowed > 0.0 and grabbed_by:
		# inside its gut: look at the Hob's flank, where her shape shows through the skin
		pivot.rotation = Vector3(-0.42, grabbed_by.global_rotation.y + PI * 0.5, 0)
	else:
		pivot.rotation = Vector3(cam_pitch if not dead else -0.9, cam_yaw, 0)
	var want := 1.35 if aiming else (3.4 if dead else 2.3)
	if swallowed > 0.0 or (grabbed_by and not grabbed_by.mashable and not aiming):
		want = 7.0 if swallowed > 0.0 else 2.6
	spring.spring_length = lerp(spring.spring_length, want, min(1.0, delta * 8.0))

func _animate(move: Vector3, running: bool) -> void:
	if _act != "":
		_act_t += get_physics_process_delta_time()
		if model.anim and (not model.anim.is_playing() or model.anim.current_animation != _act):
			_act = ""
		return
	var light := flashlight_on and not bool(PGData.WEAPONS[weapon].get("two_hands", false))
	if aiming:
		model.play("aim", 0.15)
	elif crouching:
		model.play("search_low" if move.length() < 0.1 else "duck", 0.2)
	elif move.length() < 0.1:
		model.play("idle_light" if light else "ready", 0.25)
	elif running:
		model.play("run_light" if light else "panic_run", 0.2)
	else:
		model.play("walk_light" if light else "walk", 0.2)

func _one_shot(a: String, blend := 0.08) -> void:
	if model.anim == null or not model.anim.has_animation(a):
		return
	_act = a
	_act_t = 0.0
	model.current = a
	model.anim.play(a, blend)

# ---------------------------------------------------------------- guns
func fire() -> void:
	if dead or (grabbed_by and grabbed_by.mashable) or down_t > 0.0 or _fire_cool > 0.0 or _reload_t > 0.0 or swallowed > 0.0:
		return
	var w: Dictionary = PGData.WEAPONS[weapon]
	if int(mag.get(weapon, 0)) <= 0:
		game.say("*click* — empty")
		_fire_cool = 0.4
		return
	mag[weapon] = int(mag[weapon]) - 1
	_fire_cool = float(w["rate"])
	noise = max(noise, float(w["noise"]))
	_one_shot("fire")
	var spread := deg_to_rad(float(w["spread"]) + spread_bloom * 3.0 + (0.0 if aiming else 2.5) + velocity.length() * 0.6)
	spread_bloom = min(1.5, spread_bloom + 0.6)
	var origin := cam.global_position
	var fwd := -cam.global_transform.basis.z
	var hits := {}
	for i in int(w["pellets"]):
		var d := fwd.rotated(cam.global_transform.basis.x, randf_range(-spread, spread) * 0.5).rotated(cam.global_transform.basis.y, randf_range(-spread, spread) * 0.5)
		_shoot_ray(origin, d.normalized(), float(w["range"]), float(w["dmg"]), hits)
	game.on_shot(global_position, float(w["noise"]))

func _shoot_ray(origin: Vector3, d: Vector3, range_: float, dmg: float, hits: Dictionary) -> void:
	var space := get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(origin, origin + d * range_, 1 | PGCreature.HIT_LAYER)
	q.collide_with_areas = true
	q.exclude = [get_rid()]
	var hit := space.intersect_ray(q)
	if hit.is_empty():
		return
	# a shot from the camera can't hit what's behind her
	if (hit["position"] - global_position).dot(d) < -0.3:
		return
	var col: Object = hit["collider"]
	if col is Area3D and col.has_meta("creature"):
		var c: PGCreature = col.get_meta("creature")
		c.damage(dmg, String(col.get_meta("zone")), d)
		game.blood(hit["position"])
		return
	var w: Dictionary = game.map.window_hit(col)
	if not w.is_empty():
		game.map.break_window(w)
		game.say("The window shatters")
		return
	game.spark(hit["position"])

func reload() -> void:
	var w: Dictionary = PGData.WEAPONS[weapon]
	if w["kind"] != "gun" or _reload_t > 0.0 or (grabbed_by and grabbed_by.mashable) or dead:
		return
	var am := String(w["ammo"])
	if int(mag.get(weapon, 0)) >= int(w["mag"]) or int(spare.get(am, 0)) <= 0:
		return
	_reload_t = float(w["reload"])
	_one_shot("reload")

func _finish_reload() -> void:
	var w: Dictionary = PGData.WEAPONS[weapon]
	var am := String(w["ammo"])
	var need := int(w["mag"]) - int(mag.get(weapon, 0))
	var take := mini(need, int(spare.get(am, 0)))
	mag[weapon] = int(mag.get(weapon, 0)) + take
	spare[am] = int(spare.get(am, 0)) - take

# ---------------------------------------------------------------- melee and the shove
func melee() -> void:
	if dead or grabbed_by or down_t > 0.0 or _melee_t > 0.0:
		return
	var w: Dictionary = PGData.WEAPONS[weapon]
	if w["kind"] == "melee":
		_melee_t = float(w["time"])
		_melee_hit = false
		_one_shot("melee")
	else:
		# the shove: both forearms into whatever is right in front of her
		_one_shot("push")
		for c in game.creatures:
			var cr: PGCreature = c
			if cr.dead:
				continue
			var to := cr.body_pos() - global_position
			to.y = 0
			if to.length() < 1.3 and to.normalized().dot(_facing()) > 0.3:
				cr.stagger = 0.9
				cr.damage(0.3, "torso", to.normalized())
				game.say("Norah shoves %s back" % cr.spec["label"])

func _melee_strike() -> void:
	var w: Dictionary = PGData.WEAPONS[weapon]
	var hit_any := false
	for c in game.creatures:
		var cr: PGCreature = c
		if cr.dead:
			continue
		var to := cr.body_pos() - global_position
		to.y = 0
		if to.length() < float(w["reach"]) + float(cr.spec.get("radius", 0.4)) and rad_to_deg(acos(clamp(to.normalized().dot(_facing()), -1.0, 1.0))) < float(w["arc"]):
			cr.damage(float(w["dmg"]), "torso", to.normalized())
			game.blood(cr.body_pos() + Vector3(0, 1.1, 0))
			hit_any = true
	if not hit_any:
		for win in game.map.windows:
			if not win["broken"] and global_position.distance_to(win["mid"]) < 1.4:
				game.map.break_window(win)
				game.say("The window shatters")
				break

# ---------------------------------------------------------------- dodge and vault
func _dodge() -> void:
	if down_t > 0.0 or _dodge_t > 0.0:
		return
	# a broken window right in front of her: over the sill
	for win in game.map.windows:
		if win["broken"] and global_position.distance_to(Vector3(win["mid"].x, global_position.y, win["mid"].z)) < 0.9:
			var n: Vector3 = win["normal"]
			var side := 1.0 if (global_position - win["mid"]).dot(n) < 0.0 else -1.0
			global_position = Vector3(win["mid"].x, global_position.y, win["mid"].z) + n * side * 0.8
			game.say("Norah climbs through the window")
			return
	var dir := velocity
	dir.y = 0
	if dir.length() < 0.2:
		dir = -_facing()
	_dodge_dir = dir.normalized()
	_dodge_t = 0.55
	_iframes = 0.8
	_one_shot("dodge")

# ---------------------------------------------------------------- getting hurt
func hurt(amount: float, dir: Vector3, push: float, knock: float, what: String) -> void:
	if dead or _iframes > 0.0:
		return
	if game.god:
		amount = 0.0
	if stun_grace > 0.0 or down_t > 0.0:
		knock = 0.0
		push *= 0.3
	hp -= amount
	_push = dir * push * 2.0
	game.flash_hurt(amount)
	game.say("%s · −%d" % [what, int(amount)])
	if hp <= 0.0:
		_die()
		return
	if knock > 0.0:
		down_t = knock * 0.6         # stuns are about 40% shorter than the creatures' numbers, as in the browser playground
		_one_shot("fall", 0.05)
	elif amount > 0.0:
		_one_shot("hurt", 0.05)

func grabbed(c: PGCreature, dmg: float, label: String) -> void:
	grabbed_by = c
	grab_label = label
	mash = 0.0
	_act_t = 0.0
	hp -= 0.0 if game.god else dmg
	game.flash_hurt(dmg)
	if c.mashable:
		game.say("GRABBED by the %s · mash Space / E to break free" % label)
	else:
		game.say("GRABBED by the %s · shoot the cross!" % label)

func hold_at(pos: Vector3, face: Vector3) -> void:
	global_position = Vector3(pos.x, global_position.y, pos.z)
	var to := face - global_position
	rotation.y = atan2(to.x, to.z)

## The Hob holds her: where she is (all three axes), which way she faces, how big she looks (shrinking away inside its gut),
## how dark (0 = as she is, 1 = gone) and whether she's seen at all.
func hold_full(pos: Vector3, facing: Basis, size: float, dark: float, seen: bool) -> void:
	global_position = pos
	var f := facing * Vector3(0, 0, 1)
	f.y = 0.0
	if f.length() > 0.05:
		rotation.y = atan2(f.x, f.z)
	# her body turned as the clip has it (lying in its gut, tipped head first into its mouth), the model facing her +z
	model.global_transform = Transform3D((facing * Basis(Vector3.UP, PI)).scaled(Vector3.ONE * size), pos)
	model.visible = seen
	swallowed = dark if seen else (1.0 if dark > 0.0 else 0.0)
	_tint(dark)

func _tint(dark: float) -> void:
	if _dark_mat == null:
		_dark_mat = StandardMaterial3D.new()
		_dark_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_dark_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_dark_mat.albedo_color = Color(0.32, 0.12, 0.08, 0.0)
	_dark_mat.albedo_color.a = clamp(dark * 1.4, 0.0, 0.95)
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).material_overlay = _dark_mat if dark > 0.001 else null

## Back to her own size and colour (let go, or a restart).
func unhold() -> void:
	model.transform = Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO)
	model.visible = true
	swallowed = 0.0
	_tint(0.0)
	_to_floor()

## Back on the floor under her after being carried: a clip can leave her a little below it, and she'd fall through.
func _to_floor() -> void:
	var ex: Array[RID] = [get_rid()]
	for i in 4:                               # the first floor surface below, skipping creatures' bodies
		var q := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 0.6, global_position + Vector3.DOWN * 3.0, collision_mask, ex)
		var hit := get_world_3d().direct_space_state.intersect_ray(q)
		if hit.is_empty():
			return
		if hit["collider"] is CharacterBody3D:
			ex.append(hit["rid"])
			continue
		global_position.y = hit["position"].y
		velocity = Vector3.ZERO
		return

func _break_free() -> void:
	var c := grabbed_by
	grabbed_by = null
	mash = 0.0
	stun_grace = 1.0
	if c:
		c.freed()
	_one_shot("push")

func release() -> void:
	grabbed_by = null
	mash = 0.0
	unhold()

func grab_failed(dmg: float, label: String) -> void:
	grabbed_by = null
	mash = 0.0
	hurt(dmg, -_facing(), 1.5, 1.2, "Too slow · the %s" % label)

func _die() -> void:
	dead = true
	hp = 0.0
	grabbed_by = null
	model.play("fall", 0.1)
	await get_tree().create_timer(0.9).timeout
	model.play("down", 0.4)
	died.emit()

func heal(n: float) -> void:
	hp = min(100.0, hp + n)

func give(item: String, qty: int) -> String:
	if PGData.WEAPONS.has(item):
		owned[item] = true
		if not mag.has(item):
			mag[item] = int(PGData.WEAPONS[item].get("mag", 0))
		return PGData.WEAPONS[item]["name"]
	match item:
		"ammo":
			spare["revolver"] = int(spare["revolver"]) + qty
			return "%d revolver rounds" % qty
		"ammo9", "9mm":
			spare["9mm"] = int(spare["9mm"]) + qty * 4
			return "9mm rounds"
		"shells":
			spare["shells"] = int(spare["shells"]) + qty * 2
			return "shotgun shells"
		"rifle_ammo", "rounds":
			spare["rifle"] = int(spare["rifle"]) + qty * 2
			return "rifle rounds"
		"flares", "flareshell":
			spare["flares"] = int(spare["flares"]) + qty
			return "flare shells"
		"bandage":
			heal(20.0)
			return "a bandage (+20)"
		"pills":
			heal(10.0)
			return "painkillers (+10)"
		"firstaid":
			heal(50.0)
			return "a first-aid kit (+50)"
	return item

## For checks only (`-- auto=1`): turn to the nearest creature, aim at its chest, fire, reload, break free of grabs.
func _autopilot() -> void:
	if grabbed_by and not grabbed_by.mashable:
		var ap: Vector3 = grabbed_by.aim_point()
		var to2 := ap - cam.global_position
		cam_yaw = atan2(to2.x, to2.z) + PI
		cam_pitch = atan2(to2.y, Vector2(to2.x, to2.z).length())
		if int(mag.get(weapon, 0)) <= 0:
			reload()
		elif _fire_cool <= 0.0 and _reload_t <= 0.0 and _act_t > 0.6:
			fire()
		_act_t += get_physics_process_delta_time()
		return
	if grabbed_by:
		mash += 0.04
		if mash >= 1.0:
			_break_free()
		return
	var best: PGCreature = null
	var bd := 1e9
	for c in game.creatures:
		if not c.dead and c.global_position.distance_to(global_position) < bd:
			bd = c.global_position.distance_to(global_position)
			best = c
	if best == null:
		return
	var tgt := best.body_pos() + Vector3(0, 0.6, 0)
	var to := tgt - (global_position + Vector3(0, 1.55, 0))
	cam_yaw = atan2(to.x, to.z) + PI
	cam_pitch = atan2(to.y, Vector2(to.x, to.z).length())
	rotation.y = cam_yaw + PI
	if int(mag.get(weapon, 0)) <= 0:
		reload()
	elif _fire_cool <= 0.0 and _reload_t <= 0.0:
		fire()
