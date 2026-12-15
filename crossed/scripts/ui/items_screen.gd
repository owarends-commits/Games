class_name ItemsScreen
extends Control
## The items screen (Tab / I / pad Back), Resident Evil style. The game is paused while it's open.
##
##   +-----------------------------------------------------------------+
##   | [Q] ITEMS(8) KEYS(3) FILES(2) VALUABLES(1) [R]       Tab: close  |
##   | [ NORAH: ECG,  ] [  the selected thing on a   ] [ TAG           ] |
##   | [ condition    ] [  lit turntable, in 3D,     ] [ name          ] |
##   | [ EQUIPPED:    ] [  examine markers on it     ] [ size, what it ] |
##   | [ revolver 3D, ] [                            ] [ is, its stats ] |
##   | [ cylinder     ] [                            ] [               ] |
##   | [slot][slot][slot][slot][slot][slot]   icons rendered from the models |
##   | [slot][slot][slot][slot][slot][slot]                                  |
##   | E: use   X: inspect   ...                            message line     |
##   +-----------------------------------------------------------------+
## Slot icons are stills of the 3D models (baked once, kept for the session); 2D pictures are the fallback.
##
## ITEMS: E opens a small menu (Use / Load / Combine / Inspect). Combine: pick the second item, E again.
## KEYS:  the keys and codes she has. FILES: notes and pictures, E reads them again.
## Arrows / WASD / d-pad move, Q / R (LB / RB) or clicking a tab switches tabs, Esc / B backs out, Tab closes.
## The mouse works too: hover to select, click to choose, right-click to back out, wheel to switch tabs.

signal closed

const TABS := ["ITEMS", "KEYS", "FILES", "VALUABLES"]
const COLS := 6
const ROWS := 2
const SLOT := Vector2(70, 40)
const PANEL := Rect2(6, 6, 468, 348)
const STAGE := Rect2(148, 28, 178, 180)
const INFO := Rect2(330, 28, 128, 180)
const GRID := Rect2(10, 214, 456, 92)
const ACCENT := Color(0.44, 0.71, 0.84)
const FX := preload("res://shaders/ui_screen_fx.gdshader")
const CAT := {"weapon": "WEAPON", "item": "SUPPLY", "key": "KEY", "story": "KEEPSAKE"}

static var _baked := {}         ## icon key -> Texture2D, rendered from the 3D models
const GOLD := Color(0.95, 0.8, 0.42)
const INK := Color(0.88, 0.86, 0.78)
const DIM := Color(0.52, 0.52, 0.46)
const LINE := Color(0.36, 0.33, 0.25)
const BG := Color(0.045, 0.05, 0.045, 0.97)

var d                      ## the Chapter1Director (inventory data and the actions live there)
var tab := 0
var cursor := 0
var pick := ""             ## the first item of a combine
var menu: Array = []       ## the open action menu: [[label, action], ...]
var menu_i := 0
var busy := false          ## an action (inspect, read) is showing over the screen
var msg := ""
var _msg_t := 0.0
var _msg_col := INK
var _t := 0.0
var _mouse_prev := {}
var _last_mouse := Vector2(-1, -1)

var panel: Panel
var status: Control
var preview: ItemViewer
var preview_img: TextureRect
var name_l: Label
var desc_l: Label
var grid: Control
var tabs_c: Control
var hint_l: Label
var msg_l: Label
var _icons := {}
var stage_bg: Control
var info: Control
var equip: ItemViewer
var _baker: ItemViewer
var _bake_q: Array = []
var _baking := false
var _tab_x := 0.0               ## the underline slides between tabs
var _sel_t := 0.0               ## time since the selection changed (the info card fades in)
var _info_rows: Array = []      ## [label, value, kind, extra] lines under the description

func _init(director) -> void:
	d = director

