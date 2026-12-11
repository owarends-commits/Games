class_name BackpackMesh
extends RefCounted
## Builds the 3D backpack from the browser prototype's layout (tools/inventory_prototype), in metres.
## Front of the bag faces +Z. Parts that move are returned by name in `parts`:
##   lid_hinge   Node3D at the top edge of the flap; rotate X to open (Supplies)
##   zip_pull    Node3D that slides along X (Crafting Kit); zip_mouth is the dark opening it leaves
##   front_hinge Node3D at the front pocket's right edge; rotate Y to open (Keepsakes)
##   handles     {"lid": Area3D, "zip": Area3D, "front": Area3D} for picking
##   date_label  Label3D on the left plate; ecg_mat ShaderMaterial on the right plate
## The fabric is a texture made here (nylon weave, scuffs, grime), so nothing is loaded from disk.
## Sizes: the bag is 0.32 x 0.44 m, as the prototype's 320 x 440 px body.

const PX := 0.001          # one prototype pixel
const BODY_DEPTH := 0.12
const FLAP_T := 0.007      # flap thickness

static var _fabric: ImageTexture
static var _teeth: ImageTexture

## ------------------------------------------------------------------ textures
static func fabric_texture() -> ImageTexture:
	if _fabric: return _fabric
	var S := 256
	var img := Image.create(S, S, false, Image.FORMAT_RGB8)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7331
	var noise := FastNoiseLite.new()
	noise.seed = 11
	noise.frequency = 0.02
	noise.fractal_octaves = 3
	for y in S:
		for x in S:
			var v := 0.72
			if y % 2 == 0: v -= 0.07          # the weave: weft rows
			if x % 2 == 0: v += 0.03          # and warp columns
			v += rng.randf_range(-0.05, 0.05)
			var n := noise.get_noise_2d(x, y)  # grime and fading
			v += n * 0.1
			img.set_pixel(x, y, Color(v, v, v))
	# scuffs: short light scratches
	for i in 10:
		var p := Vector2(rng.randf() * S, rng.randf() * S)
		for k in 30:
			p += Vector2(rng.randf_range(-1.2, 1.6), rng.randf_range(-0.5, 0.5))
			var c := Vector2i(posmod(int(p.x), S), posmod(int(p.y), S))
			var o := img.get_pixelv(c)
			img.set_pixelv(c, o.lightened(0.18))
	img.generate_mipmaps()
	_fabric = ImageTexture.create_from_image(img)
	return _fabric

static func teeth_texture() -> ImageTexture:
	if _teeth: return _teeth
	var img := Image.create(64, 8, false, Image.FORMAT_RGB8)
	for x in 64:
		for y in 8:
			var on := x % 4 < 2 and y > 0 and y < 7
			img.set_pixel(x, y, Color("#a19d90") if on else Color("#24231e"))
	_teeth = ImageTexture.create_from_image(img)
	return _teeth

