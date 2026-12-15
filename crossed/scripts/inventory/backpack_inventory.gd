extends Node3D
## The backpack inventory in 3D, built from the browser prototype (tools/inventory_prototype).
##   The bag: drag the buckle flap up (Supplies), the zipper pull across (Crafting Kit) or the front pocket
##   open to the right (Keepsakes). Let go part way and it snaps open or shut. Each pocket shows only a dark inside.
##   The book: three pages, one per pocket. Turn them with the arrow keys or by dragging a page's bottom corner.
##   Supplies: a 6 x 4 grid plus a locked BAG row. Click an item to pick it up, click to put it down
##   (it stacks or swaps where it can), R / right click / mouse wheel turn it, Esc puts it back.
##   Inspect (beside the grid) and Examine: drag to turn the model any way, double-click or F flips it,
##   Q / E turn, W / S tilt.
## Rules and data: InventoryModel and data/inventory/backpack_inventory.json. The bag: BackpackMesh.
## debug_keys (the test scene turns it on): 1-9 add bench items, K keepsake, H hit, C chapter, U bigger pack, Backspace reset.

@export var debug_keys := false

const CELL := 0.046                 # metres per grid cell
const PAGE := Vector2(0.56, 0.44)   # one page of the book
const NAMES := ["1 · SUPPLIES", "2 · CRAFTING KIT", "3 · KEEPSAKES"]
## Seconds a click takes to work each closure, as a hand would: unbuckle and lift, run the zip, pop the snap.
const HAND_TIME := [1.6, 1.0, 0.8]
const ICON_LIGHT := Color("#e6dccb")

var inv := InventoryModel.new()
var cam: Camera3D
var bag: Node3D
var parts: Dictionary
var book: Node3D
var pages: Array = []          # page pivots (hinged along the book's top edge; rotate X to flip a page up)
var page_shade: MeshInstance3D   # soft shadow the lifting page casts on the one below
var page_panels: Array = []
var page := 0                  # the page showing
var pocket := -1               # the open pocket, -1 when the bag is shut
var closures := []             # {v, target, vel, drag}
var bag_home := Vector3(0, 0.22, 0)
var bag_side := Vector3(-0.265, 0.19, 0)
var bag_home_s := 1.0             # the bag's scale shut / beside the book; both shrink to fit a long arm on a strap
var bag_side_s := 0.72
const BAG_YAW := 14.0             # degrees the bag turns, front toward the right, when it stands beside the open book (shut it faces forward)
const BAG_HOME_S := 1.08
const REVEAL_AT := 0.5            # how far through a clicked pouch's opening its page starts to appear
const BAG_MOVE_OPEN := 0.65       # seconds the bag takes to slide, shrink and turn beside the book
const BAG_MOVE_CLOSE := 0.6       # and back to the middle
const PAGE_TURN_TIME := 0.34      # seconds for a page to flip up (or back down) out of the way          # shut, the bag is centred and a little closer
const BOOT_BOTTOM := -0.45        # the bottom of the bag's side boots, in the bag's own frame (its body runs 0 to -0.44)
const HANG_TOP := 0.06            # a strapped long arm hangs muzzle / head down: its top end sits this high
const BAG_OPEN_S := 0.74          # the bag's scale beside the open book (it is 1.0 shut)
const BAG_OPEN_Z := -0.2          # how far behind the book the open bag stands
const BAG_OPEN_X := -0.33         # and its place: just left of the book, the pair centred on screen
const BOOK_X := 0.17              # the book's centre

# supplies page
var grid_root: Node3D
var cell_nodes: Dictionary = {}
var item_nodes: Dictionary = {}   # uid -> Node3D
var hl_root: Node3D
var sel := -1
var carry: Dictionary = {}        # {it: item copy, from: {x,y,rot}, node: Node3D}
var drop_arm := -1
var pedestal: Node3D
var ped_model: Node3D
var ped_q := Quaternion.IDENTITY
var ped_touched := false
const KIT_N := 3                  # input squares on the crafting kit
const KC := 0.064                 # a crafting-grid cell, metres
const KIT_OUT := Vector3(0.2, 0.024, 0.004)
const SIDE_SLOT := Vector2(0.132, 0.058)   # the two strap slots under the grid, metres
var side_root: Node3D
var side_press := -1              # the side slot a press started on
var side_hold := -1
var side_drag_px := Vector2.ZERO
var side_incoming: Dictionary = {}   # a long arm picked up while both straps were full               # a side item lifted to move to the other side
var kit_grid: Array = ["", "", ""]   # what lies in each of the three input squares
var kit_models: Node3D
var kit_ghost: Node3D
var kit_drag := {}                # {id, from (-1 = the parts tray, -2 = the output, else a grid cell), node, p0, moved}
var _ghost_shader: Shader
var keep_ped: Node3D

# examine
var exam: Node3D
var exam_model: Node3D
var exam_q := Quaternion.IDENTITY
var examining := false
var pill_view: PillView
var dampened := false              # Uncle Eli's: set when one is taken (placeholder: no amounts or duration yet)

# pointer
var drag_handle := ""
var drag_start := Vector2.ZERO
var drag_v0 := 0.0
var drag_moved := false
var drag_last_t := 0.0
var turning := ""                 # "ped" | "exam" | "keep" while dragging a model
var page_drag := {}               # {dir, x0}
var last_pose := Vector3(-9, -9, -9)
var turn_anim := {}               # {from, to, t}

# 2D
var ui: CanvasLayer
var hud_title: Label
var hud_cap: ProgressBar
var hud_cap_txt: Label
var hud_cond: Label
var hud_msg: Label
var hud_hint: Label
var detail: VBoxContainer
var kit_ui: Control
var keep_ui: Control
var exam_ui: Control
var keep_sel := ""
var note_page := 0
var photo_back := false

func _ready() -> void:
	_world()
	_cursors()
	bag = BackpackMesh.build()
	add_child(bag)
	bag.position = bag_home
	bag.scale = Vector3.ONE * BAG_HOME_S
	bag.rotation.y = 0.0
	parts = bag.get_meta("parts")
	for i in 3: closures.append({"v": 0.0, "target": 0.0, "vel": 0.0, "drag": false})
	_book()
	_exam()
	_ui()
	pill_view = PillView.new()
	pill_view.name = "PillView"
	cam.add_child(pill_view)
	pill_view.setup(inv, cam, ui)
	pill_view.taken.connect(_take_pill)
	pill_view.closed.connect(func():
		if ped_model: ped_model.visible = true
		_hud())
	inv.changed.connect(_refresh)
	_refresh()
	_prewarm()
	_msg("Drag the buckle flap up, the zipper across, or the front pocket open.")
	var args := OS.get_cmdline_user_args()
	var i := args.find("--shots")
	if i >= 0 and i + 1 < args.size(): _shots(args[i + 1])
	if args.has("--selftest"): _selftest()
	if args.has("--perf"): _perf()

## Things on the pages, on the straps and in the grid lie flat or hang in the bag's shadow already:
## they don't need to cast their own, which halves their draw calls.
func _no_shadows(n: Node) -> void:
	if n is GeometryInstance3D: (n as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for c in n.get_children(): _no_shadows(c)

## Draws the book once, tiny and out of sight behind the bag, so its shaders compile at load
## and not as a stutter the first time a pocket opens.
func _prewarm() -> void:
	var keep_pos := book.position
	var keep_s := book.scale
	book.visible = true
	book.scale = Vector3.ONE * 0.02
	book.position = Vector3(0, 0.2, -0.3)
	for k in 3: pages[k].visible = true
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	book.position = keep_pos
	book.scale = keep_s
	if pocket < 0: book.visible = false
	_show_pages()

# ================================================================== the hand cursor
## A small pale hand (tools/build_hand_cursor.py, skinned from Norah's hand texture): it points, opens over
## something you can take hold of, and closes while you drag.
const CURSORS := {
	Input.CURSOR_ARROW: ["res://assets/textures/inventory/cursor_point.png", Vector2(10, 1)],
	Input.CURSOR_POINTING_HAND: ["res://assets/textures/inventory/cursor_open.png", Vector2(10, 3)],
	Input.CURSOR_DRAG: ["res://assets/textures/inventory/cursor_grab.png", Vector2(17, 12)],
}

func _cursors() -> void:
	for shape in CURSORS:
		var c: Array = CURSORS[shape]
		if ResourceLoader.exists(c[0]): Input.set_custom_mouse_cursor(load(c[0]), shape, c[1])

func _hand(pos: Vector2) -> void:
	var shape := Input.CURSOR_ARROW
	if drag_handle != "" or turning != "" or not page_drag.is_empty() or not carry.is_empty():
		shape = Input.CURSOR_DRAG
	elif _hoverable(pos):
		shape = Input.CURSOR_POINTING_HAND
	Input.set_default_cursor_shape(shape)

func _hoverable(pos: Vector2) -> bool:
	if examining: return true
	var hit := _ray(pos)
	if hit and hit["collider"].has_meta("handle"): return true
	if pocket < 0 or not turn_anim.is_empty(): return false
	var lp := _on_panel(page_panels[page], pos)
	if absf(lp.y + PAGE.y * 0.5) < 0.05 and absf(absf(lp.x) - PAGE.x * 0.5) < 0.07: return true
	if page == 0:
		if ped_model and pedestal.global_position.distance_to(page_panels[0].global_transform * lp) < 0.07: return true
		return not inv.occupant(_grid_cell(pos)).is_empty()
	return page == 2 and keep_ped.get_child_count() > 0 and keep_ped.global_position.distance_to(page_panels[2].global_transform * lp) < 0.08

# ================================================================== the room
func _world() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#0b0c0a")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#8a8574")
	env.ambient_light_energy = 0.35
	we.environment = env
	add_child(we)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-38, -28, 0)
	key.light_energy = 0.9
	key.light_color = Color("#ffe6c4")
	key.shadow_enabled = true
	add_child(key)
	var fill := OmniLight3D.new()
	fill.position = Vector3(0.5, 0.3, 0.6)
	fill.light_energy = 0.4
	fill.omni_range = 3.0
	fill.light_color = Color("#a8b8d0")
	add_child(fill)
	cam = Camera3D.new()
	cam.fov = 40
	cam.near = 0.02
	cam.position = Vector3(0, 0, 0.95)
	add_child(cam)

# ================================================================== the book
func _book() -> void:
	book = Node3D.new()
	book.name = "Book"
	book.position = Vector3(BOOK_X, 0.0, 0.0)
	book.visible = false
	add_child(book)
	var cover := MeshInstance3D.new()
	var cb := BoxMesh.new()
	cb.size = Vector3(PAGE.x + 0.02, PAGE.y + 0.02, 0.012)
	cover.mesh = cb
	cover.material_override = BackpackMesh.cloth(Color("#2b2e23"), 4.0)
	cover.position = Vector3(0, 0, -0.008)
	book.add_child(cover)
	for i in 3:
		var pivot := Node3D.new()
		pivot.name = "Page%d" % i
		pivot.position = Vector3(0, PAGE.y * 0.5, 0.001 * (3 - i))
		book.add_child(pivot)
		var panel := Node3D.new()
		panel.position = Vector3(0, -PAGE.y * 0.5, 0)
		pivot.add_child(panel)
		var q := QuadMesh.new()
		q.size = PAGE
		var paper := MeshInstance3D.new()
		paper.mesh = q
		var pm := StandardMaterial3D.new()
		pm.albedo_color = Color("#16170f")
		pm.albedo_texture = BackpackMesh.fabric_texture()
		pm.uv1_scale = Vector3(3, 3, 1)
		pm.roughness = 1.0
		pm.cull_mode = BaseMaterial3D.CULL_DISABLED
		paper.material_override = pm
		panel.add_child(paper)
		var title := Label3D.new()
		title.text = NAMES[i]
		title.font_size = 40
		title.pixel_size = 0.0003
		title.modulate = Color("#cdbf8f")
		title.position = Vector3(-PAGE.x * 0.5 + 0.02, PAGE.y * 0.5 - 0.022, 0.001)
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		panel.add_child(title)
		pages.append(pivot)
		page_panels.append(panel)
	page_shade = MeshInstance3D.new()
	var sq := QuadMesh.new()
	sq.size = PAGE
	page_shade.mesh = sq
	var sm := StandardMaterial3D.new()
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sm.albedo_color = Color(0, 0, 0, 0)
	page_shade.material_override = sm
	page_shade.position = Vector3(0, 0, 0.0035)
	page_shade.visible = false
	book.add_child(page_shade)
	_supplies_page(page_panels[0])
	_kit_page(page_panels[1])
	keep_ped = Node3D.new()
	keep_ped.position = Vector3(0.13, -0.02, 0.04)
	page_panels[2].add_child(keep_ped)
	_show_pages()

