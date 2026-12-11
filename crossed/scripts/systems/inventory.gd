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
