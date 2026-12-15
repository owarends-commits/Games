class_name PillView
extends Node3D
## The pill bottle, close up. "Use" on the bottle in Supplies lifts it out of its cell, clicks the cap open,
## then turns the open mouth to the camera so the pills inside fill most of the screen.
## Hover a pill for its name and what it does; click it to take it. Exit (or Esc) plays it all backwards.
##
##   open(from_model)  from_model: the bottle's model in the grid, so the bottle starts exactly where it sits.
##   hover(pos) / click(pos) / close()   driven by the inventory while `active`.
## Pills come from inv.bottle()["pills"]; each type's look is a part of its own model (cfg.pills[id].part).

signal taken(id: String)          # the inventory applies the pill and answers with take_result()
signal closed

const T_RISE := 0.35              # lifting out of the cell
const T_CAP := 0.6                # the cap clicking open (or shut): a medium pace
const T_FACE := 0.55              # turning the mouth to the camera and coming up to fill the screen
const OPEN_DIST := 0.2            # how far in front of the camera the open bottle sits
const FILL := 0.62                # how much of the screen's height the open mouth fills
const TOP_RING := 0.0085          # how far from the middle the top layer (one of each kind) lies
const SPREAD := 0.55             # below 1 pushes the pile out toward the glass
const MAX_PILL := 0.021           # longest a pill is drawn inside the bottle (it is 3.1 cm across)
const CAP_OPEN_DEG := 118.0       # how far the hinged cap flips back

var inv: InventoryModel
var cam: Camera3D
var active := false
var busy := false                 # animating: input waits
var bottle: Node3D
var cap: Node3D
var inside: Node3D
var pills: Array = []             # {node, id, rest: Vector3, r: float}
var hover_i := -1
var start_xf: Transform3D
var src_model: Node3D
var ui: Control
var tip: PanelContainer
var tip_name: Label
var tip_text: Label
var note: Label
var exit_btn: Button
var click_player: AudioStreamPlayer
var dim: MeshInstance3D
var dim_mat: StandardMaterial3D

func setup(model: InventoryModel, camera: Camera3D, layer: CanvasLayer) -> void:
	inv = model
	cam = camera
	visible = false
	ui = Control.new()
	ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.visible = false
	layer.add_child(ui)
	tip = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.07, 0.07, 0.05, 0.92)
	sb.border_color = Color("#8a7a55")
	sb.set_border_width_all(1)
	sb.set_content_margin_all(6)
	tip.add_theme_stylebox_override("panel", sb)
	tip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 1)
	tip.add_child(vb)
	tip_name = Label.new()
	tip_name.add_theme_font_size_override("font_size", 14)
	tip_name.add_theme_color_override("font_color", Color("#f0e2bd"))
	vb.add_child(tip_name)
	tip_text = Label.new()
	tip_text.add_theme_font_size_override("font_size", 12)
	tip_text.add_theme_color_override("font_color", Color("#c9bfa8"))
	vb.add_child(tip_text)
	tip.visible = false
	ui.add_child(tip)
	note = Label.new()
	note.add_theme_font_size_override("font_size", 13)
	note.add_theme_color_override("font_color", Color("#d9cfb5"))
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(note)
	exit_btn = Button.new()
	exit_btn.text = "Exit"
	exit_btn.custom_minimum_size = Vector2(96, 30)
	exit_btn.pressed.connect(close)
	ui.add_child(exit_btn)
	# a dark veil behind the open bottle so the bag and book fall back
	dim = MeshInstance3D.new()
	var dq := QuadMesh.new()
	dq.size = Vector2(4, 3)
	dim.mesh = dq
	dim_mat = StandardMaterial3D.new()
	dim_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dim_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dim_mat.albedo_color = Color(0, 0, 0, 0)
	dim.material_override = dim_mat
	dim.position = Vector3(0, 0, -1.4)
	add_child(dim)
	click_player = AudioStreamPlayer.new()
	click_player.stream = _click_sound()
	click_player.volume_db = -6.0
	add_child(click_player)