func _supplies_page(panel: Node3D) -> void:
	grid_root = Node3D.new()
	grid_root.position = Vector3(-PAGE.x * 0.5 + 0.03, PAGE.y * 0.5 - 0.05, 0.002)
	panel.add_child(grid_root)
	hl_root = Node3D.new()
	grid_root.add_child(hl_root)
	side_root = Node3D.new()
	side_root.name = "Sides"
	panel.add_child(side_root)
	pedestal = Node3D.new()
	pedestal.position = Vector3(0.17, 0.09, 0.04)
	panel.add_child(pedestal)
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.045; tm.outer_radius = 0.048
	ring.mesh = tm
	ring.material_override = BackpackMesh.flat(Color("#3a4a2e"))
	ring.position = Vector3(0.17, 0.045, 0.002)
	ring.rotation.x = PI * 0.5
	ring.scale = Vector3(1, 1, 0.35)
	panel.add_child(ring)

## The Crafting Kit: a tray of parts on the left (what Supplies holds), three squares to lay them in,
## and the output square, where the result shows faintly while the grid holds a recipe.
func _kit_page(panel: Node3D) -> void:
	var cell_mat := BackpackMesh.flat(Color("#0e0f0b"))
	var tray_mat := BackpackMesh.flat(Color("#1d1e16"))
	var line_mat := BackpackMesh.flat(Color("#4a4636"), 0.3, 0.6)
	var sq := func(pos: Vector3, size: float, m: Material) -> void:
		var q := QuadMesh.new()
		q.size = Vector2(size, size)
		var mi := MeshInstance3D.new()
		mi.mesh = q
		mi.material_override = m
		mi.position = pos
		panel.add_child(mi)
	for i in KIT_N: sq.call(_kit_cell_pos(i) - Vector3(0, 0, 0.002), KC - 0.006, cell_mat)
	for i in 6: sq.call(_tray_pos(i) - Vector3(0, 0, 0.002), KC - 0.006, tray_mat)
	sq.call(KIT_OUT - Vector3(0, 0, 0.003), 0.094, line_mat)
	sq.call(KIT_OUT - Vector3(0, 0, 0.002), 0.084, cell_mat)
	var bar := MeshInstance3D.new()          # the arrow: a bar and a head
	var bm := BoxMesh.new()
	bm.size = Vector3(0.03, 0.008, 0.002)
	bar.mesh = bm
	bar.material_override = line_mat
	bar.position = Vector3(0.123, KIT_OUT.y, 0.002)
	panel.add_child(bar)
	for sgn in [-1.0, 1.0]:                  # the head: a chevron
		var arm := MeshInstance3D.new()
		var am := BoxMesh.new()
		am.size = Vector3(0.018, 0.007, 0.002)
		arm.mesh = am
		arm.material_override = line_mat
		arm.position = Vector3(0.136, KIT_OUT.y + sgn * 0.0055, 0.002)
		arm.rotation.z = -sgn * PI * 0.25
		panel.add_child(arm)
	kit_models = Node3D.new()
	kit_models.name = "KitModels"
	panel.add_child(kit_models)

func _kit_cell_pos(i: int) -> Vector3:
	return Vector3(-0.09 + KC * (i + 0.5), KIT_OUT.y, 0.004)

func _tray_pos(i: int) -> Vector3:
	return Vector3(-0.255 + KC * (i % 2 + 0.5), 0.15 - KC * (i / 2 + 0.5), 0.004)

## Every part any recipe uses, in the order the recipes name them: the tray's slots.
func _tray_ids() -> Array:
	var ids: Array = []
	for r in inv.cfg["recipes"]:
		for k in r["in"]:
			if not ids.has(k): ids.append(k)
	return ids.slice(0, 6)

func _show_pages() -> void:
	for i in 3:
		var p: Node3D = pages[i]
		if turn_anim.is_empty():
			p.rotation.x = 0.0
			p.scale = Vector3.ONE
			p.visible = i == page
			p.position.z = 0.002 if i == page else 0.0

# ================================================================== examine
func _exam() -> void:
	exam = Node3D.new()
	exam.position = Vector3(0, 0, -0.32)
	exam.visible = false
	cam.add_child(exam)
	var q := QuadMesh.new()
	q.size = Vector2(1.2, 1.0)
	var dim := MeshInstance3D.new()
	dim.mesh = q
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.01, 0.012, 0.008, 0.92)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dim.material_override = m
	dim.position = Vector3(0, 0, -0.05)
	exam.add_child(dim)
	var lamp := OmniLight3D.new()
	lamp.position = Vector3(0.05, 0.08, 0.12)
	lamp.light_energy = 1.2
	lamp.omni_range = 0.6
	exam.add_child(lamp)

# ================================================================== models
## An item model laid flat (longest side across, thinnest side toward the camera), fitted into w x h metres.
func _model(id: String, w: float, h: float, keep_pose := false) -> Node3D:
	var holder := Node3D.new()
	var d := inv.D(id)
	var path: String = d.get("model", "")
	var key := path.get_file().get_basename()
	if key != "" and ItemModels.db2()["items"].has(key) and ResourceLoader.exists(path):
		var m := ItemModels.build_v2(key)
		for mat in m.get_meta("materials", []):
			(mat as ShaderMaterial).set_shader_parameter("snap_resolution", Vector2(1920, 1440))
		var size: Vector3 = m.get_meta("size", Vector3.ONE * 0.1)
		var b := Basis.IDENTITY
		if not keep_pose:
			b = _lay_flat(size)
			if h > w * 1.2: b = Basis(Vector3.BACK, PI * 0.5) * b      # a tall slot (the bottle): the long side stands up
		var fs := (b * size).abs()
		var s := minf(w / maxf(fs.x, 0.001), h / maxf(fs.y, 0.001))
		if keep_pose: s = minf(w, h) / maxf(size.length(), 0.001)
		var inner := Node3D.new()
		inner.basis = b
		inner.add_child(m)
		holder.add_child(inner)
		holder.scale = Vector3.ONE * s
		holder.set_meta("is3d", true)
	else:
		# no model for it: its icon on a card
		var sp := Sprite3D.new()
		var img: String = d.get("img", "")
		if img != "" and ResourceLoader.exists(img): sp.texture = load(img)
		if sp.texture:
			var ts := sp.texture.get_size()
			sp.pixel_size = minf(w / ts.x, h / ts.y)
		sp.shaded = false
		sp.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
		holder.add_child(sp)
		holder.set_meta("is3d", false)
	return holder

