extends Node3D
## The Combat Playground in Godot: the main menu (SIMULATIONS · MAPS · CONTROLS), the run (map, Norah, creatures), the HUD,
## the pause menu (spawn any creature, god mode, back to the menu) and the results.
## Maps come from data/playground/maps/ (exported from the browser playground by tools/previews/src/godot_maps.js).
##
## Command line (after `--`): sim=<room> kind=<type> count=<n> start=<hunting|wander|still> · map=<key> · shot=<png> after=<s>
## (the last two save a screenshot and quit: used for checks).

const MAP_DIR := "res://data/playground/maps/"

var map: PGMap
var player: PGPlayer
var creatures: Array = []
var god := false
var running := false
var _assets := {}
var _ui: CanvasLayer
var _menu: Control
var _pause: Control
var _hud: Control
var _hp_bar: ProgressBar
var _ammo_label: Label
var _prompt: Label
var _log_box: VBoxContainer
var _mash_bar: ProgressBar
var _banner: Label
var _hurt_rect: ColorRect
var _reticle: Label
var _sel := {"room": "living", "kind": "contortionist", "count": 1, "start": "hunting"}
var _current := {}              ## what's running: {kind:"sim"|"map", key}
var _end_t := -1.0
var _args := {}
var _shot_t := -1.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var f := FileAccess.open(MAP_DIR + "_assets.json", FileAccess.READ)
	if f:
		_assets = JSON.parse_string(f.get_as_text())
	for a in OS.get_cmdline_user_args():
		if a.contains("="):
			_args[a.get_slice("=", 0)] = a.get_slice("=", 1)
	_build_ui()
	if _args.has("sim"):
		_sel["room"] = _args["sim"]
		_sel["kind"] = _args.get("kind", _sel["kind"])
		_sel["count"] = int(_args.get("count", "1"))
		_sel["start"] = _args.get("start", "hunting")
		start_sim()
	elif _args.has("map"):
		start_map(_args["map"])
	else:
		_show_menu()
	if _args.has("snaps"):                     # for checks: frames at moments of a creature's clips, "clip@t,clip@t" into dir "out"
		for x in String(_args["snaps"]).split(","):
			_snaps.append([x.get_slice("@", 0), float(x.get_slice("@", 1)), "%s/%s_%s.png" % [_args.get("out", "."), x.get_slice("@", 0), x.get_slice("@", 1)]])
	elif _args.has("shot"):
		_shot_t = float(_args.get("after", "3"))

# ---------------------------------------------------------------- runs
func _clear() -> void:
	for c in creatures:
		(c as Node).queue_free()
	creatures.clear()
	if map:
		map.queue_free()
		map = null
	if player:
		player.queue_free()
		player = null
	for c in _log_box.get_children():
		c.queue_free()
	_end_t = -1.0
	_banner.text = ""

func _load_doc(file: String) -> Dictionary:
	var f := FileAccess.open(MAP_DIR + file, FileAccess.READ)
	if f == null:
		return {}
	return JSON.parse_string(f.get_as_text())

func _begin(doc: Dictionary) -> void:
	_clear()
	map = PGMap.new()
	map.name = "Map"
	map.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(map)
	map.build(doc, _assets)
	player = PGPlayer.new()
	player.name = "Norah"
	player.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(player)
	player.setup(self)
	player.place(map.spawn_pos, map.spawn_yaw)
	if _args.has("hp"):                        # for checks: start her hurt
		player.hp = float(_args["hp"])
	player.died.connect(_on_player_died)
	running = true
	_menu.visible = false
	_pause.visible = false
	_hud.visible = true
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func start_sim() -> void:
	var m := _load_doc("sim_%s.json" % _sel["room"])
	if m.is_empty():
		return
	_current = {"kind": "sim", "key": _sel["room"]}
	_begin(m["doc"])
	# the creatures start at the far end of the room from her, spread out
	var room: Dictionary = m["doc"].get("room", {"W": 9, "D": 8})
	var W := float(room.get("W", 9)); var D := float(room.get("D", 8))
	var n := int(_sel["count"])
	for i in n:
		var far: float = -sign(map.spawn_pos.z) if abs(map.spawn_pos.z) > 0.5 else 1.0
		var x := randf_range(-W / 2.0 + 1.0, W / 2.0 - 1.0)
		var z: float = far * randf_range(D / 2.0 - 2.5, D / 2.0 - 1.0)
		var p := _free_spot(Vector3(x, 0, z))
		var yaw := atan2(map.spawn_pos.x - p.x, map.spawn_pos.z - p.z)
		if _sel["start"] != "hunting":
			yaw += PI      # unaware ones are placed facing away from her
		spawn(_sel["kind"], p, yaw, _sel["start"])
	say("%s · %d × %s · %s" % [m["name"], n, _kind_label(_sel["kind"]), _sel["start"]])

