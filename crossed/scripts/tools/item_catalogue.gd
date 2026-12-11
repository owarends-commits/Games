extends Node3D
## Item catalogue: every v2 item model (data/items/items_v2.json) laid out on three tables,
## Weapons, Essentials (items and keys) and Story, each item at its real size with a label.
## Controls:
##   Left / Right (A / D)     previous / next item (the camera moves to it)
##   Up / Down (W / S)        previous / next table
##   Enter / Space            examine: the item lifts and you can turn it (drag, or Q / E and R / F)
##   Mouse wheel / + -        zoom
##   Esc / Backspace          back to the overview, or quit from the overview
## Command line, after --:  --shots <folder>  saves an overview and one examine image per item, then quits.

const GROUPS := [
	{"title": "WEAPONS", "cats": ["weapon"]},
	{"title": "ESSENTIALS", "cats": ["item", "key"]},
	{"title": "STORY", "cats": ["story"]},
]
const GAP := 0.08          # metres between items on a table
const ROW_DEPTH := 0.75    # metres between tables
const ROW_MAX := 4.2       # a table longer than this wraps onto the next one

var entries: Array = []    # {key, node, label, group, home: Transform3D, radius}
var rows: Array = []       # [[entry index, ...], ...]
var cur := 0
var examining := false
var spin := Vector2.ZERO   # examine rotation (yaw, pitch) in radians
var zoom := 1.0
var cam: Camera3D
var cam_from: Transform3D
var cam_to: Transform3D
var cam_t := 1.0
var info: Label
var title_lbl: Label
var dragging := false

func _ready() -> void:
	_environment()
	_build()
	_ui()
	cam = Camera3D.new()
	cam.fov = 40
	cam.near = 0.01
	add_child(cam)
	cam.global_transform = _overview_xf()
	cam_to = cam.global_transform
	_select(0, true)
	var args := OS.get_cmdline_user_args()
	var i := args.find("--shots")
	if i >= 0 and i + 1 < args.size(): _shots(args[i + 1])

# ------------------------------------------------------------------ the room
func _environment() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#0c0b0a")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#6d665c")
	env.ambient_light_energy = 0.55
	env.fog_enabled = true
	env.fog_light_color = Color("#0c0b0a")
	env.fog_density = 0.06
	we.environment = env
	add_child(we)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-52, -35, 0)
	key.light_energy = 1.1
	key.light_color = Color("#ffe8c8")
	key.shadow_enabled = true
	add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-20, 150, 0)
	rim.light_energy = 0.45
	rim.light_color = Color("#9fb4d0")
	add_child(rim)

func _table(width: float, z: float, title: String) -> void:
	var top := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(width + 0.3, 0.04, 0.55)
	top.mesh = bm
	var m := StandardMaterial3D.new()
	m.albedo_color = Color("#3a2c20")
	m.roughness = 0.85
	top.material_override = m
	top.position = Vector3(0, -0.02, z)
	add_child(top)
	var cloth := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(width + 0.2, 0.45)
	cloth.mesh = pm
	var cm := StandardMaterial3D.new()
	cm.albedo_color = Color("#23211d")
	cm.roughness = 1.0
	cloth.material_override = cm
	cloth.position = Vector3(0, 0.001, z)
	add_child(cloth)
	var l := Label3D.new()
	l.text = title
	l.font_size = 64
	l.pixel_size = 0.0012
	l.modulate = Color("#c9b48a")
	l.outline_size = 0
	l.rotation_degrees = Vector3(-90, 0, 0)
	l.position = Vector3(-width * 0.5 - 0.1, 0.002, z - 0.24)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	add_child(l)

func _build() -> void:
	var items: Dictionary = ItemModels.db2()["items"]
	var z := 0.0
	for g in GROUPS.size():
		var keys: Array = []
		for k in items:
			if items[k].get("cat", "") in GROUPS[g]["cats"]: keys.append(k)
		var placed: Array = []   # [pivot, label, fsize, key, model, flat] for the table being filled
		var x := 0.0
		var part := 0
		for k in keys:
			var node := ItemModels.build_v2(k)
			var size: Vector3 = node.get_meta("size", Vector3.ONE * 0.1)
			var flat := _lay_flat(size)
			var fsize := (Basis.from_euler(flat) * size).abs()
			var w := maxf(fsize.x, 0.16)
			if x > 0.0 and x + w > ROW_MAX:
				_lay_table(placed, x, z, GROUPS[g]["title"] + ("" if part == 0 else "  (cont.)"), g)
				placed = []; x = 0.0; z += ROW_DEPTH; part += 1
			# lie each item down on its widest footprint: longest side along X, thinnest side up
			var pivot := Node3D.new()
			pivot.name = k
			add_child(pivot)
			pivot.add_child(node)
			node.rotation = flat
			var lbl := Label3D.new()
			lbl.text = items[k].get("name", k)
			lbl.font_size = 40
			lbl.pixel_size = 0.0008
			lbl.width = 260
			lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			lbl.modulate = Color("#e6dccb")
			lbl.rotation_degrees = Vector3(-60, 0, 0)
			add_child(lbl)
			placed.append([pivot, lbl, fsize, k, node, flat, x + w * 0.5])
			x += w + GAP
		_lay_table(placed, x, z, GROUPS[g]["title"] + ("" if part == 0 else "  (cont.)"), g)
		z += ROW_DEPTH * 1.25

