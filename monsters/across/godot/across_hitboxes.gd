## Builds the ACROSS hitboxes at runtime from hitboxes.json.
## Each capsule rides its bone (BoneAttachment3D), so it follows every animation.
## Add this node as a child of the imported across.glb scene (next to its Skeleton3D).
## A hit reports the Area3D: read its "zone" and "damage" metadata.
@tool
extends Node3D

@export_file("*.json") var hitbox_file: String = "res://monsters/across/hitboxes.json"
@export_flags_3d_physics var collision_layer: int = 1 << 4
@export var show_debug: bool = false

var skeleton: Skeleton3D

func _ready() -> void:
	skeleton = _find_skeleton(get_parent())
	if skeleton == null:
		push_warning("across_hitboxes: no Skeleton3D found")
		return
	build()

func build() -> void:
	for c in get_children():
		c.queue_free()
	var data = JSON.parse_string(FileAccess.get_file_as_string(hitbox_file))
	if data == null:
		push_warning("across_hitboxes: could not read " + hitbox_file)
		return
	for hb in data["hitboxes"]:
		var idx := skeleton.find_bone(hb["bone"])
		if idx < 0:
			idx = skeleton.find_bone(String(hb["bone"]).replace(".", "_"))
		if idx < 0:
			push_warning("across_hitboxes: missing bone " + hb["bone"])
			continue
		var a := Vector3(hb["a"][0], hb["a"][1], hb["a"][2])
		var b := Vector3(hb["b"][0], hb["b"][1], hb["b"][2])
		# capsule centre and axis in the bone's own rest space
		var to_bone := skeleton.get_bone_global_rest(idx).affine_inverse()
		var la := to_bone * a
		var lb := to_bone * b
		var r: float = hb["radius"]
		var att := BoneAttachment3D.new()
		att.name = "hb_" + String(hb["name"]).replace(".", "_")
		att.bone_name = skeleton.get_bone_name(idx)
		skeleton.add_child(att)
		var area := Area3D.new()
		area.name = "area"
		area.collision_layer = collision_layer
		area.collision_mask = 0
		area.monitoring = false
		area.set_meta("zone", hb["zone"])
		area.set_meta("damage", hb["damage"])
		area.set_meta("part", hb["name"])
		att.add_child(area)
		var shape := CollisionShape3D.new()
		var cap := CapsuleShape3D.new()
		cap.radius = r
		cap.height = max(la.distance_to(lb) + 2.0 * r, 2.0 * r + 0.001)
		shape.shape = cap
		var axis := (lb - la).normalized()
		var basis := Basis()
		if axis.length() > 0.0:
			# capsules point along +Y; rotate +Y onto the axis
			var q := Quaternion(Vector3.UP, axis)
			basis = Basis(q)
		shape.transform = Transform3D(basis, (la + lb) * 0.5)
		area.add_child(shape)
		if show_debug:
			var mi := MeshInstance3D.new()
			var cm := CapsuleMesh.new()
			cm.radius = r
			cm.height = cap.height
			mi.mesh = cm
			var mat := StandardMaterial3D.new()
			mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			mat.albedo_color = {"head": Color(1, 0.2, 0.2, 0.35), "neck": Color(1, 0.6, 0.2, 0.35)}.get(hb["zone"], Color(0.2, 0.8, 1, 0.25))
			mi.material_override = mat
			mi.transform = shape.transform
			area.add_child(mi)

func _find_skeleton(n: Node) -> Skeleton3D:
	if n is Skeleton3D:
		return n
	for c in n.get_children():
		var s := _find_skeleton(c)
		if s:
			return s
	return null
