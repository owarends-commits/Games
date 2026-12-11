extends Control
## Walk a Map Designer map in first person (A4). The player starts at the map's player figure.
##   godot --path . res://scenes/test/map_walk.tscn [-- map=res://data/maps/x.json]
##   add "autotest" to run checks and quit (exit code 1 on failure)

@export var map_path := "res://data/maps/ch1_map.json"
var player: Player
var map: Node3D
var results: Array[String] = []
var failed := 0

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	for a in args:
		if a.begins_with("map="):
			map_path = a.trim_prefix("map=")
	LookPresets.apply(self, "crt_night")
	var world := $Screen/View/World as Node3D
	map = MapImporter.build(map_path)
	world.add_child(map)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.02, 0.025, 0.035)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.25, 0.27, 0.32)
	e.fog_enabled = true
	e.fog_light_color = Color(0.05, 0.06, 0.08)
	e.fog_density = 0.04
	env.environment = e
	world.add_child(env)
	player = Player.new()
	player.transform = MapImporter.player_spawn(map)
	player.position.y += 0.2
	world.add_child(player)
	if "autotest" in args:
		_autotest.call_deferred()

func _check(name: String, ok: bool, detail := "") -> void:
	results.append("%s  %s %s" % ["PASS" if ok else "FAIL", name, detail])
	if not ok:
		failed += 1

func _frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame

func _autotest() -> void:
	var doors := map.find_children("Door_*", "", true, false)
	var searchables := get_tree().get_nodes_in_group("searchables")
	var with_items := 0
	for s in map.find_children("*", "Searchable", true, false):
		if not (s as Searchable).contents.is_empty():
			with_items += 1
	_check("map doors became Door nodes", doors.size() == 7, "doors=%d" % doors.size())
	_check("searchable props", searchables.size() == 12, "n=%d" % searchables.size())
	_check("searchables hold the noted items", with_items == 8, "with items=%d" % with_items)
	await _frames(60)
	_check("player lands on the ground", player.is_on_floor() and absf(player.global_position.y) < 0.3, "y=%.2f" % player.global_position.y)
	var start := player.global_position
	Input.action_press("move_forward")
	await _frames(90)
	Input.action_release("move_forward")
	_check("player walks", player.global_position.distance_to(start) > 1.5, "moved %.2f m" % player.global_position.distance_to(start))
	# take the medicine out of the fridge by hand and use it
	Inventory.add("medicine")
	player.hurt(40)
	Menus.open_items()
	var msg := Menus.use_selected()
	_check("using medicine heals", player.health == 85.0 and not Inventory.has("medicine"), "%s health=%.0f" % [msg, player.health])
	Menus.close_all()
	print("\n".join(results))
	print("%d check(s) failed." % failed)
	get_tree().quit(1 if failed > 0 else 0)
