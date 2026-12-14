class_name PGCreature
extends Node3D
## A creature in the Godot Combat Playground.
## Baked ones (PGData.CREATURES) wear the model and clips baked out of the browser playground (assets/playground/creatures/):
## every clip moves exactly as it was approved there. The clip's root motion (where its body goes during the clip) comes from
## the .json beside the .glb: the body is posed at  this node * root(t)  and the move is kept when the clip ends.
## Simple ones (PGData.SIMPLE) use the game's own models and animations (the ACROSS, Louis) until their browser code is baked.

signal died(c: PGCreature)

const HIT_LAYER := 8          ## physics layer 4: hit zones (Area3D), for shots

var type := ""
var spec: Dictionary
var baked := false
var game                      ## pg_main (has player, map, say())
var hp := 1.0
var max_hp := 1.0
var dead := false
var aware := false
var start_mode := "hunting"   ## hunting | wander | still
var level := 0.0

var holder: Node3D            ## the model, posed at root(t) under this node
var anim: AnimationPlayer
var skel: Skeleton3D
var clips := {}               ## name -> {len, loop, speed, events, held, root:[[x,y,z,qx,qy,qz,qw]...]}
var held_poses := {}          ## grab clip -> her hips per frame
var zones: Array = []         ## Area3D hit zones

var gait := ""                ## the way this one moves
var clip := ""                ## clip playing now
var ct := 0.0                 ## time in it
var _fired := {}              ## events already handled this clip
var _attack: Dictionary = {}
var cool := 1.5
var _cools := {}              ## per attack clip
var last_seen := Vector3.INF
var _notice := 0.0
var _wander_to := Vector3.INF
var _wander_t := 0.0
var _stair: Array = []        ## [from, to, u] while on the stairs
var holding := false
var _hold_spec: Dictionary = {}
var stagger := 0.0
var _simple_t := 0.0
var _hit_done := false
var _flash := 0.0
var _blocked_t := 0.0
var mashable := true          ## she can mash free of its grabs (the Hob's only open to shots)

func setup(t: String, g: Node, mode: String) -> bool:
	type = t
	game = g
	start_mode = mode
	aware = mode == "hunting"
	holder = Node3D.new()
	holder.name = "Body"
	add_child(holder)
	if PGData.CREATURES.has(t):
		spec = PGData.CREATURES[t]
		baked = true
		var path := "res://assets/playground/creatures/%s.glb" % t
		if not ResourceLoader.exists(path):
			push_warning("PGCreature: %s not baked" % path)
			return false
		var f := FileAccess.open("res://assets/playground/creatures/%s.json" % t, FileAccess.READ)
		clips = JSON.parse_string(f.get_as_text())["clips"]
		var hp_path := "res://assets/playground/creatures/%s_held.json" % t
		if FileAccess.file_exists(hp_path):
			var hf := FileAccess.open(hp_path, FileAccess.READ)
			held_poses = _hips_tracks(JSON.parse_string(hf.get_as_text()))
		var m: Node3D = (load(path) as PackedScene).instantiate()
		holder.add_child(m)
		anim = m.find_child("AnimationPlayer", true, false)
		skel = m.find_child("Skeleton3D", true, false)
		_fix_materials(m)
		for n in clips:
			if anim and anim.has_animation(n):
				anim.get_animation(n).loop_mode = Animation.LOOP_LINEAR if clips[n]["loop"] else Animation.LOOP_NONE
		gait = _pick_gait()
	else:
		spec = PGData.SIMPLE[t]
		var cm := CharacterModel.new()
		cm.model_id = String(spec["model"])
		cm.start_animation = String(spec["gait"])
		holder.add_child(cm)
		cm.rotation.y = PI
		anim = cm.anim
		skel = cm.skeleton
		gait = String(spec["gait"])
		if anim:
			for a in anim.get_animation_list():
				anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR if a in [gait, "still", "stand", "quad_idle", "crawl", "dead"] else Animation.LOOP_NONE
	max_hp = float(spec["hp"])
	hp = max_hp
	_make_zones()
	play(gait if aware or start_mode == "wander" else gait, 0.0)
	if not aware and start_mode == "still" and anim:
		anim.speed_scale = 0.0
	return true

