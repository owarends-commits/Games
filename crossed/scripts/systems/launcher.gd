extends Control
## First screen: pick a test to play. Used as the main scene, and the page the web build opens on.

const CHOICES := [
	["Test room: doors, search, flashlight, items", "res://scenes/test/core_test.tscn"],
	["Chapter One map (first person, night)", "res://scenes/test/map_walk.tscn"],
	["PS1 look test", "res://scenes/test/ps1_test.tscn"],
]

func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var bg := ColorRect.new()
	bg.color = Color(0.03, 0.03, 0.04)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var box := VBoxContainer.new()
	box.set_anchors_preset(Control.PRESET_CENTER)
	box.offset_left = -260; box.offset_right = 260; box.offset_top = -170; box.offset_bottom = 170
	box.add_theme_constant_override("separation", 12)
	add_child(box)
	var t := Label.new()
	t.text = "CROSSED — playtest build"
	t.add_theme_font_size_override("font_size", 30)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(t)
	for c in CHOICES:
		var b := Button.new()
		b.text = c[0]
		b.custom_minimum_size = Vector2(0, 44)
		b.pressed.connect(func(): get_tree().change_scene_to_file(c[1]))
		box.add_child(b)
	var help := Label.new()
	help.text = "Click the game to lock the mouse.  WASD move · Shift run · C crouch · E use · F flashlight · Tab items · Esc pause"
	help.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	help.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	help.add_theme_color_override("font_color", Color(0.7, 0.7, 0.7))
	box.add_child(help)
