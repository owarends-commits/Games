extends Node
## Autoload. Plays written lines as first-person subtitles. Reads dialogue/*.json:
## {"speakers": {id: {name, color}}, "conversations": {key: [{who, text}]}, "barks": {key: [[who, text, tag]]}}.

signal line_started(who: String, text: String)
signal finished(key: String)

var speakers := {}
var conversations := {}
var barks := {}
var playing := false

func load_file(path: String) -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	speakers.merge(d.get("speakers", {}), true)
	conversations.merge(d.get("conversations", {}), true)
	barks.merge(d.get("barks", {}), true)

static func duration_for(text: String) -> float:
	return 1.6 + 0.045 * text.length()

func play(key: String) -> void:
	var lines: Array = conversations.get(key, [])
	if lines.is_empty():
		push_warning("Dialogue: no conversation '%s'" % key)
		return
	playing = true
	for line in lines:
		await _say(str(line.get("who", "")), str(line.get("text", "")))
	playing = false
	finished.emit(key)

## A short unscripted line (a bark); picks one entry from barks[key].
func bark(key: String) -> void:
	var opts: Array = barks.get(key, [])
	if opts.is_empty():
		return
	var e: Array = opts[randi() % opts.size()]
	_say(str(e[0]), str(e[1]))

func _say(who: String, text: String) -> void:
	var sp: Dictionary = speakers.get(who, {})
	var name: String = sp.get("name", "")
	var secs := duration_for(text)
	line_started.emit(who, text)
	HUD.say(("%s: %s" % [name, text]) if name != "" else text, secs, Color(sp.get("color", "#ffffff")))
	await get_tree().create_timer(secs).timeout
