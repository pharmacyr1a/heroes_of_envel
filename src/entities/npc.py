"""Backvit helper NPC state and interaction logic."""

from __future__ import annotations

from dataclasses import dataclass

from src.entities.actor import Box


@dataclass
class BackvitNPC:
    x: float
    y: float
    w: float = 20.0
    h: float = 38.0
    facing: int = 1
    visible: bool = True
    talking: bool = False
    appear_timer: float = 0.0

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)

    def teleport_near(self, target_x: float, ground_y: float, world_width: float) -> None:
        offset = 54.0 if target_x < world_width - 140 else -74.0
        self.x = max(24.0, min(world_width - 48.0, target_x + offset))
        self.y = ground_y - self.h
        self.facing = -1 if target_x < self.x else 1
        self.visible = True
        self.appear_timer = 0.55

    def is_player_near(self, player_box: Box, radius: float = 52.0) -> bool:
        if not self.visible:
            return False
        return abs(player_box.centerx - self.box.centerx) <= radius and abs(player_box.centery - self.box.centery) <= 44.0

    def update(self, dt: float, player_box: Box) -> None:
        if self.appear_timer > 0.0:
            self.appear_timer = max(0.0, self.appear_timer - dt)
        if self.visible:
            self.facing = 1 if player_box.centerx >= self.box.centerx else -1

    @property
    def anim_key(self) -> str:
        if self.appear_timer > 0.0:
            return "appear"
        return "talk" if self.talking else "idle"
