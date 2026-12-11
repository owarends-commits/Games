#!/usr/bin/env python3
"""Write docs/project/items_v2/README.md: every v2 item model with its file, budget, size, materials, examine points and notes.
Run after tools/build_items_v2.py."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db = json.load(open(os.path.join(ROOT, "data", "items", "items_v2.json")))
G = {"weapons": "Weapons", "essentials": "Essential items", "story": "Story items"}
out = ["# v2 item models", "",
       "Real low-poly 3D meshes for the items Norah finds, built by `tools/build_items_v2.py` (shapes in `tools/propkit.py`).",
       "Rebuild with `python3 tools/build_items_v2.py [weapons|essentials|story]`, then `python3 tools/write_items_v2_catalog.py`, then Godot `--import`.", "",
       "- **In the game:** `ItemModels.USE_V2` in `scripts/items/item_models.gd`. A v2 model with `replaces` stands in for that v1 item; set it false to get the Item Modeler models back.",
       "- **Conventions:** metres, +Y up, long items along X with the front toward -X, models centred. PS1 item shader; 32-64 px textures with nearest filtering.",
       "- **Files:** models `assets/meshes/items_v2/<key>.glb`, new textures `assets/textures/items_v2/`, data `data/items/items_v2.json`, previews here (`<key>.png`, `sheet_<group>.png`).",
       "- **Overrides** (ItemModels.build(key, {\"Part\": {\"tex\": t}})): `Print` (photo, frames), `Page` / `Page right` (notebook), `Note` (notes), `Cover` / `Strap` (journal).", ""]
for g, title in G.items():
    items = [v for v in db["items"].values() if v.get("group") == g]
    out += ["## %s" % title, "", "![%s](sheet_%s.png)" % (title, g), "",
            "| Key | Name | Replaces | Tris | Parts | Size (cm) | Status |", "|---|---|---|---|---|---|---|"]
    for v in items:
        out.append("| `%s` | %s | %s | %d | %d | %s | %s |" % (v["key"], v["name"], "`%s`" % v["replaces"] if v.get("replaces") else "(new)",
                   v["tris"], v["parts"], " x ".join("%g" % c for c in v["size_cm"]), "in the game" if v.get("replaces") else "not placed yet"))
    out.append("")
    for v in items:
        out += ["### %s (`%s`)" % (v["name"], v["key"]), "", "![](%s.png)" % v["key"], "",
                "- **Model:** `%s`" % v["glb"].replace("res://", ""),
                "- **Description:** %s" % v["desc"],
                "- **Materials:** %s" % ", ".join(v["materials"])]
        if v.get("textures"): out.append("- **Textures:** %s" % ", ".join("`%s`" % t.replace("res://", "") for t in v["textures"]))
        for p in v.get("pins", []): out.append("- **Examine (%s):** %s" % (p["part"], p["text"]))
        if v.get("note"): out.append("- **Note:** %s" % v["note"])
        out.append("")
open(os.path.join(ROOT, "docs", "project", "items_v2", "README.md"), "w").write("\n".join(out))
print("wrote docs/project/items_v2/README.md,", len(db["items"]), "items")