func _lay_flat(s: Vector3) -> Basis:
	var dims := [[s.x, 0], [s.y, 1], [s.z, 2]]
	dims.sort_custom(func(a, b): return a[0] > b[0])
	var cols := [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
	cols[dims[0][1]] = Vector3.RIGHT
	cols[dims[1][1]] = Vector3.UP
	cols[dims[2][1]] = Vector3.BACK
	var b := Basis(cols[0], cols[1], cols[2])
	if b.determinant() < 0: cols[dims[2][1]] = Vector3.FORWARD; b = Basis(cols[0], cols[1], cols[2])
	return b

# ================================================================== refresh
func _refresh() -> void:
	_build_grid()
	_build_items()
	_build_sides()
	_render_detail()
	_render_kit()
	_render_keep()
	_render_bag_plates()
	_hud()
	_no_shadows(book)
	_no_shadows(side_root) if side_root else null

func _render_bag_plates() -> void:
	var c: Dictionary = inv.cfg["condition"]
	var col := Color(String(c["colors"][inv.cond]))
	var rate := String(c["rates"][inv.cond]).trim_suffix("s").to_float()
	(parts["ecg_mat"] as ShaderMaterial).set_shader_parameter("trace_color", col)
	(parts["ecg_mat"] as ShaderMaterial).set_shader_parameter("beat_seconds", rate)
	parts["ecg_label"].text = c["names"][inv.cond]
	parts["ecg_label"].modulate = col
	var ch: Dictionary = inv.cfg["chapters"][inv.chapter]
	parts["date_label"].text = "%s\n%s\n%s" % [ch["name"], ch["date"], ch["wxText"]]

func _build_grid() -> void:
	for n in cell_nodes.values(): n.queue_free()
	cell_nodes.clear()
	var q := QuadMesh.new()
	q.size = Vector2(CELL * 0.94, CELL * 0.94)
	var m_free := BackpackMesh.flat(Color("#0d0e0b"))
	var m_lock := BackpackMesh.flat(Color("#24231a"))
	for y in inv.rows:
		for x in inv.cols:
			var mi := MeshInstance3D.new()
			mi.mesh = q
			mi.material_override = m_lock if y >= inv.usable_rows() else m_free
			mi.position = Vector3((x + 0.5) * CELL, -(y + 0.5) * CELL, 0)
			grid_root.add_child(mi)
			cell_nodes[Vector2i(x, y)] = mi
	if inv.locked > 0:
		var l := Label3D.new()
		l.text = "BAG · locked"
		l.font_size = 28
		l.pixel_size = 0.0003
		l.modulate = Color("#77705a")
		l.position = Vector3(inv.cols * CELL * 0.5, -(inv.rows - 0.5) * CELL, 0.002)
		grid_root.add_child(l)
		cell_nodes[Vector2i(-1, -1)] = l

func _item_center(it: Dictionary, x: int, y: int, rot: int) -> Vector3:
	var fp := inv.footprint(it["id"], rot)
	return Vector3((x + fp.x * 0.5) * CELL, -(y + fp.y * 0.5) * CELL, 0.012)

func _item_node(it: Dictionary) -> Node3D:
	var n := Node3D.new()
	var fp0 := inv.footprint(it["id"], 0)
	var m := _model(it["id"], fp0.x * CELL * 0.86, fp0.y * CELL * 0.86)
	n.add_child(m)
	if it.get("qty", 1) > 1 or inv.cap(it["id"]) > 1:
		var l := Label3D.new()
		l.text = str(it["qty"])
		l.font_size = 30
		l.pixel_size = 0.00028
		l.outline_size = 8
		l.position = Vector3(fp0.x * CELL * 0.5 - 0.006, -fp0.y * CELL * 0.5 + 0.006, 0.02)
		l.name = "Qty"
		n.add_child(l)
	return n

func _side_pos(k: int) -> Vector3:
	return Vector3(-0.25 + SIDE_SLOT.x * 0.5 + k * (SIDE_SLOT.x + 0.012), -0.115, 0.002)

## The two side straps: a long slot each under the grid, and the item itself strapped to the bag.
func _build_sides() -> void:
	for c in side_root.get_children():
		side_root.remove_child(c); c.queue_free()
	var q := QuadMesh.new()
	q.size = SIDE_SLOT
	for k in 2:
		var it: Dictionary = inv.sides[k]
		var mi := MeshInstance3D.new()
		mi.mesh = q
		var lit: bool = side_hold == k or (not it.is_empty() and sel == it["uid"])
		mi.material_override = BackpackMesh.flat(Color("#3b3420") if lit else Color("#12130e"))
		mi.position = _side_pos(k)
		side_root.add_child(mi)
		var l := _kit_label("LEFT STRAP" if k == 0 else "RIGHT STRAP", _side_pos(k) + Vector3(0, -SIDE_SLOT.y * 0.5 - 0.008, 0.002), 26, Color("#77705a"))
		side_root.add_child(l)
		if not it.is_empty():
			var m := _model(it["id"], SIDE_SLOT.x * 0.9, SIDE_SLOT.y * 0.8)
			m.position = _side_pos(k) + Vector3(0, 0, 0.012 + (0.01 if side_hold == k else 0.0))
			side_root.add_child(m)
			if it["uid"] in inv.eq.values():
				side_root.add_child(_kit_label("E", _side_pos(k) + Vector3(-SIDE_SLOT.x * 0.5 + 0.007, SIDE_SLOT.y * 0.5 - 0.008, 0.02), 26, Color("#f2cc6b")))
		# on the bag
		var mnt: Node3D = parts["side_mounts"][k]
		for c in mnt.get_children():
			if c.has_meta("carried"):
				mnt.remove_child(c); c.queue_free()
		if not it.is_empty():
			# true size: the models are in metres, so a 1 m shotgun stands well above a school bag
			var L := _length(it["id"])
			var w := _model(it["id"], L / 1.25, L)
			w.set_meta("carried", true)
			# hung muzzle / head down: the top end just above the bag, the rest down past the boot (the mount sits 0.2 down)
			w.position = Vector3(0, HANG_TOP + 0.2 - L * 0.5, BackpackMesh.SIDE_LOOP * 0.5)
			if inv.D(it["id"]).get("strapFlip", false): w.rotation.z = PI   # models whose heavy end is up turn over
			mnt.add_child(w)
	_fit_bag()

## A strapped item's real length, metres (`length` in the item data, from its model).
func _length(id: String) -> float:
	return float(inv.D(id).get("length", 0.6))

## The bag keeps one size and place whatever is strapped to it: long arms may run off the screen.
## Shut, it is centred; open, it stands just left of the book, the pair centred together.
func _fit_bag() -> void:
	bag_home_s = BAG_HOME_S
	bag_side_s = BAG_OPEN_S
	bag_home = Vector3(0, 0.235 * BAG_HOME_S, 0)
	bag_side = Vector3(BAG_OPEN_X, 0.205 * BAG_OPEN_S - 0.02, BAG_OPEN_Z)   # a little behind the book, so an opened flap tucks under it

func _side_on_bag(pos: Vector2) -> int:
	# the side whose strap is nearest the pointer wins, so a weapon reaching across never steals the drop
	var best := -1
	var best_d := INF
	for k in 2:
		var m: Node3D = parts["side_mounts"][k]
		var px := cam.unproject_position(m.global_position)
		var top := cam.unproject_position(m.global_position + Vector3(0, 0.3, 0))
		if absf(pos.x - px.x) < 40 and absf(pos.y - px.y) < absf(px.y - top.y) and pos.distance_to(px) < best_d:
			best = k
			best_d = pos.distance_to(px)
	if best >= 0: return best
	var hit := _ray(pos)
	if hit and hit["collider"].has_meta("side"): return hit["collider"].get_meta("side")
	return -1

func _side_hit(pos: Vector2) -> int:
	var lp := _on_panel(page_panels[0], pos)
	for k in 2:
		var c := _side_pos(k)
		if absf(lp.x - c.x) < SIDE_SLOT.x * 0.5 and absf(lp.y - c.y) < SIDE_SLOT.y * 0.5: return k
	return -1

## A press on a strap slot: select what is there, press again to lift it, then press the other strap to move it.
func _side_click(k: int) -> void:
	var it: Dictionary = inv.sides[k]
	if not side_incoming.is_empty():
		var old: Dictionary = inv.sides[k]
		if not old.is_empty():
			for e in inv.eq:
				if inv.eq[e] == old["uid"]: inv.eq[e] = -1
		inv.sides[k] = side_incoming
		sel = side_incoming["uid"]
		side_incoming = {}
		_msg("Strapped the %s%s." % [inv.item_name(inv.sides[k]["id"]), (" and left the %s" % inv.item_name(old["id"])) if not old.is_empty() else ""])
		inv.changed.emit()
		return
	if not carry.is_empty():
		_msg("Only long things go on the straps: a long gun, a bat, a bar.")
		return
	if side_hold >= 0:
		if side_hold != k:
			inv.swap_sides()
			_msg("Moved to the %s strap." % ("left" if k == 0 else "right"))
		side_hold = -1
		_build_sides(); _render_detail(); _highlight_sel()
		return
	if it.is_empty():
		sel = -1
	elif sel != it["uid"]:
		sel = it["uid"]; drop_arm = -1
	else:
		side_hold = k
	_build_sides(); _render_detail(); _highlight_sel()

func _build_items() -> void:
	for n in item_nodes.values(): n.queue_free()
	item_nodes.clear()
	for it in inv.items:
		if inv.side_of(it) >= 0: continue
		var n := _item_node(it)
		grid_root.add_child(n)
		n.position = _item_center(it, it["x"], it["y"], it["rot"])
		n.rotation.z = -it["rot"] * PI * 0.5
		item_nodes[it["uid"]] = n
		if it["uid"] in inv.eq.values():
			var e := Label3D.new()
			e.text = "E"
			e.font_size = 26
			e.pixel_size = 0.00028
			e.modulate = Color("#f2cc6b")
			var fp := inv.footprint(it["id"], 0)
			e.position = Vector3(-fp.x * CELL * 0.5 + 0.006, fp.y * CELL * 0.5 - 0.007, 0.02)
			n.add_child(e)
	_highlight_sel()

func _highlight_sel() -> void:
	for c in hl_root.get_children(): c.queue_free()
	if not carry.is_empty(): return
	var it := inv.by_uid(sel)
	if it.is_empty() or not it.has("x"): return
	for c in inv.cells_of(it): _hl(c, Color(0.95, 0.8, 0.42, 0.35))

func _hl(c: Vector2i, col: Color) -> void:
	var q := QuadMesh.new()
	q.size = Vector2(CELL * 0.94, CELL * 0.94)
	var mi := MeshInstance3D.new()
	mi.mesh = q
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mi.material_override = m
	mi.position = Vector3((c.x + 0.5) * CELL, -(c.y + 0.5) * CELL, 0.001)
	hl_root.add_child(mi)

# ================================================================== 2D layer
func _ui() -> void:
	ui = CanvasLayer.new()
	add_child(ui)
	var theme := Theme.new()
	theme.default_font_size = 13
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = theme
	ui.add_child(root)
	hud_title = _lbl(root, "", 20, Color("#e9dcc2"))
	hud_title.position = Vector2(20, 14)
	hud_cond = _lbl(root, "", 14, Color("#e0a63a"))
	hud_cond.position = Vector2(20, 44)
	hud_cap = ProgressBar.new()
	hud_cap.show_percentage = false
	hud_cap.size = Vector2(160, 10)
	hud_cap.position = Vector2(760, 22)
	hud_cap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(hud_cap)
	hud_cap_txt = _lbl(root, "", 12, Color("#b9ad98"))
	hud_cap_txt.position = Vector2(760, 34)
	hud_cap.hide(); hud_cap_txt.hide()
	hud_msg = _para(root, "", 14, Color("#e6dccb"), 920)
	hud_msg.position = Vector2(20, 660)
	hud_msg.size = Vector2(920, 24)
	hud_hint = _para(root, "", 11, Color("#7d7464"), 920)
	hud_hint.position = Vector2(20, 690)
	hud_hint.size = Vector2(920, 20)
	hud_msg.hide(); hud_hint.hide()
	detail = VBoxContainer.new()
	detail.size = Vector2(230, 300)
	root.add_child(detail)
	kit_ui = Control.new()
	kit_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(kit_ui)
	keep_ui = Control.new()
	keep_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(keep_ui)
	exam_ui = VBoxContainer.new()
	exam_ui.position = Vector2(600, 250)
	exam_ui.size = Vector2(320, 200)
	exam_ui.visible = false
	root.add_child(exam_ui)

func _lbl(parent: Control, text: String, size: int, col: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(l)
	return l

## A label that wraps at `width` pixels.
func _para(parent: Control, text: String, size: int, col: Color, width := 230.0) -> Label:
	var l := _lbl(parent, text, size, col)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = width
	l.size.x = width
	return l

func _btn(parent: Control, text: String, cb: Callable, enabled := true) -> Button:
	var b := Button.new()
	b.text = text
	b.disabled = not enabled
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.pressed.connect(cb)
	parent.add_child(b)
	return b

func _clear(c: Control) -> void:
	for ch in c.get_children():
		c.remove_child(ch)
		ch.queue_free()

## Where a point on a page panel shows on screen.
func _screen(panel: Node3D, local: Vector3) -> Vector2:
	return cam.unproject_position(panel.global_transform * local)

func _hud() -> void:
	var c: Dictionary = inv.cfg["condition"]
	hud_cond.text = "CONDITION: " + c["names"][inv.cond]
	hud_cond.add_theme_color_override("font_color", Color(String(c["colors"][inv.cond])))
	hud_title.text = NAMES[page] if pocket >= 0 else "BACKPACK"
	var used := inv.used_cells()
	var tot := inv.total_cells()
	hud_cap.max_value = tot
	hud_cap.value = used
	hud_cap_txt.text = "SPACE %d / %d" % [used, tot]
	if examining: hud_hint.text = "Drag to turn it any way · double-click or F flips it · Q / E turn · W / S tilt · Esc puts it back"
	elif pocket < 0: hud_hint.text = "Drag the buckle flap up · the zipper across · the front pocket open to the right (or click them)"
	elif page == 0: hud_hint.text = "Click an item to pick it up, click to put it down · R / right click / wheel turn it · drag Inspect to turn it · Left / Right or a page corner turns the page · Esc closes"
	else: hud_hint.text = "Left / Right or drag a page's bottom corner up to turn the page · Esc closes the pack"

func _msg(t: String) -> void:
	hud_msg.text = t

# ---------------------------------------------------------------- supplies detail (Inspect)
func _render_detail() -> void:
	_clear(detail)
	for c in pedestal.get_children(): c.queue_free()
	ped_model = null
	if not carry.is_empty() or not side_incoming.is_empty():
		var h: Dictionary = carry["it"] if not carry.is_empty() else side_incoming
		ped_model = _model(h["id"], 0.1, 0.1, true)
		pedestal.add_child(ped_model)
		_lbl(detail, "HOLDING", 12, Color("#7d7464"))
		_lbl(detail, inv.item_name(h["id"]) + ((" ×%d" % h["qty"]) if int(h.get("qty", 1)) > 1 else ""), 17, Color("#e9dcc2"))
		if not side_incoming.is_empty():
			_para(detail, "Both straps are full. Click a strap to swap, or leave it.", 12, Color("#e0a63a"), 220)
		elif carry.get("new", false):
			_para(detail, "No room. Make space, swap, or leave it.", 12, Color("#e0a63a"), 220)
		var hr := HFlowContainer.new()
		hr.custom_minimum_size = Vector2(220, 0)
		detail.add_child(hr)
		_btn(hr, "Leave it", _leave_held, not inv.D(h["id"]).get("noDrop", false))
		return
	var it := inv.by_uid(sel)
	if it.is_empty():
		_lbl(detail, "INSPECT", 12, Color("#7d7464"))
		_lbl(detail, "Nothing selected.", 13, Color("#b9ad98"))
		return
	var d := inv.D(it["id"])
	ped_model = _model(it["id"], 0.1, 0.1, true)
	pedestal.add_child(ped_model)
	var pose: Dictionary = {}
	ped_q = Quaternion(Basis.from_euler(Vector3(deg_to_rad(18), deg_to_rad(-30), 0)))
	ped_touched = false
	_lbl(detail, "INSPECT", 12, Color("#7d7464"))
	_lbl(detail, d.get("name", it["id"]), 17, Color("#e9dcc2"))
	var meta: Array = [d.get("cat", "")]
	if inv.cap(it["id"]) > 1: meta.append("stack %d / %d" % [it["qty"], inv.cap(it["id"])])
	if it["id"] == "revolver": meta.append("loaded %d / %d" % [it.get("loaded", 0), inv.cfg["revolver"]["max"]])
	if it.has("charge"): meta.append("battery %d%%" % it["charge"])
	_lbl(detail, " · ".join(meta), 12, Color("#b9ad98"))
	var desc := _para(detail, d.get("desc", ""), 12, Color("#cfc5b2"), 220)
	desc.custom_minimum_size = Vector2(220, 0)
	var row := HFlowContainer.new()
	row.custom_minimum_size = Vector2(220, 0)
	detail.add_child(row)
	var slot: String = d.get("equip", "")
	_btn(row, "Use", _act.bind("use"), d.has("use"))
	if slot != "": _btn(row, "Unequip" if inv.eq[slot] == it["uid"] else "Equip", _act.bind("equip"))
	if it["id"] == "revolver": _btn(row, "Load", _act.bind("load"))
	_btn(row, "Examine", _act.bind("examine"))
	if it["qty"] > 1: _btn(row, "Split", _act.bind("split"))
	_btn(row, "Drop? again" if drop_arm == it["uid"] else "Drop", _act.bind("drop"), not d.get("noDrop", false))

func _is_ingredient(id: String) -> bool:
	for r in inv.cfg["recipes"]:
		if r["in"].has(id): return true
	return false

func _act(a: String) -> void:
	var it := inv.by_uid(sel)
	if it.is_empty(): return
	var d := inv.D(it["id"])
	if a != "drop": drop_arm = -1
	match a:
		"use":
			if d["use"].get("pills", false):
				_open_bottle(it)
				return
			if inv.cond >= 2: _msg("She's fine. Save the %s for when it counts." % d["name"].to_lower()); return
			inv.cond = mini(2, inv.cond + int(d["use"]["heal"]))
			_msg(d["use"]["msg"])
			inv.take(it["id"], 1)
		"equip":
			var slot: String = d["equip"]
			inv.eq[slot] = -1 if inv.eq[slot] == it["uid"] else it["uid"]
			inv.changed.emit()
		"load":
			var mx: int = inv.cfg["revolver"]["max"]
			var need: int = mx - int(it.get("loaded", 0))
			var have := inv.count("ammo")
			if need <= 0: _msg("It's full."); return
			if have <= 0: _msg("No .38 rounds."); return
			var n := mini(need, have)
			it["loaded"] = int(it.get("loaded", 0)) + n
			inv.take("ammo", n)
			_msg("Loaded %d. %d / %d." % [n, it["loaded"], mx])
		"examine":
			_open_exam(it["id"])
		"split":
			var half: int = it["qty"] / 2
			var spot := inv.find_spot(it["id"])
			if spot.is_empty(): _msg("No room to split the stack."); return
			it["qty"] -= half
			inv.items.append({"uid": inv.next_uid, "id": it["id"], "qty": half, "x": spot["x"], "y": spot["y"], "rot": spot["rot"]})
			inv.next_uid += 1
			inv.changed.emit()
		"drop":
			if drop_arm != it["uid"]:
				drop_arm = it["uid"]; _render_detail(); _msg("Press Drop again to leave it behind."); return
			drop_arm = -1
			inv.remove(it)
			sel = -1
			_msg("Dropped: %s." % d["name"])
			inv.changed.emit()

# ---------------------------------------------------------------- kit page
func _render_kit() -> void:
	_clear(kit_ui)
	_sync_grid()
	for c in kit_models.get_children():
		if not kit_drag.is_empty() and c == kit_drag.get("node"): continue
		kit_models.remove_child(c); c.queue_free()
	kit_ghost = null
	var placed := _grid_counts()
	var tray := _tray_ids()
	for i in tray.size():
		var id: String = tray[i]
		var avail := inv.count(id) - int(placed.get(id, 0))
		if kit_drag.get("from", 99) == -1 and kit_drag.get("id", "") == id: avail -= 1
		var pos := _tray_pos(i)
		kit_models.add_child(_kit_label(inv.item_name(id), pos + Vector3(0, -KC * 0.5 + 0.008, 0.006), 26, Color("#a89d85")))
		if avail <= 0: continue
		var m := _model(id, KC * 0.7, KC * 0.55)
		m.position = pos + Vector3(0, 0.004, 0.01)
		kit_models.add_child(m)
		kit_models.add_child(_kit_label("×%d" % avail, pos + Vector3(KC * 0.32, KC * 0.33, 0.008), 34, Color("#e6dccb")))
	for i in KIT_N:
		if kit_grid[i] == "" or kit_drag.get("from", -9) == i: continue
		var m := _model(kit_grid[i], KC * 0.75, KC * 0.75)
		m.position = _kit_cell_pos(i) + Vector3(0, 0, 0.01)
		kit_models.add_child(m)
	var r := inv.recipe_match()
	if not r.is_empty():
		kit_ghost = _model(r["out"]["id"], 0.07, 0.07)
		_ghostify(kit_ghost)
		kit_ghost.position = KIT_OUT + Vector3(0, 0, 0.02)
		kit_models.add_child(kit_ghost)
		if int(r["out"].get("qty", 1)) > 1:
			kit_models.add_child(_kit_label("×%d" % r["out"]["qty"], KIT_OUT + Vector3(0.03, -0.03, 0.03), 22, Color("#e6dccb")))
	var col := VBoxContainer.new()
	col.name = "Parts"
	kit_ui.add_child(col)
	_lbl(col, "PARTS IN SUPPLIES", 11, Color("#7d7464"))
	var res := VBoxContainer.new()
	res.name = "Result"
	kit_ui.add_child(res)

func _kit_label(t: String, pos: Vector3, size: int, col: Color) -> Label3D:
	var l := Label3D.new()
	l.text = t
	l.font_size = size
	l.pixel_size = 0.0002
	l.modulate = col
	l.outline_size = 6
	l.outline_modulate = Color("#0b0b08")
	l.shaded = false
	l.position = pos
	return l

func _grid_counts() -> Dictionary:
	var n := {}
	for id in kit_grid:
		if id != "": n[id] = int(n.get(id, 0)) + 1
	return n

## The model keeps `inv.mat` (id -> count, shapeless). The grid is where those parts lie; when something
## else sets the mat (a finished craft) the grid is laid out again from it.
func _sync_grid() -> void:
	if _grid_counts() == inv.mat: return
	kit_grid = ["", "", ""]
	var i := 0
	for id in inv.mat:
		for k in int(inv.mat[id]):
			if i < KIT_N:
				kit_grid[i] = id
				i += 1

func _grid_to_mat() -> void:
	inv.mat = _grid_counts()

func _kit_clear() -> void:
	kit_grid = ["", "", ""]
	_grid_to_mat()
	_render_kit()

## A see-through copy of a model: the item shader with alpha and a faint green cast.
func _ghostify(n: Node3D) -> void:
	if not _ghost_shader:
		var src: String = (load("res://shaders/ps1_item.gdshader") as Shader).code
		src = src.replace("render_mode cull_disabled,", "render_mode cull_disabled, depth_draw_always, blend_mix,")
		src = src.replace("EMISSION = ALBEDO * glow;", "EMISSION = ALBEDO * glow + vec3(0.04, 0.07, 0.03);\n\tALPHA = 0.42;")
		_ghost_shader = Shader.new()
		_ghost_shader.code = src
	for c in n.find_children("*", "", true, false):
		if c.has_meta("materials"):
			for m in c.get_meta("materials"): (m as ShaderMaterial).shader = _ghost_shader
		if c is Sprite3D:
			(c as Sprite3D).modulate.a = 0.42
			(c as Sprite3D).alpha_cut = SpriteBase3D.ALPHA_CUT_DISABLED

## Where on the kit page a screen point falls: {"tray": i} / {"cell": i} / {"out": true} / {}.
func _kit_hit(pos: Vector2) -> Dictionary:
	var lp := _on_panel(page_panels[1], pos)
	for i in KIT_N:
		var c := _kit_cell_pos(i)
		if absf(lp.x - c.x) < KC * 0.5 and absf(lp.y - c.y) < KC * 0.5: return {"cell": i}
	for i in _tray_ids().size():
		var c := _tray_pos(i)
		if absf(lp.x - c.x) < KC * 0.5 and absf(lp.y - c.y) < KC * 0.5: return {"tray": i}
	if absf(lp.x - KIT_OUT.x) < 0.047 and absf(lp.y - KIT_OUT.y) < 0.047: return {"out": true}
	return {}

func _kit_press(pos: Vector2) -> void:
	var h := _kit_hit(pos)
	if h.has("out"):
		if kit_ghost: kit_drag = {"id": "", "from": -2, "p0": pos, "moved": false}
		return
	var id := ""
	var from := -1
	if h.has("tray"):
		id = _tray_ids()[h["tray"]]
		if inv.count(id) - int(_grid_counts().get(id, 0)) <= 0: return
	elif h.has("cell"):
		from = h["cell"]
		id = kit_grid[from]
	if id == "": return
	var node := _model(id, KC * 0.8, KC * 0.8)
	node.position = _on_panel(page_panels[1], pos) + Vector3(0, 0, 0.05)
	kit_models.add_child(node)
	kit_drag = {"id": id, "from": from, "node": node, "p0": pos, "moved": false}
	_render_kit()

func _kit_motion(pos: Vector2) -> void:
	if pos.distance_to(kit_drag["p0"]) > 5: kit_drag["moved"] = true
	if kit_drag.has("node") and is_instance_valid(kit_drag["node"]):
		(kit_drag["node"] as Node3D).position = _on_panel(page_panels[1], pos) + Vector3(0, 0, 0.05)

func _kit_release(pos: Vector2) -> void:
	var d := kit_drag
	kit_drag = {}
	if d.has("node") and is_instance_valid(d["node"]):
		kit_models.remove_child(d["node"]); d["node"].queue_free()
	var h := _kit_hit(pos)
	if d["from"] == -2:                                 # the output square: make it
		if h.has("out") or d["moved"]: _kit_craft()
		else: _render_kit()
		return
	var from: int = d["from"]
	if not d["moved"]:
		# a click: a part from the tray goes in the first empty cell, a part on the grid goes back
		if from == -1:
			var empty := kit_grid.find("")
			if empty < 0: _msg("The kit is full.")
			else: kit_grid[empty] = d["id"]
		else: kit_grid[from] = ""
	elif h.has("cell"):
		var to: int = h["cell"]
		if from >= 0: kit_grid[from] = kit_grid[to]     # swap, or move into an empty cell
		kit_grid[to] = d["id"]
	elif from >= 0:
		kit_grid[from] = ""                             # dragged off the grid: back to Supplies
	_grid_to_mat()
	_render_kit()

func _kit_craft() -> void:
	var r := inv.recipe_match()
	if r.is_empty(): return
	var e := inv.craft()
	if e == "": kit_grid = ["", "", ""]
	_render_kit()
	_msg(e if e != "" else "Made: %s. It went into Supplies." % inv.item_name(r["out"]["id"]))

# ---------------------------------------------------------------- keepsakes page
func _render_keep() -> void:
	_clear(keep_ui)
	for c in keep_ped.get_children(): c.queue_free()
	var list := VBoxContainer.new()
	list.name = "List"
	keep_ui.add_child(list)
	var kinds: Dictionary = inv.cfg["archiveKinds"]
	if keep_sel == "" and not inv.found.is_empty(): keep_sel = inv.found[0]
	for kind in kinds:
		var ids: Array = inv.found.filter(func(i): return inv.archive_entry(i).get("kind", "") == kind)
		if ids.is_empty(): continue
		_lbl(list, kinds[kind].to_upper(), 10, Color("#7d7464"))
		for id in ids:
			var a := inv.archive_entry(id)
			var b := _btn(list, ("● " if inv.fresh.has(id) else "") + a["title"], _keep_pick.bind(id))
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
			if id == keep_sel: b.add_theme_color_override("font_color", Color("#f2cc6b"))
	var view := VBoxContainer.new()
	view.name = "View"
	keep_ui.add_child(view)
	var a := inv.archive_entry(keep_sel)
	if a.is_empty(): return
	_lbl(view, a["title"], 16, Color("#e9dcc2"))
	match a["kind"]:
		"note":
			var pg: Array = a["pages"]
			note_page = clampi(note_page, 0, pg.size() - 1)
			var t := _para(view, pg[note_page], 13, Color("#e9e1c8"), 250)
			t.custom_minimum_size = Vector2(250, 150)
			var nav := HBoxContainer.new()
			view.add_child(nav)
			_btn(nav, "<", func(): note_page -= 1; _render_keep(), note_page > 0)
			_lbl(nav, "page %d / %d" % [note_page + 1, pg.size()], 11, Color("#b9ad98"))
			_btn(nav, ">", func(): note_page += 1; _render_keep(), note_page < pg.size() - 1)
		"photo":
			if photo_back:
				var t := _para(view, a["back"], 13, Color("#3a3326"), 250)
				t.custom_minimum_size = Vector2(250, 150)
				var sb := StyleBoxFlat.new()
				sb.bg_color = Color("#e9e1c8")
				t.add_theme_stylebox_override("normal", sb)
			else:
				var tr := TextureRect.new()
				if ResourceLoader.exists(a.get("img", "")): tr.texture = load(a["img"])
				tr.custom_minimum_size = Vector2(240, 160)
				tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
				view.add_child(tr)
			_btn(view, "Turn it over", func(): photo_back = not photo_back; _render_keep())
		_:
			if a.has("model"):
				var dummy := {"model": a["model"]}
				var key := String(a["model"]).get_file().get_basename()
				if ItemModels.db2()["items"].has(key):
					var m := ItemModels.build_v2(key)
					var s := 0.12 / maxf(m.get_meta("size", Vector3.ONE).length(), 0.001)
					m.scale = Vector3.ONE * s
					keep_ped.add_child(m)
					keep_ped.quaternion = Quaternion(Basis.from_euler(Vector3(0.3, -0.5, 0)))
				var sp := Control.new()
				sp.custom_minimum_size = Vector2(250, 130)
				view.add_child(sp)
			elif ResourceLoader.exists(a.get("img", "")):
				var tr := TextureRect.new()
				tr.texture = load(a["img"])
				tr.custom_minimum_size = Vector2(240, 120)
				tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
				view.add_child(tr)
			var t := _para(view, a.get("text", ""), 12, Color("#cfc5b2"), 250)
			t.custom_minimum_size = Vector2(250, 0)
			if a.has("value"): _lbl(view, "TREASURE · worth about $%d to the right buyer" % int(a["value"]), 11, Color("#f2cc6b"))

func _keep_pick(id: String) -> void:
	keep_sel = id
	note_page = 0
	photo_back = false
	inv.fresh.erase(id)
	_render_keep()
	_render_bag_plates()

# ================================================================== pockets and pages
var bag_out := false               # the bag is at (or moving to) its place beside the book

## Moves the bag beside the book (out) or back to the middle; starts as soon as a flap starts to open or close.
func _bag_move(out: bool) -> void:
	if out == bag_out: return
	bag_out = out
	var d := BAG_MOVE_OPEN if out else BAG_MOVE_CLOSE
	var tw := create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	tw.tween_property(bag, "position", bag_side if out else bag_home, d)
	tw.parallel().tween_property(bag, "scale", Vector3.ONE * (bag_side_s if out else bag_home_s), d)
	tw.parallel().tween_property(bag, "rotation:y", deg_to_rad(BAG_YAW) if out else 0.0, d)

func _open_pocket(i: int) -> void:
	if pocket == i: return
	var was_open := pocket >= 0
	pocket = i
	for k in 3:
		if k != i: _work(k, 0.0)
		elif closures[k].get("auto", {}).is_empty() and not closures[k]["drag"]: closures[k]["target"] = 1.0
	if was_open: _turn_to(i)
	else:
		page = i
		_show_pages()
		book.visible = true
	_bag_move(true)
	book.scale = Vector3.ONE * 0.92
	create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT).tween_property(book, "scale", Vector3.ONE, 0.35)
	if i == 2:
		inv.fresh.clear()
	_refresh()

## Works closure k open (1) or shut (0) at a hand's pace, unless it is already on its way there.
func _work(k: int, to: float) -> void:
	var c: Dictionary = closures[k]
	var au: Dictionary = c.get("auto", {})
	if not au.is_empty() and au["to"] == to: return
	if au.is_empty() and absf(c["v"] - to) < 0.01 and c["target"] == to: return
	c["auto"] = {"from": c["v"], "to": to, "t": 0.0, "dur": maxf(HAND_TIME[k] * absf(to - c["v"]), 0.05), "done": func() -> void: pass}

func _close_pocket() -> void:
	if carry.size() > 0: _cancel_carry()
	pocket = -1
	for k in 3: _work(k, 0.0)                     # every pouch closes
	book.visible = false
	_bag_move(false)
	_refresh()

func _goto_page(i: int) -> void:
	if pocket < 0: _open_pocket(i); return
	_turn_to(i)

## Turns pages one at a time toward page `to`; the bag's pockets follow the page.
func _turn_to(to: int) -> void:
	to = clampi(to, 0, 2)
	if to == page or not turn_anim.is_empty(): return
	turn_anim = {"from": page, "to": to, "t": 0.0, "final": to}   # one flip, straight there: no passing through the middle page
	_start_turn()

func _start_turn() -> void:
	var f: int = turn_anim["from"]
	var t: int = turn_anim["to"]
	for i in 3: pages[i].visible = i == f or i == t
	if t > f:
		pages[t].rotation.x = 0.0; pages[t].position.z = 0.0
		pages[f].position.z = 0.003
	else:
		pages[t].rotation.x = -PI; pages[t].position.z = 0.003
		pages[f].position.z = 0.0
	kit_ui.visible = false; keep_ui.visible = false; detail.visible = false
	pocket = t
	for k in 3: _work(k, 1.0 if k == t else 0.0)  # only the pouch for this page stays open

func _step_turn(dt: float) -> void:
	if turn_anim.is_empty(): return
	if not turn_anim.get("held", false): turn_anim["t"] = minf(1.0, turn_anim["t"] + dt / PAGE_TURN_TIME)
	var k := ease(turn_anim["t"], 0.45)            # quick start, soft landing
	var f: int = turn_anim["from"]
	var t: int = turn_anim["to"]
	# the page lifts from its bottom edge, swings up over its top hinge and out of the way;
	# going back, the earlier page swings down into place. It stays over the book, never the bag.
	var a := -PI * (k if t > f else 1.0 - k)
	var leaf: Node3D = pages[f] if t > f else pages[t]
	leaf.rotation.x = a
	# a slight bend while it is up off the book; narrower too, so coming toward the camera it never reaches over the bag
	leaf.scale = Vector3(1.0 - 0.16 * sin(-a), 1.0 - 0.06 * sin(-a), 1.0)
	page_shade.visible = true
	var flat := clampf(sin(PI * turn_anim["t"]) * 3.0, 0.0, 1.0)   # lie down as the flip starts, stand back up as it lands
	(page_panels[f] as Node3D).scale.z = 1.0 - 0.97 * flat
	(page_panels[t] as Node3D).scale.z = 1.0 - 0.97 * flat
	(page_shade.material_override as StandardMaterial3D).albedo_color = Color(0, 0, 0, 0.45 * sin(-a) * (1.0 - 0.5 * absf(a) / PI))
	if turn_anim["t"] >= 1.0:
		leaf.scale = Vector3.ONE
		page_shade.visible = false
		for pk in 3: (page_panels[pk] as Node3D).scale.z = 1.0
		page = t
		var fin: int = turn_anim["final"]
		turn_anim = {}
		_show_pages()
		_refresh()
		if fin != page: _turn_to(fin)

# ================================================================== input
func _ray(pos: Vector2) -> Dictionary:
	var from := cam.project_ray_origin(pos)
	var q := PhysicsRayQueryParameters3D.create(from, from + cam.project_ray_normal(pos) * 5.0)
	q.collide_with_areas = true
	q.collide_with_bodies = false
	return get_world_3d().direct_space_state.intersect_ray(q)

## Where the pointer meets a page panel, in the panel's own coordinates.
func _on_panel(panel: Node3D, pos: Vector2) -> Vector3:
	var pl := Plane(panel.global_basis.z.normalized(), panel.global_position)
	var hit = pl.intersects_ray(cam.project_ray_origin(pos), cam.project_ray_normal(pos))
	if hit == null: return Vector3(INF, INF, INF)
	return panel.global_transform.affine_inverse() * hit

func _grid_cell(pos: Vector2) -> Vector2i:
	var l: Vector3 = grid_root.global_transform.affine_inverse() * (page_panels[0].global_transform * _on_panel(page_panels[0], pos))
	return Vector2i(floori(l.x / CELL), floori(-l.y / CELL))

func _unhandled_input(ev: InputEvent) -> void:
	if pill_view and pill_view.active:
		# the open bottle has the screen: nothing behind it reacts
		if ev is InputEventKey and ev.pressed and (ev as InputEventKey).keycode == KEY_ESCAPE: pill_view.close()
		elif ev is InputEventMouseMotion: pill_view.hover((ev as InputEventMouseMotion).position)
		elif ev is InputEventMouseButton and (ev as InputEventMouseButton).pressed and (ev as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			pill_view.click((ev as InputEventMouseButton).position)
		return
	if ev is InputEventKey and ev.pressed and not ev.echo:
		_key(ev)
		return
	if ev is InputEventMouseButton:
		var mb := ev as InputEventMouseButton
		if mb.pressed and (mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN or mb.button_index == MOUSE_BUTTON_RIGHT):
			if not carry.is_empty(): _rotate_carry(1 if mb.button_index != MOUSE_BUTTON_WHEEL_UP else -1)
			return
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed: _press(mb.position, mb.double_click)
			else: _release(mb.position)
	elif ev is InputEventMouseMotion:
		_motion((ev as InputEventMouseMotion).position, (ev as InputEventMouseMotion).relative)

func _key(ev: InputEventKey) -> void:
	var k := ev.keycode
	if examining:
		match k:
			KEY_ESCAPE: _close_exam()
			KEY_F: exam_q = Quaternion(Vector3.RIGHT, PI) * exam_q
			KEY_Q: exam_q = Quaternion(Vector3.UP, -PI / 8) * exam_q
			KEY_E: exam_q = Quaternion(Vector3.UP, PI / 8) * exam_q
			KEY_W: exam_q = Quaternion(Vector3.RIGHT, -PI / 8) * exam_q
			KEY_S: exam_q = Quaternion(Vector3.RIGHT, PI / 8) * exam_q
		return
	if not carry.is_empty():
		match k:
			KEY_R: _rotate_carry(1)
			KEY_ESCAPE: _cancel_carry()
		return
	if not side_incoming.is_empty() and k == KEY_ESCAPE:
		_leave_held()
		return
	match k:
		KEY_ESCAPE:
			if pocket >= 0: _close_pocket()
		KEY_RIGHT:
			if pocket >= 0: _turn_to(page + 1)
		KEY_LEFT:
			if pocket >= 0: _turn_to(page - 1)
		KEY_ENTER, KEY_SPACE:
			if pocket < 0: _open_pocket(0)
		KEY_F:
			if ped_model: ped_q = Quaternion(Vector3.RIGHT, PI) * ped_q; ped_touched = true
		KEY_Q, KEY_E:
			if ped_model: ped_q = Quaternion(Vector3.UP, (PI if k == KEY_E else -PI) / 8) * ped_q; ped_touched = true
	if debug_keys: _debug_key(k)

func _debug_key(k: Key) -> void:
	var bench: Array = inv.cfg["bench"]
	if k >= KEY_1 and k <= KEY_9:
		var i := int(k - KEY_1)
		if i < bench.size():
			var b: Array = bench[i]
			_pickup(b[0], int(b[1]))
		return
	match k:
		KEY_K:
			var id := inv.find_next_keepsake()
			_msg("Kept: %s." % inv.archive_entry(id)["title"] if id != "" else "Nothing left to find.")
			_refresh()
		KEY_H:
			inv.cond = maxi(0, inv.cond - 1); _msg("Shoved."); _refresh()
		KEY_C:
			inv.chapter = (inv.chapter + 1) % inv.cfg["chapters"].size(); _refresh()
			_msg("%s. The date plate on the bag changed." % inv.cfg["chapters"][inv.chapter]["name"])
		KEY_U:
			inv.locked = 0; _msg("Bigger pack: the BAG row is open."); _refresh()
		KEY_0:
			var b0: Array = inv.cfg["bench"][9]
			_pickup(b0[0], int(b0[1]))
		KEY_P:
			var ids: Array = inv.cfg["pills"].keys()
			_pickup(ids[randi() % ids.size()], 1)
		KEY_BACKSPACE:
			side_hold = -1; side_incoming = {}; _cancel_carry(); sel = -1; inv.reset(); _msg("Reset.")

func _press(pos: Vector2, dbl: bool) -> void:
	if examining:
		if dbl: exam_q = Quaternion(Vector3.RIGHT, PI) * exam_q
		turning = "exam"
		return
	# the bag's handles
	var hit := _ray(pos)
	if hit and hit["collider"].has_meta("side"):
		if side_hold >= 0:
			_side_click(hit["collider"].get_meta("side"))
			return
		side_press = hit["collider"].get_meta("side")
		side_drag_px = pos
		return
	if hit and hit["collider"].has_meta("handle"):
		if not closures[_hidx(hit["collider"].get_meta("handle"))].get("auto", {}).is_empty(): return
		drag_handle = hit["collider"].get_meta("handle")
		drag_start = pos
		drag_v0 = closures[_hidx(drag_handle)]["v"]
		drag_moved = false
		closures[_hidx(drag_handle)]["drag"] = true
		closures[_hidx(drag_handle)]["auto"] = {}     # a hand on the flap takes over from any animation
		drag_last_t = Time.get_ticks_msec() / 1000.0
		return
	if pocket < 0 or not turn_anim.is_empty(): return
	var lp := _on_panel(page_panels[page], pos)
	# page corners: drag to turn
	if absf(lp.y + PAGE.y * 0.5) < 0.05 and absf(absf(lp.x) - PAGE.x * 0.5) < 0.07:
		var dir := 1 if lp.x > 0 else -1
		if (dir == 1 and page < 2) or (dir == -1 and page > 0):
			page_drag = {"dir": dir, "y0": pos.y}
			turn_anim = {"from": page, "to": page + dir, "t": 0.0, "final": page + dir, "held": true}
			_start_turn()
			return
	if page == 0:
		# the Inspect model
		if pedestal.global_position.distance_to(page_panels[0].global_transform * lp) < 0.07 and ped_model:
			if dbl: ped_q = Quaternion(Vector3.RIGHT, PI) * ped_q
			turning = "ped"; ped_touched = true
			return
		var sk := _side_hit(pos)
		if sk >= 0:
			side_press = sk
			_side_click(sk)
			return
		if side_hold >= 0:
			side_hold = -1; _build_sides()
		var c := _grid_cell(pos)
		if not carry.is_empty(): _drop_carry(c); return
		var it := inv.occupant(c)
		if it.is_empty():
			if inv.in_bounds(c): sel = -1; _render_detail(); _highlight_sel()
			return
		if dbl and sel == it["uid"]:
			_rotate_in_place(it); return
		if sel != it["uid"]:
			sel = it["uid"]; drop_arm = -1; _render_detail(); _highlight_sel(); return
		_pick_up(it, c)
	elif page == 1:
		_kit_press(pos)
	elif page == 2 and keep_ped.get_child_count() > 0 and keep_ped.global_position.distance_to(page_panels[2].global_transform * lp) < 0.08:
		turning = "keep"

func _release(pos: Vector2) -> void:
	turning = ""
	if side_press >= 0:
		# dragged from one strap to the other: move it there in one go
		var to := _side_hit(pos) if pocket == 0 and page == 0 else -1
		if to < 0: to = _side_on_bag(pos)
		var from := side_press
		side_press = -1
		if to >= 0 and to != from and not inv.sides[from].is_empty():
			inv.swap_sides()
			side_hold = -1
			sel = inv.sides[to]["uid"]
			_msg("Moved to the %s strap." % ("left" if to == 0 else "right"))
			_build_sides(); _render_detail()
		return
	if not kit_drag.is_empty():
		_kit_release(pos)
		return
	if not page_drag.is_empty():
		var done: bool = turn_anim.get("t", 0.0) > 0.35
		if done: turn_anim["held"] = false
		else:
			var f: int = turn_anim["from"]
			turn_anim = {}
			page_shade.visible = false
			for k in 3: (page_panels[k] as Node3D).scale.z = 1.0
			pocket = f
			page = f
			for k in 3: _work(k, 1.0 if k == f else 0.0)
			_show_pages(); _refresh()
		page_drag = {}
		return
	if drag_handle == "": return
	var i := _hidx(drag_handle)
	var c: Dictionary = closures[i]
	c["drag"] = false
	var open: bool
	if not drag_moved:
		# a click: work the closure at a hand's pace, then open (or shut) the pocket
		drag_handle = ""
		c["drag"] = false
		var to := 1.0 if pocket != i else 0.0
		if to > 0.5 and pocket >= 0:
			# switching pouches: the page flips now, while this pouch opens and the last one closes
			_goto_page(i)
			return
		var dur: float = HAND_TIME[i] * absf(to - c["v"])
		var done := func() -> void:
			if to > 0.5:
				if pocket < 0: _open_pocket(i)
				else: _goto_page(i)
			elif pocket == i: _close_pocket()
		c["auto"] = {"from": c["v"], "to": to, "t": 0.0, "dur": maxf(dur, 0.05), "done": done}
		if to > 0.5: c["auto"]["reveal_at"] = REVEAL_AT
		if to > 0.5 and pocket < 0: _bag_move(true)
		elif to < 0.5 and pocket == i: _bag_move(false)
		return
	elif c["vel"] > 1.4: open = true
	elif c["vel"] < -1.4: open = false
	else: open = c["v"] > 0.42
	drag_handle = ""
	if open:
		if pocket < 0: _open_pocket(i)
		else: _goto_page(i)
	elif pocket == i: _close_pocket()
	else:
		c["target"] = 0.0
		if pocket < 0: _bag_move(false)

func _hidx(h: String) -> int: return {"lid": 0, "zip": 1, "front": 2}[h]

func _motion(pos: Vector2, rel: Vector2) -> void:
	_hand(pos)
	match turning:
		"exam": exam_q = Quaternion(Vector3.UP, rel.x * 0.012) * Quaternion(Vector3.RIGHT, rel.y * 0.012) * exam_q; return
		"ped": ped_q = Quaternion(Vector3.UP, rel.x * 0.012) * Quaternion(Vector3.RIGHT, rel.y * 0.012) * ped_q; return
		"keep": keep_ped.quaternion = Quaternion(Vector3.UP, rel.x * 0.012) * Quaternion(Vector3.RIGHT, rel.y * 0.012) * keep_ped.quaternion; return
	if not page_drag.is_empty():
		var h := cam.unproject_position(book.global_position - Vector3(0, PAGE.y * 0.5, 0)).y - cam.unproject_position(book.global_position + Vector3(0, PAGE.y * 0.5, 0)).y
		turn_anim["t"] = clampf((page_drag["y0"] - pos.y) / maxf(h, 1.0), 0.0, 1.0)
		return
	if drag_handle != "":
		var i := _hidx(drag_handle)
		var c: Dictionary = closures[i]
		var d := pos - drag_start
		if d.length() > 4: drag_moved = true
		var amount := 0.0
		match drag_handle:
			"lid": amount = -d.y / 150.0
			"zip": amount = d.x / 230.0
			"front": amount = d.y / 120.0
		var nv := clampf(drag_v0 + amount, 0.0, 1.0)
		var now := Time.get_ticks_msec() / 1000.0
		var dts := maxf(0.008, now - drag_last_t)
		drag_last_t = now
		c["vel"] = c["vel"] * 0.4 + ((nv - c["v"]) / dts) * 0.6
		c["v"] = nv
		if pocket < 0 and nv > 0.2: _bag_move(true)
		elif pocket < 0 and nv < 0.1: _bag_move(false)
		return
	if not kit_drag.is_empty():
		_kit_motion(pos)
		return
	if not carry.is_empty() and page == 0: _move_carry(pos)

# ---------------------------------------------------------------- carrying
func _pick_up(it: Dictionary, grab: Vector2i) -> void:
	inv.items.erase(it)
	var node: Node3D = item_nodes[it["uid"]]
	item_nodes.erase(it["uid"])
	carry = {"it": it, "from": {"x": it["x"], "y": it["y"], "rot": it["rot"]}, "node": node, "off": grab - Vector2i(it["x"], it["y"])}
	node.position.z = 0.05
	_render_detail()
	_highlight_sel()
	_msg("Holding: %s. Click to put it down · R turns it · Esc puts it back." % inv.item_name(it["id"]))

## Picks something up: it goes where it fits (stacks, then free space, or a free strap for a long arm).
## If it doesn't all fit, the pack opens on Supplies with what's left held, so the player can make room,
## swap it for something already packed, or leave it.
func _pickup(id: String, qty: int, extra: Dictionary = {}) -> void:
	if inv.is_pill(id):
		# loose pills go into the pill bottle, never the grid
		var rest := inv.add(id, qty)
		if rest == qty: _msg("No pill bottle to put them in." if inv.bottle().is_empty() else "The pill bottle is full.")
		else: _msg("Into the pill bottle: %s." % inv.item_name(id))
		return
	var left := inv.add(id, qty, extra)
	if left <= 0:
		_msg("Picked up: %s." % inv.item_name(id))
		return
	var it := {"uid": inv.next_uid, "id": id, "qty": left, "x": 0, "y": 0, "rot": 0}
	for k in extra: it[k] = extra[k]
	inv.next_uid += 1
	_cancel_carry()
	if pocket < 0: _open_pocket(0)
	elif page != 0: _goto_page(0)
	if inv.is_side(id):
		it.erase("x"); it.erase("y"); it.erase("rot")
		side_incoming = it
		sel = -1
		_build_sides(); _render_detail()
		return
	var node := _item_node(it)
	grid_root.add_child(node)
	carry = {"it": it, "from": {}, "node": node, "off": Vector2i.ZERO, "new": true}
	node.position.z = 0.05
	_render_detail(); _highlight_sel()
	_move_carry(get_viewport().get_mouse_position())

## Leaves the held item (or the long arm waiting for a strap) behind. With no world to put it in yet, it is gone.
func _leave_held() -> void:
	if not side_incoming.is_empty():
		_msg("Left the %s." % inv.item_name(side_incoming["id"]))
		side_incoming = {}
	elif not carry.is_empty():
		var it: Dictionary = carry["it"]
		if inv.D(it["id"]).get("noDrop", false): return
		for k in inv.eq:
			if inv.eq[k] == it["uid"]: inv.eq[k] = -1
		carry["node"].queue_free()
		carry = {}
		_msg("Left the %s." % inv.item_name(it["id"]))
	inv.changed.emit()

func _carry_origin(c: Vector2i) -> Vector2i:
	var off: Vector2i = carry["off"]
	var fp := inv.footprint(carry["it"]["id"], carry["it"]["rot"])
	off = Vector2i(mini(off.x, fp.x - 1), mini(off.y, fp.y - 1))
	return c - off

func _move_carry(pos: Vector2) -> void:
	var c := _grid_cell(pos)
	var it: Dictionary = carry["it"]
	var o := _carry_origin(c)
	var node: Node3D = carry["node"]
	var target := _item_center(it, o.x, o.y, it["rot"])
	node.position = Vector3(target.x, target.y, 0.05)
	for h in hl_root.get_children(): h.queue_free()
	var ev := inv.evaluate(it, o.x, o.y, it["rot"])
	var col: Color = {"place": Color(0.5, 0.85, 0.45, 0.65), "stack": Color(0.4, 0.6, 0.95, 0.65), "swap": Color(0.95, 0.8, 0.3, 0.65), "no": Color(0.9, 0.3, 0.25, 0.65)}[ev["kind"]]
	for cc in inv.cells_of(it, o.x, o.y, it["rot"]):
		if inv.in_bounds(cc): _hl(cc, col)

func _rotate_carry(dir: int) -> void:
	var it: Dictionary = carry["it"]
	if inv.distinct_rots(it["id"]) <= 1: return
	it["rot"] = posmod(it["rot"] + dir, 4)
	var node: Node3D = carry["node"]
	node.rotation.z = -it["rot"] * PI * 0.5
	_move_carry(get_viewport().get_mouse_position())

func _drop_carry(c: Vector2i) -> void:
	var it: Dictionary = carry["it"]
	var o := _carry_origin(c)
	var ev := inv.evaluate(it, o.x, o.y, it["rot"])
	match ev["kind"]:
		"no":
			_msg("It doesn't fit there.")
			return
		"place":
			it["x"] = o.x; it["y"] = o.y
			inv.items.append(it)
			carry["node"].queue_free()
			carry = {}
			sel = it["uid"]
			inv.changed.emit()
		"stack":
			var t: Dictionary = ev["target"]
			var n := mini(it["qty"], inv.cap(t["id"]) - t["qty"])
			t["qty"] += n
			it["qty"] -= n
			if it["qty"] <= 0:
				carry["node"].queue_free(); carry = {}; sel = t["uid"]; inv.changed.emit()
			else:
				inv.changed.emit(); _msg("Stacked %d. Holding the rest." % n)
		"swap":
			var t: Dictionary = ev["target"]
			it["x"] = o.x; it["y"] = o.y
			inv.items.erase(t)
			inv.items.append(it)
			carry["node"].queue_free()
			carry = {}
			sel = it["uid"]
			inv.changed.emit()
			var tn: Node3D = item_nodes.get(t["uid"])
			if tn == null:
				tn = _item_node(t); grid_root.add_child(tn)
			carry = {"it": t, "from": {}, "node": tn, "off": Vector2i.ZERO, "new": true}
			item_nodes.erase(t["uid"])
			tn.rotation.z = -t["rot"] * PI * 0.5
			_msg("Swapped. Holding: %s." % inv.item_name(t["id"]))
			_render_detail()
			_move_carry(get_viewport().get_mouse_position())

func _cancel_carry() -> void:
	if carry.is_empty(): return
	if carry.get("new", false):
		# it has no place in the pack to go back to: try for one, else leave it
		var spot := inv.find_spot(carry["it"]["id"], carry["it"]["rot"])
		if spot.is_empty():
			_leave_held(); return
		carry["from"] = spot
	var it: Dictionary = carry["it"]
	var f: Dictionary = carry["from"]
	it["x"] = f["x"]; it["y"] = f["y"]; it["rot"] = f["rot"]
	if inv.evaluate(it, it["x"], it["y"], it["rot"])["kind"] != "place":
		var spot := inv.find_spot(it["id"], it["rot"])
		if spot.is_empty():
			_msg("No room to put it back. Find a space for it."); return
		it["x"] = spot["x"]; it["y"] = spot["y"]; it["rot"] = spot["rot"]
	inv.items.append(it)
	carry["node"].queue_free()
	carry = {}
	inv.changed.emit()
	_msg("Put it back.")

func _rotate_in_place(it: Dictionary) -> void:
	for dr in [1, 2, 3]:
		var r: int = (it["rot"] + dr) % 4
		if inv.evaluate(it, it["x"], it["y"], r)["kind"] == "place":
			it["rot"] = r
			inv.changed.emit()
			return
	_msg("No room to turn it here.")

# ---------------------------------------------------------------- examine
## Use on the pill bottle: the bottle comes up out of its cell and opens toward you.
func _open_bottle(it: Dictionary) -> void:
	var holder: Node3D = item_nodes.get(it["uid"])
	if not holder: return
	var m: Node3D = holder
	if holder.get_meta("is3d", false) and holder.get_child_count() > 0 and holder.get_child(0).get_child_count() > 0:
		m = holder.get_child(0).get_child(0)
	detail.visible = false
	if ped_model: ped_model.visible = false
	pill_view.open(m)
	_hud()

## A pill chosen in the bottle: what it does (amounts are placeholders until the item data defines them).
func _take_pill(id: String) -> void:
	var p: Dictionary = inv.cfg["pills"][id]
	if p.has("heal") and inv.cond >= 2:
		pill_view.take_result(id, false, "She's fine. Save it.")
		return
	inv.take_pill(id)
	if p.has("heal"): inv.cond = mini(2, inv.cond + int(p["heal"]))
	if p.get("status", "") == "dampened": dampened = true
	pill_view.take_result(id, true, p["msg"])
	_refresh()

func _open_exam(id: String) -> void:
	examining = true
	exam.visible = true
	if exam_model: exam_model.queue_free()
	exam_model = _model(id, 0.075, 0.075, true)
	exam_model.position = Vector3(-0.06, 0, 0.02)
	exam.add_child(exam_model)
	exam_q = Quaternion(Basis.from_euler(Vector3(deg_to_rad(18), deg_to_rad(-30), 0)))
	_clear(exam_ui)
	_lbl(exam_ui, inv.item_name(id), 20, Color("#e9dcc2"))
	var t := _para(exam_ui, inv.D(id).get("desc", ""), 13, Color("#cfc5b2"), 300)
	t.custom_minimum_size = Vector2(300, 0)
	exam_ui.visible = true
	_hud()

func _close_exam() -> void:
	examining = false
	exam.visible = false
	exam_ui.visible = false
	_hud()

# ================================================================== every frame
func _process(dt: float) -> void:
	# closures: a spring toward open or shut, with a little overshoot
	for i in 3:
		var c: Dictionary = closures[i]
		var au: Dictionary = c.get("auto", {})
		if not au.is_empty():
			au["t"] = minf(1.0, au["t"] + dt / au["dur"])
			var t: float = au["t"]
			c["v"] = lerpf(au["from"], au["to"], t * t * (3.0 - 2.0 * t))
			c["vel"] = 0.0
			# a click reveals its page partway through the opening, not after it
			if au.has("reveal_at") and not au.get("revealed", false) and t >= au["reveal_at"]:
				au["revealed"] = true
				(au["done"] as Callable).call()
			if t >= 1.0:
				c["auto"] = {}
				c["target"] = au["to"]
				if not au.get("revealed", false): (au["done"] as Callable).call()
		elif not c["drag"]:
			var acc: float = (c["target"] - c["v"]) * 140.0 - c["vel"] * 16.0
			c["vel"] += acc * dt
			c["v"] = clampf(c["v"] + c["vel"] * dt, -0.05, 1.06)
	var pv := Vector3(closures[0]["v"], closures[1]["v"], closures[2]["v"])
	if not pv.is_equal_approx(last_pose):        # only re-pose (96 zipper teeth and all) when something moved
		last_pose = pv
		BackpackMesh.pose(parts, pv.x, pv.y, pv.z)
	_step_turn(dt)
	# models that turn
	if ped_model:
		if not ped_touched: ped_q = Quaternion(Vector3.UP, dt * 0.6) * ped_q
		ped_model.quaternion = ped_model.quaternion.slerp(ped_q, 1.0 - exp(-dt * 12.0))
	if kit_ghost and is_instance_valid(kit_ghost):
		kit_ghost.rotate_y(dt * 0.8)
		kit_ghost.position.y = KIT_OUT.y + sin(Time.get_ticks_msec() * 0.002) * 0.003
	if exam_model and examining:
		exam_model.quaternion = exam_model.quaternion.slerp(exam_q, 1.0 - exp(-dt * 12.0))
	_place_overlays()

## Keeps the 2D parts of each page over the 3D page as the book moves.
func _place_overlays() -> void:
	var idle: bool = book.visible and turn_anim.is_empty() and not examining and not (pill_view != null and pill_view.active)
	detail.visible = idle and page == 0
	kit_ui.visible = idle and page == 1
	keep_ui.visible = idle and page == 2
	if detail.visible:
		detail.position = _screen(page_panels[0], Vector3(0.07, -0.0, 0.0))
	if kit_ui.visible:
		kit_ui.get_node("Parts").position = _screen(page_panels[1], Vector3(-0.255, 0.178, 0))
		kit_ui.get_node("Result").position = _screen(page_panels[1], Vector3(-0.09, -0.03, 0))
	if keep_ui.visible:
		keep_ui.get_node("List").position = _screen(page_panels[2], Vector3(-0.26, 0.18, 0))
		if keep_ui.has_node("View"): keep_ui.get_node("View").position = _screen(page_panels[2], Vector3(0.0, 0.19, 0))

# ================================================================== preview renders
## Opens the pack on Supplies with the pill bottle selected and presses Use.
func _use_bottle() -> void:
	if pocket != 0: _open_pocket(0)
	await get_tree().create_timer(1.8).timeout
	sel = inv.bottle()["uid"]
	_render_detail()
	_act("use")

func _shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var snap := func(name: String) -> void:
		await get_tree().create_timer(0.9).timeout
		get_viewport().get_texture().get_image().save_png(dir.path_join(name + ".png"))
	await snap.call("01_closed")
	bag.rotation.y = deg_to_rad(-38)
	await snap.call("01a_three_quarter")
	bag.rotation.y = deg_to_rad(90)
	await snap.call("01d_side")
	bag.rotation.y = deg_to_rad(-30)
	var cam_home := cam.transform
	cam.position = bag.global_position + Vector3(0.05, -0.33, 0.62) * bag.scale.x
	cam.look_at(bag.global_position + Vector3(0, -0.45, 0) * bag.scale.x)
	await snap.call("01e_base_band")
	cam.transform = cam_home
	bag.rotation.y = 0.0
	# close-ups: the buckle half undone, then the zipper half open
	var home := cam.transform
	cam.position = bag.global_position + Vector3(0, -0.2, 0.42)
	closures[0]["v"] = BackpackMesh.UNBUCKLE * 0.55
	closures[0]["drag"] = true
	await snap.call("01b_unbuckling")
	closures[0]["v"] = 0.0
	closures[1]["v"] = 0.55
	closures[1]["drag"] = true
	cam.position = bag.global_position + Vector3(-0.02, -0.31, 0.36)
	await snap.call("01c_zipper_half_open")
	closures[1]["v"] = 0.0
	closures[1]["drag"] = false
	closures[0]["drag"] = false
	cam.transform = home
	closures[0]["v"] = 0.5
	closures[0]["drag"] = true
	await snap.call("02_lid_half_open")
	# from the side, so the lid's rows can be seen rolling back, and the front flap folding
	cam.position = bag.global_position + Vector3(0.42, -0.05, 0.42)
	cam.look_at(bag.global_position + Vector3(0, -0.12, 0.05))
	closures[0]["v"] = 0.68
	closures[2]["v"] = 0.45
	closures[2]["drag"] = true
	await snap.call("02b_flaps_folding")
	closures[2]["v"] = 0.0
	closures[2]["drag"] = false
	cam.transform = home
	closures[0]["drag"] = false
	_open_pocket(0)
	sel = inv.items[0]["uid"]
	_refresh()
	await snap.call("03_supplies")
	var it: Dictionary = inv.items[1]
	_pick_up(it, Vector2i(it["x"], it["y"]))
	_move_carry(cam.unproject_position(grid_root.global_transform * Vector3(3.5 * CELL, -3.5 * CELL, 0)))
	await snap.call("04_carrying")
	_cancel_carry()
	inv.add("pump_shotgun", 1)
	inv.add("baseball_bat", 1)
	sel = inv.sides[0]["uid"]
	_refresh()
	await snap.call("04b_side_straps")
	var home2 := cam.transform
	_close_pocket()
	await get_tree().create_timer(1.2).timeout
	await snap.call("04c_bag_with_long_weapons")
	cam.position = bag.global_position + Vector3(0.62, 0.12, 0.62)
	cam.look_at(bag.global_position + Vector3(0, 0.02, 0))
	await snap.call("04d_bag_side_view")
	var m0: Vector3 = (parts["side_mounts"][0] as Node3D).global_position
	cam.position = m0 + Vector3(-0.42, 0.05, 0.42) * bag.scale.x
	cam.look_at(m0 + Vector3(0, -0.02, 0) * bag.scale.x)
	await snap.call("04e_side_strap_closeup")
	cam.transform = home2
	_open_pocket(0)
	await get_tree().create_timer(1.2).timeout
	_turn_to(1)
	await get_tree().create_timer(0.05).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir.path_join("03b_page_flip.png"))
	await get_tree().create_timer(0.6).timeout
	_goto_page(1)
	await get_tree().create_timer(0.6).timeout
	kit_grid = ["flashlight_dead", "", "battery_half"]
	_grid_to_mat()
	_render_kit()
	await snap.call("05_crafting_kit")
	_close_pocket()
	await get_tree().create_timer(1.6).timeout
	await _click(cam.unproject_position(parts["handles"]["front"].global_position))
	await get_tree().create_timer(0.38).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir.path_join("06a_opening_midway.png"))
	await get_tree().create_timer(1.6).timeout
	_keep_pick("journal")
	await snap.call("06_keepsakes")
	await _click(cam.unproject_position(parts["handles"]["zip"].global_position))
	await get_tree().create_timer(0.2).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir.path_join("06b_switching_pouches.png"))
	await get_tree().create_timer(1.4).timeout
	_goto_page(0)
	await get_tree().create_timer(1.2).timeout
	_open_exam("revolver")
	exam_q = Quaternion(Vector3.RIGHT, PI * 0.8) * exam_q
	await snap.call("07_examine")
	_close_exam()
	# the pill bottle: out of its cell and the cap clicking open, then the open mouth, then going back
	_use_bottle()
	await get_tree().create_timer(1.8 + PillView.T_RISE + PillView.T_CAP * 0.6).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir.path_join("10a_bottle_cap_opening.png"))
	await get_tree().create_timer(1.2).timeout
	var pv_pos := cam.unproject_position((pill_view.pills[pill_view.pills.size() - 1]["node"] as Node3D).global_position)
	pill_view.hover(pv_pos)
	get_viewport().warp_mouse(pv_pos)
	await snap.call("10b_bottle_open_hover")
	pill_view.close()
	await get_tree().create_timer(PillView.T_FACE + PillView.T_CAP * 0.5).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir.path_join("10c_bottle_closing.png"))
	await get_tree().create_timer(1.6).timeout
	inv.reset()
	while inv.add("alcohol", 1) == 0: pass
	_pickup("alcohol", 1)
	await get_tree().create_timer(1.0).timeout
	_move_carry(cam.unproject_position(grid_root.global_transform * Vector3(2.5 * CELL, -1.5 * CELL, 0)))
	await snap.call("08_no_room_pocket")
	_leave_held()
	inv.add("pump_shotgun", 1); inv.add("baseball_bat", 1)
	_pickup("rifle_22", 1)
	await snap.call("09_no_room_straps")
	get_tree().quit()

