extends Node
## A scripted walk through the items screen, for recording a short video:
##   xvfb-run -a godot --path . --rendering-driver opengl3 --resolution 960x720 --write-movie out.avi --fixed-fps 30 res://tests/ui/items_screen_demo.tscn
## A stand-in director carries a sample inventory; the screen is the real ItemsScreen.

class FakeCombat:
	extends RefCounted
	var hp := 55.0
	func condition() -> String: return "CAUTION"

class FakeDirector:
	extends Node
	var ITEM_DB := {
		"revolver": ["Old Revolver", "Five shots. It has never been fired outside the store.", "item_revolver"],
		"ammo": [".38 Rounds", "Loose .38 cartridges.", "item_ammo"],
		"flashlight": ["Flashlight", "A heavy metal flashlight. The beam is yellow and doesn't reach far.", "item_flashlight"],
		"batteries": ["D Batteries", "Two D batteries. A full charge for the flashlight.", "item_batteries"],
		"battery_half": ["Battery (half charge)", "From Louis's coat pocket. Half a charge, maybe.", "item_battery"],
		"medicine": ["Pills", "An orange prescription bottle, a few left. Takes the edge off. (Heals a little.)", "item_medicine"],
		"rosary": ["Louis's Rosary", "Worn smooth. A paper tag: \"Rose's. For keeping.\"", "item_rosary"],
		"roses_ring": ["Rose's Wedding Band", "Gold, worn thin, a small garnet.", "item_roses_ring"],
	}
	const TREASURE_DB := {"roses_ring": 1800}
	var KEY_DB := {
		"house_keys": ["House keys", "Front door and back door. The brass one sticks."],
		"lockbox_code": ["Lockbox code: 6-1-2", "Addie's birthday, June 12."],
		"truck_keys": ["Truck keys", "A ring of keys on a red fob, from Louis's safe."],
	}
	const FILE_DB := {
		"journal": {"title": "Norah's journal: Oct 14", "image": "docs/doc_journal"},
		"photo_lake": {"title": "Photo: the lake", "image": "docs/photo_lake"},
	}
	var inv := {"revolver": 1, "ammo": 7, "flashlight": 1, "batteries": 1, "battery_half": 1, "medicine": 2, "rosary": 1, "roses_ring": 1}
	var keys_found: Array[String] = ["house_keys", "lockbox_code", "truck_keys"]
	var files_found: Array[String] = ["journal", "photo_lake"]
	var loaded := 3
	var light_charge := 64.0
	var combat = FakeCombat.new()
	var audio = null
	var _photo_tex := {}
	func _model_for(tab: String, id: String) -> Array:
		match tab:
			"ITEMS", "KEYS", "VALUABLES":
				if ItemModels.has(id): return [id, {}]
			"FILES":
				if id == "journal": return [id, {}]
				if id.contains("photo") and ItemModels.has("photo"):
					if not _photo_tex.has(id): _photo_tex[id] = ItemModels.photo_print("res://assets/textures/%s.png" % FILE_DB[id]["image"])
					if _photo_tex[id]: return ["photo", {"Print": {"tex": _photo_tex[id]}}]
		return []
	func _file_pages(id: String) -> Array: return ["October 14. A placeholder first page for the screenshot.", "Page two."]
	func _combine(_a, _b) -> void: pass
	func _use_medicine() -> void: pass


const FPS := 30.0
var s: ItemsScreen
var d: FakeDirector
var key_l: Label

func _ready() -> void:
	_run.call_deferred()

## Advance the screen's clock and wait `secs` of movie time.
func _wait(secs: float) -> void:
	for i in int(secs * FPS):
		s._t += 1.0 / FPS
		await get_tree().process_frame

func _key(txt: String) -> void:
	key_l.text = txt

func _step_to(i: int) -> void:
	s.cursor = i
	s._blip()
	s._refresh()

func _run() -> void:
	d = FakeDirector.new()
	add_child(d)
	var layer := CanvasLayer.new()
	add_child(layer)
	var holder := Control.new()
	holder.scale = Vector2(2, 2)
	layer.add_child(holder)
	var bg := ColorRect.new()
	bg.color = Color(0.16, 0.15, 0.14)
	bg.size = Vector2(480, 360)
	holder.add_child(bg)
	s = ItemsScreen.new(d)
	holder.add_child(s)
	key_l = Label.new()
	key_l.position = Vector2(700, 650)
	key_l.size = Vector2(250, 50)
	key_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	key_l.add_theme_font_size_override("font_size", 22)
	key_l.add_theme_color_override("font_color", Color(0.95, 0.8, 0.42))
	key_l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 1))
	key_l.add_theme_constant_override("shadow_offset_x", 2)
	key_l.add_theme_constant_override("shadow_offset_y", 2)
	layer.add_child(key_l)

	_key("Tab: open")
	await _wait(1.4)
	# move across the slots, the turntable and info card change each time
	_key("arrows: move")
	for i in [1, 2, 3, 4, 5, 6]:
		_step_to(i)
		await _wait(0.9)
	_step_to(0)
	await _wait(0.9)
	# the action menu on the revolver
	_key("E: actions")
	s.menu = s._actions("revolver")
	s.menu_i = 0
	s._blip(1.1)
	s.grid.queue_redraw()
	await _wait(0.9)
	s.menu_i = 1
	s.grid.queue_redraw()
	await _wait(0.6)
	s.menu_i = 0
	s.grid.queue_redraw()
	await _wait(0.4)
	# reload: the cylinder fills
	_key("Reload")
	s.menu = []
	for n in [4, 5]:
		d.loaded = n
		d.inv["ammo"] = 7 - (n - 3)
		s._refresh()
		await _wait(0.6)
	s.say("Loaded 2. 5 / 5 in the cylinder.", Color(0.9, 0.9, 0.85), 2.5)
	await _wait(1.2)
	# combine: pick the batteries, a pulsing outline marks the first item
	_step_to(3)
	_key("E > Combine")
	s.pick = "batteries"
	s._refresh()
	s.say("Combine with... (choose another item, E)", Color(0.6, 0.78, 0.95), 2.5)
	await _wait(1.3)
	s.pick = ""
	_step_to(2)
	await _wait(0.8)
	# tabs
	_key("Q / R: tabs")
	for t in 3:
		s._switch(1)
		await _wait(1.3)
	s._switch(1)
	await _wait(1.0)
	_key("")
	await _wait(0.4)
	get_tree().quit()