## The baked model's materials, as the browser exported them.
func _fix_materials(m: Node3D) -> void:
	# its clips carry the body metres from where the mesh rests: never cull it by its rest bounds
	for mi in m.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).extra_cull_margin = 16.0
		# the browser exporter marks its materials see-through: make them solid (cut-out where the texture is clear)
		var mesh := (mi as MeshInstance3D).mesh
		for si in mesh.get_surface_count():
			var mat := mesh.surface_get_material(si)
			if mat is BaseMaterial3D and (mat as BaseMaterial3D).albedo_color.a < 0.6:
				(mi as MeshInstance3D).visible = false      # a helper (hit zones, a shadow blob) the browser drew faint or not at all
			elif mat is BaseMaterial3D:
				var bm: BaseMaterial3D = mat.duplicate()
				bm.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
				bm.albedo_color.a = 1.0
				bm.cull_mode = BaseMaterial3D.CULL_DISABLED
				(mi as MeshInstance3D).set_surface_override_material(si, bm)

func _pick_gait() -> String:
	var gs: Array = spec["gaits"]
	var total := 0.0
	for g in gs:
		total += float(g[1])
	var r := randf() * total
	for g in gs:
		r -= float(g[1])
		if r <= 0.0 and clips.has(g[0]):
			return g[0]
	return gs[0][0]

func _hips_tracks(d: Dictionary) -> Dictionary:
	var out := {}
	for n in d:
		var bones: Array = d[n]["bones"]
		var hi := bones.find("hips")
		if hi < 0:
			hi = 0
		var tr := []
		for fr in d[n]["frames"]:
			var v: Array = fr[hi]
			tr.append(Vector3(v[0], 0.0, v[2]))
		out[n] = tr
	return out

# ---------------------------------------------------------------- hit zones: spheres on the bones, for shots
func _make_zones() -> void:
	if skel == null:
		return
	var n := skel.get_bone_count()
	for i in n:
		var bn := skel.get_bone_name(i)
		var low := bn.to_lower()
		var rest := skel.get_bone_global_rest(i)
		var par := skel.get_bone_parent(i)
		var length := 0.15
		if par >= 0:
			length = rest.origin.distance_to(skel.get_bone_global_rest(par).origin) * skel.global_transform.basis.get_scale().x
		var r: float = clamp(length * 0.45, 0.06, 0.32)
		var zone := "torso"
		if low.contains("head") or low.contains("skull") or low.contains("jaw"):
			zone = "head"
			r = max(r, 0.12)
		elif low.contains("neck") or low.begins_with("nk"):
			zone = "neck"
		elif low.contains("arm") or low.contains("hand") or low.contains("fore") or low.contains("elbow") or low.contains("finger") or low.contains("wr"):
			zone = "arm"
		elif low.contains("thigh") or low.contains("shin") or low.contains("foot") or low.contains("leg") or low.contains("toe"):
			zone = "leg"
		elif low.contains("lump") or low.contains("visc") or low.contains("little"):
			zone = "weak"
		if low.contains("finger") or low.contains("toe"):
			continue
		if not _zone_bone_ok(bn):
			continue
		var ba := BoneAttachment3D.new()
		ba.bone_name = bn
		skel.add_child(ba)
		var a := Area3D.new()
		a.collision_layer = HIT_LAYER
		a.collision_mask = 0
		a.monitoring = false
		a.set_meta("creature", self)
		a.set_meta("zone", zone)
		var cs := CollisionShape3D.new()
		var sh := SphereShape3D.new()
		sh.radius = r / max(0.01, skel.global_transform.basis.get_scale().x) if skel.is_inside_tree() else r
		cs.shape = sh
		a.add_child(cs)
		ba.add_child(a)
		zones.append(a)

## Which bones get a hit zone (a subclass can leave some out).
func _zone_bone_ok(_bone: String) -> bool:
	return true

# ---------------------------------------------------------------- clips and root motion
func play(name: String, blend := 0.25, at := 0.0) -> void:
	if anim == null or not anim.has_animation(name):
		return
	clip = name
	ct = at
	_fired.clear()
	_hit_done = false
	anim.speed_scale = 1.0
	anim.play(name, blend)
	if at > 0.0:
		anim.seek(at, true)

