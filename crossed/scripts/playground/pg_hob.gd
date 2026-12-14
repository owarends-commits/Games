class_name PGHob
extends PGCreature
## The Hob in the Godot Combat Playground, baked out of its animation preview (crossed/tools/hob_preview) by
## tools/hob_preview/tools/godot_bake_hob.js: hob.glb (body, mouth arm, crosses; the torso's pulse and swellings as blend
## shapes), hob.json (per clip: root motion, phases, Norah's path, material channels, visibility) and hob_frames.bin (the
## mouth arm's tubes and every bile, foam and blood effect, per frame).
##
## What it does (crossed/docs/project/hob-boss.md):
## - It can't be killed. It crawls after her (fast when she's far), screeches the first time it notices her.
## - Mouth-arm grab: it retches the arm up, searches, opens its eyes, snakes the arm at her, lunges and hauls her to its mouth.
##   Two shots to the cross on its lower cheek while she's held: it drops her, writhes, sucks the arm back in and comes on.
##   No shots: it bites (heavy damage) and drops her. She can escape like that twice; a third grab, or any grab while she's
##   under 25% health, and it swallows her.
## - Throne grab: it shoves off, flies at her and lands on her with both hands. Two shots to the cross on its right arm, or
##   one in each eye of its face, and it spasms and lets go; otherwise it bites.
## - A shot to either cross when it isn't holding her makes it screech: a short stun.

const BITE_DMG := 40.0
const GRAB_DMG := 8.0
const ESCAPES := 2

var data: Dictionary                 ## hob.json
var frames: PackedFloat32Array       ## hob_frames.bin
var tube_mi: Array = []              ## MeshInstance3D per tube (the arm, then its six small arms)
var tube_mat: Array = []
var fx_kinds: Array = []             ## [{mesh, mat, sprite}]
var fx_mm: Array = []                ## MultiMeshInstance3D per kind
var vis_nodes := {}                  ## name -> Node3D, for the clips' visibility changes
var thin_mats: Array = []            ## the see-through skin over the gut
var cheek_mats: Array = []
var halo_mat: StandardMaterial3D
var cross_light: OmniLight3D
var cheek_node: Node3D
var arm_cross_node: Node3D
var times := {}                      ## catch / release / track-until moments, read off the baked data

var escapes := 0
var hits := 0                        ## cross (or eye) hits during this grab
var eyes_hit := {}
var _screeched := false
var _caught_tried := false
var _bitten := false
var _quiet := false            ## bitten in the throne: the rest of the clip's escape lines aren't true
var _phase := ""
var _cool_mouth := 0.0
var _cool_throne := 0.0
var _stun_cool := 0.0

