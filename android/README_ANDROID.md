# Heroes of Envel — Android и Android TV

Игра полностью адаптирована под **Android (телефоны/планшеты)** и **Android TV / Google TV**:

## Что уже встроено в игру
- **Автоопределение платформы** (`IS_ANDROID`, `IS_ANDROID_TV`):
  - На **телефонах и планшетах** в бою автоматически появляется полупрозрачный сенсорный геймпад (`◄ ► ▼ БЕГ`, `УДАР`, `ПРЫЖ`, `НАВ`, `Q`, `E`, `C`, `КАП`, `||`), а меню и мини-камеры работают по тапу.
  - На **Android TV** (и при подключении Bluetooth/USB геймпада) сенсорные кнопки автоматически скрываются — управление идёт через геймпад (Xbox / DualSense / Switch / любой Android-геймпад) и пульт ТВ (`D-Pad`, `OK`, кнопка `Назад`).
- **Встроенные кириллические шрифты** (`assets/fonts/envel_regular.ttf` и `envel_bold.ttf`) — весь русский текст на Android отображается чётко.
- **Автосохранение и пауза** при сворачивании приложения (`ANDROID_PRIVATE/save_data/`).
- **Баннер для главного экрана Android TV** (`assets/android/tv_banner.png`, 320×180, `LEANBACK_LAUNCHER`).

## Как собрать готовый `.apk` (2 простых способа)

Сборка Android `.apk` для Python/`pygame-ce` требует Linux (`buildozer` + Android NDK/SDK), поэтому на Windows есть два варианта:

### Способ 1 — В 1 клик через GitHub Actions (без установки Linux)
1. Залейте папку проекта в любой репозиторий на GitHub (можно приватный).
2. Откройте вкладку **Actions -> Build Android & Android TV APK -> Run workflow**.
3. Через ~10 минут скачайте готовый универсальный `.apk` из раздела **Artifacts**.

### Способ 2 — Локально через WSL Ubuntu на Windows
1. Установите WSL в PowerShell (от администратора): `wsl --install -d Ubuntu` и перезагрузите ПК.
2. В окне Ubuntu перейдите в папку игры и запустите:
   ```bash
   bash android/build_apk_wsl.sh
   ```
3. Готовый файл появится в папке `bin/heroesofenvel-1.0.0-arm64-v8a_armeabi-v7a-debug.apk`.

## Установка на Android TV
- Перенесите `.apk` на флешку или по сети (Send Files to TV / ADB: `adb install bin/*.apk`).
- Игра появится прямо в списке приложений/игр на главном экране Android TV с фирменным баннером!
