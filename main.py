"""Heroes of Envel — standalone 16-bit dark fantasy desktop, Android & Android TV game."""

from __future__ import annotations

import datetime
import os
import sys
import traceback
from pathlib import Path

# Always use physical Xbox button positions (Bottom=A, Right=B, Left=X, Top=Y) even on Switch Pro controllers!
os.environ.setdefault("SDL_HINT_GAMECONTROLLER_USE_BUTTON_LABELS", "0")
# Prevent Android phone accelerometers from masquerading as a gamepad!
os.environ.setdefault("SDL_ACCELEROMETER_AS_JOYSTICK", "0")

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


def _show_android_crash_screen(exc: BaseException) -> None:
    """Displays the exact Python error directly on Android screen instead of silently closing."""
    from src.core.settings import IS_ANDROID

    if not IS_ANDROID:
        return
    tb_lines = traceback.format_exception(type(exc), exc, exc.__traceback__)
    short_err = f"{type(exc).__name__}: {exc}"
    try:
        from jnius import autoclass  # type: ignore

        act = autoclass("org.kivy.android.PythonActivity").mActivity
        if act is not None:
            try:
                act.removeLoadingScreen()
            except Exception:
                pass
            try:
                act.toastError(f"Heroes of Envel error: {short_err}")
            except Exception:
                pass
    except Exception:
        pass
    try:
        import time
        import pygame

        if not pygame.get_init():
            pygame.init()
        surf = pygame.display.get_surface()
        if surf is None:
            surf = pygame.display.set_mode((0, 0))
        font = pygame.font.Font(None, max(22, surf.get_height() // 28))
        raw_lines = ["HEROES OF ENVEL - CRASH REPORT (tap screen to exit)", ""]
        for chunk in "".join(tb_lines).splitlines():
            while len(chunk) > 88:
                raw_lines.append(chunk[:88])
                chunk = "  " + chunk[88:]
            raw_lines.append(chunk)
        t0 = time.monotonic()
        while time.monotonic() - t0 < 20.0:
            for ev in pygame.event.get():
                if ev.type in (pygame.QUIT, pygame.FINGERDOWN, pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                    return
            surf.fill((36, 10, 14))
            y = 24
            for i, line in enumerate(raw_lines[-26:]):
                col = (255, 224, 110) if i == 0 else (245, 240, 240)
                surf.blit(font.render(line, True, col), (24, y))
                y += font.get_linesize() + 2
            pygame.display.flip()
            time.sleep(0.05)
    except Exception:
        pass


def main() -> None:
    try:
        ensure_assets()
        try:
            import pygame  # noqa: F401
        except ImportError:
            print(
                "\n[Heroes of Envel] Для запуска графического окна требуется библиотека pygame-ce.\n"
                "Установите её командой:\n"
                "    python -m pip install pygame-ce\n",
                flush=True,
            )
            sys.exit(1)

        from src.core.engine import GameEngine
        from src.scenes.main_menu import MainMenuScene

        engine = GameEngine()
        engine.run(MainMenuScene(engine))
    except Exception as exc:
        try:
            log_path = _write_crash_log(exc)
        except Exception:
            log_path = None
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        print(f"\n[Heroes of Envel] Crash log saved to: {log_path}", flush=True)
        _show_android_crash_screen(exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
