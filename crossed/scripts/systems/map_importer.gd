class_name MapImporter
extends RefCounted
## Builds a Node3D from a Map Designer export (data/maps/*.json) at runtime. A2 / v1.
## Handles: floors, walls (with door/window openings), props (from designer_assets.json parts),
## lights, cameras (kept as Camera3D nodes with their zone and mode), markers and figures.
## Also: stairs, platforms (stages), ceilings, roofs (gable, shed, flat; hip is built as gable), prop collision for
## solid assets, asset lights (the "light" tag) and searchables (the "search" tag).
## Unverified guesses: camera yaw/pitch sign, stair and roof orientation, texture tile sizes.
## Not yet: floor holes where stairs pass through, true hip roofs.

const SURFACE := preload("res://shaders/ps1_surface.gdshader")
const TEX_DIRS := ["md", "v11", "v12"]
static var _mat_cache := {}
static var _assets := {}
static var _contents := {}

static func build(path: String) -> Node3D:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	if _assets.is_empty():
		var ad: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/maps/designer_assets.json"))
		_assets = ad["assets"]
	_contents = {}
	var cpath := path.get_basename() + "_contents.json"     # optional: what each searchable holds
	if ResourceLoader.exists(cpath) or FileAccess.file_exists(cpath):
		var cd: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(cpath))
		_contents = cd.get("contents", {})
	var root := Node3D.new()
	root.name = data.get("name", "Map")
	var elev := {}
	for lv in data["levels"]:
		elev[lv["id"]] = float(lv.get("elev", 0.0))
	var dark: Array = []
	for lv in data["levels"]:
		if lv.get("dark", false):
			dark.append(lv["id"])
	root.set_meta("dark_levels", dark)
	var groups := {}
	for t in ["Floors", "Walls", "Props", "Lights", "Cameras", "Markers", "Structures"]:
		var g := Node3D.new()
		g.name = t
		root.add_child(g)
		groups[t] = g
	for o in data["objects"]:
		var y: float = elev.get(o.get("level", ""), 0.0)
		match o["type"]:
			"floor": groups["Floors"].add_child(_floor(o, y))
			"wall": groups["Walls"].add_child(_wall(o, y))
			"prop": groups["Props"].add_child(_prop(o, y))
			"light": groups["Lights"].add_child(_light(o, y))
			"camera": groups["Cameras"].add_child(_camera(o, y))
			"marker", "figure": groups["Markers"].add_child(_marker(o, y))
			"stairs": groups["Structures"].add_child(_stairs(o, y, elev))
			"platform": groups["Structures"].add_child(_platform(o, y))
			"ceiling": groups["Structures"].add_child(_ceiling(o, y))
			"roof": groups["Structures"].add_child(_roof(o, y))
	return root

## "b:brick" -> assets/textures/{md,v11,v12}/brick.png (the Designer's built-in names); "" -> flat colour.
static func _texture(name: String) -> Texture2D:
	var n := name.trim_prefix("b:")
	if n == "":
		return null
	for d in TEX_DIRS:
		var p := "res://assets/textures/%s/%s.png" % [d, n]
		if ResourceLoader.exists(p):
			return load(p)
	return null

static func _material(tex_name: String, color: Color, tile := 1.0) -> ShaderMaterial:
	var key := "%s|%s|%s" % [tex_name, color.to_html(), tile]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := ShaderMaterial.new()
	m.shader = SURFACE
	var t := _texture(tex_name)
	m.set_shader_parameter("albedo", color)
	if t:
		m.set_shader_parameter("albedo_tex", t)
		m.set_shader_parameter("world_uv", true)
		m.set_shader_parameter("uv_scale", Vector2.ONE / maxf(tile, 0.05))
	else:
		m.set_shader_parameter("world_uv", false)
	_mat_cache[key] = m
	return m

static func _box(size: Vector3, mat: Material, solid := true) -> Node3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	if not solid:
		return mi
	var body := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = size
	cs.shape = sh
	body.add_child(cs)
	body.add_child(mi)
	return body

static func _floor(o: Dictionary, y: float) -> Node3D:
	var thick := 0.1
	var n := _box(Vector3(o["w"], thick, o["d"]), _material(o.get("tex", ""), Color.WHITE, float(o.get("scale", 1))))
	n.position = Vector3(o["x"] + o["w"] * 0.5, y - thick * 0.5, o["z"] + o["d"] * 0.5)
	n.name = "Floor_" + str(o["id"])
	return n

