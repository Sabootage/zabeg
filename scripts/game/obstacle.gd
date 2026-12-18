class_name Obstacle
extends Area2D
## Препятствие: "low"/"wide" — перепрыгнуть, "high" — подкат.

var speed := 520.0


func setup(kind: String, run_speed: float) -> void:
	speed = run_speed
	var shape := $Shape as CollisionShape2D
	var body := $Body as ColorRect

	match kind:
		"high":
			# Висит в воздухе: под ним остаётся щель 64 px под подкат.
			body.offset_left = -24.0
			body.offset_right = 24.0
			body.offset_top = -136.0
			body.offset_bottom = -64.0
			body.color = Color(0.95, 0.62, 0.28, 1.0)
		"wide":
			body.offset_left = -70.0
			body.offset_right = 70.0
			body.offset_top = -58.0
			body.offset_bottom = 0.0
			body.color = Color(0.85, 0.32, 0.42, 1.0)
		_:
			body.offset_left = -24.0
			body.offset_right = 24.0
			body.offset_top = -64.0
			body.offset_bottom = 0.0
			body.color = Color(0.85, 0.32, 0.42, 1.0)

	var rect := RectangleShape2D.new()
	rect.size = Vector2(body.offset_right - body.offset_left, body.offset_bottom - body.offset_top)
	shape.shape = rect
	shape.position = Vector2(0.0, (body.offset_top + body.offset_bottom) * 0.5)


func _process(delta: float) -> void:
	position.x -= speed * delta
	if position.x < -200.0:
		queue_free()
