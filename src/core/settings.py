"""Global constants, dark-fantasy palette, and user settings persistence."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

GAME_TITLE = "Heroes of Envel"
GAME_VERSION = "1.0.0"

IS_FROZEN = bool(getattr(sys, "frozen", False))
IS_ANDROID = (
    ("ANDROID_ARGUMENT" in os.environ)
    or ("ANDROID_PRIVATE" in os.environ)
    or ("P4A_BOOTSTRAP" in os.environ)
    or hasattr(sys, "getandroidapilevel")
    or (sys.platform == "android")
)

# Lazily detected AFTER pygame.init() via detect_android_tv() so jnius is NEVER called at module import time!
IS_ANDROID_TV = False
_ANDROID_TV_CHECKED = False


def detect_android_tv() -> bool:
    """Safely detects Android TV / Leanback UI mode AFTER SDL/pygame has initialized."""
    global IS_ANDROID_TV, _ANDROID_TV_CHECKED
    if _ANDROID_TV_CHECKED:
        return IS_ANDROID_TV
    _ANDROID_TV_CHECKED = True
    if not IS_ANDROID:
        IS_ANDROID_TV = False
        return False
    try:
        from jnius import autoclass  # type: ignore

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        Configuration = autoclass("android.content.res.Configuration")
        activity = PythonActivity.mActivity
        if activity is not None:
            ui_mgr = activity.getSystemService(Context.UI_MODE_SERVICE)
            if ui_mgr is not None and ui_mgr.getCurrentModeType() == Configuration.UI_MODE_TYPE_TELEVISION:
                IS_ANDROID_TV = True
    except Exception:
        IS_ANDROID_TV = False
    return IS_ANDROID_TV

# Difficulty presets for replaying already-completed levels!
DIFFICULTIES: tuple[tuple[str, str, float], ...] = (
    ("peaceful", "Мирная", 0.0),
    ("easy", "Лёгкая", 1.0),
    ("medium", "Средняя", 1.5),
    ("hard", "Сложная", 2.0),
)
DIFFICULTY_MAP = {k: (lbl, mult) for k, lbl, mult in DIFFICULTIES}

# Internal 16-bit virtual world resolution (16:9). Scales sharply without blur.
VIRTUAL_WIDTH = 480
VIRTUAL_HEIGHT = 270
# High-resolution 32-bit UI & typography overlay (2x world resolution = 960x540)
UI_SCALE = 2
UI_WIDTH = VIRTUAL_WIDTH * UI_SCALE
UI_HEIGHT = VIRTUAL_HEIGHT * UI_SCALE
TARGET_FPS = 60
MAX_DT = 0.05

# Physics constants (pixels per second in virtual 480x270 space)
GRAVITY = 760.0
MAX_FALL_SPEED = 420.0

# Paths (works seamlessly from source, PyInstaller frozen .exe via _MEIPASS, and Android APK!)
ROOT_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
ASSETS_DIR = ROOT_DIR / "assets"
SPRITES_DIR = ASSETS_DIR / "sprites"
TILES_DIR = ASSETS_DIR / "tiles"
SFX_DIR = ASSETS_DIR / "sfx"
MUSIC_DIR = ASSETS_DIR / "music"
FONTS_DIR = ASSETS_DIR / "fonts"


def _resolve_user_data_dir() -> Path:
    """Persistent per-user save directory on Windows (%APPDATA%), Android/Android TV (ANDROID_PRIVATE), and Linux."""
    if IS_ANDROID:
        priv = os.environ.get("ANDROID_PRIVATE") or os.environ.get("ANDROID_APP_PATH")
        base = (Path(priv) / "save_data") if priv else (Path.home() / ".heroes_of_envel")
    else:
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) / "Heroes of Envel" if appdata else (Path.home() / ".heroes_of_envel")
    try:
        base.mkdir(parents=True, exist_ok=True)
        return base
    except OSError:
        return Path.home() / ".heroes_of_envel"


USER_DATA_DIR = _resolve_user_data_dir()
CONFIG_PATH = USER_DATA_DIR / "config.json"
SAVE_PATH = USER_DATA_DIR / "save.json"
LEGACY_CONFIG_PATH = ROOT_DIR / "config.json"
LEGACY_SAVE_PATH = ROOT_DIR / "save.json"

# Dark Fantasy 16-bit Palette
PALETTE = {
    "bg_night": (11, 13, 22),
    "bg_dusk": (20, 22, 36),
    "panel_dark": (16, 17, 26),
    "panel_mid": (28, 30, 44),
    "panel_border": (82, 74, 94),
    "panel_gold": (196, 152, 78),
    "text_light": (235, 228, 214),
    "text_muted": (152, 146, 162),
    "text_gold": (236, 196, 102),
    "hp_red": (194, 48, 56),
    "hp_red_dark": (84, 22, 28),
    "shield_cyan": (96, 186, 232),
    "shield_art": (232, 82, 68),
    "fire_orange": (244, 132, 48),
    "ice_blue": (112, 218, 252),
    "kira_purple": (176, 98, 236),
    "vic_green": (112, 224, 120),
    "ilya_white": (230, 234, 244),
    "danger": (228, 68, 68),
    "black": (0, 0, 0),
    "white": (255, 255, 255),
}


@dataclass
class UserConfig:
    """User-editable settings stored in config.json."""

    sfx_volume: float = 0.75
    music_volume: float = 0.55
    fullscreen: bool = False
    window_scale: int = 3  # 3 -> 1440x810, 2 -> 960x540, 4 -> 1920x1080
    show_fps: bool = False
    screen_shake: float = 1.0  # 1.0 (Полная), 0.5 (Слабая), 0.0 (Выкл)
    combat_fx: bool = True  # True (Полные вспышки + hitstop), False (Мягкие)
    gamepad_rumble: bool = True  # Вибрация геймпада
    show_timer: bool = True  # Таймер спидрана в HUD
    auto_hide_cursor: bool = True  # Автоскрытие курсора при простое в бою

    @classmethod
    def load(cls) -> "UserConfig":
        src = CONFIG_PATH if CONFIG_PATH.exists() else (LEGACY_CONFIG_PATH if LEGACY_CONFIG_PATH.exists() else None)
        if src is None:
            return cls()
        try:
            raw = json.loads(src.read_text(encoding="utf-8"))
            raw_shake = float(raw.get("screen_shake", 1.0))
            shake_val = 1.0 if raw_shake >= 0.75 else (0.5 if raw_shake >= 0.25 else 0.0)
            cfg = cls(
                sfx_volume=max(0.0, min(1.0, float(raw.get("sfx_volume", 0.75)))),
                music_volume=max(0.0, min(1.0, float(raw.get("music_volume", 0.55)))),
                fullscreen=bool(raw.get("fullscreen", False)),
                window_scale=int(raw.get("window_scale", 3)) if int(raw.get("window_scale", 3)) in (2, 3, 4) else 3,
                show_fps=bool(raw.get("show_fps", False)),
                screen_shake=shake_val,
                combat_fx=bool(raw.get("combat_fx", True)),
                gamepad_rumble=bool(raw.get("gamepad_rumble", True)),
                show_timer=bool(raw.get("show_timer", True)),
                auto_hide_cursor=bool(raw.get("auto_hide_cursor", True)),
            )
            if src == LEGACY_CONFIG_PATH:
                cfg.save()
            return cfg
        except Exception:
            return cls()

    def reset_defaults(self) -> None:
        self.sfx_volume = 0.75
        self.music_volume = 0.55
        self.fullscreen = False
        self.window_scale = 3
        self.show_fps = False
        self.screen_shake = 1.0
        self.combat_fx = True
        self.gamepad_rumble = True
        self.show_timer = True
        self.auto_hide_cursor = True
        self.save()

    def save(self) -> None:
        try:
            CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
            CONFIG_PATH.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        except OSError:
            pass
