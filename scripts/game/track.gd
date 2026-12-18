class_name Track
extends Node2D
## Процедурная генерация: препятствия едут справа налево, разметка — фон.

signal hit

const OBSTACLE := preload("res://scenes/game/obstacle.tscn")
const GROUND_Y := 940.0
const SPAWN_X := 800.0
const DASH_COUNT := 10
const DASH_STEP := 160.0

var speed := 520.0
var running := false
var travelled := 0.0
var next_gap := 620.0

var dashes: Array[ColorRect] = []


func _ready() -> void:
	for i in DASH_COUNT:
		var dash := ColorRect.new()
		dash.size = Vector2(56.0, 6.0)
		dash.position = Vector2(i * DASH_STEP, GROUND_Y + 28.0)
		dash.color = Color(1.0, 1.0, 1.0, 0.10)
		add_child(dash)
		dashes.append(dash)


func reset() -> void:
	for child in get_children():
		if child is Obstacle:
			child.queue_free()
	travelled = 0.0
	next_gap = 700.0
	running = true


func stop() -> void:
	running = false


func _process(delta: float) -> void:
	for dash in dashes:
		dash.position.x -= speed * 0.45 * delta
		if dash.position.x < -DASH_STEP:
			dash.position.x += DASH_STEP * DASH_COUNT

	if not running:
		return
	travelled += speed * delta
	if travelled >= next_gap:
		travelled = 0.0
		# Чем быстрее бег, тем плотнее стоят препятствия по времени,
		# но расстояние между ними не опускается ниже ~380 px.
		next_gap = randf_range(380.0, 660.0)
		_spawn()


func _spawn() -> void:
	var obstacle := OBSTACLE.instantiate() as Obstacle
	obstacle.position = Vector2(SPAWN_X, GROUND_Y)
	obstacle.body_entered.connect(_on_obstacle_body_entered)
	add_child(obstacle)
	obstacle.setup(_pick_kind(), speed)


func _pick_kind() -> String:
	var roll := randf()
	if roll < 0.45:
		return "low"
	if roll < 0.75:
		return "high"
	return "wide"


func _on_obstacle_body_entered(body: Node2D) -> void:
	if body is Player:
		hit.emit()
