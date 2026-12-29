"""Core 60 FPS game engine: GPU-accelerated SDL2 SCALED (480x270 pixel world + 960x540 HD UI)."""

from __future__ import annotations

import os
from typing import Optional

# Ensure physical Xbox button layout (Bottom=A, Right=B, Left=X, Top=Y) across ALL controllers before pygame.init()!
os.environ.setdefault("SDL_HINT_GAMECONTROLLER_USE_BUTTON_LABELS", "0")
# Prevent Android phone accelerometers from registering as SDL2 Joystick #0!
os.environ.setdefault("SDL_ACCELEROMETER_AS_JOYSTICK", "0")

import pygame

from src.core.animation import SpriteCache
from src.core.audio import AudioManager
from src.core.fonts import FontBank
from src.core.input_manager import InputManager
from src.core.progression import GameProgression
from src.core.settings import (
    ASSETS_DIR,
    GAME_TITLE,
    GAME_VERSION,
    IS_ANDROID,
    MAX_DT,
    TARGET_FPS,
    UI_HEIGHT,
    UI_SCALE,
    UI_WIDTH,
    UserConfig,
    VIRTUAL_HEIGHT,
    VIRTUAL_WIDTH,
    detect_android_tv,
)
from src.scenes.base import Scene


def _build_envel_cursors() -> tuple[pygame.Surface, pygame.Surface]:
    """Builds compact, normal Windows-cursor-sized stylized Heroes of Envel cursors (1:1 in 960x540 UI space,
    NOT doubled, so they match the exact size of a standard OS arrow cursor!)."""
    # 1. Classic Windows-sized stylized arrow (11x16 native UI px -> compact, crisp, unobtrusive!)
    cur = pygame.Surface((11, 16), pygame.SRCALPHA)
    palette = {
        "k": (12, 14, 22, 255),
        "w": (255, 248, 212, 255),
        "g": (236, 198, 92, 255),
        "d": (162, 122, 44, 255),
        "c": (96, 246, 240, 255),
        "t": (38, 178, 184, 255),
    }
    art = [
        "k..........",
        "kk.........",
        "kwk........",
        "kwgk.......",
        "kgcgk......",
        "kgctgk.....",
        "kgctggk....",
        "kggtgggk...",
        "kgggdgggk..",
        "kgggddgggk.",
        "kggkddddkk.",
        "kgkkdgk....",
        "kk..kgk....",
        "....kdk....",
        ".....kk....",
        "...........",
    ]
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            col = palette.get(ch)
            if col is not None:
                cur.set_at((x, y), col)

    # 2. Compact 13x13 viewfinder reticle when hovering a clickable Hidden Mini-Camera
    cam = pygame.Surface((13, 13), pygame.SRCALPHA)
    cam_art = [
        "kkkk.....kkkk",
        "kcck.....kcck",
        "kck.......kck",
        "kkk.......kkk",
        "......k......",
        ".....kgk.....",
        "....kgwgk....",
        ".....kgk.....",
        "......k......",
        "kkk.......kkk",
        "kck.......kck",
        "kcck.....kcck",
        "kkkk.....kkkk",
    ]
    for y, row in enumerate(cam_art):
        for x, ch in enumerate(row):
            col = palette.get(ch)
            if col is not None:
                cam.set_at((x, y), col)
    return cur, cam