## Centres one table's items on X = 0 and records them.
func _lay_table(placed: Array, width: float, z: float, title: String, g: int) -> void:
	width -= GAP
	var row: Array = []
	for p in placed:
		var cx: float = p[6] - width * 0.5
		var fsize: Vector3 = p[2]
		p[0].position = Vector3(cx, fsize.y * 0.5, z)
		p[1].position = Vector3(cx, 0.01, z + maxf(fsize.z * 0.5, 0.03) + 0.06)
		entries.append({"key": p[3], "node": p[0], "model": p[4], "label": p[1], "group": g,
			"home": p[0].transform, "flat": p[5], "radius": p[4].get_meta("radius", 0.1), "size": fsize})
		row.append(entries.size() - 1)
	rows.append(row)
	_table(width, z, title)

## Rotation that puts the model's longest side along X and its thinnest side up.
func _lay_flat(s: Vector3) -> Vector3:
	var a := [s.x, s.y, s.z]
	var thin := a.find(a.min())
	if thin == 0: return Vector3(0, 0, PI / 2)
	if thin == 2: return Vector3(PI / 2, 0, 0) if s.x >= s.y else Vector3(PI / 2, 0, PI / 2)
	return Vector3.ZERO if s.x >= s.z else Vector3(0, PI / 2, 0)

# ------------------------------------------------------------------ text on screen
func _ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	title_lbl = Label.new()
	title_lbl.position = Vector2(24, 18)
	title_lbl.add_theme_font_size_override("font_size", 26)
	title_lbl.add_theme_color_override("font_color", Color("#e9dcc2"))
	layer.add_child(title_lbl)
	info = Label.new()
	info.position = Vector2(24, 56)
	info.size = Vector2(560, 300)
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.add_theme_font_size_override("font_size", 15)
	info.add_theme_color_override("font_color", Color("#b9ad98"))
	layer.add_child(info)
	var help := Label.new()
	help.text = "←/→ item   ↑/↓ table   Enter examine   drag / Q E R F turn   wheel zoom   Esc back"
	help.add_theme_font_size_override("font_size", 13)
	help.add_theme_color_override("font_color", Color("#7d7464"))
	help.anchor_top = 1.0; help.anchor_bottom = 1.0
	help.position = Vector2(24, -34)
	layer.add_child(help)
	help.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 20)

func _show_info() -> void:
	var e: Dictionary = entries[cur]
	var it: Dictionary = ItemModels.db2()["items"][e["key"]]
	title_lbl.text = "%s   %d / %d" % [it.get("name", e["key"]), cur + 1, entries.size()]
	var sz: Array = it.get("size_cm", [])
	var t := "%s  ·  %s" % [GROUPS[e["group"]]["title"].capitalize(), e["key"]]
	if sz.size() == 3: t += "  ·  %.1f × %.1f × %.1f cm" % [sz[0], sz[1], sz[2]]
	if it.has("tris"): t += "  ·  %d tris" % it["tris"]
	t += "\n" + String(it.get("desc", ""))
	if it.has("note"): t += "\n[" + String(it["note"]) + "]"
	info.text = t

# ------------------------------------------------------------------ camera
func _overview_xf() -> Transform3D:
	var zmax: float = entries[-1]["home"].origin.z
	var c := Vector3(0, 0, zmax * 0.5)
	return Transform3D(Basis(), c + Vector3(0, zmax * 1.25 + 1.4, zmax * 0.55 + 0.9)).looking_at(c + Vector3(0, 0, 0.15), Vector3.UP)

func _item_xf(e: Dictionary) -> Transform3D:
	var r: float = clampf(e["radius"], 0.04, 0.7)
	var p: Vector3 = e["node"].global_position
	var d := r * 3.0 / zoom
	if examining:
		return Transform3D(Basis(), p + Vector3(0, 0.12 * d, d)).looking_at(p, Vector3.UP)
	return Transform3D(Basis(), p + Vector3(0, d * 0.85, d * 0.85)).looking_at(p, Vector3.UP)

func _move_cam(to: Transform3D, instant := false) -> void:
	cam_from = cam.global_transform
	cam_to = to
	cam_t = 1.0 if instant else 0.0
	if instant: cam.global_transform = to

