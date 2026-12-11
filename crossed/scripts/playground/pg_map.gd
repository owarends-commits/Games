class_name PGMap
extends Node3D
## Builds a Combat Playground map from the browser playground's map JSON (data/playground/maps/*.json, exported by
## tools/previews/src/godot_maps.js): floors, walls with doors, windows and gaps, furniture (boxes the size of each model),
## pillars, lights, roofs, stairs between levels. Keeps a path grid per level for the creatures.

const CELL := 0.25
var doc: Dictionary
var assets: Dictionary = {}
var spawn_pos := Vector3.ZERO
var spawn_yaw := 0.0
var enemy_spots: Array = []          ## [{kind, pos, yaw, start}]
var doors: Array = []                ## {body, hinge, leaf, open (0..1), target, hp, broken, mid}
var windows: Array = []              ## {glass, body, broken, mid}
var containers: Array = []           ## {pos, items, name, searched}
var pickups: Array = []              ## {node, item, qty}
var stairs: Array = []               ## {lo, hi, a (bottom middle), b (top middle), rect}
var levels: Array = [0.0]            ## floor heights
var bounds := Rect2()
var grids := {}                      ## level -> AStarGrid2D
var _solid_rects: Array = []         ## [Rect2, level, height] for the path grid
var _mats := {}

func build(d: Dictionary, asset_table: Dictionary) -> void:
	doc = d
	assets = asset_table
	var objs: Array = d.get("objects", [])
	var lv_set := {0.0: true}
	for o in objs:
		if o.has("lv"):
			lv_set[float(o["lv"])] = true
	for o in objs:
		if o.get("type") == "stairs":
			lv_set[float(o.get("lv", 0.0))] = true
			lv_set[float(o.get("lv", 0.0)) + float(o.get("rise", 3.2))] = true
	levels = lv_set.keys()
	levels.sort()
	var multi := levels.size() > 1
	bounds = Rect2(Vector2(-5, -5), Vector2(10, 10))
	for o in objs:
		match String(o.get("type", "")):
			"floor": _floor(o, multi)
			"wall": _wall(o)
			"prop": _prop(o)
			"block": _block(o)
			"pillar": _pillar(o)
			"light": _light(o)
			"roof": _roof(o)
			"stairs": _stairs(o)
			"path": _path(o)
			"spawn":
				spawn_pos = Vector3(float(o["x"]), _lv(o) + 0.05, float(o["z"]))
				spawn_yaw = deg_to_rad(float(o.get("yaw", 0)))
			"enemy":
				enemy_spots.append({"kind": String(o.get("kind", "across")), "pos": Vector3(float(o["x"]), _lv(o), float(o["z"])),
					"yaw": deg_to_rad(float(o.get("yaw", 0))), "start": String(o.get("start", "hunting"))})
			"item":
				_pickup(Vector3(float(o["x"]), _lv(o), float(o["z"])), String(o.get("item", "")), int(o.get("qty", 1)))
			"exit":
				_marker(Vector3(float(o["x"]), _lv(o), float(o["z"])), Color(0.2, 0.8, 0.3, 0.35), float(o.get("r", 0.7)))
	_environment(d.get("env", {}))
	_build_grids()

func _lv(o: Dictionary) -> float:
	return float(o.get("lv", 0.0))

# ---------------------------------------------------------------- materials and boxes
func _mat(col: String, rough := 0.9) -> StandardMaterial3D:
	var key := col + str(rough)
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color.html(col) if col != "" else Color(0.45, 0.42, 0.38)
	m.roughness = rough
	_mats[key] = m
	return m

func _box(pos: Vector3, size: Vector3, col: String, yaw := 0.0, solid := true, level := 0.0, grid := true) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.position = pos
	body.rotation.y = yaw
	add_child(body)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = _mat(col)
	body.add_child(mi)
	if solid:
		var cs := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = size
		cs.shape = sh
		body.add_child(cs)
		if grid:
			_solid_rects.append([pos, size, yaw, level])
	else:
		body.collision_layer = 0
	return body

func _grow(p: Vector3) -> void:
	bounds = bounds.expand(Vector2(p.x, p.z))

