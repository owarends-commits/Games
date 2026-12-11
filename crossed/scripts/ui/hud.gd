extends CanvasLayer
## Autoload. Crosshair, interaction prompt, subtitles, pickup toasts and fades. Built in code.

var _prompt: Label
var _subtitle: Label
var _toast: Label
var _fade: ColorRect
var _dot: ColorRect
var _sub_token := 0

func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	_dot = ColorRect.new()
	_dot.color = Color(1, 1, 1, 0.6)
	_dot.set_anchors_preset(Control.PRESET_CENTER)
	_set_offsets(_dot, -2, -2, 2, 2)
	_dot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_dot)
	_prompt = _label(root, 20, Control.PRESET_CENTER)
	_set_offsets(_prompt, -300, 30, 300, 60)
	_subtitle = _label(root, 24, Control.PRESET_CENTER_BOTTOM)
	_set_offsets(_subtitle, -420, -130, 420, -50)
	_subtitle.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_toast = _label(root, 18, Control.PRESET_TOP_LEFT)
	_set_offsets(_toast, 24, 20, 524, 50)
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_toast.modulate.a = 0.0
	_fade = ColorRect.new()
	_fade.color = Color(0, 0, 0, 0)
	_fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_fade)

func _set_offsets(c: Control, l: float, t: float, r: float, b: float) -> void:
	c.offset_left = l
	c.offset_top = t
	c.offset_right = r
	c.offset_bottom = b

func _label(parent: Control, size: int, preset: int) -> Label:
	var l := Label.new()
	l.set_anchors_preset(preset)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 5)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(l)
	return l

func _process(_delta: float) -> void:
	# the crosshair only belongs in play, not on menus
	_dot.visible = not get_tree().paused and not get_tree().get_nodes_in_group("player").is_empty()

func set_prompt(text: String) -> void:
	_prompt.text = text

func prompt_text() -> String:
	return _prompt.text

## A subtitle line; clears itself after `secs` unless a newer line replaced it.
func say(text: String, secs := 3.0, color := Color.WHITE) -> void:
	_sub_token += 1
	var t := _sub_token
	_subtitle.text = text
	_subtitle.add_theme_color_override("font_color", color)
	await get_tree().create_timer(secs).timeout
	if t == _sub_token:
		_subtitle.text = ""

func subtitle_text() -> String:
	return _subtitle.text

func toast(text: String, secs := 2.5) -> void:
	_toast.text = text
	var tw := create_tween()
	tw.tween_property(_toast, "modulate:a", 1.0, 0.1)
	tw.tween_interval(secs)
	tw.tween_property(_toast, "modulate:a", 0.0, 0.6)

func toast_text() -> String:
	return _toast.text

func fade_to(alpha: float, secs := 1.0) -> void:
	var tw := create_tween()
	tw.tween_property(_fade, "color:a", alpha, secs)
	await tw.finished

