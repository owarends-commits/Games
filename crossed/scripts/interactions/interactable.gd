class_name Interactable
extends StaticBody3D
## Something the player can look at and press E on. The player's ray finds the body, so keep a collision shape on it.

signal interacted(player: Node3D)

@export var prompt := "Use"
@export var enabled := true

func get_prompt() -> String:
	return prompt

func can_interact() -> bool:
	return enabled

func interact(player: Node3D) -> void:
	interacted.emit(player)
