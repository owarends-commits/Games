extends Node
## Autoload. What Norah is carrying: item key -> count. Item data (names, models) comes from ItemModels.

signal changed

var items := {}

func add(key: String, n := 1) -> void:
	items[key] = int(items.get(key, 0)) + n
	changed.emit()

func remove(key: String, n := 1) -> bool:
	if count(key) < n:
		return false
	items[key] = count(key) - n
	if items[key] <= 0:
		items.erase(key)
	changed.emit()
	return true

func count(key: String) -> int:
	return int(items.get(key, 0))

func has(key: String) -> bool:
	return count(key) > 0

func display_name(key: String) -> String:
	return str(ItemModels.info(key).get("name", key))

## Using an item from the items screen. Returns the message to show. Item effects live here until A5 adds
## weapons: medicine heals; the rest can only be examined for now.
const HEAL := {"medicine": 25.0}

func use(key: String) -> String:
	if not has(key):
		return ""
	if HEAL.has(key):
		var players := get_tree().get_nodes_in_group("player")
		if players.is_empty():
			return "No one to use it on."
		var p: Player = players[0]
		if p.health >= p.max_health:
			return "You don't need that now."
		p.heal(HEAL[key])
		remove(key)
		AudioDirector.play("heal")
		return "You feel a little better."
	return "You can't use that here."