# ================================================================== frame timing (--perf)
## Prints average and worst frame time for: the bag shut, a pocket opening, page turns and an item being dragged.
func _perf() -> void:
	var measure := func(label: String, secs: float, act: Callable) -> void:
		var times: Array[float] = []
		var calls := 0.0
		var prims := 0.0
		var t0 := Time.get_ticks_usec()
		act.call()
		var last := Time.get_ticks_usec()
		while (Time.get_ticks_usec() - t0) < secs * 1e6:
			await get_tree().process_frame
			var now := Time.get_ticks_usec()
			times.append((now - last) / 1000.0)
			last = now
			calls += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
			prims += Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
		var sum := 0.0
		var worst := 0.0
		for x in times: sum += x; worst = maxf(worst, x)
		var n := maxf(times.size(), 1)
		print("PERF %-11s avg %6.2f ms  worst %6.2f ms  draw calls %4d  triangles %6d" % [label, sum / n, worst, int(calls / n), int(prims / n)])
	await get_tree().create_timer(1.0).timeout
	await measure.call("shut", 2.0, func(): pass)
	await measure.call("opening", 2.0, func(): _click(cam.unproject_position(parts["handles"]["lid"].global_position)))
	await measure.call("page turns", 2.0, func(): _turn_to(2))
	await measure.call("page back", 1.5, func(): _turn_to(0))
	await get_tree().create_timer(0.5).timeout
	await measure.call("drag item", 2.0, func():
		if inv.items.size(): _pick_up(inv.items[0], Vector2i.ZERO))
	_cancel_carry()
	await get_tree().create_timer(0.3).timeout
	await measure.call("pill bottle", 2.0, func(): _use_bottle())
	await measure.call("bottle hover", 1.5, func(): pill_view.hover(get_viewport().get_visible_rect().size * 0.5))
	get_tree().quit()

