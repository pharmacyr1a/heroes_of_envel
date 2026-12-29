"""Straight-line projectiles (Kira's bolts, Phil's Fireball & Freezeball)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from src.entities.actor import Box


@dataclass
class Projectile:
    kind: str  # "bolt", "fireball", "freezeball", "energyball", "jet_bolt", "vell_arrow"
    x: float
    y: float
    vx: float
    damage: int
    owner_id: str
    vy: float = 0.0
    w: float = 10.0
    h: float = 5.0
    max_range: float = 340.0
    slow_factor: Optional[float] = None  # 0.5 for Freezeball
    slow_duration: float = 5.0
    clears_slow: bool = False  # True for Fireball (melts Freezeball slow!)
    robot_damage_mult: float = 1.0  # 2.0 for Phil Lv.3 Energyball (x2 vs robotic enemies!)
    hit_side_override: Optional[str] = None  # "top" for Vell arrows shot downward from Tier 2!
    petrify_duration: float = 0.0  # >0 turns hit target to stone (Level 12 boss eye bullets = 2.5s!)
    time_freeze_duration: float = 0.0  # >0 freezes ANY target in time for 2.5s (Phil Lv.4 & Mourgarth Timeball!)
    lifesteal_owner: bool = False  # True for Mourgarth's Masha-Guitar lifesteal soundwaves!
    drop_after: float = 0.0  # Distance traveled straight before gravity gently drops projectile (Kira bolts!)
    drop_gravity: float = 0.0
    traveled: float = 0.0
    alive: bool = True
    anim_time: float = 0.0

    @property
    def facing(self) -> int:
        return 1 if self.vx >= 0 else -1

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)

    def update(self, dt: float) -> None:
        """Straight-line flight, with optional late-range gravity drop (e.g. Kira bolts landing at screen edge)."""
        if self.drop_after > 0.0 and self.traveled >= self.drop_after:
            self.vy += self.drop_gravity * dt
        dx = self.vx * dt
        dy = self.vy * dt
        self.x += dx
        self.y += dy
        self.traveled += math.hypot(dx, dy)
        self.anim_time += dt
        if self.traveled >= self.max_range:
            self.alive = False
