extends SceneTree
func _init():
	var ok := 0; var bad := []
	var idx = JSON.parse_string(FileAccess.get_file_as_string("res://assets/map models/index.json"))
	var it = JSON.parse_string(FileAccess.get_file_as_string("res://data/items/items_v2.json"))
	var L := []
	for a in idx["assets"]: L.append(["res://" + a["path"], int(a["tris"])])
	for d in it["items"]: L.append([d["glb"], int(d["tris"])])
	for e in L:
		var ps = load(e[0])
		if ps == null: bad.append(e[0]); continue
		var n = ps.instantiate(); var t := 0
		var st := [n]
		while st.size():
			var c = st.pop_back(); st.append_array(c.get_children())
			if c is MeshInstance3D and c.mesh:
				for s in c.mesh.get_surface_count(): t += c.mesh.surface_get_arrays(s)[Mesh.ARRAY_INDEX].size() / 3
		if t == e[1]: ok += 1
		else: bad.append([e[0], t, e[1]])
		n.free()
	print("chk ok=", ok, " bad=", bad)
	quit()
