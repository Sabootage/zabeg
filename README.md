# Забег

Прототип мобильного эндлесс-раннера на Godot 4.7 (портрет 720×1280, `gl_compatibility`).

Бегун стоит на месте, мир едет мимо. Препятствия появляются процедурно,
скорость растёт, счёт — пройденное расстояние. Рекорд сохраняется в `user://save.cfg`.

## Управление

| Действие | Телефон | Десктоп |
|---|---|---|
| Прыжок (двойной) | тап или свайп вверх | ↑ / Пробел |
| Подкат | свайп вниз | ↓ |
| В воздухе «вниз» | быстрое падение | ↓ |

## Препятствия

- **low** (красное) — перепрыгнуть.
- **wide** (красное широкое) — перепрыгнуть, чуть шире.
- **high** (оранжевое, висит в воздухе) — проехать подкатом: под ним щель 64 px.

## Графика

Спрайты и фон отрендерены в Blender 3.6 (EEVEE, ортографическая камера, прозрачный фон)
процедурными скриптами из `art_src/`. Готовые PNG лежат в `art/`, в игре показываются
в 4 раза меньше (1 unit Blender = 1 px игры, `scale = 0.25`).

| Ассет | Файлы | Размер в игре |
|---|---|---|
| Бегун | `art/player/run_0..5.png`, `jump.png`, `slide_0..1.png` | кадр 104×104, `AnimatedSprite2D` |
| Препятствия | `art/obstacles/low.png`, `wide.png`, `high.png` | 76×76 / 152×152 / 96×96, `Sprite2D` |
| Луна | `art/env/moon.png` | окно 416×416, диск Ø260 |
| Дальний город | `art/env/skyline_far.png` | слой 1440×400, параллакс 0.05 |
| Ближний город | `art/env/skyline_near.png` | слой 1440×320, параллакс 0.14 |
| Дорога | `art/env/road_tile.png` | плитка 128×344, тайлится по X |

Палитра неоновая ночная: голубой костюм и циановый визор бегуна, коралловый шарф,
розово-красные барьеры, оранжевая подвесная завеса, жёлто-сиреневые окна на синих домах.
Коллизии и игровая логика от арта не зависят (прежние капсула 92/54 px и прямоугольники 48×64,
140×58, 48×72).

Перегенерировать арт: открыть Blender, в Scripting вставить и выполнить
`exec(open('/Users/macbook/GodotProjects/runner/art_src/<скрипт>.py').read())`
(`runner.py`, `obstacles.py`, `environment.py`). Скрипты очищают сцену Blender
(`wm.read_homefile(use_empty=True)`), рендерят PNG в `art/` и сохраняют `.blend` в `art_src/`.
Папка `art_src/` помечена `.gdignore`, чтобы Godot не импортировал `.blend`.

## Структура

```
project.godot
main.tscn                  — главная сцена: небо, луна, скайлайны, дорога, бегун, трек, UI
scenes/game/player.tscn    — CharacterBody2D + капсула + AnimatedSprite2D
scenes/game/obstacle.tscn  — Area2D + Sprite2D, текстуру и коллизию задаёт setup()
scripts/autoload/progress.gd — рекорд (autoload Progress)
scripts/game/game.gd       — состояния, счёт, свайпы/клавиатура, скорости фона
scripts/game/player.gd     — физика прыжка/подката/смерти, выбор анимации
scripts/game/obstacle.gd   — движение, спрайт и форма препятствия
scripts/game/track.gd      — спавн препятствий
scripts/game/road.gd       — тайлинг и прокрутка дороги
scripts/game/backdrop.gd   — бесшовная прокрутка слоёв города (параллакс)
art/, art_src/             — готовые PNG и скрипты Blender (+ .blend) для их генерации
```

## iOS-сборка без Xcode

`.ipa` собирается в GitHub Actions (macOS-раннер с предустановленным Xcode), подпись —
Sideloadly с бесплатным Apple ID. Пошагово: [docs/IOS_BUILD.md](docs/IOS_BUILD.md).

- `export_presets.cfg` — пресет `iOS` (bundle id `com.godotprojects.zabeg`, arm64, iOS 15+, только проект Xcode).
- `.github/workflows/ios.yml` — экспорт из Godot, `xcodebuild` без подписи, упаковка `Payload/` в `Zabeg-unsigned.ipa`.
- Требование экспорта: `rendering/textures/vram_compression/import_etc2_astc=true` в `project.godot` (уже включено).

## Запуск

Открыть `project.godot` в Godot 4.7 или из терминала:

```
/Applications/Godot.app/Contents/MacOS/Godot --path /Users/macbook/GodotProjects/runner
```
