class_name Searchable
extends Interactable
## A drawer, counter or wardrobe. The first search hands over `contents` (item keys from items.json).

@export var contents: Array[String] = []
@export var empty_text := "Nothing here."
var searched := false

func _init() -> void:
	prompt = "Search"

func interact(player: Node3D) -> void:
	if searched or contents.is_empty():
		HUD.toast(empty_text)
	else:
		for k in contents:
			Inventory.add(k)
			HUD.toast("Found: " + Inventory.display_name(k))
	searched = true
	prompt = "Searched"
	super.interact(player)
