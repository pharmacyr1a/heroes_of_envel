"""Unified keyboard, mouse, and 1-to-2 Bluetooth/2.4G gamepad input manager (SDL2 GameController + Joystick fallback).

Single-player & Menus:
- Left Stick / D-Pad: Move, Crouch (down), Climb Vines (up/down), Menu & World Map Navigation
- A (bottom): Jump (2x A = Flight / Double Jump)  |  In Menus/Dialogues: Confirm / OK
- B (right):  Ability / Shield / Magic (alt to RT) |  In Menus/Pause: Back / Cancel
- X (left):   Melee Attack (LMB / J)
- Y (top):    Interact / Hold to Repair (E)
- RT:         Ability / Shield / Crossbows / Magic (RMB / K)
- LT:         Sprint / Run faster (Shift)
- LB / R-Stick: Switch Magic / Sword-Blaster (Q / Wheel)  |  Kira LB: Hood / Invisibility (Ctrl)
- RB:         Phil Haste x2 / Kira Neon (C)
- Start (+):  Pause (in gameplay) / Menu Back
- Select (-) / R3: Click visible Hidden Mini-Camera without mouse!

2-Player Routing (PvP 1v1 & Co-op):
- 2+ gamepads connected -> Player 1 = Gamepad 1 (+ Keyboard/Mouse), Player 2 = Gamepad 2
- 1 gamepad connected   -> Player 1 = Keyboard/Mouse, Player 2 = Gamepad 1
- 0 gamepads connected  -> Player 1 = WASD + Space + J/LMB + K/RMB, Player 2 = Arrows + RShift/RAlt + KP1/M + KP2/,
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Set

import pygame

from src.core.settings import IS_ANDROID, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.ui.touch_controls import TouchControlsOverlay

_sdl_controller = None
try:
    from pygame._sdl2 import controller as _sdl_controller
except Exception:  # pragma: no cover - fallback when SDL2 controller module unavailable
    _sdl_controller = None

_ANDROID_BACK_KEYS = tuple(
    k for k in {getattr(pygame, "K_AC_BACK", -1), 1073742094} if k >= 0
)
_ANDROID_SELECT_KEYS = tuple(
    k for k in {getattr(pygame, "K_SELECT", -1), 1073741942, getattr(pygame, "K_KP_ENTER", -1)} if k >= 0
)
_IGNORED_JOYSTICK_TOKENS = ("accelerometer", "gyro", "sensor", "motion")


def _norm_axis(val: float) -> float:
    """Normalizes both SDL2 int16 (-32768..32767) and pygame float (-1..1) axis readings."""
    if abs(val) > 2.0:
        return max(-1.0, min(1.0, float(val) / 32767.0))
    return max(-1.0, min(1.0, float(val)))


@dataclass
class PlayerInput:
    """Normalized per-player control snapshot for 1v1 Arena and Co-op modes."""

    move_x: int = 0
    move_y: int = 0
    crouch_held: bool = False
    jump_pressed: bool = False
    melee_pressed: bool = False
    sprint_held: bool = False
    ability_pressed: bool = False
    ability_held: bool = False
    switch_spell_pressed: bool = False
    switch_spell_dir: int = 0  # +1 (wheel up / next) or -1 (wheel down / prev)
    interact_pressed: bool = False
    interact_held: bool = False
    hood_toggle_pressed: bool = False
    neon_toggle_pressed: bool = False
    confirm_pressed: bool = False
    back_pressed: bool = False
    nav_left: bool = False
    nav_right: bool = False
    nav_up: bool = False
    nav_down: bool = False


class _GamepadSlot:
    """Independent state container for one physical gamepad (supports up to 2 simultaneously!)."""

    STICK_DEADZONE = 0.28
    CROUCH_DEADZONE = 0.45
    TRIGGER_THRESHOLD = 0.28
    RSTICK_SWITCH_ON = 0.54
    RSTICK_SWITCH_OFF = 0.26
    MENU_REPEAT_DELAY = 0.34
    MENU_REPEAT_RATE = 0.11

    def __init__(self) -> None:
        self.ctrl = None
        self.joy: Optional[pygame.joystick.Joystick] = None
        self.instance_id: int = -1
        self.name: str = ""
        self.down: Set[str] = set()
        self.pressed: Set[str] = set()
        self.event_pressed: Set[str] = set()
        self.lx: float = 0.0
        self.ly: float = 0.0
        self.rx: float = 0.0
        self.ry: float = 0.0
        self.lt: float = 0.0
        self.rt: float = 0.0
        self.dir_pressed: Set[int] = set()
        self._dir_timers: Dict[int, float] = {}
        self._rstick_armed: bool = True
        self.rstick_switched: bool = False
        self.rstick_dir: int = 0

    @property
    def connected(self) -> bool:
        if self.ctrl is not None:
            try:
                return bool(self.ctrl.attached())
            except Exception:
                return False
        return self.joy is not None

    def release(self) -> None:
        if self.ctrl is not None:
            try:
                self.ctrl.quit()
            except Exception:
                pass
            self.ctrl = None
        if self.joy is not None:
            try:
                self.joy.quit()
            except Exception:
                pass
            self.joy = None
        self.instance_id = -1
        self.name = ""
        self.down.clear()
        self.pressed.clear()
        self.event_pressed.clear()
        self.dir_pressed.clear()
        self._dir_timers.clear()
        self.lx = self.ly = self.rx = self.ry = self.lt = self.rt = 0.0
        self.rstick_switched = False
        self.rstick_dir = 0

    def clear_frame(self) -> None:
        self.pressed.clear()
        self.event_pressed.clear()
        self.dir_pressed.clear()
        self.rstick_switched = False
        self.rstick_dir = 0

    def rumble(self, low_freq: float, high_freq: float, duration_ms: int) -> None:
        if not self.connected:
            return
        try:
            lo = max(0.0, min(1.0, low_freq))
            hi = max(0.0, min(1.0, high_freq))
            if self.ctrl is not None:
                self.ctrl.rumble(lo, hi, int(duration_ms))
            elif self.joy is not None and hasattr(self.joy, "rumble"):
                self.joy.rumble(lo, hi, int(duration_ms))
        except Exception:
            pass

    def poll(self, dt: float) -> bool:
        """Polls live controller state. Returns False if device disconnected and needs refresh."""
        if not self.connected:
            self.down.clear()
            self.lx = self.ly = self.rx = self.ry = self.lt = self.rt = 0.0
            self._dir_timers.clear()
            return True

        new_down: Set[str] = set()
        lx = ly = rx = ry = lt = rt = 0.0
        try:
            if self.ctrl is not None:
                c = self.ctrl
                lx = _norm_axis(c.get_axis(pygame.CONTROLLER_AXIS_LEFTX))
                ly = _norm_axis(c.get_axis(pygame.CONTROLLER_AXIS_LEFTY))
                rx = _norm_axis(c.get_axis(pygame.CONTROLLER_AXIS_RIGHTX))
                ry = _norm_axis(c.get_axis(pygame.CONTROLLER_AXIS_RIGHTY))
                lt = max(0.0, _norm_axis(c.get_axis(pygame.CONTROLLER_AXIS_TRIGGERLEFT)))
                rt = max(0.0, _norm_axis(c.get_axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT)))
                btn_map = (
                    ("a", pygame.CONTROLLER_BUTTON_A),
                    ("b", pygame.CONTROLLER_BUTTON_B),
                    ("x", pygame.CONTROLLER_BUTTON_X),
                    ("y", pygame.CONTROLLER_BUTTON_Y),
                    ("lb", pygame.CONTROLLER_BUTTON_LEFTSHOULDER),
                    ("rb", pygame.CONTROLLER_BUTTON_RIGHTSHOULDER),
                    ("back", pygame.CONTROLLER_BUTTON_BACK),
                    ("start", pygame.CONTROLLER_BUTTON_START),
                    ("l3", pygame.CONTROLLER_BUTTON_LEFTSTICK),
                    ("r3", pygame.CONTROLLER_BUTTON_RIGHTSTICK),
                    ("dpad_up", pygame.CONTROLLER_BUTTON_DPAD_UP),
                    ("dpad_down", pygame.CONTROLLER_BUTTON_DPAD_DOWN),
                    ("dpad_left", pygame.CONTROLLER_BUTTON_DPAD_LEFT),
                    ("dpad_right", pygame.CONTROLLER_BUTTON_DPAD_RIGHT),
                )
                for name, cid in btn_map:
                    if c.get_button(cid):
                        new_down.add(name)
            elif self.joy is not None:
                j = self.joy
                na = j.get_numaxes()
                nb = j.get_numbuttons()
                lx = _norm_axis(j.get_axis(0)) if na > 0 else 0.0
                ly = _norm_axis(j.get_axis(1)) if na > 1 else 0.0
                if na >= 6:
                    rx = _norm_axis(j.get_axis(2))
                    ry = _norm_axis(j.get_axis(3))
                    lt_raw = _norm_axis(j.get_axis(4))
                    rt_raw = _norm_axis(j.get_axis(5))
                    lt = (lt_raw + 1.0) * 0.5 if lt_raw < -0.05 else max(0.0, lt_raw)
                    rt = (rt_raw + 1.0) * 0.5 if rt_raw < -0.05 else max(0.0, rt_raw)
                elif na >= 4:
                    rx = _norm_axis(j.get_axis(2))
                    ry = _norm_axis(j.get_axis(3))
                fb_map = (
                    ("a", 0), ("b", 1), ("x", 2), ("y", 3),
                    ("lb", 4), ("rb", 5), ("back", 6), ("start", 7),
                    ("l3", 8), ("r3", 9),
                )
                for name, bid in fb_map:
                    if bid < nb and j.get_button(bid):
                        new_down.add(name)
                if j.get_numhats() > 0:
                    hx, hy = j.get_hat(0)
                    if hx < 0:
                        new_down.add("dpad_left")
                    elif hx > 0:
                        new_down.add("dpad_right")
                    if hy > 0:
                        new_down.add("dpad_up")
                    elif hy < 0:
                        new_down.add("dpad_down")
        except Exception:
            return False

        if lt >= self.TRIGGER_THRESHOLD:
            new_down.add("lt")
        if rt >= self.TRIGGER_THRESHOLD:
            new_down.add("rt")

        for name in new_down:
            if name not in self.down:
                self.pressed.add(name)
        self.pressed.update(self.event_pressed)

        self.down = new_down
        self.lx, self.ly = lx, ly
        self.rx, self.ry = rx, ry
        self.lt, self.rt = lt, rt

        r_mag = max(abs(rx), abs(ry))
        if self._rstick_armed and r_mag >= self.RSTICK_SWITCH_ON:
            self.rstick_switched = True
            self.rstick_dir = -1 if (rx < -0.35 or ry > 0.35) else 1
            self._rstick_armed = False
        elif not self._rstick_armed and r_mag <= self.RSTICK_SWITCH_OFF:
            self._rstick_armed = True

        active_dirs: Set[int] = set()
        if lx <= -0.52 or "dpad_left" in new_down:
            active_dirs.add(pygame.K_LEFT)
        elif lx >= 0.52 or "dpad_right" in new_down:
            active_dirs.add(pygame.K_RIGHT)
        if ly <= -0.52 or "dpad_up" in new_down:
            active_dirs.add(pygame.K_UP)
        elif ly >= 0.52 or "dpad_down" in new_down:
            active_dirs.add(pygame.K_DOWN)

        for dkey in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
            if dkey in active_dirs:
                if dkey not in self._dir_timers:
                    self.dir_pressed.add(dkey)
                    self._dir_timers[dkey] = self.MENU_REPEAT_DELAY
                else:
                    self._dir_timers[dkey] -= dt
                    if self._dir_timers[dkey] <= 0.0:
                        self.dir_pressed.add(dkey)
                        self._dir_timers[dkey] = self.MENU_REPEAT_RATE
            else:
                self._dir_timers.pop(dkey, None)
        return True

    def to_player_input(self) -> PlayerInput:
        if not self.connected:
            return PlayerInput()
        left = self.lx <= -self.STICK_DEADZONE or ("dpad_left" in self.down)
        right = self.lx >= self.STICK_DEADZONE or ("dpad_right" in self.down)
        up = self.ly <= -self.STICK_DEADZONE or ("dpad_up" in self.down)
        down = self.ly >= self.STICK_DEADZONE or ("dpad_down" in self.down)
        return PlayerInput(
            move_x=(1 if right else 0) - (1 if left else 0),
            move_y=(1 if down else 0) - (1 if up else 0),
            crouch_held=(self.ly >= self.CROUCH_DEADZONE or ("dpad_down" in self.down)),
            jump_pressed=("a" in self.pressed),
            melee_pressed=("x" in self.pressed),
            sprint_held=("lt" in self.down),
            ability_pressed=("rt" in self.pressed or "b" in self.pressed),
            ability_held=("rt" in self.down or "b" in self.down),
            switch_spell_pressed=(self.rstick_switched or ("lb" in self.pressed)),
            switch_spell_dir=(self.rstick_dir if self.rstick_switched else (1 if "lb" in self.pressed else 0)),
            interact_pressed=("y" in self.pressed),
            interact_held=("y" in self.down),
            hood_toggle_pressed=("lb" in self.pressed),
            neon_toggle_pressed=("rb" in self.pressed),
            confirm_pressed=("a" in self.pressed),
            back_pressed=("b" in self.pressed or "start" in self.pressed),
            nav_left=(pygame.K_LEFT in self.dir_pressed),
            nav_right=(pygame.K_RIGHT in self.dir_pressed),
            nav_up=(pygame.K_UP in self.dir_pressed),
            nav_down=(pygame.K_DOWN in self.dir_pressed),
        )


def _merge_inputs(a: PlayerInput, b: PlayerInput) -> PlayerInput:
    mx = a.move_x if a.move_x != 0 else b.move_x
    my = a.move_y if a.move_y != 0 else b.move_y
    return PlayerInput(
        move_x=mx,
        move_y=my,
        crouch_held=a.crouch_held or b.crouch_held,
        jump_pressed=a.jump_pressed or b.jump_pressed,
        melee_pressed=a.melee_pressed or b.melee_pressed,
        sprint_held=a.sprint_held or b.sprint_held,
        ability_pressed=a.ability_pressed or b.ability_pressed,
        ability_held=a.ability_held or b.ability_held,
        switch_spell_pressed=a.switch_spell_pressed or b.switch_spell_pressed,
        switch_spell_dir=a.switch_spell_dir if a.switch_spell_dir != 0 else b.switch_spell_dir,
        interact_pressed=a.interact_pressed or b.interact_pressed,
        interact_held=a.interact_held or b.interact_held,
        hood_toggle_pressed=a.hood_toggle_pressed or b.hood_toggle_pressed,
        neon_toggle_pressed=a.neon_toggle_pressed or b.neon_toggle_pressed,
        confirm_pressed=a.confirm_pressed or b.confirm_pressed,
        back_pressed=a.back_pressed or b.back_pressed,
        nav_left=a.nav_left or b.nav_left,
        nav_right=a.nav_right or b.nav_right,
        nav_up=a.nav_up or b.nav_up,
        nav_down=a.nav_down or b.nav_down,
    )


class InputManager:
    """Tracks keyboard, mouse, and up to 2 hot-plugged gamepads with zero missed taps."""

    STICK_DEADZONE = 0.28
    CROUCH_DEADZONE = 0.45
    TRIGGER_THRESHOLD = 0.28
    RSTICK_SWITCH_ON = 0.54
    RSTICK_SWITCH_OFF = 0.26

    def __init__(self) -> None:
        self.keys_down: Set[int] = set()
        self.keys_pressed: Set[int] = set()
        self.mouse_down: Set[int] = set()
        self.mouse_pressed: Set[int] = set()
        self.mouse_wheel_y: int = 0
        self.mouse_pos = (0, 0)
        self.touch = TouchControlsOverlay()
        self.touch_viewport: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)
        self.tv_remote_used: bool = False

        self._slots: List[_GamepadSlot] = [_GamepadSlot(), _GamepadSlot()]
        self._init_gamepad_subsystem()
        self.refresh_gamepads()

    def _map_finger(self, event: pygame.event.Event) -> tuple[float, float]:
        """Maps SDL2 normalized screen touch (0..1) into normalized 16:9 game viewport (0..1)."""
        raw_x = float(getattr(event, "x", 0.0))
        raw_y = float(getattr(event, "y", 0.0))
        vx, vy, vw, vh = self.touch_viewport
        nx = (raw_x - vx) / vw if vw > 1e-4 else raw_x
        ny = (raw_y - vy) / vh if vh > 1e-4 else raw_y
        return (max(0.0, min(1.0, nx)), max(0.0, min(1.0, ny)))

    # Backwards-compatible aliases pointing to primary gamepad slot 0 (used by tests!)
    @property
    def _ctrl(self):
        return self._slots[0].ctrl

    @_ctrl.setter
    def _ctrl(self, value) -> None:
        self._slots[0].ctrl = value

    @property
    def _gp_name(self) -> str:
        return self._slots[0].name

    @_gp_name.setter
    def _gp_name(self, value: str) -> None:
        self._slots[0].name = value

    def _init_gamepad_subsystem(self) -> None:
        try:
            if not pygame.joystick.get_init():
                pygame.joystick.init()
        except Exception:
            pass
        if _sdl_controller is not None:
            try:
                if not _sdl_controller.get_init():
                    _sdl_controller.init()
            except Exception:
                pass

    def refresh_gamepads(self) -> None:
        """Detects and attaches up to 2 SDL2 GameControllers (or fallback Joysticks)."""
        for s in self._slots:
            s.release()
        try:
            count = pygame.joystick.get_count()
        except Exception:
            count = 0
        if count <= 0:
            return

        attached = 0
        for idx in range(count):
            if attached >= 2:
                break
            slot = self._slots[attached]
            if _sdl_controller is not None:
                try:
                    if _sdl_controller.is_controller(idx):
                        ctrl = _sdl_controller.Controller(idx)
                        ctrl.init()
                        slot.ctrl = ctrl
                        slot.name = str(ctrl.name or f"Gamepad {attached + 1}")
                        try:
                            slot.instance_id = ctrl.as_joystick().get_instance_id()
                        except Exception:
                            slot.instance_id = idx
                        attached += 1
                        continue
                except Exception:
                    pass
            try:
                joy = pygame.joystick.Joystick(idx)
                joy.init()
                jname = str(joy.get_name() or f"Gamepad {attached + 1}")
                # On Android phones SDL2 exposes the built-in Accelerometer as Joystick #0 — never treat it as a gamepad!
                if any(tok in jname.lower() for tok in _IGNORED_JOYSTICK_TOKENS):
                    try:
                        joy.quit()
                    except Exception:
                        pass
                    continue
                slot.joy = joy
                slot.name = jname
                try:
                    slot.instance_id = joy.get_instance_id()
                except Exception:
                    slot.instance_id = idx
                attached += 1
            except Exception:
                continue

    @property
    def gamepad_count(self) -> int:
        return sum(1 for s in self._slots if s.connected)

    @property
    def gamepad_connected(self) -> bool:
        return self._slots[0].connected

    @property
    def gamepad_name(self) -> str:
        return self._slots[0].name if self._slots[0].connected else ""

    @property
    def interact_prompt(self) -> str:
        return "(Y)" if self.gamepad_connected else "[E]"

    @property
    def right_stick_x(self) -> float:
        rx = self._slots[0].rx
        return rx if abs(rx) >= self.STICK_DEADZONE else 0.0

    def rumble(self, low_freq: float = 0.35, high_freq: float = 0.55, duration_ms: int = 90) -> None:
        if not getattr(self, "rumble_enabled", True):
            return
        self._slots[0].rumble(low_freq, high_freq, duration_ms)

    def rumble_player(self, player_num: int, low_freq: float = 0.35, high_freq: float = 0.55, duration_ms: int = 90) -> None:
        """Vibrates the specific gamepad belonging to Player 1 or Player 2 in 2-player modes!"""
        if not getattr(self, "rumble_enabled", True):
            return
        cnt = self.gamepad_count
        if cnt >= 2:
            self._slots[0 if player_num == 1 else 1].rumble(low_freq, high_freq, duration_ms)
        elif cnt == 1 and player_num == 2:
            # With 1 gamepad: P1 is Keyboard/Mouse, P2 is Gamepad 1!
            self._slots[0].rumble(low_freq, high_freq, duration_ms)

    def begin_frame(self, dt: Optional[float] = None) -> None:
        self.keys_pressed.clear()
        self.mouse_pressed.clear()
        self.mouse_wheel_y = 0
        self.touch.begin_frame()
        for s in self._slots:
            s.clear_frame()
        if dt is not None:
            self.poll_gamepad(dt)

    def poll_gamepad(self, dt: float) -> None:
        """Polls all connected gamepads AFTER pygame.event.get() so SDL2 HIDAPI state is fresh."""
        needs_refresh = False
        for s in self._slots:
            if not s.poll(dt):
                needs_refresh = True
        if needs_refresh:
            self.refresh_gamepads()

    def process_event(self, event: pygame.event.Event, virtual_mouse: tuple[int, int] | None = None) -> None:
        if event.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
            self.refresh_gamepads()
            return
        if event.type == pygame.CONTROLLERBUTTONDOWN:
            ev_map = {
                pygame.CONTROLLER_BUTTON_A: "a",
                pygame.CONTROLLER_BUTTON_B: "b",
                pygame.CONTROLLER_BUTTON_X: "x",
                pygame.CONTROLLER_BUTTON_Y: "y",
                pygame.CONTROLLER_BUTTON_LEFTSHOULDER: "lb",
                pygame.CONTROLLER_BUTTON_RIGHTSHOULDER: "rb",
                pygame.CONTROLLER_BUTTON_BACK: "back",
                pygame.CONTROLLER_BUTTON_START: "start",
                pygame.CONTROLLER_BUTTON_LEFTSTICK: "l3",
                pygame.CONTROLLER_BUTTON_RIGHTSTICK: "r3",
                pygame.CONTROLLER_BUTTON_DPAD_UP: "dpad_up",
                pygame.CONTROLLER_BUTTON_DPAD_DOWN: "dpad_down",
                pygame.CONTROLLER_BUTTON_DPAD_LEFT: "dpad_left",
                pygame.CONTROLLER_BUTTON_DPAD_RIGHT: "dpad_right",
            }
            nm = ev_map.get(getattr(event, "button", -1))
            if nm is not None:
                inst = getattr(event, "instance_id", -1)
                matched = False
                for s in self._slots:
                    if s.connected and (inst < 0 or s.instance_id == inst):
                        s.event_pressed.add(nm)
                        matched = True
                        break
                if not matched and self._slots[0].connected:
                    self._slots[0].event_pressed.add(nm)
            return
        if event.type == pygame.KEYDOWN:
            key = event.key
            # Android & Android TV Remote Back / Select / OK hardware keys
            if key in _ANDROID_BACK_KEYS:
                key = pygame.K_ESCAPE
            elif key in _ANDROID_SELECT_KEYS:
                key = pygame.K_RETURN
            if IS_ANDROID and key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN):
                self.tv_remote_used = True
            if key not in self.keys_down:
                self.keys_pressed.add(key)
            self.keys_down.add(key)
        elif event.type == pygame.KEYUP:
            key = event.key
            if key in _ANDROID_BACK_KEYS:
                key = pygame.K_ESCAPE
            elif key in _ANDROID_SELECT_KEYS:
                key = pygame.K_RETURN
            self.keys_down.discard(key)
        elif event.type == pygame.FINGERDOWN:
            self.tv_remote_used = False
            nx, ny = self._map_finger(event)
            fid = int(getattr(event, "finger_id", 0))
            if not self.touch.handle_finger_down(fid, nx, ny):
                tx = max(0, min(VIRTUAL_WIDTH - 1, int(nx * VIRTUAL_WIDTH)))
                ty = max(0, min(VIRTUAL_HEIGHT - 1, int(ny * VIRTUAL_HEIGHT)))
                self.mouse_pos = (tx, ty)
                self.mouse_pressed.add(1)
                self.mouse_down.add(1)
            return
        elif event.type == pygame.FINGERMOTION:
            nx, ny = self._map_finger(event)
            fid = int(getattr(event, "finger_id", 0))
            if not self.touch.handle_finger_motion(fid, nx, ny):
                tx = max(0, min(VIRTUAL_WIDTH - 1, int(nx * VIRTUAL_WIDTH)))
                ty = max(0, min(VIRTUAL_HEIGHT - 1, int(ny * VIRTUAL_HEIGHT)))
                self.mouse_pos = (tx, ty)
            return
        elif event.type == pygame.FINGERUP:
            fid = int(getattr(event, "finger_id", 0))
            if not self.touch.handle_finger_up(fid):
                self.mouse_down.discard(1)
            return
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button in (4, 5):
                self.mouse_wheel_y += 1 if event.button == 4 else -1
            else:
                if event.button not in self.mouse_down:
                    self.mouse_pressed.add(event.button)
                self.mouse_down.add(event.button)
        elif event.type == pygame.MOUSEBUTTONUP:
            self.mouse_down.discard(event.button)
        elif event.type == pygame.MOUSEWHEEL:
            self.mouse_wheel_y += event.y
        if virtual_mouse is not None:
            self.mouse_pos = virtual_mouse

    def held(self, *keys: int) -> bool:
        return any(k in self.keys_down for k in keys)

    def pressed(self, *keys: int) -> bool:
        return any(k in self.keys_pressed or k in self._slots[0].dir_pressed for k in keys)

    def gp_held(self, name: str, slot: int = 0) -> bool:
        return name in self._slots[slot].down

    def gp_pressed(self, name: str, slot: int = 0) -> bool:
        return name in self._slots[slot].pressed

    def mouse_held(self, button: int) -> bool:
        return button in self.mouse_down

    def mouse_just_pressed(self, button: int) -> bool:
        return button in self.mouse_pressed

    # ------------------------------------------------------------------
    # 2-Player Routing for 1v1 Arena & Co-op
    # ------------------------------------------------------------------
    def _kb_p1(self, share_kb: bool) -> PlayerInput:
        """Keyboard+Mouse controls for Player 1 (uses WASD only if sharing keyboard with P2)."""
        left = self.held(pygame.K_a) if share_kb else self.held(pygame.K_a, pygame.K_LEFT)
        right = self.held(pygame.K_d) if share_kb else self.held(pygame.K_d, pygame.K_RIGHT)
        up = self.held(pygame.K_w) if share_kb else self.held(pygame.K_w, pygame.K_UP)
        down = self.held(pygame.K_s) if share_kb else self.held(pygame.K_s, pygame.K_DOWN)
        jump_keys = (pygame.K_SPACE, pygame.K_w) if share_kb else (pygame.K_SPACE, pygame.K_w, pygame.K_UP)
        return PlayerInput(
            move_x=(1 if right else 0) - (1 if left else 0),
            move_y=(1 if down else 0) - (1 if up else 0),
            crouch_held=down,
            jump_pressed=any(k in self.keys_pressed for k in jump_keys),
            melee_pressed=any(k in self.keys_pressed for k in (pygame.K_j, pygame.K_z, pygame.K_f)) or self.mouse_just_pressed(1),
            sprint_held=self.held(pygame.K_LSHIFT) if share_kb else self.held(pygame.K_LSHIFT, pygame.K_RSHIFT),
            ability_pressed=any(k in self.keys_pressed for k in (pygame.K_k, pygame.K_x, pygame.K_g)) or self.mouse_just_pressed(3),
            ability_held=self.held(pygame.K_k, pygame.K_x, pygame.K_g) or self.mouse_held(3),
            switch_spell_pressed=any(k in self.keys_pressed for k in (pygame.K_q, pygame.K_e)) or self.mouse_wheel_y != 0,
            switch_spell_dir=(
                (1 if self.mouse_wheel_y > 0 else -1)
                if self.mouse_wheel_y != 0
                else (1 if any(k in self.keys_pressed for k in (pygame.K_q, pygame.K_e)) else 0)
            ),
            interact_pressed=any(k in self.keys_pressed for k in (pygame.K_e, pygame.K_f)),
            interact_held=self.held(pygame.K_e),
            hood_toggle_pressed=(pygame.K_LCTRL in self.keys_pressed) if share_kb else any(k in self.keys_pressed for k in (pygame.K_LCTRL, pygame.K_RCTRL)),
            neon_toggle_pressed=(pygame.K_c in self.keys_pressed),
            confirm_pressed=any(k in self.keys_pressed for k in (pygame.K_SPACE, pygame.K_RETURN)),
            back_pressed=(pygame.K_ESCAPE in self.keys_pressed),
            nav_left=(pygame.K_a in self.keys_pressed) or (not share_kb and pygame.K_LEFT in self.keys_pressed),
            nav_right=(pygame.K_d in self.keys_pressed) or (not share_kb and pygame.K_RIGHT in self.keys_pressed),
            nav_up=(pygame.K_w in self.keys_pressed) or (not share_kb and pygame.K_UP in self.keys_pressed),
            nav_down=(pygame.K_s in self.keys_pressed) or (not share_kb and pygame.K_DOWN in self.keys_pressed),
        )

    def _kb_p2(self) -> PlayerInput:
        """Fallback right-side keyboard controls for Player 2 when 0 gamepads are connected."""
        left = self.held(pygame.K_LEFT)
        right = self.held(pygame.K_RIGHT)
        up = self.held(pygame.K_UP)
        down = self.held(pygame.K_DOWN)
        return PlayerInput(
            move_x=(1 if right else 0) - (1 if left else 0),
            move_y=(1 if down else 0) - (1 if up else 0),
            crouch_held=down,
            jump_pressed=any(k in self.keys_pressed for k in (pygame.K_UP, pygame.K_RSHIFT, pygame.K_KP0)),
            melee_pressed=any(k in self.keys_pressed for k in (pygame.K_KP1, pygame.K_COMMA, pygame.K_m)),
            sprint_held=self.held(pygame.K_RCTRL, pygame.K_KP_ENTER),
            ability_pressed=any(k in self.keys_pressed for k in (pygame.K_KP2, pygame.K_PERIOD)),
            ability_held=self.held(pygame.K_KP2, pygame.K_PERIOD),
            switch_spell_pressed=any(k in self.keys_pressed for k in (pygame.K_KP3, pygame.K_SLASH)),
            switch_spell_dir=1 if any(k in self.keys_pressed for k in (pygame.K_KP3, pygame.K_SLASH)) else 0,
            interact_pressed=any(k in self.keys_pressed for k in (pygame.K_KP4, pygame.K_SEMICOLON)),
            interact_held=self.held(pygame.K_KP4, pygame.K_SEMICOLON),
            hood_toggle_pressed=any(k in self.keys_pressed for k in (pygame.K_KP5, pygame.K_l)),
            neon_toggle_pressed=any(k in self.keys_pressed for k in (pygame.K_KP6, pygame.K_p)),
            confirm_pressed=any(k in self.keys_pressed for k in (pygame.K_KP_ENTER, pygame.K_RSHIFT)),
            back_pressed=(pygame.K_BACKSPACE in self.keys_pressed),
            nav_left=(pygame.K_LEFT in self.keys_pressed),
            nav_right=(pygame.K_RIGHT in self.keys_pressed),
            nav_up=(pygame.K_UP in self.keys_pressed),
            nav_down=(pygame.K_DOWN in self.keys_pressed),
        )

    def get_p1_input(self) -> PlayerInput:
        """Player 1: Keyboard+Mouse (with 0 or 1 gamepad), OR Gamepad 1 + Keyboard/Mouse (with 2 gamepads)."""
        cnt = self.gamepad_count
        if cnt >= 2:
            return _merge_inputs(self._kb_p1(share_kb=False), self._slots[0].to_player_input())
        return self._kb_p1(share_kb=(cnt == 0))

    def get_p2_input(self) -> PlayerInput:
        """Player 2: Gamepad 2 (with 2 gamepads), Gamepad 1 (with 1 gamepad), or Right-Keyboard (0 gamepads)."""
        cnt = self.gamepad_count
        if cnt >= 2:
            return self._slots[1].to_player_input()
        if cnt == 1:
            return self._slots[0].to_player_input()
        return self._kb_p2()

    def p1_device_label(self) -> str:
        return "Геймпад 1 / Клав." if self.gamepad_count >= 2 else "Клавиатура + Мышь"

    def p2_device_label(self) -> str:
        if self.gamepad_count >= 2:
            return "Геймпад 2"
        if self.gamepad_count == 1:
            return "Геймпад"
        return "Стрелки + M/,/."

    # ------------------------------------------------------------------
    # Single-player unified Keyboard + Mouse + Gamepad 1 bindings
    # ------------------------------------------------------------------
    @property
    def move_x(self) -> int:
        s0 = self._slots[0]
        left = self.held(pygame.K_a, pygame.K_LEFT) or s0.lx <= -self.STICK_DEADZONE or ("dpad_left" in s0.down) or ("left" in self.touch.held_actions)
        right = self.held(pygame.K_d, pygame.K_RIGHT) or s0.lx >= self.STICK_DEADZONE or ("dpad_right" in s0.down) or ("right" in self.touch.held_actions)
        return (1 if right else 0) - (1 if left else 0)

    @property
    def move_y(self) -> int:
        s0 = self._slots[0]
        up = self.held(pygame.K_w, pygame.K_UP) or s0.ly <= -self.STICK_DEADZONE or ("dpad_up" in s0.down) or ("jump" in self.touch.held_actions)
        down = self.held(pygame.K_s, pygame.K_DOWN) or s0.ly >= self.STICK_DEADZONE or ("dpad_down" in s0.down) or ("crouch" in self.touch.held_actions)
        return (1 if down else 0) - (1 if up else 0)

    @property
    def crouch_held(self) -> bool:
        s0 = self._slots[0]
        return self.held(pygame.K_s, pygame.K_DOWN) or s0.ly >= self.CROUCH_DEADZONE or ("dpad_down" in s0.down) or ("crouch" in self.touch.held_actions)

    @property
    def jump_pressed(self) -> bool:
        kb_jump = any(k in self.keys_pressed for k in (pygame.K_SPACE, pygame.K_w, pygame.K_UP))
        return kb_jump or self.gp_pressed("a") or ("jump" in self.touch.pressed_actions)

    @property
    def melee_pressed(self) -> bool:
        return any(k in self.keys_pressed for k in (pygame.K_j, pygame.K_z)) or self.mouse_just_pressed(1) or self.gp_pressed("x") or ("melee" in self.touch.pressed_actions)

    @property
    def sprint_held(self) -> bool:
        return self.held(pygame.K_LSHIFT, pygame.K_RSHIFT) or self.gp_held("lt") or ("sprint" in self.touch.held_actions)

    @property
    def ability_pressed(self) -> bool:
        return (
            any(k in self.keys_pressed for k in (pygame.K_k, pygame.K_x))
            or self.mouse_just_pressed(3)
            or self.gp_pressed("rt")
            or self.gp_pressed("b")
            or ("ability" in self.touch.pressed_actions)
        )

    @property
    def ability_held(self) -> bool:
        return self.held(pygame.K_k, pygame.K_x) or self.mouse_held(3) or self.gp_held("rt") or self.gp_held("b") or ("ability" in self.touch.held_actions)

    @property
    def switch_spell_pressed(self) -> bool:
        return (
            any(k in self.keys_pressed for k in (pygame.K_q, pygame.K_l))
            or self.mouse_wheel_y != 0
            or self._slots[0].rstick_switched
            or self.gp_pressed("lb")
            or ("switch_spell" in self.touch.pressed_actions)
        )

    @property
    def switch_spell_dir(self) -> int:
        if self.mouse_wheel_y != 0:
            return 1 if self.mouse_wheel_y > 0 else -1
        if self._slots[0].rstick_switched:
            return self._slots[0].rstick_dir or 1
        if any(k in self.keys_pressed for k in (pygame.K_q, pygame.K_l)) or self.gp_pressed("lb") or ("switch_spell" in self.touch.pressed_actions):
            return 1
        return 0

    @property
    def interact_pressed(self) -> bool:
        return any(k in self.keys_pressed for k in (pygame.K_e, pygame.K_RETURN, pygame.K_f)) or self.gp_pressed("y") or ("interact" in self.touch.pressed_actions)

    @property
    def interact_held(self) -> bool:
        return self.held(pygame.K_e) or self.gp_held("y") or ("interact" in self.touch.held_actions)

    @property
    def confirm_pressed(self) -> bool:
        return any(k in self.keys_pressed for k in (pygame.K_RETURN, pygame.K_SPACE)) or self.gp_pressed("a")

    @property
    def back_pressed(self) -> bool:
        return (pygame.K_ESCAPE in self.keys_pressed) or self.gp_pressed("b") or self.gp_pressed("start") or ("pause" in self.touch.pressed_actions)

    @property
    def pause_pressed(self) -> bool:
        return (pygame.K_ESCAPE in self.keys_pressed) or self.gp_pressed("start") or ("pause" in self.touch.pressed_actions)

    @property
    def hood_toggle_pressed(self) -> bool:
        return any(k in self.keys_pressed for k in (pygame.K_LCTRL, pygame.K_RCTRL)) or self.gp_pressed("lb") or ("hood" in self.touch.pressed_actions)

    @property
    def neon_toggle_pressed(self) -> bool:
        return (pygame.K_c in self.keys_pressed) or self.gp_pressed("rb") or ("neon" in self.touch.pressed_actions)

    @property
    def camera_click_pressed(self) -> bool:
        return self.gp_pressed("r3") or self.gp_pressed("back")