# ================================================================== a check with real clicks (--selftest)
func _click(pos: Vector2, dbl := false) -> void:
	var d := InputEventMouseButton.new()
	d.button_index = MOUSE_BUTTON_LEFT; d.pressed = true; d.position = pos; d.double_click = dbl
	Input.parse_input_event(d)
	await get_tree().process_frame
	var u := InputEventMouseButton.new()
	u.button_index = MOUSE_BUTTON_LEFT; u.pressed = false; u.position = pos
	Input.parse_input_event(u)
	await get_tree().create_timer(0.1).timeout

func _drag(a: Vector2, b: Vector2, steps := 8) -> void:
	var d := InputEventMouseButton.new()
	d.button_index = MOUSE_BUTTON_LEFT; d.pressed = true; d.position = a
	Input.parse_input_event(d)
	for k in steps:
		var m := InputEventMouseMotion.new()
		m.position = a.lerp(b, (k + 1) / float(steps)); m.relative = (b - a) / float(steps)
		Input.parse_input_event(m)
		await get_tree().process_frame
	var u := InputEventMouseButton.new()
	u.button_index = MOUSE_BUTTON_LEFT; u.pressed = false; u.position = b
	Input.parse_input_event(u)
	await get_tree().create_timer(0.1).timeout

func _keypress(k: Key) -> void:
	var e := InputEventKey.new()
	e.keycode = k; e.pressed = true
	Input.parse_input_event(e)
	await get_tree().create_timer(0.1).timeout