func start_map(key: String) -> void:
	var m := _load_doc("map_%s.json" % key)
	if m.is_empty():
		return
	_current = {"kind": "map", "key": key}
	_begin(m["doc"])
	for s in map.enemy_spots:
		spawn(PGData.map_kind(s["kind"]), s["pos"], s["yaw"], s["start"] if s["start"] in ["hunting", "wander", "still"] else "wander")
	say(m["name"])

func _free_spot(p: Vector3) -> Vector3:
	var space := get_world_3d().direct_space_state
	for k in 12:
		var q := PhysicsShapeQueryParameters3D.new()
		var sh := SphereShape3D.new()
		sh.radius = 0.5
		q.shape = sh
		q.transform = Transform3D(Basis(), p + Vector3(0, 0.55, 0))
		q.collision_mask = 1
		if space.intersect_shape(q, 1).is_empty():
			return p
		p += Vector3(randf_range(-1, 1), 0, randf_range(-1, 1))
	return p

func spawn(kind: String, pos: Vector3, yaw: float, mode := "hunting") -> PGCreature:
	var c: PGCreature = PGHob.new() if kind == "hob" else PGCreature.new()
	c.name = kind
	c.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(c)
	c.global_position = pos
	c.rotation.y = yaw
	if not c.setup(kind, self, mode):
		c.queue_free()
		return null
	c.level = map.level_of(pos.y + 0.05)
	c.died.connect(_on_creature_died)
	creatures.append(c)
	return c

func _kind_label(k: String) -> String:
	for p in PGData.sim_kinds():
		if p[0] == k:
			return p[1]
	return k

func _on_creature_died(_c) -> void:
	for c in creatures:
		if not c.dead:
			return
	if running and not player.dead:
		_banner.text = "ROOM CLEARED"
		_end_t = 3.0

func _on_player_died() -> void:
	_banner.text = "YOU DIED"
	_end_t = 4.5

