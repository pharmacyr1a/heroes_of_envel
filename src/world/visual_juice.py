"""5-Pillar Level Visual Overhaul Engine for Heroes of Envel (All 25 Levels, locked 60 FPS).

Implements 5 cohesive atmospheric & tactile systems without touching hitboxes or balance:
  1. Dynamic 2D Lighting (`render_dynamic_lighting`):
     Cached radial additive glow sprites illuminating torches, lanterns, crystals, hero shields,
     Phil's elemental staff, Vic's visor/exo, Lena/Masha flight, every projectile & boss!
  2. Enhanced Terrain & Platform Edges (`render_terrain_details`):
     Biome-authentic overhanging platform trims (grass & roots, snow & icicles, sewer moss & drips,
     mine crystals, sparking tech wires, scrap rivets, granite brackets) + ground speckles,
     cracks, pebbles & reflective puddles on every level!
  3. Reactive Micro-Life & Ground Physics (`update` + `render_ground_life_and_decals`):
     - Swaying reactive grass blades that bend away from running heroes
     - Raindrop splash rings on ground & balconies in rainy biomes
     - Footstep & landing ground reactions (puddle splashes, alpine snow dust, forest spores, stone crumbs)
     - Temporary Elemental Ground Decals (2.8–3.5s): glowing embers from fireballs, frost crust from
       freezeballs, golden time-runes from timeballs!
     - Ambient biome life: distant birds, scattering forest fireflies, Petersburg rooftop cats with
       swaying tails, distant castle/mothership drones & hissing pipe steam puffs!
  4. Cinematic Biome Color Grading (`render_color_grading`):
     Ultra-subtle cached per-biome color wash giving every realm its own cinematic palette.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import pygame

from src.core.settings import VIRTUAL_HEIGHT, VIRTUAL_WIDTH

RGB = Tuple[int, int, int]


@dataclass
class GrassBlade:
    x: float
    y: float
    h: int
    color: RGB
    tip_color: RGB
    bend: float = 0.0
    vel: float = 0.0
    phase: float = 0.0


@dataclass
class GroundDecal:
    x: float
    y: float
    kind: str  # "ember" | "frost" | "time" | "scorch"
    life: float
    max_life: float
    width: int


@dataclass
class RainSplash:
    x: float
    y: float
    life: float
    max_life: float
    color: RGB


@dataclass
class AmbientCritter:
    kind: str  # "bird" | "firefly" | "drone" | "steam" | "cat"
    x: float
    y: float
    vx: float
    vy: float
    phase: float
    color: RGB
    size: int = 2


# Subtle per-biome color grading wash: (r, g, b, alpha) — delicate enough to keep sprites crisp!
BIOME_COLOR_GRADE: Dict[str, Tuple[int, int, int, int]] = {
    "alpine": (124, 162, 224, 12),
    "sewers": (36, 132, 74, 15),
    "farm": (255, 204, 118, 14),
    "castle": (92, 68, 148, 15),
    "quarter": (232, 168, 108, 12),
    "shop": (255, 206, 128, 13),
    "bridge": (244, 198, 122, 12),
    "forest": (42, 212, 196, 15),
    "ravine": (54, 168, 218, 14),
    "void": (146, 56, 214, 14),
    "village": (56, 214, 188, 13),
    "editor": (88, 72, 198, 14),
    "throne": (36, 146, 162, 16),
    "lair": (142, 42, 68, 14),
    "tower": (46, 178, 206, 15),
    "mine": (38, 206, 198, 16),
    "junk": (236, 188, 118, 10),
    "junk_night": (44, 68, 126, 18),
    "petersburg": (142, 164, 192, 11),
    "mothership": (42, 162, 196, 15),
    "ruins": (218, 128, 76, 14),
    "showdown": (122, 52, 74, 14),
    "final_spb": (36, 62, 102, 16),
}

RAINY_THEMES = {"petersburg", "final_spb", "sewers", "junk_night", "ravine"}
GRASS_THEMES = {"farm", "forest", "village", "bridge", "alpine", "quarter"}
TECH_THEMES = {"castle", "throne", "lair", "tower", "editor", "mothership", "showdown"}
SNOW_THEMES = {"alpine", "castle"}


class LevelVisualJuice:
    """Self-contained, zero-allocation-hot-path visual atmosphere & tactile detail engine."""

    _glow_cache: Dict[Tuple[int, int, int, int, int], pygame.Surface] = {}
    _grade_cache: Dict[str, pygame.Surface] = {}

    def __init__(self, level) -> None:
        self.level = level
        self.theme = level.theme
        self.time = 0.0
        self.grass: List[GrassBlade] = []
        self.decals: List[GroundDecal] = []
        self.splashes: List[RainSplash] = []
        self.critters: List[AmbientCritter] = []
        self.dust_motes: List[List[float]] = []  # [x, y, vx, vy, life, max_life, r, g, b, size]
        self._prev_player_ground: Dict[int, bool] = {}
        self._prev_player_x: Dict[int, float] = {}
        self._step_accum: Dict[int, float] = {}
        self._prev_proj_pos: Dict[int, Tuple[float, float, str]] = {}
        self._splash_cd = 0.0
        self._steam_cd = 0.0
        self._puddle_xs: List[int] = []

        self._seed_world_life()

    # ------------------------------------------------------------------
    # Deterministic per-level seeding (100% consistent across runs!)
    # ------------------------------------------------------------------

    def _has_solid_ground_at(self, x: float) -> bool:
        gy = float(self.level.ground_y)
        return any(s.x + 4 <= x <= s.x + s.w - 4 and abs(s.y - gy) <= 6 for s in self.level.solids)

    def _seed_world_life(self) -> None:
        rng = random.Random(self.level.level_num * 9137 + 42)
        w = max(480, int(self.level.width))
        gy = float(self.level.ground_y)
        th = self.theme

        # 1. Seed puddle locations strictly on solid ground (never floating over pits/sewer holes!)
        if th in RAINY_THEMES or th in ("junk", "mine"):
            for px in range(64, w - 64, 132):
                cand = px + rng.randint(-26, 26)
                if rng.random() < 0.65 and self._has_solid_ground_at(cand - 16) and self._has_solid_ground_at(cand + 16):
                    self._puddle_xs.append(cand)

        # 2. Seed reactive grass blades along solid ground & platforms on natural biomes
        if th in GRASS_THEMES:
            if th in ("forest", "village"):
                base_c, tip_c = (28, 128, 118), (94, 248, 224)
            elif th == "alpine":
                base_c, tip_c = (54, 88, 76), (176, 206, 214)
            elif th == "quarter":
                base_c, tip_c = (74, 102, 58), (156, 178, 92)
            else:
                base_c, tip_c = (44, 126, 48), (146, 216, 86)

            step = 18 if th in ("farm", "forest", "village") else 28
            for gx in range(32, w - 32, step):
                if len(self.grass) >= 130:
                    break
                if rng.random() < 0.72 and self._has_solid_ground_at(float(gx)):
                    for off in (-2, 0, 2):
                        if len(self.grass) >= 130:
                            break
                        bx = float(gx + off + rng.uniform(-3.0, 3.0))
                        if self._has_solid_ground_at(bx):
                            self.grass.append(
                                GrassBlade(
                                    x=bx,
                                    y=gy,
                                    h=rng.randint(5, 10 if th in ("farm", "forest") else 7),
                                    color=base_c,
                                    tip_color=tip_c,
                                    phase=rng.uniform(0.0, math.tau),
                                )
                            )
            # Also add tiny tufts on elevated platforms
            for plat in self.level.platforms:
                if plat.w < 36 or len(self.grass) >= 150:
                    continue
                for gx in range(int(plat.x + 8), int(plat.x + plat.w - 8), 22):
                    if rng.random() < 0.55 and len(self.grass) < 150:
                        self.grass.append(
                            GrassBlade(
                                x=float(gx),
                                y=float(plat.y),
                                h=rng.randint(4, 7),
                                color=base_c,
                                tip_color=tip_c,
                                phase=rng.uniform(0.0, math.tau),
                            )
                        )

        # 3. Seed ambient biome critters
        if th in ("alpine", "farm", "bridge", "junk", "quarter", "shop", "ruins"):
            # Distant gliding birds high in the sky
            for _ in range(rng.randint(4, 7)):
                self.critters.append(
                    AmbientCritter(
                        kind="bird",
                        x=rng.uniform(0, w),
                        y=rng.uniform(18, 72),
                        vx=rng.uniform(16.0, 32.0) * rng.choice((-1.0, 1.0)),
                        vy=0.0,
                        phase=rng.uniform(0.0, math.tau),
                        color=(34, 42, 58) if th != "ruins" else (62, 36, 46),
                        size=2,
                    )
                )

        if th in ("forest", "village", "mine", "ravine"):
            # Bioluminescent fireflies / crystal motes that scatter when heroes run past!
            fc = (92, 248, 232) if th in ("forest", "mine") else (255, 234, 118)
            for _ in range(20):
                self.critters.append(
                    AmbientCritter(
                        kind="firefly",
                        x=rng.uniform(40, w - 40),
                        y=rng.uniform(max(40, gy - 110), gy - 14),
                        vx=rng.uniform(-10.0, 10.0),
                        vy=rng.uniform(-6.0, 6.0),
                        phase=rng.uniform(0.0, math.tau),
                        color=fc,
                        size=2,
                    )
                )

        if th in ("petersburg", "final_spb"):
            # Cozy Petersburg cats perched on balconies with gently swaying tails!
            cat_colors = ((28, 30, 38), (196, 128, 66), (92, 96, 108), (222, 216, 206))
            for i, plat in enumerate(self.level.platforms[:2]):
                cx_cat = plat.x + 14.0 if i % 2 == 0 else plat.x + plat.w - 18.0
                self.critters.append(
                    AmbientCritter(
                        kind="cat",
                        x=cx_cat,
                        y=float(plat.y),
                        vx=0.0,
                        vy=0.0,
                        phase=rng.uniform(0.0, math.tau),
                        color=cat_colors[i % len(cat_colors)],
                        size=1,
                    )
                )

        if th in ("castle", "mothership", "showdown", "lair", "throne", "tower"):
            # Distant background security drones gliding far behind the action
            for _ in range(4):
                self.critters.append(
                    AmbientCritter(
                        kind="drone",
                        x=rng.uniform(0, w),
                        y=rng.uniform(28, 86),
                        vx=rng.uniform(22.0, 38.0) * rng.choice((-1.0, 1.0)),
                        vy=0.0,
                        phase=rng.uniform(0.0, math.tau),
                        color=(82, 236, 244) if th != "lair" else (246, 76, 92),
                        size=2,
                    )
                )

    # ------------------------------------------------------------------
    # Cached Radial Glow & Color Grade Helpers (60 FPS safe!)
    # ------------------------------------------------------------------

    @classmethod
    def _get_glow(cls, radius: int, color: RGB, strength: float = 0.34) -> pygame.Surface:
        """Builds a silky-smooth premultiplied radial light map on pure black for BLEND_RGB_ADD.
        Because black adds 0 and outer rings smoothly approach 0, there are ZERO hard circle edges!"""
        qr = (color[0] // 16) * 16
        qg = (color[1] // 16) * 16
        qb = (color[2] // 16) * 16
        qstr = int(round(strength * 20))
        key = (radius, qr, qg, qb, qstr)
        cached = cls._glow_cache.get(key)
        if cached is not None:
            return cached
        d = max(4, radius * 2)
        surf = pygame.Surface((d, d))
        surf.fill((0, 0, 0))
        steps = 16
        for i in range(steps, 0, -1):
            frac = i / float(steps)  # 1.0 at outer edge -> near 0 at center
            r_px = max(1, int(round(radius * frac)))
            # Smooth cubic falloff: 0 at outer rim, gentle warm glow peaking at center
            intensity = strength * ((1.0 - frac + 1.0 / steps) ** 2.15)
            cr = min(255, int(qr * intensity))
            cg = min(255, int(qg * intensity))
            cb = min(255, int(qb * intensity))
            if cr > 0 or cg > 0 or cb > 0:
                pygame.draw.circle(surf, (cr, cg, cb), (radius, radius), r_px)
        cls._glow_cache[key] = surf
        return surf

    @classmethod
    def _get_grade_overlay(cls, theme: str) -> Optional[pygame.Surface]:
        if theme in cls._grade_cache:
            return cls._grade_cache[theme]
        rgba = BIOME_COLOR_GRADE.get(theme)
        if rgba is None:
            return None
        surf = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        surf.fill(rgba)
        cls._grade_cache[theme] = surf
        return surf

    def spawn_elemental_decal(self, x: float, y: float, kind: str) -> None:
        """Spawns a temporary elemental trace on the nearest floor/platform below (x, y)."""
        gy = float(self.level.ground_y)
        best_y = gy
        for plat in self.level.platforms:
            if plat.x - 6 <= x <= plat.x + plat.w + 6 and plat.y >= y - 16:
                if abs(plat.y - y) < abs(best_y - y):
                    best_y = float(plat.y)
        if abs(best_y - y) > 76:
            return
        max_l = 3.2 if kind == "frost" else (2.8 if kind == "ember" else 2.5)
        self.decals.append(GroundDecal(x=x, y=best_y, kind=kind, life=max_l, max_life=max_l, width=random.randint(14, 24)))
        if len(self.decals) > 26:
            self.decals.pop(0)

    def _emit_mote(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        life: float,
        color: RGB,
        size: int = 2,
    ) -> None:
        if len(self.dust_motes) >= 72:
            self.dust_motes.pop(0)
        self.dust_motes.append([x, y, vx, vy, life, life, float(color[0]), float(color[1]), float(color[2]), float(size)])

    # ------------------------------------------------------------------
    # Per-frame Simulation Update
    # ------------------------------------------------------------------

    def update(
        self,
        dt: float,
        eff_theme: str,
        players: Sequence,
        enemies: Sequence,
        projectiles: Sequence,
        cam_x: float = 0.0,
    ) -> None:
        self.time += dt
        w = max(480.0, float(self.level.width))
        gy = float(self.level.ground_y)

        # 1. Reactive Grass Physics (sway in gentle wind + bend away from passing heroes!)
        for g in self.grass:
            wind = math.sin(self.time * 2.3 + g.phase + g.x * 0.025) * 1.6
            target = wind
            for pl in players:
                if not getattr(pl, "alive", False):
                    continue
                px = pl.x + pl.w * 0.5
                py = pl.y + pl.h
                if abs(px - g.x) < 16.0 and abs(py - g.y) < 14.0:
                    push = 5.5 if px <= g.x else -5.5
                    target = push * (1.0 - abs(px - g.x) / 18.0)
            g.vel += (target - g.bend) * 28.0 * dt
            g.vel *= max(0.0, 1.0 - 7.5 * dt)
            g.bend += g.vel * dt

        # 2. Player Footstep & Landing Ground Reactions (puddle splashes, snow puffs, spores, stone crumbs!)
        for pl in players:
            if not getattr(pl, "alive", False):
                continue
            pid = id(pl)
            was_g = self._prev_player_ground.get(pid, True)
            prev_x = self._prev_player_x.get(pid, pl.x)
            now_g = bool(getattr(pl, "on_ground", False))
            px = pl.x + pl.w * 0.5
            foot_y = pl.y + pl.h

            # Landing burst!
            if now_g and not was_g:
                if eff_theme in RAINY_THEMES:
                    col = (148, 224, 248)
                elif eff_theme in SNOW_THEMES:
                    col = (224, 238, 255)
                elif eff_theme in ("forest", "village", "mine"):
                    col = (94, 246, 226)
                else:
                    col = (176, 166, 148)
                for _ in range(5):
                    self._emit_mote(
                        px + random.uniform(-6, 6),
                        foot_y - 1,
                        random.uniform(-34, 34),
                        random.uniform(-42, -14),
                        random.uniform(0.24, 0.45),
                        col,
                        size=random.choice((1, 2)),
                    )
                if eff_theme in RAINY_THEMES:
                    self.splashes.append(RainSplash(px, foot_y, 0.28, 0.28, (148, 228, 252)))

            # Running step dust / splashes
            if now_g:
                moved = abs(pl.x - prev_x)
                acc = self._step_accum.get(pid, 0.0) + moved
                if acc >= 22.0:
                    acc = 0.0
                    in_puddle = any(abs(px - pxd) < 22 for pxd in self._puddle_xs) and abs(foot_y - gy) < 4
                    if in_puddle or eff_theme in ("petersburg", "final_spb", "sewers"):
                        c_step = (138, 222, 248) if eff_theme != "sewers" else (96, 224, 138)
                        for _ in range(2):
                            self._emit_mote(px, foot_y - 1, random.uniform(-20, 20), random.uniform(-32, -12), 0.26, c_step, 1)
                    elif eff_theme in SNOW_THEMES:
                        self._emit_mote(px, foot_y - 1, random.uniform(-16, 16), random.uniform(-22, -8), 0.34, (226, 238, 255), 2)
                    elif eff_theme in ("forest", "village", "mine"):
                        self._emit_mote(px, foot_y - 2, random.uniform(-14, 14), random.uniform(-26, -10), 0.42, (98, 248, 226), 1)
                    else:
                        self._emit_mote(px, foot_y - 1, random.uniform(-14, 14), random.uniform(-18, -6), 0.28, (166, 154, 136), 1)
                self._step_accum[pid] = acc

            self._prev_player_ground[pid] = now_g
            self._prev_player_x[pid] = pl.x

        # 3. Track Projectiles -> Auto-spawn Elemental Ground Decals when fireball/freezeball/timeball ends!
        alive_ids = set()
        for pr in projectiles:
            pid = id(pr)
            kind = getattr(pr, "kind", "")
            alive_ids.add(pid)
            self._prev_proj_pos[pid] = (float(getattr(pr, "x", 0.0)), float(getattr(pr, "y", 0.0)), kind)
        for old_id in list(self._prev_proj_pos.keys()):
            if old_id not in alive_ids:
                ox, oy, okind = self._prev_proj_pos.pop(old_id)
                if okind == "fireball":
                    self.spawn_elemental_decal(ox, oy, "ember")
                elif okind == "freezeball":
                    self.spawn_elemental_decal(ox, oy, "frost")
                elif okind == "timeball":
                    self.spawn_elemental_decal(ox, oy, "time")

        # Update decals (ember smoke wisps)
        kept_decals: List[GroundDecal] = []
        for d in self.decals:
            d.life -= dt
            if d.life > 0.0:
                kept_decals.append(d)
                if d.kind == "ember" and random.random() < dt * 4.5:
                    self._emit_mote(d.x + random.uniform(-d.width * 0.4, d.width * 0.4), d.y - 2, random.uniform(-6, 6), random.uniform(-22, -10), 0.45, (255, 168, 62), 1)
        self.decals = kept_decals

        # 4. Rain splashes on ground & balconies in rainy biomes
        if eff_theme in RAINY_THEMES:
            self._splash_cd -= dt
            if self._splash_cd <= 0.0:
                self._splash_cd = 0.075
                sx = cam_x + random.uniform(8, VIRTUAL_WIDTH - 8)
                sy = gy
                for plat in self.level.platforms:
                    if plat.x <= sx <= plat.x + plat.w and random.random() < 0.45:
                        sy = float(plat.y)
                        break
                scol = (132, 212, 242) if eff_theme != "sewers" else (88, 224, 134)
                self.splashes.append(RainSplash(sx, sy, 0.24, 0.24, scol))
                if len(self.splashes) > 32:
                    self.splashes.pop(0)
        self.splashes = [sp for sp in self.splashes if (sp.life - dt) > 0.0]
        for sp in self.splashes:
            sp.life -= dt

        # 5. Pipe steam puffs on tech / industrial levels
        if eff_theme in TECH_THEMES or eff_theme == "sewers":
            self._steam_cd -= dt
            if self._steam_cd <= 0.0:
                self._steam_cd = 0.85
                sx = cam_x + random.uniform(36, VIRTUAL_WIDTH - 36)
                sy = gy - random.uniform(22, 68)
                for _ in range(3):
                    self._emit_mote(sx, sy, random.uniform(-8, 12), random.uniform(-28, -14), 0.65, (186, 206, 222), 2)

        # 6. Update Ambient Critters
        for c in self.critters:
            c.phase += dt * 3.6
            if c.kind in ("bird", "drone"):
                c.x += c.vx * dt
                if c.x < -30:
                    c.x = w + 24
                elif c.x > w + 30:
                    c.x = -24
            elif c.kind == "firefly":
                c.x += (c.vx + math.sin(c.phase) * 12.0) * dt
                c.y += (c.vy + math.cos(c.phase * 0.8) * 8.0) * dt
                # Gently scatter away from moving players!
                for pl in players:
                    if getattr(pl, "alive", False):
                        dx = c.x - (pl.x + pl.w * 0.5)
                        dy = c.y - (pl.y + pl.h * 0.5)
                        if dx * dx + dy * dy < 32.0 * 32.0:
                            c.vx += (38.0 if dx >= 0 else -38.0) * dt
                            c.vy -= 26.0 * dt
                c.vx *= max(0.0, 1.0 - 1.4 * dt)
                c.vy *= max(0.0, 1.0 - 1.4 * dt)
                c.x = max(20.0, min(w - 20.0, c.x))
                c.y = max(32.0, min(gy - 12.0, c.y))

        # 7. Update dust/splash/ember motes
        next_motes: List[List[float]] = []
        for m in self.dust_motes:
            m[4] -= dt
            if m[4] > 0.0:
                m[0] += m[2] * dt
                m[1] += m[3] * dt
                m[3] += 55.0 * dt  # subtle gravity
                next_motes.append(m)
        self.dust_motes = next_motes

    # ------------------------------------------------------------------
    # Layer A (Right after _render_terrain): Platform & Ground Details
    # ------------------------------------------------------------------

    def render_terrain_details(
        self,
        surface: pygame.Surface,
        eff_theme: str,
        cx: int,
        cy: int,
        time_s: float,
    ) -> None:
        """Draws biome-specific overhanging platform trims, ground speckles, cracks & reflective puddles."""
        if eff_theme in ("void", "tower"):
            # Void & TV-Tower have custom floating geometry; keep their crisp silhouettes clean
            return

        gy = int(self.level.ground_y - cy)

        # 1. Ground surface trim (only on actual solid ground segments, never floating over pits!)
        if eff_theme != "final_spb" and 0 <= gy <= VIRTUAL_HEIGHT:
            start_x = (cx // 24) * 24
            for wx in range(start_x - 24, cx + VIRTUAL_WIDTH + 24, 24):
                if not self._has_solid_ground_at(float(wx + 12)):
                    continue
                sx = wx - cx
                idx = wx // 24
                if eff_theme in ("farm", "forest", "village", "bridge"):
                    # Small pebbles & sunlit soil flecks beneath turf
                    peb_c = (44, 152, 140) if eff_theme in ("forest", "village") else (126, 98, 66)
                    pygame.draw.rect(surface, peb_c, (sx + (idx * 7) % 16, gy + 5, 3, 2))
                    if idx % 3 == 0:
                        hi_c = (108, 248, 224) if eff_theme in ("forest", "village") else (152, 224, 92)
                        pygame.draw.line(surface, hi_c, (sx + 2, gy), (sx + 10, gy), 1)
                elif eff_theme in SNOW_THEMES:
                    # Frosty snowlip & crystalline snow speckles
                    pygame.draw.rect(surface, (226, 238, 255), (sx + 2, gy, 14 + (idx % 3) * 3, 2))
                    pygame.draw.rect(surface, (148, 178, 214), (sx + (idx * 5) % 16, gy + 6, 2, 2))
                elif eff_theme == "mine":
                    # Sparkling turquoise crystal flecks embedded in cavern floor
                    if idx % 2 == 0:
                        pygame.draw.rect(surface, (76, 242, 236), (sx + 4 + (idx * 5) % 12, gy + 3, 2, 2))
                    pygame.draw.rect(surface, (36, 62, 72), (sx + 2, gy + 7, 6, 2))
                elif eff_theme in TECH_THEMES:
                    # Rivets, warning tick-marks & glowing panel seams
                    seam_c = (72, 236, 232) if eff_theme != "lair" else (232, 62, 82)
                    pygame.draw.rect(surface, (96, 108, 128), (sx + 3, gy + 2, 2, 2))
                    if idx % 4 == 0:
                        pygame.draw.line(surface, seam_c, (sx + 8, gy + 1), (sx + 18, gy + 1), 1)
                else:
                    # Stone cracks & speckles (petersburg, sewers, junk, ruins, quarter, shop)
                    pygame.draw.rect(surface, (112, 118, 134), (sx + (idx * 7) % 15, gy + 4, 2, 1))
                    if idx % 3 == 1:
                        pygame.draw.line(surface, (24, 26, 36), (sx + 5, gy + 3), (sx + 11, gy + 8), 1)

        # Reflective rain / sewer / mine puddles along ground!
        if 0 <= gy <= VIRTUAL_HEIGHT:
            p_base = (76, 198, 236) if eff_theme not in ("sewers", "junk") else ((72, 224, 128) if eff_theme == "sewers" else (196, 176, 122))
            shimmer = 0.65 + 0.35 * math.sin(time_s * 3.4)
            p_col = (int(p_base[0] * shimmer), int(p_base[1] * shimmer), int(p_base[2] * shimmer))
            for pxd in self._puddle_xs:
                sx = pxd - cx
                if -36 <= sx <= VIRTUAL_WIDTH + 36:
                    pygame.draw.ellipse(surface, (22, 34, 48), (sx - 18, gy + 1, 36, 4))
                    pygame.draw.line(surface, p_col, (sx - 13, gy + 2), (sx + 12, gy + 2), 1)
                    pygame.draw.line(surface, (224, 246, 255), (sx - 6, gy + 2), (sx + 3, gy + 2), 1)

        # 2. Biome-authentic overhanging platform trims for every platform!
        if eff_theme == "final_spb":
            return  # Level 25 balconies already have bespoke carved stone corbels & wrought-iron railings
        for p_idx, plat in enumerate(self.level.platforms):
            px, py, pw, ph = int(plat.x - cx), int(plat.y - cy), int(plat.w), int(plat.h)
            if px + pw < -12 or px > VIRTUAL_WIDTH + 12 or py > VIRTUAL_HEIGHT + 12 or py + ph < -12:
                continue

            if eff_theme in ("farm", "forest", "village", "bridge"):
                # Hanging roots & mossy lip under platform edges
                root_c = (44, 186, 174) if eff_theme in ("forest", "village") else (84, 128, 56)
                for rx in range(px + 6, px + pw - 6, 16):
                    rlen = 4 + ((rx + p_idx * 7) % 7)
                    pygame.draw.line(surface, root_c, (rx, py + ph), (rx + ((rx % 3) - 1), py + ph + rlen), 1)
                pygame.draw.line(surface, (104, 246, 224) if eff_theme in ("forest", "village") else (142, 212, 86), (px + 2, py), (px + pw - 3, py), 1)
            elif eff_theme in SNOW_THEMES:
                # White snow cap + sparkling icicles hanging from underside!
                pygame.draw.rect(surface, (232, 242, 255), (px + 1, py, max(2, pw - 2), 2))
                for ix in range(px + 8, px + pw - 6, 18):
                    ilen = 4 + ((ix + p_idx * 5) % 6)
                    pygame.draw.polygon(surface, (176, 224, 255), [(ix - 1, py + ph), (ix + 2, py + ph), (ix, py + ph + ilen)])
            elif eff_theme == "sewers":
                # Damp moss lip + glowing green drips hanging underneath
                pygame.draw.line(surface, (68, 178, 96), (px + 2, py), (px + pw - 3, py), 1)
                for dx in range(px + 10, px + pw - 8, 24):
                    drip_y = py + ph + int(((time_s * 18 + dx) % 14))
                    pygame.draw.rect(surface, (86, 236, 134), (dx, drip_y, 1, 3))
            elif eff_theme == "mine":
                # Small glowing turquoise crystal shards sprouting from underside/corners
                for cx_s in (px + 6, px + pw - 10):
                    pygame.draw.polygon(surface, (72, 244, 236), [(cx_s, py + ph), (cx_s + 5, py + ph), (cx_s + 2, py + ph + 7)])
            elif eff_theme in TECH_THEMES:
                # Metallic corner rivets & tiny dangling wire loops underneath
                wire_c = (68, 228, 234) if eff_theme != "lair" else (232, 68, 86)
                pygame.draw.rect(surface, wire_c, (px + 3, py + 2, 2, 2))
                pygame.draw.rect(surface, wire_c, (px + pw - 5, py + 2, 2, 2))
                if pw >= 44:
                    mid = px + pw // 2
                    pygame.draw.lines(surface, (36, 44, 58), False, [(mid - 14, py + ph), (mid - 4, py + ph + 5), (mid + 6, py + ph + 4), (mid + 14, py + ph)], 1)
            else:
                # Subtle stone chiseled underside shadow & corner bolts
                pygame.draw.line(surface, (18, 20, 30), (px + 2, py + ph), (px + pw - 3, py + ph), 1)
                pygame.draw.rect(surface, (124, 132, 148), (px + 3, py + 2, 2, 1))
                pygame.draw.rect(surface, (124, 132, 148), (px + pw - 5, py + 2, 2, 1))

    # ------------------------------------------------------------------
    # Layer B: Reactive Grass, Decals, Rain Splashes & Ambient Critters
    # ------------------------------------------------------------------

    def render_ground_life_and_decals(
        self,
        surface: pygame.Surface,
        eff_theme: str,
        cx: int,
        cy: int,
        time_s: float,
    ) -> None:
        # 1. Distant ambient birds / drones / cats / fireflies
        for c in self.critters:
            sx, sy = int(c.x - cx), int(c.y - cy)
            if sx < -20 or sx > VIRTUAL_WIDTH + 20 or sy < -20 or sy > VIRTUAL_HEIGHT + 20:
                continue
            if c.kind == "bird":
                flap = int(math.sin(c.phase * 2.2) * 2.5)
                pygame.draw.line(surface, c.color, (sx - 4, sy + flap), (sx, sy), 1)
                pygame.draw.line(surface, c.color, (sx, sy), (sx + 4, sy + flap), 1)
            elif c.kind == "drone":
                bob = int(math.sin(c.phase) * 2)
                pygame.draw.rect(surface, (28, 34, 48), (sx - 4, sy + bob - 2, 8, 4))
                pygame.draw.rect(surface, c.color, (sx - 1, sy + bob - 1, 2, 2))
            elif c.kind == "firefly":
                tw = 0.55 + 0.45 * math.sin(c.phase * 1.9)
                col = (int(c.color[0] * tw), int(c.color[1] * tw), int(c.color[2] * tw))
                pygame.draw.rect(surface, col, (sx, sy, 2, 2))
            elif c.kind == "cat":
                # Adorable silhouette Petersburg cat sitting on balcony with swaying tail & glowing eyes!
                body_c = c.color
                pygame.draw.ellipse(surface, body_c, (sx - 4, sy - 7, 8, 7))
                pygame.draw.circle(surface, body_c, (sx - 2, sy - 9), 3)
                pygame.draw.polygon(surface, body_c, [(sx - 5, sy - 11), (sx - 4, sy - 14), (sx - 2, sy - 11)])
                pygame.draw.polygon(surface, body_c, [(sx - 1, sy - 11), (sx, sy - 14), (sx + 1, sy - 11)])
                # Blinking golden cat eyes
                if int(time_s * 1.5 + c.phase) % 5 != 0:
                    pygame.draw.rect(surface, (255, 224, 92), (sx - 4, sy - 10, 1, 1))
                    pygame.draw.rect(surface, (255, 224, 92), (sx - 1, sy - 10, 1, 1))
                # Gently swaying tail
                tw_x = int(math.sin(time_s * 2.4 + c.phase) * 3)
                pygame.draw.lines(surface, body_c, False, [(sx + 3, sy - 2), (sx + 6, sy - 5), (sx + 5 + tw_x, sy - 9)], 2)

        # 2. Reactive swaying grass blades
        for g in self.grass:
            sx, sy = int(g.x - cx), int(g.y - cy)
            if -8 <= sx <= VIRTUAL_WIDTH + 8 and -12 <= sy <= VIRTUAL_HEIGHT + 12:
                tip_x = sx + int(round(g.bend))
                tip_y = sy - g.h
                pygame.draw.line(surface, g.color, (sx, sy), (tip_x, tip_y), 1)
                pygame.draw.rect(surface, g.tip_color, (tip_x, tip_y, 1, 2))

        # 3. Temporary Elemental Ground Decals (Embers / Frost Crust / Time Runes!)
        for d in self.decals:
            sx, sy = int(d.x - cx), int(d.y - cy)
            if sx < -32 or sx > VIRTUAL_WIDTH + 32:
                continue
            fade = max(0.2, min(1.0, d.life / max(0.01, d.max_life)))
            hw = d.width // 2
            if d.kind == "ember":
                pygame.draw.line(surface, (int(72 * fade), int(28 * fade), int(18 * fade)), (sx - hw, sy), (sx + hw, sy), 2)
                glow_c = (int(255 * fade), int(146 * fade), int(44 * fade))
                for ox in range(-hw + 2, hw - 1, 5):
                    if int(time_s * 8 + ox) % 2 == 0:
                        pygame.draw.rect(surface, glow_c, (sx + ox, sy - 1, 2, 2))
            elif d.kind == "frost":
                ice_c = (int(142 * fade), int(232 * fade), int(255 * fade))
                pygame.draw.line(surface, ice_c, (sx - hw, sy), (sx + hw, sy), 2)
                for ox in (-hw + 3, 0, hw - 3):
                    pygame.draw.line(surface, (230, 248, 255), (sx + ox, sy), (sx + ox, sy - 3), 1)
            else:
                # Golden time-rune shimmer
                t_c = (int(255 * fade), int(218 * fade), int(92 * fade))
                pygame.draw.line(surface, t_c, (sx - hw, sy), (sx + hw, sy), 1)
                pygame.draw.circle(surface, t_c, (sx, sy - 1), max(2, int(4 * fade)), 1)

        # 4. Raindrop splash ripples
        for sp in self.splashes:
            sx, sy = int(sp.x - cx), int(sp.y - cy)
            if 0 <= sx < VIRTUAL_WIDTH and 0 <= sy < VIRTUAL_HEIGHT:
                p = 1.0 - (sp.life / max(0.01, sp.max_life))
                rad = max(2, int(2 + p * 6))
                pygame.draw.ellipse(surface, sp.color, (sx - rad, sy - 1, rad * 2, 3), 1)

        # 5. Ground reaction dust/water/snow/ember motes
        for m in self.dust_motes:
            sx, sy = int(m[0] - cx), int(m[1] - cy)
            if 0 <= sx < VIRTUAL_WIDTH and 0 <= sy < VIRTUAL_HEIGHT:
                fade = max(0.25, m[4] / max(0.01, m[5]))
                col = (int(m[6] * fade), int(m[7] * fade), int(m[8] * fade))
                sz = int(m[9])
                pygame.draw.rect(surface, col, (sx, sy, sz, sz))

    # ------------------------------------------------------------------
    # Layer C (After entities, before near-foreground): 2D Lighting + Color Grading
    # ------------------------------------------------------------------

    def render_dynamic_lighting(
        self,
        surface: pygame.Surface,
        eff_theme: str,
        cx: int,
        cy: int,
        time_s: float,
        players: Sequence,
        enemies: Sequence,
        projectiles: Sequence,
    ) -> None:
        """Applies additive 2D point lights for torches, heroes, abilities, projectiles & bosses
        plus subtle biome color grading!"""
        lights: List[Tuple[int, int, int, RGB]] = []

        # 1. Level torches (warm flickering firelight)
        flick = int(math.sin(time_s * 11.0) * 3)
        for torch in self.level.torches:
            tx, ty = int(torch.x - cx) + 4, int(torch.y - cy) + 6
            if -56 <= tx <= VIRTUAL_WIDTH + 56 and -56 <= ty <= VIRTUAL_HEIGHT + 56:
                lights.append((tx, ty, 38 + flick, (255, 168, 72)))

        # 2. Hero active ability & gear glows
        for pl in players:
            if not getattr(pl, "alive", False):
                continue
            px, py = int(pl.x + pl.w * 0.5 - cx), int(pl.y + pl.h * 0.45 - cy)
            if -72 <= px <= VIRTUAL_WIDTH + 72:
                hid = getattr(pl, "hero_id", "")
                if getattr(pl, "is_shield_active", False):
                    lights.append((px, py, 44, (112, 224, 255)))
                elif getattr(pl, "is_flying", False) or getattr(pl, "creep_flight_active", False):
                    lc = (96, 246, 196) if hid == "lena" else ((255, 148, 224) if hid == "masha" else (188, 132, 255))
                    lights.append((px, py, 36, lc))
                elif hid == "phil":
                    elem = getattr(pl, "active_element", "fireball")
                    ec = (255, 136, 56) if elem == "fireball" else ((96, 224, 255) if elem == "freezeball" else ((255, 220, 96) if elem == "timeball" else (188, 112, 255)))
                    lights.append((px, py - 4, 28, ec))
                elif hid == "vic" and getattr(pl, "exo_active", False):
                    lights.append((px, py, 48, (96, 248, 164)))
                elif eff_theme in ("sewers", "mine", "throne", "lair", "final_spb", "junk_night", "tower", "mothership"):
                    # Subtle hero readability rim-light on dark levels!
                    lights.append((px, py, 26, (124, 152, 198)))

        # 3. Projectiles (fireballs, freezeballs, timeballs, bolts & rockets cast real colored light!)
        for pr in projectiles[:16]:
            px, py = int(getattr(pr, "x", 0) - cx), int(getattr(pr, "y", 0) - cy)
            if -40 <= px <= VIRTUAL_WIDTH + 40 and -40 <= py <= VIRTUAL_HEIGHT + 40:
                k = getattr(pr, "kind", "")
                if k == "fireball":
                    lights.append((px, py, 30, (255, 132, 48)))
                elif k == "freezeball":
                    lights.append((px, py, 28, (96, 228, 255)))
                elif k == "timeball":
                    lights.append((px, py, 30, (255, 220, 88)))
                elif k == "energyball":
                    lights.append((px, py, 30, (196, 112, 255)))
                else:
                    lights.append((px, py, 18, (148, 232, 255)))

        # 4. Bosses & Glowing Enemies
        for en in enemies[:14]:
            if not getattr(en, "alive", False):
                continue
            ex, ey = int(en.box.centerx - cx), int(en.box.centery - cy)
            if -72 <= ex <= VIRTUAL_WIDTH + 72:
                cname = type(en).__name__
                if "Mourgarth" in cname:
                    lights.append((ex, ey - 10, 56, (108, 212, 255)))
                elif "Scorpion" in cname or "TVMonster" in cname:
                    lights.append((ex, ey, 46, (72, 244, 236)))
                elif "Piggy" in cname:
                    lights.append((ex, ey, 42, (255, 206, 86)))
                elif "Stalker" in cname:
                    lights.append((ex, ey, 46, (212, 76, 255)))
                elif "PossessedCitizen" in cname:
                    lights.append((ex, ey - 10, 20, (82, 218, 255)))

        # 5. Firefly micro-glows
        for c in self.critters:
            if c.kind == "firefly":
                fx, fy = int(c.x - cx), int(c.y - cy)
                if -16 <= fx <= VIRTUAL_WIDTH + 16 and -16 <= fy <= VIRTUAL_HEIGHT + 16:
                    lights.append((fx, fy, 11, c.color))

        # Blit silky premultiplied radial glows (BLEND_RGB_ADD on black = zero hard edges, locked 60 FPS!)
        for lx, ly, rad, col in lights[:36]:
            strength = 0.28 if rad >= 34 else 0.34
            g_surf = self._get_glow(rad, col, strength=strength)
            surface.blit(g_surf, (lx - rad, ly - rad), special_flags=pygame.BLEND_RGB_ADD)

        # 6. Subtle Cinematic Biome Color Grading
        grade = self._get_grade_overlay(eff_theme)
        if grade is not None:
            surface.blit(grade, (0, 0))
