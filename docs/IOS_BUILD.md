# Сборка на iPhone без Xcode (GitHub Actions + Sideloadly)

Схема: `git push` → GitHub Actions на macOS-раннере (там Xcode уже есть) собирает
**неподписанный** `.ipa` → Sideloadly подписывает его бесплатным Apple ID и ставит на iPhone.

На этом маке Xcode не нужен. Деньги платить не нужно.

```
runner/
├── export_presets.cfg              пресет "iOS" (export_project_only=true, bundle id)
├── .github/workflows/ios.yml       сборка .ipa на macOS-раннере
└── docs/IOS_BUILD.md               эта инструкция
```

## 0. Что понадобится

- Аккаунт GitHub. Репозиторий лучше **публичный**: на публичных macOS-раннеры бесплатны без лимита;
  в приватном на Free-тарифе ~200 macOS-минут/мес (сборка ~5–8 мин).
- Компьютер для Sideloadly: этот мак или Windows (macOS 12.4 подходит, мак Intel — тоже).
- iPhone, кабель, Apple ID (бесплатный — обычный iCloud-аккаунт).
- Версия iOS на iPhone — 15.0 или новее (`application/min_ios_version`).

## 1. Залить проект на GitHub

Локальный репозиторий уже создан (`git init`, коммит `main`). Осталось завести репозиторий на GitHub
и запушить (создать пустой репозиторий на github.com, без README):

```bash
cd /Users/macbook/GodotProjects/runner
git branch -M main
git remote add origin https://github.com/<твой-ник>/zabeg.git
git push -u origin main
```

## 2. Запустить сборку

- Workflow запускается автоматически на **push в `main`** или вручную:
  GitHub → репозиторий → **Actions** → **iOS unsigned IPA** → **Run workflow**.
- Первый запуск: ~6–8 минут (скачиваются Godot 1.4 ГБ — потом это кэшируется, повторные ~3–5 минут:
  экспорт Godot → `xcodebuild` → упаковка `Payload/` в `.ipa`).
- В логе шага **Build unsigned app with Xcode** будет строка `xcodebuild -version` — версия Xcode, которой собрано.

## 3. Скачать `.ipa`

Внизу страницы запуска: **Artifacts** → `Zabeg-unsigned-ipa` → скачается zip,
внутри `Zabeg-unsigned.ipa`. Распаковать.

## 4. Установить через Sideloadly

Скачать Sideloadly с официального сайта `sideloadly.io`.

**Windows:** поставить iTunes с сайта Apple (не из Microsoft Store) и Apple Devices, подключить iPhone
кабелем, на телефоне нажать «Доверять компьютеру».

**macOS:** `Sideloadly.dmg`, положить в Applications, открыть; кабель, «Доверять».

Далее одинаково:

1. Перетащить `Zabeg-unsigned.ipa` в окно Sideloadly (или выбрать через значок Apple).
2. Устройство определится само; в поле **Apple ID** вписать бесплатный Apple ID, нажать **Start**.
3. Ввести пароль и код двухфакторной аутентификации (2FA), если попросит.
4. Дождаться `Done` (1–3 минуты).

Первый запуск на iPhone:

1. **Настройки → Основные → VPN и управляющие устройства → Разработчик приложения** (название Apple ID)
   → **Доверять**.
2. iOS 16+: включить **Настройки → Конфиденциальность и безопасность → Режим разработчика**,
   перезагрузить iPhone (иначе приложение не запустится / не установится).
3. Запустить **Забег** с домашнего экрана.

## 5. Ограничения бесплатного Apple ID

| Что | Сколько |
|---|---|
| Срок жизни подписи | **7 дней**, потом нужно переподписать тем же Sideloadly (данные приложения не стираются) |
| Приложений на устройстве | 3 |
| Новых App ID на аккаунт | 10 в неделю |
| Регистрация устройств | 1 новое устройство в неделю |

Автоматизация: **AltStore** (ставится через AltServer на компьютере) переподписывает приложения
по Wi-Fi, пока компьютер с AltServer в той же сети. Sideloadly тоже умеет повторную установку без кабеля.

## Если что-то не так

| Симптом | Решение |
|---|---|
| Sideloadly ругается на bundle identifier / App ID | Поменяй `application/bundle_identifier` в `export_presets.cfg` на уникальный, например `com.<твойник>.zabeg`; в Sideloadly можно включить замену Bundle ID |
| «Не удалось установить» на iPhone | iOS ≥ 15? Включён «Режим разработчика»? Профиль разработчика доверен? |
| `xcodebuild` упал в CI | Смотри лог шага «Build unsigned app with Xcode»; там же `xcodebuild -version` |
| Нет артефакта | Шаг «Upload IPA artifact» ищет `build/Zabeg-unsigned.ipa`; имя берётся из `IOS_SCHEME=Zabeg` и пути экспорта `build/ios/Zabeg.ipa` |
| Workflow не появился | Файл лежит в `.github/workflows/ios.yml`, пуш в ветку `main` |
| Хочется TestFlight / App Store / без 7-дневного лимита | Apple Developer Program ($99/год): сертификаты — в GitHub Secrets, `xcodebuild` подписывает и делает `exportArchive` |

## Что важно не сломать

- Имя Xcode-проекта и схемы (`Zabeg`) получается из последней части пути экспорта
  `build/ios/Zabeg.ipa`. Если переименуешь — обнови `IOS_SCHEME` в workflow.
- `export_project_only=true` в `export_presets.cfg` — Godot генерирует Xcode-проект,
  а не пытается сам собрать `.ipa`. `application/app_store_team_id="XXXXXXXXXX"` —
  заглушка для валидации Godot; при сборке без подписи не используется.
- `rendering/textures/vram_compression/import_etc2_astc=true` в `project.godot` обязателен —
  без него Godot отказывается экспортировать под iOS (см. `has_valid_project_configuration`).
- `application/bundle_identifier` = `com.godotprojects.zabeg`, отображаемое имя — «Забег»,
  `PRODUCT_NAME` — `Zabeg` (латиницей, чтобы CI не воевал с кириллицей в путях).

## Проверка экспорта без Xcode (на этом маке)

Godot 4.7.2 локально уже с `ios.zip`-шаблоном. Можно убедиться, что Xcode-проект генерируется:

```bash
cd /Users/macbook/GodotProjects/runner
mkdir -p /tmp/zabeg_ios
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . \
  --export-release "iOS" /tmp/zabeg_ios/Zabeg.ipa
ls /tmp/zabeg_ios          # Zabeg.xcodeproj, Zabeg/, Zabeg.pck, ...
```

Файлы лягут в каталог `/tmp/zabeg_ios/` с именем `Zabeg` из имени выходного файла.
Дальше `.app` собирается только `xcodebuild` — его на этом маке нет, этим и занимается CI.