static func _wall(o: Dictionary, y: float) -> Node3D:
	var a := Vector2(o["a"][0], o["a"][1])
	var b := Vector2(o["b"][0], o["b"][1])
	var length := a.distance_to(b)
	var h: float = o.get("height", 2.4)
	var th: float = o.get("thick", 0.15)
	var mat := _material(o.get("texA", ""), Color.WHITE, float(o.get("scale", 1)))
	var root := Node3D.new()
	root.name = "Wall_" + str(o["id"])
	root.position = Vector3(a.x, y, a.y)
	root.rotation.y = -atan2(b.y - a.y, b.x - a.x)    # local +X runs from a to b
	# slices along the wall: [start, end, y0, y1]
	var pieces: Array = []
	var cursor := 0.0
	var ops: Array = (o.get("openings", []) as Array).duplicate()
	ops.sort_custom(func(p, q): return p["at"] < q["at"])
	for op in ops:
		var s: float = clampf(op["at"] - op["width"] * 0.5, 0.0, length)
		var e: float = clampf(op["at"] + op["width"] * 0.5, 0.0, length)
		if s > cursor:
			pieces.append([cursor, s, 0.0, h])
		if op.get("sill", 0.0) > 0.0:
			pieces.append([s, e, 0.0, op["sill"]])
		if op.get("top", h) < h:
			pieces.append([s, e, op["top"], h])
		cursor = maxf(cursor, e)
		if op.get("kind", "") == "door":
			var door := Door.new()
			door.name = "Door_" + str(op.get("id", ""))
			door.width = e - s
			door.height = op.get("top", 2.05)
			door.texture = _material("b:wood_dark", Color(0.75, 0.7, 0.65))
			if op.get("hinge", "start") == "end":
				door.position = Vector3(e, 0, 0)
				door.rotation_degrees.y = 180.0
			else:
				door.position = Vector3(s, 0, 0)
			root.add_child(door)
	if cursor < length:
		pieces.append([cursor, length, 0.0, h])
	for p in pieces:
		var sz := Vector3(p[1] - p[0], p[3] - p[2], th)
		if sz.x < 0.001 or sz.y < 0.001:
			continue
		var bx := _box(sz, mat)
		bx.position = Vector3((p[0] + p[1]) * 0.5, (p[2] + p[3]) * 0.5, 0)
		root.add_child(bx)
	return root

static func _prop(o: Dictionary, y: float) -> Node3D:
	var root := Node3D.new()
	root.name = "%s_%s" % [o.get("asset", "prop"), o["id"]]
	root.position = Vector3(o["x"], y, o["z"])
	root.rotation_degrees.y = -float(o.get("rot", 0))
	var sc := float(o.get("scale", 1))
	root.scale = Vector3.ONE * sc
	root.set_meta("asset", o.get("asset", ""))
	if o.get("note", "") != "":
		root.set_meta("note", o["note"])
	var asset: Dictionary = _assets.get(o.get("asset", ""), {})
	var bounds := AABB()
	var have_bounds := false
	for part in asset.get("parts", []):
		var d: Array = part["d"]
		var mat := _material(part.get("t", ""), Color(part.get("c", "#888888")))
		var node: Node3D
		match part.get("s", "box"):
			"cyl":
				node = _mesh_node(_cylinder(d), mat)
			"sphere":
				node = _mesh_node(_sphere(d), mat)
			"cone":
				node = _mesh_node(_cone(d), mat)
			"wedge":
				var pm := PrismMesh.new()
				pm.size = Vector3(d[0], d[1], d[2])
				node = _mesh_node(pm, mat)
			_:
				node = _box(Vector3(d[0], d[1], d[2]), mat, false)
		var p: Array = part.get("p", [0, 0, 0])
		var r: Array = part.get("r", [0, 0, 0])
		node.position = Vector3(p[0], p[1], p[2])
		node.rotation_degrees = Vector3(r[0], r[1], r[2])
		root.add_child(node)
		var pb := AABB(Vector3(p[0] - d[0] * 0.5, p[1] - d[1] * 0.5, p[2] - d[2] * 0.5), Vector3(d[0], d[1], d[2]))
		bounds = pb if not have_bounds else bounds.merge(pb)
		have_bounds = true
	var searchable: bool = asset.get("search", false)
	if have_bounds and (searchable or o.get("solid", asset.get("solid", false))):
		var body: StaticBody3D
		if searchable:
			var sb := Searchable.new()
			var c: Dictionary = _contents.get(str(o["id"]), {})
			sb.contents.assign(c.get("items", []))
			body = sb
		else:
			body = StaticBody3D.new()
		body.name = "Collision"
		var cs := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = bounds.size
		cs.shape = sh
		cs.position = bounds.get_center()
		body.add_child(cs)
		root.add_child(body)
	if have_bounds and asset.get("light", false):
		var l := OmniLight3D.new()
		l.name = "AssetLight"
		l.position = Vector3(bounds.get_center().x, bounds.end.y, bounds.get_center().z)
		l.light_color = Color("#ffc888")
		l.light_energy = 0.8
		l.omni_range = 4.0
		root.add_child(l)
	if searchable:
		root.set_meta("searchable", true)
		root.add_to_group("searchables")
	return root

