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

## Структура

```
project.godot
main.tscn                  — главная сцена: небо, пол, бегун, трек, UI
scenes/game/player.tscn    — CharacterBody2D + капсула + ColorRect
scenes/game/obstacle.tscn  — Area2D, размеры задаёт setup()
scripts/autoload/progress.gd — рекорд (autoload Progress)
scripts/game/game.gd       — состояния, счёт, свайпы/клавиатура
scripts/game/player.gd     — физика прыжка/подката/смерти
scripts/game/obstacle.gd   — движение и форма препятствия
scripts/game/track.gd      — спавн препятствий и разметка
```

Вся графика пока — `ColorRect` и градиент, без внешних ассетов.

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
