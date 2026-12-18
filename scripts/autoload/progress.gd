extends Node
## Рекорд между запусками. Хранится в user://save.cfg.

const SAVE_PATH := "user://save.cfg"

var best_score := 0


func _ready() -> void:
	load_data()


func load_data() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SAVE_PATH) == OK:
		best_score = int(cfg.get_value("run", "best_score", 0))


func submit_score(value: int) -> bool:
	## Возвращает true, если рекорд побит (и сохранён).
	if value <= best_score:
		return false
	best_score = value
	var cfg := ConfigFile.new()
	cfg.set_value("run", "best_score", best_score)
	cfg.save(SAVE_PATH)
	return true