# ---------------------------------------------------------------- pieces
func _floor(o: Dictionary, multi: bool) -> void:
	var w := float(o["w"]); var dd := float(o["d"]); var lv := _lv(o)
	var y := lv + float(o.get("y", 0.0))
	var th := 0.2 if multi else 0.1
	var c := Vector3(float(o["x"]) + w / 2.0, y - th / 2.0, float(o["z"]) + dd / 2.0)
	# a floor with a stairwell coming up through it gets a hole: built as strips round each opening
	var holes: Array = []
	for s in doc.get("objects", []):
		if s.get("type") == "stairs" and abs(float(s.get("lv", 0)) + float(s.get("rise", 3.2)) - lv) < 0.05:
			holes.append(Rect2(float(s["x"]), float(s["z"]), float(s["w"]), float(s["d"])))
	var rect := Rect2(float(o["x"]), float(o["z"]), w, dd)
	for r in _cut(rect, holes):
		_box(Vector3(r.position.x + r.size.x / 2.0, y - th / 2.0, r.position.y + r.size.y / 2.0), Vector3(r.size.x, th, r.size.y), String(o.get("colA", "#4a453d")), 0.0, true, lv, false)
	_grow(Vector3(rect.position.x, 0, rect.position.y))
	_grow(Vector3(rect.end.x, 0, rect.end.y))

func _cut(r: Rect2, holes: Array) -> Array:
	var out := [r]
	for h in holes:
		var nxt := []
		for a in out:
			var ar: Rect2 = a
			if not ar.intersects(h):
				nxt.append(ar)
				continue
			var i := ar.intersection(h)
			if i.position.y > ar.position.y:
				nxt.append(Rect2(ar.position.x, ar.position.y, ar.size.x, i.position.y - ar.position.y))
			if i.end.y < ar.end.y:
				nxt.append(Rect2(ar.position.x, i.end.y, ar.size.x, ar.end.y - i.end.y))
			if i.position.x > ar.position.x:
				nxt.append(Rect2(ar.position.x, i.position.y, i.position.x - ar.position.x, i.size.y))
			if i.end.x < ar.end.x:
				nxt.append(Rect2(i.end.x, i.position.y, ar.end.x - i.end.x, i.size.y))
		out = nxt
	return out

func _wall(o: Dictionary) -> void:
	var a := Vector2(o["a"][0], o["a"][1]); var b := Vector2(o["b"][0], o["b"][1])
	var L := a.distance_to(b)
	if L < 0.01:
		return
	var h := float(o.get("height", 3.0)); var t := float(o.get("thick", 0.2)); var base := _lv(o)
	var col := String(o.get("color", "#5e594f"))
	var u := (b - a) / L
	var yaw := -atan2(u.y, u.x)
	var piece := func(s0: float, s1: float, y0: float, y1: float, c: String, solid := true) -> StaticBody3D:
		if s1 - s0 < 0.005 or y1 - y0 < 0.005:
			return null
		var m := a + u * ((s0 + s1) / 2.0)
		return _box(Vector3(m.x, base + (y0 + y1) / 2.0, m.y), Vector3(s1 - s0, y1 - y0, t), c, yaw, solid, base)
	var ops: Array = o.get("openings", []).duplicate()
	ops.sort_custom(func(p, q): return float(p["at"]) < float(q["at"]))
	var s := 0.0
	for op in ops:
		var wdt := float(op.get("width", 1.0))
		var s0: float = clamp(float(op["at"]) - wdt / 2.0, 0.0, L)
		var s1: float = clamp(float(op["at"]) + wdt / 2.0, 0.0, L)
		var kind := String(op.get("kind", "door"))
		if s0 > s:
			piece.call(s, s0, 0.0, h, col)
		var top := float(op.get("top", 2.2 if kind == "window" else 2.1))
		var mid2 := a + u * ((s0 + s1) / 2.0)
		if kind == "window":
			var sill := float(op.get("sill", 0.9))
			piece.call(s0, s1, 0.0, sill, col)
			var glass: StaticBody3D = piece.call(s0, s1, sill, top, "#9ab8c8")
			if glass:
				var gm: MeshInstance3D = glass.get_child(0)
				var mat := StandardMaterial3D.new()
				mat.albedo_color = Color(0.6, 0.75, 0.85, 0.25)
				mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				gm.material_override = mat
				(gm.mesh as BoxMesh).size.z = 0.03
				windows.append({"glass": glass, "broken": false, "mid": Vector3(mid2.x, base + sill, mid2.y), "sill": sill, "normal": Vector3(-u.y, 0, u.x), "level": base})
		elif kind == "door":
			_door(a + u * s0, a + u * s1, base, top, t, bool(op.get("closed", false)), bool(op.get("locked", false)))
		if top < h:
			piece.call(s0, s1, top, h, col)
		s = s1
	if s < L:
		piece.call(s, L, 0.0, h, col)
	_grow(Vector3(a.x, 0, a.y))
	_grow(Vector3(b.x, 0, b.y))

