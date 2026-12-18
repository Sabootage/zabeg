class_name Backdrop
extends Node2D
## Бесшовно прокручивающийся слой фона: две копии TextureRect в ряд.
## Скорость задаёт game.gd (скорость мира), слой домножает её на parallax.

@export var layer_width := 1440.0
@export var parallax := 0.1

var speed := 0.0
var scroll := 0.0

@onready var first: TextureRect = $First
var second: TextureRect


func _ready() -> void:
	# Вторая копия слоя — встык справа; при сдвиге на layer_width картинка совпадает.
	second = first.duplicate() as TextureRect
	add_child(second)
	_apply()


func _process(delta: float) -> void:
	if speed <= 0.0:
		return
	scroll = fposmod(scroll + speed * parallax * delta, layer_width)
	_apply()


func _apply() -> void:
	first.position.x = -scroll
	second.position.x = layer_width - scroll
