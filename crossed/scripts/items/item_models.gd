class_name ItemModels
extends RefCounted
## Builds a Node3D for an item from data/items/items.json (the Item Modeler export). A2 / v1.
## Units are metres, +Y up, long items along X, front toward -X. Each part has a shape, colour, finish and texture.
## Not yet: examine pins, the inspect-view pose, per-part texture rotation (`tr`).

const SURFACE := preload("res://shaders/ps1_surface.gdshader")
const PATH := "res://data/items/items.json"
static var _data := {}

static func data() -> Dictionary:
	if _data.is_empty():
		_data = JSON.parse_string(FileAccess.get_file_as_string(PATH))
	return _data

static func keys() -> Array:
	return data()["items"].keys()

static func info(key: String) -> Dictionary:
	return data()["items"].get(key, {})

static func build(key: String) -> Node3D:
	var it: Dictionary = info(key)
	var root := Node3D.new()
	root.name = key
	if it.is_empty():
		push_warning("ItemModels: unknown item %s" % key)
		return root
	for part in it["parts"]:
		root.add_child(_part(part))
	root.set_meta("name", it.get("name", key))
	root.set_meta("desc", it.get("desc", ""))
	root.set_meta("category", it.get("cat", ""))
	return root

static func _texture(t: String) -> Texture2D:
	if t == "":
		return null
	var path: String = data()["textures"].get(t, "")
	if path == "":
		path = "res://assets/textures/items/u_%s.png" % t        # user-painted textures
	return load(path) if ResourceLoader.exists(path) else null

static func _material(part: Dictionary) -> Material:
	var m := ShaderMaterial.new()
	var mat: String = part.get("mat", "matte")
	if mat == "glass":
		m.shader = load("res://shaders/ps1_glass.gdshader")
		m.set_shader_parameter("albedo", Color(part.get("c", "#ffffff")))
		return m
	m.shader = SURFACE
	m.set_shader_parameter("albedo", Color(part.get("c", "#888888")))
	m.set_shader_parameter("world_uv", false)
	m.set_shader_parameter("snap_resolution", Vector2(1280, 960))    # items are close to the camera: finer snap
	var t := _texture(part.get("t", ""))
	if t:
		m.set_shader_parameter("albedo_tex", t)
	if mat == "glow":
		m.set_shader_parameter("emission_strength", 1.0)
		m.set_shader_parameter("emission_color", Color(part.get("c", "#ffffff")))
	return m

static func _part(part: Dictionary) -> MeshInstance3D:
	var d: Array = part["d"]
	var mesh: Mesh
	match part["s"]:
		"cyl":
			var c := CylinderMesh.new()
			c.top_radius = d[0] * 0.5
			c.bottom_radius = d[0] * 0.5
			c.height = d[1]
			c.radial_segments = int(part.get("seg", 12))
			mesh = c
		"cone":
			var c := CylinderMesh.new()
			c.top_radius = d[0] * 0.5 * float(part.get("k", 0.0))
			c.bottom_radius = d[0] * 0.5
			c.height = d[1]
			c.radial_segments = int(part.get("seg", 12))
			mesh = c
		"sphere":
			var sp := SphereMesh.new()
			sp.radius = d[0] * 0.5
			sp.height = d[1]
			sp.radial_segments = int(part.get("seg", 8))
			sp.rings = maxi(4, int(part.get("seg", 8)) / 2)
			mesh = sp
		"torus":
			var tm := TorusMesh.new()
			tm.outer_radius = d[0] * 0.5
			tm.inner_radius = maxf(d[0] * 0.5 - float(part.get("k", 0.1)) * d[0], 0.0005)
			tm.rings = int(part.get("seg", 12))
			mesh = tm
		"capsule":
			var cm := CapsuleMesh.new()
			cm.radius = d[0] * 0.5
			cm.height = maxf(d[1], d[0])
			cm.radial_segments = int(part.get("seg", 8))
			mesh = cm
		_:    # box, card (a flat box), anything unknown
			var b := BoxMesh.new()
			b.size = Vector3(d[0], d[1], d[2])
			mesh = b
	var mi := MeshInstance3D.new()
	mi.name = part.get("name", "Part")
	mi.mesh = mesh
	mi.material_override = _material(part)
	var p: Array = part.get("p", [0, 0, 0])
	var r: Array = part.get("r", [0, 0, 0])
	mi.position = Vector3(p[0], p[1], p[2])
	mi.rotation_degrees = Vector3(r[0], r[1], r[2])
	return mi
