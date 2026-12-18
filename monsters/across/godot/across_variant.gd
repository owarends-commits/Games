## Makes each ACROSS look different: pants (or none), shirt, extras, skin undertone, height, torso width
## and unexplained deformations. Put this on the root of an instanced across.glb scene. Call
## randomize_look(seed) when spawning, or set the exports by hand in the editor.
##
## PANTS: some ACROSS wear pants and others don't. Pants are not a mesh: they are a texture laid over the
## body's skin (across_skin.gdshader), so they bend with every animation and blend shape and never clip.
## Drop any pants texture made for the body's UV layout into `pants` (or into `pants_library` for random
## picks). Make new ones with monsters/across/pants/make_pants.py, or paint over pants/body_uv_layout.png.
@tool
extends Node3D

const SKIN_SHADER := preload("res://monsters/across/godot/across_skin.gdshader")

## null = bare legs
@export var pants: Texture2D:
	set(v): pants = v; _apply()
## slight colour shift on the pants, so the same texture reads as a different pair
@export var pants_tint: Color = Color(1, 1, 1):
	set(v): pants_tint = v; _apply()
## the pants textures randomize_look() picks from
@export var pants_library: Array[Texture2D] = []
## chance that a randomized ACROSS wears pants at all
@export_range(0.0, 1.0, 0.05) var pants_chance: float = 0.65
@export var shirt: bool = false:
	set(v): shirt = v; _apply()
@export var ring: bool = false:
	set(v): ring = v; _apply()
@export var wristband: bool = false:
	set(v): wristband = v; _apply()
## SKIN DETAIL: the model is built with the heavy skin (many pores, moles and black veins). For a cleaner
## ACROSS, drop in another skin level's albedo from monsters/across/textures: across_body*_albedo_medium.jpg
## or across_body*_albedo_none.jpg (the *_grin_* files for the grin face). null = as built (heavy).
@export var skin_detail: Texture2D:
	set(v): skin_detail = v; _apply()
## the skin albedos randomize_look() may pick instead of the built-in heavy skin
@export var skin_library: Array[Texture2D] = []
## chance that a randomized ACROSS uses one of skin_library rather than the heavy skin
@export_range(0.0, 1.0, 0.05) var skin_variation_chance: float = 0.35
## 0 = neutral pale, then grey-blue, sickly yellow and bruised violet undertones
@export_range(0, 3) var undertone: int = 0:
	set(v): undertone = v; _apply()
## torso width: -1 narrow, 0 as built, +1 wide (blend shapes torso_narrow / torso_wide)
@export_range(-1.0, 1.0, 0.05) var torso_width: float = 0.0:
	set(v): torso_width = v; _apply()
## unexplained deformations, each 0..1 (blend shapes deform_*). Several can mix.
@export_range(0.0, 1.0, 0.05) var sunken_flank: float = 0.0:
	set(v): sunken_flank = v; _apply()
@export_range(0.0, 1.0, 0.05) var rib_shift: float = 0.0:
	set(v): rib_shift = v; _apply()
@export_range(0.0, 1.0, 0.05) var chest_mound: float = 0.0:
	set(v): chest_mound = v; _apply()
@export_range(0.0, 1.0, 0.05) var hip_bulge: float = 0.0:
	set(v): hip_bulge = v; _apply()
@export_range(0.0, 1.0, 0.05) var back_plate: float = 0.0:
	set(v): back_plate = v; _apply()
@export_range(0.0, 1.0, 0.05) var belly_twist: float = 0.0:
	set(v): belly_twist = v; _apply()
@export_range(0.0, 1.0, 0.05) var spine_curve: float = 0.0:
	set(v): spine_curve = v; _apply()
@export_range(0.0, 1.0, 0.05) var shoulder_hitch: float = 0.0:
	set(v): shoulder_hitch = v; _apply()
@export_range(0.0, 1.0, 0.05) var knee_knob: float = 0.0:
	set(v): knee_knob = v; _apply()
@export_range(0.0, 1.0, 0.05) var elbow_spur: float = 0.0:
	set(v): elbow_spur = v; _apply()
## face: small differences so no two ACROSS share a face. The expression never changes.
## -1 gaunt (hollow cheeks) .. +1 full (soft, rounder cheeks)
@export_range(-1.0, 1.0, 0.05) var face_fullness: float = 0.0:
	set(v): face_fullness = v; _apply()
## -1 long, narrow head .. +1 broad head
@export_range(-1.0, 1.0, 0.05) var face_shape: float = 0.0:
	set(v): face_shape = v; _apply()
## -1 flat, short nose .. +1 longer nose
@export_range(-1.0, 1.0, 0.05) var nose: float = 0.0:
	set(v): nose = v; _apply()
@export_range(0.0, 1.0, 0.05) var brow_heavy: float = 0.0:
	set(v): brow_heavy = v; _apply()
@export_range(0.0, 1.0, 0.05) var eyes_deep: float = 0.0:
	set(v): eyes_deep = v; _apply()
@export_range(0.0, 1.0, 0.05) var chin_receding: float = 0.0:
	set(v): chin_receding = v; _apply()
## a rounder, more circular jaw that sits back rather than jutting forward
@export_range(0.0, 1.0, 0.05) var jaw_round: float = 0.0:
	set(v): jaw_round = v; _apply()
## the left eye and cheek sit a little lower
@export_range(0.0, 1.0, 0.05) var face_asym: float = 0.0:
	set(v): face_asym = v; _apply()