func _select(i: int, instant := false) -> void:
	if examining: _set_examine(false)
	cur = wrapi(i, 0, entries.size())
	zoom = 1.0
	for j in entries.size():
		entries[j]["label"].modulate = Color("#ffd98a") if j == cur else Color("#e6dccb")
	_show_info()
	_move_cam(_item_xf(entries[cur]), instant)

func _set_examine(on: bool) -> void:
	var e: Dictionary = entries[cur]
	examining = on
	spin = Vector2.ZERO
	var n: Node3D = e["node"]
	if on:
		n.position = e["home"].origin + Vector3(0, 0.3, 0)
		e["model"].rotation = Vector3(0, 0, 0)
		var pose: Dictionary = ItemModels.db2()["items"][e["key"]].get("pose", {})
		spin = Vector2(deg_to_rad(pose.get("yaw", -30)), deg_to_rad(pose.get("pitch", 18)))
	else:
		n.transform = e["home"]
		e["model"].rotation = e["flat"]
	_move_cam(_item_xf(e))

func _row_col() -> Vector2i:
	for r in rows.size():
		var c: int = rows[r].find(cur)
		if c >= 0: return Vector2i(r, c)
	return Vector2i.ZERO

# ------------------------------------------------------------------ input
func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventKey and ev.pressed:
		match ev.keycode:
			KEY_RIGHT, KEY_D: _select(cur + 1)
			KEY_LEFT, KEY_A: _select(cur - 1)
			KEY_UP, KEY_W, KEY_DOWN, KEY_S:
				var rc := _row_col()
				var nr := wrapi(rc.x + (-1 if ev.keycode in [KEY_UP, KEY_W] else 1), 0, rows.size())
				_select(rows[nr][mini(rc.y, rows[nr].size() - 1)])
			KEY_ENTER, KEY_KP_ENTER, KEY_SPACE: _set_examine(not examining)
			KEY_ESCAPE, KEY_BACKSPACE:
				if examining: _set_examine(false)
				else: get_tree().quit()
			KEY_O: _move_cam(_overview_xf())
			KEY_EQUAL, KEY_KP_ADD: _zoom(1.15)
			KEY_MINUS, KEY_KP_SUBTRACT: _zoom(1 / 1.15)
	elif ev is InputEventMouseButton:
		if ev.button_index == MOUSE_BUTTON_WHEEL_UP and ev.pressed: _zoom(1.1)
		elif ev.button_index == MOUSE_BUTTON_WHEEL_DOWN and ev.pressed: _zoom(1 / 1.1)
		elif ev.button_index == MOUSE_BUTTON_LEFT:
			dragging = ev.pressed
			if ev.pressed and ev.double_click: _set_examine(not examining)
	elif ev is InputEventMouseMotion and dragging and examining:
		spin += Vector2(ev.relative.x, ev.relative.y) * 0.01
	elif ev is InputEventScreenDrag and examining:
		spin += ev.relative * 0.01

func _zoom(f: float) -> void:
	zoom = clampf(zoom * f, 0.4, 4.0)
	_move_cam(_item_xf(entries[cur]))

func _process(dt: float) -> void:
	if examining:
		var turn := Vector2(Input.get_axis("ui_page_up", "ui_page_down"), 0)
		if Input.is_key_pressed(KEY_Q): turn.x -= 1
		if Input.is_key_pressed(KEY_E): turn.x += 1
		if Input.is_key_pressed(KEY_R): turn.y -= 1
		if Input.is_key_pressed(KEY_F): turn.y += 1
		spin += turn * dt * 2.0
		spin.y = clampf(spin.y, -1.5, 1.5)
		entries[cur]["model"].transform.basis = Basis.from_euler(Vector3(spin.y, spin.x, 0))
	if cam_t < 1.0:
		cam_t = minf(1.0, cam_t + dt * 2.5)
		var k := 1.0 - pow(1.0 - cam_t, 3.0)
		cam.global_transform = cam_from.interpolate_with(cam_to, k)

# ------------------------------------------------------------------ preview renders
func _shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	await _frames(4)
	cam.global_transform = _overview_xf()
	title_lbl.text = "CROSSED · item catalogue · %d models" % entries.size()
	info.text = ""
	await _frames(4)
	get_viewport().get_texture().get_image().save_png(dir.path_join("00_overview.png"))
	for i in entries.size():
		_select(i, true)
		_set_examine(true)
		cam.global_transform = _item_xf(entries[i])
		cam_t = 1.0
		entries[i]["model"].transform.basis = Basis.from_euler(Vector3(spin.y, spin.x, 0))
		await _frames(3)
		get_viewport().get_texture().get_image().save_png(dir.path_join("%02d_%s.png" % [i + 1, entries[i]["key"]]))
	get_tree().quit()

func _frames(n: int) -> void:
	for i in n: await get_tree().process_frame
