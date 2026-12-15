extends Node3D
# Spawns ACROSS variants from across.glb with the real variant and hitbox scripts, then saves screenshots.

# screenshots go to $ACROSS_SHOTS, or to user://shots/
var OUT := OS.get_environment("ACROSS_SHOTS").path_join("") if OS.has_environment("ACROSS_SHOTS") else ProjectSettings.globalize_path("user://shots/")
var cam: Camera3D
var acrosses := []

func spawn(x: float, setup: Callable, anim: String) -> Node3D:
	var a: Node3D = load("res://monsters/across/across.glb").instantiate()
	a.set_script(load("res://monsters/across/godot/across_variant.gd"))
	a.position = Vector3(x, 0, 0)
	add_child(a)
	setup.call(a)
	var ap := a.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if ap and anim != "":
		ap.play(anim)
	acrosses.append(a)
	return a

func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(OUT)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.05, 0.055, 0.065)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.55, 0.58, 0.65)
	e.ambient_light_energy = 0.6
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, -30, 0)
	sun.light_energy = 1.1
	add_child(sun)
	var floor := MeshInstance3D.new()
	var pm := PlaneMesh.new(); pm.size = Vector2(14, 6)
	floor.mesh = pm
	var fm := StandardMaterial3D.new(); fm.albedo_color = Color(0.12, 0.12, 0.13)
	floor.material_override = fm
	add_child(floor)
	cam = Camera3D.new()
	add_child(cam)

	var pants := func(n): return load("res://monsters/across/pants/%s.png" % n)
	spawn(-3.0, func(a): pass, "idle_still")                                  # bare, as built
	spawn(-1.5, func(a):
		a.pants = pants.call("test_solid_green"); a.torso_width = 1.0; a.sunken_flank = 1.0, "idle_still")
	spawn(0.0, func(a):
		a.pants = pants.call("test_solid_black"); a.torso_width = -0.7; a.rib_shift = 1.0; a.spine_curve = 1.0; a.shirt = true, "walk_pursuit")
	spawn(1.5, func(a):
		a.pants = pants.call("jeans"); a.hip_bulge = 1.0; a.back_plate = 1.0; a.undertone = 1; a.height_m = 2.35, "scan")
	var d := spawn(3.0, func(a):
		a.pants = pants.call("work_trousers"); a.randomize_look(7); a.pants = pants.call("work_trousers"), "reach_grab")
	var hb := Node3D.new()
	hb.set_script(load("res://monsters/across/godot/across_hitboxes.gd"))
	hb.show_debug = true
	d.add_child(hb)
	report()
	shots()

func report() -> void:
	for a in acrosses:
		var sk := a.find_child("Skeleton3D", true, false) as Skeleton3D
		var body := a.find_child("across_body", true, false) as MeshInstance3D
		var ap := a.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var areas: Array = a.find_children("area", "Area3D", true, false)
		print("ACROSS %s: bones=%d blend_shapes=%d anims=%s hitboxes=%d skin_shader=%s pants=%s" % [
			a.name, sk.get_bone_count() if sk else -1, body.mesh.get_blend_shape_count() if body else -1,
			ap.get_animation_list() if ap else [], areas.size(),
			body.get_surface_override_material(0) is ShaderMaterial if body else false, a.pants != null])

func shot(name: String, pos: Vector3, look: Vector3, fov: float, frames := 20) -> void:
	cam.position = pos
	cam.look_at(look)
	cam.fov = fov
	for i in frames:
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(OUT + name + ".png")
	print("saved ", name)

func shots() -> void:
	await shot("lineup_front", Vector3(0, 1.4, 7.8), Vector3(0, 1.2, 0), 50, 40)
	await shot("lineup_back", Vector3(0, 1.4, -7.8), Vector3(0, 1.2, 0), 50)
	await shot("closeup_three", Vector3(1.6, 2.0, 2.6), Vector3(0, 1.7, 0), 45)
	await shot("hitboxes", Vector3(3.0, 1.5, 3.6), Vector3(3.0, 1.3, 0), 45)
	# the game's look: a 320x240 frame
	get_window().size = Vector2i(320, 240)
	get_viewport().size = Vector2i(320, 240)
	await shot("lowres_320x240", Vector3(0.6, 1.6, 4.5), Vector3(0, 1.5, 0), 55)
	get_tree().quit()
