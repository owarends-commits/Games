class_name Door
extends Interactable
## A hinged door. The node sits on the hinge; the slab extends along local +X. Optional lock with a key item.

@export var width := 1.0
@export var height := 2.05
@export var thickness := 0.05
@export var open_degrees := 100.0
@export var locked := false
@export var key_item := ""
@export var texture: Material
var is_open := false
var _tween: Tween

func _ready() -> void:
	if get_child_count() == 0:
		var cs := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = Vector3(width, height, thickness)
		cs.shape = sh
		cs.position = Vector3(width * 0.5, height * 0.5, 0)
		add_child(cs)
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = sh.size
		mi.mesh = bm
		mi.position = cs.position
		if texture:
			mi.material_override = texture
		add_child(mi)

func get_prompt() -> String:
	if locked:
		return "Locked"
	return "Close" if is_open else "Open"

func interact(player: Node3D) -> void:
	if _tween and _tween.is_running():
		return
	if locked:
		if key_item != "" and Inventory.has(key_item):
			locked = false
			HUD.toast("Unlocked with %s" % Inventory.display_name(key_item))
		else:
			HUD.toast("It's locked.")
			AudioDirector.play("locked", global_position)
			return
	is_open = not is_open
	# open away from the player: swing toward whichever side they are not on
	var local := to_local(player.global_position)
	var dir := 1.0 if local.z > 0.0 else -1.0     # +y rotation swings the slab toward -Z
	var target := dir * open_degrees if is_open else 0.0
	AudioDirector.play("door_open" if is_open else "door_close", global_position)
	_tween = create_tween()
	_tween.tween_property(self, "rotation_degrees:y", target, 0.6).set_trans(Tween.TRANS_SINE)
	super.interact(player)