func _ready() -> void:
	size = Vector2(HUD.W, HUD.H)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.62)
	dim.size = size
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(dim)
	panel = Panel.new()
	panel.position = PANEL.position
	panel.size = PANEL.size
	var sb := StyleBoxFlat.new()
	sb.bg_color = BG
	sb.border_color = LINE
	sb.set_border_width_all(1)
	sb.border_width_top = 2
	sb.shadow_color = Color(0, 0, 0, 0.7)
	sb.shadow_size = 6
	panel.add_theme_stylebox_override("panel", sb)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(panel)

	tabs_c = Control.new()
	tabs_c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tabs_c.draw.connect(_draw_tabs)
	tabs_c.size = Vector2(PANEL.size.x, 24)
	panel.add_child(tabs_c)

	status = Control.new()
	status.position = Vector2(10, 28)
	status.size = Vector2(134, 180)
	status.mouse_filter = Control.MOUSE_FILTER_IGNORE
	status.draw.connect(_draw_status)
	panel.add_child(status)
	equip = ItemViewer.new()
	equip.position = Vector2(4, 106)
	equip.size = Vector2(126, 54)
	equip.fit_scale = 1.6
	equip.interactive = false
	equip.caption_box = false
	equip.show_pins = false
	status.add_child(equip)

	# the stage: a lit turntable with a backdrop, a pool of light on the floor and the examine markers
	stage_bg = Control.new()
	stage_bg.position = STAGE.position
	stage_bg.size = STAGE.size
	stage_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stage_bg.clip_contents = true
	stage_bg.draw.connect(_draw_stage)
	panel.add_child(stage_bg)
	preview = ItemViewer.new()
	preview.stage = true
	preview.position = Vector2(1, 1)
	preview.size = STAGE.size - Vector2(2, 14)
	preview.interactive = false
	preview.caption_box = false
	preview.pins_always = true
	preview.fit_scale = 1.15
	stage_bg.add_child(preview)
	preview_img = TextureRect.new()
	preview_img.position = Vector2(14, 24)
	preview_img.size = Vector2(150, 120)
	preview_img.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	preview_img.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	preview_img.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	stage_bg.add_child(preview_img)

	info = Control.new()
	info.position = INFO.position
	info.size = INFO.size
	info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	info.draw.connect(_draw_info)
	panel.add_child(info)
	name_l = _label("", HUD.SERIF, 11, GOLD, info)
	name_l.position = Vector2(6, 20)
	name_l.size = Vector2(INFO.size.x - 12, 30)
	name_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	desc_l = _label("", HUD.MONO, 8, INK, info)
	desc_l.position = Vector2(6, 52)
	desc_l.size = Vector2(INFO.size.x - 12, 80)
	desc_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

	grid = Control.new()
	grid.position = GRID.position
	grid.size = GRID.size
	grid.mouse_filter = Control.MOUSE_FILTER_IGNORE
	grid.draw.connect(_draw_grid)
	panel.add_child(grid)

	var rule := ColorRect.new()
	rule.color = LINE
	rule.position = Vector2(10, 312)
	rule.size = Vector2(PANEL.size.x - 20, 1)
	panel.add_child(rule)
	hint_l = _label("", HUD.MONO, 8, DIM, panel)
	hint_l.position = Vector2(12, 320)
	hint_l.size = Vector2(250, 14)
	msg_l = _label("", HUD.MONO, 9, INK, panel)
	msg_l.position = Vector2(262, 315)
	msg_l.size = Vector2(196, 28)
	msg_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	msg_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

	# icons are stills of the models, rendered off to the side by a viewer of their own
	_baker = ItemViewer.new()
	_baker.position = Vector2(-400, 0)
	_baker.size = Vector2(70, 40)
	_baker.interactive = false
	_baker.caption_box = false
	_baker.show_pins = false
	_baker.spin = false
	_baker.tight_fit = 1.45
	add_child(_baker)

	# the glass over it all
	var fx := ColorRect.new()
	fx.size = size
	fx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = FX
	fx.material = m
	add_child(fx)

	_tab_x = 30.0 + tab * 88.0
	_refresh()
	# open: the panel settles into place
	panel.modulate.a = 0.0
	panel.position.y = PANEL.position.y + 10
	var tw := create_tween().set_parallel()
	tw.tween_property(panel, "modulate:a", 1.0, 0.16)
	tw.tween_property(panel, "position:y", PANEL.position.y, 0.2).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)

func _frame(r: Rect2) -> Panel:
	var p := Panel.new()
	p.position = r.position
	p.size = r.size
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.02, 0.022, 0.02, 0.9)
	sb.border_color = LINE
	sb.set_border_width_all(1)
	p.add_theme_stylebox_override("panel", sb)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(p)
	return p

func _label(t: String, font: Font, sz: int, col: Color, parent: Control) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", sz)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	l.add_theme_constant_override("shadow_offset_x", 1)
	l.add_theme_constant_override("shadow_offset_y", 1)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(l)
	return l

## A short line at the bottom right (what an action did): "Loaded 3. 5 / 5 in the cylinder."
func say(t: String, col := INK, secs := 3.0) -> void:
	msg = t
	_msg_col = col
	_msg_t = secs
	msg_l.text = t
	msg_l.add_theme_color_override("font_color", col)
	msg_l.modulate.a = 1.0

# ------------------------------------------------------------------ data
## [id, name, description, count, icon path] for the current tab
func rows() -> Array:
	var out := []
	match TABS[tab]:
		"ITEMS":
			for k in d.inv.keys():
				if not d.ITEM_DB.has(k) or d.TREASURE_DB.has(k): continue
				out.append([k, d.ITEM_DB[k][0], d.ITEM_DB[k][1], int(d.inv[k]), "docs/" + d.ITEM_DB[k][2]])
		"VALUABLES":
			for k in d.inv.keys():
				if not d.TREASURE_DB.has(k) or not d.ITEM_DB.has(k): continue
				out.append([k, d.ITEM_DB[k][0], d.ITEM_DB[k][1] + "\nWorth about $%d. Sell it to a trader." % d.TREASURE_DB[k], int(d.inv[k]), "docs/" + d.ITEM_DB[k][2]])
		"KEYS":
			for k in d.keys_found:
				out.append([k, d.KEY_DB[k][0], d.KEY_DB[k][1], 1, "docs/item_" + k])
		"FILES":
			for f in d.files_found:
				var fd: Dictionary = d.FILE_DB[f]
				out.append([f, fd["title"], "", 1, fd.get("image", "")])
	return out

func _icon(path: String) -> Texture2D:
	if path == "": return null
	if not _icons.has(path):
		var p := "res://assets/textures/%s.png" % path
		_icons[path] = load(p) if ResourceLoader.exists(p) else null
	return _icons[path]

func _per_page() -> int:
	return 12 if TABS[tab] == "FILES" else COLS * ROWS

