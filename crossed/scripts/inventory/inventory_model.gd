class_name InventoryModel
extends RefCounted
## The backpack's rules, from the browser prototype (tools/inventory_prototype): a grid with shaped items,
## stacks and swaps, a crafting mat with no storage, and a keepsake collection with no limit.
## Everything adjustable is in data/inventory/backpack_inventory.json.
## An item in the grid: {uid, id, qty, x, y, rot, loaded?, charge?}. rot is quarter turns clockwise.

signal changed

const PATH := "res://data/inventory/backpack_inventory.json"

var cfg: Dictionary = {}
var cols := 6
var rows := 5
var locked := 1
var items: Array = []
var next_uid := 1
var cond := 1
var chapter := 1
var eq := {"weapon": -1, "light": -1}
var sides: Array = [{}, {}]       # the left and right side straps: one long item each, or {}
var mat: Dictionary = {}          # id -> qty laid on the crafting mat
var found: Array = []             # keepsake ids
var fresh: Dictionary = {}        # keepsake ids not looked at yet

func _init() -> void:
	var f := FileAccess.open(PATH, FileAccess.READ)
	if f: cfg = JSON.parse_string(f.get_as_text())
	cols = int(cfg["grid"]["cols"])
	rows = int(cfg["grid"]["rows"])
	chapter = int(cfg.get("startChapter", 0))
	reset()

func reset() -> void:
	items.clear()
	sides = [{}, {}]
	next_uid = 1
	cond = int(cfg["condition"]["start"])
	locked = int(cfg["grid"]["lockedRows"])
	eq = {"weapon": -1, "light": -1}
	mat.clear()
	found = cfg["archiveStart"].duplicate()
	fresh.clear()
	for s in cfg["start"]:
		add(s[0], int(s[1]), s[2] if s.size() > 2 else {})
	changed.emit()

# ------------------------------------------------------------------ item data
func D(id: String) -> Dictionary: return cfg["items"].get(id, cfg.get("pills", {}).get(id, {}))

# ------------------------------------------------------------------ the pill bottle
## Loose pills never take grid space: they go into the pill bottle, up to cfg.bottleCap in all.
func is_pill(id: String) -> bool: return cfg.get("pills", {}).has(id)

func bottle() -> Dictionary:
	for it in items:
		if it["id"] == "medicine": return it
	return {}

func pill_total() -> int:
	var b := bottle()
	var n := 0
	for k in b.get("pills", {}): n += int(b["pills"][k])
	return n

## Puts pills in the bottle; returns how many would not go in (no bottle, or it is full).
func add_pills(id: String, qty: int) -> int:
	var b := bottle()
	if b.is_empty(): return qty
	if not b.has("pills"): b["pills"] = {}
	var n := mini(qty, int(cfg.get("bottleCap", 12)) - pill_total())
	if n <= 0: return qty
	b["pills"][id] = int(b["pills"].get(id, 0)) + n
	changed.emit()
	return qty - n

func take_pill(id: String) -> bool:
	var b := bottle()
	if int(b.get("pills", {}).get(id, 0)) <= 0: return false
	b["pills"][id] -= 1
	if b["pills"][id] <= 0: b["pills"].erase(id)
	changed.emit()
	return true
func cap(id: String) -> int: return int(D(id).get("cap", 1))
func item_name(id: String) -> String: return D(id).get("name", id)
func is_side(id: String) -> bool: return bool(D(id).get("side", false))
func side_of(it: Dictionary) -> int: return sides.find(it) if not it.is_empty() else -1
func all_items() -> Array:
	var a := items.duplicate()
	for s in sides:
		if not s.is_empty(): a.append(s)
	return a
func by_uid(uid: int) -> Dictionary:
	for it in all_items():
		if it["uid"] == uid: return it
	return {}

func shape(id: String, rot: int) -> Array:
	var cells: Array = []
	for c in D(id).get("shape", [[0, 0]]): cells.append(Vector2i(int(c[0]), int(c[1])))
	for r in posmod(rot, 4):
		var out: Array = []
		for c in cells: out.append(Vector2i(-c.y, c.x))
		cells = out
	var mn := Vector2i(999, 999)
	for c in cells: mn = Vector2i(mini(mn.x, c.x), mini(mn.y, c.y))
	var res: Array = []
	for c in cells: res.append(c - mn)
	return res

func footprint(id: String, rot: int) -> Vector2i:
	var mx := Vector2i.ZERO
	for c in shape(id, rot): mx = Vector2i(maxi(mx.x, c.x), maxi(mx.y, c.y))
	return mx + Vector2i.ONE

func distinct_rots(id: String) -> int:
	var seen := {}
	for r in 4: seen[str(shape(id, r))] = true
	return seen.size()

# ------------------------------------------------------------------ the grid
func usable_rows() -> int: return rows - locked
func total_cells() -> int: return cols * usable_rows()
func used_cells() -> int:
	var n := 0
	for it in items: n += shape(it["id"], it["rot"]).size()
	return n

func cells_of(it: Dictionary, x := -999, y := -999, rot := -1) -> Array:
	var px: int = it["x"] if x == -999 else x
	var py: int = it["y"] if y == -999 else y
	var r: int = it["rot"] if rot < 0 else rot
	var out: Array = []
	for c in shape(it["id"], r): out.append(Vector2i(px, py) + c)
	return out

