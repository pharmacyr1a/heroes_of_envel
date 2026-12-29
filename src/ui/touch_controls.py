"""Sleek semi-transparent virtual touchscreen controls for Android phones & tablets.

Automatically hidden on:
  - Windows / Linux desktop
  - Android TV (Leanback mode — uses TV D-Pad remote & Bluetooth/USB gamepads)
  - Whenever a physical gamepad is connected!
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Set, Tuple

import pygame

from src.core.settings import PALETTE, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH


@dataclass(frozen=True)
class TouchButton:
    action: str
    label: str
    cx: int  # Virtual 480x270 coordinates
    cy: int
    radius: int
    color: Tuple[int, int, int]
    toggle: bool = False


class TouchControlsOverlay:
    """Multi-touch virtual gamepad rendered cleanly in 960x540 HD UI space."""

    BUTTONS: Tuple[TouchButton, ...] = (
        # Left hand — movement & sprint
        TouchButton("left", "◄", 34, 232, 20, (176, 198, 232)),
        TouchButton("right", "►", 84, 232, 20, (176, 198, 232)),
        TouchButton("crouch", "▼", 59, 254, 14, (148, 168, 204)),
        TouchButton("sprint", "БЕГ", 59, 198, 14, (255, 208, 92), toggle=True),
        # Right hand — combat, jump & hero skills
        TouchButton("melee", "УДАР", 398, 236, 21, (242, 92, 82)),
        TouchButton("jump", "ПРЫЖ", 448, 224, 21, (108, 236, 146)),
        TouchButton("ability", "НАВ", 436, 180, 17, (112, 196, 255)),
        TouchButton("switch_spell", "Q", 396, 192, 14, (255, 178, 72)),
        TouchButton("interact", "E", 358, 238, 14, (255, 228, 112)),
        TouchButton("neon", "C", 364, 200, 13, (118, 246, 162)),
        TouchButton("hood", "КАП", 462, 144, 13, (192, 122, 246)),
        # Top-right pause button (cleanly left of difficulty badge!)
        TouchButton("pause", "||", 418, 16, 12, (226, 212, 176)),
    )

    def __init__(self) -> None:
        self.active: bool = False
        self.sprint_toggled: bool = False
        self._finger_to_action: Dict[int, str] = {}
        self.held_actions: Set[str] = set()
        self.pressed_actions: Set[str] = set()

    def begin_frame(self) -> None:
        self.pressed_actions.clear()

    def clear(self) -> None:
        self._finger_to_action.clear()
        self.held_actions.clear()
        self.pressed_actions.clear()

    def _hit_test(self, vx: float, vy: float) -> TouchButton | None:
        for btn in self.BUTTONS:
            dx = vx - btn.cx
            dy = vy - btn.cy
            # Generous touch radius (+4 virtual px) for comfortable thumb play!
            r = btn.radius + 4
            if dx * dx + dy * dy <= r * r:
                return btn
        return None

    def _rebuild_held(self) -> None:
        self.held_actions = set(self._finger_to_action.values())
        if self.sprint_toggled:
            self.held_actions.add("sprint")

    def handle_finger_down(self, finger_id: int, norm_x: float, norm_y: float) -> bool:
        """Returns True if the touch was consumed by a virtual gamepad button."""
        if not self.active:
            return False
        vx = norm_x * VIRTUAL_WIDTH
        vy = norm_y * VIRTUAL_HEIGHT
        btn = self._hit_test(vx, vy)
        if btn is None:
            return False
        if btn.toggle:
            self.sprint_toggled = not self.sprint_toggled
            self._rebuild_held()
            return True
        self._finger_to_action[finger_id] = btn.action
        self.pressed_actions.add(btn.action)
        self._rebuild_held()
        return True

    def handle_finger_motion(self, finger_id: int, norm_x: float, norm_y: float) -> bool:
        if not self.active or finger_id not in self._finger_to_action:
            return False
        vx = norm_x * VIRTUAL_WIDTH
        vy = norm_y * VIRTUAL_HEIGHT
        btn = self._hit_test(vx, vy)
        # Allow smooth thumb slide between Left / Right / Crouch on the D-Pad!
        if btn is not None and btn.action in ("left", "right", "crouch") and self._finger_to_action[finger_id] in ("left", "right", "crouch"):
            if btn.action != self._finger_to_action[finger_id]:
                self._finger_to_action[finger_id] = btn.action
                self.pressed_actions.add(btn.action)
                self._rebuild_held()
        return True

    def handle_finger_up(self, finger_id: int) -> bool:
        if finger_id in self._finger_to_action:
            del self._finger_to_action[finger_id]
            self._rebuild_held()
            return True
        return False

    def render(self, ui_surface: pygame.Surface, fonts) -> None:
        if not self.active:
            return
        overlay = pygame.Surface(ui_surface.get_size(), pygame.SRCALPHA)
        for btn in self.BUTTONS:
            is_on = (btn.action in self.held_actions) or (btn.toggle and self.sprint_toggled)
            cx = btn.cx * UI_SCALE
            cy = btn.cy * UI_SCALE
            r = btn.radius * UI_SCALE
            bg_alpha = 150 if is_on else 84
            rim_alpha = 235 if is_on else 148
            fill_c = (
                min(255, btn.color[0] // 2 + 24),
                min(255, btn.color[1] // 2 + 24),
                min(255, btn.color[2] // 2 + 24),
                bg_alpha,
            ) if is_on else (16, 18, 28, bg_alpha)
            pygame.draw.circle(overlay, fill_c, (cx, cy), r)
            pygame.draw.circle(overlay, (*btn.color, rim_alpha), (cx, cy), r, 3 if is_on else 2)
        ui_surface.blit(overlay, (0, 0))
        for btn in self.BUTTONS:
            is_on = (btn.action in self.held_actions) or (btn.toggle and self.sprint_toggled)
            col = (255, 252, 232) if is_on else PALETTE["text_light"]
            sz = 9 if len(btn.label) <= 2 else 6
            fonts.draw_text(ui_surface, btn.label, (btn.cx, btn.cy), color=col, size=sz, bold=True, center=True)
