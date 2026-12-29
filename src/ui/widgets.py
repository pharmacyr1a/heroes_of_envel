"""Reusable 32-bit HD dark-fantasy UI drawing helpers (rendered on 960x540 overlay)."""

from __future__ import annotations

from typing import Tuple

import pygame

from src.core.fonts import FontBank
from src.core.settings import GAME_VERSION, PALETTE, UI_SCALE


_PANEL_FILL_CACHE: dict[tuple[int, int, Tuple[int, int, int], int], pygame.Surface] = {}


def scale_rect(rect: pygame.Rect) -> pygame.Rect:
    return pygame.Rect(rect.x * UI_SCALE, rect.y * UI_SCALE, rect.w * UI_SCALE, rect.h * UI_SCALE)


def draw_panel(
    ui_surface: pygame.Surface,
    rect: pygame.Rect,
    bg: Tuple[int, int, int] = PALETTE["panel_dark"],
    border: Tuple[int, int, int] = PALETTE["panel_border"],
    accent_top: Tuple[int, int, int] | None = None,
    alpha: int = 228,
) -> None:
    """Clean, subtractive HD panel (gemini-frontend-design & research-visuals principles):
    deep matte tint for WCAG AA text contrast, crisp 1px outer hairline, and subtle top accent —
    zero noisy double-box cages or corner rivet clutter."""
    r = scale_rect(rect)
    # Soft drop shadow underneath for crisp figure-ground lift over bright or busy levels
    sh_key = (r.w, r.h, (4, 6, 12), 78)
    shadow = _PANEL_FILL_CACHE.get(sh_key)
    if shadow is None:
        if len(_PANEL_FILL_CACHE) > 128:
            _PANEL_FILL_CACHE.clear()
        shadow = pygame.Surface((r.w, r.h))
        if pygame.display.get_surface() is not None:
            shadow = shadow.convert()
        shadow.fill((4, 6, 12))
        shadow.set_alpha(78)
        _PANEL_FILL_CACHE[sh_key] = shadow
    ui_surface.blit(shadow, (r.x + 2, r.y + 3))

    key = (r.w, r.h, bg, alpha)
    panel = _PANEL_FILL_CACHE.get(key)
    if panel is None:
        if len(_PANEL_FILL_CACHE) > 128:
            _PANEL_FILL_CACHE.clear()
        panel = pygame.Surface((r.w, r.h))
        if pygame.display.get_surface() is not None:
            panel = panel.convert()
        panel.fill(bg)
        panel.set_alpha(alpha)
        _PANEL_FILL_CACHE[key] = panel
    ui_surface.blit(panel, r.topleft)

    # Crisp 1px architectural border (2px only when explicitly gold/accent highlighted)
    bw = 2 if border == PALETTE["panel_gold"] else 1
    pygame.draw.rect(ui_surface, border, r, bw)
    if accent_top is not None:
        pygame.draw.line(ui_surface, accent_top, (r.x + 1, r.y + 1), (r.right - 2, r.y + 1), 3)


def draw_menu_button(
    ui_surface: pygame.Surface,
    fonts: FontBank,
    rect: pygame.Rect,
    label: str,
    selected: bool,
    disabled: bool = False,
) -> None:
    if disabled:
        bg = (14, 16, 24)
        border = (42, 46, 58)
        text_c = (102, 106, 120)
        alpha = 185
    elif selected:
        bg = (34, 24, 42)
        border = PALETTE["panel_gold"]
        text_c = PALETTE["text_gold"]
        alpha = 242
    else:
        bg = (12, 15, 24)
        border = (54, 62, 82)
        text_c = (228, 232, 242)
        alpha = 204

    draw_panel(ui_surface, rect, bg=bg, border=border, accent_top=None, alpha=alpha)
    if selected:
        # Clean vertical gold focus bar along the left edge + crisp pointer
        r = scale_rect(rect)
        pygame.draw.rect(ui_surface, PALETTE["panel_gold"], (r.x + 2, r.y + 4, 4, r.h - 8))
        px = (rect.x + 9) * UI_SCALE
        py = rect.centery * UI_SCALE
        pygame.draw.polygon(ui_surface, PALETTE["text_gold"], [(px, py - 5), (px + 7, py), (px, py + 5)])
    fonts.draw_text(
        ui_surface,
        label,
        (rect.x + 18 if selected else rect.x + 12, rect.centery - 6),
        color=text_c,
        size=10,
        bold=selected,
    )


def draw_title_logo(ui_surface: pygame.Surface, fonts: FontBank, center_x: int, top_y: int) -> None:
    """Monumental, clean display title for 'HEROES OF ENVEL' — no version stamps or heavy chrome."""
    cx = center_x * UI_SCALE
    ty = top_y * UI_SCALE

    # Subtle architectural hairline rule beneath the monumental title
    pygame.draw.line(ui_surface, (76, 186, 196), (cx - 190, ty + 62), (cx + 190, ty + 62), 1)
    pygame.draw.line(ui_surface, PALETTE["panel_gold"], (cx - 96, ty + 62), (cx + 96, ty + 62), 2)

    # Deep contrast shadow + radiant warm gold display lettering
    fonts.draw_text(ui_surface, "HEROES OF ENVEL", (center_x + 2, top_y + 15), color=(14, 16, 28), size=25, bold=True, shadow=False, center=True)
    fonts.draw_text(ui_surface, "HEROES OF ENVEL", (center_x, top_y + 13), color=(252, 224, 134), size=25, bold=True, shadow=True, center=True)
