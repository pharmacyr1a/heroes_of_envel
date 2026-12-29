"""High-resolution 32-bit crisp font renderer with LRU surface caching for locked 60 FPS."""

from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List, Tuple

import pygame

from src.core.settings import FONTS_DIR, PALETTE, UI_SCALE

_FONT_CANDIDATES = (
    "segoeui",
    "tahoma",
    "verdana",
    "consolas",
    "arial",
)


class FontBank:
    """Caches both fonts and pre-composed text+shadow surfaces so repeated HUD text is nearly free."""

    def __init__(self, max_cached_labels: int = 512) -> None:
        self._fonts: Dict[Tuple[int, bool], pygame.font.Font] = {}
        self._labels: OrderedDict[Tuple[str, int, bool, Tuple[int, int, int], bool], pygame.Surface] = OrderedDict()
        self._wraps: OrderedDict[Tuple[str, int, int, bool], List[str]] = OrderedDict()
        self._max_labels = max_cached_labels
        self._reg_ttf = FONTS_DIR / "envel_regular.ttf"
        self._bold_ttf = FONTS_DIR / "envel_bold.ttf"
        self._has_bundled_ttf = self._reg_ttf.exists()
        # Never call pygame.font.get_fonts() (fc-list) on Android or when bundled Cyrillic TTFs are available!
        self._font_name = "" if self._has_bundled_ttf else self._pick_font_name()

    @staticmethod
    def _pick_font_name() -> str:
        try:
            available = set(pygame.font.get_fonts())
        except Exception:
            return ""
        for name in _FONT_CANDIDATES:
            if name in available:
                return name
        return ""

    def get(self, size: int = 10, bold: bool = False) -> pygame.font.Font:
        hd_size = max(12, int(round(size * UI_SCALE * 0.94)))
        key = (hd_size, bold)
        if key not in self._fonts:
            if self._has_bundled_ttf:
                ttf = self._bold_ttf if (bold and self._bold_ttf.exists()) else self._reg_ttf
                try:
                    self._fonts[key] = pygame.font.Font(str(ttf), hd_size)
                    return self._fonts[key]
                except Exception:
                    pass
            if self._font_name:
                self._fonts[key] = pygame.font.SysFont(self._font_name, hd_size, bold=bold)
            else:
                self._fonts[key] = pygame.font.Font(None, hd_size)
        return self._fonts[key]

    def _get_label_surface(
        self,
        text: str,
        size: int,
        bold: bool,
        color: Tuple[int, int, int],
        shadow: bool,
    ) -> pygame.Surface:
        key = (text, size, bold, color, shadow)
        cached = self._labels.get(key)
        if cached is not None:
            self._labels.move_to_end(key)
            return cached

        font = self.get(size, bold)
        fg = font.render(text, True, color)
        if shadow:
            sh = font.render(text, True, (8, 6, 14))
            surf = pygame.Surface((fg.get_width() + 2, fg.get_height() + 2), pygame.SRCALPHA)
            surf.blit(sh, (2, 2))
            surf.blit(sh, (1, 1))
            surf.blit(fg, (0, 0))
        else:
            surf = fg

        self._labels[key] = surf
        if len(self._labels) > self._max_labels:
            self._labels.popitem(last=False)
        return surf

    def draw_text(
        self,
        ui_surface: pygame.Surface,
        text: str,
        pos: Tuple[int, int],
        color: Tuple[int, int, int] = PALETTE["text_light"],
        size: int = 10,
        bold: bool = False,
        shadow: bool = True,
        center: bool = False,
        right: bool = False,
    ) -> pygame.Rect:
        if not text:
            return pygame.Rect(0, 0, 0, 0)
        surf = self._get_label_surface(text, size, bold, color, shadow)
        hx, hy = int(pos[0] * UI_SCALE), int(pos[1] * UI_SCALE)
        rect = surf.get_rect()
        if center:
            rect.center = (hx, hy)
        elif right:
            rect.topright = (hx, hy)
        else:
            rect.topleft = (hx, hy)
        ui_surface.blit(surf, rect)
        return rect

    def wrap_text(self, text: str, max_virtual_width: int, size: int = 9, bold: bool = False) -> List[str]:
        key = (text, max_virtual_width, size, bold)
        cached = self._wraps.get(key)
        if cached is not None:
            self._wraps.move_to_end(key)
            return cached

        font = self.get(size, bold)
        max_hd_w = int(max_virtual_width * UI_SCALE)
        words = text.split(" ")
        lines: List[str] = []
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if font.size(candidate)[0] <= max_hd_w:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        self._wraps[key] = lines
        if len(self._wraps) > self._max_labels:
            self._wraps.popitem(last=False)
        return lines