func _root_at(name: String, t: float) -> Transform3D:
	if not baked or not clips.has(name):
		return Transform3D.IDENTITY
	var c: Dictionary = clips[name]
	var r: Array = c["root"]
	if r.is_empty():
		return Transform3D.IDENTITY
	var f := t * 30.0
	if c["loop"]:
		f = fmod(f, float(r.size() - 1))
	var i := clampi(int(floor(f)), 0, r.size() - 1)
	var j := mini(i + 1, r.size() - 1)
	var k: float = clamp(f - i, 0.0, 1.0)
	var a: Array = r[i]; var b: Array = r[j]
	var pa := Vector3(a[0], a[1], a[2]).lerp(Vector3(b[0], b[1], b[2]), k)
	var qa := Quaternion(a[3], a[4], a[5], a[6]).normalized().slerp(Quaternion(b[3], b[4], b[5], b[6]).normalized(), k)
	return Transform3D(Basis(qa), pa)

## Where its body is now, in the world (the clip may have carried it metres from this node).
func body_pos() -> Vector3:
	return global_transform * holder.position

## Keep where a clip took it: move this node there (along the floor, turned by its yaw) and put the body back under it.
func _commit_root() -> void:
	if not baked:
		return
	var tr := _root_at(clip, ct)
	var fwd := tr.basis * Vector3.FORWARD * -1.0     # its +z, turned
	var yaw := atan2(fwd.x, fwd.z)
	global_position = global_transform * Vector3(tr.origin.x, 0, tr.origin.z)
	rotation.y += yaw
	holder.transform = Transform3D.IDENTITY

# ---------------------------------------------------------------- every frame
func _physics_process(delta: float) -> void:
	if game == null:
		return
	if anim and not (not aware and start_mode == "still"):
		anim.speed_scale = 1.0
	ct += delta
	_flash = max(0.0, _flash - delta)
	cool -= delta
	for k in _cools.keys():
		_cools[k] = float(_cools[k]) - delta
	var p: PGPlayer = game.player
	if dead:
		if baked:
			holder.transform = _root_at(clip, min(ct, float(clips.get(clip, {"len": 0}).get("len", 0))))
		return
	if baked:
		_baked_step(delta, p)
	else:
		_simple_step(delta, p)
	_ground()

func _is_gait() -> bool:
	return clip == gait

func _baked_step(delta: float, p: PGPlayer) -> void:
	var c: Dictionary = clips.get(clip, {})
	if _is_gait():
		holder.transform = _root_at(clip, ct)
		holder.position.z = 0.0
		_think(delta, p)
		return
	# a one-shot: posed along its root motion; its events land on her if she's where they reach
	holder.transform = _root_at(clip, min(ct, float(c.get("len", 0.0))))
	for ev in c.get("events", []):
		var key := "%s@%s" % [ev["kind"], ev["t"]]
		if ct >= float(ev["t"]) and not _fired.has(key):
			_fired[key] = true
			_event(String(ev["kind"]), p)
	for h in _attack.get("hit", []):
		var hk := String(h[0])
		if hk.begins_with("@") and ct >= float(hk.substr(1)) and not _fired.has(hk):
			_fired[hk] = true
			_event(hk, p)
	if holding:
		for hh in _attack.get("hold_hit", []):
			for ev2 in c.get("events", []):
				var k2 := "hold%s@%s" % [ev2["kind"], ev2["t"]]
				if String(ev2["kind"]) == String(hh[0]) and ct >= float(ev2["t"]) and not _fired.has(k2):
					_fired[k2] = true
					p.hurt(float(hh[1]), Vector3.ZERO, 0.0, 0.0, "%s's %s" % [spec["label"], hh[0]])
	if not _attack.is_empty() and _attack.has("grab"):
		_grab_step(delta, p, c)
	if ct >= float(c.get("len", 0.0)):
		if holding:
			_release_fail(p)
		_commit_root()
		_attack = {}
		cool = float(spec.get("cool", 2.0)) * randf_range(0.7, 1.3)
		play(gait, 0.3)

