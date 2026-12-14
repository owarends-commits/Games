class_name BackpackMesh
extends RefCounted
## Builds the 3D backpack from the browser prototype's layout (tools/inventory_prototype), in metres.
## Front of the bag faces +Z. Parts that move are returned by name in `parts`:
##   lid_hinge   Node3D at the top edge of the flap; rotate X to open (Supplies)
##   zip_pull    Node3D that slides along X (Crafting Kit); zip_mouth is the dark opening it leaves
##   front_hinge Node3D along the front pocket's bottom edge; its rows rotate X to roll the flap down (Keepsakes)
##   handles     {"lid": Area3D, "zip": Area3D, "front": Area3D} for picking
##   date_label  Label3D on the left plate; ecg_mat ShaderMaterial on the right plate
## The fabric is a texture made here (nylon weave, scuffs, grime), so nothing is loaded from disk.
## Sizes: the bag is 0.32 x 0.44 m, as the prototype's 320 x 440 px body.

const PX := 0.001          # one prototype pixel
## Thicknesses, in metres, as a real pack's materials would be:
const BODY_DEPTH := 0.17          # the main compartment, front to back, at its seams
const BODY_PUFF := 0.026          # how much fuller the body is in the middle than at its piping
const BODY_SAG := 0.045           # and how much more toward the bottom, where the load settles
const BASE_SPREAD := 0.03         # how much wider each side is at the base than at the top
const BASE_ROUND := 2.4           # cross-section squareness at the base (2 = an oval, higher = boxier)
const TOP_ROUND := 5.0            # and at the top
const LUMP := 0.014               # how lumpy the lower body is (metres)
const DIRT_LINE := 0.55           # how far down the body (0 top, 1 base) the heavy dirt starts
const DIRT_AMOUNT := 0.6          # overall dirt
const BODY_H := 0.48              # the body, top to base; its base hangs a little below the front pocket
const LID_T := 0.016              # the top flap: two layers of cordura with foam between
const LID_PUFF := 0.006
const ZIP_STRIP_T := 0.012        # the padded band the zipper is sewn into
const ZIP_TAPE_T := 0.0025        # zipper tape
const ZIP_TEETH := 48             # teeth per row
const FRONT_POCKET_DEPTH := 0.04  # the stuffed front pocket
const FRONT_FLAP_T := 0.006       # its front panel: cordura and lining, no foam
const LEATHER_T := 0.004          # leather strap and snap tab
const UNBUCKLE := 0.35            # share of the lid's travel spent undoing the buckle
const SIDE_STANDOFF := 0.001     # the side straps' backing sits on the side panel
const SIDE_TURN := 90.0           # long arms lie flat along the side panel
const SIDE_LOOP := 0.066          # how far a side strap's loop stands out from the panel: room for the thickest long arm
const LID_SEGS := 3                # rows the lid folds along as it lifts
const FRONT_SEGS := 3              # rows the front flap rolls down along
const LID_FOLD := [100.0, 18.0, 10.0]     # degrees each lid joint ends at, fully open (sums to the old 128)
const LID_LAG := [0.0, 0.12, 0.25]        # how much later each joint starts, as a share of the lift
const LID_CURL := [0.0, 24.0, 28.0]       # how far a joint trails (bends back) mid-swing, degrees
const FRONT_FOLD := [80.0, 18.0, 12.0]
const FRONT_LAG := [0.0, 0.12, 0.25]
const FRONT_CURL := [0.0, 20.0, 26.0]

static var _fabric: ImageTexture
static var _teeth: ImageTexture
static var _fabric_n: ImageTexture

## ------------------------------------------------------------------ textures
## Cotton duck canvas: a plain weave of 8-texel threads, over-under, each thread a slightly
## different thickness and shade (slubs), with broad grime and a few scuffs. Its normal map comes from the same image.
static func fabric_texture() -> ImageTexture:
	if _fabric: return _fabric
	var S := 256
	var C := 8                                   # texels per thread: a coarse duck canvas, the weave visible from arm's length
	var N := S / C
	var img := Image.create(S, S, false, Image.FORMAT_RGB8)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7331
	var warp := []                               # per-thread shade and thickness
	var weft := []
	for k in N:
		# shade and thickness; now and then a slub, a thicker, paler thread, as real canvas has
		var slub_w := rng.randf() < 0.15
		var slub_f := rng.randf() < 0.15
		warp.append(Vector2(rng.randf_range(-0.06, 0.06) + (0.08 if slub_w else 0.0), rng.randf_range(0.7, 0.88) + (0.1 if slub_w else 0.0)))
		weft.append(Vector2(rng.randf_range(-0.06, 0.06) + (0.08 if slub_f else 0.0), rng.randf_range(0.7, 0.88) + (0.1 if slub_f else 0.0)))
	var grime := FastNoiseLite.new()
	grime.seed = 11
	grime.frequency = 0.012
	grime.fractal_octaves = 4
	var fibre := FastNoiseLite.new()
	fibre.seed = 5
	fibre.frequency = 0.35
	for y in S:
		for x in S:
			var cx := x / C
			var cy := y / C
			var fx := (float(x % C) + 0.5) / C       # across the cell, 0..1
			var fy := (float(y % C) + 0.5) / C
			var v := 0.0
			if (cx + cy) % 2 == 0:                    # warp thread on top: runs up and down, rounded across x
				var t: Vector2 = warp[cx]
				var r := absf(fx - 0.5) * 2.0 / t.y
				v = 0.66 + t.x + (0.13 * sqrt(maxf(0.0, 1.0 - r * r)) if r < 1.0 else -0.17)
				v -= 0.08 * absf(fy - 0.5)            # dips where it goes under
			else:                                     # weft on top: runs across, rounded across y
				var t: Vector2 = weft[cy]
				var r := absf(fy - 0.5) * 2.0 / t.y
				v = 0.62 + t.x + (0.13 * sqrt(maxf(0.0, 1.0 - r * r)) if r < 1.0 else -0.17)
				v -= 0.08 * absf(fx - 0.5)
			v += fibre.get_noise_2d(x, y) * 0.05      # fibres along the threads
			v += grime.get_noise_2d(x, y) * 0.08      # a little uneven fading
			img.set_pixel(x, y, Color(v * 1.02, v, v * 0.95))
	for i in 8:                                  # scuffs: short pale rubs
		var p := Vector2(rng.randf() * S, rng.randf() * S)
		for k in 40:
			p += Vector2(rng.randf_range(-1.0, 1.8), rng.randf_range(-0.6, 0.6))
			var c := Vector2i(posmod(int(p.x), S), posmod(int(p.y), S))
			img.set_pixelv(c, img.get_pixelv(c).lightened(0.12))
	var nimg := img.duplicate()
	nimg.convert(Image.FORMAT_RGBA8)
	nimg.bump_map_to_normal_map(6.0)
	nimg.generate_mipmaps()
	_fabric_n = ImageTexture.create_from_image(nimg)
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

