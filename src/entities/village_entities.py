"""Level 11 (The hidden village) entities:
- VillageTreehouse: ornate luminous Pandora treehouses (including stacked 2-story houses over the abyss!).
- SuspensionBridge: rope-and-plank hanging bridges connecting trees/cliffs (can start broken & be repaired by Vic Lv.4!).
- VillageVillager: adult Avatar villagers (male/female) holding glowing Vell-style energy bows.
- VillageKingNPC: Vell's polite, warm father in royal violet-gold robes with round glasses & braided beard.
- VellVillageActor: opens the glowing cyan stone portal, later delivers Morse warning on the repaired bridge,
  then transforms into a radiant glowing yellow butterfly and flies away!
- ForestPearlOrb: luminous guiding pearl gifted by the King that floats ahead of Vic pointing the way!
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional

from src.entities.actor import Box


@dataclass
class VillageTreehouse:
    x: float
    y: float  # floor deck y where the house rests
    w: float = 124.0
    h: float = 102.0
    tier: int = 1  # 1 = lower deck, 2 = stacked 2nd-story house above another treehouse!


@dataclass
class SuspensionBridge:
    x0: float
    x1: float
    y: float
    broken: bool = False
    repair_progress: float = 0.0  # 0.0 (snapped) -> 1.0 (fully repaired!)

    @property
    def width(self) -> float:
        return self.x1 - self.x0

    @property
    def solid_box(self) -> Optional[Box]:
        if self.broken:
            return None
        return Box(self.x0, self.y, self.x1 - self.x0, 14.0)


@dataclass
class VillageVillager:
    """Adult Pandora/Avatar villager armed with a Vell-style glowing energy bow."""

    x: float
    y: float
    gender: str  # "male" | "female"
    facing: int = -1
    patrol_min: float = 0.0
    patrol_max: float = 0.0
    speed: float = 22.0
    phase: float = 0.0

    def update(self, dt: float, player_x: float) -> None:
        self.phase += dt
        if self.patrol_max > self.patrol_min + 4.0:
            self.x += self.facing * self.speed * dt
            if self.x <= self.patrol_min:
                self.x = self.patrol_min
                self.facing = 1
            elif self.x >= self.patrol_max:
                self.x = self.patrol_max
                self.facing = -1
        else:
            # Politely turn toward the visiting hero!
            if abs(player_x - self.x) < 160.0:
                self.facing = 1 if player_x >= self.x else -1


class VillageKingNPC:
    """King of the Hidden Village — Vell's father! Polite, dignified, escorts Vic to his treehouse castle feast."""

    def __init__(self, x: float = 1230.0, y: float = 204.0 - 52.0) -> None:
        self.x = float(x)
        self.y = float(y)
        self.w = 26.0
        self.h = 52.0
        self.facing = -1
        self.state = "waiting"  # waiting | escorting | at_table
        self.target_x = float(x)

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)

    def walk_to(self, tx: float) -> None:
        self.target_x = float(tx)
        self.state = "escorting"

    def update(self, dt: float, player_box: Box) -> bool:
        """Returns True the moment the King arrives at his banquet table destination."""
        if self.state == "escorting":
            dx = self.target_x - self.x
            if abs(dx) <= 6.0:
                self.x = self.target_x
                self.state = "at_table"
                self.facing = -1
                return True
            self.facing = 1 if dx > 0 else -1
            self.x += self.facing * 92.0 * dt
            return False
        self.facing = 1 if player_box.centerx >= self.box.centerx else -1
        return False


class VellVillageActor:
    """Vell on Level 11:
    - Phase 1 (Withered Forest): Stands beside the giant stone boulder -> opens glowing cyan portal!
    - Phase 2 (Repaired Forest Bridge): Runs up behind Vic, gives Morse warning about Morgart attacking
      their village, then transforms into a radiant glowing yellow butterfly and flies away!
    """

    def __init__(self, x: float = 445.0, y: float = 212.0 - 34.0) -> None:
        self.x = float(x)
        self.y = float(y)
        self.w = 20.0
        self.h = 34.0
        self.facing = -1
        # States: at_portal | entered_portal | hidden | bridge_run | bridge_talk | butterfly_fly | gone
        self.state = "at_portal"
        self.is_butterfly = False
        self.fly_time = 0.0
        self.pending_sfx: list[str] = []

    @property
    def visible(self) -> bool:
        return self.state not in ("hidden", "entered_portal", "gone")

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.w, self.h)

    def start_butterfly_escape(self) -> None:
        self.is_butterfly = True
        self.state = "butterfly_fly"
        self.fly_time = 0.0
        self.y -= 10.0
        self.facing = 1
        self.pending_sfx.append("butterfly_poof")

    def update(self, dt: float, player_box: Box) -> Optional[str]:
        if self.state == "at_portal":
            self.facing = 1 if player_box.centerx >= self.x else -1
            return None
        if self.state == "bridge_run":
            target_x = player_box.centerx - 44.0
            dx = target_x - self.x
            if abs(dx) <= 10.0:
                self.x = target_x
                self.facing = 1
                self.state = "bridge_talk"
                return "vell_arrived"
            self.facing = 1 if dx > 0 else -1
            self.x += self.facing * 185.0 * dt
            return None
        if self.state == "bridge_talk":
            self.facing = 1 if player_box.centerx >= self.x else -1
            return None
        if self.state == "butterfly_fly":
            self.fly_time += dt
            # Graceful glowing yellow butterfly fluttering upward & rightward into the canopy!
            self.x += 118.0 * dt
            self.y -= (64.0 + math.sin(self.fly_time * 9.0) * 28.0) * dt
            if self.y < -36.0 or self.fly_time > 3.2:
                self.state = "gone"
                return "butterfly_gone"
            return None
        return None


class ForestPearlOrb:
    """Radiant turquoise-gold Pearl of the Forest gifted by the King — gently leads ahead of Vic!"""

    def __init__(self) -> None:
        self.active = False
        self.x = 0.0
        self.y = 0.0
        self.phase = 0.0

    def activate(self, x: float, y: float) -> None:
        self.active = True
        self.x = float(x)
        self.y = float(y)

    def update(self, dt: float, player_box: Box, guide_dir: int = 1) -> None:
        if not self.active:
            return
        self.phase += dt * 4.2
        tx = player_box.centerx + guide_dir * 34.0 + math.cos(self.phase * 0.7) * 6.0
        ty = player_box.top - 10.0 + math.sin(self.phase) * 7.0
        self.x += (tx - self.x) * min(1.0, dt * 6.0)
        self.y += (ty - self.y) * min(1.0, dt * 6.0)
