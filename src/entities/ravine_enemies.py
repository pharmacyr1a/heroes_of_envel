"""Level 9 (The ravine) entities:
- CyberBeeEnemy (1 HP): attacks in swarms of 25! Deals 2 HP melee (medium cooldown);
  if the player backs away too far, shoots venomous stingers dealing 1 HP + 1% slow for 2s each!
- RavinePillar: 24 narrow chaotically moving & crisscrossing stone pillars across the deep ravine,
  each marked Green (safe + checkpoint), Blue (collapses 1s after stepping on it), or Red (releases 25 more bees!).
  Randomized every run while mathematically guaranteeing the player MUST step on at least one Blue & one Red pillar!
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional

from src.data.enemies import CYBER_BEE_CFG
from src.entities.actor import Actor, Box
from src.entities.enemy import DamageResult
from src.entities.projectile import Projectile
from src.entities.sewer_enemies import EnemyAttackHit


class CyberBeeEnemy(Actor):
    """1 HP flying dark-violet & neon-yellow Cyber-Bee (spawns in swarms of 25!).
    - Close range: 2 HP melee sting, medium cooldown (~1.05s).
    - Far range (player backs away > 120px): shoots 1 HP stinger dart that slows player by 1% for 2.0s!
    """

    WEAK_SPOT_ROTATION = ("head", "back")
    is_robot: bool = False

    def __init__(self, x: float, y: float, swarm_idx: int = 0) -> None:
        super().__init__(x=x, y=y, w=22.0, h=22.0, max_hp=CYBER_BEE_CFG.max_hp)
        self.config = CYBER_BEE_CFG
        self.sprite_kind = "bee"
        self.facing = -1
        self.max_shield_hp = 0
        self.shield_hp = 0
        self.is_guarding = False
        self.weak_spot_zone = "head"

        # Wide organic swarm spread so the 10 bees surround instead of clumping tightly!
        ang = swarm_idx * 2.39996  # Golden angle spread
        self.orbit_x = math.cos(ang) * (24.0 + (swarm_idx % 4) * 14.0)
        self.orbit_y = -6.0 - (swarm_idx % 5) * 11.0
        self.wobble_phase = swarm_idx * 0.91
        self.time = 0.0

        self.state = "chase"  # chase | windup | strike | death
        self.state_timer = 0.0
        self.death_timer = 0.0
        self.attack_cd = 0.25 + (swarm_idx % 5) * 0.12
        self.stinger_cd = 0.95 + (swarm_idx % 7) * 0.24
        self.strike_dealt = False
        self.pending_sfx: list[str] = []
        self.fired_projectiles: List[Projectile] = []

    def hitboxes(self) -> Dict[str, Box]:
        head = Box(self.x, self.y, self.w, self.h * 0.5)
        body = Box(self.x, self.y + self.h * 0.5, self.w, self.h * 0.5)
        return {"head": head, "front": body, "back": body}

    def weak_spot_box(self) -> Box:
        return self.hitboxes()["head"]

    def take_hit(
        self,
        base_damage: int,
        hit_box: Box,
        attacker_can_crit_weak_spot: bool = False,
        attacker_x: Optional[float] = None,
        slow_factor: Optional[float] = None,
        slow_duration: float = 5.0,
        clears_slow: bool = False,
    ) -> DamageResult:
        if not self.alive:
            return DamageResult(0, 0, "front", False, False, False, False, False)
        dmg = max(1, base_damage)
        self.hp = max(0, self.hp - dmg)
        self.hit_flash_timer = 0.10
        self.pending_sfx.append("hit")
        killed = self.hp <= 0
        if killed:
            self.alive = False
            self.state = "death"
            self.death_timer = 0.24
            self.vx = -self.facing * 52.0
            self.vy = -75.0
        return DamageResult(dmg, 0, "head", False, False, False, killed, False)

    def update_ai(
        self,
        dt: float,
        target_box: Box,
        solids: list[Box],
        platforms: list[Box],
        world_width: float,
        frozen: bool = False,
        siblings: Optional[List["CyberBeeEnemy"]] = None,
    ) -> Optional[EnemyAttackHit]:
        self.update_status_timers(dt)
        self.fired_projectiles.clear()
        if not self.alive:
            # Brief spinning tumble-crash before vanishing cleanly (never hangs frozen in mid-air!)
            if self.death_timer > 0.0:
                self.death_timer = max(0.0, self.death_timer - dt)
                self.vy += 460.0 * dt
                self.x += self.vx * dt
                self.y += self.vy * dt
            return None
        if frozen:
            return None

        self.time += dt
        eff_dt = dt * self.speed_scale()
        if self.attack_cd > 0.0:
            self.attack_cd = max(0.0, self.attack_cd - eff_dt)
        if self.stinger_cd > 0.0:
            self.stinger_cd = max(0.0, self.stinger_cd - eff_dt)

        # Swoop closer to strike when melee is ready, otherwise weave around at wide flanking spread!
        spread_scale = 0.25 if self.attack_cd <= 0.15 else 1.0
        tx = target_box.centerx + self.orbit_x * spread_scale
        ty = target_box.centery + self.orbit_y * spread_scale + math.sin(self.time * 7.2 + self.wobble_phase) * 7.0
        dx = target_box.centerx - self.box.centerx
        dy = target_box.centery - self.box.centery
        dist = math.hypot(dx, dy)
        if abs(dx) > 3.0:
            self.facing = 1 if dx >= 0 else -1

        hit: Optional[EnemyAttackHit] = None

        if self.state == "windup":
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "strike"
                self.state_timer = 0.14
                self.strike_dealt = False
        elif self.state == "strike":
            if not self.strike_dealt:
                self.strike_dealt = True
                hit = EnemyAttackHit(
                    box=Box(self.x - 8.0, self.y - 6.0, self.w + 16.0, self.h + 12.0),
                    damage=self.config.melee_damage,  # 2 HP
                    attacker_x=self.box.centerx,
                )
            self.state_timer -= eff_dt
            if self.state_timer <= 0.0:
                self.state = "chase"
                self.attack_cd = self.config.attack_cooldown
        else:
            # Nimble pursuit + boid separation from sibling bees so swarm fans out cleanly!
            mdx = tx - self.box.centerx
            mdy = ty - self.box.centery
            md = max(1.0, math.hypot(mdx, mdy))
            spd = self.config.move_speed * self.speed_scale()
            vx = (mdx / md) * spd
            vy = (mdy / md) * spd
            if siblings:
                sep_x = 0.0
                sep_y = 0.0
                for other in siblings:
                    if other is self or not other.alive:
                        continue
                    ox = self.box.centerx - other.box.centerx
                    oy = self.box.centery - other.box.centery
                    od = math.hypot(ox, oy)
                    if 0.5 < od < 42.0:
                        push = (42.0 - od) / 42.0
                        sep_x += (ox / od) * push * 92.0
                        sep_y += (oy / od) * push * 92.0
                vx += sep_x
                vy += sep_y
            self.vx = vx
            self.vy = vy
            self.x = max(18.0, min(world_width - self.w - 18.0, self.x + self.vx * dt))
            self.y = max(28.0, min(226.0, self.y + self.vy * dt))

            if dist <= self.config.attack_range + 4.0 and self.attack_cd <= 0.0:
                self.state = "windup"
                self.state_timer = self.config.attack_windup
            elif 96.0 <= dist <= 360.0 and self.stinger_cd <= 0.0:
                # Snappy aimed venomous 1 HP stinger (1% slow for 2s)!
                self.stinger_cd = 1.55 + (self.wobble_phase % 1.1)
                st_spd = 258.0
                sx = self.box.centerx + self.facing * 8.0
                sy = self.box.centery
                sdx = target_box.centerx - sx
                sdy = target_box.centery - sy
                sd = max(1.0, math.hypot(sdx, sdy))
                self.fired_projectiles.append(
                    Projectile(
                        kind="bee_stinger",
                        x=sx,
                        y=sy,
                        vx=(sdx / sd) * st_spd,
                        vy=(sdy / sd) * st_spd,
                        damage=1,
                        owner_id="cyber_bee",
                        w=12.0,
                        h=6.0,
                        max_range=360.0,
                    )
                )
                self.pending_sfx.append("bee_stinger")

        return hit

    @property
    def anim_key(self) -> str:
        return "attack" if self.state in ("windup", "strike") else "fly"


@dataclass
class RavinePillar:
    """One of 24 narrow chaotically moving stone pillars spanning Level 9's deep ravine!
    Color marks (unlabeled so player discovers them organically!):
    - 'green': Safe pillar & ravine checkpoint!
    - 'blue':  Shakes & collapses into the ravine 1.0s after stepping on it!
    - 'red':   Triggers once when stepped on, unleashing 25 more Cyber-Bees!
    """

    index: int
    base_x: float
    base_y: float
    w: float
    h: float
    mark: str  # "green" | "blue" | "red"
    amp_x: float
    amp_y: float
    freq_x: float
    freq_y: float
    phase_x: float
    phase_y: float

    x: float = 0.0
    y: float = 0.0
    dx: float = 0.0
    dy: float = 0.0
    time: float = 0.0
    state: str = "active"  # active | shaking | fallen
    collapse_timer: float = 0.0
    respawn_timer: float = 0.0
    fall_offset: float = 0.0
    triggered: bool = False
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
        """Advances chaotic motion & collapse timer. Returns event string ('collapsed') if just fell."""
        self.time += dt
        if self.flash_timer > 0.0:
            self.flash_timer = max(0.0, self.flash_timer - dt)

        prev_x, prev_y = self.x, self.y
        if self.state in ("active", "shaking"):
            # Dual-harmonic chaotic oscillation so neighboring pillars visibly cross & interfere!
            ox = math.sin(self.time * self.freq_x + self.phase_x) * self.amp_x + math.sin(
                self.time * self.freq_x * 1.63 + self.phase_y
            ) * (self.amp_x * 0.28)
            oy = math.sin(self.time * self.freq_y + self.phase_y) * self.amp_y + math.cos(
                self.time * self.freq_y * 1.47 + self.phase_x
            ) * (self.amp_y * 0.22)
            self.x = self.base_x + ox
            self.y = max(124.0, min(226.0, self.base_y + oy))
            self.dx = self.x - prev_x
            self.dy = self.y - prev_y

        if self.state == "shaking":
            self.collapse_timer -= dt
            if self.collapse_timer <= 0.0:
                self.state = "fallen"
                self.respawn_timer = 5.0
                self.fall_offset = 0.0
                self.dx = 0.0
                self.dy = 0.0
                return "collapsed"
        elif self.state == "fallen":
            self.dx = 0.0
            self.dy = 0.0
            self.fall_offset += 290.0 * dt
            self.respawn_timer -= dt
            if self.respawn_timer <= 0.0:
                self.state = "active"
                self.fall_offset = 0.0
                self.collapse_timer = 0.0
        return None

    def on_player_step(self) -> Optional[str]:
        """Called whenever the player stands on this pillar. Returns event ('green_save' | 'blue_start' | 'red_swarm')."""
        if self.mark == "green":
            if not self.triggered:
                self.triggered = True
                self.flash_timer = 0.65
                return "green_save"
            return None
        if self.mark == "blue":
            if self.state == "active":
                self.state = "shaking"
                self.collapse_timer = 1.0  # Collapses exactly 1 second after stepping on it!
                self.flash_timer = 1.0
                return "blue_start"
            return None
        if self.mark == "red":
            if not self.triggered:
                self.triggered = True
                self.flash_timer = 0.90
                return "red_swarm"
            return None
        return None


def generate_ravine_pillars(rng: Optional[random.Random] = None) -> List[RavinePillar]:
    """Generates 24 narrow chaotically moving pillars with randomized Green/Blue/Red marks
    that MATHEMATICALLY guarantee the player MUST step on at least one Blue & one Red pillar!
    """
    r = rng if rng is not None else random.Random()
    count = 24
    marks: List[Optional[str]] = [None] * count

    # Two randomly placed mandatory 3-pillar choke bands (~222px wide each > max sprint-jump ~131px!)
    # Randomly decide whether BLUE band or RED band appears earlier in the ravine!
    first_color, second_color = ("blue", "red") if r.random() < 0.5 else ("red", "blue")
    b1 = r.randint(3, 7)
    b2 = r.randint(13, 18)
    for k in range(3):
        marks[b1 + k] = first_color
        marks[b2 + k] = second_color

    # Fill the remaining 18 pillars with a randomized mix of green, blue, and red!
    rem_pool = ["green"] * 9 + ["blue"] * 5 + ["red"] * 4
    r.shuffle(rem_pool)
    pi = 0
    for i in range(count):
        if marks[i] is None:
            marks[i] = rem_pool[pi]
            pi += 1

    pillars: List[RavinePillar] = []
    for i in range(count):
        base_x = 408.0 + i * 74.0
        base_y = 176.0 + ((i % 3) - 1) * 10.0 + r.uniform(-6.0, 6.0)
        pillars.append(
            RavinePillar(
                index=i,
                base_x=base_x,
                base_y=base_y,
                w=36.0,
                h=16.0,
                mark=str(marks[i]),
                amp_x=r.uniform(14.0, 23.0),
                amp_y=r.uniform(16.0, 27.0),
                freq_x=r.uniform(0.95, 1.85),
                freq_y=r.uniform(1.05, 2.05),
                phase_x=r.uniform(0.0, math.tau),
                phase_y=r.uniform(0.0, math.tau),
            )
        )
    return pillars