func _cell_px(c: Vector2i) -> Vector2:
	return cam.unproject_position(grid_root.global_transform * Vector3((c.x + 0.5) * CELL, -(c.y + 0.5) * CELL, 0))

func _selftest() -> void:
	var ok := func(name: String, cond: bool) -> void: print(("PASS " if cond else "FAIL ") + name)
	await get_tree().create_timer(0.5).timeout
	var lid_px := cam.unproject_position(parts["handles"]["lid"].global_position)
	await _drag(lid_px, lid_px + Vector2(0, -50), 60)
	for k in 10: await get_tree().process_frame
	await get_tree().create_timer(0.6).timeout
	ok.call("drag the lid a little and let go slowly: it settles shut", pocket == -1 and closures[0]["v"] < 0.1)
	await _drag(lid_px, lid_px + Vector2(0, -170))
	await get_tree().create_timer(0.8).timeout
	ok.call("drag the lid up opens Supplies", pocket == 0 and page == 0)
	var it: Dictionary = inv.items[0]
	await _click(_cell_px(Vector2i(it["x"], it["y"])))
	ok.call("click selects an item", sel == it["uid"])
	await _click(_cell_px(Vector2i(it["x"], it["y"])))
	ok.call("click again picks it up", not carry.is_empty())
	var before: int = carry["it"]["rot"]
	await _keypress(KEY_R)
	ok.call("R turns the held item", carry["it"]["rot"] != before or inv.distinct_rots(carry["it"]["id"]) == 1)
	await _keypress(KEY_R); await _keypress(KEY_R); await _keypress(KEY_R)
	await _click(_cell_px(Vector2i(2, 3)))
	ok.call("click an empty space puts it down", carry.is_empty() and inv.by_uid(it["uid"]).get("y", -1) == 3)
	inv.add("pump_shotgun", 1)
	inv.add("baseball_bat", 1)
	ok.call("long weapons go on the side straps, not in the pocket", inv.sides[0].get("id", "") == "pump_shotgun" and inv.sides[1].get("id", "") == "baseball_bat" and inv.count("pump_shotgun") == 1)
	ok.call("a third long weapon is refused when both straps are full", inv.add("crowbar", 1) == 1)
	var s0 := _screen(page_panels[0], _side_pos(0))
	var s1 := _screen(page_panels[0], _side_pos(1))
	await _click(s0)
	ok.call("click a strap selects what is on it", sel == inv.sides[0]["uid"])
	await _drag(s0, s1, 10)
	ok.call("drag from one strap to the other moves it", inv.sides[1].get("id", "") == "pump_shotgun" and inv.sides[0].get("id", "") == "baseball_bat")
	await get_tree().create_timer(0.4).timeout          # let the bag settle before aiming at it
	var bag_l := cam.unproject_position((parts["side_mounts"][0] as Node3D).global_position)
	await _drag(s1, bag_l, 10)
	ok.call("drag a long arm from its slot onto the bag's other side straps it there", inv.sides[0].get("id", "") == "pump_shotgun" and inv.sides[1].get("id", "") == "baseball_bat")
	var ammo_n := inv.count("ammo")
	inv.add("ammo", 1)
	ok.call("ammo stacks", inv.count("ammo") == ammo_n + 1)
	await _keypress(KEY_RIGHT)
	await get_tree().create_timer(0.8).timeout
	await get_tree().create_timer(0.8).timeout
	ok.call("right arrow turns to the Crafting Kit, opens the zipper, closes the lid", page == 1 and closures[1]["v"] > 0.9 and closures[0]["v"] < 0.1 and closures[2]["v"] < 0.1)
	var tp := func(id: String) -> Vector2: return _screen(page_panels[1], _tray_pos(_tray_ids().find(id)))
	var cp := func(i: int) -> Vector2: return _screen(page_panels[1], _kit_cell_pos(i))
	ok.call("bandages are gone: no item and no recipe", not inv.cfg["items"].has("bandage") and inv.cfg["recipes"].all(func(r): return r["out"]["id"] != "bandage"))
	await _drag(tp.call("flashlight_dead"), cp.call(1), 12)
	ok.call("drag a part from the tray onto the kit", kit_grid[1] == "flashlight_dead" and inv.mat.get("flashlight_dead", 0) == 1)
	ok.call("one part alone shows no preview", kit_ghost == null)
	await _drag(cp.call(1), cp.call(0), 12)
	ok.call("drag a part from square to square", kit_grid[0] == "flashlight_dead" and kit_grid[1] == "")
	await _drag(tp.call("battery_half"), cp.call(2), 12)
	ok.call("a full recipe shows the faded result", kit_ghost != null and is_instance_valid(kit_ghost))
	await _click(_screen(page_panels[1], KIT_OUT))
	await get_tree().create_timer(0.3).timeout
	ok.call("clicking the faded result makes it (a flashlight)", inv.count("flashlight") == 1 and kit_grid.count("") == KIT_N)
	var corner := _screen(page_panels[page], Vector3(PAGE.x * 0.5 - 0.02, -PAGE.y * 0.5 + 0.02, 0))
	await _drag(corner, corner + Vector2(0, -320))
	await get_tree().create_timer(0.8).timeout
	ok.call("dragging the page corner turns to Keepsakes", page == 2)
	await _keypress(KEY_ESCAPE)
	await get_tree().create_timer(0.5).timeout
	ok.call("Esc closes the pack", pocket == -1 and not book.visible)
	await get_tree().create_timer(1.4).timeout   # the pouches close at a hand's pace
	var front_px := cam.unproject_position(parts["handles"]["front"].global_position)
	await _click(front_px)
	await get_tree().create_timer(0.3).timeout
	var flap_v: float = closures[2]["v"]
	var turned := bag.rotation.y
	ok.call("a click on a pocket plays the opening at a hand's pace", flap_v > 0.05 and flap_v < 0.95)
	ok.call("the bag starts moving aside as the flap opens", bag_out and turned > 0.01 and flap_v < 0.95)
	await get_tree().create_timer(0.25).timeout
	ok.call("its page appears before the flap has finished opening", book.visible and page == 2 and not closures[2].get("auto", {}).is_empty())
	await get_tree().create_timer(1.0).timeout
	ok.call("clicking the front pocket opens Keepsakes", pocket == 2 and page == 2)
	await _click(cam.unproject_position(parts["handles"]["zip"].global_position))
	await get_tree().create_timer(0.3).timeout
	ok.call("clicking another pouch flips the page while one closes and the other opens", page == 1 or not turn_anim.is_empty())
	await get_tree().create_timer(1.4).timeout
	ok.call("after switching only that pouch is open", page == 1 and closures[1]["v"] > 0.9 and closures[2]["v"] < 0.1 and closures[0]["v"] < 0.1)
	await _keypress(KEY_ESCAPE)
	await get_tree().create_timer(1.6).timeout
	var zip_px := cam.unproject_position(parts["zip_pull"].global_position)
	await _drag(zip_px, zip_px + Vector2(260, 0))
	await get_tree().create_timer(0.8).timeout
	ok.call("dragging the zipper across opens the Crafting Kit", pocket == 1 and page == 1)
	_open_exam("revolver")
	var q0 := exam_q
	await _keypress(KEY_F)
	ok.call("F flips the examined item", not exam_q.is_equal_approx(q0))
	await _keypress(KEY_ESCAPE)
	ok.call("Esc puts it back", not examining)
	# no room: fill the pocket, then pick up more
	inv.reset()
	while inv.add("alcohol", 1) == 0: pass
	var full_n := inv.count("alcohol")
	_pickup("alcohol", 1)
	await get_tree().create_timer(1.2).timeout
	ok.call("a pickup with no room opens Supplies holding it", pocket == 0 and page == 0 and carry.get("new", false))
	var first: Dictionary = inv.items.filter(func(i): return i["id"] == "alcohol")[0]
	await _click(_cell_px(Vector2i(first["x"], first["y"])))
	ok.call("dropping it onto a packed item swaps them", carry.get("new", false) and carry["it"]["uid"] == first["uid"] and inv.count("alcohol") == full_n)
	await _keypress(KEY_ESCAPE)
	ok.call("Esc leaves the swapped-out one behind (dropped to make room)", carry.is_empty() and inv.count("alcohol") == full_n)
	_pickup("alcohol", 1)
	await get_tree().create_timer(0.3).timeout
	_leave_held()
	ok.call("Leave it leaves the new item behind", carry.is_empty() and inv.count("alcohol") == full_n)
	var gap: Dictionary = inv.items[3]
	inv.remove(gap)
	inv.changed.emit()
	var bat_n := inv.count("batteries")
	_pickup("batteries", 1)
	ok.call("with a space big enough it just goes in", carry.is_empty() and inv.count("batteries") == bat_n + 1)
	inv.add("pump_shotgun", 1); inv.add("baseball_bat", 1)
	_pickup("rifle_22", 1)
	await get_tree().create_timer(0.3).timeout
	ok.call("a long arm with both straps full waits to be swapped", not side_incoming.is_empty())
	await _click(_screen(page_panels[0], _side_pos(0)))
	ok.call("clicking a strap swaps it in and leaves the old one", inv.sides[0].get("id", "") == "rifle_22" and side_incoming.is_empty() and inv.count("pump_shotgun") == 0)
	# the pill bottle
	inv.reset()
	side_incoming = {}
	var cells := inv.used_cells()
	var n0 := inv.pill_total()
	_pickup("quetiapine_tab", 1)
	ok.call("a picked-up pill goes into the bottle, not the grid", inv.pill_total() == n0 + 1 and inv.used_cells() == cells and carry.is_empty())
	_use_bottle()
	await get_tree().create_timer(1.8 + PillView.T_RISE + PillView.T_CAP + PillView.T_FACE + 0.3).timeout
	ok.call("Use on the bottle opens the close-up with its pills", pill_view.active and not pill_view.busy and pill_view.pills.size() == inv.pill_total() and pill_view.exit_btn.visible)
	var reach_all := true
	var kinds_in: Array = (inv.bottle().get("pills", {}) as Dictionary).keys().filter(func(k): return int(inv.bottle()["pills"][k]) > 0)
	for kid in kinds_in:
		var found := false
		for i in pill_view.pills.size():
			var pd: Dictionary = pill_view.pills[i]
			if pd["id"] == kid and pill_view._pick(cam.unproject_position((pd["node"] as Node3D).global_position)) == i:
				found = true
		reach_all = reach_all and found
	ok.call("one of every kind of pill in the bottle can be clicked", reach_all and kinds_in.size() >= 3)
	var top: Node3D = pill_view.pills[pill_view.pills.size() - 1]["node"]
	var at := cam.unproject_position(top.global_position)
	pill_view.hover(at)
	ok.call("hovering a pill shows its name and a short line", pill_view.tip.visible and pill_view.tip_name.text != "" and pill_view.tip_text.text.split(" ").size() < 12)
	inv.cond = 0
	var pills_before := inv.pill_total()
	await _click(at)
	await get_tree().create_timer(0.4).timeout
	ok.call("clicking a pill takes it", inv.pill_total() == pills_before - 1 and pill_view.pills.size() == pills_before - 1)
	await _keypress(KEY_I)
	ok.call("nothing behind the bottle reacts while it is open", pill_view.active)
	pill_view.exit_btn.pressed.emit()
	await get_tree().create_timer(PillView.T_RISE + PillView.T_CAP + PillView.T_FACE + 0.3).timeout
	ok.call("Exit puts the cap on and the bottle back", not pill_view.active and (item_nodes[inv.bottle()["uid"]] as Node3D).get_child(0).get_child(0).visible)
	get_tree().quit()
