"""Base Scene contract with separate 16-bit world and 32-bit HD UI render passes."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame
    from src.core.engine import GameEngine


class Scene:
    def __init__(self, engine: "GameEngine") -> None:
        self.engine = engine

    def on_enter(self) -> None:
        pass

    def on_exit(self) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    def render(self, surface: "pygame.Surface") -> None:
        """Draws the 16-bit pixel-art world onto the 480x270 canvas."""
        pass

    def render_ui(self, ui_surface: "pygame.Surface") -> None:
        """Draws crisp 32-bit HD UI, panels, and typography onto the 960x540 overlay."""
        pass