func setup(t: String, g: Node, mode: String) -> bool:
	if not super.setup(t, g, mode):
		return false
	mashable = false
	data = JSON.parse_string(FileAccess.get_file_as_string("res://assets/playground/creatures/hob.json"))
	frames = FileAccess.get_file_as_bytes("res://assets/playground/creatures/hob_frames.bin").to_float32_array()
	var model: Node = holder.get_child(0)
	# the tubes: rebuilt every frame from the baked centre lines
	var tn: Array = data["tubes"]
	for i in tn.size():
		var mi: MeshInstance3D = model.find_child("ma_tube" if i == 0 else "ma_kid_%d" % (i - 1), true, false)
		tube_mi.append(mi)
		var m: Material = null
		if mi and mi.mesh and mi.mesh.get_surface_count() > 0:
			m = mi.get_active_material(0)
		tube_mat.append(m)
	# every node whose visibility a clip changes (a part hung on a bone came in as bones: its meshes hang on BoneAttachments)
	for c in clips:
		for v in clips[c].get("vis", []):
			var n := String(v[1])
			if not vis_nodes.has(n):
				vis_nodes[n] = _parts(model, n)
	# the see-through gut skin, the cheek cross's burn, the arm cross's glow
	var torso: MeshInstance3D = model.find_child("hob_torso", true, false)
	if torso:
		for si in torso.mesh.get_surface_count():
			var mt := torso.get_active_material(si)
			if mt is BaseMaterial3D and (mt as BaseMaterial3D).transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
				var bm: BaseMaterial3D = mt.duplicate()
				torso.set_surface_override_material(si, bm)
				thin_mats.append(bm)
	cheek_node = _anchor(model, "cheek_cross")
	arm_cross_node = _anchor(model, "arm_cross")
	if cheek_node:
		var cms := []
		for part in _parts(model, "cheek_cross"):
			cms.append_array((part as Node).find_children("*", "MeshInstance3D", true, false))
			if part is MeshInstance3D:
				cms.append(part)
		for mi in cms:
			var mt2 := (mi as MeshInstance3D).get_active_material(0)
			if mt2 is BaseMaterial3D and (mt2 as BaseMaterial3D).emission_enabled:
				var bm2: BaseMaterial3D = mt2.duplicate()
				(mi as MeshInstance3D).set_surface_override_material(0, bm2)
				cheek_mats.append(bm2)
	if arm_cross_node:
		var ms := arm_cross_node.find_children("*", "MeshInstance3D", false, false)
		if ms.size() > 1:
			var hm := (ms[1] as MeshInstance3D).get_active_material(0)
			if hm is StandardMaterial3D:
				halo_mat = hm.duplicate()
				halo_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
				(ms[1] as MeshInstance3D).set_surface_override_material(0, halo_mat)
		cross_light = OmniLight3D.new()
		cross_light.light_color = Color(1.0, 0.42, 0.13)
		cross_light.omni_range = 3.5
		cross_light.position = Vector3(0, 0, 0.2)
		arm_cross_node.add_child(cross_light)
	_load_fx()
	_add_zone(cheek_node, 0.26, "cheek_cross")
	_add_zone(arm_cross_node, 0.2, "arm_cross")
	_add_zone(_anchor(model, "eye_wound_L"), 0.14, "eye_L")
	_add_zone(_anchor(model, "eye_wound_R"), 0.14, "eye_R")
	_read_times()
	_visuals()
	return true

## A node of the baked model by name; one that hung on a bone came in as a bone: follow it with a BoneAttachment3D.
func _anchor(model: Node, n: String) -> Node3D:
	var f: Node = model.find_child(n, true, false)
	if f is Node3D and not (f is BoneAttachment3D):
		return f
	if skel and skel.find_bone(n) >= 0:
		var ba := BoneAttachment3D.new()
		ba.bone_name = n
		skel.add_child(ba)
		return ba
	return null

## What to show or hide for a baked node: the node itself, or (a part on a bone) every mesh hung on that bone or below it.
func _parts(model: Node, n: String) -> Array:
	var f: Node = model.find_child(n, true, false)
	if f is Node3D:
		return [f]
	var out := []
	if skel == null:
		return out
	var b := skel.find_bone(n)
	if b < 0:
		return out
	for ba in skel.get_children():
		if not (ba is BoneAttachment3D):
			continue
		var bi := skel.find_bone((ba as BoneAttachment3D).bone_name)
		while bi >= 0 and bi != b:
			bi = skel.get_bone_parent(bi)
		if bi == b and ba.get_child_count() > 0:
			out.append(ba)
	return out

## The browser's materials, kept as they are (the gut skin is meant to be see-through); never culled by its rest bounds.
func _fix_materials(m: Node3D) -> void:
	for mi in m.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).extra_cull_margin = 16.0

## Only its own body's bones block shots: the parts the bake hung on bones (crosses, eyes, the throat) came in as bones too.
func _zone_bone_ok(bone: String) -> bool:
	return bone in ["root", "spine1", "spine2", "spine3", "head", "jaw", "shoulder_L", "shoulder_R", "elbow_L", "elbow_R", "hand_L", "hand_R", "leg_L", "leg_R", "foot_L", "foot_R"]

func _add_zone(n: Node3D, r: float, zone: String) -> void:
	if n == null:
		return
	var a := Area3D.new()
	a.collision_layer = HIT_LAYER
	a.collision_mask = 0
	a.monitoring = false
	a.set_meta("creature", self)
	a.set_meta("zone", zone)
	var cs := CollisionShape3D.new()
	var sh := SphereShape3D.new()
	sh.radius = r
	cs.shape = sh
	a.add_child(cs)
	n.add_child(a)
	zones.append(a)

