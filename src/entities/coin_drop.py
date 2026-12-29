"""Physical animated gold coins dropped by defeated enemies (v0.19.0!).
- Smoothly pop out in a celebratory arc, bounce off ground & platforms with golden sparkles,
  spin continuously, magnetize gently into the hero when nearby, and vanish harmlessly if
  they fall into an abyss or water so level completion can NEVER softlock!"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Optional

from src.entities.actor import Box

COIN_GRAVITY = 580.0


@dataclass
class CoinDrop:
    x: float
    y: float
    vx: float
    vy: float
    value: int = 1
    big: bool = False
    w: float = 10.0
    h: float = 10.0
    anim_time: float = 0.0
    age: float = 0.0
    pickup_delay: float = 0.16
    bounces: int = 0
    on_ground: bool = False
    collected: bool = False
    lost_in_abyss: bool = False
    just_bounced: bool = False
    is_magnetized: bool = False

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)

    @property
    def centerx(self) -> float:
        return self.x + self.w * 0.5

    @property
    def centery(self) -> float:
        return self.y + self.h * 0.5

    def update(
        self,
        dt: float,
        player_box: Box,
        solids: List[Box],
        platforms: List[Box],
        world_width: float,
        abyss_y: float,
        water_y: Optional[float] = None,
    ) -> bool:
        """Advances coin physics & pickup check. Returns True on the frame the player collects it."""
        self.just_bounced = False
        if self.collected or self.lost_in_abyss:
            return False

        self.age += dt
        self.anim_time += dt

        # Smooth magnetic pull once the coin has popped out cleanly so picking up feels snappy & rewarding!
        self.is_magnetized = False
        dx_p = player_box.centerx - self.centerx
        dy_p = player_box.centery - self.centery
        dist_p = math.hypot(dx_p, dy_p)
        if self.age >= self.pickup_delay:
            if dist_p <= 22.0 or self.box.intersects(player_box):
                self.collected = True
                return True
            if dist_p <= 56.0:
                self.is_magnetized = True
                # Smooth homing arc straight into the hero (never overshoots or orbits!)
                spd = 175.0 + 220.0 * (1.0 - dist_p / 56.0)
                tx_v = (dx_p / max(1.0, dist_p)) * spd
                ty_v = (dy_p / max(1.0, dist_p)) * spd
                blend = min(1.0, dt * 14.0)
                self.vx += (tx_v - self.vx) * blend
                self.vy += (ty_v - self.vy) * blend
                self.on_ground = False

        if not self.on_ground:
            self.vy = min(460.0, self.vy + COIN_GRAVITY * dt)
            # Horizontal move + bounce off world bounds AND solid walls/closed gates (e.g. Level 7 Toll Gate!)
            prev_bottom = self.y + self.h
            old_x = self.x
            self.x += self.vx * dt
            if self.x < 16.0:
                self.x = 16.0
                self.vx = abs(self.vx) * 0.55
            elif self.x + self.w > world_width - 16.0:
                self.x = world_width - 16.0 - self.w
                self.vx = -abs(self.vx) * 0.55
            cb_h = self.box
            for s in solids:
                if cb_h.intersects(s) and prev_bottom > s.top + 8.0:
                    if old_x + self.w <= s.left + 2.0:
                        self.x = s.left - self.w - 1.0
                        self.vx = -abs(self.vx) * 0.55
                    elif old_x >= s.right - 2.0:
                        self.x = s.right + 1.0
                        self.vx = abs(self.vx) * 0.55
                    cb_h = self.box

            # Vertical move + bounce off solids & one-way platforms
            self.y += self.vy * dt
            landed_top: Optional[float] = None
            if self.vy >= 0.0:
                cb = self.box
                for s in solids:
                    if cb.right > s.left + 1.0 and cb.left < s.right - 1.0:
                        if prev_bottom <= s.top + 8.0 and cb.bottom >= s.top:
                            if landed_top is None or s.top < landed_top:
                                landed_top = s.top
                for p in platforms:
                    if cb.right > p.left + 1.0 and cb.left < p.right - 1.0:
                        if prev_bottom <= p.top + 8.0 and cb.bottom >= p.top:
                            if landed_top is None or p.top < landed_top:
                                landed_top = p.top
            if landed_top is not None:
                self.y = landed_top - self.h
                if abs(self.vy) > 68.0 and self.bounces < 3:
                    self.vy = -abs(self.vy) * 0.44
                    self.vx *= 0.66
                    self.bounces += 1
                    self.just_bounced = True
                else:
                    self.vy = 0.0
                    self.vx *= 0.5
                    if abs(self.vx) < 12.0:
                        self.vx = 0.0
                        self.on_ground = True
        else:
            # Check if supporting platform disappeared (e.g. Ravine/Void/TV-cube!)
            supported = False
            probe = Box(self.x + 1.0, self.y + self.h - 1.0, max(2.0, self.w - 2.0), 4.0)
            for s in solids:
                if probe.intersects(s):
                    supported = True
                    break
            if not supported:
                for p in platforms:
                    if probe.intersects(p):
                        supported = True
                        break
            if not supported:
                self.on_ground = False

        # Fall into abyss / sewer water -> coin is lost forever and NEVER blocks level completion!
        if self.y > abyss_y or (water_y is not None and self.y + self.h >= water_y + 4.0):
            self.lost_in_abyss = True
            return False

        return False


def spawn_coin_fountain(x: float, y: float, total_value: int = 1, spread_x: float = 72.0) -> List[CoinDrop]:
    """Creates a smooth physical coin drop (1 coin for normal foes, or a dazzling 21-coin fountain for 101-coin Piggy Bank!)."""
    if total_value <= 0:
        return []
    drops: List[CoinDrop] = []
    if total_value <= 5:
        for i in range(total_value):
            vx = random.uniform(-spread_x, spread_x) if total_value > 1 else random.uniform(-42.0, 42.0)
            vy = random.uniform(-225.0, -175.0)
            drops.append(
                CoinDrop(
                    x=x - 5.0 + random.uniform(-4.0, 4.0),
                    y=y - 5.0,
                    vx=vx,
                    vy=vy,
                    value=1,
                    big=False,
                    w=10.0,
                    h=10.0,
                    anim_time=random.uniform(0.0, 1.0),
                )
            )
        return drops

    # Rich fountain (e.g., 101 coins from Piggy Bank Boss = 20 gleaming 5-coin pieces + 1 classic 1-coin piece = EXACTLY 101!)
    big_count = total_value // 5
    rem = total_value % 5
    pieces = [(5, True)] * big_count + [(1, False)] * rem
    n = len(pieces)
    for idx, (val, is_big) in enumerate(pieces):
        frac = (idx / max(1, n - 1)) * 2.0 - 1.0  # -1..+1 fan arc
        vx = frac * max(115.0, spread_x) + random.uniform(-22.0, 22.0)
        vy = random.uniform(-295.0, -195.0) - (1.0 - abs(frac)) * 45.0
        sz = 14.0 if is_big else 10.0
        drops.append(
            CoinDrop(
                x=x - sz * 0.5 + random.uniform(-10.0, 10.0),
                y=y - sz * 0.5 + random.uniform(-6.0, 4.0),
                vx=vx,
                vy=vy,
                value=val,
                big=is_big,
                w=sz,
                h=sz,
                anim_time=random.uniform(0.0, 1.2),
                pickup_delay=0.28 + idx * 0.012,
            )
        )
    return drops