static func cloth(color: Color, uv_scale := 6.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.albedo_texture = fabric_texture()
	m.uv1_scale = Vector3(uv_scale, uv_scale, 1)
	m.roughness = 0.95
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	return m

static func flat(color: Color, metal := 0.0, rough := 0.8) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = metal
	m.roughness = rough
	return m

## ------------------------------------------------------------------ meshes
## A rounded rectangle with real thickness: front and back faces and a side wall.
## Centred on X; top edge at y = 0 going down to -h when `from_top`, else centred. radii: [tl, tr, br, bl].
static func slab(w: float, h: float, depth: float, radii: Array, from_top := false, seg := 6) -> ArrayMesh:
	var pts := PackedVector2Array()
	var cx := [w * 0.5 - radii[1], -w * 0.5 + radii[0], -w * 0.5 + radii[3], w * 0.5 - radii[2]]
	var hy := h * 0.5
	var corners := [  # centre of each corner arc, radius, start angle
		[Vector2(w * 0.5 - radii[1], hy - radii[1]), radii[1], 0.0],
		[Vector2(-w * 0.5 + radii[0], hy - radii[0]), radii[0], PI * 0.5],
		[Vector2(-w * 0.5 + radii[3], -hy + radii[3]), radii[3], PI],
		[Vector2(w * 0.5 - radii[2], -hy + radii[2]), radii[2], PI * 1.5],
	]
	for c in corners:
		var r: float = c[1]
		if r <= 0.0001:
			pts.append(c[0])
			continue
		for i in seg + 1:
			var a: float = c[2] + PI * 0.5 * i / seg
			pts.append(c[0] + Vector2(cos(a), sin(a)) * r)
	var oy := -hy if from_top else 0.0
	for i in pts.size(): pts[i].y += oy
	var tri := Geometry2D.triangulate_polygon(pts)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var z0 := -depth * 0.5
	var z1 := depth * 0.5
	var uv := func(p: Vector2) -> Vector2: return Vector2(p.x / 0.32 + 0.5, -p.y / 0.32)
	# front (+Z) and back (-Z)
	for i in range(0, tri.size(), 3):
		for k in [0, 1, 2]:
			var p := pts[tri[i + k]]
			st.set_normal(Vector3(0, 0, 1)); st.set_uv(uv.call(p)); st.add_vertex(Vector3(p.x, p.y, z1))
		for k in [2, 1, 0]:
			var p := pts[tri[i + k]]
			st.set_normal(Vector3(0, 0, -1)); st.set_uv(uv.call(p)); st.add_vertex(Vector3(p.x, p.y, z0))
	# side wall
	var n := pts.size()
	var run := 0.0
	for i in n:
		var a := pts[i]
		var b := pts[(i + 1) % n]
		var nrm := Vector3(b.y - a.y, -(b.x - a.x), 0).normalized()
		var l := a.distance_to(b)
		var u0 := run / 0.32
		var u1 := (run + l) / 0.32
		run += l
		var quad := [[a, z1, u0, 0.0], [b, z1, u1, 0.0], [b, z0, u1, depth / 0.32], [a, z0, u0, depth / 0.32]]
		for idx in [0, 1, 2, 0, 2, 3]:
			var q: Array = quad[idx]
			st.set_normal(nrm); st.set_uv(Vector2(q[2], q[3])); st.add_vertex(Vector3(q[0].x, q[0].y, q[1]))
	# the triangulation may wind either way: make the front face +Z
	var arr := st.commit_to_arrays()
	var mesh := ArrayMesh.new()
	if not Geometry2D.is_polygon_clockwise(pts):
		var idx := PackedInt32Array()
		var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		for i in range(0, verts.size(), 3): idx.append_array([i, i + 2, i + 1])
		arr[Mesh.ARRAY_INDEX] = idx
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return mesh

static func _mi(parent: Node3D, mesh: Mesh, mat: Material, pos := Vector3.ZERO, name := "") -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.material_override = mat
	m.position = pos
	if name != "": m.name = name
	parent.add_child(m)
	return m

static func _box(parent: Node3D, size: Vector3, mat: Material, pos: Vector3, name := "") -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = size
	return _mi(parent, b, mat, pos, name)

static func _handle(parent: Node3D, key: String, size: Vector3, pos: Vector3) -> Area3D:
	var a := Area3D.new()
	a.name = "Handle_" + key
	a.input_ray_pickable = true
	a.set_meta("handle", key)
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = size
	cs.shape = sh
	a.add_child(cs)
	a.position = pos
	parent.add_child(a)
	return a

static func _patch(parent: Node3D, text: String, pos: Vector3, size := 34) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font_size = size
	l.pixel_size = 0.00034
	l.modulate = Color("#e2d3a0")
	l.outline_size = 10
	l.outline_modulate = Color("#15140f")
	l.shaded = false
	l.position = pos
	l.double_sided = false
	parent.add_child(l)
	return l

static func _buckle(parent: Node3D, pos: Vector3) -> void:
	var gold := flat(Color("#b8994a"), 0.8, 0.35)
	var w := 0.05
	var h := 0.036
	var t := 0.006
	_box(parent, Vector3(w, t, 0.006), gold, pos + Vector3(0, h * 0.5, 0))
	_box(parent, Vector3(w, t, 0.006), gold, pos + Vector3(0, -h * 0.5, 0))
	_box(parent, Vector3(t, h, 0.006), gold, pos + Vector3(-w * 0.5, 0, 0))
	_box(parent, Vector3(t, h, 0.006), gold, pos + Vector3(w * 0.5, 0, 0))
	_box(parent, Vector3(0.006, h, 0.007), flat(Color("#e6cd82"), 0.9, 0.3), pos)

## ------------------------------------------------------------------ the bag
## Returns the root Node3D; moving parts and handles are in root.get_meta("parts").
static func build() -> Node3D:
	var root := Node3D.new()
	root.name = "Backpack"
	var parts := {}
	var olive := cloth(Color("#4c523f"))
	var olive_lt := cloth(Color("#5d644e"))
	var dark := cloth(Color("#1b1e15"), 4.0)
	var leather := cloth(Color("#5a412a"), 3.0)
	var inside := flat(Color("#050604"), 0.0, 1.0)
	# prototype px -> metres: x from the bag's centre, y down from the top of the body (body top = 0)
	var P := func(x: float, y: float, z: float) -> Vector3: return Vector3((x - 160.0) * PX, -(y - 56.0) * PX, z)
	var fz := BODY_DEPTH * 0.5   # front face of the body

	# body, back panel, straps and the carry handle
	_mi(root, slab(0.32, 0.44, BODY_DEPTH, [0.054, 0.054, 0.03, 0.03], true), olive, Vector3.ZERO, "Body")
	var strap := cloth(Color("#22251b"), 3.0)
	for sx in [-1.0, 1.0]:
		var s := _box(root, Vector3(0.032, 0.35, 0.012), strap, Vector3(sx * 0.15, -0.23, -fz - 0.012), "ShoulderStrap")
		s.rotation.z = sx * -0.07
	var th := TorusMesh.new()
	th.inner_radius = 0.032
	th.outer_radius = 0.042
	th.rings = 16
	th.ring_segments = 8
	var hmi := _mi(root, th, flat(Color("#23261d"), 0.0, 0.9), Vector3(0, 0.0, -0.01), "Handle")
	hmi.rotation.x = PI * 0.5

	# pocket 1: the cavity under the lid, and the lid on its hinge
	_mi(root, slab(0.284, 0.15, 0.01, [0.042, 0.042, 0.012, 0.012], true), inside, P.call(160, 78, fz + 0.001), "Cavity")
	var lid_hinge := Node3D.new()
	lid_hinge.name = "LidHinge"
	lid_hinge.position = P.call(160, 68, fz + 0.004)
	root.add_child(lid_hinge)
	var lid := _mi(lid_hinge, slab(0.304, 0.172, FLAP_T, [0.048, 0.048, 0.02, 0.02], true), olive_lt, Vector3(0, 0, FLAP_T * 0.5 + 0.002), "Lid")
	var lid_in := _mi(lid_hinge, slab(0.296, 0.164, 0.001, [0.044, 0.044, 0.016, 0.016], true), dark, Vector3(0, -0.004, 0.0015), "LidLining")
	_patch(lid, "1 · SUPPLIES", Vector3(-0.07, -0.035, FLAP_T * 0.5 + 0.001))
	var cap := _patch(lid, "", Vector3(0.1, -0.035, FLAP_T * 0.5 + 0.001), 30)
	parts["lid_cap"] = cap
	var lstrap := _box(lid, Vector3(0.032, 0.098, 0.006), leather, Vector3(0, -0.153, FLAP_T * 0.5 + 0.003), "Strap")
	_buckle(lid, Vector3(0, -0.2, FLAP_T * 0.5 + 0.007))
	parts["lid_hinge"] = lid_hinge
	parts["handles"] = {}
	parts["handles"]["lid"] = _handle(lid, "lid", Vector3(0.3, 0.2, 0.03), Vector3(0, -0.1, 0.01))

	# the row under the flap: date plate, buckle catch, heartbeat window
	var plate_mat := flat(Color("#4c483d"), 0.7, 0.45)
	var glass := flat(Color("#0b0c0a"), 0.0, 0.25)
	for side in [-1, 1]:
		var pc: Vector3 = P.call(160 + side * 92, 313, fz + 0.004)
		_box(root, Vector3(0.092, 0.054, 0.006), plate_mat, pc)
		var scr := _box(root, Vector3(0.082, 0.044, 0.002), glass, pc + Vector3(0, 0, 0.0035))
		if side == 1:
			var q := QuadMesh.new()
			q.size = Vector2(0.078, 0.04)
			var sm := ShaderMaterial.new()
			sm.shader = load("res://shaders/inventory_ecg.gdshader")
			var e := _mi(root, q, sm, pc + Vector3(0, 0, 0.0048), "Heartbeat")
			parts["ecg_mat"] = sm
			parts["ecg_label"] = _label(root, "", pc + Vector3(0.024, -0.016, 0.0052), 20, Color("#e0a63a"))
		else:
			var l := _label(root, "", pc + Vector3(-0.036, 0.0, 0.0052), 30, Color("#d9c98f"))
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
			l.line_spacing = -6
			parts["date_label"] = l
		for rx in [-1, 1]:
			for ry in [-1, 1]:
				var rv := SphereMesh.new()
				rv.radius = 0.002; rv.height = 0.004
				_mi(root, rv, flat(Color("#cfc8b0"), 0.8, 0.4), pc + Vector3(rx * 0.042, ry * 0.023, 0.003))
	_box(root, Vector3(0.028, 0.026, 0.008), flat(Color("#6b5a2c"), 0.7, 0.4), P.call(160, 289, fz + 0.004), "BuckleCatch")

	# pocket 2: the long zipper strip (Crafting Kit)
	var zc: Vector3 = P.call(160, 371, fz + 0.006)
	_mi(root, slab(0.292, 0.042, 0.012, [0.01, 0.01, 0.01, 0.01]), olive_lt, zc, "ZipStrip")
	var tm := flat(Color.WHITE, 0.3, 0.6)
	tm.albedo_texture = teeth_texture()
	tm.uv1_scale = Vector3(18, 1, 1)
	tm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	_box(root, Vector3(0.264, 0.01, 0.002), tm, zc + Vector3(0, 0.004, 0.007), "ZipTeeth")
	var mouth := _box(root, Vector3(0.264, 0.024, 0.003), inside, zc + Vector3(-0.132, 0.002, 0.0075), "ZipMouth")
	mouth.scale = Vector3(0.001, 1, 1)
	parts["zip_mouth"] = mouth
	var pull := Node3D.new()
	pull.name = "ZipPull"
	pull.position = zc + Vector3(-0.126, 0.004, 0.01)
	root.add_child(pull)
	var steel := flat(Color("#cfc9b6"), 0.85, 0.3)
	_box(pull, Vector3(0.026, 0.014, 0.008), steel, Vector3.ZERO)
	_box(pull, Vector3(0.012, 0.024, 0.004), steel, Vector3(0, -0.017, 0.004))
	parts["zip_pull"] = pull
	parts["zip_x"] = [zc.x - 0.126, zc.x + 0.124]
	_patch(root, "2 · KIT", zc + Vector3(0.11, -0.013, 0.0065), 26)
	parts["handles"]["zip"] = _handle(root, "zip", Vector3(0.292, 0.042, 0.03), zc + Vector3(0, 0, 0.01))

	# pocket 3: the front pocket, hinged on its right edge, snap tab on the left (Keepsakes)
	var fc: Vector3 = P.call(160, 441, fz + 0.002)
	_mi(root, slab(0.28, 0.086, 0.006, [0.012, 0.012, 0.016, 0.016]), inside, fc, "FrontSlot")
	var fh := Node3D.new()
	fh.name = "FrontHinge"
	fh.position = fc + Vector3(0.14, 0, 0.006)
	root.add_child(fh)
	var flap := _mi(fh, slab(0.286, 0.092, FLAP_T, [0.012, 0.012, 0.016, 0.016]), olive_lt, Vector3(-0.143, 0, FLAP_T * 0.5 + 0.001), "FrontFlap")
	_patch(flap, "3 · KEEPSAKES", Vector3(0.05, 0, FLAP_T * 0.5 + 0.001))
	var tab := _box(flap, Vector3(0.07, 0.05, 0.006), leather, Vector3(-0.118, 0, FLAP_T * 0.5 + 0.003), "SnapTab")
	var snap := CylinderMesh.new()
	snap.top_radius = 0.016; snap.bottom_radius = 0.016; snap.height = 0.006
	var sn := _mi(tab, snap, flat(Color("#c9a64e"), 0.85, 0.3), Vector3(-0.012, 0, 0.005))
	sn.rotation.x = PI * 0.5
	parts["front_hinge"] = fh
	parts["handles"]["front"] = _handle(flap, "front", Vector3(0.29, 0.096, 0.03), Vector3(0, 0, 0.01))
	parts["front_new"] = _label(flap, "NEW", Vector3(-0.14, 0.03, FLAP_T * 0.5 + 0.008), 26, Color("#ff6a55"))
	root.set_meta("parts", parts)
	return root

static func _label(parent: Node3D, text: String, pos: Vector3, size: int, col: Color) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font_size = size
	l.pixel_size = 0.00026
	l.modulate = col
	l.outline_size = 0
	l.position = pos
	l.shaded = false
	parent.add_child(l)
	return l