## A short plastic click, made here (no sound files).
func _click_sound() -> AudioStreamWAV:
	var rate := 22050
	var n := int(rate * 0.045)
	var data := PackedByteArray()
	data.resize(n * 2)
	var rng := RandomNumberGenerator.new()
	rng.seed = 9
	for i in n:
		var t := float(i) / rate
		var env := exp(-t * 160.0)
		var v := (rng.randf_range(-1.0, 1.0) * 0.6 + sin(t * TAU * 2400.0) * 0.4) * env
		data.encode_s16(i * 2, int(clampf(v, -1.0, 1.0) * 26000.0))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = rate
	w.data = data
	return w

# ------------------------------------------------------------------ building
func _build_bottle() -> void:
	if bottle: bottle.queue_free()
	bottle = ItemModels.build_v2("medicine")
	add_child(bottle)
	var parts := bottle.get_node("Parts")
	for mi in parts.find_children("*", "MeshInstance3D", true, false):
		var n := String(mi.name)
		if n.begins_with("Pill"): mi.queue_free()           # the model's own three pills: we fill it ourselves
	for m in bottle.get_meta("materials", []):
		(m as ShaderMaterial).set_shader_parameter("snap_resolution", Vector2(1920, 1440))
	# the cap on a hinge at the rim, so it flips back
	var cap_mi: MeshInstance3D = parts.find_child("Cap", true, false)
	cap = Node3D.new()
	cap.name = "CapHinge"
	cap.position = Vector3(0.019, 0.0195, 0)
	bottle.add_child(cap)
	if cap_mi:
		cap_mi.get_parent().remove_child(cap_mi)
		cap.add_child(cap_mi)
		cap_mi.transform = Transform3D(Basis.IDENTITY, -cap.position)   # the model's parts sit at the bottle's origin
	inside = Node3D.new()
	inside.name = "Inside"
	inside.position = Vector3(0, -0.0355, 0)
	bottle.add_child(inside)

## One pill of a type: its model with only the part that is a single pill, centred on that pill.
func _pill(id: String) -> Node3D:
	var p: Dictionary = inv.cfg["pills"][id]
	var key: String = String(p["model"]).get_file().get_basename()
	var m := ItemModels.build_v2(key)
	for mat in m.get_meta("materials", []):
		(mat as ShaderMaterial).set_shader_parameter("snap_resolution", Vector2(1920, 1440))
	var parts := m.get_node("Parts")
	var want: String = p.get("part", "")
	var box := AABB()
	var first := true
	for mi in parts.find_children("*", "MeshInstance3D", true, false):
		var mm := mi as MeshInstance3D
		if want != "" and not String(mm.name).begins_with(want):
			mm.queue_free()
			continue
		var bb := mm.transform * mm.get_aabb()
		box = bb if first else box.merge(bb)
		first = false
	parts.position = -box.get_center()
	m.set_meta("size", box.size)
	return m