func _event(kind: String, p: PGPlayer) -> void:
	if _attack.is_empty():
		return
	for h in _attack.get("hit", []):
		if h[0] == kind and float(h[1]) > 0.0 and not _hit_done:
			if _reaches(p, float(h[4])):
				_hit_done = true
				var dir := (p.global_position - body_pos())
				dir.y = 0
				p.hurt(float(h[1]), dir.normalized(), float(h[2]), float(h[3]), "%s's %s" % [spec["label"], kind])
	var g = _attack.get("grab", null)
	if g != null and String(g) != "" and String(g) == kind:
		_try_grab(p)

func _reaches(p: PGPlayer, reach: float) -> bool:
	if p.dead or abs(p.global_position.y - global_position.y) > 1.5:
		return false
	var bp := body_pos()
	var d := Vector2(p.global_position.x - bp.x, p.global_position.z - bp.z)
	if d.length() > reach:
		return false
	return true

func _grab_step(_delta: float, p: PGPlayer, c: Dictionary) -> void:
	var held = c.get("held", null)
	var at := float(_attack.get("grab_at", 0.0))
	if not holding and String(_attack.get("grab", "")) == "" and not _fired.has("grab"):
		var t0 := at if at > 0.0 else (float(held[0]) if held else 1e9)
		if ct >= t0:
			_fired["grab"] = true
			_try_grab(p)
	if holding:
		# she's carried where the approved clip has her
		var tr: Array = held_poses.get(clip, [])
		if tr.size() > 0:
			var f := clampi(int(ct * 30.0), 0, tr.size() - 1)
			var w: Vector3 = global_transform * tr[f]
			p.hold_at(Vector3(w.x, global_position.y, w.z), body_pos())
		var end_t := float(held[1]) if held else float(c["len"])
		if ct >= end_t - 0.05:
			_release_fail(p)

func _try_grab(p: PGPlayer) -> void:
	if holding or p.dead or p.grabbed_by != null:
		return
	if not _reaches(p, float(_attack.get("reach", 1.6))):
		# missed: a grab clip has a version where she gets free; play on from here in that one
		if clips.has(clip + "_free"):
			play(clip + "_free", 0.2, ct)
		return
	holding = true
	_hold_spec = _attack
	p.grabbed(self, float(_attack.get("grab_dmg", 5.0)), String(spec["label"]))
	game.say("%s has her!" % spec["label"])

## She broke free (pg_player calls this): it plays on into the version where she got loose.
func freed() -> void:
	if not holding:
		return
	holding = false
	if clips.has(clip + "_free"):
		var c: Dictionary = clips[clip + "_free"]
		var held = c.get("held", null)
		play(clip + "_free", 0.2, float(held[1]) - 0.1 if held else ct)
		_attack = {}
	game.say("Norah breaks free")

func _release_fail(p: PGPlayer) -> void:
	if not holding:
		return
	holding = false
	p.grab_failed(float(_hold_spec.get("fail_dmg", 15.0)), "%s" % spec["label"])

# ---------------------------------------------------------------- what it does
func _think(delta: float, p: PGPlayer) -> void:
	if stagger > 0.0:
		stagger -= delta
		return
	var sees := _sees(p)
	if sees:
		last_seen = p.global_position
	if not aware:
		_notice_step(delta, p, sees)
		_wander(delta)
		return
	var dist := Vector2(p.global_position.x - global_position.x, p.global_position.z - global_position.z).length()
	var target := Vector3.INF
	var lv_p: float = game.map.level_of(p.global_position.y)
	if not _stair.is_empty():
		_stairs_step(delta)
		return
	if abs(lv_p - level) > 0.5 and not p.dead:
		var st: Array = game.map.stairs_between(level, lv_p, global_position)
		if not st.is_empty():
			if Vector2(st[0].x - global_position.x, st[0].z - global_position.z).length() < 0.6:
				_stair = [st[0], st[1], 0.0]
				return
			target = game.map.route(global_position, st[0], level)
	elif sees:
		target = p.global_position if dist < 2.2 else game.map.route(global_position, p.global_position, level)
	elif last_seen != Vector3.INF and Vector2(last_seen.x - global_position.x, last_seen.z - global_position.z).length() > 0.8:
		target = game.map.route(global_position, last_seen, level)
	if target == Vector3.INF:
		return
	var to := Vector2(target.x - global_position.x, target.z - global_position.z)
	var want := atan2(to.x, to.y)
	rotation.y = rotate_toward(rotation.y, want, delta * 2.6)
	var facing := cos(angle_difference(rotation.y, want))
	var stop := float(spec.get("stop_at", 1.0))
	var speed := float(clips.get(gait, {}).get("speed", 1.0)) if baked else float(spec["speed"])
	if not (sees and dist < stop) and facing > 0.3:
		_move(Vector3(sin(rotation.y), 0, cos(rotation.y)) * speed * delta)
	if baked and sees and cool <= 0.0 and not p.dead and p.grabbed_by == null and facing > 0.85:
		_choose_attack(p, dist)

