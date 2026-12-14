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

func _set_visible(node_name: String, on: bool) -> void:
	var n := find_child(node_name, true, false) as Node3D
	if n:
		n.visible = on
