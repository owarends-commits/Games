class_name Searchable
extends Interactable
## A drawer, counter or wardrobe. The first search hands over `contents`: item keys from items.json,
## each with an optional count ("ammo:5").

@export var contents: Array[String] = []
@export var empty_text := "Nothing here."
var searched := false

func _init() -> void:
	prompt = "Search"

func interact(player: Node3D) -> void:
	if searched or contents.is_empty():
		HUD.toast(empty_text)
	else:
		for entry in contents:
			var k := entry.get_slice(":", 0)
			var n := int(entry.get_slice(":", 1)) if entry.contains(":") else 1
			Inventory.add(k, n)
			HUD.toast("Found: %s%s" % [Inventory.display_name(k), (" x%d" % n) if n > 1 else ""])
		AudioDirector.play("pickup")
	searched = true
	prompt = "Searched"
	super.interact(player)