## What E offers for an item.
func _actions(id: String) -> Array:
	var a := []
	if Backpack.is_weapon(id) and d.has_method("weapon"):
		if d.weapon() != id: a.append(["Equip", "equip"])
		else: a.append(["Put away", "unequip"])
		if Backpack.is_gun(id) and id != "revolver":
			var w := Backpack.weapon(id)
			if d.inv.get(w["ammo"], 0) > 0 and d.rounds(id) < int(w["capacity"]): a.append(["Reload", "reload"])
	if Backpack.is_ammo(id) and id != "ammo":
		var g := Backpack.gun_for(id)
		if d.inv.has(g): a.append(["Load into %s" % d.ITEM_DB[g][0], "reload_" + g])
	match id:
		"medicine": a.append(["Use", "use"])
		"ammo":
			if d.inv.has("revolver"): a.append(["Load into revolver", "load"])
		"revolver":
			if d.inv.get("ammo", 0) > 0 and d.loaded < 5: a.append(["Reload", "load"])
		"batteries", "battery_half":
			if d.inv.has("flashlight") or d.inv.has("flashlight_dead"): a.append(["Put in flashlight", "battery"])
		"flashlight_dead":
			if d.inv.has("batteries"): a.append(["Put batteries in", "battery"])
	if not d._model_for("ITEMS", id).is_empty():
		a.append(["Inspect", "inspect"])
	a.append(["Combine", "combine"])
	if d.has_method("_drop") and not (id in Backpack.KEEP) and TABS[tab] == "ITEMS":
		a.append(["Drop", "drop"])
	return a

# ------------------------------------------------------------------ input (polled: the tree is paused)
func step() -> void:
	## called every frame by the director while the screen is open; returns when closed via `closed`
	var dt := get_process_delta_time()
	_t += dt
	if _msg_t > 0.0:
		_msg_t -= dt
		if _msg_t <= 0.0:
			var tw := msg_l.create_tween()
			tw.tween_property(msg_l, "modulate:a", 0.0, 0.4)
	status.queue_redraw()
	if busy: return
	var r := rows()
	var n := r.size()
	var moved := false
	var mouse := _mouse_input(r)
	if menu.size() > 0:
		if _pressed("move_forward"): menu_i = (menu_i + menu.size() - 1) % menu.size(); moved = true
		if _pressed("move_back"): menu_i = (menu_i + 1) % menu.size(); moved = true
		if _pressed("interact") or mouse == "click":
			var act: String = menu[menu_i][1]
			menu = []
			_do(act, r[cursor][0])
		elif _pressed("menu_back") or mouse == "back" or _pressed("inventory_close"):
			menu = []
			_blip(0.9)
		if moved: _blip(1.25)
		grid.queue_redraw()
		return
	if _pressed("menu_prev") or mouse == "tab_prev": _switch(-1)
	elif _pressed("menu_next") or mouse == "tab_next": _switch(1)
	elif mouse.begins_with("tab:"): _switch(int(mouse.substr(4)) - tab)
	if _pressed("inventory_close"):
		if pick != "":
			pick = ""; _refresh()
		else:
			closed.emit()
		return
	if _pressed("menu_back") or mouse == "back":
		if pick != "":
			pick = ""; _blip(0.9); _refresh()
		else:
			closed.emit()
		return
	var files: bool = TABS[tab] == "FILES"
	var cols := 2 if files else COLS
	if n > 0:
		var c := cursor
		if _pressed("move_left"): c -= (cols if files else 1)
		if _pressed("move_right"): c += (cols if files else 1)
		if _pressed("move_forward"): c -= (1 if files else cols)
		if _pressed("move_back"): c += (1 if files else cols)
		if files:   # the files list runs down the columns
			pass
		c = clampi(c, 0, n - 1)
		if c != cursor:
			cursor = c
			_blip(1.25)
			_refresh()
	if n == 0: return
	if _pressed("examine"):
		if TABS[tab] != "FILES" or not d._model_for("FILES", r[cursor][0]).is_empty():
			_do("inspect", r[cursor][0])
		return
	if _pressed("interact") or mouse == "click":
		var id: String = r[cursor][0]
		match TABS[tab]:
			"ITEMS":
				if pick != "":
					if pick == id:
						pick = ""
						_blip(0.9)
					else:
						var a: String = pick
						pick = ""
						d._combine(a, id)
					_refresh()
				else:
					menu = _actions(id)
					menu_i = 0
					_blip(1.1)
					grid.queue_redraw()
			"KEYS":
				if not d._model_for("KEYS", id).is_empty(): _do("inspect", id)
				else: say(d.KEY_DB[id][1], INK, 4.0)
			"FILES":
				_do("read", id)
			"VALUABLES":
				say(r[cursor][2], INK, 5.0)

func _pressed(a: String) -> bool:
	if a == "inventory_close":
		return Input.is_action_just_pressed("inventory")
	return InputMap.has_action(a) and Input.is_action_just_pressed(a)

func _switch(by: int) -> void:
	if by == 0: return
	tab = (tab + by + TABS.size()) % TABS.size()
	cursor = 0
	pick = ""
	menu = []
	_blip(1.2)
	_refresh()

func _blip(p := 1.0) -> void:
	if d.audio: d.audio.sfx("ui_blip", -14.0, p)

