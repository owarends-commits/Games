extends CanvasLayer
## Autoload. Pause menu (Esc) and the items screen (Tab / I). Both pause the game and free the mouse.

var _pause: Control
var _items: Control
var _list: ItemList
var _desc: Label
var _spin: Node3D
var _preview_key := ""
var _holder: Node3D

func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_pause = _panel("PAUSED", ["Resume", "Menu", "Quit"])
	(_pause.find_child("Resume", true, false) as Button).pressed.connect(close_all)
	(_pause.find_child("Menu", true, false) as Button).pressed.connect(func():
		close_all()
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		get_tree().change_scene_to_file("res://scenes/test/launcher.tscn"))
	(_pause.find_child("Quit", true, false) as Button).pressed.connect(func(): get_tree().quit())
	_build_items()
	close_all()

func _panel(title: String, buttons: Array) -> Control:
	var c := ColorRect.new()
	c.color = Color(0, 0, 0, 0.7)
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(c)
	var box := VBoxContainer.new()
	box.set_anchors_preset(Control.PRESET_CENTER)
	box.position = Vector2(-100, -80)
	box.custom_minimum_size = Vector2(200, 0)
	c.add_child(box)
	var t := Label.new()
	t.text = title
	t.add_theme_font_size_override("font_size", 28)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(t)
	for b in buttons:
		var btn := Button.new()
		btn.name = b
		btn.text = b
		box.add_child(btn)
	return c

func _build_items() -> void:
	_items = ColorRect.new()
	(_items as ColorRect).color = Color(0, 0, 0, 0.8)
	_items.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_items)
	var row := HBoxContainer.new()
	row.set_anchors_preset(Control.PRESET_FULL_RECT)
	row.offset_left = 60; row.offset_right = -60; row.offset_top = 60; row.offset_bottom = -60
	row.add_theme_constant_override("separation", 24)
	_items.add_child(row)
	_list = ItemList.new()
	_list.custom_minimum_size = Vector2(260, 0)
	_list.item_selected.connect(_on_select)
	row.add_child(_list)
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(right)
	var svc := SubViewportContainer.new()
	svc.stretch = true
	svc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(svc)
	var vp := SubViewport.new()
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.size = Vector2i(480, 360)
	svc.add_child(vp)
	var cam := Camera3D.new()
	cam.position = Vector3(0, 0, 0.35)
	vp.add_child(cam)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-35, 30, 0)
	vp.add_child(light)
	_holder = Node3D.new()
	vp.add_child(_holder)
	var use := Button.new()
	use.name = "UseButton"
	use.text = "Use (E)"
	use.pressed.connect(use_selected)
	right.add_child(use)
	_desc = Label.new()
	_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_desc.custom_minimum_size = Vector2(0, 80)
	right.add_child(_desc)

func is_open() -> bool:
	return _pause.visible or _items.visible

func close_all() -> void:
	_pause.visible = false
	_items.visible = false
	get_tree().paused = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _open(panel: Control) -> void:
	close_all()
	panel.visible = true
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func open_items() -> void:
	_list.clear()
	var keys := Inventory.items.keys()
	for k in keys:
		var n := Inventory.count(k)
		_list.add_item(Inventory.display_name(k) + (" x%d" % n if n > 1 else ""))
		_list.set_item_metadata(_list.item_count - 1, k)
	_clear_preview()
	_desc.text = "Nothing carried." if keys.is_empty() else ""
	_open(_items)
	if not keys.is_empty():
		_list.select(0)
		_on_select(0)

func _clear_preview() -> void:
	for c in _holder.get_children():
		c.queue_free()
	_preview_key = ""

func _on_select(i: int) -> void:
	_clear_preview()
	var k: String = _list.get_item_metadata(i)
	_preview_key = k
	var m := ItemModels.build(k)
	var box := AABB()
	var first := true
	for mi in m.get_children():
		var b := (mi as MeshInstance3D).get_aabb()
		b.position += (mi as Node3D).position
		box = b if first else box.merge(b)
		first = false
	m.position = -box.get_center()
	_spin = Node3D.new()
	_spin.add_child(m)
	var s := 0.22 / maxf(box.get_longest_axis_size(), 0.01)
	_spin.scale = Vector3.ONE * s
	_holder.add_child(_spin)
	_desc.text = "%s\n%s" % [Inventory.display_name(k), str(ItemModels.info(k).get("desc", ""))]

func use_selected() -> String:
	if _preview_key == "":
		return ""
	var msg := Inventory.use(_preview_key)
	HUD.toast(msg)
	open_items()     # refresh counts
	return msg

func _process(delta: float) -> void:
	if _spin and is_instance_valid(_spin):
		_spin.rotate_y(delta * 0.8)

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("pause"):
		if is_open(): close_all()
		else: _open(_pause)
		get_viewport().set_input_as_handled()
	elif e.is_action_pressed("interact") and _items.visible:
		use_selected()
		get_viewport().set_input_as_handled()
	elif e.is_action_pressed("inventory"):
		if _items.visible: close_all()
		elif not _pause.visible: open_items()
		get_viewport().set_input_as_handled()