func in_bounds(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < cols and c.y < usable_rows()

func occupant(c: Vector2i, ignore_uid := -1) -> Dictionary:
	for it in items:
		if it["uid"] == ignore_uid: continue
		if c in cells_of(it): return it
	return {}

## What dropping `carry` (an item dictionary, not in the grid) at x, y with rotation rot would do:
## {"kind": "place" | "stack" | "swap" | "no", "target": item}
func evaluate(carry: Dictionary, x: int, y: int, rot: int) -> Dictionary:
	var hit := {}
	for c in cells_of(carry, x, y, rot):
		if not in_bounds(c): return {"kind": "no"}
		var o := occupant(c, carry.get("uid", -1))
		if not o.is_empty(): hit[o["uid"]] = o
	if hit.is_empty(): return {"kind": "place"}
	if hit.size() > 1: return {"kind": "no"}
	var t: Dictionary = hit.values()[0]
	if t["id"] == carry["id"] and cap(t["id"]) > 1 and t["qty"] < cap(t["id"]): return {"kind": "stack", "target": t}
	return {"kind": "swap", "target": t}

func find_spot(id: String, prefer_rot := 0) -> Dictionary:
	var probe := {"id": id, "uid": -2}
	for dr in 4:
		var r := (prefer_rot + dr) % 4
		for y in usable_rows():
			for x in cols:
				if evaluate(probe, x, y, r)["kind"] == "place": return {"x": x, "y": y, "rot": r}
	return {}

## Adds qty of id: tops up stacks first, then new stacks in free space. Returns how many didn't fit.
func add(id: String, qty: int, extra: Dictionary = {}) -> int:
	if is_pill(id): return add_pills(id, qty)
	if is_side(id):
		# too long for the pocket: strapped to a free side of the bag, one each
		var left_s := qty
		for k in sides.size():
			if left_s <= 0: break
			if sides[k].is_empty():
				var it := {"uid": next_uid, "id": id, "qty": 1}
				for e in extra: it[e] = extra[e]
				next_uid += 1
				sides[k] = it
				left_s -= 1
		changed.emit()
		return left_s
	var left := qty
	for it in items:
		if left <= 0: break
		if it["id"] == id and it["qty"] < cap(id):
			var n := mini(left, cap(id) - it["qty"])
			it["qty"] += n
			left -= n
	while left > 0:
		var spot := find_spot(id)
		if spot.is_empty(): break
		var n := mini(left, cap(id))
		var it := {"uid": next_uid, "id": id, "qty": n, "x": spot["x"], "y": spot["y"], "rot": spot["rot"]}
		for k in extra: it[k] = extra[k].duplicate(true) if extra[k] is Dictionary else extra[k]
		next_uid += 1
		items.append(it)
		left -= n
	changed.emit()
	return left

func count(id: String) -> int:
	if is_pill(id): return int(bottle().get("pills", {}).get(id, 0))
	var n := 0
	for it in all_items():
		if it["id"] == id: n += it["qty"]
	return n

func take(id: String, n: int) -> void:
	var stacks: Array = all_items().filter(func(i): return i["id"] == id)
	stacks.sort_custom(func(a, b): return a["qty"] < b["qty"])
	for it in stacks:
		if n <= 0: break
		var k := mini(n, it["qty"])
		it["qty"] -= k
		n -= k
		if it["qty"] <= 0: remove(it)
	changed.emit()

func remove(it: Dictionary) -> void:
	var si := side_of(it)
	if si >= 0: sides[si] = {}
	items.erase(it)
	for k in eq:
		if eq[k] == it["uid"]: eq[k] = -1

# ------------------------------------------------------------------ crafting
func recipe_match() -> Dictionary:
	for r in cfg["recipes"]:
		var want: Dictionary = r["in"]
		if want.size() != mat.size(): continue
		var ok := true
		for k in want:
			if int(mat.get(k, 0)) != int(want[k]): ok = false
		if ok: return r
	return {}

## Combines what is on the mat. Returns "" when it worked, else why not.
func craft() -> String:
	var r := recipe_match()
	if r.is_empty(): return "Those don't go together."
	var out: Dictionary = r["out"]
	var oid: String = out["id"]
	# the result needs room once the parts are gone: try it on a copy
	var keep := items.duplicate(true)
	var keep_s := sides.duplicate(true)
	for k in r["in"]: take(k, int(r["in"][k]))
	var extra := {}
	if out.has("charge"): extra["charge"] = out["charge"]
	if add(oid, int(out.get("qty", 1)), extra) > 0:
		items = keep
		sides = keep_s
		changed.emit()
		return "No room in Supplies for the %s. Nothing was used." % item_name(oid)
	mat.clear()
	changed.emit()
	return ""

# ------------------------------------------------------------------ keepsakes
func archive_entry(id: String) -> Dictionary:
	for a in cfg["archive"]:
		if a["id"] == id: return a
	return {}

func find_next_keepsake() -> String:
	for a in cfg["archive"]:
		if not a["id"] in found:
			found.append(a["id"])
			fresh[a["id"]] = true
			changed.emit()
			return a["id"]
	return ""

## Swaps what is strapped on the two sides (either may be empty).
func swap_sides() -> void:
	sides = [sides[1], sides[0]]
	changed.emit()