# ---------------------------------------------------------------- every frame
var _snaps := []
var _snapping := false
func _process(delta: float) -> void:
	if not _snaps.is_empty() and not _snapping:
		for c in creatures:
			var sn: Array = _snaps[0]
			if c.clip == sn[0] and c.ct >= float(sn[1]):
				_snapping = true
				await RenderingServer.frame_post_draw
				get_viewport().get_texture().get_image().save_png(sn[2])
				print("[snap] ", sn[2])
				_snaps.pop_front()
				_snapping = false
				if _snaps.is_empty():
					get_tree().quit()
				break
	if _shot_t >= 0.0:
		_shot_t -= delta
		if _shot_t < 0.0:
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(_args["shot"])
			get_tree().quit()
	if not running or player == null:
		return
	if _args.has("watch"):
		_watch_cam()
	if _args.has("debug") and Engine.get_process_frames() % 15 == 0 and player and (player.global_position.y < -0.5 or player.grabbed_by):
		print("[dbgp] player %s vel %s floor=%s grabbed=%s" % [player.global_position.snapped(Vector3.ONE * 0.01), player.velocity.snapped(Vector3.ONE * 0.01), player.is_on_floor(), player.grabbed_by != null])
	if _args.has("debug") and Engine.get_process_frames() % 60 == 0:
		for c in creatures:
			var meshes := []
			for mi in c.find_children("*", "MeshInstance3D", true, false):
				if mi.is_visible_in_tree(): meshes.append(String(mi.name))
			var sk: Skeleton3D = c.skel
			var ap: AnimationPlayer = c.anim
			var tr := ""
			if ap and ap.current_animation != "":
				var an := ap.get_animation(ap.current_animation)
				tr = "tracks=%d first=%s pos=%.2f" % [an.get_track_count(), an.track_get_path(1) if an.get_track_count() > 1 else "", ap.current_animation_position]
			print("[dbg2] rot=%.2f aware=%s stagger=%.2f skel_bones=%d bone1=%s %s" % [c.rotation.y, c.aware, c.stagger, sk.get_bone_count() if sk else -1, sk.get_bone_name(1) if sk and sk.get_bone_count() > 1 else "", tr])
			print("[dbg] %s clip=%s t=%.2f node=%s body=%s holder_rot=%s player=%s shown=%d %s" % [c.type, c.clip, c.ct, c.global_position.snapped(Vector3.ONE*0.01), c.body_pos().snapped(Vector3.ONE*0.01), c.holder.rotation_degrees.round(), player.global_position.snapped(Vector3.ONE*0.01), meshes.size(), ",".join(meshes.slice(0, 12))])
	if _end_t > 0.0 and not get_tree().paused:
		_end_t -= delta
		if _end_t <= 0.0:
			_show_results()
	_update_hud()

func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ESCAPE and running:
		if get_tree().paused:
			_resume()
		else:
			get_tree().paused = true
			_pause.visible = true
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if e is InputEventMouseButton and e.pressed and running and not get_tree().paused and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

## For checks: a camera off to the side, framing Norah and the nearest creature.
var _wcam: Camera3D
func _watch_cam() -> void:
	if creatures.is_empty():
		return
	if _wcam == null:
		_wcam = Camera3D.new()
		_wcam.fov = 55
		add_child(_wcam)
	var c: PGCreature = creatures[0]
	var a := player.global_position
	var b := c.body_pos()
	if _args["watch"] == "c":
		a = b
	var mid := (a + b) / 2.0 + Vector3(0, 0.9, 0)
	var ab := b - a
	ab.y = 0
	var side := Vector3(-ab.z, 0, ab.x).normalized() if ab.length() > 0.1 else Vector3.RIGHT
	var dist: float = max(2.5, ab.length() * 0.8 + 1.0)
	_wcam.global_position = mid + side * dist * 0.6 + Vector3(0, dist + 2.5, 0)
	_wcam.look_at(mid, Vector3.UP)
	_wcam.current = true

func _resume() -> void:
	get_tree().paused = false
	_pause.visible = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func on_shot(at: Vector3, loud: float) -> void:
	for c in creatures:
		if not c.dead and c.global_position.distance_to(at) < 20.0 * loud:
			c.alert()
			c.last_seen = at

func interact() -> void:
	var p := player.global_position
	for it in map.pickups:
		if is_instance_valid(it["node"]) and p.distance_to(it["node"].global_position) < 1.2:
			say("Picked up %s" % player.give(it["item"], int(it["qty"])))
			it["node"].queue_free()
			map.pickups.erase(it)
			return
	for c in map.containers:
		if not c["searched"] and Vector2(p.x, p.z).distance_to(Vector2(c["pos"].x, c["pos"].z)) < 1.6:
			c["searched"] = true
			var got := []
			for it in c["items"]:
				got.append(player.give(String(it.get("item", it.get("id", ""))), int(it.get("qty", 1))))
			say("Searched the %s: %s" % [c["name"], ", ".join(got) if not got.is_empty() else "nothing"])
			return
	var d := map.door_near(p)
	if not d.is_empty():
		say(map.toggle_door(d))

