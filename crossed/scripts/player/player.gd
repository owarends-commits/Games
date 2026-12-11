class_name Player
extends CharacterBody3D
## First-person player (A4). Built in code: capsule, head, camera, flashlight and an interaction ray.
## WASD move, Shift run, C crouch, E interact, F flashlight (once she has one), mouse look.

signal interacted(target: Node)
signal health_changed(value: float)

@export var max_health := 100.0
var health := 100.0
var _step_dist := 0.0

@export var walk_speed := 2.4
@export var run_speed := 4.4
@export var crouch_speed := 1.3
@export var acceleration := 14.0
@export var eye_height := 1.6
@export var crouch_eye_height := 1.05
@export var reach := 2.2
@export var flashlight_key := "flashlight"     ## inventory item that unlocks the flashlight; "" = always available
@export var capture_mouse := true

var head: Node3D
var camera: Camera3D
var flashlight: SpotLight3D
var ray: RayCast3D
var controls_enabled := true
var crouching := false
var target: Node = null
var _pitch := 0.0
var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var _capsule: CapsuleShape3D

func _ready() -> void:
	add_to_group("player")
	health = max_health
	collision_layer = 2
	collision_mask = 1
	_capsule = CapsuleShape3D.new()
	_capsule.radius = 0.3
	_capsule.height = 1.75
	var cs := CollisionShape3D.new()
	cs.shape = _capsule
	cs.position.y = 0.875
	add_child(cs)
	head = Node3D.new()
	head.name = "Head"
	head.position.y = eye_height
	add_child(head)
	camera = Camera3D.new()
	camera.name = "Camera"
	camera.fov = 75.0
	camera.near = 0.05
	camera.far = 200.0
	head.add_child(camera)
	camera.make_current()
	flashlight = SpotLight3D.new()
	flashlight.name = "Flashlight"
	flashlight.spot_range = 16.0
	flashlight.spot_angle = 30.0
	flashlight.light_energy = 3.0
	flashlight.visible = false
	camera.add_child(flashlight)
	ray = RayCast3D.new()
	ray.target_position = Vector3(0, 0, -reach)
	ray.collide_with_areas = false
	ray.exclude_parent = true
	camera.add_child(ray)
	if capture_mouse and DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func has_flashlight() -> bool:
	return flashlight_key == "" or Inventory.has(flashlight_key)

func _physics_process(delta: float) -> void:
	var look := GameSettings.consume_mouse()
	if controls_enabled:
		rotate_y(deg_to_rad(-look.x * GameSettings.mouse_sensitivity))
		var inv := -1.0 if GameSettings.invert_y else 1.0
		_pitch = clampf(_pitch - look.y * GameSettings.mouse_sensitivity * inv, -85.0, 85.0)
		head.rotation_degrees.x = _pitch
	# crouch: lower the head and shorten the capsule; stand only if there is room
	var want_crouch := controls_enabled and Input.is_action_pressed("crouch")
	if want_crouch != crouching and (want_crouch or _can_stand()):
		crouching = want_crouch
	var eye := crouch_eye_height if crouching else eye_height
	head.position.y = lerpf(head.position.y, eye, clampf(delta * 12.0, 0.0, 1.0))
	_capsule.height = 1.15 if crouching else 1.75
	(get_child(0) as CollisionShape3D).position.y = _capsule.height * 0.5
	# move
	var dir := Vector3.ZERO
	if controls_enabled:
		var v := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
		dir = (global_transform.basis * Vector3(v.x, 0, v.y)).normalized() * v.length()
	var speed := crouch_speed if crouching else (run_speed if Input.is_action_pressed("run") else walk_speed)
	var horizontal := Vector3(velocity.x, 0, velocity.z).move_toward(dir * speed, acceleration * delta)
	velocity.x = horizontal.x
	velocity.z = horizontal.z
	velocity.y = velocity.y - _gravity * delta if not is_on_floor() else -0.1
	move_and_slide()
	if is_on_floor():
		_step_dist += Vector2(velocity.x, velocity.z).length() * delta
		var stride := 0.55 if crouching else (0.9 if Input.is_action_pressed("run") else 0.7)
		if _step_dist >= stride:
			_step_dist = 0.0
			AudioDirector.play("step_soft" if crouching else "step", null, -8.0)
	# interaction
	ray.force_raycast_update()
	target = _find_interactable(ray.get_collider())
	HUD.set_prompt(("[E] " + target.get_prompt()) if target else "")
	if controls_enabled:
		if Input.is_action_just_pressed("interact") and target:
			target.interact(self)
			interacted.emit(target)
		if Input.is_action_just_pressed("flashlight"):
			toggle_flashlight()

func heal(amount: float) -> void:
	health = minf(max_health, health + amount)
	health_changed.emit(health)

func hurt(amount: float) -> void:
	health = maxf(0.0, health - amount)
	health_changed.emit(health)

func toggle_flashlight() -> void:
	if not has_flashlight():
		HUD.toast("You have no flashlight.")
		return
	flashlight.visible = not flashlight.visible

func _can_stand() -> bool:
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3(0, 1.0, 0), global_position + Vector3(0, 1.8, 0), 1)
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()

func _find_interactable(n: Object) -> Node:
	var node := n as Node
	for i in 3:
		if node == null:
			return null
		if node.has_method("interact") and node.has_method("can_interact") and node.can_interact():
			return node
		node = node.get_parent()
	return null