func _door(p0: Vector2, p1: Vector2, base: float, top: float, t: float, closed: bool, locked: bool) -> void:
	var w := p0.distance_to(p1)
	var hinge := Node3D.new()
	hinge.position = Vector3(p0.x, base, p0.y)
	hinge.rotation.y = -atan2(p1.y - p0.y, p1.x - p0.x)
	add_child(hinge)
	var leaf := StaticBody3D.new()
	leaf.position = Vector3(w / 2.0, top / 2.0, 0)
	hinge.add_child(leaf)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(w - 0.04, top - 0.02, 0.06)
	mi.mesh = bm
	mi.material_override = _mat("#5a4632" if not locked else "#4a3a5a")
	leaf.add_child(mi)
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = bm.size
	cs.shape = sh
	leaf.add_child(cs)
	var mid := (p0 + p1) / 2.0
	var d := {"hinge": hinge, "leaf": leaf, "open": 0.0 if closed else 1.0, "target": 0.0 if closed else 1.0, "hp": 6.0,
		"broken": false, "locked": locked, "mid": Vector3(mid.x, base, mid.y), "level": base, "yaw0": hinge.rotation.y}
	doors.append(d)
	_set_door(d)

func _set_door(d: Dictionary) -> void:
	(d["hinge"] as Node3D).rotation.y = float(d["yaw0"]) - float(d["open"]) * deg_to_rad(95.0)

func door_near(p: Vector3, r := 1.4) -> Dictionary:
	var best := {}
	var bd := r
	for d in doors:
		if d["broken"]:
			continue
		var dd := Vector2(p.x, p.z).distance_to(Vector2(d["mid"].x, d["mid"].z))
		if dd < bd and abs(p.y - float(d["level"])) < 1.6:
			bd = dd
			best = d
	return best

func toggle_door(d: Dictionary) -> String:
	if d.is_empty():
		return ""
	if d["locked"]:
		return "Locked."
	d["target"] = 0.0 if float(d["target"]) > 0.5 else 1.0
	return "The door swings %s." % ("open" if d["target"] > 0.5 else "shut")

func damage_door(d: Dictionary, amt: float) -> void:
	d["hp"] = float(d["hp"]) - amt
	if d["hp"] <= 0.0 and not d["broken"]:
		d["broken"] = true
		(d["hinge"] as Node3D).queue_free()

func _prop(o: Dictionary) -> void:
	var a: Dictionary = assets.get(String(o.get("asset", "")), {})
	var mn: Array = a.get("min", [-0.5, 0, -0.5]); var mx: Array = a.get("max", [0.5, 1, 0.5])
	var sc := float(o.get("scale", 1.0))
	var size := Vector3((mx[0] - mn[0]) * sc * float(o.get("sx", 1.0)), (mx[1] - mn[1]) * sc * float(o.get("sy", 1.0)), (mx[2] - mn[2]) * sc * float(o.get("sz", 1.0)))
	var flat: bool = size.y < 0.06
	if flat:
		size.y = 0.02
	var yaw := deg_to_rad(float(o.get("rot", 0)))
	var off := Vector3((mx[0] + mn[0]) / 2.0 * sc * float(o.get("sx", 1.0)), 0, (mx[2] + mn[2]) / 2.0 * sc * float(o.get("sz", 1.0))).rotated(Vector3.UP, yaw)
	var col := String(a.get("color", "")) if a.get("color") is String else ""
	if col == "":
		col = _asset_colour(String(o.get("asset", "")))
	var solid: bool = not flat and size.y > 0.25 and String(o.get("solid", "auto")) != "false"
	var base := _lv(o) + float(o.get("y", 0.0))
	_box(Vector3(float(o["x"]), base + size.y / 2.0, float(o["z"])) + off, size, col, yaw, solid, _lv(o))
	if o.get("search", false) or (o.get("items", []) as Array).size() > 0:
		containers.append({"pos": Vector3(float(o["x"]), base, float(o["z"])), "items": o.get("items", []), "name": String(a.get("name", o.get("asset", "furniture"))), "searched": false})