# ---------------------------------------------------------------- effects
func blood(at: Vector3) -> void:
	_burst(at, Color(0.45, 0.02, 0.02), 10)

func spark(at: Vector3) -> void:
	_burst(at, Color(0.8, 0.7, 0.5), 5)

func _burst(at: Vector3, col: Color, n: int) -> void:
	var p := CPUParticles3D.new()
	p.emitting = false
	p.one_shot = true
	p.amount = n
	p.lifetime = 0.5
	p.explosiveness = 1.0
	p.initial_velocity_min = 1.0
	p.initial_velocity_max = 3.0
	p.direction = Vector3.UP
	p.spread = 70
	p.gravity = Vector3(0, -9.8, 0)
	var m := SphereMesh.new()
	m.radius = 0.02
	m.height = 0.04
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col
	m.material = mat
	p.mesh = m
	add_child(p)
	p.global_position = at
	p.emitting = true
	get_tree().create_timer(1.0).timeout.connect(p.queue_free)

func flash_hurt(amount: float) -> void:
	if amount <= 0.0:
		return
	_hurt_rect.color.a = clamp(amount / 40.0, 0.15, 0.6)

func say(text: String) -> void:
	if _log_box == null or text == "":
		return
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", 14)
	l.add_theme_color_override("font_color", Color(0.85, 0.82, 0.75))
	_log_box.add_child(l)
	while _log_box.get_child_count() > 6:
		_log_box.get_child(0).free()
	get_tree().create_timer(6.0).timeout.connect(l.queue_free)
	print("[playground] ", text)

# ---------------------------------------------------------------- UI
func _build_ui() -> void:
	_ui = CanvasLayer.new()
	_ui.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(_ui)
	_hud = Control.new()
	_hud.set_anchors_preset(Control.PRESET_FULL_RECT)
	_hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(_hud)
	_hurt_rect = ColorRect.new()
	_hurt_rect.color = Color(0.6, 0, 0, 0)
	_hurt_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_hurt_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud.add_child(_hurt_rect)
	_hp_bar = ProgressBar.new()
	_hp_bar.max_value = 100
	_hp_bar.show_percentage = false
	_hp_bar.position = Vector2(20, 20)
	_hp_bar.size = Vector2(220, 14)
	_hud.add_child(_hp_bar)
	_ammo_label = _label(_hud, Vector2(20, 40), 16)
	_prompt = _label(_hud, Vector2(20, 0), 15)
	_prompt.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_prompt.position = Vector2(-200, -90)
	_prompt.size = Vector2(400, 24)
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_reticle = _label(_hud, Vector2.ZERO, 22)
	_reticle.text = "+"
	_reticle.set_anchors_preset(Control.PRESET_CENTER)
	_reticle.position = Vector2(-6, -14)
	_mash_bar = ProgressBar.new()
	_mash_bar.max_value = 1.0
	_mash_bar.show_percentage = false
	_mash_bar.set_anchors_preset(Control.PRESET_CENTER)
	_mash_bar.position = Vector2(-120, 60)
	_mash_bar.size = Vector2(240, 16)
	_hud.add_child(_mash_bar)
	_banner = _label(_hud, Vector2.ZERO, 40)
	_banner.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_banner.position = Vector2(-300, 120)
	_banner.size = Vector2(600, 60)
	_banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner.add_theme_color_override("font_color", Color(0.9, 0.25, 0.2))
	_log_box = VBoxContainer.new()
	_log_box.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_log_box.position = Vector2(20, -170)
	_log_box.size = Vector2(600, 150)
	_hud.add_child(_log_box)
	_hud.visible = false
	_menu = _panel()
	_pause = _panel()
	_ui.add_child(_menu)
	_ui.add_child(_pause)
	_pause.visible = false

func _label(parent: Control, pos: Vector2, size: int) -> Label:
	var l := Label.new()
	l.position = pos
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", Color(0.9, 0.86, 0.78))
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0))
	l.add_theme_constant_override("outline_size", 4)
	parent.add_child(l)
	return l

