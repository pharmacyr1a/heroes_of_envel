"""Pure-Python 2D AABB & base Actor physics/combat entity.

Decoupled from pygame at the logic layer so mechanics can be unit-tested cleanly
and extended easily in future versions.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable, Tuple

from src.core.settings import GRAVITY, MAX_FALL_SPEED


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def left(self) -> float:
        return self.x

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def top(self) -> float:
        return self.y

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def centerx(self) -> float:
        return self.x + self.w * 0.5

    @property
    def centery(self) -> float:
        return self.y + self.h * 0.5

    def intersects(self, other: "Box") -> bool:
        return (
            self.x < other.x + other.w
            and self.x + self.w > other.x
            and self.y < other.y + other.h
            and self.y + self.h > other.y
        )

    def as_int_tuple(self) -> Tuple[int, int, int, int]:
        return (int(self.x), int(self.y), int(self.w), int(self.h))


class Actor:
    """Base side-scroller actor with gravity, platform collision, HP, shield, and slow debuffs."""

    def __init__(self, x: float, y: float, w: float, h: float, max_hp: int) -> None:
        self.x = float(x)
        self.y = float(y)
        self.w = float(w)
        self.h = float(h)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1  # 1 = right, -1 = left
        self.on_ground = False

        self.max_hp = max_hp
        self._hp: float = float(max_hp)
        self.alive = True

        self.hit_flash_timer = 0.0
        self.hurt_timer = 0.0
        self.slow_timer = 0.0
        self.slow_multiplier = 1.0  # 0.5 when chilled by Phil's Freezeball
        self.time_freeze_timer = 0.0  # 2.5s complete time-stop from Phil Lv.4 / Mourgarth Timeball!
        self.drop_through_timer = 0.0  # >0: falls through one-way platforms (Mourgarth's landing quake)
        # Stackable Cyber-Bee stinger slow: each hit slows by 1% for 2.0 seconds!
        self.stinger_slow_stacks: list[list[float]] = []

    @property
    def hp(self) -> int:
        """Rounded integer HP for HUD display while the engine tracks exact fractional _hp!"""
        if self._hp <= 0.0:
            return 0
        return max(1, int(math.floor(self._hp + 0.5)))

    @hp.setter
    def hp(self, value: float | int) -> None:
        self._hp = max(0.0, float(value))

    @property
    def exact_hp(self) -> float:
        return self._hp

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)

    @property
    def stinger_slow_percent(self) -> float:
        return min(0.65, sum(st[1] for st in self.stinger_slow_stacks))

    @property
    def is_slowed(self) -> bool:
        return self.slow_timer > 0.0 or len(self.stinger_slow_stacks) > 0

    @property
    def is_time_frozen(self) -> bool:
        return self.time_freeze_timer > 0.0

    def apply_time_freeze(self, duration: float = 2.5) -> None:
        """Completely freezes any actor in time for `duration` seconds (Phil Lv.4 Timeball!)."""
        if duration > 0.0 and self.alive:
            self.time_freeze_timer = max(self.time_freeze_timer, float(duration))
            self.vx = 0.0

    def speed_scale(self) -> float:
        if self.time_freeze_timer > 0.0:
            return 0.0
        base = self.slow_multiplier if self.slow_timer > 0.0 else 1.0
        if self.stinger_slow_stacks:
            base *= max(0.35, 1.0 - self.stinger_slow_percent)
        return base

    def apply_stinger_slow(self, percent: float = 0.01, duration: float = 2.0) -> None:
        """Each Cyber-Bee stinger hit adds -1% speed for 2.0s (independently expiring stacks)."""
        self.stinger_slow_stacks.append([duration, percent])

    def apply_slow(self, multiplier: float = 0.5, duration: float = 5.0) -> None:
        self.slow_multiplier = min(self.slow_multiplier, multiplier) if self.slow_timer > 0 else multiplier
        self.slow_timer = max(self.slow_timer, duration)

    def clear_slow(self) -> bool:
        """Removes any active Freezeball slow (e.g., when hit by Fireball). Returns True if thawed."""
        was_slowed = self.slow_timer > 0.0
        self.slow_timer = 0.0
        self.slow_multiplier = 1.0
        return was_slowed

    def update_status_timers(self, dt: float) -> None:
        if self.hit_flash_timer > 0.0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)
        if self.hurt_timer > 0.0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
        if self.slow_timer > 0.0:
            self.slow_timer = max(0.0, self.slow_timer - dt)
            if self.slow_timer == 0.0:
                self.slow_multiplier = 1.0
        if self.time_freeze_timer > 0.0:
            self.time_freeze_timer = max(0.0, self.time_freeze_timer - dt)
        if self.stinger_slow_stacks:
            for st in self.stinger_slow_stacks:
                st[0] -= dt
            self.stinger_slow_stacks = [st for st in self.stinger_slow_stacks if st[0] > 0.0]

    def move_and_collide(
        self,
        dt: float,
        solids: Iterable[Box],
        one_way_platforms: Iterable[Box],
        world_width: float,
    ) -> None:
        # Horizontal movement
        self.x += self.vx * dt
        if self.x < 8:
            self.x = 8
            self.vx = 0.0
        elif self.x + self.w > world_width - 8:
            self.x = world_width - 8 - self.w
            self.vx = 0.0

        solids_list = list(solids)
        my_box = self.box
        for solid in solids_list:
            if my_box.intersects(solid):
                # Smooth auto-step-up for low stair treads (<= 6 px, e.g. Level 16/21 mining shaft steps!)
                step_h = my_box.bottom - solid.top
                if self.on_ground and 0.0 < step_h <= 6.0 and self.vy >= 0.0:
                    stepped = Box(self.x, solid.top - self.h, self.w, self.h)
                    if not any(stepped.intersects(other) for other in solids_list if other is not solid):
                        self.y = solid.top - self.h
                        my_box = self.box
                        continue
                if self.vx > 0:
                    self.x = solid.left - self.w
                elif self.vx < 0:
                    self.x = solid.right
                self.vx = 0.0
                my_box = self.box

        # Gravity + vertical movement
        prev_bottom = self.y + self.h
        self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)
        self.y += self.vy * dt
        self.on_ground = False

        my_box = self.box
        for solid in solids_list:
            if my_box.intersects(solid):
                if self.vy >= 0:
                    self.y = solid.top - self.h
                    self.vy = 0.0
                    self.on_ground = True
                elif self.vy < 0:
                    self.y = solid.bottom
                    self.vy = 0.0
                my_box = self.box

        # One-way platforms (land from above) — skipped while shaken off by a quake
        if self.drop_through_timer > 0.0:
            self.drop_through_timer = max(0.0, self.drop_through_timer - dt)
        elif self.vy >= 0:
            for plat in one_way_platforms:
                if (
                    prev_bottom <= plat.top + 3
                    and self.y + self.h >= plat.top
                    and self.x + self.w > plat.left + 2
                    and self.x < plat.right - 2
                ):
                    self.y = plat.top - self.h
                    self.vy = 0.0
                    self.on_ground = True
                    break
