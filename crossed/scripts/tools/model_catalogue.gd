extends Node3D
## 3D catalogue of every v2 item and map model. Runs in the editor (F6 on scenes/tools/model_catalogue.tscn)
## and as the web build. Lists come from data/items/items_v2.json and assets/map models/index.json.

const ITEMS_JSON := "res://data/items/items_v2.json"
const MAP_JSON := "res://assets/map models/index.json"

var entries: Array = []          # {name, group, path, info, tris, size}
var shown: Array = []            # indices into entries, in tree order
var current := -1
var model: Node3D
var yaw := -35.0
var pitch := 18.0
var dist := 3.0
var target := Vector3.ZERO
var spin := true
var dragging := false

var cam: Camera3D
var tree: Tree
var search: LineEdit
var title_lbl: Label
var group_lbl: Label
var info_lbl: RichTextLabel
var stats_lbl: Label
var count_lbl: Label
var spin_btn: Button
var ground: MeshInstance3D

func _ready() -> void:
	for n in ["HUD"]:
		var a = get_node_or_null("/root/" + n)
		if a and "visible" in a: a.visible = false
	_build_world()
	_load_entries()
	_build_ui()
	_fill_tree("")
	if not shown.is_empty(): _select(shown[0])

# ------------------------------------------------------------------ data
func _load_entries() -> void:
	var it = JSON.parse_string(FileAccess.get_file_as_string(ITEMS_JSON))
	if it:
		for k in it["items"]:
			var d: Dictionary = it["items"][k]
			var sz = d.get("size_cm", [])
			entries.append({"name": d.get("name", k), "group": "Items / " + str(d.get("group", d.get("cat", "misc"))).capitalize(),
				"path": d.get("glb", "res://assets/meshes/items_v2/%s.glb" % k), "info": d.get("desc", ""),
				"note": d.get("note", ""), "tris": int(d.get("tris", 0)), "size": "%.1f x %.1f x %.1f cm" % [sz[0], sz[1], sz[2]] if sz.size() == 3 else "", "key": k})
	var mp = JSON.parse_string(FileAccess.get_file_as_string(MAP_JSON))
	if mp:
		for a in mp["assets"]:
			var sz = a.get("size_m", [])
			var sub: String = a["sub"]
			entries.append({"name": a["key"].replace("_", " ").capitalize(), "group": "Map models / " + sub.replace("/", " / ").replace("_", " ").capitalize(),
				"path": "res://" + a["path"], "info": a.get("note", ""), "note": "", "tris": int(a.get("tris", 0)),
				"size": "%.2f x %.2f x %.2f m" % [sz[0], sz[1], sz[2]] if sz.size() == 3 else "", "key": a["key"]})

# ------------------------------------------------------------------ 3D
func _build_world() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.16, 0.155, 0.15)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.62, 0.66)
	env.ambient_light_energy = 0.8
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-50, -35, 0); sun.light_energy = 1.1; add_child(sun)
	var fill := DirectionalLight3D.new(); fill.rotation_degrees = Vector3(-20, 150, 0); fill.light_energy = 0.35; add_child(fill)
	ground = MeshInstance3D.new()
	var pm := PlaneMesh.new(); pm.size = Vector2(1, 1); ground.mesh = pm
	var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.24, 0.23, 0.22); ground.material_override = gm
	add_child(ground)
	cam = Camera3D.new(); cam.near = 0.002; cam.far = 2000.0; cam.fov = 40; add_child(cam); cam.current = true

func _select(i: int) -> void:
	current = i
	if model: model.queue_free(); model = null
	var e: Dictionary = entries[i]
	var ps = load(e["path"])
	if ps is PackedScene:
		model = ps.instantiate(); add_child(model)
		var box := _aabb(model)
		var c := box.get_center()
		var big: float = max(box.size.x, max(box.size.y, box.size.z))
		big = max(big, 0.02)
		target = Vector3(c.x, c.y - big * 0.18, c.z)
		dist = big * 2.6
		ground.position = Vector3(c.x, box.position.y - 0.0005 * big, c.z)
		ground.scale = Vector3.ONE * big * 3.0
	title_lbl.text = e["name"]
	group_lbl.text = e["group"]
	var txt: String = e["info"]
	if e["note"] != "": txt += "\n[color=#9a958c]" + e["note"] + "[/color]"
	info_lbl.text = txt
	stats_lbl.text = "%s    %d triangles    %s" % [e["size"], e["tris"], e["key"]]
	_update_cam()