func _panel() -> PanelContainer:
	var p := PanelContainer.new()
	p.set_anchors_preset(Control.PRESET_FULL_RECT)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.04, 0.04, 0.05, 0.93)
	p.add_theme_stylebox_override("panel", sb)
	return p

func _clear_panel(p: Control) -> VBoxContainer:
	for c in p.get_children():
		c.queue_free()
	var sc := ScrollContainer.new()
	sc.set_anchors_preset(Control.PRESET_FULL_RECT)
	p.add_child(sc)
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_theme_constant_override("separation", 6)
	var m := MarginContainer.new()
	m.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side in ["left", "right", "top", "bottom"]:
		m.add_theme_constant_override("margin_" + side, 24)
	m.add_child(v)
	sc.add_child(m)
	return v

func _title(v: Control, t: String, size := 26) -> void:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", Color(0.92, 0.85, 0.7))
	v.add_child(l)

func _button(parent: Control, t: String, cb: Callable, on := false) -> Button:
	var b := Button.new()
	b.text = t
	b.toggle_mode = false
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	if on:
		b.add_theme_color_override("font_color", Color(1.0, 0.8, 0.4))
		b.text = "▶ " + t
	b.pressed.connect(cb)
	parent.add_child(b)
	return b

func _show_menu(tab := "sims") -> void:
	running = false
	_hud.visible = false
	_pause.visible = false
	_menu.visible = true
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var v := _clear_panel(_menu)
	_title(v, "CROSSED · COMBAT PLAYGROUND (Godot)", 30)
	var tabs := HBoxContainer.new()
	v.add_child(tabs)
	_button(tabs, "SIMULATIONS", _show_menu.bind("sims"), tab == "sims")
	_button(tabs, "MAPS", _show_menu.bind("maps"), tab == "maps")
	_button(tabs, "CONTROLS", _show_menu.bind("controls"), tab == "controls")
	if tab == "sims":
		_title(v, "Room", 18)
		var grid := GridContainer.new()
		grid.columns = 2
		v.add_child(grid)
		for f in _list("sim_"):
			var m := _load_doc(f)
			var key: String = f.trim_prefix("sim_").trim_suffix(".json")
			_button(grid, "%s — %s" % [m["name"], m.get("desc", "")], _set_sel.bind("room", key), _sel["room"] == key)
		_title(v, "Enemy", 18)
		var g2 := GridContainer.new()
		g2.columns = 3
		v.add_child(g2)
		for k in PGData.sim_kinds():
			var kk: String = k[0]
			_button(g2, k[1], _set_sel.bind("kind", kk), _sel["kind"] == kk)
		_title(v, "How many · how they start", 18)
		var h := HBoxContainer.new()
		v.add_child(h)
		for n in [1, 2, 3, 5, 10]:
			var nn: int = n
			_button(h, str(n), _set_sel.bind("count", nn), _sel["count"] == n)
		for s in [["hunting", "Hunting"], ["wander", "Unaware, wandering"], ["still", "Unaware, standing still"]]:
			var ss: String = s[0]
			_button(h, s[1], _set_sel.bind("start", ss), _sel["start"] == ss)
		_button(v, "START  ·  goal: clear the room", start_sim)
	elif tab == "maps":
		for f in _list("map_"):
			var m2 := _load_doc(f)
			var key2: String = f.trim_prefix("map_").trim_suffix(".json")
			_button(v, "%s — %s" % [m2["name"], String(m2.get("desc", "")).left(110)], start_map.bind(key2))
	else:
		var l := Label.new()
		l.text = "Move WASD · run Shift · crouch C\nAim right mouse · fire left mouse · reload R\nWeapons 1–8 or B · shove / melee V\nDodge Space (vault a broken window: Space beside it)\nFlashlight F · use E (doors, search furniture, pick up)\nGrabbed: mash Space or E to break free\nPause / spawn creatures: Esc"
		l.add_theme_font_size_override("font_size", 18)
		v.add_child(l)

