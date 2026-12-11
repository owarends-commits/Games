extends Node
## Autoload. Placeholder sound: every sound is synthesized in code at startup (no audio files),
## so timing and feedback can be judged before real recordings exist. Swap any entry for a real
## AudioStream later by putting it in `streams`.

const RATE := 22050
var streams := {}
var _rng := RandomNumberGenerator.new()

func _ready() -> void:
	_rng.seed = 7
	streams["step"] = _noise(0.09, 0.9, 900.0)
	streams["step_soft"] = _noise(0.07, 0.5, 600.0)
	streams["door_open"] = _sweep(0.55, 180.0, 120.0, 0.35)
	streams["door_close"] = _noise(0.16, 1.0, 400.0)
	streams["locked"] = _noise(0.12, 0.8, 1600.0)
	streams["pickup"] = _tone([660.0, 990.0], 0.18, 0.35)
	streams["click"] = _tone([1400.0], 0.03, 0.4)
	streams["heal"] = _tone([440.0, 554.0, 659.0], 0.3, 0.3)

func play(name: String, at = null, volume_db := 0.0) -> void:
	if not streams.has(name):
		return
	if at is Vector3:
		var p3 := AudioStreamPlayer3D.new()
		p3.unit_size = 4.0
		p3.max_distance = 30.0
		p3.volume_db = volume_db
		_attach(p3)
		p3.global_position = at
		p3.stream = streams[name]
		p3.pitch_scale = _rng.randf_range(0.93, 1.07)
		p3.play()
		p3.finished.connect(p3.queue_free)
		return
	var p2 := AudioStreamPlayer.new()
	p2.stream = streams[name]
	p2.volume_db = volume_db
	p2.pitch_scale = _rng.randf_range(0.95, 1.05)
	add_child(p2)
	p2.play()
	p2.finished.connect(p2.queue_free)

## 3D sounds must live in the world that is rendering (it may be inside a SubViewport).
func _attach(n: Node3D) -> void:
	var players := get_tree().get_nodes_in_group("player")
	if not players.is_empty() and players[0].get_parent():
		players[0].get_parent().add_child(n)
	else:
		add_child(n)

func _wav(samples: PackedFloat32Array) -> AudioStreamWAV:
	var data := PackedByteArray()
	data.resize(samples.size() * 2)
	for i in samples.size():
		data.encode_s16(i * 2, int(clampf(samples[i], -1.0, 1.0) * 32000.0))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = RATE
	w.data = data
	return w

func _noise(secs: float, amp: float, cutoff: float) -> AudioStreamWAV:
	var n := int(secs * RATE)
	var out := PackedFloat32Array()
	out.resize(n)
	var a := clampf(cutoff / RATE * 6.28, 0.0, 1.0)
	var y := 0.0
	for i in n:
		y += a * (_rng.randf_range(-1.0, 1.0) - y)
		out[i] = y * amp * 3.0 * pow(1.0 - float(i) / n, 2.0)
	return _wav(out)

func _sweep(secs: float, f0: float, f1: float, amp: float) -> AudioStreamWAV:
	var n := int(secs * RATE)
	var out := PackedFloat32Array()
	out.resize(n)
	var ph := 0.0
	for i in n:
		var t := float(i) / n
		ph += lerpf(f0, f1, t) / RATE * TAU
		var grit := _rng.randf_range(-0.3, 0.3)
		out[i] = (sin(ph) + sin(ph * 2.7) * 0.4 + grit) * amp * sin(PI * t)
	return _wav(out)

func _tone(freqs: Array, secs: float, amp: float) -> AudioStreamWAV:
	var n := int(secs * RATE)
	var out := PackedFloat32Array()
	out.resize(n)
	var seg := n / freqs.size()
	for i in n:
		var f: float = freqs[mini(i / seg, freqs.size() - 1)]
		out[i] = sin(float(i) / RATE * TAU * f) * amp * (1.0 - float(i % seg) / seg)
	return _wav(out)