func _load_fx() -> void:
	var path := "res://assets/playground/creatures/hob_fx.glb"
	if not ResourceLoader.exists(path):
		return
	var sc: Node = (load(path) as PackedScene).instantiate()
	var info: Array = data["fx"]
	for i in info.size():
		var mi: MeshInstance3D = sc.find_child("fx_%d" % i, true, false)
		var mm := MultiMeshInstance3D.new()
		mm.top_level = true
		mm.extra_cull_margin = 16.0
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.use_colors = true
		multi.instance_count = 0
		if mi:
			multi.mesh = mi.mesh
			var src := mi.get_active_material(0)
			var mat: StandardMaterial3D = (src.duplicate() if src is StandardMaterial3D else StandardMaterial3D.new())
			mat.vertex_color_use_as_albedo = true
			if int(info[i].get("sprite", 0)) or int(info[i].get("transparent", 0)) or int(info[i].get("add", 0)):
				mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
			if int(info[i].get("add", 0)):
				mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
			if int(info[i].get("sprite", 0)):
				mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				mat.cull_mode = BaseMaterial3D.CULL_DISABLED
			mm.material_override = mat
		mm.multimesh = multi
		add_child(mm)
		fx_mm.append(mm)
		fx_kinds.append({"sprite": int(info[i].get("sprite", 0)) == 1})
	sc.queue_free()

## The moments the game needs, from the clips as they were approved.
func _read_times() -> void:
	var poses: Array = data["poses"]
	var first := func(cn: String, pose: String, after: float) -> float:
		var her: Array = clips[cn]["her"]
		var pi := poses.find(pose)
		for i in her.size():
			if i / 30.0 >= after and her[i] != null and int(her[i][9]) == pi:
				return i / 30.0
		return -1.0
	var phase_at := func(cn: String, word: String) -> float:
		for ph in clips[cn]["phases"]:
			if String(ph[1]).contains(word):
				return float(ph[0])
		return -1.0
	times["mouth_catch"] = first.call("mouth", "dragged", 0.0)
	times["mouth_bite"] = first.call("mouth", "fall", times["mouth_catch"])
	times["esc_drop"] = first.call("mouthEsc", "fall", times["mouth_catch"])
	times["digest_feed"] = first.call("digest", "scramble", 0.0)
	times["mouth_track"] = phase_at.call("mouth", "lunges")
	times["throne_catch"] = first.call("throne", "held", 0.0)
	times["throne_drop"] = first.call("throne", "fall", times["throne_catch"])
	times["throne_track"] = phase_at.call("throne", "plant")
	times["throne_hit2"] = phase_at.call("throne", "(2 / 2)")

## Where the autopilot (and a player who's lost) should shoot while it holds her.
func aim_point() -> Vector3:
	var n := arm_cross_node if clip == "throne" else cheek_node
	return n.global_position if n else body_pos() + Vector3(0, 1.0, 0)

# ---------------------------------------------------------------- every frame
func _physics_process(delta: float) -> void:
	_cool_mouth -= delta
	_cool_throne -= delta
	_stun_cool -= delta
	super._physics_process(delta)
	_visuals()

var _sniff := 0.0
func _think(delta: float, p: PGPlayer) -> void:
	# once it's hunting her it never loses her for long: it follows where she went
	_sniff -= delta
	if aware and not p.dead and _sniff <= 0.0:
		_sniff = 1.5
		last_seen = p.global_position
	if aware and not p.dead:
		var d := Vector2(p.global_position.x - global_position.x, p.global_position.z - global_position.z).length()
		var want := "fast" if d > 9.0 else ("crawl" if d < 6.5 else gait)
		if want != gait and clips.has(want):
			gait = want
			play(gait, 0.4)
	super._think(delta, p)