func _asset_colour(k: String) -> String:
	for pair in [["tree", "#2c3a22"], ["bed", "#6b6258"], ["couch", "#5b4636"], ["table", "#6a5038"], ["shelf", "#5d4a34"], ["cabinet", "#59595e"],
			["locker", "#4f5a60"], ["crate", "#7a6040"], ["pew", "#5a3e28"], ["rug", "#5a2e2a"], ["lamp", "#c8b080"], ["rock", "#5e5e58"], ["boulder", "#5e5e58"]]:
		if k.contains(pair[0]):
			return pair[1]
	return "#6a6258"

func _block(o: Dictionary) -> void:
	var size := Vector3(float(o.get("w", 1)), float(o.get("h", 1)), float(o.get("d", 1)))
	_box(Vector3(float(o["x"]), _lv(o) + size.y / 2.0, float(o["z"])), size, String(o.get("color", "#6e6e6e")), 0.0, true, _lv(o))
	if o.get("search", false):
		containers.append({"pos": Vector3(float(o["x"]), _lv(o), float(o["z"])), "items": o.get("items", []), "name": String(o.get("name", "crate")), "searched": false})

func _pillar(o: Dictionary) -> void:
	var r := float(o.get("r", 0.2)); var h := float(o.get("h", 3.0))
	var body := StaticBody3D.new()
	body.position = Vector3(float(o["x"]), _lv(o) + h / 2.0, float(o["z"]))
	add_child(body)
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = r
	cm.bottom_radius = r
	cm.height = h
	mi.mesh = cm
	mi.material_override = _mat(String(o.get("color", "#6a5a48")))
	body.add_child(mi)
	var cs := CollisionShape3D.new()
	var sh := CylinderShape3D.new()
	sh.radius = r
	sh.height = h
	cs.shape = sh
	body.add_child(cs)
	_solid_rects.append([body.position, Vector3(r * 2, h, r * 2), 0.0, _lv(o)])

func _light(o: Dictionary) -> void:
	var l := OmniLight3D.new()
	l.position = Vector3(float(o["x"]), _lv(o) + float(o.get("y", 2.6)), float(o["z"]))
	l.light_color = Color.html(String(o.get("color", "#ffc890")))
	l.light_energy = float(o.get("intensity", 1.0)) * 1.6
	l.omni_range = float(o.get("dist", 10.0))
	l.omni_attenuation = 1.2
	l.shadow_enabled = false
	add_child(l)

func _roof(o: Dictionary) -> void:
	var w := float(o["w"]); var dd := float(o["d"])
	var y := _lv(o) + float(o.get("y", 3.0))
	var mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(w, dd)
	pm.flip_faces = true      # seen only from below, like the browser roof
	mi.mesh = pm
	mi.position = Vector3(float(o["x"]) + w / 2.0, y, float(o["z"]) + dd / 2.0)
	mi.material_override = _mat(String(o.get("color", "#3a3630")))
	add_child(mi)

func _path(o: Dictionary) -> void:
	var pts: Array = o.get("points", [])
	for i in range(pts.size() - 1):
		var a := Vector2(pts[i][0], pts[i][1]); var b := Vector2(pts[i + 1][0], pts[i + 1][1])
		var m := (a + b) / 2.0
		_box(Vector3(m.x, 0.003, m.y), Vector3(a.distance_to(b) + float(o.get("width", 2)) * 0.5, 0.006, float(o.get("width", 2))), String(o.get("color", "#66625a")), -atan2(b.y - a.y, b.x - a.x), false)

