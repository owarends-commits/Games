extends SceneTree
## Builds every item and checks it has parts and a sane size. Run:
##   godot --headless --path . -s res://tests/item_check.gd
func _init() -> void:
	var bad := 0
	for k in ItemModels.keys():
		var n := ItemModels.build(k)
		var box := AABB()
		var first := true
		for mi in n.get_children():
			var b := (mi as MeshInstance3D).get_aabb()
			b.position += (mi as Node3D).position
			box = b if first else box.merge(b)
			first = false
		var cm := box.size * 100.0
		var want: Array = ItemModels.info(k).get("size_cm", [])
		print("%-18s parts %2d  size cm %5.1f x %4.1f x %4.1f  (export says %s)" % [k, n.get_child_count(), cm.x, cm.y, cm.z, str(want)])
		if n.get_child_count() == 0 or cm.x > 60.0:
			bad += 1
		n.free()
	print("%d item(s) problem." % bad)
	quit(1 if bad > 0 else 0)