func _choose_attack(p: PGPlayer, dist: float) -> void:
	var to := p.global_position - global_position
	var forced: String = String(game._args.get("hobattack", ""))     # for checks: always this attack, no screech
	if forced != "":
		_screeched = true
	if not _screeched:
		_screeched = true
		_begin("screech", p)
		return
	var opts := []
	if _cool_mouth <= 0.0 and dist > 6.0 and dist < 12.5:
		opts.append("mouth")
	if _cool_throne <= 0.0 and dist > 4.0 and dist < 8.5:
		opts.append("throne")
	if forced != "":
		opts = [forced] if (forced == "mouth" and _cool_mouth <= 0.0 and dist > 6.0 and dist < 12.5) or (forced == "throne" and _cool_throne <= 0.0 and dist > 4.0 and dist < 8.5) else []
	if opts.is_empty():
		return
	var c: String = opts[randi() % opts.size()]
	rotation.y = atan2(to.x, to.z)
	_begin(c, p)

func _begin(c: String, _p: PGPlayer) -> void:
	_attack = {"clip": c}
	hits = 0
	eyes_hit.clear()
	_caught_tried = false
	_bitten = false
	_quiet = false
	if c == "mouth":
		_cool_mouth = 9.0
	elif c == "throne":
		_cool_throne = 14.0
	play(c, 0.3)

func _baked_step(delta: float, p: PGPlayer) -> void:
	if _is_gait():
		super._baked_step(delta, p)
		return
	var c: Dictionary = clips.get(clip, {})
	holder.transform = _root_at(clip, min(ct, float(c.get("len", 0.0))))
	_phase_say(c)
	var base := clip.trim_suffix("Esc")
	# until it lunges it lines the catch up on her: turns (about its body) so the spot where the clip's hand closes points at her,
	# and crawls a little faster or slower so that spot is as far off as she is
	var track: float = times.get("throne_track" if clip == "throne" else "mouth_track", -1.0)
	var catch0: float = times["throne_catch"] if clip == "throne" else times["mouth_catch"]
	if not holding and not _caught_tried and clip in ["mouth", "digest", "throne"] and ct < track and not p.dead:
		var hc: Array = c["her"][clampi(int(catch0 * 30.0), 0, c["her"].size() - 1)]
		var bp := body_pos()
		var cp := global_transform * Vector3(hc[0], 0, hc[2])
		var to_p := Vector2(p.global_position.x - bp.x, p.global_position.z - bp.z)
		var to_c := Vector2(cp.x - bp.x, cp.z - bp.z)
		var turn := clampf(angle_difference(atan2(to_c.x, to_c.y), atan2(to_p.x, to_p.y)), -delta * 1.2, delta * 1.2)
		rotation.y += turn
		global_position += bp - body_pos()
		var gap := to_p.length() - to_c.length()
		var fwd := Vector3(sin(rotation.y), 0, cos(rotation.y))
		var rate := 2.6 if clip == "throne" else 1.6
		_move(fwd * clampf(gap, -delta * rate, delta * rate))
		if game._args.has("debug") and Engine.get_physics_frames() % 30 == 0:
			print("[hob] track t=%.2f gap=%.2f turn=%.3f node=%s cp=%s" % [ct, gap, turn, global_position.snapped(Vector3.ONE * 0.01), cp.snapped(Vector3.ONE * 0.01)])
	# the catch
	var catch_t := catch0
	if clip in ["mouth", "digest", "throne"] and not _caught_tried and ct >= catch_t and catch_t > 0.0:
		_caught_tried = true
		var h: Array = c["her"][clampi(int(catch_t * 30.0), 0, c["her"].size() - 1)]
		var at := global_transform * Vector3(h[0], h[1], h[2])
		var d := Vector2(p.global_position.x - at.x, p.global_position.z - at.z).length()
		if game._args.has("debug"):
			print("[hob] catch %s at %s her %s body %s d=%.2f" % [clip, at.snapped(Vector3.ONE * 0.01), p.global_position.snapped(Vector3.ONE * 0.01), body_pos().snapped(Vector3.ONE * 0.01), d])
		if not p.dead and p.grabbed_by == null and p.down_t <= 0.0 and d < 1.9 and abs(p.global_position.y - global_position.y) < 1.5:
			holding = true
			p.grabbed(self, GRAB_DMG, "Hob")
			if clip == "mouth" and (escapes >= ESCAPES or p.hp < 25.0):
				game.say("She can't get loose this time · it means to swallow her" if escapes >= ESCAPES else "She's too weak to fight it · it means to swallow her")
				_switch("digest", ct)
		else:
			game.say("The Hob's arm closes on nothing" if clip != "throne" else "The Hob crashes down where she was")
	if holding:
		_carry(p, clips[clip])
		_hold_rules(p)
	if ct >= float(c.get("len", 0.0)):
		if holding:
			_let_go(p, 0.0)
		_commit_root()
		_attack = {}
		cool = 2.5
		play(gait, 0.4)

