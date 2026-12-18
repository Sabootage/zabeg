class_name Obstacle
extends Area2D
## Препятствие: "low"/"wide" — перепрыгнуть, "high" — подкат.
## Спрайты отрендерены в Blender (art_src/obstacles.py) с прозрачным фоном.
## Окно рендера у каждого вида своё (span x span вокруг (0, cz)); Sprite2D
## масштабирован в 0.25 и якорится верхним левым углом, коллизия — прежняя.

const INFO := {
	"low": {
		"texture": preload("res://art/obstacles/low.png"),
		"span": 76.0, "cz": 32.0, "size": Vector2(48.0, 64.0), "cy": -32.0,
	},
	"wide": {
		"texture": preload("res://art/obstacles/wide.png"),
		"span": 152.0, "cz": 26.0, "size": Vector2(140.0, 58.0), "cy": -29.0,
	},
	"high": {
		# Висит в воздухе: под ним остаётся щель 64 px под подкат.
		"texture": preload("res://art/obstacles/high.png"),
		"span": 96.0, "cz": 102.0, "size": Vector2(48.0, 72.0), "cy": -100.0,
	},
}

var speed := 520.0


func setup(kind: String, run_speed: float) -> void:
	speed = run_speed
	var info: Dictionary = INFO.get(kind, INFO["low"])
	var shape := $Shape as CollisionShape2D
	var body := $Body as Sprite2D

	body.texture = info["texture"]
	body.position = Vector2(-info["span"] * 0.5, -(info["cz"] + info["span"] * 0.5))

	var rect := RectangleShape2D.new()
	rect.size = info["size"]
	shape.shape = rect
	shape.position = Vector2(0.0, info["cy"])


func _process(delta: float) -> void:
	position.x -= speed * delta
	if position.x < -200.0:
		queue_free()
