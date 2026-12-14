extends Node
## Screenshots of the items screen with a sample inventory, no level needed:
##   xvfb-run -a godot --path . --rendering-driver opengl3 res://tests/ui/items_screen_shots.tscn -- out=<dir>
## A stand-in director carries the inventory; the screen is the real ItemsScreen.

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
		"dish_rag": ["Dish Rag", "A dish rag from the kitchen.", "item_rag"],
		"alcohol": ["Rubbing Alcohol", "Half a bottle. Stings like hell.", "item_alcohol"],
		"bandage": ["Bandage", "A rag soaked in rubbing alcohol.", "item_bandage"],
		"quetiapine": ["Quetiapine", "A pharmacy bottle of quetiapine tablets. Prescription only.", "item_medicine"],
		"quetiapine_tab": ["Quetiapine Tablets", "Small, flat, round yellow tablets, stamped 261.", "item_medicine"],
		"uncle_elis": ["Uncle Eli's Feel-Goods", "A bottle from Uncle Eli. A back-alley treatment for those unlucky enough to need it.", "item_medicine"],
		"uncle_elis_capsule": ["Uncle Eli's Capsules", "Small white capsules, no markings.", "item_medicine"],
		"beatemups_pill": ["Beat-em'-up Pill", "One huge red capsule with a lightning bolt on it. It looks like it came from a gas station.", "item_medicine"],
		"beatemups": ["Beat-em'-ups", "A small, old-fashioned box of strength tablets. The box promises a lot.", "item_medicine"],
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
	var inv := {"revolver": 1, "ammo": 7, "flashlight": 1, "batteries": 1, "battery_half": 1, "medicine": 2, "rosary": 1, "roses_ring": 1, "dish_rag": 1, "alcohol": 1, "bandage": 1, "beatemups": 1, "beatemups_pill": 1, "quetiapine": 1, "quetiapine_tab": 1, "uncle_elis": 1, "uncle_elis_capsule": 1}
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

var out := "user://shots"

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="): out = a.substr(4)
	DirAccess.make_dir_recursive_absolute(out)
	_run.call_deferred()

func _shot(name: String) -> void:
	for i in 8: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))
	print("shot ", name)

func _run() -> void:
	var d := FakeDirector.new()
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
	var s := ItemsScreen.new(d)
	holder.add_child(s)
	await _shot("items_revolver")
	s.cursor = 2; s._refresh()
	await _shot("items_flashlight")
	s._switch(1)
	await _shot("keys")
	s._switch(1)
	await _shot("files")
	s._switch(1)
	await _shot("valuables")
	s._switch(1)
	for k in ["dish_rag", "alcohol", "bandage", "beatemups", "beatemups_pill", "quetiapine", "quetiapine_tab", "uncle_elis", "uncle_elis_capsule"]:
		var r: Array = s.rows()
		for i in r.size():
			if r[i][0] == k: s.cursor = i
		s._refresh()
		for i in 70: await get_tree().process_frame     # the icon renders a moment after the screen opens
		await _shot("items_" + k)
	get_tree().quit()