## Where the map's player figure stands (the figure marked "player"), or the origin.
static func player_spawn(map: Node3D) -> Transform3D:
	for m in map.get_node("Markers").get_children():
		if m.has_meta("player") and m.get_meta("player"):
			return (m as Node3D).transform
	return Transform3D.IDENTITY

static func _mesh_node(mesh: Mesh, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	return mi

static func _cylinder(d: Array) -> Mesh:    # d = [diameter x, height, diameter z]
	var m := CylinderMesh.new()
	m.top_radius = d[0] * 0.5
	m.bottom_radius = d[0] * 0.5
	m.height = d[1]
	m.radial_segments = 10
	return m

static func _cone(d: Array) -> Mesh:
	var m := CylinderMesh.new()
	m.top_radius = 0.0
	m.bottom_radius = d[0] * 0.5
	m.height = d[1]
	m.radial_segments = 10
	return m

static func _sphere(d: Array) -> Mesh:
	var m := SphereMesh.new()
	m.radius = d[0] * 0.5
	m.height = d[1]
	m.radial_segments = 10
	m.rings = 6
	return m

static func _light(o: Dictionary, y: float) -> Node3D:
	var l := OmniLight3D.new()
	l.position = Vector3(o["x"], y + o.get("y", 2.0), o["z"])
	l.light_color = Color(o.get("color", "#ffffff"))
	l.light_energy = o.get("energy", 1.0)
	l.omni_range = o.get("range", 5.0)
	return l

static func _camera(o: Dictionary, y: float) -> Node3D:
	var c := Camera3D.new()
	c.name = o.get("name", "Camera")
	c.position = Vector3(o["x"], y + o.get("y", 1.6), o["z"])
	c.rotation_degrees = Vector3(o.get("pitch", 0), -float(o.get("yaw", 0)), 0)
	c.fov = o.get("fov", 60.0)
	c.set_meta("mode", o.get("mode", "fixed"))
	c.set_meta("zone", o.get("zone", {}))
	c.add_to_group("map_cameras")
	return c

static func _marker(o: Dictionary, y: float) -> Node3D:
	var m := Marker3D.new()
	m.name = "%s_%s" % [o["type"], o.get("label", o.get("who", o["id"]))]
	m.position = Vector3(o["x"], y, o["z"])
	m.rotation_degrees.y = -float(o.get("rot", 0))
	for k in o:
		if k in ["id", "type", "x", "z", "level"]:
			continue
		m.set_meta(k, o[k])
	return m

# ---- structures -------------------------------------------------------------------------------------------

static func _stairs(o: Dictionary, y: float, elev: Dictionary) -> Node3D:
	var rise: float = elev.get(o.get("to", ""), y) - y
	var run: float = o.get("run", 3.0)
	var width: float = o.get("width", 1.0)
	var root := Node3D.new()
	root.name = "Stairs_" + str(o["id"])
	root.position = Vector3(o["x"], y, o["z"])
	root.rotation_degrees.y = -float(o.get("rot", 0))     # local +X is the direction of travel (unverified)
	var mat := _material(o.get("tex", ""), Color(0.6, 0.6, 0.6))
	var n := maxi(1, ceili(absf(rise) / 0.19))
	var tread := run / n
	for i in n:
		var top := rise * float(i + 1) / n
		var lo := minf(0.0, top)
		var hi := maxf(0.0, top)
		var bx := _box(Vector3(tread, maxf(hi - lo, 0.05), width), mat, false)
		bx.position = Vector3(tread * (i + 0.5), (lo + hi) * 0.5, 0)
		root.add_child(bx)
	# one tilted collider so the player walks the slope instead of catching on each tread
	var len := Vector2(run, rise).length()
	var ramp := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = Vector3(len, 0.1, width)
	cs.shape = sh
	ramp.add_child(cs)
	ramp.position = Vector3(run * 0.5, rise * 0.5, 0)
	ramp.rotation.z = atan2(rise, run)
	root.add_child(ramp)
	root.set_meta("to_level", o.get("to", ""))
	return root

static func _platform(o: Dictionary, y: float) -> Node3D:
	var h: float = o.get("h", 0.5)
	var root := Node3D.new()
	root.name = "Platform_" + str(o["id"])
	var body := _box(Vector3(o["w"], h, o["d"]), _material(o.get("tex", ""), Color.WHITE))
	body.position = Vector3(o["x"] + o["w"] * 0.5, y + h * 0.5, o["z"] + o["d"] * 0.5)
	root.add_child(body)
	var smat := _material(o.get("texSide", o.get("tex", "")), Color.WHITE)
	var n := maxi(1, ceili(h / 0.19))
	for st in o.get("steps", []):
		var edge: String = st.get("edge", "s")
		var along: float = st.get("at", 0.5)
		var wd: float = st.get("width", 1.0)
		for i in n:
			var top := h * float(n - i) / n
			var depth := 0.3
			var off := 0.3 * i + depth * 0.5
			var c := Vector3(o["x"], y + top * 0.5, o["z"])
			var size := Vector3(wd, top, depth)
			match edge:
				"s": c += Vector3(o["w"] * along, 0, o["d"] + off)
				"n": c += Vector3(o["w"] * along, 0, -off)
				"e":
					c += Vector3(o["w"] + off, 0, o["d"] * along)
					size = Vector3(depth, top, wd)
				_:
					c += Vector3(-off, 0, o["d"] * along)
					size = Vector3(depth, top, wd)
			var sb := _box(size, smat)
			sb.position = c
			root.add_child(sb)
	return root

static func _ceiling(o: Dictionary, y: float) -> Node3D:
	var thick := 0.1
	var n := _box(Vector3(o["w"], thick, o["d"]), _material(o.get("tex", ""), Color.WHITE, float(o.get("scale", 1))), false)
	n.position = Vector3(o["x"] + o["w"] * 0.5, y + o.get("h", 2.4) + thick * 0.5, o["z"] + o["d"] * 0.5)
	n.name = "Ceiling_" + str(o["id"])
	return n

static func _roof(o: Dictionary, y: float) -> Node3D:
	var ov: float = o.get("overhang", 0.3)
	var w: float = o["w"] + ov * 2.0
	var d: float = o["d"] + ov * 2.0
	var pitch := deg_to_rad(float(o.get("pitch", 30)))
	var base: float = y + o.get("base", 2.4)
	var mat := _material(o.get("tex", ""), Color.WHITE)
	var root := Node3D.new()
	root.name = "Roof_" + str(o["id"])
	root.position = Vector3(o["x"] + o["w"] * 0.5, base, o["z"] + o["d"] * 0.5)
	var style: String = o.get("style", "gable")
	if style == "flat":
		var f := _box(Vector3(w, o.get("thick", 0.12), d), mat, false)
		root.add_child(f)
	elif style == "shed":
		var high: String = o.get("high", "n")
		var along_x := high == "e" or high == "w"
		var run := w if along_x else d
		var rise := run * tan(pitch)
		var slab := _box(Vector3(run / cos(pitch), o.get("thick", 0.12), d if along_x else w), mat, false)
		slab.position.y = rise * 0.5
		var sign := 1.0 if high in ["e", "s"] else -1.0
		slab.rotation.z = sign * pitch
		if not along_x:
			var pivot := Node3D.new()
			pivot.rotation.y = PI * 0.5
			pivot.add_child(slab)
			root.add_child(pivot)
		else:
			root.add_child(slab)
	else:    # gable (hip is built as a gable for now)
		var ridge_z: bool = o.get("ridge", "z") == "z"
		var span := w if ridge_z else d
		var length := d if ridge_z else w
		var rise := span * 0.5 * tan(pitch)
		var pm := PrismMesh.new()
		pm.size = Vector3(span, rise, length)
		var mi := _mesh_node(pm, mat)
		mi.position.y = rise * 0.5
		if not ridge_z:
			mi.rotation.y = PI * 0.5
		root.add_child(mi)
	return root