## She's where the approved clip has her: carried, fed in, or a dark shape inside its gut.
func _carry(p: PGPlayer, c: Dictionary) -> void:
	var her: Array = c["her"]
	var f := clampi(int(ct * 30.0), 0, her.size() - 1)
	var h = her[f]
	if h == null:
		p.hold_full(p.global_position, p.model.global_basis.orthonormalized() * Basis(Vector3.UP, PI), 1.0, 1.0, false)
		return
	var q := Quaternion(h[3], h[4], h[5], h[6]).normalized()
	p.hold_full(global_transform * Vector3(h[0], h[1], h[2]), global_transform.basis.orthonormalized() * Basis(q), float(h[7]), 1.0 - float(h[8]), true)
	if clip == "digest" and ct >= float(times["digest_feed"]):
		p.swallowed = max(p.swallowed, 0.01)        # she's in its mouth: the camera pulls up and out of it

func _hold_rules(p: PGPlayer) -> void:
	match clip:
		"mouth":
			if ct >= float(times["mouth_bite"]) and not _bitten:
				_bitten = true
				_let_go(p, BITE_DMG)
		"throne":
			if ct >= float(times["throne_hit2"]) - 0.1 and not _bitten:
				_bitten = true
				_quiet = true
				_let_go(p, BITE_DMG)
		"digest":
			var her: Array = clips["digest"]["her"]
			var f := clampi(int(ct * 30.0), 0, her.size() - 1)
			var h = her[f]
			if (h != null and float(h[8]) < 0.04) or ct >= float(clips["digest"]["len"]) - 0.1:
				holding = false
				p.grabbed_by = null
				game.say("The Hob has swallowed her")
				p.hp = 0.0
				p.model.visible = false
				p._die()

func _let_go(p: PGPlayer, bite: float) -> void:
	if not holding:
		return
	holding = false
	p.release()
	if bite > 0.0:
		var dir := p.global_position - body_pos()
		dir.y = 0
		p.hurt(bite, dir.normalized(), 1.5, 1.2, "The Hob's bite")
	else:
		p.stun_grace = 1.0

## Play another clip from a moment in it, without the body jumping: this node moves so the body stays where it is.
func _switch(c: String, at: float) -> void:
	var was := holder.global_transform
	play(c, 0.25, at)
	var r := _root_at(c, at)
	var g := was * r.affine_inverse()
	var fwd := g.basis * Vector3(0, 0, 1)
	global_transform = Transform3D(Basis(Vector3.UP, atan2(fwd.x, fwd.z)), Vector3(g.origin.x, global_position.y, g.origin.z))
	holder.transform = r

func _phase_say(c: Dictionary) -> void:
	var ph := ""
	for x in c.get("phases", []):
		if float(x[0]) <= ct:
			ph = String(x[1])
	var rx := RegEx.create_from_string(" ?\\(\\d / 2\\)")   # the clip's own hit counter; the real count is said on each hit
	ph = rx.sub(ph, "", true)
	if ph != _phase:
		_phase = ph
		if ph != "" and not clip in ["crawl", "fast"] and not _quiet:
			game.say("Hob · " + ph)