## Mouse: hover selects, left click = E, right click = back, wheel / tab labels switch tabs.
func _mouse_input(r: Array) -> String:
	var m := get_local_mouse_position()
	var click := _edge(MOUSE_BUTTON_LEFT)
	var back := _edge(MOUSE_BUTTON_RIGHT)
	var up := _edge(MOUSE_BUTTON_WHEEL_UP)
	var down := _edge(MOUSE_BUTTON_WHEEL_DOWN)
	var moved := m.distance_to(_last_mouse) > 0.5
	_last_mouse = m
	var lp := m - panel.position
	if menu.size() > 0:
		var mr := _menu_rect()
		for i in menu.size():
			if Rect2(mr.position + Vector2(0, 4 + i * 13), Vector2(mr.size.x, 13)).has_point(lp - grid.position):
				if moved and menu_i != i:
					menu_i = i; grid.queue_redraw()
				if click: return "click"
		if back: return "back"
		if click and not mr.has_point(lp - grid.position): return "back"
		return ""
	if back: return "back"
	if up: return "tab_prev"
	if down: return "tab_next"
	for i in TABS.size():
		if _tab_rect(i).has_point(lp) and click:
			return "tab:%d" % i
	var g := lp - grid.position
	for i in r.size():
		if _slot_rect(i).has_point(g):
			if moved and cursor != i:
				cursor = i
				_refresh()
			if click: return "click"
	return ""

func _edge(b: int) -> bool:
	var now := Input.is_mouse_button_pressed(b)
	var was: bool = _mouse_prev.get(b, false)
	_mouse_prev[b] = now
	return now and not was

func _do(act: String, id: String) -> void:
	if act.begins_with("reload_"):
		_reload_gun(act.substr(7))
		act = "_done"
	match act:
		"equip":
			d._equip(id)
		"unequip":
			d._unequip()
		"reload":
			_reload_gun(id)
		"drop":
			d._drop(id)
		"use":
			d._use_medicine()
		"load":
			d._combine("ammo", "revolver")
		"battery":
			if id == "flashlight_dead":
				d._combine("batteries", "flashlight_dead")
			elif d.inv.has("flashlight_dead"):
				d._combine(id, "flashlight_dead")
			else:
				d._combine(id, "flashlight")
		"combine":
			pick = id
			say("Combine with... (choose another item, E)", Color(0.6, 0.78, 0.95), 4.0)
			_blip(1.3)
		"inspect":
			var r := rows()
			var spec: Array = d._model_for(TABS[tab], id)
			if spec.is_empty(): return
			busy = true
			visible = false
			await d._inspect(spec[0], spec[1], r[cursor][1], "" if TABS[tab] == "FILES" else r[cursor][2])
			visible = true
			busy = false
		"read":
			busy = true
			visible = false
			await d._doc_view(id)
			visible = true
			busy = false
	# items can disappear (used up, combined)
	cursor = clampi(cursor, 0, max(0, rows().size() - 1))
	_refresh()

## Load a gun from the backpack's ammo for it (the revolver goes through the old combine).
func _reload_gun(g: String) -> void:
	if g == "revolver":
		d._combine("ammo", "revolver")
		return
	var w := Backpack.weapon(g)
	var cap := int(w["capacity"])
	var have: int = d.inv.get(w["ammo"], 0)
	var k: int = mini(cap - d.rounds(g), have)
	if k <= 0:
		say("It's already full." if have > 0 else "No ammo for it.", Color(0.8, 0.8, 0.75), 2.0)
		return
	d.set_rounds(g, d.rounds(g) + k)
	d._take(w["ammo"], k)
	if d.audio: d.audio.sfx("gun_cock", -6.0)
	say("Loaded %d. %d / %d in the %s." % [k, d.rounds(g), cap, String(d.ITEM_DB[g][0]).to_lower()], Color(0.95, 0.85, 0.55), 2.4)

# ------------------------------------------------------------------ drawing
func _refresh() -> void:
	tabs_c.queue_redraw()
	grid.queue_redraw()
	status.queue_redraw()
	info.queue_redraw()
	stage_bg.queue_redraw()
	_sel_t = 0.0
	_info_rows = []
	var r := rows()
	var files: bool = TABS[tab] == "FILES"
	_update_equip()
	if r.is_empty():
		name_l.text = ""
		desc_l.text = ["Nothing in her pockets yet.", "No keys or codes yet.", "Nothing found yet.\nNotes and pictures she finds are kept here.", "Nothing of value yet."][tab]
		desc_l.position.y = 22.0
		preview.visible = false
		preview_img.texture = null
	else:
		cursor = clampi(cursor, 0, r.size() - 1)
		var row: Array = r[cursor]
		name_l.text = row[1] + (("  x%d" % row[3]) if row[3] > 1 else "")
		var dsc: String = row[2]
		if files: dsc = _file_summary(row[0])
		desc_l.text = dsc
		var spec: Array = d._model_for(TABS[tab], row[0])
		if not spec.is_empty():
			preview.visible = true
			preview_img.texture = null
			if preview.key != spec[0] or not spec[1].is_empty():
				preview.show_item(spec[0], spec[1])
		else:
			preview.visible = false
			preview_img.texture = _icon(row[4])
		_info_rows = _facts(row, spec)
		desc_l.position.y = 22.0 + 14.0 * name_l.get_line_count() + 4.0
	desc_l.modulate.a = 0.0
	name_l.modulate.a = 0.0
	hint_l.text = _hints(r)
	_queue_icons(r)

