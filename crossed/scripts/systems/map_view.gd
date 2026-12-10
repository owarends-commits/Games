extends Control
## Test viewer for the map importer: builds a map and looks down on it. Pass `-- map=res://data/maps/x.json`.

@export var map_path := "res://data/maps/ch1_map.json"

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("map="):
			map_path = a.trim_prefix("map=")
	var world := $Screen/View/World as Node3D
	var map := MapImporter.build(map_path)
	world.add_child(map)
	var stats := {}
	for g in map.get_children():
		stats[g.name] = g.get_child_count()
	print("MAP ", map_path, " ", stats)
	var box := AABB()
	var first := true
	for n in map.get_node("Floors").get_children():
		var p := (n as Node3D).position
		box = AABB(p, Vector3.ZERO) if first else box.expand(p)
		first = false
	var c := box.get_center()
	var cam := $Screen/View/World/Camera3D as Camera3D
	cam.position = Vector3(c.x, maxf(box.size.x, box.size.z) * 0.8 + 10.0, c.z + 0.1)
	cam.look_at(c, Vector3(0, 0, -1))
	cam.far = 500.0
	LookPresets.apply(self, "clean")