func _aabb(n: Node) -> AABB:
	var out := AABB(); var first := true
	for m in n.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = (m as MeshInstance3D).global_transform * (m as MeshInstance3D).get_aabb()
		if first: out = b; first = false
		else: out = out.merge(b)
	return out

func _process(delta: float) -> void:
	if spin and not dragging: yaw += 18.0 * delta; _update_cam()

func _update_cam() -> void:
	var r := deg_to_rad(yaw); var p := deg_to_rad(pitch)
	cam.position = target + Vector3(sin(r) * cos(p), sin(p), cos(r) * cos(p)) * dist
	cam.look_at(target)

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton:
		if ev.button_index == MOUSE_BUTTON_LEFT: dragging = ev.pressed
		elif ev.button_index == MOUSE_BUTTON_WHEEL_UP and ev.pressed: dist *= 0.9; _update_cam()
		elif ev.button_index == MOUSE_BUTTON_WHEEL_DOWN and ev.pressed: dist *= 1.1; _update_cam()
	elif ev is InputEventMouseMotion and dragging:
		yaw -= ev.relative.x * 0.4; pitch = clamp(pitch + ev.relative.y * 0.3, -10.0, 85.0); _update_cam()
	elif ev is InputEventScreenDrag:
		yaw -= ev.relative.x * 0.4; pitch = clamp(pitch + ev.relative.y * 0.3, -10.0, 85.0); _update_cam()
	elif ev is InputEventMagnifyGesture:
		dist /= ev.factor; _update_cam()
	elif ev is InputEventKey and ev.pressed:
		if ev.keycode == KEY_DOWN or ev.keycode == KEY_RIGHT: _step(1)
		elif ev.keycode == KEY_UP or ev.keycode == KEY_LEFT: _step(-1)
		elif ev.keycode == KEY_SPACE: _toggle_spin()

func _step(d: int) -> void:
	if shown.is_empty(): return
	var k := shown.find(current)
	k = clamp(k + d, 0, shown.size() - 1)
	_select(shown[k]); _highlight(shown[k])

func _toggle_spin() -> void:
	spin = not spin; spin_btn.text = "Spin: on" if spin else "Spin: off"