static var _canvas_shader: Shader
static func cloth(color: Color, uv_scale := 3.0) -> Material:
	if not _canvas_shader: _canvas_shader = load("res://shaders/backpack_canvas.gdshader")
	if not _canvas_shader:
		# never a white bag: without the canvas shader, fall back to a plain textured canvas
		push_warning("backpack_canvas.gdshader missing: using a plain canvas material")
		var f := StandardMaterial3D.new()
		f.albedo_color = color
		f.albedo_texture = fabric_texture()
		f.uv1_scale = Vector3(uv_scale, uv_scale, 1)
		f.vertex_color_use_as_albedo = true
		f.normal_enabled = true
		f.normal_texture = _fabric_n
		f.roughness = 0.95
		f.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
		return f
	var m := ShaderMaterial.new()
	m.shader = _canvas_shader
	m.set_shader_parameter("albedo", color)
	m.set_shader_parameter("tex", fabric_texture())
	m.set_shader_parameter("ntex", _fabric_n)
	m.set_shader_parameter("uv_scale", uv_scale)
	return m

## ------------------------------------------------------------------ wear
## Dirt at a point in the bag's own space (y = 0 at the top of the body, -0.44 at its base).
## Returns the vertex colour the canvas shader reads: rgb tint, a = 1 clean .. 0 caked.
## Patchy stains thicken toward the bottom; a few faint smudges reach higher up.
static var _dirt_a: FastNoiseLite
static var _dirt_b: FastNoiseLite
static func dirt_at(p: Vector3, edge := 0.0) -> Color:
	if not _dirt_a:
		_dirt_a = FastNoiseLite.new(); _dirt_a.seed = 404; _dirt_a.frequency = 9.0; _dirt_a.fractal_octaves = 3
		_dirt_b = FastNoiseLite.new(); _dirt_b.seed = 77; _dirt_b.frequency = 26.0; _dirt_b.fractal_octaves = 2
	var t := clampf(-p.y / 0.44, 0.0, 1.15)
	var low := smoothstep(DIRT_LINE, 1.0, t)
	var n1 := _dirt_a.get_noise_3dv(p) * 0.5 + 0.5          # broad patches
	var n2 := _dirt_b.get_noise_3dv(p) * 0.5 + 0.5          # splashes and flecks
	var d := low * 0.55 + low * (n1 - 0.45) * 1.3 + low * maxf(n2 - 0.55, 0.0) * 1.4
	d += maxf(n1 - 0.72, 0.0) * 1.2 * (1.0 - low)           # odd smudges higher up
	d += edge * (0.18 + 0.3 * low)                          # grime where the bag is handled or touches ground
	d = clampf(d * DIRT_AMOUNT, 0.0, 1.0)
	var caked := clampf((d - 0.55) * 2.4, 0.0, 1.0)
	var c := Color(1, 1, 1).lerp(Color(0.74, 0.66, 0.5), smoothstep(0.0, 0.6, d))
	c = c.lerp(Color(0.5, 0.41, 0.29), caked)
	# faded, rubbed patches on the upper body
	var fade := maxf(_dirt_b.get_noise_3dv(p * 0.4 + Vector3(3, 1, 0)) - 0.35, 0.0) * (1.0 - low) * 0.5
	c = c.lerp(Color(1.12, 1.1, 1.02), fade)
	c.a = 1.0 - caked
	return c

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

## ------------------------------------------------------------------ shapes for a padded bag
## The outline of a rounded rectangle, centred (radii: tl, tr, br, bl), counter-clockwise from the right.
static func outline(w: float, h: float, radii: Array, seg := 6) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var hy := h * 0.5
	var corners := [
		[Vector2(w * 0.5 - radii[1], hy - radii[1]), radii[1], 0.0],
		[Vector2(-w * 0.5 + radii[0], hy - radii[0]), radii[0], PI * 0.5],
		[Vector2(-w * 0.5 + radii[3], -hy + radii[3]), radii[3], PI],
		[Vector2(w * 0.5 - radii[2], -hy + radii[2]), radii[2], PI * 1.5],
	]
	for c in corners:
		var r: float = c[1]
		for i in seg + 1:
			var a: float = c[2] + PI * 0.5 * i / seg
			pts.append(c[0] + Vector2(cos(a), sin(a)) * maxf(r, 0.0001))
	return pts

