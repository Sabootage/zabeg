class_name Player
extends CharacterBody2D
## Бегун: двойной прыжок и подкат. Стоит на месте, мир едет мимо него.

signal hit

const GRAVITY := 2800.0
const JUMP_VELOCITY := -1180.0
const AIR_JUMP_VELOCITY := -980.0
const SLIDE_TIME := 0.55
const STAND_HEIGHT := 92.0
const SLIDE_HEIGHT := 54.0

var dead := false
var jumps_left := 2
var slide_time := 0.0

@onready var shape: CollisionShape2D = $Shape
@onready var body: ColorRect = $Body
@onready var eye: ColorRect = $Eye


func _ready() -> void:
	# Свой экземпляр формы, чтобы подкат не менял сцену-источник.
	shape.shape = shape.shape.duplicate()


func _physics_process(delta: float) -> void:
	if dead:
		return
	velocity.y += GRAVITY * delta
	move_and_slide()
	if is_on_floor():
		jumps_left = 2
	if slide_time > 0.0:
		slide_time -= delta
		if slide_time <= 0.0:
			_set_height(STAND_HEIGHT)


func reset() -> void:
	dead = false
	jumps_left = 2
	slide_time = 0.0
	velocity = Vector2.ZERO
	position = Vector2(180.0, 940.0)
	modulate = Color.WHITE
	rotation = 0.0
	_set_height(STAND_HEIGHT)


func jump() -> void:
	if dead or jumps_left <= 0:
		return
	if slide_time > 0.0:
		slide_time = 0.0
		_set_height(STAND_HEIGHT)
	velocity.y = JUMP_VELOCITY if jumps_left == 2 else AIR_JUMP_VELOCITY
	jumps_left -= 1


func slide() -> void:
	if dead:
		return
	if not is_on_floor():
		# В воздухе подкат становится быстрым падением.
		velocity.y = maxf(velocity.y, 900.0)
		return
	slide_time = SLIDE_TIME
	_set_height(SLIDE_HEIGHT)


func die() -> void:
	dead = true
	slide_time = 0.0
	_set_height(STAND_HEIGHT)
	modulate = Color(1.0, 0.45, 0.45)
	rotation = -0.35


func _set_height(height: float) -> void:
	var capsule := shape.shape as CapsuleShape2D
	capsule.height = height
	shape.position.y = -height * 0.5
	body.offset_top = -height
	eye.visible = height > 70.0
