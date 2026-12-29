"""Rich 16-bit VFX system: particles, expanding shockwaves, weapon slash arcs, afterimages, and HD text."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any, List, Tuple

from src.core.settings import VIRTUAL_HEIGHT, VIRTUAL_WIDTH


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    color: Tuple[int, int, int]
    size: int
    life: float
    max_life: float
    gravity: float = 0.0
    bounce_y: float | None = None
    bounces_left: int = 0


@dataclass
class ShockwaveRing:
    x: float
    y: float
    radius: float
    max_radius: float
    color: Tuple[int, int, int]
    life: float
    max_life: float
    width: int = 2


@dataclass
class SlashArc:
    x: float
    y: float
    facing: int
    radius: float
    color: Tuple[int, int, int]
    core_color: Tuple[int, int, int]
    life: float
    max_life: float
    heavy: bool = False
    style: str = "down"  # "down" | "up" | "spin" | "sonic"
    combo_tier: int = 0


@dataclass
class ImpactSpark:
    """Fast directional speed-line spark bursting along the strike vector."""

    x: float
    y: float
    vx: float
    vy: float
    length: float
    color: Tuple[int, int, int]
    life: float
    max_life: float
    thickness: int = 1


@dataclass
class ImpactStar:
    """Crisp 4-point impact flash (and dramatic diagonal slash line on enemy kills!)."""

    x: float
    y: float
    radius: float
    color: Tuple[int, int, int]
    core_color: Tuple[int, int, int]
    life: float
    max_life: float
    angle: float = 0.0
    finisher: bool = False


@dataclass
class Afterimage:
    x: float
    y: float
    surface: Any  # pygame.Surface
    life: float
    max_life: float


@dataclass
class FloatingText:
    x: float
    y: float
    vy: float
    text: str
    color: Tuple[int, int, int]
    life: float
    big: bool = False


@dataclass
class FeatherParticle:
    """Delicate pale floating feather drifting gently in the air (Legendary Kira shot VFX)."""

    x: float
    y: float
    vx: float
    vy: float
    phase: float
    life: float
    max_life: float
    tilt: int = 1


@dataclass
class ArcadeIconParticle:
    """8-bit retro arcade heart or error [X] icon popping around School Phil's hands on spell cast!"""

    x: float
    y: float
    vx: float
    vy: float
    kind: str  # "heart" | "error"
    life: float
    max_life: float


@dataclass
class PaperScrapParticle:
    """Fluttering tiny paper note fluttering out of School Vic's tech gauntlet on shot."""

    x: float
    y: float
    vx: float
    vy: float
    phase: float
    life: float
    max_life: float


@dataclass
class GearParticle:
    """Tiny tumbling brass/steel cog dropping from Alpine Vic's gauntlet on attack."""

    x: float
    y: float
    vx: float
    vy: float
    color: Tuple[int, int, int]
    life: float
    max_life: float
    bounce_y: float
    bounces_left: int = 2


@dataclass
class LaserTracer:
    """Crisp red laser tracer line left behind Corrupted Vic's shots."""

    x1: float
    y1: float
    x2: float
    y2: float
    color: Tuple[int, int, int]
    life: float
    max_life: float


@dataclass
class MusicNoteParticle:
    """Tiny floating pixel musical note (Alpine Masha & Alpine Lena attack VFX)."""

    x: float
    y: float
    vx: float
    vy: float
    phase: float
    color: Tuple[int, int, int]
    life: float
    max_life: float


@dataclass
class SalamanderDebrisParticle:
    """Tiny lizard tail or 3-clawed lizard paw showering out of Salamander Lena's attacks!"""

    x: float
    y: float
    vx: float
    vy: float
    kind: str  # "tail" | "paw"
    facing: int
    life: float
    max_life: float
    bounce_y: float
    bounces_left: int = 2


@dataclass
class GreenLightningVFX:
    """Jagged neon-green lightning arc crackling around Salamander Lena's strike!"""

    points: List[Tuple[float, float]]
    life: float
    max_life: float


@dataclass
class SnowFlake:
    x: float
    y: float
    vx: float
    vy: float
    size: int
    alpha: int