func _list(prefix: String) -> Array:
	var out := []
	var d := DirAccess.open(MAP_DIR)
	if d == null:
		return out
	for f in d.get_files():
		var ff := f.trim_suffix(".remap")
		if ff.begins_with(prefix) and ff.ends_with(".json"):
			out.append(ff)
	out.sort()
	return out

func _show_pause_menu() -> void:
	var v := _clear_panel(_pause)
	_title(v, "PAUSED")
	_button(v, "Resume", _resume)
	_button(v, "Restart", _restart)
	_button(v, "God mode: %s" % ("on" if god else "off"), _toggle_god)
	_button(v, "Back to the menu", _to_menu)
	_title(v, "Spawn in front of her", 18)
	var g := GridContainer.new()
	g.columns = 3
	v.add_child(g)
	for k in PGData.sim_kinds():
		var kk: String = k[0]
		_button(g, k[1], _spawn_front.bind(kk))
	_button(v, "Clear all creatures", _clear_creatures)

func _set_sel(k: String, val) -> void:
	_sel[k] = val
	_show_menu("sims")

func _toggle_god() -> void:
	god = not god
	_show_pause_menu()

func _to_menu() -> void:
	_clear()
	_show_menu()

func _spawn_front(kind: String) -> void:
	var f := Vector3(sin(player.rotation.y), 0, cos(player.rotation.y))
	spawn(kind, _free_spot(player.global_position + f * 6.0), player.rotation.y + PI, "hunting")
	_resume()

func _clear_creatures() -> void:
	for c in creatures:
		c.queue_free()
	creatures.clear()
	_resume()

func _restart() -> void:
	if _current.get("kind") == "sim":
		start_sim()
	elif _current.get("kind") == "map":
		start_map(_current["key"])

func _show_results() -> void:
	running = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var v := _clear_panel(_pause)
	_title(v, _banner.text)
	var killed := 0
	for c in creatures:
		if c.dead:
			killed += 1
	_title(v, "Creatures down: %d / %d · health left: %d" % [killed, creatures.size(), int(max(0.0, player.hp))], 18)
	_button(v, "Again", _restart)
	_button(v, "Back to the menu", _to_menu)
	_pause.visible = true
	get_tree().paused = true

func _update_hud() -> void:
	if _pause.visible and get_tree().paused and running:
		if _pause.get_child_count() == 0 or not _pause.has_meta("built"):
			_show_pause_menu()
			_pause.set_meta("built", true)
		return
	_pause.remove_meta("built")
	_hp_bar.value = player.hp
	var w: Dictionary = PGData.WEAPONS[player.weapon]
	if w["kind"] == "gun":
		_ammo_label.text = "%s  %d | %d" % [w["name"], int(player.mag.get(player.weapon, 0)), int(player.spare.get(String(w["ammo"]), 0))]
	else:
		_ammo_label.text = String(w["name"])
	_mash_bar.visible = player.grabbed_by != null
	_mash_bar.value = player.mash
	_reticle.visible = player.aiming
	_hurt_rect.color.a = max(0.0, _hurt_rect.color.a - get_process_delta_time() * 0.8)
	_prompt.text = "GRABBED · mash Space / E" if player.grabbed_by else _near_prompt()

func _near_prompt() -> String:
	var p := player.global_position
	for it in map.pickups:
		if is_instance_valid(it["node"]) and p.distance_to(it["node"].global_position) < 1.2:
			return "E: pick up %s" % it["item"]
	for c in map.containers:
		if not c["searched"] and Vector2(p.x, p.z).distance_to(Vector2(c["pos"].x, c["pos"].z)) < 1.6:
			return "E: search the %s" % c["name"]
	var d := map.door_near(p)
	if not d.is_empty():
		return "E: %s the door" % ("close" if float(d["target"]) > 0.5 else "open")
	return ""