func _stairs(o: Dictionary) -> void:
	var L := _lv(o); var R := float(o.get("rise", 3.2))
	var x0 := float(o["x"]); var z0 := float(o["z"]); var w := float(o.get("w", 1.4)); var d := float(o.get("d", 4.8))
	var dir := String(o.get("dir", "+z"))
	var along_z := dir.ends_with("z")
	var length := d if along_z else w
	var n := maxi(4, roundi(R / 0.2))
	var col := String(o.get("color", "#5a4a38"))
	for k in n:
		var h := (k + 1) * R / n
		var a := k * length / n; var b := (k + 1) * length / n
		var c: Vector3; var size: Vector3
		if along_z:
			c = Vector3(x0 + w / 2.0, L + h / 2.0, (z0 + (a + b) / 2.0) if dir == "+z" else (z0 + d - (a + b) / 2.0))
			size = Vector3(w, h, b - a)
		else:
			c = Vector3((x0 + (a + b) / 2.0) if dir == "+x" else (x0 + w - (a + b) / 2.0), L + h / 2.0, z0 + d / 2.0)
			size = Vector3(b - a, h, d)
		_box(c, size, col, 0.0, true, L, false)
	# the walking surface: a ramp the bodies slide up (the steps are for the eye)
	var ramp := StaticBody3D.new()
	var rs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	var slope := Vector3.ZERO
	var lo := Vector3.ZERO; var hi := Vector3.ZERO
	match dir:
		"+z": lo = Vector3(x0 + w / 2.0, L, z0); hi = Vector3(x0 + w / 2.0, L + R, z0 + d)
		"-z": lo = Vector3(x0 + w / 2.0, L, z0 + d); hi = Vector3(x0 + w / 2.0, L + R, z0)
		"+x": lo = Vector3(x0, L, z0 + d / 2.0); hi = Vector3(x0 + w, L + R, z0 + d / 2.0)
		_: lo = Vector3(x0 + w, L, z0 + d / 2.0); hi = Vector3(x0, L + R, z0 + d / 2.0)
	slope = hi - lo
	var flat_len := Vector2(slope.x, slope.z).length()
	bs.size = Vector3(w if along_z else d, 0.1, slope.length())
	rs.shape = bs
	ramp.add_child(rs)
	add_child(ramp)
	ramp.look_at_from_position((lo + hi) / 2.0 + Vector3(0, -0.04, 0), hi + Vector3(0, -0.04, 0), Vector3.UP)
	ramp.collision_layer = 1
	stairs.append({"lo": float(L), "hi": float(L + R), "a": lo, "b": hi, "rect": Rect2(x0, z0, w, d), "len": flat_len})
	_grow(Vector3(x0, 0, z0))
	_grow(Vector3(x0 + w, 0, z0 + d))

func _pickup(p: Vector3, item: String, qty: int) -> void:
	if item == "":
		return
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.25, 0.08, 0.15)
	mi.mesh = bm
	mi.material_override = _mat("#d8b040" if PGData.WEAPONS.has(item) else "#80a0c0", 0.4)
	mi.position = p + Vector3(0, 0.05, 0)
	add_child(mi)
	pickups.append({"node": mi, "item": item, "qty": qty})

func _marker(p: Vector3, c: Color, r: float) -> void:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = r
	cm.bottom_radius = r
	cm.height = 0.02
	mi.mesh = cm
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mi.material_override = m
	mi.position = p + Vector3(0, 0.02, 0)
	add_child(mi)

func _environment(env: Dictionary) -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color.html(String(env.get("sky", "#07080a")))
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	var hemi := float(env.get("hemi", 0.55))
	e.ambient_light_color = Color(0.55, 0.58, 0.65)
	e.ambient_light_energy = clamp(hemi * 0.7, 0.12, 1.0)
	var fog := float(env.get("fog", 0.045))
	if fog > 0.0:
		e.fog_enabled = true
		e.fog_density = fog * 0.6
		e.fog_light_color = Color.html(String(env.get("fogColor", ""))) if String(env.get("fogColor", "")) != "" else e.background_color
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	we.environment = e
	add_child(we)
	var moon := DirectionalLight3D.new()
	moon.rotation_degrees = Vector3(-55, 30, 0)
	moon.light_energy = float(env.get("moon", 0.5)) * 0.35
	moon.light_color = Color(0.7, 0.78, 0.95)
	add_child(moon)

# ---------------------------------------------------------------- doors and windows over time
func _physics_process(delta: float) -> void:
	for d in doors:
		if d["broken"]:
			continue
		if abs(float(d["open"]) - float(d["target"])) > 0.001:
			d["open"] = move_toward(float(d["open"]), float(d["target"]), delta * 2.2)
			_set_door(d)

