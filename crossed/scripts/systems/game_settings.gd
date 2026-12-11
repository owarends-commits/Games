extends Node
## Autoload. Registers the input actions in code (no Input Map editing needed) and collects mouse movement
## at the root, so the first-person player works even when the world renders inside a SubViewport.

const ACTIONS := {
	"move_forward": [KEY_W, KEY_UP],
	"move_back": [KEY_S, KEY_DOWN],
	"move_left": [KEY_A, KEY_LEFT],
	"move_right": [KEY_D, KEY_RIGHT],
	"run": [KEY_SHIFT],
	"crouch": [KEY_C, KEY_CTRL],
	"interact": [KEY_E, KEY_SPACE],
	"flashlight": [KEY_F],
	"inventory": [KEY_TAB, KEY_I],
	"pause": [KEY_ESCAPE],
}

var mouse_sensitivity := 0.12      ## degrees per pixel
var invert_y := false
var mouse_delta := Vector2.ZERO    ## accumulated since last consume_mouse(); tests can add to it directly

func _ready() -> void:
	for a in ACTIONS:
		if not InputMap.has_action(a):
			InputMap.add_action(a)
		for k in ACTIONS[a]:
			var ev := InputEventKey.new()
			ev.physical_keycode = k
			InputMap.action_add_event(a, ev)

func _input(e: InputEvent) -> void:
	# browsers only lock the mouse after a click; grab it on the first click during play
	if e is InputEventMouseButton and e.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED \
			and not get_tree().paused and not get_tree().get_nodes_in_group("player").is_empty():
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		mouse_delta += (e as InputEventMouseMotion).relative

func consume_mouse() -> Vector2:
	var d := mouse_delta
	mouse_delta = Vector2.ZERO
	return d
