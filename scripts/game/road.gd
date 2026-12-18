class_name Road
extends Node2D
## Дорога: плитка road_tile.png (128x344 px) тайлится по X и едет навстречу бегуну.
## Текстура отрендерена в Blender (art_src/environment.py); верх плитки — край дороги.

const TEXTURE := preload("res://art/env/road_tile.png")
const TILE_WIDTH := 128.0
const TILE_SCALE := 0.25
const TILES := 7  # 7 * 128 = 896 px — хватает на экран 720 px с запасом на сдвиг

var speed := 0.0
var scroll := 0.0

var tiles: Array[Sprite2D] = []


func _ready() -> void:
	for i in TILES:
		var tile := Sprite2D.new()
		tile.texture = TEXTURE
		tile.centered = false
		tile.scale = Vector2(TILE_SCALE, TILE_SCALE)
		add_child(tile)
		tiles.append(tile)
	_layout()


func _process(delta: float) -> void:
	if speed <= 0.0:
		return
	scroll = fposmod(scroll + speed * delta, TILE_WIDTH)
	_layout()


func _layout() -> void:
	for i in tiles.size():
		tiles[i].position.x = i * TILE_WIDTH - scroll