# ---------------------------------------------------------------- shots
func damage(_amount: float, zone: String, _from_dir: Vector3) -> void:
	if game._args.has("debug"):
		print("[hob] shot zone=%s holding=%s clip=%s t=%.2f" % [zone, holding, clip, ct])
	_flash = 0.12
	alert()
	var p: PGPlayer = game.player
	if holding and clip == "mouth" and zone == "cheek_cross":
		hits += 1
		game.say("The cross on its cheek · hit %d / 2" % hits)
		if hits >= 2:
			escapes += 1
			holding = false
			p.release()
			p.stun_grace = 1.2
			_switch("mouthEsc", float(times["esc_drop"]))
			game.say("The cross burns · it drops her and writhes (escape %d of %d)" % [escapes, ESCAPES])
		return
	if holding and clip == "digest":
		game.say("It won't let go · it's swallowing her")
		return
	if holding and clip == "throne" and (zone == "arm_cross" or zone.begins_with("eye_")):
		if zone.begins_with("eye_"):
			if eyes_hit.has(zone):
				return
			eyes_hit[zone] = true
			for w in vis_nodes.get("eye_wound_" + zone.substr(4), []):
				(w as Node3D).visible = true
		hits += 1
		game.say("%s · hit %d / 2" % ["The cross on its arm" if zone == "arm_cross" else "Its eye bursts", hits])
		if hits >= 2:
			escapes += 1
			_bitten = true
			holding = false
			p.release()
			p.stun_grace = 1.2
			play("throne", 0.2, max(ct, float(times["throne_drop"]) - 0.1))
			game.say("It spasms and lets go (escape %d of %d)" % [escapes, ESCAPES])
		return
	if zone in ["cheek_cross", "arm_cross"] and _is_gait() and _stun_cool <= 0.0:
		_stun_cool = 6.0
		game.say("The cross burns · it screeches")
		_begin("screech", p)
		return
	if zone.begins_with("eye_") or zone in ["cheek_cross", "arm_cross"]:
		return
	game.say("The Hob shrugs off the shot")

func die() -> void:
	pass                                  # it can't be killed

# ---------------------------------------------------------------- what the baked frames draw
func _frame_at(c: Dictionary) -> float:
	var n: int = c["root"].size()
	var f := ct * 30.0
	if c["loop"]:
		f = fmod(f, float(n - 1))
	return clampf(f, 0.0, float(n - 1))

func _visuals() -> void:
	var c: Dictionary = clips.get(clip, {})
	if c.is_empty() or not c.has("tube_off"):
		return
	var fr := _frame_at(c)
	var i := int(fr)
	var n: int = c["root"].size()
	var j := mini(i + 1, n - 1)
	var k := fr - i
	# visibility: each listed node as it is at this moment of the clip (on unless the clip turned it off)
	var state := {}
	for v in c.get("vis", []):
		if float(v[0]) <= fr / 30.0 + 1e-4:
			state[v[1]] = int(v[2])
	for nm in vis_nodes:
		if String(nm).begins_with("eye_wound") and eyes_hit.has("eye_" + String(nm).substr(10)):
			continue
		for node in vis_nodes[nm]:
			(node as Node3D).visible = int(state.get(nm, 1)) == 1
	# material channels
	var m: Array = c["mat"][i]
	for tm in thin_mats:
		(tm as BaseMaterial3D).albedo_color.a = float(m[0])
	for cm in cheek_mats:
		(cm as BaseMaterial3D).emission_energy_multiplier = float(m[1]) * (1.0 + 2.0 * _flash / 0.12)
	if cross_light:
		cross_light.light_energy = float(m[2]) * 1.6
	if halo_mat:
		halo_mat.albedo_color.a = float(m[3])
	_tubes(c, i, j, k)
	_fx(c, i)

func _tubes(c: Dictionary, i: int, j: int, k: float) -> void:
	var tn: Array = data["tubes"]
	var stride := 0
	for x in tn:
		stride += int(x) * 4
	var o0: int = int(c["tube_off"]) + i * stride
	var o1: int = int(c["tube_off"]) + j * stride
	var at := 0
	for ti in tn.size():
		var mi: MeshInstance3D = tube_mi[ti]
		var npts := int(tn[ti])
		if mi == null:
			at += npts * 4
			continue
		if not mi.is_visible_in_tree():
			at += npts * 4
			continue
		var pts := PackedVector3Array()
		var rad := PackedFloat32Array()
		pts.resize(npts)
		rad.resize(npts)
		for q in npts:
			var a := o0 + at + q * 4
			var b := o1 + at + q * 4
			pts[q] = Vector3(frames[a], frames[a + 1], frames[a + 2]).lerp(Vector3(frames[b], frames[b + 1], frames[b + 2]), k)
			rad[q] = lerpf(frames[a + 3], frames[b + 3], k)
		at += npts * 4
		_build_tube(mi, pts, rad, 14 if ti == 0 else 7, 8.0 if ti == 0 else 2.0, tube_mat[ti])