## Facts under the description: [label, value, kind, amount] (kind: text / pips / bar / badge).
func _facts(row: Array, spec: Array) -> Array:
	var f := []
	var id: String = row[0]
	if Backpack.is_gun(id) and d.has_method("rounds"):
		var w := Backpack.weapon(id)
		f.append(["Loaded", "%d / %d" % [d.rounds(id), w["capacity"]], "pips", d.rounds(id), int(w["capacity"])])
		f.append(["Spare", str(int(d.inv.get(w["ammo"], 0))), "text", 0])
	for b in Backpack.bars(id):
		f.append([b[0], "", "bar", b[1]])
	if Backpack.is_weapon(id) and d.has_method("weapon") and d.weapon() == id:
		f.append(["In her hands", "", "badge_eq", 0])
	match id:
		"revolver":
			pass
		"ammo":
			f.append(["Rounds", str(row[3]), "text", 0])
			if d.inv.has("revolver"): f.append(["In the cylinder", "%d / 5" % d.loaded, "pips", d.loaded, 5])
		"flashlight":
			f.append(["Charge", "%d%%" % int(d.light_charge), "bar", d.light_charge / 100.0])
		"flashlight_dead":
			f.append(["Charge", "empty", "bar", 0.0])
		"medicine":
			f.append(["Effect", "heals a little", "text", 0])
	if TABS[tab] == "VALUABLES" and d.TREASURE_DB.has(id):
		f.append(["Worth", "about $%d" % d.TREASURE_DB[id], "text", 0])
	if not spec.is_empty() and preview.model:
		var sz: Vector3 = preview.model.get_meta("size", Vector3.ZERO)
		if sz != Vector3.ZERO:
			f.append(["Size", "%d x %d cm" % [roundi(maxf(sz.x, sz.z) * 100.0), roundi(sz.y * 100.0) if sz.y > 0.03 else roundi(minf(sz.x, sz.z) * 100.0)], "text", 0])
		var n := 0
		for p in preview.model.get_meta("pins", []):
			if p["kind"] == "examine": n += 1
		if n > 0: f.append(["Details", "%d  [X]" % n, "badge", n])
	return f

func _category(id: String) -> String:
	match TABS[tab]:
		"FILES": return "FILE"
		"VALUABLES": return "VALUABLE"
		"KEYS": return "KEY" if ItemModels.has(id) else "CODE"
	return CAT.get(String(ItemModels.item(id).get("cat", "item")), "SUPPLY")

## The equipped slot: the weapon in her hands, live in 3D.
func _equipped() -> String:
	return d.weapon() if d.has_method("weapon") else ("revolver" if d.inv.has("revolver") else "")

func _update_equip() -> void:
	var w := _equipped()
	equip.visible = w != "" and ItemModels.has(w)
	if equip.visible and equip.key != w:
		equip.show_item(w)

# ------------------------------------------------------------------ icons from the models
func _icon_key(id: String) -> String:
	var spec: Array = d._model_for(TABS[tab], id)
	if spec.is_empty() or not spec[1].is_empty(): return ""      # overridden models (photos) keep their pictures
	return spec[0]

func _queue_icons(r: Array) -> void:
	if TABS[tab] == "FILES": return
	for row in r:
		var k := _icon_key(row[0])
		if k != "" and not _baked.has(k) and not _bake_q.has(k): _bake_q.append(k)
	if not _baking and not _bake_q.is_empty(): _bake()

func _bake() -> void:
	_baking = true
	while not _bake_q.is_empty() and is_inside_tree():
		var k: String = _bake_q.pop_front()
		var t: Texture2D = await _baker.snapshot(k)
		if t: _baked[k] = t
		if is_inside_tree(): grid.queue_redraw()
	_baking = false

func _file_summary(id: String) -> String:
	var pages: Array = d._file_pages(id)
	var first: String = pages[0] if pages.size() > 0 else ""
	if first.length() > 110: first = first.substr(0, 107) + "..."
	return first + ("\n(%d pages)" % pages.size() if pages.size() > 2 else "")

func _hints(r: Array) -> String:
	if r.is_empty(): return "Q/R: tab   Tab: close"
	if pick != "": return "Choose the second item   E: combine   Esc: cancel"
	match TABS[tab]:
		"ITEMS": return "E: use / combine   X: inspect   Tab: close"
		"KEYS": return "E: look at it   Tab: close"
		"VALUABLES": return "Treasures: for selling   Tab: close"
	return "E: read   X: inspect   Tab: close"

# ------------------------------------------------------------------ drawing
func _tab_count(i: int) -> int:
	var keep := tab
	tab = i
	var n := rows().size()
	tab = keep
	return n

func _tab_rect(i: int) -> Rect2:
	return Rect2(Vector2(30 + i * 88, 4), Vector2(84, 16))