## the model is built at 2.55 m
@export_range(2.30, 2.80, 0.01) var height_m: float = 2.55:
	set(v): height_m = v; _apply()

const BASE_HEIGHT := 2.55
const TONES := [Color(1, 1, 1), Color(0.90, 0.95, 1.0), Color(1.0, 0.98, 0.86), Color(0.96, 0.90, 0.98)]
const DEFORMS := ["sunken_flank", "rib_shift", "chest_mound", "hip_bulge", "back_plate", "belly_twist",
	"spine_curve", "shoulder_hitch", "knee_knob", "elbow_spur"]
const FACE_EXTRAS := ["brow_heavy", "eyes_deep", "chin_receding", "face_asym", "jaw_round"]

var _skin: ShaderMaterial
var _built_albedo: Texture2D

func _ready() -> void:
	_apply()

func randomize_look(seed_value: int = -1) -> void:
	var rng := RandomNumberGenerator.new()
	if seed_value >= 0:
		rng.seed = seed_value
	else:
		rng.randomize()
	if not pants_library.is_empty() and rng.randf() < pants_chance:
		pants = pants_library[rng.randi_range(0, pants_library.size() - 1)]
		var shade := rng.randf_range(0.8, 1.1)
		pants_tint = Color(shade * rng.randf_range(0.95, 1.05), shade, shade * rng.randf_range(0.95, 1.05))
	else:
		pants = null
	if not skin_library.is_empty() and rng.randf() < skin_variation_chance:
		skin_detail = skin_library[rng.randi_range(0, skin_library.size() - 1)]
	else:
		skin_detail = null
	shirt = rng.randf() < 0.2
	ring = rng.randf() < 0.15
	wristband = rng.randf() < 0.2
	undertone = rng.randi_range(0, 3)
	height_m = rng.randf_range(2.30, 2.80)
	torso_width = rng.randf_range(-0.6, 1.0)
	# each ACROSS gets two to four deformations, at different strengths
	var names := DEFORMS.duplicate()
	for n in names:
		set(n, 0.0)
	names.shuffle()
	for i in rng.randi_range(2, 4):
		set(names[i], rng.randf_range(0.4, 1.0))
	# the face varies only slightly: every ACROSS gets its own mix of the three paired axes,
	# plus one or two of the smaller traits at low strength
	face_fullness = rng.randf_range(-0.6, 0.6)
	face_shape = rng.randf_range(-0.6, 0.6)
	nose = rng.randf_range(-0.6, 0.6)
	var extras := FACE_EXTRAS.duplicate()
	for n in extras:
		set(n, 0.0)
	extras.shuffle()
	for i in rng.randi_range(1, 2):
		set(extras[i], rng.randf_range(0.2, 0.7))

func _apply() -> void:
	if not is_inside_tree():
		return
	_set_visible("clothes_shirt", shirt)
	_set_visible("extra_ring", ring)
	_set_visible("extra_wristband", wristband)
	scale = Vector3.ONE * (height_m / BASE_HEIGHT)
	var body := find_child("across_body", true, false) as MeshInstance3D
	if body and body.mesh:
		if _skin == null:
			# swap the imported material for the skin shader, keeping its baked textures
			_skin = ShaderMaterial.new()
			_skin.shader = SKIN_SHADER
			var src := body.mesh.surface_get_material(0) as BaseMaterial3D
			if src:
				_built_albedo = src.albedo_texture
				_skin.set_shader_parameter("skin_normal", src.normal_texture)
			body.set_surface_override_material(0, _skin)
		_skin.set_shader_parameter("skin_albedo", skin_detail if skin_detail else _built_albedo)
		_skin.set_shader_parameter("skin_tint", TONES[undertone])
		_skin.set_shader_parameter("pants_on", pants != null)
		_skin.set_shader_parameter("pants_texture", pants)
		_skin.set_shader_parameter("pants_tint", pants_tint)
	var shapes := {
		"torso_wide": max(torso_width, 0.0), "torso_narrow": max(-torso_width, 0.0),
		"deform_sunken_flank": sunken_flank, "deform_rib_shift": rib_shift, "deform_chest_mound": chest_mound,
		"deform_hip_bulge": hip_bulge, "deform_back_plate": back_plate, "deform_belly_twist": belly_twist,
		"deform_spine_curve": spine_curve, "deform_shoulder_hitch": shoulder_hitch, "deform_knee_knob": knee_knob,
		"deform_elbow_spur": elbow_spur,
		"face_full": max(face_fullness, 0.0), "face_gaunt": max(-face_fullness, 0.0),
		"face_wide": max(face_shape, 0.0), "face_long": max(-face_shape, 0.0),
		"face_nose_long": max(nose, 0.0), "face_nose_flat": max(-nose, 0.0),
		"face_brow_heavy": brow_heavy, "face_eyes_deep": eyes_deep,
		"face_chin_receding": chin_receding, "face_asym": face_asym, "face_jaw_round": jaw_round,
	}
	for mesh_name in ["across_body", "clothes_shirt"]:
		var mi := find_child(mesh_name, true, false) as MeshInstance3D
		if mi == null or mi.mesh == null:
			continue
		for shape_name in shapes:
			var idx := mi.find_blend_shape_by_name(shape_name)
			if idx >= 0:
				mi.set_blend_shape_value(idx, shapes[shape_name])

func _set_visible(node_name: String, on: bool) -> void:
	var n := find_child(node_name, true, false) as Node3D
	if n:
		n.visible = on
