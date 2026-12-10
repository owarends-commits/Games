extends Control
## Groundwork test scene: proves the 320x240 PS1 pipeline (snap shader + post-process) renders.
## Run: godot --path . res://scenes/test/ps1_test.tscn

func _ready() -> void:
	LookPresets.apply(self, "crt_night")