# ------------------------------------------------------------------ UI
func _build_ui() -> void:
	var cl := CanvasLayer.new(); add_child(cl)
	var th := Theme.new()
	th.default_font_size = 13
	var panel_sb := StyleBoxFlat.new(); panel_sb.bg_color = Color(0.08, 0.075, 0.07, 0.92); panel_sb.border_color = Color(0.42, 0.18, 0.14)
	panel_sb.set_border_width_all(1); panel_sb.set_content_margin_all(8)
	th.set_stylebox("panel", "PanelContainer", panel_sb)
	th.set_color("font_color", "Label", Color(0.88, 0.85, 0.78))
	th.set_color("font_color", "Tree", Color(0.82, 0.8, 0.74))
	var tb := StyleBoxFlat.new(); tb.bg_color = Color(0.05, 0.05, 0.05, 0.6); th.set_stylebox("panel", "Tree", tb)
	var sel := StyleBoxFlat.new(); sel.bg_color = Color(0.5, 0.16, 0.12); th.set_stylebox("selected", "Tree", sel); th.set_stylebox("selected_focus", "Tree", sel)

	var left := PanelContainer.new(); left.theme = th
	left.anchor_bottom = 1.0; left.offset_right = 300; left.offset_left = 0; left.offset_top = 0
	cl.add_child(left)
	var v := VBoxContainer.new(); left.add_child(v)
	var hdr := Label.new(); hdr.text = "CROSSED  ·  MODEL CATALOGUE"; hdr.add_theme_color_override("font_color", Color(0.86, 0.3, 0.22)); hdr.add_theme_font_size_override("font_size", 15); v.add_child(hdr)
	count_lbl = Label.new(); count_lbl.add_theme_color_override("font_color", Color(0.6, 0.58, 0.54)); v.add_child(count_lbl)
	search = LineEdit.new(); search.placeholder_text = "Search (e.g. car, door, pill)"; search.clear_button_enabled = true
	search.text_changed.connect(func(t): _fill_tree(t)); v.add_child(search)
	tree = Tree.new(); tree.hide_root = true; tree.size_flags_vertical = Control.SIZE_EXPAND_FILL
	tree.item_selected.connect(func():
		var m = tree.get_selected().get_metadata(0)
		if m != null and int(m) != current: _select(int(m)))
	v.add_child(tree)

	var card := PanelContainer.new(); card.theme = th
	card.anchor_left = 0.0; card.anchor_right = 1.0; card.anchor_top = 1.0; card.anchor_bottom = 1.0
	card.offset_left = 310; card.offset_right = -10; card.offset_top = -150; card.offset_bottom = -10
	cl.add_child(card)
	var cv := VBoxContainer.new(); card.add_child(cv)
	var top := HBoxContainer.new(); cv.add_child(top)
	title_lbl = Label.new(); title_lbl.add_theme_font_size_override("font_size", 20); title_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL; top.add_child(title_lbl)
	for b in [["<", -1], [">", 1]]:
		var bt := Button.new(); bt.text = b[0]; var d: int = b[1]; bt.pressed.connect(func(): _step(d)); top.add_child(bt)
	spin_btn = Button.new(); spin_btn.text = "Spin: on"; spin_btn.pressed.connect(_toggle_spin); top.add_child(spin_btn)
	group_lbl = Label.new(); group_lbl.add_theme_color_override("font_color", Color(0.86, 0.3, 0.22)); cv.add_child(group_lbl)
	info_lbl = RichTextLabel.new(); info_lbl.bbcode_enabled = true; info_lbl.fit_content = false; info_lbl.size_flags_vertical = Control.SIZE_EXPAND_FILL
	info_lbl.add_theme_color_override("default_color", Color(0.82, 0.8, 0.74)); info_lbl.add_theme_font_size_override("normal_font_size", 13); cv.add_child(info_lbl)
	stats_lbl = Label.new(); stats_lbl.add_theme_color_override("font_color", Color(0.6, 0.58, 0.54)); cv.add_child(stats_lbl)
	var help := Label.new(); help.theme = th; help.text = "Drag to orbit · wheel or pinch to zoom · arrow keys to step · space to spin"
	help.add_theme_color_override("font_color", Color(0.6, 0.58, 0.54)); help.position = Vector2(312, 8); cl.add_child(help)

func _fill_tree(q: String) -> void:
	q = q.strip_edges().to_lower()
	tree.clear(); shown.clear()
	var root := tree.create_item()
	var groups := {}
	for i in entries.size():
		var e: Dictionary = entries[i]
		if q != "" and not (e["name"].to_lower().contains(q) or e["group"].to_lower().contains(q) or e["key"].contains(q)): continue
		var parent: TreeItem = root
		var path := ""
		for part in e["group"].split(" / "):
			path += "/" + part
			if not groups.has(path):
				var g := tree.create_item(parent); g.set_text(0, part); g.set_selectable(0, false)
				g.collapsed = q == "" and path.count("/") > 1
				groups[path] = g
			parent = groups[path]
		var it := tree.create_item(parent); it.set_text(0, e["name"]); it.set_metadata(0, i)
		shown.append(i)
	count_lbl.text = "%d models shown of %d" % [shown.size(), entries.size()]
	if current >= 0: _highlight(current)

func _highlight(i: int) -> void:
	var it := tree.get_root()
	while it:
		if it.get_metadata(0) != null and int(it.get_metadata(0)) == i:
			var p := it.get_parent()
			while p: p.collapsed = false; p = p.get_parent()
			it.select(0); tree.scroll_to_item(it); return
		it = it.get_next_in_tree()
