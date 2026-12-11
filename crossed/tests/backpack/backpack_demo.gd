class_name BackpackDemo
extends RefCounted
## A scripted run of the backpack in Chapter One's free roam, for recording a video:
##   godot --path . --write-movie out.avi --fixed-fps 30 res://scenes/chapter1/chapter1.tscn -- start=louis autoplay backpack_demo
## The keys a player would press are shown at the bottom right as they "press" them.

static var _key: Label

static func _show(d, t: String) -> void:
	if _key == null:
		_key = Label.new()
		_key.add_theme_font_override("font", HUD.MONO)
		_key.add_theme_font_size_override("font_size", 10)
		_key.add_theme_color_override("font_color", Color(0.95, 0.8, 0.4))
		_key.add_theme_color_override("font_outline_color", Color.BLACK)
		_key.add_theme_constant_override("outline_size", 3)
		_key.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		_key.position = Vector2(HUD.W - 250, HUD.H - 22)
		_key.size = Vector2(240, 14)
		_key.z_index = 100
		HUD.root.add_child(_key)
	_key.text = t
	_key.modulate.a = 1.0
	var tw := _key.create_tween()
	tw.tween_interval(1.4)
	tw.tween_property(_key, "modulate:a", 0.0, 0.4)

static func _w(d, t: float) -> void:
	await d._uwait(t)

static func _find(d, key: String) -> WorldPickup:
	for c in d.get_node("Screen/World/Points").get_children():
		if c is WorldPickup and c.key == key and not c.is_queued_for_deletion(): return c
	return null

## Stand her facing a pickup, then pick it up.
static func _take(d, key: String) -> void:
	var p := _find(d, key)
	if p == null: return
	var to: Vector3 = p.global_position - d.player.global_position
	to.y = 0
	var spot: Vector3 = p.global_position - to.normalized() * 0.6
	d.player.place(Vector3(spot.x, d.player.global_position.y, spot.z), rad_to_deg(atan2(-to.x, -to.z)))
	await _w(d, 0.8)
	_show(d, "E  Pick up")
	await d._take_pickup(p)
	await _w(d, 0.5)

static func _press(d, action: String) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = true
	Input.parse_input_event(e)
	await d.get_tree().process_frame
	await d.get_tree().process_frame
	var r := InputEventAction.new()
	r.action = action
	r.pressed = false
	Input.parse_input_event(r)
	await d.get_tree().process_frame

## On the open backpack: move the cursor to an item, open its menu and choose an action.
static func _choose(d, id: String, label_starts: String) -> void:
	var s: ItemsScreen = d._screen
	var r := s.rows()
	for i in r.size():
		if r[i][0] == id:
			while s.cursor != i:
				_show(d, "D  Next")
				await _press(d, "move_right" if s.cursor < i else "move_left")
				await _w(d, 0.35)
			break
	await _w(d, 0.6)
	_show(d, "E  Open menu")
	await _press(d, "interact")
	await _w(d, 0.8)
	for j in s.menu.size():
		if String(s.menu[j][0]).begins_with(label_starts):
			while s.menu_i != j:
				_show(d, "S  Down")
				await _press(d, "move_back")
				await _w(d, 0.35)
			break
	await _w(d, 0.5)
	_show(d, "E  " + label_starts)
	await _press(d, "interact")
	await _w(d, 1.4)

static func _open(d) -> void:
	_show(d, "Tab  Backpack")
	d._toggle_inventory()
	await _w(d, 1.6)

static func _close(d) -> void:
	_show(d, "Tab  Close")
	d._inv_close()
	await _w(d, 0.3)
	_face_camera(d)
	await _w(d, 0.8)

## Turn her three-quarters toward the camera so what's in her hand shows.
static func _face_camera(d) -> void:
	var cam: Camera3D = d.get_viewport().get_camera_3d()
	if cam == null: return
	var to: Vector3 = cam.global_position - d.player.global_position
	d.player.place(d.player.global_position, rad_to_deg(atan2(-to.x, -to.z)) + 50.0)

static func run(d) -> void:
	d.combat.autoplay = false
	d.combat.enemies = []
	await _w(d, 1.0)
	HUD.caption("Weapons and ammo lie around her.", "", Color(0.9, 0.9, 0.85), 2.4)
	await _w(d, 2.5)
	await _take(d, "hatchet")
	await _take(d, "pump_shotgun")
	await _take(d, "shells")
	# equip the hatchet and swing it
	await _open(d)
	await _choose(d, "hatchet", "Equip")
	await _close(d)
	await _w(d, 0.8)
	for i in 2:
		_show(d, "V  Swing")
		d.combat.melee()
		await _w(d, 1.3)
	# the shotgun: reload from the shells in the bag, equip, fire
	await _open(d)
	await _choose(d, "pump_shotgun", "Reload")
	await _choose(d, "pump_shotgun", "Equip")
	await _w(d, 0.8)
	await _close(d)
	_show(d, "Right mouse  Aim")
	d.combat._set_aim(true)
	await _w(d, 0.8)
	_show(d, "Left mouse  Fire")
	d.combat.fire()
	await _w(d, 2.0)
	d.combat._set_aim(false)
	# drop the hatchet: back on the ground
	await _open(d)
	await _choose(d, "hatchet", "Drop")
	await _close(d)
	await _w(d, 2.5)