func break_window(w: Dictionary) -> void:
	if w["broken"]:
		return
	w["broken"] = true
	(w["glass"] as Node3D).queue_free()

func window_hit(body: Object) -> Dictionary:
	for w in windows:
		if not w["broken"] and w["glass"] == body:
			return w
	return {}

func door_of(body: Object) -> Dictionary:
	for d in doors:
		if not d["broken"] and d["leaf"] == body:
			return d
	return {}

# ---------------------------------------------------------------- levels and paths
func level_of(y: float) -> float:
	var best := 0.0
	var bd := 1e9
	for l in levels:
		if y >= l - 0.6 and y - l < bd:
			bd = y - l
			best = l
	return best

func _build_grids() -> void:
	var r := bounds.grow(1.0)
	for l in levels:
		var g := AStarGrid2D.new()
		g.region = Rect2i(floori(r.position.x / CELL), floori(r.position.y / CELL), ceili(r.size.x / CELL) + 1, ceili(r.size.y / CELL) + 1)
		g.cell_size = Vector2(CELL, CELL)
		g.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
		g.update()
		grids[l] = g
	for sr in _solid_rects:
		var pos: Vector3 = sr[0]; var size: Vector3 = sr[1]; var yaw: float = sr[2]; var l: float = sr[3]
		if not grids.has(l):
			continue
		if pos.y - size.y / 2.0 > l + 1.6 or pos.y + size.y / 2.0 < l + 0.15:
			continue     # overhead (a lintel) or flat
		var g: AStarGrid2D = grids[l]
		var hx := size.x / 2.0 + 0.3; var hz := size.z / 2.0 + 0.3
		var c := cos(yaw); var s := sin(yaw)
		var ext := Vector2(abs(c) * hx + abs(s) * hz, abs(s) * hx + abs(c) * hz)
		var x0 := floori((pos.x - ext.x) / CELL); var x1 := floori((pos.x + ext.x) / CELL)
		var z0 := floori((pos.z - ext.y) / CELL); var z1 := floori((pos.z + ext.y) / CELL)
		for x in range(x0, x1 + 1):
			for z in range(z0, z1 + 1):
				var p := Vector2((x + 0.5) * CELL - pos.x, (z + 0.5) * CELL - pos.z)
				var lx := p.x * c - p.y * s      # into the box's frame (Godot's yaw turns +x toward -z)
				var lz := p.x * s + p.y * c
				if abs(lx) <= hx and abs(lz) <= hz and g.is_in_boundsv(Vector2i(x, z)):
					g.set_point_solid(Vector2i(x, z), true)

## The next point to head for, toward `to` on level `l` (straight there if the grid has no route).
func route(from: Vector3, to: Vector3, l: float) -> Vector3:
	var g: AStarGrid2D = grids.get(l, grids.get(0.0))
	if g == null:
		return to
	var a := Vector2i(floori(from.x / CELL), floori(from.z / CELL))
	var b := Vector2i(floori(to.x / CELL), floori(to.z / CELL))
	if not g.is_in_boundsv(a) or not g.is_in_boundsv(b):
		return to
	var was_a := g.is_point_solid(a); var was_b := g.is_point_solid(b)
	g.set_point_solid(a, false)
	g.set_point_solid(b, false)
	var pts := g.get_id_path(a, b, true)
	g.set_point_solid(a, was_a)
	g.set_point_solid(b, was_b)
	if pts.size() < 2:
		return to
	# the farthest point along the path still in a straight line from here (a few cells ahead)
	var idx := mini(pts.size() - 1, 4)
	var c: Vector2i = pts[idx]
	return Vector3((c.x + 0.5) * CELL, to.y, (c.y + 0.5) * CELL)

## Stairs that lead from level `from_l` toward level `to_l`: [enter point, exit point], or [] if none.
func stairs_between(from_l: float, to_l: float, near: Vector3) -> Array:
	var best := []
	var bd := 1e9
	for s in stairs:
		var up: bool = to_l > from_l
		if up and abs(float(s["lo"]) - from_l) < 0.05:
			var d := near.distance_to(s["a"])
			if d < bd:
				bd = d
				best = [s["a"], s["b"]]
		elif not up and abs(float(s["hi"]) - from_l) < 0.05:
			var d2 := near.distance_to(s["b"])
			if d2 < bd:
				bd = d2
				best = [s["b"], s["a"]]
	return best