## Lays the bottle's pills in a loose pile: a different arrangement each time it is opened.
func _fill() -> void:
	for c in inside.get_children(): c.queue_free()
	pills.clear()
	var b := inv.bottle()
	var list: Array = []
	for id in b.get("pills", {}):
		for k in int(b["pills"][id]): list.append(id)
	var rng := RandomNumberGenerator.new()
	rng.randomize()
	list.shuffle()
	# rule: one of every kind in the bottle lies on top of the pile, each in its own spot, so the player can reach it
	var kinds: Array = []
	for id in list:
		if not kinds.has(id): kinds.append(id)
	for id in kinds: list.erase(id)             # erase() drops one of that kind from the pile...
	var below := list.size()
	list.append_array(kinds)                      # ...and it goes on top instead
	var ring0 := rng.randf() * TAU
	var y := 0.0
	for i in list.size():
		var id: String = list[i]
		var n := _pill(id)
		var size: Vector3 = n.get_meta("size")
		var holder := Node3D.new()
		holder.add_child(n)
		inside.add_child(holder)
		# a pill longer than the bottle is wide is shown smaller, lying down, so it never hides the rest
		var biggest := maxf(size.y, maxf(size.x, size.z))
		if biggest > MAX_PILL:
			var k := MAX_PILL / biggest
			n.scale = Vector3.ONE * k
			size *= k
		if size.y > maxf(size.x, size.z):
			n.rotation = Vector3(0, 0, PI * 0.5)        # lay a standing capsule on its side
			size = Vector3(size.y, size.x, size.z)
		var long := maxf(size.x, size.z)
		var reach := maxf(0.0, 0.0148 - long * 0.5)
		if i < below:
			# the pile underneath: spread out toward the glass (SPREAD), settling only a little higher each time
			var a := rng.randf() * TAU
			var r := pow(rng.randf(), SPREAD) * reach
			holder.rotation = Vector3(deg_to_rad(rng.randf_range(-18, 18)), rng.randf() * TAU, deg_to_rad(rng.randf_range(-18, 18)))
			holder.position = Vector3(cos(a) * r, y + size.y * 0.5, sin(a) * r)
			y += size.y * rng.randf_range(0.2, 0.4)
		else:
			# the top layer: one of each kind, evenly round the bottle and lying nearly flat so none hides another
			var k := i - below
			var n_top := list.size() - below
			var a := ring0 + TAU * k / n_top
			var r := TOP_RING if n_top > 1 else 0.0
			# lie along the ring (long side tangent to the glass), so even the big capsule leaves the middle clear
			var along := -a + (0.0 if size.x >= size.z else PI * 0.5)
			holder.rotation = Vector3(deg_to_rad(rng.randf_range(-6, 6)), along, deg_to_rad(rng.randf_range(-6, 6)))
			holder.position = Vector3(cos(a) * r, y + 0.006 + size.y * 0.5, sin(a) * r)
		pills.append({"node": holder, "id": id, "rest": holder.position, "r": long * 0.5, "top": i >= below})

# ------------------------------------------------------------------ poses (camera space)
func _risen() -> Transform3D:
	var s := start_xf.basis.get_scale().x
	return Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * s * 1.25), start_xf.origin + Vector3(0, 0.012, 0.02))

func _faced() -> Transform3D:
	var h := 2.0 * OPEN_DIST * tan(deg_to_rad(cam.fov) * 0.5)
	var s := FILL * h / 0.0344
	# mouth to the camera: the bottle's up (+Y) turned to face it (+Z in camera space), a little high so Exit fits below
	dim.position = Vector3(0, 0, -OPEN_DIST - 0.06 * s - 0.01)    # just behind the bottle's base, in front of the bag and book
	return Transform3D(Basis(Vector3.RIGHT, PI * 0.5).scaled(Vector3.ONE * s), Vector3(0, h * 0.06, -OPEN_DIST - 0.0195 * s))

# ------------------------------------------------------------------ open and close
func open(from_model: Node3D) -> void:
	if active: return
	active = true
	busy = true
	src_model = from_model
	_build_bottle()
	_fill()
	start_xf = cam.global_transform.affine_inverse() * from_model.global_transform
	bottle.transform = start_xf
	cap.rotation = Vector3.ZERO
	visible = true
	if src_model: src_model.visible = false
	note.text = ""
	ui.visible = true
	exit_btn.visible = false
	tip.visible = false
	var tw := create_tween()
	tw.tween_property(bottle, "transform", _risen(), T_RISE).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_callback(func(): click_player.play())
	tw.tween_property(cap, "rotation:z", -deg_to_rad(CAP_OPEN_DEG), T_CAP).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(bottle, "transform", _faced(), T_FACE).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	tw.parallel().tween_property(dim_mat, "albedo_color:a", 0.72, T_FACE)
	tw.parallel().tween_property(cap, "scale", Vector3.ONE * 0.001, T_FACE * 0.5)   # the cap drops out of sight behind the bottle
	tw.tween_callback(_opened)

func _opened() -> void:
	busy = false
	_place_ui()
	exit_btn.visible = true
	if pills.is_empty(): note.text = "Empty."

func close() -> void:
	if not active or busy: return
	busy = true
	exit_btn.visible = false
	tip.visible = false
	_set_hover(-1)
	note.text = ""
	var tw := create_tween()
	tw.tween_property(bottle, "transform", _risen(), T_FACE).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	tw.parallel().tween_property(dim_mat, "albedo_color:a", 0.0, T_FACE)
	tw.parallel().tween_property(cap, "scale", Vector3.ONE, T_FACE * 0.5).set_delay(T_FACE * 0.5)
	tw.tween_property(cap, "rotation:z", 0.0, T_CAP).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	tw.tween_callback(func(): click_player.play())
	tw.tween_property(bottle, "transform", start_xf, T_RISE).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	tw.tween_callback(_closed)

