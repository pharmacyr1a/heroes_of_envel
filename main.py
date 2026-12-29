"""Heroes of Envel — standalone 16-bit dark fantasy desktop game."""

from __future__ import annotations

import datetime
import os
import sys
import traceback
from pathlib import Path

# Always use physical Xbox button positions (Bottom=A, Right=B, Left=X, Top=Y) even on Switch Pro controllers!
os.environ.setdefault("SDL_HINT_GAMECONTROLLER_USE_BUTTON_LABELS", "0")

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def ensure_assets() -> None:
    """Builds the 16-bit PNG spritesheets and WAV SFX automatically if missing (skipped in frozen .exe / Android APK)."""
    from src.core.settings import IS_ANDROID, IS_FROZEN, SPRITES_DIR

    if IS_FROZEN or IS_ANDROID:
        return
    required = SPRITES_DIR / "art_idle.png"
    if not required.exists():
        from tools.build_assets import build_all

        build_all()


def _write_crash_log(exc: BaseException) -> Path:
    from src.core.settings import GAME_VERSION, USER_DATA_DIR

    USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
    log_path = USER_DATA_DIR / "crash.log"
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    body = (
        f"=== Heroes of Envel v{GAME_VERSION} crash at {ts} ===\n"
        + "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        + "\n"
    )
    try:
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(body)
    except OSError:
        pass
    return log_path


def main() -> None:
    ensure_assets()
    try:
        import pygame  # noqa: F401
    except ImportError:
        print(
            "\n[Heroes of Envel] Для запуска графического окна требуется библиотека pygame-ce.\n"
            "Установите её командой:\n"
            "    python -m pip install pygame-ce\n"
        )
        sys.exit(1)

    from src.core.engine import GameEngine
    from src.scenes.main_menu import MainMenuScene

    try:
        engine = GameEngine()
        engine.run(MainMenuScene(engine))
    except Exception as exc:
        log_path = _write_crash_log(exc)
        traceback.print_exc()
        print(f"\n[Heroes of Envel] Crash log saved to: {log_path}")
        sys.exit(1)


if __name__ == "__main__":
    main()