class GameEngine:
    """Owns the GPU-scaled SDL2 window, 480x270 pixel buffer, direct 960x540 HD UI, and Scene."""

    def __init__(self) -> None:
        if IS_ANDROID:
            # Handle Android touch natively via FINGERDOWN/MOTION/UP without duplicate synthetic mouse clicks!
            os.environ.setdefault("SDL_TOUCH_MOUSE_EVENTS", "0")
        pygame.init()
        self.is_android_tv: bool = detect_android_tv()
        self.config = UserConfig.load()
        self.running = True
        self.clock = pygame.time.Clock()
        self.screen: pygame.Surface = self._create_window()
        # Match display pixel format so 2x scaling is a pure native blit with zero conversion overhead!
        self.canvas = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT)).convert()
        # Dedicated 960x540 UI buffer whenever physical screen differs from 960x540 (e.g. Android phones/TVs)!
        self._ui_surface: pygame.Surface = (
            self.screen
            if (not IS_ANDROID and self.screen.get_size() == (UI_WIDTH, UI_HEIGHT))
            else pygame.Surface((UI_WIDTH, UI_HEIGHT)).convert()
        )
        self._viewport: tuple[int, int, int, int] = (0, 0, UI_WIDTH, UI_HEIGHT)
        self._android_loading_hidden: bool = False
        self._fade_overlay = pygame.Surface((UI_WIDTH, UI_HEIGHT)).convert()
        self._fade_overlay.fill((6, 6, 12))

        self.fonts = FontBank()
        self.audio = AudioManager(self.config.sfx_volume, self.config.music_volume)
        self.sprites = SpriteCache()
        self.input = InputManager()
        self.input.rumble_enabled = self.config.gamepad_rumble
        self.progression = GameProgression.load()
        self._update_viewport()

        self.scene: Optional[Scene] = None
        self._next_scene: Optional[Scene] = None
        self._fade_alpha = 0.0
        self._fade_dir = 0
        self._fade_speed = 640.0

        # Custom compact Windows-sized Heroes of Envel cursor + gameplay idle auto-fade
        self._cursor_default, self._cursor_camera = _build_envel_cursors()
        self._last_raw_mouse: tuple[int, int] = (-1, -1)
        self._mouse_idle_timer: float = 0.0
        self._cursor_alpha: int = 255
        try:
            pygame.mouse.set_visible(False)
        except Exception:
            pass

    def _create_window(self) -> pygame.Surface:
        pygame.display.set_caption(f"{GAME_TITLE}  v{GAME_VERSION}")
        icon_p = ASSETS_DIR / "android" / "icon.png"
        if not IS_ANDROID and icon_p.exists():
            try:
                pygame.display.set_icon(pygame.image.load(str(icon_p)))
            except Exception:
                pass
        if IS_ANDROID:
            # On Android SDL2, avoid pygame.SCALED; use native fullscreen surface and scale our 960x540 UI buffer
            # to 100% of self.screen (0, 0 -> sw, sh) so there is zero squishing/letterbox offset and 1:1 touch alignment!
            screen = None
            for mode_args in (
                ((0, 0), pygame.FULLSCREEN | pygame.RESIZABLE),
                ((0, 0), pygame.FULLSCREEN),
                ((0, 0), 0),
                ((UI_WIDTH, UI_HEIGHT), 0),
            ):
                try:
                    screen = pygame.display.set_mode(*mode_args)
                    break
                except pygame.error:
                    continue
            if screen is None:
                screen = pygame.display.set_mode((UI_WIDTH, UI_HEIGHT))
            return screen

        use_fs = self.config.fullscreen
        flags = pygame.SCALED | (pygame.FULLSCREEN if use_fs else pygame.RESIZABLE)
        # Avoid pairing vsync=1 with clock.tick(60) on Windows (Windows timer jitter misses VSync -> 50-55 FPS dips!)
        screen = pygame.display.set_mode((UI_WIDTH, UI_HEIGHT), flags)

        # Apply user's preferred desktop window size (GPU scales 960x540 automatically!)
        if not self.config.fullscreen:
            try:
                win = pygame.Window.from_display_module()
                win.size = (VIRTUAL_WIDTH * self.config.window_scale, VIRTUAL_HEIGHT * self.config.window_scale)
            except Exception:
                pass
        try:
            pygame.mouse.set_visible(False)
        except Exception:
            pass
        return screen

    def _update_viewport(self) -> None:
        """Keeps self.screen synced with SDL2 window surface and fills 100% of the screen on Android (1:1 touch!)."""
        cur = pygame.display.get_surface()
        if cur is not None:
            self.screen = cur
        sw, sh = self.screen.get_size()
        if sw <= 0 or sh <= 0:
            self._viewport = (0, 0, UI_WIDTH, UI_HEIGHT)
            self.input.touch_viewport = (0.0, 0.0, 1.0, 1.0)
            return
        # Always map 100% of the active surface (0, 0, sw, sh) -> guarantees full-screen image AND exact 1:1 finger touch!
        self._viewport = (0, 0, sw, sh)
        self.input.touch_viewport = (0.0, 0.0, 1.0, 1.0)

    def _hide_android_loading_screen(self) -> None:
        if (not IS_ANDROID) or self._android_loading_hidden:
            return
        self._android_loading_hidden = True
        try:
            import android  # type: ignore

            if hasattr(android, "loadingscreen"):
                android.loadingscreen.hide_loading_screen()
                return
        except Exception:
            pass
        try:
            from jnius import autoclass  # type: ignore

            act = autoclass("org.kivy.android.PythonActivity").mActivity
            if act is not None:
                act.removeLoadingScreen()
        except Exception:
            pass

    def apply_display_settings(self) -> None:
        # Never call pygame.display.set_mode() a second time on Android (crashes SDLActivity on some devices!)
        if not IS_ANDROID:
            self.screen = self._create_window()
            self._ui_surface = (
                self.screen
                if self.screen.get_size() == (UI_WIDTH, UI_HEIGHT)
                else pygame.Surface((UI_WIDTH, UI_HEIGHT)).convert()
            )
            self._update_viewport()
        self.audio.set_volume(self.config.sfx_volume)
        self.audio.set_music_volume(self.config.music_volume)
        self.input.rumble_enabled = self.config.gamepad_rumble
        self.config.save()

    def set_scene(self, scene: Scene, instant: bool = False) -> None:
        if instant or self.scene is None:
            if self.scene is not None:
                self.scene.on_exit()
            self.scene = scene
            self.scene.on_enter()
            self._next_scene = None
            self._fade_alpha = 0.0
            self._fade_dir = 0
        else:
            self._next_scene = scene
            self._fade_dir = 1

    def quit(self) -> None:
        self.config.save()
        self.progression.save()
        self.running = False

    def _screen_to_virtual(self, pos: tuple[int, int]) -> tuple[int, int]:
        # Maps raw screen coordinates cleanly into 480x270 virtual space (both desktop SCALED and Android letterbox!)
        vp_x, vp_y, vp_w, vp_h = self._viewport
        if vp_w > 0 and vp_h > 0 and (IS_ANDROID or self.screen.get_size() != (UI_WIDTH, UI_HEIGHT)):
            vx = int((pos[0] - vp_x) * VIRTUAL_WIDTH / vp_w)
            vy = int((pos[1] - vp_y) * VIRTUAL_HEIGHT / vp_h)
        else:
            vx = pos[0] // UI_SCALE
            vy = pos[1] // UI_SCALE
        return (max(0, min(VIRTUAL_WIDTH - 1, vx)), max(0, min(VIRTUAL_HEIGHT - 1, vy)))

    def _is_active_gameplay_scene(self) -> bool:
        """True when actively playing a level (not paused / dialogue / overlay), so idle cursor can softly hide & Android touch controls show."""
        sc = self.scene
        if sc is None or sc.__class__.__name__ not in ("GameplayScene", "WaveArenaScene"):
            return False
        if (
            getattr(sc, "paused", False)
            or getattr(sc, "level_complete", False)
            or getattr(sc, "game_over", False)
            or getattr(sc, "phase", "") in ("game_over", "amber_defeat")
            or getattr(sc, "choice_prompt", None) is not None
            or (getattr(sc, "dialogue", None) is not None and sc.dialogue.active)
        ):
            return False
        return True

    def _update_cursor_state(self, dt: float, raw_pos: tuple[int, int]) -> None:
        moved = raw_pos != self._last_raw_mouse
        if moved or self.input.mouse_just_pressed(1) or self.input.mouse_just_pressed(3) or self.input.mouse_wheel_y != 0:
            self._last_raw_mouse = raw_pos
            self._mouse_idle_timer = 0.0
        else:
            self._mouse_idle_timer += dt

        # Auto-fade cursor after 2.2s of stillness during active gameplay (when enabled in Settings!)
        if self.config.auto_hide_cursor and self._is_active_gameplay_scene() and self._mouse_idle_timer > 2.2:
            fade = max(0.0, 1.0 - (self._mouse_idle_timer - 2.2) / 0.45)
            self._cursor_alpha = int(255 * fade)
        else:
            self._cursor_alpha = 255

    def _render_custom_cursor(self, ui_surface: pygame.Surface, raw_pos: tuple[int, int], vmouse: tuple[int, int]) -> None:
        if self._cursor_alpha <= 2:
            return
        cx = max(0, min(UI_WIDTH - 1, raw_pos[0]))
        cy = max(0, min(UI_HEIGHT - 1, raw_pos[1]))

        cam_rect = getattr(self.scene, "_camera_screen_rect", None) if self.scene is not None else None
        hovering_camera = cam_rect is not None and cam_rect.inflate(10, 10).collidepoint(vmouse)

        if hovering_camera:
            cur = self._cursor_camera
            if self._cursor_alpha < 255:
                cur = cur.copy()
                cur.set_alpha(self._cursor_alpha)
            ui_surface.blit(cur, (cx - cur.get_width() // 2, cy - cur.get_height() // 2))
        else:
            cur = self._cursor_default
            if self._cursor_alpha < 255:
                cur = cur.copy()
                cur.set_alpha(self._cursor_alpha)
            ui_surface.blit(cur, (cx, cy))

    def run(self, initial_scene: Scene) -> None:
        self.set_scene(initial_scene, instant=True)
        while self.running:
            # High-precision frame pacer on Desktop; battery-friendly tick on Android!
            if IS_ANDROID:
                dt = min(MAX_DT, self.clock.tick(TARGET_FPS) / 1000.0)
            else:
                dt = min(MAX_DT, self.clock.tick_busy_loop(TARGET_FPS) / 1000.0)

            self.input.begin_frame()
            if IS_ANDROID:
                raw_mouse = (0, 0)
                vmouse = self.input.mouse_pos
            else:
                raw_mouse = pygame.mouse.get_pos()
                vmouse = self._screen_to_virtual(raw_mouse)
                self.input.mouse_pos = vmouse

            # Update Android touchscreen virtual gamepad visibility (auto-hidden on Desktop, Android TV & Gamepads!)
            want_touch = (
                IS_ANDROID
                and (not self.is_android_tv)
                and (not self.input.gamepad_connected)
                and (not self.input.tv_remote_used)
                and self._is_active_gameplay_scene()
            )
            if self.input.touch.active != want_touch:
                self.input.touch.active = want_touch
                if not want_touch:
                    self.input.touch.clear()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                elif event.type == getattr(pygame, "APP_WILLENTERBACKGROUND", -1):
                    self.config.save()
                    self.progression.save()
                    if self.scene is not None and hasattr(self.scene, "paused") and self._is_active_gameplay_scene():
                        setattr(self.scene, "paused", True)
                elif event.type == getattr(pygame, "APP_DIDENTERFOREGROUND", -1):
                    self._update_viewport()
                    self.audio.set_volume(self.config.sfx_volume)
                    self.audio.set_music_volume(self.config.music_volume)
                elif event.type in (getattr(pygame, "VIDEORESIZE", -1), getattr(pygame, "WINDOWSIZECHANGED", -1)):
                    self._update_viewport()
                else:
                    self.input.process_event(event, None if IS_ANDROID else vmouse)
            # Poll gamepad AFTER pygame.event.get() so SDL2 HIDAPI (Switch Pro / BT) state is 100% fresh!
            self.input.poll_gamepad(dt)
            if not IS_ANDROID:
                self._update_cursor_state(dt, raw_mouse)

            if self._fade_dir == 1:
                self._fade_alpha += self._fade_speed * dt
                if self._fade_alpha >= 255.0:
                    self._fade_alpha = 255.0
                    if self.scene:
                        self.scene.on_exit()
                    self.scene = self._next_scene
                    self._next_scene = None
                    if self.scene:
                        self.scene.on_enter()
                    self._fade_dir = -1
            elif self._fade_dir == -1:
                self._fade_alpha -= self._fade_speed * dt
                if self._fade_alpha <= 0.0:
                    self._fade_alpha = 0.0
                    self._fade_dir = 0

            ui_surf = self._ui_surface
            if self.scene:
                self.scene.update(dt)
                # 1. Render 16-bit world onto 480x270 canvas
                self.scene.render(self.canvas)
                # 2. Sharp 2x pixel blit into guaranteed 960x540 UI buffer
                pygame.transform.scale(self.canvas, (UI_WIDTH, UI_HEIGHT), ui_surf)
                # 3. Render crisp HD UI & cached Russian typography onto 960x540 UI buffer
                self.scene.render_ui(ui_surf)
                if self.input.touch.active:
                    self.input.touch.render(ui_surf, self.fonts)

            if self.config.show_fps:
                fps_txt = f"{int(self.clock.get_fps())} FPS"
                self.fonts.draw_text(ui_surf, fps_txt, (VIRTUAL_WIDTH - 6, 3), size=8, right=True)

            if self._fade_alpha > 0.5:
                self._fade_overlay.set_alpha(int(self._fade_alpha))
                ui_surf.blit(self._fade_overlay, (0, 0))
                # Subtle Envel portal cyan-gold scanline sweep during scene transitions!
                if self._fade_alpha > 75.0:
                    p = (self._fade_alpha - 75.0) / 180.0
                    band_y = int(UI_HEIGHT * (0.5 - 0.45 * (1.0 - p))) if self._fade_dir == 1 else int(UI_HEIGHT * (0.5 + 0.45 * (1.0 - p)))
                    pygame.draw.line(ui_surf, (42, 198, 206), (0, band_y), (UI_WIDTH, band_y), 2)
                    pygame.draw.line(ui_surf, (186, 255, 252), (0, band_y), (UI_WIDTH, band_y), 1)

            if (not IS_ANDROID) and pygame.mouse.get_focused():
                self._render_custom_cursor(ui_surf, raw_mouse, vmouse)

            # Present onto physical screen (direct on Desktop SCALED, 100% edge-to-edge full screen on Android!)
            if ui_surf is not self.screen:
                self._update_viewport()
                sw, sh = self.screen.get_size()
                if (sw, sh) == (UI_WIDTH, UI_HEIGHT):
                    self.screen.blit(ui_surf, (0, 0))
                else:
                    try:
                        pygame.transform.scale(ui_surf, (sw, sh), self.screen)
                    except ValueError:
                        # Surface format changed after Android orientation/resume -> re-convert ui_surf and blit!
                        self._ui_surface = ui_surf.convert(self.screen)
                        pygame.transform.scale(self._ui_surface, (sw, sh), self.screen)

            pygame.display.flip()
            if IS_ANDROID and not self._android_loading_hidden:
                self._hide_android_loading_screen()

        try:
            pygame.mouse.set_visible(True)
        except Exception:
            pass
        pygame.quit()