## A padded panel: a slab `edge` thick with a stuffed front that rises `puff` higher toward the middle
## (over `bevel` metres in from the edge), so a pocket reads as filled, not flat. Centred, front at +Z.
static func pillow(w: float, h: float, rr: Variant, edge: float, puff: float, bevel := 0.03, nx := 22, ny := 16, sag := 0.0, at := Vector3.INF) -> ArrayMesh:
	var radii: Array = rr if rr is Array else [rr, rr, rr, rr]
	var mesh := slab(w, h, edge, radii)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var grid := []
	var hw := w * 0.5 - 0.0004
	var hh := h * 0.5 - 0.0004
	for j in ny + 1:
		var row := []
		for i in nx + 1:
			var p := Vector2(lerpf(-hw, hw, float(i) / nx), lerpf(hh, -hh, float(j) / ny))
			var r: float = radii[(0 if p.x < 0 else 1) if p.y >= 0 else (3 if p.x < 0 else 2)]
			# pull the grid into the rounded corners
			var c := Vector2(signf(p.x) * (hw - r), signf(p.y) * (hh - r))
			if absf(p.x) > hw - r and absf(p.y) > hh - r:
				var q := p - c
				if q.length() > r: p = c + q.normalized() * r
			# distance in from the edge of the rounded rectangle
			var dq := Vector2(absf(p.x) - (hw - r), absf(p.y) - (hh - r))
			var sd := Vector2(maxf(dq.x, 0), maxf(dq.y, 0)).length() + minf(maxf(dq.x, dq.y), 0.0) - r
			var t := clampf(-sd / bevel, 0.0, 1.0)
			var low := clampf(-p.y / hh, 0.0, 1.0)             # 0 at the middle, 1 at the bottom
			var z := edge * 0.5 + (puff + sag * low * low) * (1.0 - (1.0 - t) * (1.0 - t))
			row.append(Vector3(p.x, p.y, z))
		grid.append(row)
	for j in ny:
		for i in nx:
			var a: Vector3 = grid[j][i]
			var b: Vector3 = grid[j][i + 1]
			var c2: Vector3 = grid[j + 1][i + 1]
			var d: Vector3 = grid[j + 1][i]
			for v in [a, b, c2, a, c2, d]:
				if at != Vector3.INF: st.set_color(dirt_at(v + at, clampf((absf(v.x) - w * 0.5 + 0.03) / 0.03, 0.0, 1.0)))
				st.set_uv(Vector2(v.x / 0.32 + 0.5, -v.y / 0.32))
				st.add_vertex(v)
	st.generate_normals()
	var out := st.commit()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(0))
	return out

## The main compartment: a loft of rounded cross-sections from the top (y = 0) to the base (y = -H).
## Boxy at the top and close to an oval at the base, wider and deeper toward the bottom, with seeded lumps
## low down. The back stays flat (it carries the back panel); the front follows `front_z(y)`.
## Vertex colours carry the dirt (see dirt_at). t0..t1 picks a band of it, `grow` puffs it outward (for the base trim).
static func sack(front_z: Callable, t0 := 0.0, t1 := 1.0, grow := 0.0, rings := 40, around := 44, grime := 1.0) -> ArrayMesh:
	var H := BODY_H
	var back := BODY_DEPTH * 0.5
	var lumps := FastNoiseLite.new()
	lumps.seed = 2024
	lumps.frequency = 5.0
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var grid := []
	for j in rings + 1:
		var t := lerpf(t0, t1, float(j) / rings)
		var y := -t * H
		var low := smoothstep(0.4, 1.0, t)
		var hw := 0.16 + BASE_SPREAD * smoothstep(0.35, 0.95, t)
		var bf: float = front_z.call(y)
		var n := lerpf(TOP_ROUND, BASE_ROUND, smoothstep(0.3, 1.0, t))
		# round the base under: the last few cm curl in to the bottom
		var curl := 1.0
		if t > 0.9: curl = sqrt(maxf(1.0 - pow((t - 0.9) / 0.1, 2.0), 0.0)) * 0.55 + 0.45
		var row := []
		for i in around:
			var a := TAU * i / around
			var ca := cos(a)
			var sa := sin(a)
			var ex := signf(ca) * pow(absf(ca), 2.0 / n)
			var ez := signf(sa) * pow(absf(sa), 2.0 / n)
			var x := ex * hw * curl
			var z := ez * (bf if sa > 0.0 else back) * (curl if sa > 0.0 else lerpf(1.0, curl, 0.6))
			if sa < 0.0: z = maxf(z, -back)
			var out := Vector3(x, 0, z).normalized()
			# lumps: strong low down and on the sides, held back where the pockets are sewn on the front
			var front_mid := maxf(sa, 0.0) * exp(-pow(x / 0.11, 2.0))
			var amp := LUMP * low * (1.0 - 0.85 * front_mid) * (0.3 if sa < -0.2 else 1.0)
			var p := Vector3(x, y, z)
			p += out * (lumps.get_noise_3dv(p) * amp + grow)
			row.append(p)
		grid.append(row)
	var bot_c := Vector3(0, -t1 * H - 0.004, 0.02)
	for j in rings:
		for i in around:
			var i1 := (i + 1) % around
			var a: Vector3 = grid[j][i]
			var b: Vector3 = grid[j][i1]
			var c2: Vector3 = grid[j + 1][i1]
			var d: Vector3 = grid[j + 1][i]
			for v in [a, c2, b, a, d, c2]:
				var side_edge := clampf((absf(v.x) - 0.13) / 0.05, 0.0, 1.0)
				var dc := dirt_at(v, side_edge)
				if grime < 1.0: dc = Color(1, 1, 1).lerp(dc, grime * (0.4 + 0.6 * smoothstep(t0 * BODY_H, t1 * BODY_H, -v.y)))
				st.set_color(dc)
				st.set_uv(Vector2(atan2(v.z, v.x) * 0.13 / 0.32, -v.y / 0.32))
				st.add_vertex(v)
	if t1 >= 0.999:
		for i in around:       # the base, closed with a fan
			var a: Vector3 = grid[rings][i]
			var b: Vector3 = grid[rings][(i + 1) % around]
			for v in [a, b, bot_c]:
				st.set_color(Color(1, 1, 1).lerp(dirt_at(v, 1.0), grime))
				st.set_uv(Vector2(v.x / 0.32 + 0.5, v.z / 0.32))
				st.add_vertex(v)
	st.generate_normals()
	return st.commit()

## Stitches running around the body at height t (0 top .. 1 base), sitting `grow` out from it.
static func _band_stitches(parent: Node3D, front_z: Callable, t: float, grow: float) -> void:
	var ring := sack(front_z, t, t + 0.0001, grow, 1, 88)
	var a := ring.surface_get_arrays(0)
	var verts: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var pts := []
	for i in range(0, verts.size(), 6): pts.append(verts[i])   # one point per column of the 1-ring loft
	var q := QuadMesh.new()
	q.size = Vector2(0.004, 0.0012)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = q
	var xfs := []
	for i in pts.size():
		var p: Vector3 = pts[i]
		var n: Vector3 = pts[(i + 1) % pts.size()]
		var along := (n - p).normalized()
		var out := along.cross(Vector3.UP).normalized()
		if out.dot(Vector3(p.x, 0, p.z)) < 0.0: out = -out
		xfs.append(Transform3D(Basis(Vector3.UP.cross(out), Vector3.UP, out), p + out * 0.0008))
	mm.instance_count = xfs.size()
	for i in xfs.size(): mm.set_instance_transform(i, xfs[i])
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = flat(Color("#d8c9a0"), 0.0, 0.9)
	mi.name = "BandStitches"
	parent.add_child(mi)

