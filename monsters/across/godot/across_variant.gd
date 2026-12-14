## Makes each ACROSS look different: clothes, extras, skin undertone and height.
## Put this on the root of an instanced across.glb scene. Call randomize_look(seed) when spawning,
## or set the exports by hand in the editor.
@tool
extends Node3D

enum Clothes { BARE, TROUSERS, TROUSERS_AND_SHIRT }

@export var clothes: Clothes = Clothes.TROUSERS:
	set(v): clothes = v; _apply()
@export var ring: bool = false:
	set(v): ring = v; _apply()
@export var wristband: bool = false:
	set(v): wristband = v; _apply()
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
## the model is built at 2.55 m
@export_range(2.30, 2.80, 0.01) var height_m: float = 2.55:
	set(v): height_m = v; _apply()

const BASE_HEIGHT := 2.55
const TONES := [Color(1, 1, 1), Color(0.90, 0.95, 1.0), Color(1.0, 0.98, 0.86), Color(0.96, 0.90, 0.98)]

func _ready() -> void:
	_apply()

func randomize_look(seed_value: int = -1) -> void:
	var rng := RandomNumberGenerator.new()
	if seed_value >= 0:
		rng.seed = seed_value
	else:
		rng.randomize()
	var roll := rng.randf()
	clothes = Clothes.BARE if roll < 0.35 else (Clothes.TROUSERS if roll < 0.80 else Clothes.TROUSERS_AND_SHIRT)
	ring = rng.randf() < 0.15
	wristband = rng.randf() < 0.20
	undertone = rng.randi_range(0, 3)
	height_m = rng.randf_range(2.30, 2.80)
	torso_width = rng.randf_range(-0.6, 1.0)
	# each ACROSS gets two to four deformations, at different strengths
	var names := ["sunken_flank", "rib_shift", "chest_mound", "hip_bulge", "back_plate", "belly_twist",
		"spine_curve", "shoulder_hitch", "knee_knob", "elbow_spur"]
	for n in names:
		set(n, 0.0)
	names.shuffle()
	for i in rng.randi_range(2, 4):
		set(names[i], rng.randf_range(0.4, 1.0))

func _apply() -> void:
	if not is_inside_tree():
		return
	_set_visible("clothes_trousers", clothes != Clothes.BARE)
	_set_visible("clothes_shirt", clothes == Clothes.TROUSERS_AND_SHIRT)
	_set_visible("extra_ring", ring)
	_set_visible("extra_wristband", wristband)
	scale = Vector3.ONE * (height_m / BASE_HEIGHT)
	var body := find_child("across_body", true, false) as MeshInstance3D
	if body and body.mesh:
		var mat := body.mesh.surface_get_material(0)
		if mat is BaseMaterial3D:
			var m := (body.get_surface_override_material(0) as BaseMaterial3D)
			if m == null:
				m = mat.duplicate()
				body.set_surface_override_material(0, m)
			m.albedo_color = TONES[undertone]

	var shapes := {
		"torso_wide": max(torso_width, 0.0), "torso_narrow": max(-torso_width, 0.0),
		"deform_sunken_flank": sunken_flank, "deform_rib_shift": rib_shift, "deform_chest_mound": chest_mound,
		"deform_hip_bulge": hip_bulge, "deform_back_plate": back_plate, "deform_belly_twist": belly_twist,
		"deform_spine_curve": spine_curve, "deform_shoulder_hitch": shoulder_hitch, "deform_knee_knob": knee_knob,
		"deform_elbow_spur": elbow_spur,
	}
	for mesh_name in ["across_body", "clothes_trousers", "clothes_shirt"]:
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
