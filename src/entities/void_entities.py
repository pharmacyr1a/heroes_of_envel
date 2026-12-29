"""Level 10 (Unknown location) entities:
- VoidPlatform: 22 challenging, narrow, chaotically moving cosmic glitch platforms — ALL collapse
  like Level 9's Blue pillars (0.85s timer) with zero bees!
- ChupacabraActor: mischievous red-and-white furred thief who pops out on the cosmic landing platform,
  steals Art's sword (if playing as Art!), flees rightward across the moving platforms, and apologizes
  & runs off once cornered and caught on the far right platform!
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Optional

from src.entities.actor import Box


@dataclass
class VoidPlatform:
    """Chaotically moving cosmic glitch platform — EVERY platform collapses 0.85s after stepping on it!"""

    index: int
    base_x: float
    base_y: float
    w: float
    h: float
    amp_x: float
    amp_y: float
    freq_x: float
    freq_y: float
    phase_x: float
    phase_y: float
    collapse_duration: float = 0.85

    x: float = 0.0
    y: float = 0.0
    dx: float = 0.0
    dy: float = 0.0
    time: float = 0.0
    state: str = "active"  # active | shaking | fallen
    collapse_timer: float = 0.0
    respawn_timer: float = 0.0
    fall_offset: float = 0.0
    flash_timer: float = 0.0

    def __post_init__(self) -> None:
        self.x = self.base_x + math.sin(self.phase_x) * self.amp_x
        self.y = self.base_y + math.sin(self.phase_y) * self.amp_y

    @property
    def solid_active(self) -> bool:
        return self.state in ("active", "shaking")

    @property
    def top_box(self) -> Box:
        return Box(self.x, self.y + self.fall_offset, self.w, self.h)

    def update(self, dt: float) -> Optional[str]:
        self.time += dt
        if self.flash_timer > 0.0:
            self.flash_timer = max(0.0, self.flash_timer - dt)

        prev_x, prev_y = self.x, self.y
        if self.state in ("active", "shaking"):
            ox = math.sin(self.time * self.freq_x + self.phase_x) * self.amp_x + math.cos(
                self.time * self.freq_x * 1.57 + self.phase_y
            ) * (self.amp_x * 0.30)
            oy = math.sin(self.time * self.freq_y + self.phase_y) * self.amp_y + math.sin(
                self.time * self.freq_y * 1.43 + self.phase_x
            ) * (self.amp_y * 0.25)
            self.x = self.base_x + ox
            self.y = max(118.0, min(228.0, self.base_y + oy))
            self.dx = self.x - prev_x
            self.dy = self.y - prev_y

        if self.state == "shaking":
            self.collapse_timer -= dt
            if self.collapse_timer <= 0.0:
                self.state = "fallen"
                self.respawn_timer = 4.2
                self.fall_offset = 0.0
                self.dx = 0.0
                self.dy = 0.0
                return "collapsed"
        elif self.state == "fallen":
            self.dx = 0.0
            self.dy = 0.0
            self.fall_offset += 330.0 * dt
            self.respawn_timer -= dt
            if self.respawn_timer <= 0.0:
                self.state = "active"
                self.fall_offset = 0.0
                self.collapse_timer = 0.0
        return None

    def on_player_step(self, peaceful: bool = False) -> Optional[str]:
        # Level 10 rework: moving cosmic platforms stay solid and NEVER collapse under the player!
        return None


def generate_void_platforms(rng: Optional[random.Random] = None) -> List[VoidPlatform]:
    """Generates 22 challenging, narrow, chaotically moving cosmic platforms (ALL collapse on step!)."""
    r = rng if rng is not None else random.Random()
    platforms: List[VoidPlatform] = []
    for i in range(22):
        base_x = 398.0 + i * 77.0
        base_y = 172.0 + ((i % 3) - 1) * 14.0 + r.uniform(-6.0, 6.0)
        platforms.append(
            VoidPlatform(
                index=i,
                base_x=base_x,
                base_y=base_y,
                w=34.0,
                h=16.0,
                amp_x=r.uniform(15.0, 23.0),
                amp_y=r.uniform(17.0, 29.0),
                freq_x=r.uniform(1.18, 2.22),
                freq_y=r.uniform(1.22, 2.35),
                phase_x=r.uniform(0.0, math.tau),
                phase_y=r.uniform(0.0, math.tau),
                collapse_duration=0.85,
            )
        )
    return platforms


class ChupacabraActor:
    """Mischievous cosmic out-of-bounds thief on Level 10 (Unknown location)!
    - Pops onto the landing cosmic platform after the player falls through the forest textures.
    - If playing as Art: dashes in, steals Art's sword, and runs rightward across the collapsing platforms!
    - If playing as other heroes: startles & flees rightward across the collapsing platforms!
    - Once caught on the far right platform: returns Art's sword (if Art), apologizes, and dashes away!
    """

    def __init__(self, x: float = 280.0, y: float = 176.0) -> None:
        self.x = float(x)
        self.y = float(y)
        self.w = 24.0
        self.h = 34.0
        self.facing = -1
        # States: hidden | pop_in | steal_dash | chase | cornered | apologize | flee_away | gone
        self.state = "hidden"
        self.state_timer = 0.0
        self.has_stolen_sword = False
        self.hop_phase = 0.0
        self.base_y = float(y)
        self.pending_sfx: list[str] = []

    @property
    def visible(self) -> bool:
        return self.state not in ("hidden", "gone")

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)

    @property
    def anim_key(self) -> str:
        if self.state == "apologize":
            return "apologize"
        if self.state in ("steal_dash", "chase", "flee_away"):
            return "run"
        return "idle"

    def update(self, dt: float, player_box: Box, platforms: List[VoidPlatform], finish_y: float = 204.0) -> Optional[str]:
        """Advances Chupacabra animation & chase movement. Returns event strings ('stole_sword' | 'fled_done')."""
        if self.state in ("hidden", "gone"):
            return None

        if self.state == "pop_in":
            self.state_timer -= dt
            self.facing = -1 if player_box.centerx < self.x else 1
            if self.state_timer <= 0.0:
                return "pop_done"
            return None

        if self.state == "steal_dash":
            # Zip straight to Art, snatch his sword, then hop back right!
            tx = player_box.centerx + 10.0
            dx = tx - self.x
            self.facing = 1 if dx >= 0 else -1
            if abs(dx) <= 12.0:
                self.has_stolen_sword = True
                self.facing = 1
                self.state = "chase"
                self.pending_sfx.append("chupa_steal")
                return "stole_sword"
            step = (1 if dx > 0 else -1) * 290.0 * dt
            self.x += step
            self.hop_phase += dt * 16.0
            self.y = self.base_y - abs(math.sin(self.hop_phase)) * 10.0
            return None

        if self.state == "chase":
            # Agile platform-to-platform dash pacing ahead of the hero until cornered on the far right slab!
            goal_x = 2310.0
            desired_x = min(goal_x, max(self.x, player_box.centerx + 155.0))
            if self.x < desired_x - 6.0:
                spd = 205.0 if (desired_x - self.x) > 90.0 else 155.0
                self.x = min(goal_x, self.x + spd * dt)
                self.facing = 1
                self.hop_phase += dt * 11.5
                # Find nearest cosmic platform height under him so his hops look grounded on the moving platforms!
                ground_h = finish_y
                best_d = 9999.0
                for p in platforms:
                    d = abs((p.x + p.w * 0.5) - self.x)
                    if d < best_d and d < 120.0:
                        best_d = d
                        ground_h = p.y
                if self.x >= 2130.0:
                    ground_h = finish_y
                self.y = (ground_h - self.h) - abs(math.sin(self.hop_phase)) * 22.0
            else:
                self.facing = -1  # Glance back & taunt the chasing player!
                if self.x >= goal_x - 8.0:
                    self.state = "cornered"
                    self.y = finish_y - self.h
            return None

        if self.state == "cornered":
            self.facing = -1
            self.y = finish_y - self.h
            return None

        if self.state == "apologize":
            self.facing = -1
            self.y = finish_y - self.h
            return None

        if self.state == "flee_away":
            self.facing = 1
            self.x += 270.0 * dt
            self.hop_phase += dt * 15.0
            self.y = (finish_y - self.h) - abs(math.sin(self.hop_phase)) * 14.0
            if self.x >= 2560.0:
                self.state = "gone"
                return "fled_done"
            return None

        return None