## A few signs of use: a darned square patch, a short tear showing the dark inside, frayed threads.
static func _wear(body: Node3D, leather: Material, pipe: Material, inside: Material) -> void:
	var patch_mat := cloth(Color("#6b6a48"), 3.0)                 # an odd scrap of paler canvas
	var side_x := 0.16 + BASE_SPREAD * smoothstep(0.35, 0.95, 0.7) + 0.004
	var pn := Node3D.new()
	pn.name = "DarnedPatch"
	pn.position = Vector3(-side_x, -0.3, 0.02)
	pn.rotation = Vector3(0, -PI * 0.5, deg_to_rad(7))
	body.add_child(pn)
	panel(pn, "Patch", 0.05, 0.042, 0.004, 0.002, 0.001, patch_mat, pipe, Vector3.ZERO, 0.006)
	var tn := Node3D.new()
	tn.name = "Tear"
	tn.position = Vector3(side_x + 0.001, -0.355, -0.02)
	tn.rotation = Vector3(0, PI * 0.5, deg_to_rad(-20))
	body.add_child(tn)
	_mi(tn, slab(0.03, 0.005, 0.001, [0.0025, 0.0025, 0.0025, 0.0025]), inside, Vector3.ZERO, "Slit")
	var thread := flat(Color("#7d8463"), 0.0, 1.0)
	for k in 4:                                                    # loose threads at its edges
		var b := _box(tn, Vector3(0.0006, 0.006, 0.0006), thread, Vector3(-0.012 + k * 0.008, 0.004 * (1 if k % 2 == 0 else -1), 0.0008), "Fray")
		b.rotation.z = 0.5 * (1 if k % 2 == 0 else -1)

## A round cord swept along a closed outline: the piping that binds a bag's edges.
static func piping(pts: PackedVector2Array, z: float, radius := 0.0028, sides := 6) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := pts.size()
	var rings := []
	for i in n:
		var p := pts[i]
		var t := (pts[(i + 1) % n] - pts[(i - 1 + n) % n]).normalized()
		var out := Vector2(t.y, -t.x)
		var ring := []
		for k in sides:
			var a := TAU * k / sides
			ring.append(Vector3(p.x + out.x * cos(a) * radius, p.y + out.y * cos(a) * radius, z + sin(a) * radius))
		rings.append(ring)
	for i in n:
		var r0: Array = rings[i]
		var r1: Array = rings[(i + 1) % n]
		for k in sides:
			var k1 := (k + 1) % sides
			for v in [r0[k], r1[k], r1[k1], r0[k], r1[k1], r0[k1]]:
				st.add_vertex(v)
	st.generate_normals()
	return st.commit()

## Stitches: short dashes along an outline, inset from it, as one MultiMesh.
static func stitches(parent: Node3D, pts: PackedVector2Array, z: float, inset := 0.007, every := 0.006) -> void:
	var path := Geometry2D.offset_polygon(pts, -inset)
	if path.is_empty(): return
	var line: PackedVector2Array = path[0]
	var xfs := []
	var n := line.size()
	for i in n:
		var a := line[i]
		var b := line[(i + 1) % n]
		var l := a.distance_to(b)
		var k := 0.0
		while k < l:
			var p := a.lerp(b, k / l)
			var ang := (b - a).angle()
			xfs.append(Transform3D(Basis(Vector3.BACK, ang), Vector3(p.x, p.y, z)))
			k += every
	var box := QuadMesh.new()                # two triangles a stitch: there are over a thousand of them
	box.size = Vector2(every * 0.55, 0.0011)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = box
	mm.instance_count = xfs.size()
	for i in xfs.size(): mm.set_instance_transform(i, xfs[i])
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = flat(Color("#c9bc94"), 0.0, 0.9)
	mi.name = "Stitches"
	parent.add_child(mi)

## A padded panel with its piping and a stitched line, added to `parent` at `pos`.
static func panel(parent: Node3D, name: String, w: float, h: float, rr: Variant, edge: float, puff: float, mat: Material, pipe_mat: Material, pos: Vector3, bevel := 0.03, sag := 0.0, dirt: Variant = false) -> MeshInstance3D:
	var radii: Array = rr if rr is Array else [rr, rr, rr, rr]
	var m := _mi(parent, pillow(w, h, radii, edge, puff, bevel, 22, 16, sag, dirt if dirt is Vector3 else (pos if dirt else Vector3.INF)), mat, pos, name)
	var pts := outline(w, h, radii)
	_mi(m, piping(pts, edge * 0.5), pipe_mat)
	stitches(m, pts, edge * 0.5 + puff * 0.45, minf(0.008, bevel * 0.3))
	return m

## ------------------------------------------------------------------ the buckle and the zipper
## A roller buckle: the frame stays on the bag; its prong (a Node3D hinged at the bottom bar) flips out to free the strap.
static func _buckle_frame(parent: Node3D, pos: Vector3) -> Node3D:
	var gold := flat(Color("#b8994a"), 0.85, 0.32)
	var w := 0.046
	var h := 0.032
	var t := 0.005
	_box(parent, Vector3(w, t, LEATHER_T * 1.6), gold, pos + Vector3(0, h * 0.5, 0))
	_box(parent, Vector3(w, t, LEATHER_T * 1.6), gold, pos + Vector3(0, -h * 0.5, 0))
	_box(parent, Vector3(t, h, LEATHER_T * 1.6), gold, pos + Vector3(-w * 0.5, 0, 0))
	_box(parent, Vector3(t, h, LEATHER_T * 1.6), gold, pos + Vector3(w * 0.5, 0, 0))
	var prong := Node3D.new()
	prong.name = "Prong"
	prong.position = pos + Vector3(0, -h * 0.5, 0.0035)
	parent.add_child(prong)
	_box(prong, Vector3(0.004, h * 1.05, 0.004), flat(Color("#e6cd82"), 0.9, 0.28), Vector3(0, h * 0.52, 0))
	return prong