func _choose_attack(p: PGPlayer, dist: float) -> void:
	var opts := []
	var total := 0.0
	for a in spec["attacks"]:
		if not clips.has(a["clip"]):
			continue
		if a.has("styles") and not (gait in a["styles"]):
			continue
		if float(_cools.get(a["clip"], 0.0)) > 0.0:
			continue
		var band: Array = a["band"]
		if dist < float(band[0]) or dist > float(band[1]):
			continue
		if a.get("line", false) and not _clear_line(p):
			continue
		opts.append(a)
		total += float(a["w"])
	if opts.is_empty():
		return
	var r := randf() * total
	for a in opts:
		r -= float(a["w"])
		if r <= 0.0:
			_attack = a
			if a.has("cool"):
				_cools[a["clip"]] = float(a["cool"])
			# turn square to her: the clip was built with her straight ahead
			var to := p.global_position - global_position
			rotation.y = atan2(to.x, to.z)
			play(a["clip"], 0.2)
			return

func _notice_step(delta: float, p: PGPlayer, sees: bool) -> void:
	var d := global_position.distance_to(p.global_position)
	var near := 8.0 * (0.5 if p.crouching else 1.0) * (1.25 if p.flashlight_on else 1.0)
	if sees and d < near:
		_notice += delta
	else:
		_notice = max(0.0, _notice - delta * 0.5)
	if _notice > 1.0 or d < 1.3 or (p.noise > 0.0 and d < 12.0 * p.noise):
		alert()

func alert() -> void:
	if aware or dead:
		return
	aware = true
	if anim:
		anim.speed_scale = 1.0
	game.say("%s notices her" % spec["label"])

func _wander(delta: float) -> void:
	if start_mode != "wander":
		return
	_wander_t -= delta
	if _wander_to == Vector3.INF or _wander_t <= 0.0 or global_position.distance_to(_wander_to) < 0.6:
		_wander_to = global_position + Vector3(randf_range(-4, 4), 0, randf_range(-4, 4))
		_wander_t = 6.0
	var to: Vector3 = game.map.route(global_position, _wander_to, level) - global_position
	rotation.y = rotate_toward(rotation.y, atan2(to.x, to.z), delta * 1.5)
	var speed := float(clips.get(gait, {}).get("speed", 1.0)) if baked else float(spec["speed"])
	_move(Vector3(sin(rotation.y), 0, cos(rotation.y)) * speed * 0.6 * delta)

func _sees(p: PGPlayer) -> bool:
	if p.dead:
		return false
	var eye := global_position + Vector3(0, 1.0, 0)
	var tgt := p.global_position + Vector3(0, 1.1, 0)
	var d := eye.distance_to(tgt)
	if d > float(spec["sight"]):
		return false
	if not aware:
		var fwd := Vector3(sin(rotation.y), 0, cos(rotation.y))
		var to := (tgt - eye)
		to.y = 0
		if d > 1.5 and fwd.dot(to.normalized()) < 0.35:
			return false
	var q := PhysicsRayQueryParameters3D.create(eye, tgt, 1)
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()

func _clear_line(p: PGPlayer) -> bool:
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3(0, 0.6, 0), p.global_position + Vector3(0, 0.6, 0), 1)
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()

