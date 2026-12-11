extends Control
## A4 core-systems test room: a first-person player, a door, a searchable crate, items, dialogue and menus.
## Play it:   godot --path . res://scenes/test/core_test.tscn
## Autotest:  godot --headless --path . res://scenes/test/core_test.tscn -- autotest   (exit code 1 on failure)

var player: Player
var door: Door
var crate: Searchable
var results: Array[String] = []
var failed := 0

func _ready() -> void:
	LookPresets.apply(self, "clean")
	var world := $Screen/View/World as Node3D
	var floor_mat := MapImporter._material("b:planks", Color.WHITE, 1.0)
	var wall_mat := MapImporter._material("b:brick", Color(0.8, 0.75, 0.7), 1.0)
	var f := MapImporter._box(Vector3(12, 0.2, 14), floor_mat)
	f.position = Vector3(0, -0.1, -3)
	world.add_child(f)
	# a wall across z=0 with a 1 m gap filled by the door, plus a back wall
	for seg in [[-3.25, 5.5], [3.25, 5.5]]:
		var w := MapImporter._box(Vector3(seg[1] * 0.5 + 0.0, 2.4, 0.15), wall_mat)
		w.position = Vector3(seg[0] * 1.0 + (-0.0), 1.2, 0)
		world.add_child(w)
	for p in [Vector3(0, 1.2, -9.5), Vector3(-6, 1.2, -3), Vector3(6, 1.2, -3), Vector3(0, 1.2, 4)]:
		var horizontal := absf(p.x) < 1.0
		var w := MapImporter._box(Vector3(12 if horizontal else 0.15, 2.4, 0.15 if horizontal else 14), wall_mat)
		w.position = p
		world.add_child(w)
	door = Door.new()
	door.position = Vector3(-0.5, 0, 0)
	world.add_child(door)
	crate = Searchable.new()
	crate.contents = ["flashlight", "batteries"]
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = Vector3(0.8, 0.8, 0.8)
	cs.shape = sh
	crate.add_child(cs)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = sh.size
	mi.mesh = bm
	mi.material_override = MapImporter._material("b:planks", Color(0.7, 0.55, 0.4), 0.5)
	crate.add_child(mi)
	crate.position = Vector3(0, 0.4, -4)
	world.add_child(crate)
	var lamp := OmniLight3D.new()
	lamp.position = Vector3(0, 2.0, -3)
	lamp.omni_range = 9.0
	lamp.light_color = Color("#ffc888")
	world.add_child(lamp)
	player = Player.new()
	player.position = Vector3(0, 0, 1.6)
	world.add_child(player)
	Dialogue.load_file("res://dialogue/chapter1.json")
	if "autotest" in OS.get_cmdline_user_args():
		_autotest.call_deferred()

func _check(name: String, ok: bool, detail := "") -> void:
	results.append("%s  %s %s" % ["PASS" if ok else "FAIL", name, detail])
	if not ok:
		failed += 1

func _frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame

func _press(action: String) -> void:
	Input.action_press(action)
	await _frames(3)
	Input.action_release(action)
	await _frames(2)

func _autotest() -> void:
	await _frames(5)
	# 1. walking forward is stopped by the closed door
	Input.action_press("move_forward")
	await _frames(120)
	Input.action_release("move_forward")
	await _frames(20)
	_check("closed door blocks the player", player.global_position.z > 0.2, "z=%.2f" % player.global_position.z)
	_check("prompt shows for the door", HUD.prompt_text() == "[E] Open", HUD.prompt_text())
	# 2. mouse look
	var yaw0 := player.rotation.y
	GameSettings.mouse_delta += Vector2(100, 0)
	await _frames(2)
	_check("mouse turns the player", absf(player.rotation.y - yaw0) > 0.1)
	GameSettings.mouse_delta += Vector2(-100, 0)
	await _frames(2)
	_check("turning back faces forward", absf(player.rotation.y - yaw0) < 0.01)
	# 3. open the door and walk through
	await _press("interact")
	await _frames(60)
	_check("door opens", door.is_open and absf(door.rotation_degrees.y) > 80.0 and door.rotation_degrees.y > 0.0, "deg=%.0f" % door.rotation_degrees.y)
	Input.action_press("move_forward")
	await _frames(150)
	Input.action_release("move_forward")
	await _frames(10)
	_check("player walks through the open door", player.global_position.z < -1.0, "z=%.2f" % player.global_position.z)
	# 4. search the crate (look down at it: it is waist height and right in front of her)
	GameSettings.mouse_delta += Vector2(0, 580)
	await _frames(60)
	_check("crate in reach with a prompt", HUD.prompt_text() == "[E] Search", "prompt=%s crate=%s player=%s layer=%d" % [HUD.prompt_text(), crate.global_position, player.global_position, crate.collision_layer])
	await _press("interact")
	_check("search gives flashlight and batteries", Inventory.has("flashlight") and Inventory.has("batteries"))
	_check("pickup toast", HUD.toast_text().begins_with("Found"), HUD.toast_text())
	# 5. flashlight
	await _press("flashlight")
	_check("flashlight turns on", player.flashlight.visible)
	# 6. crouch
	Input.action_press("crouch")
	await _frames(40)
	_check("crouch lowers the eye", player.head.position.y < 1.3, "y=%.2f" % player.head.position.y)
	Input.action_release("crouch")
	await _frames(40)
	_check("standing restores the eye", player.head.position.y > 1.5, "y=%.2f" % player.head.position.y)
	# 7. dialogue as subtitles
	Dialogue.play("c1_call")
	await _frames(10)
	_check("dialogue shows a subtitle", HUD.subtitle_text().contains("Kenneth"), HUD.subtitle_text())
	# 8. items screen pauses the game
	var ev := InputEventAction.new()
	ev.action = "inventory"
	ev.pressed = true
	Input.parse_input_event(ev)
	await _frames(5)
	_check("items screen opens and pauses", Menus.is_open() and get_tree().paused)
	Menus.close_all()
	_check("closing resumes", not get_tree().paused)
	print("\n".join(results))
	print("%d check(s) failed." % failed)
	get_tree().quit(1 if failed > 0 else 0)