## One link of the zipper: a scrap of tape and its metal tooth. Instanced along both rows.
static func _zip_link() -> ArrayMesh:
	var tape := BoxMesh.new()
	tape.size = Vector3(0.0046, 0.007, ZIP_TAPE_T)
	var tooth := BoxMesh.new()
	tooth.size = Vector3(0.0028, 0.0034, 0.0026)
	var st := SurfaceTool.new()
	var mesh := ArrayMesh.new()
	st.create_from(tape, 0)
	st.set_material(cloth(Color("#1d1f18"), 1.0))
	var tape_arrays := st.commit_to_arrays()
	for i in tape_arrays[Mesh.ARRAY_VERTEX].size(): tape_arrays[Mesh.ARRAY_VERTEX][i] += Vector3(0, 0.0042, 0)
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, tape_arrays)
	mesh.surface_set_material(0, cloth(Color("#1d1f18"), 1.0))
	st.create_from(tooth, 0)
	var tooth_arrays := st.commit_to_arrays()
	for i in tooth_arrays[Mesh.ARRAY_VERTEX].size(): tooth_arrays[Mesh.ARRAY_VERTEX][i] += Vector3(0, 0.0008, 0.0006)
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, tooth_arrays)
	mesh.surface_set_material(1, flat(Color("#b9b4a2"), 0.85, 0.3))
	return mesh