## Step along the floor; walls stop it; a closed door in the way gets battered down.
func _move(v: Vector3) -> void:
	if v.length() < 1e-5:
		return
	var from := global_position + Vector3(0, 0.5, 0)
	var r := float(spec.get("radius", 0.4))
	var q := PhysicsRayQueryParameters3D.create(from, from + v.normalized() * (v.length() + r), 1)
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if hit.is_empty():
		global_position += v
		_blocked_t = 0.0
		return
	var d: Dictionary = game.map.door_of(hit["collider"])
	if not d.is_empty():
		_blocked_t += get_physics_process_delta_time()
		if _blocked_t > 0.6:
			game.map.damage_door(d, get_physics_process_delta_time() * 2.0)
		return
	# slide along the wall
	var n: Vector3 = hit["normal"]
	n.y = 0
	var slide := v - n * v.dot(n)
	var q2 := PhysicsRayQueryParameters3D.create(from, from + slide.normalized() * (slide.length() + r), 1)
	if slide.length() > 1e-5 and get_world_3d().direct_space_state.intersect_ray(q2).is_empty():
		global_position += slide

func _stairs_step(delta: float) -> void:
	var a: Vector3 = _stair[0]; var b: Vector3 = _stair[1]
	var speed := float(clips.get(gait, {}).get("speed", 1.0)) if baked else float(spec["speed"])
	var L := a.distance_to(b)
	_stair[2] = min(1.0, float(_stair[2]) + delta * max(0.4, speed) / max(0.1, L))
	var u: float = _stair[2]
	var to := b - a
	rotation.y = atan2(to.x, to.z)
	global_position = a.lerp(b, u)
	if u >= 1.0:
		level = game.map.level_of(b.y + 0.05)
		_stair = []

func _ground() -> void:
	if not _stair.is_empty():
		return
	var from := global_position + Vector3(0, 0.9, 0)
	var q := PhysicsRayQueryParameters3D.create(from, from + Vector3(0, -3.0, 0), 1)
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if not hit.is_empty():
		global_position.y = hit["position"].y
		level = game.map.level_of(global_position.y + 0.05)

# ---------------------------------------------------------------- the game's own models (ACROSS, Louis)
func _simple_step(delta: float, p: PGPlayer) -> void:
	if not _attack.is_empty():
		_simple_t += delta
		var len := anim.current_animation_length if anim and anim.current_animation != "" else 1.0
		if not _hit_done and _simple_t >= float(_attack[3]) * len:
			_hit_done = true
			if _reaches(p, float(_attack[1]) + 0.6):
				var dir := p.global_position - global_position
				dir.y = 0
				p.hurt(float(_attack[2]), dir.normalized(), 2.0, 0.4, "%s's %s" % [spec["label"], _attack[0]])
		if _simple_t >= len:
			_attack = {}
			cool = 1.6
			play(gait, 0.25)
		return
	_think(delta, p)
	if aware and cool <= 0.0 and p.grabbed_by == null and not p.dead:
		var dist := global_position.distance_to(p.global_position)
		for a in spec["attacks"]:
			if dist < float(a[1]) and _sees(p):
				_attack = {0: a[0], 1: a[1], 2: a[2], 3: a[3]}
				_simple_t = 0.0
				_hit_done = false
				var to := p.global_position - global_position
				rotation.y = atan2(to.x, to.z)
				play(String(a[0]), 0.15)
				break

# ---------------------------------------------------------------- shot, hurt, killed
func damage(amount: float, zone: String, from_dir: Vector3) -> void:
	if dead:
		return
	var m := float(PGData.ZONE_MULT.get(zone, 1.0))
	if spec.has("armour") and zone in ["torso", "arm"]:
		m *= float(spec["armour"])
	hp -= amount * m
	_flash = 0.12
	alert()
	if hp <= 0.0:
		die()
		return
	if _is_gait() and amount * m >= 1.0:
		stagger = 0.25
	game.say("%s hit (%s) · %d%%" % [spec["label"], zone, int(max(0.0, hp) / max_hp * 100.0)])

func die() -> void:
	if dead:
		return
	dead = true
	if holding:
		holding = false
		game.player.release()
	if baked:
		_commit_root()
		play("die", 0.2)
	else:
		play("die" if anim and anim.has_animation("die") else "folded", 0.15)
	for z in zones:
		(z as Area3D).collision_layer = 0
	game.say("%s is down" % spec["label"])
	died.emit(self)