class ParticleSystem:
    """Manages sparks, straw debris, fire/frost explosions, slash arcs, shockwaves, afterimages, and snow."""

    def __init__(self) -> None:
        self.particles: List[Particle] = []
        self.rings: List[ShockwaveRing] = []
        self.slashes: List[SlashArc] = []
        self.sparks: List[ImpactSpark] = []
        self.stars: List[ImpactStar] = []
        self.afterimages: List[Afterimage] = []
        self.texts: List[FloatingText] = []
        self.feathers: List[FeatherParticle] = []
        self.arcade_icons: List[ArcadeIconParticle] = []
        self.papers: List[PaperScrapParticle] = []
        self.gears: List[GearParticle] = []
        self.lasers: List[LaserTracer] = []
        self.notes: List[MusicNoteParticle] = []
        self.salamander_debris: List[SalamanderDebrisParticle] = []
        self.lightnings: List[GreenLightningVFX] = []
        self.snow: List[SnowFlake] = [
            SnowFlake(
                x=random.uniform(0, VIRTUAL_WIDTH),
                y=random.uniform(0, VIRTUAL_HEIGHT),
                vx=random.uniform(-16.0, -5.0),
                vy=random.uniform(12.0, 28.0),
                size=1 if random.random() < 0.76 else 2,
                alpha=random.randint(90, 185),
            )
            for _ in range(52)
        ]

    def clear(self) -> None:
        """Clears transient world VFX (particles, rings, slashes, sparks, stars, afterimages, texts) on zone transition."""
        self.particles.clear()
        self.rings.clear()
        self.slashes.clear()
        self.sparks.clear()
        self.stars.clear()
        self.afterimages.clear()
        self.texts.clear()
        self.feathers.clear()
        self.arcade_icons.clear()
        self.papers.clear()
        self.gears.clear()
        self.lasers.clear()
        self.notes.clear()
        self.salamander_debris.clear()
        self.lightnings.clear()

    def emit_burst(
        self,
        x: float,
        y: float,
        color: Tuple[int, int, int],
        count: int = 10,
        speed: float = 85.0,
        gravity: float = 180.0,
        size: int = 2,
        life: float = 0.36,
    ) -> None:
        for _ in range(count):
            angle = random.uniform(0.0, math.tau)
            mag = random.uniform(speed * 0.25, speed)
            vx = math.cos(angle) * mag
            vy = math.sin(angle) * mag - speed * 0.22
            ml = random.uniform(life * 0.65, life * 1.25)
            self.particles.append(
                Particle(x=x, y=y, vx=vx, vy=vy, color=color, size=size, life=ml, max_life=ml, gravity=gravity)
            )

    def emit_dust(self, x: float, y: float, count: int = 4, spread: float = 28.0) -> None:
        for _ in range(count):
            vx = random.uniform(-spread, spread)
            vy = random.uniform(-24.0, -6.0)
            ml = random.uniform(0.22, 0.40)
            col = (174, 184, 202) if random.random() < 0.55 else (126, 134, 152)
            self.particles.append(
                Particle(x=x + random.uniform(-4, 4), y=y, vx=vx, vy=vy, color=col, size=random.choice((1, 2)), life=ml, max_life=ml, gravity=30.0)
            )

    def emit_sprint_dust(self, x: float, y: float, facing: int, theme: str = "alpine", accent: Tuple[int, int, int] = (232, 232, 240)) -> None:
        """Kicks up brisk biome-colored dust puffs, snow powder, water droplets, or crystal sparks while sprinting."""
        if theme in ("farm", "forest", "village"):
            pal = [(118, 186, 74), (176, 152, 102), (242, 224, 158)]
        elif theme == "sewers":
            pal = [(76, 232, 128), (122, 255, 168), (52, 168, 96)]
        elif theme in ("petersburg", "final_spb"):
            pal = [(134, 206, 248), (192, 232, 255), (124, 134, 152)]
        elif theme == "mine":
            pal = [(76, 242, 234), (186, 255, 252), (118, 136, 154)]
        else:
            pal = [(222, 236, 252), (184, 204, 228), (248, 252, 255)]
        for _ in range(4):
            vx = -facing * random.uniform(34.0, 88.0)
            vy = random.uniform(-36.0, -10.0)
            ml = random.uniform(0.20, 0.36)
            col = random.choice(pal)
            self.particles.append(
                Particle(
                    x=x - facing * random.uniform(2, 8),
                    y=y - random.uniform(0, 3),
                    vx=vx,
                    vy=vy,
                    color=col,
                    size=random.choice((1, 2)),
                    life=ml,
                    max_life=ml,
                    gravity=95.0 if theme in ("sewers", "petersburg", "final_spb") else 65.0,
                )
            )
        # Subtle hero-colored air spark trailing behind shoulders
        ml = random.uniform(0.16, 0.26)
        self.particles.append(
            Particle(
                x=x - facing * random.uniform(4, 10),
                y=y - random.uniform(10, 24),
                vx=-facing * random.uniform(62.0, 105.0),
                vy=random.uniform(-6.0, 6.0),
                color=accent,
                size=1,
                life=ml,
                max_life=ml,
                gravity=0.0,
            )
        )

    def emit_surface_landing(self, x: float, y: float, impact_vy: float, theme: str = "alpine") -> None:
        """Biome-reactive landing burst: snow puffs, puddle splash rings, crystal dust, or stone dust."""
        heavy = impact_vy > 220.0
        cnt = 12 if heavy else 7
        if theme in ("petersburg", "final_spb"):
            cols = ((142, 214, 252), (206, 240, 255), (120, 134, 152))
            ring_col = (146, 218, 252)
        elif theme == "sewers":
            cols = ((82, 244, 138), (156, 255, 186), (52, 168, 92))
            ring_col = (92, 244, 146)
        elif theme == "mine":
            cols = ((82, 244, 236), (196, 255, 252), (112, 132, 148))
            ring_col = (86, 244, 236)
        elif theme in ("alpine", "castle", "shop", "bridge", "quarter"):
            cols = ((232, 244, 255), (196, 214, 236), (255, 255, 255))
            ring_col = (212, 228, 246)
        else:
            cols = ((188, 196, 212), (144, 154, 172), (222, 228, 238))
            ring_col = (176, 186, 204)
        for _ in range(cnt):
            vx = random.uniform(-68.0 if heavy else -46.0, 68.0 if heavy else 46.0)
            vy = random.uniform(-68.0 if heavy else -34.0, -10.0)
            ml = random.uniform(0.20, 0.42 if heavy else 0.30)
            self.particles.append(
                Particle(
                    x=x + random.uniform(-6, 6),
                    y=y,
                    vx=vx,
                    vy=vy,
                    color=random.choice(cols),
                    size=2 if (heavy and random.random() < 0.45) else 1,
                    life=ml,
                    max_life=ml,
                    gravity=145.0 if theme in ("petersburg", "final_spb", "sewers") else 75.0,
                )
            )
        self.emit_ring(x, y - 1, ring_col, max_radius=18.0 if heavy else 12.0, duration=0.22 if heavy else 0.16, width=1)

    def emit_skid_turn(self, x: float, y: float, old_facing: int, theme: str = "alpine") -> None:
        """Crisp turnaround skid puff when reversing direction while running/sprinting."""
        col = (
            (156, 224, 255)
            if theme in ("petersburg", "final_spb")
            else ((92, 242, 142) if theme == "sewers" else ((232, 244, 255) if theme in ("alpine", "castle") else (194, 204, 220)))
        )
        for _ in range(5):
            ml = random.uniform(0.16, 0.30)
            self.particles.append(
                Particle(
                    x=x + old_facing * random.uniform(2, 6),
                    y=y - random.uniform(0, 2),
                    vx=old_facing * random.uniform(32.0, 78.0),
                    vy=random.uniform(-34.0, -8.0),
                    color=col,
                    size=random.choice((1, 2)),
                    life=ml,
                    max_life=ml,
                    gravity=90.0,
                )
            )

    def emit_bouncing_sparks(
        self,
        x: float,
        y: float,
        color: Tuple[int, int, int],
        floor_y: float,
        count: int = 8,
        speed: float = 110.0,
    ) -> None:
        """Purely visual metal/shield sparks that physically bounce 1-2 times off the floor."""
        for _ in range(count):
            ang = random.uniform(-math.pi * 0.92, -math.pi * 0.08)
            spd = random.uniform(speed * 0.45, speed * 1.15)
            ml = random.uniform(0.32, 0.62)
            self.particles.append(
                Particle(
                    x=x + random.uniform(-4.0, 4.0),
                    y=y + random.uniform(-4.0, 2.0),
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd - 20.0,
                    color=color if random.random() < 0.65 else (255, 250, 214),
                    size=2 if random.random() < 0.4 else 1,
                    life=ml,
                    max_life=ml,
                    gravity=290.0,
                    bounce_y=floor_y,
                    bounces_left=2,
                )
            )

    def emit_hex_shield_ripple(
        self,
        x: float,
        y: float,
        color: Tuple[int, int, int] = (255, 196, 86),
        max_radius: float = 22.0,
    ) -> None:
        """Crisp hexagonal energy-grid ripple emitted when Art's shield blocks a strike."""
        self.emit_ring(x, y, color, max_radius=max_radius, duration=0.22, width=2)
        self.emit_ring(x, y, (255, 248, 214), max_radius=max_radius * 0.62, duration=0.16, width=1)
        for i in range(6):
            ang = i * (math.tau / 6.0)
            self.particles.append(
                Particle(
                    x=x + math.cos(ang) * 7.0,
                    y=y + math.sin(ang) * 7.0,
                    vx=math.cos(ang) * 58.0,
                    vy=math.sin(ang) * 58.0,
                    color=color,
                    size=2,
                    life=0.18,
                    max_life=0.18,
                    gravity=0.0,
                )
            )

    def emit_enemy_death_debris(self, x: float, y: float, kind: str = "generic") -> None:
        """Thematic debris burst when an enemy is destroyed (robot gears/smoke, crystal shards, magic motes)."""
        floor_y = y + 20.0
        if kind in ("robot", "robot_crimson"):
            glow = (255, 76, 92) if kind == "robot_crimson" else (76, 246, 236)
            metal = ((44, 52, 66), (92, 106, 126), (146, 162, 182), glow)
            for _ in range(16):
                ang = random.uniform(0.0, math.tau)
                spd = random.uniform(55.0, 155.0)
                ml = random.uniform(0.38, 0.72)
                self.particles.append(
                    Particle(
                        x=x + random.uniform(-6, 6),
                        y=y + random.uniform(-6, 6),
                        vx=math.cos(ang) * spd,
                        vy=math.sin(ang) * spd - 45.0,
                        color=random.choice(metal),
                        size=2 if random.random() < 0.55 else 1,
                        life=ml,
                        max_life=ml,
                        gravity=240.0,
                        bounce_y=floor_y,
                        bounces_left=2,
                    )
                )
            # Rising metallic smoke wisps
            for _ in range(6):
                ml = random.uniform(0.40, 0.72)
                self.particles.append(
                    Particle(
                        x=x + random.uniform(-8, 8),
                        y=y + random.uniform(-4, 4),
                        vx=random.uniform(-16.0, 16.0),
                        vy=random.uniform(-48.0, -22.0),
                        color=(88, 96, 112),
                        size=2,
                        life=ml,
                        max_life=ml,
                        gravity=-14.0,
                    )
                )
        elif kind == "crystal":
            cols = ((76, 246, 238), (186, 255, 252), (34, 178, 184), (255, 255, 255))
            for _ in range(18):
                ang = random.uniform(0.0, math.tau)
                spd = random.uniform(60.0, 165.0)
                ml = random.uniform(0.30, 0.58)
                self.particles.append(
                    Particle(x=x, y=y, vx=math.cos(ang) * spd, vy=math.sin(ang) * spd - 40.0, color=random.choice(cols), size=2, life=ml, max_life=ml, gravity=210.0)
                )
        elif kind in ("magic", "lizard", "mourgarth", "citizen"):
            cols = (
                ((92, 248, 168), (186, 255, 214), (255, 232, 112))
                if kind == "lizard"
                else ((92, 218, 255), (176, 238, 255), (156, 112, 255))
            )
            for _ in range(16):
                ang = random.uniform(0.0, math.tau)
                spd = random.uniform(35.0, 115.0)
                ml = random.uniform(0.36, 0.70)
                self.particles.append(
                    Particle(x=x + random.uniform(-5, 5), y=y + random.uniform(-5, 5), vx=math.cos(ang) * spd, vy=math.sin(ang) * spd - 24.0, color=random.choice(cols), size=random.choice((1, 2)), life=ml, max_life=ml, gravity=-18.0)
                )
        else:
            self.emit_burst(x, y, (214, 182, 118), count=12, speed=115.0, gravity=160.0, size=2, life=0.38)

    def emit_level_up_celebration(self, cx: float, cy: float, hero_color: Tuple[int, int, int]) -> None:
        """Grand multi-layered Level-Up burst: expanding rings + rising golden stars & hero sparks."""
        self.emit_ring(cx, cy, (255, 238, 158), max_radius=54.0, duration=0.58, width=3)
        self.emit_ring(cx, cy, hero_color, max_radius=42.0, duration=0.46, width=2)
        self.emit_ring(cx, cy, (255, 255, 242), max_radius=28.0, duration=0.34, width=2)
        self.emit_burst(cx, cy, (255, 224, 96), count=32, speed=138.0, gravity=45.0, size=2, life=0.72)
        self.emit_burst(cx, cy, hero_color, count=22, speed=112.0, gravity=30.0, size=2, life=0.66)
        # Rising golden celestial sparkles along the light pillar
        for _ in range(28):
            ml = random.uniform(0.75, 1.55)
            col = random.choice(((255, 246, 186), (255, 206, 74), hero_color, (255, 255, 255)))
            self.particles.append(
                Particle(
                    x=cx + random.uniform(-22, 22),
                    y=cy + random.uniform(-8, 16),
                    vx=random.uniform(-16.0, 16.0),
                    vy=random.uniform(-96.0, -34.0),
                    color=col,
                    size=random.choice((1, 2)),
                    life=ml,
                    max_life=ml,
                    gravity=-12.0,
                )
            )

    def emit_ember(self, x: float, y: float, color: Tuple[int, int, int] = (248, 154, 54)) -> None:
        ml = random.uniform(0.45, 0.85)
        self.particles.append(
            Particle(
                x=x + random.uniform(-3, 3),
                y=y,
                vx=random.uniform(-10.0, 10.0),
                vy=random.uniform(-34.0, -14.0),
                color=color,
                size=1,
                life=ml,
                max_life=ml,
                gravity=-8.0,
            )
        )

    def emit_ring(
        self,
        x: float,
        y: float,
        color: Tuple[int, int, int],
        max_radius: float = 22.0,
        duration: float = 0.24,
        width: int = 2,
    ) -> None:
        self.rings.append(
            ShockwaveRing(x=x, y=y, radius=3.0, max_radius=max_radius, color=color, life=duration, max_life=duration, width=width)
        )

    def emit_slash(
        self,
        x: float,
        y: float,
        facing: int,
        color: Tuple[int, int, int],
        core_color: Tuple[int, int, int] = (255, 240, 210),
        radius: float = 16.0,
        heavy: bool = False,
        style: str = "down",
        combo_tier: int = 0,
    ) -> None:
        dur = 0.21 if (heavy or style == "spin") else 0.16
        self.slashes.append(
            SlashArc(
                x=x,
                y=y,
                facing=facing,
                radius=radius,
                color=color,
                core_color=core_color,
                life=dur,
                max_life=dur,
                heavy=heavy,
                style=style,
                combo_tier=combo_tier,
            )
        )

    def emit_hit_sparks(
        self,
        x: float,
        y: float,
        dir_x: float,
        color: Tuple[int, int, int],
        core_color: Tuple[int, int, int] = (255, 250, 224),
        count: int = 9,
        speed: float = 175.0,
        spread_rad: float = 0.92,
        thickness: int = 1,
    ) -> None:
        """Fires crisp directional speed-line sparks along the impact vector (Dead Cells feel!)."""
        base_ang = 0.0 if dir_x >= 0 else math.pi
        for i in range(count):
            ang = base_ang + random.uniform(-spread_rad, spread_rad)
            mag = random.uniform(speed * 0.45, speed * 1.15)
            ml = random.uniform(0.11, 0.23)
            col = core_color if (i % 3 == 0) else color
            self.sparks.append(
                ImpactSpark(
                    x=x + random.uniform(-3.0, 3.0),
                    y=y + random.uniform(-4.0, 4.0),
                    vx=math.cos(ang) * mag,
                    vy=math.sin(ang) * mag,
                    length=random.uniform(7.0, 15.0),
                    color=col,
                    life=ml,
                    max_life=ml,
                    thickness=thickness if i % 2 == 0 else 1,
                )
            )

    def emit_impact_star(
        self,
        x: float,
        y: float,
        color: Tuple[int, int, int],
        core_color: Tuple[int, int, int] = (255, 255, 244),
        radius: float = 16.0,
        duration: float = 0.14,
        finisher: bool = False,
    ) -> None:
        self.stars.append(
            ImpactStar(
                x=x,
                y=y,
                radius=radius,
                color=color,
                core_color=core_color,
                life=duration,
                max_life=duration,
                angle=random.uniform(-0.35, 0.35),
                finisher=finisher,
            )
        )

    def emit_afterimage(self, x: float, y: float, surface: Any, duration: float = 0.16) -> None:
        if surface is not None:
            self.afterimages.append(Afterimage(x=x, y=y, surface=surface, life=duration, max_life=duration))

    def emit_feathers(self, x: float, y: float, facing: int = 1, count: int = 5) -> None:
        """Spawns delicate pale floating feathers that hover & drift softly after a Legendary Kira shot."""
        for i in range(count):
            ml = random.uniform(0.75, 1.12)
            self.feathers.append(
                FeatherParticle(
                    x=x + facing * random.uniform(0.0, 16.0) + random.uniform(-4.0, 4.0),
                    y=y + random.uniform(-7.0, 5.0),
                    vx=facing * random.uniform(8.0, 24.0) + random.uniform(-6.0, 6.0),
                    vy=random.uniform(-18.0, -5.0),
                    phase=random.uniform(0.0, math.tau),
                    life=ml,
                    max_life=ml,
                    tilt=1 if (i % 2 == 0) else -1,
                )
            )

    def emit_arcade_icons(self, x: float, y: float, count: int = 4) -> None:
        """Spawns retro arcade pixel hearts & error [X] icons popping around School Phil's hands on cast."""
        for i in range(count):
            ang = -math.pi * 0.90 + (i + 0.5) * (math.pi * 0.80 / max(1, count)) + random.uniform(-0.18, 0.18)
            spd = random.uniform(22.0, 42.0)
            ml = random.uniform(0.62, 0.92)
            self.arcade_icons.append(
                ArcadeIconParticle(
                    x=x + random.uniform(-6.0, 6.0),
                    y=y + random.uniform(-6.0, 4.0),
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd - 14.0,
                    kind="heart" if (i % 2 == 0) else "error",
                    life=ml,
                    max_life=ml,
                )
            )

    def emit_paper_scraps(self, x: float, y: float, facing: int = 1, count: int = 7) -> None:
        """Spawns tiny fluttering white/cream school paper scraps from School Vic's shot."""
        for _ in range(count):
            ml = random.uniform(0.62, 0.98)
            self.papers.append(
                PaperScrapParticle(
                    x=x + random.uniform(-4.0, 6.0),
                    y=y + random.uniform(-5.0, 4.0),
                    vx=facing * random.uniform(26.0, 66.0) + random.uniform(-12.0, 12.0),
                    vy=random.uniform(-42.0, -10.0),
                    phase=random.uniform(0.0, math.tau),
                    life=ml,
                    max_life=ml,
                )
            )

    def emit_gears(self, x: float, y: float, facing: int = 1, ground_y: float = 220.0, count: int = 6) -> None:
        """Spawns tiny brass & steel tumbling gears from Alpine Vic's attacks."""
        gear_cols = ((232, 186, 86), (192, 206, 224), (206, 148, 62), (248, 218, 126))
        for _ in range(count):
            ml = random.uniform(0.58, 0.88)
            self.gears.append(
                GearParticle(
                    x=x + random.uniform(-4.0, 6.0),
                    y=y + random.uniform(-5.0, 4.0),
                    vx=facing * random.uniform(20.0, 62.0) + random.uniform(-18.0, 18.0),
                    vy=random.uniform(-68.0, -22.0),
                    color=random.choice(gear_cols),
                    life=ml,
                    max_life=ml,
                    bounce_y=ground_y,
                    bounces_left=2,
                )
            )

    def emit_laser_tracer(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: Tuple[int, int, int] = (255, 48, 68),
        duration: float = 0.24,
    ) -> None:
        self.lasers.append(LaserTracer(x1=x1, y1=y1, x2=x2, y2=y2, color=color, life=duration, max_life=duration))

    def emit_music_notes(self, x: float, y: float, facing: int = 1, count: int = 5) -> None:
        """Spawns tiny frosty-gold pixel musical notes (Alpine Masha & Alpine Lena strikes)."""
        note_cols = ((148, 232, 255), (255, 236, 138), (236, 250, 255), (126, 246, 198))
        for _ in range(count):
            ml = random.uniform(0.60, 0.90)
            self.notes.append(
                MusicNoteParticle(
                    x=x + random.uniform(-5.0, 8.0),
                    y=y + random.uniform(-8.0, 4.0),
                    vx=facing * random.uniform(16.0, 42.0) + random.uniform(-10.0, 10.0),
                    vy=random.uniform(-40.0, -16.0),
                    phase=random.uniform(0.0, math.tau),
                    color=random.choice(note_cols),
                    life=ml,
                    max_life=ml,
                )
            )

    def emit_salamander_strike(
        self,
        x: float,
        y: float,
        facing: int = 1,
        ground_y: float = 220.0,
    ) -> None:
        """Spawns lizard tails, lizard paws, and jagged neon-green lightning bolts (Salamander Lena attack VFX!)."""
        for i in range(6):
            ml = random.uniform(0.62, 0.96)
            self.salamander_debris.append(
                SalamanderDebrisParticle(
                    x=x + random.uniform(-4.0, 10.0),
                    y=y + random.uniform(-8.0, 4.0),
                    vx=facing * random.uniform(24.0, 74.0) + random.uniform(-18.0, 18.0),
                    vy=random.uniform(-78.0, -24.0),
                    kind="tail" if i % 2 == 0 else "paw",
                    facing=facing,
                    life=ml,
                    max_life=ml,
                    bounce_y=ground_y,
                    bounces_left=2,
                )
            )
        for _ in range(4):
            pts: List[Tuple[float, float]] = [(x, y)]
            cx_l, cy_l = x, y
            for seg in range(4):
                cx_l += facing * random.uniform(6.0, 13.0) + random.uniform(-3.0, 3.0)
                cy_l += random.uniform(-10.0, 10.0)
                pts.append((cx_l, cy_l))
            self.lightnings.append(GreenLightningVFX(points=pts, life=0.22, max_life=0.22))

    def emit_text(self, x: float, y: float, text: str, color: Tuple[int, int, int], big: bool = False) -> None:
        self.texts.append(FloatingText(x=x, y=y, vy=-32.0 if big else -26.0, text=text, color=color, life=0.85 if big else 0.70, big=big))

    def update(self, dt: float) -> None:
        for p in self.particles:
            p.vy += p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            if p.bounce_y is not None and p.bounces_left > 0 and p.y >= p.bounce_y and p.vy > 0.0:
                p.y = p.bounce_y
                p.vy = -p.vy * 0.45
                p.vx *= 0.70
                p.bounces_left -= 1
            p.life -= dt
        self.particles = [p for p in self.particles if p.life > 0.0]

        for r in self.rings:
            r.life -= dt
            progress = 1.0 - max(0.0, r.life / max(0.001, r.max_life))
            r.radius = 3.0 + (r.max_radius - 3.0) * (1.0 - (1.0 - progress) ** 2)
        self.rings = [r for r in self.rings if r.life > 0.0]

        for sl in self.slashes:
            sl.life -= dt
        self.slashes = [sl for sl in self.slashes if sl.life > 0.0]

        for sp in self.sparks:
            sp.x += sp.vx * dt
            sp.y += sp.vy * dt
            sp.vx *= 0.88
            sp.vy *= 0.88
            sp.life -= dt
        self.sparks = [sp for sp in self.sparks if sp.life > 0.0]

        for st in self.stars:
            st.life -= dt
        self.stars = [st for st in self.stars if st.life > 0.0]

        for ai in self.afterimages:
            ai.life -= dt
        self.afterimages = [ai for ai in self.afterimages if ai.life > 0.0]

        for t in self.texts:
            t.y += t.vy * dt
            t.vy *= 0.93
            t.life -= dt
        self.texts = [t for t in self.texts if t.life > 0.0]

        for ft in self.feathers:
            ft.phase += dt * 7.5
            ft.x += (ft.vx + math.sin(ft.phase) * 14.0) * dt
            ft.y += ft.vy * dt
            ft.vx *= 0.94
            ft.vy = min(14.0, ft.vy + 24.0 * dt)
            ft.life -= dt
        self.feathers = [ft for ft in self.feathers if ft.life > 0.0]

        for ic in self.arcade_icons:
            ic.x += ic.vx * dt
            ic.y += ic.vy * dt
            ic.vx *= 0.92
            ic.vy *= 0.94
            ic.life -= dt
        self.arcade_icons = [ic for ic in self.arcade_icons if ic.life > 0.0]

        for pp in self.papers:
            pp.phase += dt * 9.0
            pp.x += (pp.vx + math.sin(pp.phase) * 18.0) * dt
            pp.y += pp.vy * dt
            pp.vx *= 0.93
            pp.vy = min(22.0, pp.vy + 42.0 * dt)
            pp.life -= dt
        self.papers = [pp for pp in self.papers if pp.life > 0.0]

        for gr in self.gears:
            gr.vy += 260.0 * dt
            gr.x += gr.vx * dt
            gr.y += gr.vy * dt
            if gr.bounces_left > 0 and gr.y >= gr.bounce_y and gr.vy > 0.0:
                gr.y = gr.bounce_y
                gr.vy = -gr.vy * 0.42
                gr.vx *= 0.72
                gr.bounces_left -= 1
            gr.life -= dt
        self.gears = [gr for gr in self.gears if gr.life > 0.0]

        for ls in self.lasers:
            ls.life -= dt
        self.lasers = [ls for ls in self.lasers if ls.life > 0.0]

        for nt in self.notes:
            nt.phase += dt * 7.5
            nt.x += (nt.vx + math.sin(nt.phase) * 12.0) * dt
            nt.y += nt.vy * dt
            nt.vx *= 0.94
            nt.vy *= 0.96
            nt.life -= dt
        self.notes = [nt for nt in self.notes if nt.life > 0.0]

        for sd in self.salamander_debris:
            sd.vy += 240.0 * dt
            sd.x += sd.vx * dt
            sd.y += sd.vy * dt
            if sd.bounces_left > 0 and sd.y >= sd.bounce_y and sd.vy > 0.0:
                sd.y = sd.bounce_y
                sd.vy = -sd.vy * 0.42
                sd.vx *= 0.72
                sd.bounces_left -= 1
            sd.life -= dt
        self.salamander_debris = [sd for sd in self.salamander_debris if sd.life > 0.0]

        for lg in self.lightnings:
            lg.life -= dt
        self.lightnings = [lg for lg in self.lightnings if lg.life > 0.0]

        for s in self.snow:
            s.x = (s.x + s.vx * dt) % VIRTUAL_WIDTH
            s.y = (s.y + s.vy * dt) % VIRTUAL_HEIGHT
