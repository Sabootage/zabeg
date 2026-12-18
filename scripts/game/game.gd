extends Node2D
## Сцена игры: состояние забега, счёт, ввод со свайпов и клавиатуры.

const START_SPEED := 520.0
const SPEED_GROWTH := 12.0
const MAX_SPEED := 1500.0
const PIXELS_PER_POINT := 24.0
## Фон в меню медленно едет (аттракт-режим), пока бегун разминается.
const MENU_SPEED := 140.0

var speed := START_SPEED
var distance := 0.0
var score := 0
var running := false

var touch_start := Vector2.ZERO
var swipe := Vector2.ZERO
var swipe_used := false

@onready var player: Player = $World/Player
@onready var track: Track = $World/Track
@onready var road: Road = $World/Road
@onready var backdrop_far: Backdrop = $World/BackdropFar
@onready var backdrop_near: Backdrop = $World/BackdropNear
@onready var hud: Control = $UI/HUD
@onready var menu: Control = $UI/Menu
@onready var game_over: Control = $UI/GameOver
@onready var score_label: Label = $UI/HUD/Score
@onready var best_label: Label = $UI/HUD/Best
@onready var menu_best: Label = $UI/Menu/Best
@onready var result_label: Label = $UI/GameOver/Result
@onready var record_label: Label = $UI/GameOver/Record


func _ready() -> void:
	randomize()
	# HUD не должен перехватывать касания: свайпы ловит _unhandled_input.
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for child in hud.get_children():
		if child is Control:
			child.mouse_filter = Control.MOUSE_FILTER_IGNORE
	player.hit.connect(_on_player_hit)
	track.hit.connect(_on_player_hit)
	show_menu()


func show_menu() -> void:
	running = false
	menu.visible = true
	hud.visible = false
	game_over.visible = false
	player.reset()
	_set_scroll_speed(MENU_SPEED)
	best_label.text = "Рекорд: %d" % Progress.best_score
	menu_best.text = "Рекорд: %d" % Progress.best_score


func start_run() -> void:
	speed = START_SPEED
	distance = 0.0
	score = 0
	running = true
	menu.visible = false
	game_over.visible = false
	hud.visible = true
	best_label.text = "Рекорд: %d" % Progress.best_score
	player.reset()
	track.reset()
	_set_scroll_speed(speed)
	_update_score()


func _process(delta: float) -> void:
	if not running:
		return
	speed = minf(speed + SPEED_GROWTH * delta, MAX_SPEED)
	distance += speed * delta
	track.speed = speed
	_set_scroll_speed(speed)
	var value := int(distance / PIXELS_PER_POINT)
	if value != score:
		score = value
		_update_score()


func _set_scroll_speed(value: float) -> void:
	road.speed = value
	backdrop_far.speed = value
	backdrop_near.speed = value


func _update_score() -> void:
	score_label.text = str(score)


func _on_player_hit() -> void:
	if not running:
		return
	running = false
	track.stop()
	_set_scroll_speed(0.0)
	player.die()
	var record := Progress.submit_score(score)
	result_label.text = str(score)
	record_label.text = "Новый рекорд!" if record else "Рекорд: %d" % Progress.best_score
	game_over.visible = true
	hud.visible = false


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			touch_start = event.position
			swipe = Vector2.ZERO
			swipe_used = false
		elif not swipe_used and event.position.distance_to(touch_start) < 40.0:
			_do_jump()
	elif event is InputEventScreenDrag:
		if swipe_used:
			return
		swipe += event.relative
		if swipe.y < -80.0:
			swipe_used = true
			_do_jump()
		elif swipe.y > 80.0:
			swipe_used = true
			_do_slide()
	elif event.is_action_pressed("ui_up") or event.is_action_pressed("ui_accept"):
		_do_jump()
	elif event.is_action_pressed("ui_down"):
		_do_slide()


func _do_jump() -> void:
	if running:
		player.jump()


func _do_slide() -> void:
	if running:
		player.slide()
