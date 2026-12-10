extends SceneTree
## Model contract checker (A2). Loads every character/monster .glb and reports what is missing against
## data/models/contract.json. Run:
##   godot --headless --path . -s res://tests/model_check.gd [-- dump]
## Exit code 1 if any non-optional model fails. "dump" also prints each model's bones and animations.

const DIR := "res://assets/characters/"
const CONTRACT := "res://data/models/contract.json"

func _init() -> void:
	var contract: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CONTRACT))
	var dump := "dump" in OS.get_cmdline_user_args()
	var fails := 0
	var rows: Array[String] = []
	var files := DirAccess.get_files_at(DIR)
	files.sort()
	for f in files:
		if not f.ends_with(".glb"):
			continue
		var id := f.get_basename()
		var role := _role_of(id, contract)
		var r := _check(id, role, contract)
		var status := "OK" if r.problems.is_empty() else "FAIL"
		if status == "FAIL" and role.get("optional", false):
			status = "warn"
		elif status == "FAIL":
			fails += 1
		rows.append("%-20s %-8s %-5s tris %6d  h %.2f  anims %2d  %s" % [id, role.get("name", "?"), status, r.tris, r.height, r.anims.size(), "; ".join(r.problems)])
		if dump:
			rows.append("    bones: %s" % ", ".join(r.bones))
			rows.append("    anims: %s" % ", ".join(r.anims))
	print("\n".join(rows))
	print("\n%d model(s) failed the contract." % fails)
	quit(1 if fails > 0 else 0)

func _role_of(id: String, contract: Dictionary) -> Dictionary:
	var roles: Dictionary = contract["roles"]
	for name in roles:
		var role: Dictionary = roles[name]
		for pattern in role.get("ids", []):
			if id.match(pattern):
				var out := role.duplicate()
				out["name"] = name
				return out
	var d: Dictionary = roles[contract["default_role"]].duplicate()
	d["name"] = contract["default_role"]
	return d

func _check(id: String, role: Dictionary, contract: Dictionary) -> Dictionary:
	var out := {"problems": [], "tris": 0, "height": 0.0, "bones": [], "anims": []}
	var scene := load(DIR + id + ".glb") as PackedScene
	if scene == null:
		out.problems.append("cannot load")
		return out
	var root := scene.instantiate()
	var skel := root.find_child("Skeleton3D", true, false) as Skeleton3D
	var ap := root.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if skel == null:
		out.problems.append("no Skeleton3D")
	else:
		for i in skel.get_bone_count():
			out.bones.append(skel.get_bone_name(i))
		for b in contract["required_bones"]:
			if skel.find_bone(b) < 0:
				out.problems.append("bone " + b)
	if ap == null:
		out.problems.append("no AnimationPlayer")
	else:
		out.anims = Array(ap.get_animation_list())
		for a in role.get("required_animations", []):
			if not ap.has_animation(a):
				out.problems.append("anim " + a)
	var aabb := AABB()
	var first := true
	var slots: Array[String] = []
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if m.mesh == null:
			continue
		var box := m.mesh.get_aabb()
		aabb = box if first else aabb.merge(box)
		first = false
		for s in m.mesh.get_surface_count():
			var arrays := m.mesh.surface_get_arrays(s)
			var idx = arrays[Mesh.ARRAY_INDEX]
			out.tris += (idx.size() if idx != null else arrays[Mesh.ARRAY_VERTEX].size()) / 3
			var mat := m.mesh.surface_get_material(s)
			var mname := mat.resource_name if mat else ""
			var suffix := mname.get_slice("_", mname.get_slice_count("_") - 1)
			if not suffix in contract["material_slots"]:
				slots.append(mname if mname != "" else "(unnamed)")
	out.height = aabb.size.y
	if not slots.is_empty():
		out.problems.append("material slot fallback: " + ",".join(slots.slice(0, 3)))
	if out.tris > role.get("max_tris", 1000000):
		out.problems.append("tris > %d" % role["max_tris"])
	root.free()
	return out