func _draw_tabs() -> void:
	var c := tabs_c
	var f: Font = HUD.MONO
	c.draw_string(f, Vector2(6, 16), "[Q]", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, DIM)
	var tx := 30.0 + tab * 88.0
	c.draw_rect(Rect2(_tab_x - 2, 4, 86, 16), Color(0.22, 0.13, 0.08))
	c.draw_rect(Rect2(_tab_x - 2, 19, 86, 1), GOLD)
	for i in TABS.size():
		var r := _tab_rect(i)
		var on := i == tab
		c.draw_string(f, r.position + Vector2(6, 12), TABS[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 10, INK if on else DIM)
		var n := _tab_count(i)
		if n > 0:
			var w := f.get_string_size(TABS[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x
			var b := Rect2(r.position + Vector2(10 + w, 3), Vector2(6 + 5 * str(n).length(), 10))
			c.draw_rect(b, Color(GOLD.r, GOLD.g, GOLD.b, 0.85 if on else 0.3))
			c.draw_string(f, b.position + Vector2(3, 8), str(n), HORIZONTAL_ALIGNMENT_LEFT, -1, 7, Color(0.08, 0.06, 0.04))
	c.draw_string(f, Vector2(30 + TABS.size() * 88.0 - 2, 16), "[R]", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, DIM)
	var used := Backpack.used(d.inv, d.TREASURE_DB)
	var full := used >= Backpack.SLOTS
	var bag := "BAG %d/%d" % [used, Backpack.SLOTS]
	c.draw_string(f, Vector2(PANEL.size.x - 12 - f.get_string_size(bag, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x, 16), bag, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.9, 0.45, 0.3) if full else DIM)
	c.draw_rect(Rect2(10, 23, PANEL.size.x - 20, 1), LINE)
	if absf(_tab_x - tx) > 0.5: c.queue_redraw()

func _card(c: CanvasItem, r: Rect2, title: String) -> void:
	c.draw_rect(r, Color(0.02, 0.022, 0.02, 0.92))
	c.draw_rect(r, LINE, false, 1.0)
	# small corner brackets: the "display case" look
	for k in 4:
		var p := Vector2(r.position.x if k % 2 == 0 else r.end.x, r.position.y if k < 2 else r.end.y)
		var sx := 1.0 if k % 2 == 0 else -1.0
		var sy := 1.0 if k < 2 else -1.0
		c.draw_line(p, p + Vector2(6 * sx, 0), GOLD, 1.0)
		c.draw_line(p, p + Vector2(0, 6 * sy), GOLD, 1.0)
	if title != "":
		c.draw_string(HUD.SERIF, r.position + Vector2(7, 13), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 9, GOLD)

func _draw_status() -> void:
	var c := status
	var f: Font = HUD.MONO
	var cond: String = d.combat.condition() if d.combat else "FINE"
	var col: Color = {"FINE": Color(0.45, 0.85, 0.42), "CAUTION": Color(0.95, 0.75, 0.25), "DANGER": Color(0.95, 0.28, 0.22)}[cond]
	_card(c, Rect2(0, 0, 134, 84), "NORAH")
	# the heart trace: calm and green when fine, faster and jagged as it gets worse
	var box := Rect2(6, 18, 122, 38)
	c.draw_rect(box, Color(0, 0.03, 0.01))
	for gx in range(1, 7):
		c.draw_line(Vector2(box.position.x + gx * 17, box.position.y), Vector2(box.position.x + gx * 17, box.end.y), Color(0.1, 0.2, 0.1, 0.5))
	var rate: float = {"FINE": 1.0, "CAUTION": 1.6, "DANGER": 2.4}[cond]
	var pts := PackedVector2Array()
	var head := fmod(_t * 60.0 * rate, box.size.x)
	for i in int(box.size.x):
		var ph := fmod(i / 34.0, 1.0)
		var y := 0.0
		if ph > 0.40 and ph < 0.44: y = -4.0
		elif ph > 0.46 and ph < 0.49: y = 14.0 if cond != "DANGER" else 9.0
		elif ph > 0.49 and ph < 0.52: y = -6.0
		elif ph > 0.62 and ph < 0.70: y = 3.0
		if cond == "DANGER": y += sin(i * 1.7 + _t * 9.0) * 1.2
		pts.append(Vector2(box.position.x + i, box.position.y + box.size.y * 0.6 - y))
	for i in pts.size() - 1:
		var age := fmod(head - i + box.size.x, box.size.x) / box.size.x
		if age < 0.04: continue
		c.draw_line(pts[i], pts[i + 1], Color(col.r, col.g, col.b, clampf(1.0 - age, 0.08, 1.0)), 1.0)
	# a glow on the newest part of the trace
	var hp := pts[clampi(int(head), 0, pts.size() - 1)]
	c.draw_circle(hp, 2.5, Color(col.r, col.g, col.b, 0.35))
	c.draw_string(f, Vector2(8, 74), cond, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, col)
	# equipped
	_card(c, Rect2(0, 90, 134, 90), "EQUIPPED")
	var w := _equipped()
	if w != "":
		c.draw_rect(Rect2(4, 106, 126, 54), Color(0.05, 0.045, 0.04))
		c.draw_string(f, Vector2(8, 170), String(d.ITEM_DB.get(w, [w])[0]).left(14), HORIZONTAL_ALIGNMENT_LEFT, -1, 8, INK)
		if Backpack.is_gun(w):
			var cap := int(Backpack.weapon(w)["capacity"])
			var n: int = d.rounds(w) if d.has_method("rounds") else d.loaded
			var step := 10.0 if cap <= 5 else 5.0
			for i in cap:
				var p := Vector2(128 - (cap - i) * step + step * 0.5, 167)
				c.draw_circle(p, 3.6 if cap <= 5 else 2.2, Color(0.12, 0.11, 0.1))
				if i < n: c.draw_circle(p, 2.7 if cap <= 5 else 1.5, Color(0.85, 0.68, 0.3))
		else:
			c.draw_string(f, Vector2(92, 170), "MELEE", HORIZONTAL_ALIGNMENT_LEFT, -1, 7, Color(0.85, 0.32, 0.22))
	else:
		c.draw_string(f, Vector2(10, 140), "Empty hands.", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, DIM)

## The stage behind the 3D item: a dark backdrop with a warm pool of light where the item stands.
func _draw_stage() -> void:
	var c := stage_bg
	var r := Rect2(Vector2.ZERO, STAGE.size)
	c.draw_rect(r, Color(0.03, 0.028, 0.026))
	var ctr := Vector2(r.size.x * 0.5, r.size.y * 0.44)
	for k in range(14, 0, -1):          # the backdrop glow, in steps (PS1 banding is part of the look)
		var rad := 8.0 + k * 7.0
		c.draw_circle(ctr, rad, Color(0.26, 0.2, 0.14, 0.05))
	var floor_c := Vector2(r.size.x * 0.5, r.size.y * 0.80)
	for k in range(6, 0, -1):            # the pool of light on the floor, flattened
		var pts := PackedVector2Array()
		for i in 24:
			var a := TAU * i / 24.0
			pts.append(floor_c + Vector2(cos(a) * (14.0 + k * 9.0), sin(a) * (3.0 + k * 2.2)))
		c.draw_colored_polygon(pts, Color(0.6, 0.45, 0.28, 0.06))
	# the light's shaft from above
	var shaft := PackedVector2Array([Vector2(ctr.x - 10, 0), Vector2(ctr.x + 10, 0), Vector2(floor_c.x + 60, floor_c.y), Vector2(floor_c.x - 60, floor_c.y)])
	c.draw_colored_polygon(shaft, Color(1.0, 0.86, 0.62, 0.035))
	_card(c, r, "")
	if preview.visible and preview.model:
		var n := 0
		for p in preview.model.get_meta("pins", []):
			if p["kind"] == "examine": n += 1
		var tag := "TURNTABLE" if n == 0 else "%d DETAIL%s" % [n, "" if n == 1 else "S"]
		c.draw_string(HUD.MONO, Vector2(7, r.size.y - 4), tag, HORIZONTAL_ALIGNMENT_LEFT, -1, 7, ACCENT if n > 0 else DIM)

func _draw_info() -> void:
	var c := info
	var f: Font = HUD.MONO
	var r := Rect2(Vector2.ZERO, INFO.size)
	_card(c, r, "")
	var rr := rows()
	if rr.is_empty(): return
	var id: String = rr[cursor][0]
	var cat := _category(id)
	var tw := f.get_string_size(cat, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
	var tc: Color = {"WEAPON": Color(0.85, 0.32, 0.22), "SUPPLY": Color(0.45, 0.78, 0.45), "KEY": GOLD, "CODE": GOLD, "KEEPSAKE": Color(0.75, 0.6, 0.9), "FILE": ACCENT, "VALUABLE": Color(0.95, 0.85, 0.4)}.get(cat, INK)
	c.draw_rect(Rect2(6, 6, tw + 8, 11), Color(tc.r, tc.g, tc.b, 0.2))
	c.draw_rect(Rect2(6, 6, tw + 8, 11), tc, false, 1.0)
	c.draw_string(f, Vector2(10, 15), cat, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, tc)
	# facts, bottom up
	var y := r.size.y - 8.0 - 12.0 * (_info_rows.size() - 1)
	if not _info_rows.is_empty():
		c.draw_line(Vector2(6, y - 11), Vector2(r.size.x - 6, y - 11), LINE, 1.0)
	for row in _info_rows:
		c.draw_string(f, Vector2(7, y), row[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 7, DIM)
		match row[2]:
			"pips":
				var cap: int = row[4] if row.size() > 4 else 5
				var step := 9.0 if cap <= 5 else 5.0
				var rad := 3.2 if cap <= 5 else 2.0
				for i in cap:
					var p := Vector2(r.size.x - 8 - (cap - 1 - i) * step, y - 3)
					c.draw_circle(p, rad, Color(0.12, 0.11, 0.1))
					if i < int(row[3]): c.draw_circle(p, rad - 0.8, Color(0.85, 0.68, 0.3))
			"badge_eq":
				c.draw_string(f, Vector2(r.size.x - 6 - f.get_string_size("EQUIPPED", HORIZONTAL_ALIGNMENT_LEFT, -1, 7).x, y), "EQUIPPED", HORIZONTAL_ALIGNMENT_LEFT, -1, 7, GOLD)
			"bar":
				var amt := clampf(float(row[3]), 0.0, 1.0)
				var br := Rect2(r.size.x - 62, y - 7, 56, 6)
				c.draw_rect(br, Color(0.12, 0.11, 0.1))
				c.draw_rect(Rect2(br.position, Vector2(br.size.x * amt, br.size.y)), Color(0.9, 0.82, 0.45) if amt > 0.25 else Color(0.9, 0.4, 0.25))
			"badge":
				var q := Vector2(r.size.x - 68, y - 4)
				var s := 2.5 + sin(_t * 5.0) * 0.5
				c.draw_colored_polygon(PackedVector2Array([q + Vector2(0, -s), q + Vector2(s, 0), q + Vector2(0, s), q + Vector2(-s, 0)]), ACCENT)
				c.draw_string(f, Vector2(r.size.x - 62, y), row[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 7, ACCENT)
			_:
				var vw := f.get_string_size(row[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 7).x
				c.draw_string(f, Vector2(r.size.x - 6 - vw, y), row[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 7, INK)
		y += 12.0

func _slot_rect(i: int) -> Rect2:
	if TABS[tab] == "FILES":
		var per := 6
		return Rect2((i / per) * 228, (i % per) * 15 + 2, 224, 14)
	return Rect2((i % COLS) * (SLOT.x + 7), (i / COLS) * (SLOT.y + 8) + 2, SLOT.x, SLOT.y)

func _menu_rect() -> Rect2:
	var s := _slot_rect(cursor)
	var w := 118.0
	var h := menu.size() * 13.0 + 8.0
	var x := clampf(s.position.x + s.size.x - 10, 0, GRID.size.x - w)
	var y := s.position.y - h + 10
	return Rect2(x, y, w, h)

func _draw_grid() -> void:
	var c := grid
	var f: Font = HUD.MONO
	var r := rows()
	if TABS[tab] == "FILES":
		for i in r.size():
			var rr := _slot_rect(i)
			var on := i == cursor
			if on: c.draw_rect(rr, Color(0.22, 0.13, 0.08))
			c.draw_string(f, rr.position + Vector2(6, 11), ("> " if on else "  ") + r[i][1], HORIZONTAL_ALIGNMENT_LEFT, rr.size.x - 8, 9, GOLD if on else INK)
		if r.is_empty():
			c.draw_string(f, Vector2(6, 14), "-", HORIZONTAL_ALIGNMENT_LEFT, -1, 9, DIM)
		return
	for i in COLS * ROWS:
		var rr := _slot_rect(i)
		var on := i == cursor and i < r.size()
		if on: rr.position.y -= 2.0          # the chosen slot lifts a little
		# a slot is a small lit box: darker at the bottom
		c.draw_rect(rr, Color(0.03, 0.032, 0.03))
		c.draw_rect(Rect2(rr.position, Vector2(rr.size.x, rr.size.y * 0.5)), Color(1, 1, 1, 0.018))
		c.draw_rect(rr, Color(0.22, 0.21, 0.17) if i < r.size() else Color(0.13, 0.13, 0.11), false, 1.0)
		if i >= r.size(): continue
		var k := _icon_key(r[i][0])
		var tex: Texture2D = _baked.get(k, null) if k != "" else null
		if tex:
			c.draw_texture_rect(tex, Rect2(rr.position, rr.size), false)
		else:
			var t2 := _icon(r[i][4])
			if t2: c.draw_texture_rect(t2, Rect2(rr.position + Vector2(7, 3), Vector2(56, 34)), false)
			else: c.draw_string(f, rr.position + Vector2(6, 24), String(r[i][1]).left(9), HORIZONTAL_ALIGNMENT_LEFT, -1, 8, INK)
		if r[i][3] > 1:
			var s := str(r[i][3])
			c.draw_rect(Rect2(rr.end - Vector2(6 + s.length() * 6, 11), Vector2(4 + s.length() * 6, 10)), Color(0, 0, 0, 0.75))
			c.draw_string(f, rr.end - Vector2(4 + s.length() * 6, 3), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.95, 0.95, 0.85))
		if Backpack.is_gun(r[i][0]) and TABS[tab] == "ITEMS":
			var rn: int = d.rounds(r[i][0]) if d.has_method("rounds") else d.loaded
			c.draw_string(f, rr.position + Vector2(4, 37), "%d/%d" % [rn, Backpack.weapon(r[i][0])["capacity"]], HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.85, 0.68, 0.3))
		if r[i][0] == _equipped() and TABS[tab] == "ITEMS":
			c.draw_string(f, rr.position + Vector2(rr.size.x - 12, 9), "E", HORIZONTAL_ALIGNMENT_LEFT, -1, 7, GOLD)
		if r[i][0] == pick:
			var pulse := 0.5 + 0.5 * sin(_t * 8.0)
			c.draw_rect(rr.grow(1), Color(0.45, 0.7, 1.0, 0.5 + 0.5 * pulse), false, 2.0)
		if on:
			var pulse := 0.75 + 0.25 * sin(_t * 6.0)
			c.draw_rect(rr.grow(1), Color(GOLD.r, GOLD.g, GOLD.b, pulse), false, 2.0)
			c.draw_rect(Rect2(rr.position.x + 4, rr.end.y + 3, rr.size.x - 8, 1), Color(GOLD.r, GOLD.g, GOLD.b, 0.35))
	if menu.size() > 0:
		var mr := _menu_rect()
		c.draw_rect(mr.grow(2), Color(0, 0, 0, 0.6))
		c.draw_rect(mr, Color(0.07, 0.065, 0.055))
		c.draw_rect(mr, GOLD, false, 1.0)
		for i in menu.size():
			var on := i == menu_i
			var p := mr.position + Vector2(0, 4 + i * 13)
			if on: c.draw_rect(Rect2(p + Vector2(2, 0), Vector2(mr.size.x - 4, 12)), Color(0.24, 0.14, 0.08))
			c.draw_string(f, p + Vector2(8, 10), ("> " if on else "") + menu[i][0], HORIZONTAL_ALIGNMENT_LEFT, -1, 9, GOLD if on else INK)

func _process(delta: float) -> void:
	# pulses, the heart trace, the tab underline and the info fade keep moving while the game is paused
	_tab_x = lerpf(_tab_x, 30.0 + tab * 88.0, 1.0 - exp(-delta * 16.0))
	_sel_t += delta
	var a := clampf(_sel_t / 0.18, 0.0, 1.0)
	name_l.modulate.a = a
	desc_l.modulate.a = a
	tabs_c.queue_redraw()
	info.queue_redraw()
	if menu.size() > 0 or pick != "" or rows().size() > 0:
		grid.queue_redraw()