## A tube round a line of points (parallel-transport frames), as the preview's Tube class builds it.
func _build_tube(mi: MeshInstance3D, pts: PackedVector3Array, rad: PackedFloat32Array, S: int, u_rep: float, mat: Material) -> void:
	var N := pts.size() - 1
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	verts.resize((N + 1) * (S + 1))
	norms.resize(verts.size())
	uvs.resize(verts.size())
	var nrm := Vector3.ZERO
	for i in N + 1:
		var p := pts[i]
		var tg := pts[mini(N, i + 1)] - pts[maxi(0, i - 1)]
		if tg.length_squared() < 1e-10:
			tg = Vector3(0, 0, 1)
		tg = tg.normalized()
		if nrm == Vector3.ZERO:
			nrm = Vector3(0, 1, 0) if abs(tg.y) < 0.9 else Vector3(1, 0, 0)
		nrm = (nrm - tg * nrm.dot(tg)).normalized()
		var bi := tg.cross(nrm)
		for s in S + 1:
			var ang := float(s) / S * TAU
			var d := nrm * cos(ang) + bi * sin(ang)
			var v := i * (S + 1) + s
			verts[v] = p + d * rad[i]
			norms[v] = d
			uvs[v] = Vector2(float(s) / S, float(i) / N * u_rep)
	for i in N:
		for s in S:
			var a := i * (S + 1) + s
			var b := a + S + 1
			idx.append_array([a, a + 1, b, a + 1, b + 1, b])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = verts
	arr[Mesh.ARRAY_NORMAL] = norms
	arr[Mesh.ARRAY_TEX_UV] = uvs
	arr[Mesh.ARRAY_INDEX] = idx
	var am: ArrayMesh = mi.mesh if mi.mesh is ArrayMesh and mi.has_meta("built") else ArrayMesh.new()
	am.clear_surfaces()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	if mat:
		am.surface_set_material(0, mat)
	mi.mesh = am
	mi.set_meta("built", true)

func _fx(c: Dictionary, i: int) -> void:
	if fx_mm.is_empty():
		return
	var io: int = int(c["fx_idx_off"])
	var a := int(frames[io + i])
	var b := int(frames[io + i + 1])
	var off: int = int(c["fx_off"])
	var per := []
	per.resize(fx_mm.size())
	for q in per.size():
		per[q] = []
	var x := a
	while x < b:
		var kk := int(frames[off + x])
		if kk >= 0 and kk < per.size():
			per[kk].append(x)
		x += 12
	var camb := Basis.IDENTITY
	var cam := get_viewport().get_camera_3d()
	if cam:
		camb = cam.global_transform.basis
	var g := global_transform
	for q in fx_mm.size():
		var mm: MultiMeshInstance3D = fx_mm[q]
		var multi := mm.multimesh
		var list: Array = per[q]
		if multi.instance_count < list.size():
			multi.instance_count = list.size() + 16
		multi.visible_instance_count = list.size()
		for e in list.size():
			var o: int = off + int(list[e])
			var pos := g * Vector3(frames[o + 1], frames[o + 2], frames[o + 3])
			var sc := Vector3(frames[o + 8], frames[o + 9], frames[o + 10])
			var basis: Basis
			if fx_kinds[q]["sprite"]:
				basis = camb.orthonormalized() * Basis.from_scale(Vector3(sc.x, sc.y, 1.0))
			else:
				basis = g.basis * Basis(Quaternion(frames[o + 4], frames[o + 5], frames[o + 6], frames[o + 7]).normalized()) * Basis.from_scale(sc)
			multi.set_instance_transform(e, Transform3D(basis, pos))
			multi.set_instance_color(e, Color(1, 1, 1, frames[o + 11]))
