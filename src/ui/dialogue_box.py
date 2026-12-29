"""Crisp 32-bit HD typewriter RPG dialogue box featuring Backvit's dark-fantasy portrait."""

from __future__ import annotations

from typing import Dict, List, Optional

import pygame

from src.core.audio import AudioManager
from src.core.fonts import FontBank
from src.core.settings import PALETTE, UI_SCALE, VIRTUAL_HEIGHT, VIRTUAL_WIDTH
from src.ui.widgets import draw_panel


class DialogueBox:
    """Displays crisp Russian dialogue with typewriter reveal and scaled pixel portrait."""

    def __init__(self, portrait: pygame.Surface | None = None) -> None:
        self.portrait = (
            pygame.transform.scale(portrait, (portrait.get_width() * UI_SCALE, portrait.get_height() * UI_SCALE))
            if portrait is not None
            else None
        )
        self.speaker_portraits: Dict[str, pygame.Surface] = {}
        self.lines: List[str] = []
        self.index = 0
        self.visible_chars = 0.0
        self.chars_per_sec = 55.0
        self.active = False
        self._blip_accum = 0
        self._blink_timer = 0.0
        self._open_anim = 1.0

    def set_portrait(self, portrait: pygame.Surface | None) -> None:
        self.portrait = (
            pygame.transform.scale(portrait, (portrait.get_width() * UI_SCALE, portrait.get_height() * UI_SCALE))
            if portrait is not None
            else None
        )

    def set_speaker_portraits(self, mapping: Dict[str, Optional[pygame.Surface]]) -> None:
        self.speaker_portraits = {
            prefix: pygame.transform.scale(surf, (surf.get_width() * UI_SCALE, surf.get_height() * UI_SCALE))
            for prefix, surf in mapping.items()
            if surf is not None
        }

    def _active_portrait_for_line(self, line: str) -> Optional[pygame.Surface]:
        for prefix, surf in self.speaker_portraits.items():
            if line.startswith(prefix):
                return surf
        return self.portrait

    def start(self, lines: List[str], portrait: pygame.Surface | None = None) -> None:
        if not lines:
            return
        if portrait is not None:
            self.set_portrait(portrait)
        self.lines = list(lines)
        self.index = 0
        self.visible_chars = 0.0
        self.active = True
        self._blip_accum = 0
        self._open_anim = 0.0

    @property
    def current_line(self) -> str:
        if 0 <= self.index < len(self.lines):
            return self.lines[self.index]
        return ""

    @property
    def line_complete(self) -> bool:
        return int(self.visible_chars) >= len(self.current_line)

    def advance(self, audio: AudioManager) -> None:
        if not self.active:
            return
        if not self.line_complete:
            self.visible_chars = float(len(self.current_line))
            return
        self.index += 1
        audio.play("ui_move", 0.7)
        if self.index >= len(self.lines):
            self.active = False
            self.lines.clear()
        else:
            self.visible_chars = 0.0

    def update(self, dt: float, audio: AudioManager) -> None:
        if not self.active:
            return
        self._blink_timer += dt
        if self._open_anim < 1.0:
            self._open_anim = min(1.0, self._open_anim + dt * 6.5)
        if not self.line_complete:
            prev = int(self.visible_chars)
            self.visible_chars = min(float(len(self.current_line)), self.visible_chars + self.chars_per_sec * dt)
            if int(self.visible_chars) > prev:
                self._blip_accum += 1
                if self._blip_accum >= 5:
                    self._blip_accum = 0
                    audio.play("talk_blip", 0.4)

    def render(self, ui_surface: pygame.Surface, fonts: FontBank) -> None:
        if not self.active:
            return
        ease = 1.0 - (1.0 - self._open_anim) ** 3
        slide_y = int(round((1.0 - ease) * 16.0))
        box_rect = pygame.Rect(18, VIRTUAL_HEIGHT - 64 + slide_y, VIRTUAL_WIDTH - 36, 56)
        draw_panel(ui_surface, box_rect, bg=(14, 14, 22), border=PALETTE["panel_gold"], accent_top=(156, 36, 44), alpha=int(244 * ease))

        text_x = box_rect.x + 8
        active_portrait = self._active_portrait_for_line(self.current_line)
        if active_portrait is not None:
            ui_surface.blit(active_portrait, ((box_rect.x + 6) * UI_SCALE, (box_rect.y + 6) * UI_SCALE))
            text_x = box_rect.x + 56

        shown = self.current_line[: int(self.visible_chars)]
        wrapped = fonts.wrap_text(shown, box_rect.right - text_x - 10, size=10)
        for i, wline in enumerate(wrapped[:3]):
            is_speaker = i == 0 and ":" in wline[:16]
            if wline.startswith(("Ящерица:", "Саламандра:")):
                color = PALETTE["vic_green"]
            elif wline.startswith("Фермер:"):
                color = (212, 166, 224)
            elif wline.startswith("Моргарт:"):
                color = (58, 242, 232)
            elif wline.startswith("Мира:"):
                color = (188, 128, 248)
            elif wline.startswith("Бром:"):
                color = (108, 198, 255)
            elif wline.startswith("Зик:"):
                color = (255, 186, 98)
            elif wline.startswith("Герой:"):
                color = (138, 246, 178)
            else:
                color = PALETTE["text_gold"] if is_speaker else PALETTE["text_light"]
            fonts.draw_text(ui_surface, wline, (text_x, box_rect.y + 7 + i * 14), color=color, size=10)

        if self.line_complete and int(self._blink_timer * 3) % 2 == 0:
            fonts.draw_text(
                ui_surface,
                "[Enter / E] Далее >>",
                (box_rect.right - 8, box_rect.bottom - 13),
                color=PALETTE["text_gold"],
                size=8,
                bold=True,
                right=True,
            )
