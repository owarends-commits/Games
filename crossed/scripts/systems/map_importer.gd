class_name MapImporter
extends RefCounted
## Builds a Node3D from a Map Designer export (data/maps/*.json) at runtime. A2 / v1.
## Handles: floors, walls (with door/window openings), props (from designer_assets.json parts),
## lights, cameras (kept as Camera3D nodes with their zone and mode), markers and figures.
## Not yet: roofs, ceilings, stairs, stages, multi-level elevation beyond `elev`, asset glow tags, searchables.
## Camera yaw/pitch sign convention is a guess (unverified against the Designer).

const SURFACE := preload("res://shaders/ps1_surface.gdshader")
const TEX_DIRS := ["md", "v11", "v12"]
static var _mat_cache := {}
static var _assets := {}

static func build(path: String) -> Node3D:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	if _assets.is_empty():
		var ad: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/maps/designer_assets.json"))
		_assets = ad["assets"]
	var root := Node3D.new()
	root.name = data.get("name", "Map")
	var elev := {}
	for lv in data["levels"]:
		elev[lv["id"]] = float(lv.get("elev", 0.0))
	var groups := {}
	for t in ["Floors", "Walls", "Props", "Lights", "Cameras", "Markers"]:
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
			_:
				node = _box(Vector3(d[0], d[1], d[2]), mat, false)
		var p: Array = part.get("p", [0, 0, 0])
		var r: Array = part.get("r", [0, 0, 0])
		node.position = Vector3(p[0], p[1], p[2])
		node.rotation_degrees = Vector3(r[0], r[1], r[2])
		root.add_child(node)
	return root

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