func _closed() -> void:
	busy = false
	active = false
	visible = false
	ui.visible = false
	if src_model and is_instance_valid(src_model): src_model.visible = true
	if bottle: bottle.queue_free()
	bottle = null
	pills.clear()
	closed.emit()

func _place_ui() -> void:
	var vp := get_viewport().get_visible_rect().size
	# Exit right under the bottle: find the bottom of the open mouth on screen
	var low := cam.unproject_position(bottle.global_transform * Vector3(0, 0.0195, 0.0172))
	var bottom := maxf(low.y, cam.unproject_position(bottle.global_transform * Vector3(0, 0.0195, -0.0172)).y)
	exit_btn.position = Vector2(vp.x * 0.5 - exit_btn.custom_minimum_size.x * 0.5, minf(bottom + 22.0, vp.y - 40.0))
	note.position = Vector2(vp.x * 0.5 - 200.0, exit_btn.position.y - 22.0)
	note.size = Vector2(400.0, 20.0)

# ------------------------------------------------------------------ choosing a pill
func _pick(pos: Vector2) -> int:
	var best := -1
	var best_y := -INF   # a score: top-layer pills beat the pile, and among them the nearest centre wins
	for i in pills.size():
		var p: Dictionary = pills[i]
		var node: Node3D = p["node"]
		if not is_instance_valid(node): continue
		var c := cam.unproject_position(node.global_position)
		var edge := cam.unproject_position(node.global_position + cam.global_transform.basis.x * (p["r"] as float) * bottle.global_transform.basis.get_scale().x)
		var rad := maxf(10.0, c.distance_to(edge))
		var d := c.distance_to(pos)
		if d > rad: continue
		var score: float = (1000.0 - d) if p.get("top", false) else node.position.y
		if score > best_y:
			best = i
			best_y = score
	return best

func hover(pos: Vector2) -> void:
	if not active or busy: return
	_set_hover(_pick(pos))
	if hover_i >= 0:
		var p: Dictionary = inv.cfg["pills"][pills[hover_i]["id"]]
		tip_name.text = p["name"]
		tip_text.text = p["hover"]
		tip.visible = true
		tip.reset_size()
		var vp := get_viewport().get_visible_rect().size
		tip.position = Vector2(minf(pos.x + 16.0, vp.x - tip.size.x - 4.0), minf(pos.y + 18.0, vp.y - tip.size.y - 4.0))
	else:
		tip.visible = false

func _set_hover(i: int) -> void:
	if i == hover_i: return
	if hover_i >= 0 and hover_i < pills.size() and is_instance_valid(pills[hover_i]["node"]):
		var o: Node3D = pills[hover_i]["node"]
		o.scale = Vector3.ONE
		o.position = pills[hover_i]["rest"]
	hover_i = i
	if i >= 0:
		var n: Node3D = pills[i]["node"]
		n.scale = Vector3.ONE * 1.12                  # lifts a little toward you
		n.position = pills[i]["rest"] + Vector3(0, 0.004, 0)

func click(pos: Vector2) -> void:
	if not active or busy: return
	var i := _pick(pos)
	if i < 0: return
	taken.emit(pills[i]["id"])

## The inventory's answer to `taken`: ok (the pill was swallowed) and a line to show under the bottle.
func take_result(id: String, ok: bool, msg: String) -> void:
	note.text = msg
	if not ok: return
	var i := -1
	for k in pills.size():
		if pills[k]["id"] == id and (i < 0 or k == hover_i): i = k
	if i < 0: return
	var n: Node3D = pills[i]["node"]
	_set_hover(-1)
	pills.remove_at(i)
	tip.visible = false
	var tw := create_tween().set_parallel()
	tw.tween_property(n, "position", n.position + Vector3(0, 0.05, 0), 0.25).set_ease(Tween.EASE_IN)
	tw.tween_property(n, "scale", Vector3.ONE * 0.01, 0.25)
	tw.chain().tween_callback(n.queue_free)