## ------------------------------------------------------------------ the bag
## Returns the root Node3D; moving parts and handles are in root.get_meta("parts"). Move them with pose().
static func build() -> Node3D:
	var root := Node3D.new()
	root.name = "Backpack"
	var parts := {}
	parts["handles"] = {}
	var olive := cloth(Color("#30492a"), 3.6)          # forest green duck canvas
	var olive_lt := cloth(Color("#385431"), 3.6)
	var pipe := cloth(Color("#262a1e"), 12.0)
	var dark := cloth(Color("#1b1e15"), 4.0)
	var leather := cloth(Color("#5a412a"), 3.0)
	var inside := flat(Color("#040503"), 0.0, 1.0)
	var P := func(x: float, y: float, z: float) -> Vector3: return Vector3((x - 160.0) * PX, -(y - 56.0) * PX, z)
	var body_front := BODY_DEPTH * 0.5 + BODY_PUFF   # the front of the body at its fullest

	# body: a stuffed pack, its back panel, straps and the carry handle
	# how much further forward the body's front sits at a height (root y), from its bottom-heavy sag
	var bulge := func(y: float) -> float:
		var low := clampf(-(y + 0.22) / 0.2196, 0.0, 1.0)
		return BODY_SAG * low * low
	var front_z := func(y: float) -> float:
		var t := clampf(-y / BODY_H, 0.0, 1.0)
		return BODY_DEPTH * 0.5 + BODY_PUFF * smoothstep(0.0, 0.08, t) + bulge.call(y)
	var body := _mi(root, sack(front_z), olive, Vector3.ZERO, "Body")
	# a leather band around the base, as on a canvas rucksack's bottom
	# tan leather, standing a little proud of the canvas, scuffed and only darker along its bottom edge
	var tan := cloth(Color("#7e5531"), 3.0)
	_mi(body, sack(front_z, 0.86, 1.0, 0.007, 8, 44, 0.35), tan, Vector3.ZERO, "BaseBand")
	# its stitched top edge: a row of pale stitches just under the seam with the canvas
	_band_stitches(body, front_z, 0.868, 0.0075)
	# wear and small damage: a darned patch on the left side, a short tear low on the right
	_wear(body, leather, pipe, inside)
	# piping where the top meets the lid, and down the back corners
	var top_ring := PackedVector2Array()
	for i in 24:
		var a := TAU * i / 24
		top_ring.append(Vector2(signf(cos(a)) * pow(absf(cos(a)), 2.0 / TOP_ROUND) * 0.16, signf(sin(a)) * pow(absf(sin(a)), 2.0 / TOP_ROUND) * (BODY_DEPTH * 0.5 + 0.002)))
	var tp := _mi(body, piping(top_ring, 0.0), pipe, Vector3(0, -0.002, 0), "TopPiping")
	tp.rotation.x = PI * 0.5
	_mi(root, slab(0.3, 0.42, 0.02, [0.04, 0.04, 0.03, 0.03]), dark, Vector3(0, -0.22, -BODY_DEPTH * 0.5 - 0.01), "BackPanel")
	var strap := cloth(Color("#22251b"), 3.0)
	for sx in [-1.0, 1.0]:
		var s := _box(root, Vector3(0.034, 0.36, 0.012), strap, Vector3(sx * 0.13, -0.23, -BODY_DEPTH * 0.5 - 0.026), "ShoulderStrap")
		s.rotation.z = sx * -0.06
	var th := TorusMesh.new()
	th.inner_radius = 0.03
	th.outer_radius = 0.041
	th.rings = 16
	th.ring_segments = 8
	var hmi := _mi(root, th, cloth(Color("#23261d"), 2.0), Vector3(0, 0.004, -0.01), "Handle")
	hmi.rotation.x = PI * 0.5

	# pocket 1 (Supplies): the dark opening, then the padded lid on its hinge
	_mi(root, slab(0.27, 0.15, 0.004, [0.04, 0.04, 0.012, 0.012], true), inside, P.call(160, 80, body_front + 0.001), "Cavity")
	_box(root, Vector3(0.3, 0.026, BODY_PUFF + 0.006), olive, P.call(160, 62, BODY_DEPTH * 0.5 + (BODY_PUFF + 0.006) * 0.5 - 0.002), "LidGusset")
	var lid_hinge := Node3D.new()
	lid_hinge.name = "LidHinge"
	lid_hinge.position = P.call(160, 66, body_front + 0.002)
	root.add_child(lid_hinge)
	var lid_front := LID_T * 0.5 + LID_PUFF
	# the lid is LID_SEGS rows of padded canvas sewn edge to edge; each seam is a joint, so it rolls back as it lifts
	var LW := 0.304
	var LH := 0.176
	var sh := LH / LID_SEGS
	var lid_joints := []
	var lid_segs := []
	var at: Node3D = lid_hinge
	for k in LID_SEGS:
		var j := Node3D.new()
		j.name = "LidJoint%d" % k
		if k > 0: j.position = Vector3(0, -sh, 0)
		at.add_child(j)
		var rt := 0.045 if k == 0 else 0.006
		var rb := 0.045 if k == LID_SEGS - 1 else 0.006
		var seg := panel(j, "LidSeg%d" % k, LW, sh, [rt, rt, rb, rb], LID_T, LID_PUFF, olive_lt, pipe, Vector3(0, -sh * 0.5, LID_T * 0.5 + 0.001), 0.02)
		_mi(seg, slab(LW - 0.014, sh - 0.008, 0.001, [maxf(rt - 0.006, 0.002), maxf(rt - 0.006, 0.002), maxf(rb - 0.006, 0.002), maxf(rb - 0.006, 0.002)]), dark, Vector3(0, 0, -LID_T * 0.5 - 0.0006), "Lining")
		var hd := _handle(seg, "lid", Vector3(LW, sh + 0.01, 0.04), Vector3(0, 0, 0.01))
		if k == 1: parts["handles"]["lid"] = hd
		lid_joints.append(j)
		lid_segs.append(seg)
		at = j
	parts["lid_joints"] = lid_joints
	var seg0: Node3D = lid_segs[0]
	var segN: Node3D = lid_segs[LID_SEGS - 1]
	# the strap: sewn down every row of the lid but the last, whose free end (the tongue) runs through the buckle
	var sz := lid_front + LEATHER_T * 0.5
	for k in range(1, LID_SEGS):
		var top := sh * 0.5 if k > 1 else 0.0
		_box(lid_segs[k], Vector3(0.03, top + sh * 0.5, LEATHER_T), leather, Vector3(0, (top - sh * 0.5) * 0.5, sz), "StrapSewn")
	# the tongue sits on the last row and slides; its far end hangs past the lid's edge into the buckle
	var strap_slide := Node3D.new()
	strap_slide.name = "StrapSlide"
	strap_slide.position = Vector3(0, -sh * 0.5, 0)
	segN.add_child(strap_slide)
	var tongue_len := 0.032
	_box(strap_slide, Vector3(0.03, tongue_len, LEATHER_T), leather, Vector3(0, -tongue_len * 0.5, sz + 0.0004), "Tongue")
	var tip := CylinderMesh.new()
	tip.top_radius = 0.015; tip.bottom_radius = 0.015; tip.height = LEATHER_T
	var tmi := _mi(strap_slide, tip, leather, Vector3(0, -tongue_len, sz + 0.0004))
	tmi.rotation.x = PI * 0.5
	for k in 3:   # holes for the prong
		var hole := CylinderMesh.new()
		hole.top_radius = 0.0022; hole.bottom_radius = 0.0022; hole.height = 0.001
		var hm := _mi(strap_slide, hole, inside, Vector3(0, -tongue_len + 0.012 + k * 0.014, sz + LEATHER_T * 0.5 + 0.0008))
		hm.rotation.x = PI * 0.5
	parts["strap_slide"] = strap_slide
	parts["lid_hinge"] = lid_hinge
	# the other half of the strap stays sewn to the bag: a billet running down from the buckle, with a keeper loop
	var bk: Vector3 = P.call(160, 263, body_front + LEATHER_T * 0.5)
	var billet := _box(root, Vector3(0.032, 0.085, LEATHER_T), leather, bk + Vector3(0, -0.03, 0), "BuckleBillet")
	stitches(billet, outline(0.032, 0.085, [0.002, 0.002, 0.002, 0.002], 1), LEATHER_T * 0.5 + 0.0004, 0.004, 0.004)
	for ry in [-0.064, -0.05]:
		for rx in [-0.009, 0.009]:
			var rv := SphereMesh.new()
			rv.radius = 0.0022; rv.height = 0.0044
			_mi(root, rv, flat(Color("#b8994a"), 0.85, 0.35), bk + Vector3(rx, ry, LEATHER_T * 0.5))
	_box(root, Vector3(0.04, 0.009, LEATHER_T * 3.0), leather, bk + Vector3(0, -0.032, LEATHER_T * 1.2), "Keeper")
	# the frame stands off the billet on its bar so it sits in front of the tongue, which runs through it
	var over := LID_T + LID_PUFF + LEATHER_T * 2.5
	_box(root, Vector3(0.006, 0.01, over), flat(Color("#8f7633"), 0.85, 0.35), bk + Vector3(0, 0.014, over * 0.5))
	parts["prong"] = _buckle_frame(root, bk + Vector3(0, 0, over + LEATHER_T))
	parts["handles"]["buckle"] = _handle(root, "lid", Vector3(0.06, 0.05, 0.04), bk + Vector3(0, 0, 0.01))

	# the row under the lid: date plate, heartbeat window
	var plate_mat := flat(Color("#4c483d"), 0.7, 0.45)
	var glass := flat(Color("#0b0c0a"), 0.0, 0.25)
	for side in [-1, 1]:
		var pc: Vector3 = P.call(160 + side * 92, 313, body_front + 0.002)
		_box(root, Vector3(0.092, 0.054, 0.016), plate_mat, pc - Vector3(0, 0, 0.005))   # runs back into the canvas
		_box(root, Vector3(0.082, 0.044, 0.002), glass, pc + Vector3(0, 0, 0.0035))
		if side == 1:
			var q := QuadMesh.new()
			q.size = Vector2(0.078, 0.04)
			var sm := ShaderMaterial.new()
			sm.shader = load("res://shaders/inventory_ecg.gdshader")
			_mi(root, q, sm, pc + Vector3(0, 0, 0.0048), "Heartbeat")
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

	# pocket 2 (Crafting Kit): a long zipper, tooth by tooth, on a padded strip
	var zc: Vector3 = P.call(160, 371, body_front + ZIP_STRIP_T * 0.5)
	var zb: float = bulge.call(zc.y)
	zc.z += zb
	# the strip is sewn to the body: its back reaches the body's edge line, under the body's padding
	panel(root, "ZipStrip", 0.292, 0.044, 0.012, ZIP_STRIP_T + BODY_PUFF + zb, 0.004, olive_lt, pipe, zc - Vector3(0, 0, (BODY_PUFF + zb) * 0.5), 0.012, 0.0, true)
	var zf := zc.z + ZIP_STRIP_T * 0.5 + 0.004 + ZIP_TAPE_T * 0.5
	var link := _zip_link()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = link
	mm.instance_count = ZIP_TEETH * 2
	var mmi := MultiMeshInstance3D.new()
	mmi.name = "ZipTeeth"
	mmi.multimesh = mm
	mmi.position = Vector3(zc.x, zc.y + 0.003, zf)
	root.add_child(mmi)
	parts["zip_mm"] = mm
	parts["zip_len"] = 0.262
	var mouth := _box(root, Vector3(1.0, 1.0, 0.002), inside, Vector3(zc.x, zc.y + 0.003, zf - 0.001), "ZipMouth")
	parts["zip_mouth"] = mouth
	parts["zip_mouth_y"] = zc.y + 0.003
	var pull := Node3D.new()
	pull.name = "ZipPull"
	pull.position = Vector3(zc.x - 0.131, zc.y + 0.003, zf + 0.003)
	root.add_child(pull)
	var steel := flat(Color("#cfc9b6"), 0.85, 0.3)
	_box(pull, Vector3(0.012, 0.016, 0.006), steel, Vector3.ZERO)
	var tab := _box(pull, Vector3(0.01, 0.026, 0.0025), steel, Vector3(0.0, -0.018, 0.004))
	tab.rotation.x = -0.25
	parts["zip_pull"] = pull
	parts["zip_x"] = [zc.x - 0.131, zc.x + 0.131]
	parts["handles"]["zip"] = _handle(root, "zip", Vector3(0.292, 0.044, 0.04), zc + Vector3(0, 0, 0.01))

	# pocket 3 (Keepsakes): a stuffed front pocket whose front panel swings open from a snap on the left
	var fc: Vector3 = P.call(160, 442, body_front)
	var fb: float = bulge.call(fc.y)
	fc.z += fb
	panel(root, "FrontPocket", 0.284, 0.09, 0.016, FRONT_POCKET_DEPTH + BODY_PUFF + fb, 0.006, olive, pipe, fc + Vector3(0, 0, (FRONT_POCKET_DEPTH - BODY_PUFF - fb) * 0.5), 0.02, 0.0, true)
	var ff := fc.z + FRONT_POCKET_DEPTH + 0.006
	_mi(root, slab(0.262, 0.072, 0.002, [0.01, 0.01, 0.012, 0.012]), inside, Vector3(fc.x, fc.y, ff + 0.0005), "FrontSlot")
	# the flap is hinged along its bottom edge and rolls down and out, row by row, from the snap at its top
	var fh := Node3D.new()
	fh.name = "FrontHinge"
	var FW := 0.284
	var FH := 0.09
	fh.position = Vector3(fc.x, fc.y - FH * 0.5, ff + 0.001)
	root.add_child(fh)
	var rh := FH / FRONT_SEGS
	var flap_front := FRONT_FLAP_T * 0.5 + 0.003
	var fjoints := []
	var fsegs := []
	var fat: Node3D = fh
	for k in FRONT_SEGS:       # k = 0 by the hinge (bottom) up to the snap (top)
		var j := Node3D.new()
		j.name = "FrontJoint%d" % k
		if k > 0: j.position = Vector3(0, rh, 0)
		fat.add_child(j)
		var rb := 0.016 if k == 0 else 0.004
		var rt := 0.016 if k == FRONT_SEGS - 1 else 0.004
		var seg := panel(j, "FrontSeg%d" % k, FW, rh, [rt, rt, rb, rb], FRONT_FLAP_T, 0.003, olive_lt, pipe, Vector3(0, rh * 0.5, FRONT_FLAP_T * 0.5), 0.01, 0.0, fh.position + Vector3(0, rh * (k + 0.5), 0))
		var hd := _handle(seg, "front", Vector3(FW, rh + 0.006, 0.04), Vector3(0, 0, 0.01))
		if k == 1: parts["handles"]["front"] = hd
		fjoints.append(j)
		fsegs.append(seg)
		fat = j
	parts["front_joints"] = fjoints
	var outer: Node3D = fsegs[FRONT_SEGS - 1]
	var stab := _mi(outer, slab(0.05, 0.04, LEATHER_T, [0.006, 0.006, 0.02, 0.02]), leather, Vector3(0, 0.002, flap_front + LEATHER_T * 0.5), "SnapTab")
	var snap := CylinderMesh.new()
	snap.top_radius = 0.0115; snap.bottom_radius = 0.014; snap.height = 0.005
	var sn := _mi(stab, snap, flat(Color("#c9a64e"), 0.85, 0.3), Vector3(0, -0.004, LEATHER_T * 0.5 + 0.0025))
	sn.rotation.x = PI * 0.5
	parts["front_hinge"] = fh
	# the side straps: a canvas boot at the bottom and two leather straps on each side, for one long item each.
	# The item (set by the inventory) stands in the mount, turned mostly to face out from the side.
	var mounts := []
	for k in 2:
		var sx := -1.0 if k == 0 else 1.0
		var mnt := Node3D.new()
		mnt.name = "SideMount%d" % k
		mnt.position = Vector3(sx * (0.16 + SIDE_STANDOFF), -0.2, 0.0)
		mnt.rotation.y = sx * deg_to_rad(SIDE_TURN)
		root.add_child(mnt)
		# mount frame: x runs front-to-back along the side panel, z points out from it
		# a canvas sleeve sewn to the panel near the bottom, open top and bottom, that the item passes through
		panel(mnt, "SideBoot", 0.1, 0.09, [0.008, 0.008, 0.012, 0.012], SIDE_LOOP + 0.006, 0.003, olive, pipe, Vector3(0, -0.19, (SIDE_LOOP + 0.006) * 0.5), 0.01)
		var gold := flat(Color("#b8994a"), 0.85, 0.32)
		for sy in [0.13, 0.0]:
			# a stitched anchor patch on the panel at each end, two legs out to the item and a band across its face
			for ex in [-0.05, 0.05]:
				_box(mnt, Vector3(0.022, 0.026, 0.003), leather, Vector3(ex, sy, 0.0015), "StrapAnchor")
				_box(mnt, Vector3(LEATHER_T, 0.016, SIDE_LOOP), leather, Vector3(ex, sy, SIDE_LOOP * 0.5), "StrapLeg")
			_box(mnt, Vector3(0.104, 0.016, LEATHER_T), leather, Vector3(0, sy, SIDE_LOOP + LEATHER_T * 0.5), "SideStrap")
			_box(mnt, Vector3(0.016, 0.02, 0.004), gold, Vector3(0.026, sy, SIDE_LOOP + LEATHER_T + 0.002), "SideBuckle")
		var ha := _handle(mnt, "side", Vector3(0.12, 0.62, SIDE_LOOP + 0.02), Vector3(0, -0.02, SIDE_LOOP * 0.5))
		ha.set_meta("side", k)
		ha.remove_meta("handle")
		mounts.append(mnt)
	parts["side_mounts"] = mounts
	root.set_meta("parts", parts)
	_lighten(root)
	pose(parts, 0.0, 0.0, 0.0)
	return root

