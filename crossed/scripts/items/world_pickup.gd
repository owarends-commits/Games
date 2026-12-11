class_name WorldPickup
extends Interactable
## An item lying in the world: its 3D model on the ground, the soft glow and the floating E of the other
## Chapter One points. Using it puts it in the backpack (if there's room). Dropped items come back as these.
##   var p := WorldPickup.new(); p.key = "hatchet"; points.add_child(p); p.global_position = spot

@export var key := ""
@export var count := 1
var rounds := -1          ## a dropped gun keeps what was loaded in it
var model: Node3D

func _ready() -> void:
	prompt = "Pick up"
	glow = true
	radius = 1.2
	super._ready()
	if Engine.is_editor_hint() or key == "" or not ItemModels.has(key):
		return
	model = ItemModels.build(key)
	add_child(model)
	# lie it down the way it would rest: long flat things on their side, the rest as they stand
	var sz: Vector3 = model.get_meta("size", Vector3(0.1, 0.1, 0.1))
	if sz.y > sz.z * 1.4 and sz.x > sz.y * 1.3:
		model.rotation_degrees = Vector3(90, 0, 0)
		sz = Vector3(sz.x, sz.z, sz.y)
	model.rotation_degrees.y += 25.0 + float(hash(key) % 50)
	model.position = Vector3(0, sz.y * 0.5 + 0.005, 0)
	for m in model.get_meta("materials", []):
		(m as ShaderMaterial).set_shader_parameter("snap_resolution", Vector2(320, 240))