## Rivets, snaps and pins are tiny: Godot's default sphere and cylinder are thousands of triangles each.
static func _lighten(n: Node) -> void:
	# stitches, zipper teeth, rivets and labels are too small to cast a shadow worth a second draw
	if n is MultiMeshInstance3D or n is Label3D: (n as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if n is MeshInstance3D:
		var m: Mesh = (n as MeshInstance3D).mesh
		if m is SphereMesh or m is CylinderMesh: (n as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if m is SphereMesh: (m as SphereMesh).radial_segments = 10; (m as SphereMesh).rings = 5
		elif m is CylinderMesh: (m as CylinderMesh).radial_segments = 14; (m as CylinderMesh).rings = 1
	for c in n.get_children(): _lighten(c)

## Moves everything that moves. lid, zip and front run from 0 (shut) to 1 (open).
##   lid:   0 - 0.35 undoes the buckle (the prong flips out, the strap slides up out of the frame), then the lid lifts.
##   zip:   the pull slides left to right; behind it each pair of teeth parts and the tape opens into the dark.
##   front: the front panel swings out on its right edge.
static func pose(parts: Dictionary, lid: float, zip: float, front: float) -> void:
	var u := clampf(lid / UNBUCKLE, 0.0, 1.0)            # the unbuckle
	var lift := clampf((lid - UNBUCKLE) / (1.0 - UNBUCKLE), 0.0, 1.0)
	# prong: out while the strap is drawn back, home again once it is free
	var prong_out := sin(clampf(u / 0.75, 0.0, 1.0) * PI)
	(parts["prong"] as Node3D).rotation.x = prong_out * deg_to_rad(65)
	# strap: first a small tug down off the prong, then up and out through the frame
	var tug := -0.004 * sin(clampf(u / 0.3, 0.0, 1.0) * PI)
	var slide := 0.046 * smoothstep(0.25, 1.0, u)
	var ss: Node3D = parts["strap_slide"]
	ss.position.y = -0.176 / LID_SEGS * 0.5 + tug + slide
	# the lid rolls back: the row by the hinge lifts first, the outer rows trail and curl, then settle
	var lj: Array = parts["lid_joints"]
	for k in lj.size():
		var p := clampf((lift - LID_LAG[k]) / (1.0 - LID_LAG[k]), 0.0, 1.0)
		var a: float = LID_FOLD[k] * ease(p, -1.6) - LID_CURL[k] * sin(PI * lift)
		(lj[k] as Node3D).rotation.x = -deg_to_rad(a)
	# zipper
	var mm: MultiMesh = parts["zip_mm"]
	var L: float = parts["zip_len"]
	var zx: Array = parts["zip_x"]
	var z := clampf(zip, 0.0, 1.0)
	var px := lerpf(-L * 0.5 - 0.004, L * 0.5 + 0.004, z)       # pull, in the strip's frame
	(parts["zip_pull"] as Node3D).position.x = lerpf(zx[0], zx[1], z)
	var widest := 0.0
	for i in ZIP_TEETH:
		var x := -L * 0.5 + L * (i + 0.5) / ZIP_TEETH
		var behind := clampf((px - x) / 0.03, 0.0, 1.0)       # how far behind the pull this tooth is
		var gap := 0.0105 * smoothstep(0.0, 1.0, behind) * minf(1.0, z * 6.0)
		widest = maxf(widest, gap)
		# the two rows sit half a tooth apart so they mesh when closed
		mm.set_instance_transform(i, Transform3D(Basis(), Vector3(x, 0.0018 + gap, 0)))
		mm.set_instance_transform(ZIP_TEETH + i, Transform3D(Basis(Vector3.BACK, PI), Vector3(x + L / ZIP_TEETH * 0.5, -0.0018 - gap, 0)))
	var mouth: MeshInstance3D = parts["zip_mouth"]
	var open_len := maxf(0.0001, px + L * 0.5 - 0.02)
	mouth.visible = z > 0.01
	mouth.scale = Vector3(open_len, maxf(0.0001, widest * 2.0 + 0.002), 1.0)
	mouth.position.x = zx[0] - 0.002 + open_len * 0.5 + 0.004
	var fj: Array = parts["front_joints"]
	var f := clampf(front, -0.05, 1.06)
	for k in fj.size():
		var p := clampf((f - FRONT_LAG[k]) / (1.0 - FRONT_LAG[k]), -0.05, 1.06)
		var a: float = FRONT_FOLD[k] * ease(maxf(p, 0.0), -1.4) - FRONT_CURL[k] * sin(PI * clampf(f, 0.0, 1.0))
		(fj[k] as Node3D).rotation.x = deg_to_rad(a)       # top comes forward and down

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
