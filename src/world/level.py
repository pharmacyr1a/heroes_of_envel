"""Level definitions — Level 1: Training Ground (Alps) and Level 2: Sewers (Underground)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from src.entities.actor import Box
from src.entities.props import BannerProp, HiddenCamera, ModernPipeProp, TorchProp, VineProp
from src.entities.ravine_enemies import RavinePillar, generate_ravine_pillars
from src.entities.tower_enemies import TvCube
from src.entities.village_entities import SuspensionBridge, VillageTreehouse, VillageVillager
from src.entities.void_entities import VoidPlatform, generate_void_platforms


@dataclass
class ShopDisplayStand:
    """In-world merchant pedestal inside Backvit's Shop (item_id=None = empty slot for future updates!)."""

    x: float
    y: float
    w: float = 34.0
    h: float = 32.0
    item_id: Optional[str] = None

    @property
    def centerx(self) -> float:
        return self.x + self.w * 0.5


@dataclass
class StoneStructure:
    """Background dark-fantasy medieval stonework (arches, pillars, ruined towers)."""

    kind: str  # "ruin_tower", "arch", "pillar", "wall_segment"
    x: int
    y: int
    w: int
    h: int


@dataclass
class LevelData:
    level_num: int
    id: str
    name: str
    subtitle: str
    theme: str  # "alpine" | "sewers"
    music_track: str
    width: int
    height: int
    ground_y: int
    spawn_x: float
    backvit_x: float
    dummy_x: float
    solids: List[Box]
    platforms: List[Box]
    structures: List[StoneStructure]
    torches: List[TorchProp]
    banners: List[BannerProp]
    modern_pipes: List[ModernPipeProp]
    hidden_camera: HiddenCamera  # Mandatory easter egg on every level!
    exit_pipe: Optional[Box] = None   # Wide underground pipe at the end of Level 1
    burst_pipe: Optional[Box] = None  # Central broken pipe to repair in Level 2
    water_y: Optional[int] = None     # Toxic glowing emerald water level in Sewers
    crate_box: Optional[Box] = None   # Wooden harvest crate on Level 3: Farm
    house_x: Optional[int] = None     # Farmer's medieval wooden hut X on Level 3: Farm
    house_interior_x: Optional[int] = None  # Threshold where player enters the hut interior seamlessly!
    farmer_x: Optional[float] = None  # Farmer NPC X (inside the wooden hut!)
    fruit_positions: List[float] = field(default_factory=list)  # Purple fruits on Farm
    blocked_pipe: Optional[Box] = None    # Blocked Level 2 pipe on Level 4: Castle
    jetpack_pickup: Optional[Box] = None  # Jetpack near left chasm on Level 4: Castle
    cliff_x: Optional[float] = None       # Left precipice drop-off X on Level 4: Castle
    gate_box: Optional[Box] = None        # Living Gate -> Boss Karkinos on Level 5: The living quarter
    abyss_y: Optional[int] = None         # Bottom abyss kill line on platform levels (Level 5)
    spawn_y: Optional[float] = None      # Optional vertical spawn Y (for multi-story Level 15!)
    tv_cubes: List[TvCube] = field(default_factory=list)  # CRT TV-cube platforms (Level 15 Communication tower!)
    aircraft_box: Optional[Box] = None   # Crashed Morgart flying aircraft on Level 16 (Fuel mine)
    mine_cart_x: Optional[float] = None  # Minecart descent station X on Level 16 (Fuel mine)
    shop_x: Optional[int] = None          # Big walk-in medieval Shop building X on Level 6: The shop
    shop_interior_x: Optional[int] = None # Threshold where player enters the Shop interior seamlessly!
    shop_counter_box: Optional[Box] = None # Backvit's cashier desk inside the Shop building!
    shop_stands: List[ShopDisplayStand] = field(default_factory=list)  # In-world item stands & empty future slots!
    bridge_start_x: Optional[int] = None   # Right-side bridge leading to the forest on Level 7: The bridge!
    bridge_gate_box: Optional[Box] = None  # Toll gate on the bridge requiring 100 coins!
    forest_exit_x: Optional[float] = None  # Crossing into the forest completes Level 7!
    vines: List[VineProp] = field(default_factory=list)  # Climbable Pandora forest vines (Level 8)!
    vell_captive_x: Optional[float] = None  # Captive Vell X on the lower glade (Level 8)!
    forest_flora_spots: List[tuple[float, float]] = field(default_factory=list)  # Harmless Pandora flora matching dormant Trap Tree!
    tree_candidate_spots: List[tuple[float, float]] = field(default_factory=list)  # Random ambush spots for Trap Tree!
    ravine_pillars: List[RavinePillar] = field(default_factory=list)  # 24 moving colored pillars (Level 9)!
    void_platforms: List[VoidPlatform] = field(default_factory=list)  # 22 moving all-collapsing cosmic platforms (Level 10)!
    # Level 11: The hidden village (Zone A Withered Forest <-> Zone B Avatar Treehouse Village!)
    portal_forest_box: Optional[Box] = None
    portal_village_box: Optional[Box] = None
    village_width: int = 2060
    village_solids: List[Box] = field(default_factory=list)
    village_platforms: List[Box] = field(default_factory=list)
    village_vines: List[VineProp] = field(default_factory=list)
    village_bridges: List[SuspensionBridge] = field(default_factory=list)
    village_houses: List[VillageTreehouse] = field(default_factory=list)
    village_villagers: List[VillageVillager] = field(default_factory=list)
    village_castle_x: Optional[int] = None
    forest_bridge: Optional[SuspensionBridge] = None
    # Level 12: Level editor (Zone A Withered Forest Boss Arena <-> Zone B Large Cosmic Level-10-Style Room!)
    editor_room_width: int = 960
    editor_room_solids: List[Box] = field(default_factory=list)
    editor_console_x: Optional[float] = None
    # Level 13: Throne room (Mourgarth's 2-story dark tech chamber with cables, bulbs, pipes, levers & throne!)
    throne_seat_x: Optional[float] = None
    throne_consoles: List[tuple[float, float]] = field(default_factory=list)
    # Level 17: The edge of the map (Scrap & Treasure Island — physical cover barricades blocking Trash Monster fireballs!)
    junk_covers: List[Box] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.hidden_camera is None:
            raise ValueError(f"Level '{self.id}' must include a HiddenCamera easter egg.")


def create_training_ground() -> LevelData:
    """Level 1: Training Ground — 1300px flat alpine courtyard with wide underground sewer pipe at end."""
    width = 1300
    height = 270
    ground_y = 224

    solids = [
        Box(0, ground_y, width, height - ground_y),
        Box(0, 148, 38, ground_y - 148),
        Box(width - 38, 142, 38, ground_y - 142),
    ]

    structures = [
        StoneStructure("ruin_tower", 54, 114, 54, ground_y - 114),
        StoneStructure("arch", 240, 142, 78, ground_y - 142),
        StoneStructure("pillar", 405, 156, 22, ground_y - 156),
        StoneStructure("pillar", 595, 156, 22, ground_y - 156),
        StoneStructure("wall_segment", 715, 154, 145, ground_y - 154),
        StoneStructure("arch", 945, 138, 86, ground_y - 138),
        StoneStructure("ruin_tower", 1164, 96, 74, ground_y - 96),
    ]

    torches = [
        TorchProp(102, ground_y - 24, 0.0),
        TorchProp(274, ground_y - 24, 0.6),
        TorchProp(414, ground_y - 24, 1.2),
        TorchProp(604, ground_y - 24, 1.8),
        TorchProp(786, ground_y - 24, 0.4),
        TorchProp(986, ground_y - 24, 1.5),
        TorchProp(1108, ground_y - 24, 2.1),
    ]

    banners = [
        BannerProp(72, 128, (132, 28, 36), 28),
        BannerProp(410, 168, (54, 42, 92), 24),
        BannerProp(600, 168, (132, 28, 36), 24),
        BannerProp(1194, 110, (132, 28, 36), 28),
    ]

    modern_pipes = [
        ModernPipeProp(x=42, y=176, flip_x=False),
        ModernPipeProp(x=1216, y=176, flip_x=True),
    ]

    # Wide open vertical underground pipe at the far right end of Level 1!
    exit_pipe = Box(1136, ground_y - 36, 48, 36)

    hidden_camera = HiddenCamera(x=1168, y=104, facing=-1)

    return LevelData(
        level_num=1,
        id="level_1_training_ground",
        name="Training Ground",
        subtitle="Уровень 1 • Средневековые Альпы",
        theme="alpine",
        music_track="training_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=175.0,
        backvit_x=258.0,
        dummy_x=455.0,
        solids=solids,
        platforms=[],
        structures=structures,
        torches=torches,
        banners=banners,
        modern_pipes=modern_pipes,
        hidden_camera=hidden_camera,
        exit_pipe=exit_pipe,
    )


def create_sewers_level() -> LevelData:
    """Level 2: Sewers — TMNT-style dark underground canal with toxic green water,
    large central platform + burst pipe, and 2 medium side platforms (player spawns on left).
    """
    width = 880
    height = 270
    ground_y = 196
    water_y = 236

    # 3 distinct platforms over glowing green sewer water (clean 42px jumpable gaps!)
    solids = [
        # Left medium platform (player spawns here!)
        Box(36, 198, 174, 72),
        # Large central platform (burst pipe in the middle!)
        Box(252, 194, 376, 76),
        # Right medium platform
        Box(670, 198, 174, 72),
        # Underground brick side boundary walls
        Box(0, 0, 36, height),
        Box(width - 36, 0, 36, height),
    ]

    # Central burst leaking pipe
    burst_pipe = Box(418, 148, 44, 46)

    modern_pipes = [
        ModernPipeProp(x=44, y=150, flip_x=False),
        ModernPipeProp(x=792, y=150, flip_x=True),
    ]

    # Very subtle hidden mini-camera nestled high in the dark sewer brickwork!
    hidden_camera = HiddenCamera(x=786, y=42, facing=-1)

    return LevelData(
        level_num=2,
        id="level_2_sewers",
        name="Sewers",
        subtitle="Уровень 2 • Подземная канализация",
        theme="sewers",
        music_track="sewers_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=108.0,
        backvit_x=-100.0,  # Backvit stays up in Training Ground
        dummy_x=440.0,
        solids=solids,
        platforms=[],
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=modern_pipes,
        hidden_camera=hidden_camera,
        burst_pipe=burst_pipe,
        water_y=water_y,
    )


def create_farm_level() -> LevelData:
    """Level 3: Farm — sunlit light-fantasy meadow, cornfield left wall, walk-in medieval wooden hut on right."""
    width = 1140
    height = 270
    ground_y = 224

    solids = [
        Box(0, ground_y, width, height - ground_y),
        # Dense tall cornfield acting as the left boundary wall!
        Box(0, 76, 92, ground_y - 76),
        # Back log wall inside the Farmer's medieval wooden hut (player walks freely into the hut!)
        Box(1070, 80, 70, ground_y - 80),
    ]

    house_x = 830
    house_interior_x = 850  # Crossing the wooden doorway smoothly fades facade to reveal cozy interior!
    crate_box = Box(806, ground_y - 26, 32, 26)  # Empty harvest crate right at the hut entrance!
    farmer_x = 976.0  # Farmer inside his wooden hut beside the table & crates!
    fruit_positions = [200.0, 325.0, 455.0, 585.0, 705.0]  # 5 purple fruits scattered across the meadow

    # Hard-to-notice tiny mini-camera tucked under the medieval thatched roof eaves!
    hidden_camera = HiddenCamera(x=840, y=144, facing=-1)

    return LevelData(
        level_num=3,
        id="level_3_farm",
        name="Farm",
        subtitle="Уровень 3 • Солнечная ферма",
        theme="farm",
        music_track="farm_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=410.0,
        backvit_x=-100.0,
        dummy_x=220.0,
        solids=solids,
        platforms=[],
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        crate_box=crate_box,
        house_x=house_x,
        house_interior_x=house_interior_x,
        farmer_x=farmer_x,
        fruit_positions=fruit_positions,
    )


def create_castle_level() -> LevelData:
    """Level 4: Castle — Same Alpine Dark-Fantasy style as Level 1, right sewer pipe BLOCKED,
    left edge opens to a cliff precipice with a Jetpack for the Hecatoncheir Boss Chase!"""
    width = 1300
    height = 270
    ground_y = 224
    cliff_x = 110.0

    # Ground starts at cliff_x (left side 0..110 is an open alpine abyss to jump into wearing the Jetpack!)
    solids = [
        Box(cliff_x, ground_y, width - cliff_x, height - ground_y),
        Box(width - 28, 130, 28, ground_y - 130),
    ]

    structures = [
        StoneStructure("ruin_tower", 160, 74, 88, 150),
        StoneStructure("arch", 420, 128, 114, 96),
        StoneStructure("pillar", 680, 102, 42, 122),
        StoneStructure("ruin_tower", 880, 68, 92, 156),
        StoneStructure("arch", 1110, 126, 110, 98),
    ]
    torches = [
        TorchProp(194, ground_y - 44, phase=0.0),
        TorchProp(468, ground_y - 44, phase=1.4),
        TorchProp(712, ground_y - 44, phase=2.3),
        TorchProp(918, ground_y - 44, phase=3.1),
        TorchProp(1152, ground_y - 44, phase=4.5),
    ]
    banners = [
        BannerProp(174, 112, (158, 36, 44)),
        BannerProp(438, 148, (88, 42, 132)),
        BannerProp(902, 110, (44, 82, 142)),
        BannerProp(1134, 148, (46, 114, 68)),
    ]
    modern_pipes = [
        ModernPipeProp(1062, ground_y - 38, flip_x=False),
    ]

    # Right side: Level 2 wide sewer pipe is now BARRICADED / BLOCKED!
    blocked_pipe = Box(width - 88, ground_y - 46, 48, 46)
    # Left side near the chasm: Jetpack pickup waiting on its stand!
    jetpack_pickup = Box(134, ground_y - 32, 28, 32)
    # Mandatory HiddenCamera (during Jetpack Chase this camera also mounts onto Obstacle #3 of the first 5!)
    hidden_camera = HiddenCamera(x=462, y=132, facing=1)

    return LevelData(
        level_num=4,
        id="level_4_castle",
        name="Castle",
        subtitle="Уровень 4 • Замок • Босс Гекатонхейр",
        theme="alpine",
        music_track="castle_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=520.0,
        backvit_x=470.0,
        dummy_x=780.0,
        solids=solids,
        platforms=[],
        structures=structures,
        torches=torches,
        banners=banners,
        modern_pipes=modern_pipes,
        hidden_camera=hidden_camera,
        blocked_pipe=blocked_pipe,
        jetpack_pickup=jetpack_pickup,
        cliff_x=cliff_x,
    )


def create_living_quarter_level() -> LevelData:
    """Level 5: The living quarter — Light+Dark fantasy medieval quarter suspended over a misty abyss:
    5 small stepping-stone platforms on the left (MUST jump!) leading to 1 large right plaza platform
    with the massive Living Gate (Boss Karkinos) guarded by 2 Morgart Robots!"""
    width = 1420
    height = 270
    ground_y = 204
    abyss_y = 262

    # 5 small jumping platforms on the left + 1 HUGE right plaza platform (x=686..1370)
    solids = [
        # Platform 1 (leftmost spawn platform)
        Box(24, 204, 86, 28),
        # Platform 2
        Box(160, 192, 78, 26),
        # Platform 3
        Box(290, 202, 82, 26),
        # Platform 4
        Box(424, 188, 78, 26),
        # Platform 5
        Box(554, 198, 80, 26),
        # BIG RIGHT PLATFORM (684px wide!) holding the 2 Morgart Robots & Massive Gate / Boss Karkinos!
        Box(686, 204, 684, 42),
        # Invisible right edge wall behind the Gate so player can't walk off right end
        Box(1368, 40, 52, 220),
    ]

    torches = [
        TorchProp(48, 204 - 24, phase=0.2),
        TorchProp(324, 202 - 24, phase=1.3),
        TorchProp(712, 204 - 24, phase=2.4),
        TorchProp(920, 204 - 24, phase=3.5),
        TorchProp(1180, 204 - 24, phase=4.6),
    ]
    # Medieval heraldic banners bolted directly onto the edges of the small stone platforms (no floating!)
    banners = [
        BannerProp(96, 206, (148, 48, 56), length=22),
        BannerProp(164, 194, (64, 96, 152), length=22),
        BannerProp(358, 204, (124, 64, 148), length=22),
        BannerProp(428, 190, (148, 48, 56), length=22),
        BannerProp(620, 200, (64, 96, 152), length=22),
    ]
    gate_box = Box(1236, 204 - 122, 118, 122)

    # Hard-to-notice Hidden Mini-Camera tucked slyly on the underside of Platform 4's stone arch!
    hidden_camera = HiddenCamera(x=456, y=214, facing=-1)

    return LevelData(
        level_num=5,
        id="level_5_living_quarter",
        name="The living quarter",
        subtitle="Уровень 5 • Жилой квартал • Босс Karkinos",
        theme="quarter",
        music_track="quarter_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=56.0,
        backvit_x=-100.0,
        dummy_x=960.0,
        solids=solids,
        platforms=[],
        structures=[],
        torches=torches,
        banners=banners,
        modern_pipes=[],
        hidden_camera=hidden_camera,
        gate_box=gate_box,
        abyss_y=abyss_y,
    )


def create_shop_level() -> LevelData:
    """Level 6: The shop — Brighter medieval alpine street (~same size as Level 1) with a grand
    448x156 walk-in medieval Shop building on the FAR LEFT featuring 6 in-world display stands
    (4 hero upgrades with icons & prices + 2 empty expansion pedestals!) and player spawn on the FAR RIGHT."""
    width = 1540
    height = 270
    ground_y = 224

    shop_x = 18
    shop_w = 448
    # Player enters the Shop seamlessly from the right street doorway (x <= shop_interior_x)!
    shop_interior_x = shop_x + shop_w - 28  # x=438
    shop_counter_box = Box(shop_x + 24, ground_y - 34, 60, 34)

    # 4 physical display stands spaced evenly across the Shop carpet (empty placeholder stands removed!)
    stand_items: tuple[Optional[str], ...] = (
        "art_speed",
        "kira_style",
        "phil_extra_spells",
        "vic_extra_fireball",
    )
    shop_stands = [
        ShopDisplayStand(
            x=float(shop_x + 118 + i * 68),
            y=float(ground_y - 36),
            w=34.0,
            h=32.0,
            item_id=uid,
        )
        for i, uid in enumerate(stand_items)
    ]

    solids = [
        Box(0, ground_y, width, height - ground_y),
        # Left back wall inside the Shop so player stays cleanly inside the building
        Box(0, 40, shop_x + 14, ground_y - 40),
        # Right stone gate pillar bounding the street edge
        Box(width - 28, 136, 28, ground_y - 136),
    ]

    structures = [
        StoneStructure("arch", 620, 144, 78, ground_y - 144),
        StoneStructure("pillar", 880, 158, 22, ground_y - 158),
        StoneStructure("wall_segment", 1060, 156, 132, ground_y - 156),
        StoneStructure("ruin_tower", 1310, 118, 52, ground_y - 118),
    ]
    torches = [
        TorchProp(492, ground_y - 24, phase=0.2),
        TorchProp(755, ground_y - 24, phase=1.4),
        TorchProp(1035, ground_y - 24, phase=2.6),
        TorchProp(1290, ground_y - 24, phase=3.8),
    ]
    banners = [
        BannerProp(654, 158, (148, 48, 56)),
        BannerProp(1118, 168, (64, 96, 152)),
        BannerProp(1332, 132, (124, 64, 148)),
    ]
    # Rare subtle alpine modern pipe easter egg continuity
    modern_pipes = [
        ModernPipeProp(1208, ground_y - 36, flip_x=True),
    ]
    # Mandatory Hidden Mini-Camera tucked slyly under the right eaves of the Shop roof!
    hidden_camera = HiddenCamera(x=shop_x + shop_w - 22, y=ground_y - 102, facing=1)

    return LevelData(
        level_num=6,
        id="level_6_the_shop",
        name="The shop",
        subtitle="Уровень 6 • Магазин и зомби-овощи",
        theme="shop",
        music_track="shop_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=1445.0,
        backvit_x=1392.0,
        dummy_x=520.0,
        solids=solids,
        platforms=[],
        structures=structures,
        torches=torches,
        banners=banners,
        modern_pipes=modern_pipes,
        hidden_camera=hidden_camera,
        shop_x=shop_x,
        shop_interior_x=shop_interior_x,
        shop_counter_box=shop_counter_box,
        shop_stands=shop_stands,
    )


def create_bridge_level() -> LevelData:
    """Level 7: The bridge — Continues directly on the SAME alpine street with Backvit's Shop on the left,
    now extending right onto the Forest Bridge blocked by a 100-coin Toll Gate & Boss Piggy Bank!"""
    base = create_shop_level()
    width = 1860
    ground_y = base.ground_y
    bridge_start_x = 1480
    bridge_gate_box = Box(1524, ground_y - 112, 64, 112)

    # Same shop left wall & ground extended across the Forest Bridge (no right stone pillar blocking the road!)
    solids = [
        Box(0, ground_y, width, base.height - ground_y),
        Box(0, 40, (base.shop_x or 18) + 14, ground_y - 40),
    ]
    torches = list(base.torches) + [
        TorchProp(1498, ground_y - 24, phase=0.9),
        TorchProp(1612, ground_y - 24, phase=2.1),
    ]
    # Hidden Mini-Camera starts tucked inside PiggyBankBoss and PHYSICALLY DROPS out of it upon defeat!
    hidden_camera = HiddenCamera(x=-100.0, y=ground_y - 8, facing=-1)

    return LevelData(
        level_num=7,
        id="level_7_the_bridge",
        name="The bridge",
        subtitle="Уровень 7 • Мост в лес • Копилка-монстр",
        theme="bridge",
        music_track="bridge_boss_theme",
        width=width,
        height=base.height,
        ground_y=ground_y,
        spawn_x=470.0,
        backvit_x=float((base.shop_x or 18) + 44),
        dummy_x=1260.0,
        solids=solids,
        platforms=[],
        structures=list(base.structures),
        torches=torches,
        banners=list(base.banners),
        modern_pipes=list(base.modern_pipes),
        hidden_camera=hidden_camera,
        shop_x=base.shop_x,
        shop_interior_x=base.shop_interior_x,
        shop_counter_box=base.shop_counter_box,
        shop_stands=list(base.shop_stands),
        bridge_start_x=bridge_start_x,
        bridge_gate_box=bridge_gate_box,
        forest_exit_x=1760.0,
    )


def create_forest_glade_level() -> LevelData:
    """Level 8: Forest glade — Spacious 2-tier mythical Avatar-style Pandora forest!
    - Floor 1 (lower): wild mossy stone platforms over a misty chasm + wide lower glade arena at right.
    - Floor 2 (upper): lush bioluminescent tree-crown canopies reachable from start OR via 7 climbable vines [W/S]!
    """
    width = 2480
    height = 270
    ground_y = 212
    abyss_y = 285

    # Floor 1: 10 wild mossy stone platforms + side bounds
    solids = [
        Box(24, 212, 172, 26),    # Start platform (vine at x=156 right here so hero chooses Tier 1 or Tier 2!)
        Box(240, 204, 140, 24),
        Box(424, 214, 152, 24),   # Vine at x=488
        Box(622, 202, 162, 24),   # Vine at x=700
        Box(830, 212, 148, 24),
        Box(1024, 204, 166, 24),  # Vine at x=1100
        Box(1236, 212, 254, 26),  # Carnivorous Trap Tree glade (x=1360) + Vine at x=1456
        Box(1536, 204, 140, 24),
        Box(1720, 210, 120, 24),  # Vine at x=1778
        Box(1884, 212, 560, 32),  # Wide lower glade: 2 Morgart Robots holding Vell captive!
        # Invisible side walls (excluded from terrain tile draw via solids[:-2])
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]

    # Floor 2: One-way bioluminescent tree-crown canopy platforms across the forest!
    platforms = [
        Box(122, 114, 228, 12),   # Crown 1 (start vine x=156)
        Box(392, 108, 250, 12),   # Crown 2 (vine x=488)
        Box(680, 114, 258, 12),   # Crown 3 (vine x=700)
        Box(980, 108, 248, 12),   # Crown 4 (vine x=1100, Hidden Mini-Camera tucked underneath!)
        Box(1268, 114, 232, 12),  # Crown 5 (above Carnivorous Tree x=1360, vine x=1456)
        Box(1542, 108, 268, 12),  # Crown 6 (vine x=1778)
        Box(1862, 116, 178, 12),  # Crown 7 overlooking lower rescue glade (vine x=1936)
    ]

    # 7 Living luminous climbable vines connecting Floor 1 stone platforms & Floor 2 tree canopies!
    vines = [
        VineProp(x=156.0, top_y=114.0, bottom_y=212.0, phase=0.0),
        VineProp(x=488.0, top_y=108.0, bottom_y=214.0, phase=1.1),
        VineProp(x=700.0, top_y=114.0, bottom_y=202.0, phase=2.2),
        VineProp(x=1100.0, top_y=108.0, bottom_y=204.0, phase=3.3),
        VineProp(x=1456.0, top_y=114.0, bottom_y=212.0, phase=4.4),
        VineProp(x=1778.0, top_y=108.0, bottom_y=210.0, phase=5.5),
        VineProp(x=1936.0, top_y=116.0, bottom_y=212.0, phase=6.2),
    ]

    # Subtle bioluminescent hidden mini-camera tucked under Crown 4's glowing bough!
    hidden_camera = HiddenCamera(x=1036.0, y=122.0, facing=-1)

    return LevelData(
        level_num=8,
        id="level_8_forest_glade",
        name="Forest glade",
        subtitle="Уровень 8 • Мифический лес • Велл и Дерево-ловушка",
        theme="forest",
        music_track="forest_glade_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=66.0,
        backvit_x=-120.0,
        dummy_x=560.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        abyss_y=abyss_y,
        vines=vines,
        vell_captive_x=2320.0,
        # 3 early harmless Pandora bushes + 4 post-Vell candidate spots (1 randomly becomes the Trap Tree each run!)
        forest_flora_spots=[(295.0, 204.0), (720.0, 202.0), (1085.0, 204.0)],
        tree_candidate_spots=[(1295.0, 212.0), (1420.0, 212.0), (1605.0, 204.0), (1765.0, 210.0)],
    )


def create_ravine_level() -> LevelData:
    """Level 9: The ravine — Mythical Pandora forest over a deep misty chasm!
    - Large left stone slab where 25 Cyber-Bees attack immediately.
    - 24 narrow chaotically moving & crisscrossing pillars marked Green (safe/save), Blue (1s fall), Red (+25 bees).
    - Far right finish slab; completing as Kira grants Level 3 (+20 HP, +5 melee, +5 bolts per crossbow)!
    """
    width = 2600
    height = 270
    ground_y = 212
    abyss_y = 286

    solids = [
        Box(24, ground_y, 340, 32),      # Large starting stone slab on the left
        Box(2210, ground_y, 370, 32),    # Finish stone slab on the right
        # Invisible side walls (excluded via solids[:-2] in renderer)
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]

    pillars = generate_ravine_pillars()

    # Mandatory Hidden Mini-Camera tucked slyly on the underside of the far-right ravine cliff!
    hidden_camera = HiddenCamera(x=2238.0, y=242.0, facing=-1)

    return LevelData(
        level_num=9,
        id="level_9_the_ravine",
        name="The ravine",
        subtitle="Уровень 9 • Ущелье • Рой кибер-пчёл и 24 столба",
        theme="ravine",
        music_track="ravine_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=74.0,
        backvit_x=-120.0,
        dummy_x=300.0,
        solids=solids,
        platforms=[],
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        abyss_y=abyss_y,
        ravine_pillars=pillars,
    )


def create_unknown_location_level() -> LevelData:
    """Level 10: Unknown location — Begins in the same mythical Pandora forest before the hero
    unmissably falls THROUGH the floor textures into a surreal cosmic out-of-bounds void!
    - Medium-sized wild cosmic landing platform where Chupacabra pops out (and steals Art's sword!).
    - 22 challenging, narrow, chaotically moving cosmic platforms — ALL collapse after 0.85s (zero bees!).
    - Far-right cosmic platform where hero corners Chupacabra (Art takes his sword back; Chupacabra apologizes & flees).
    """
    width = 2560
    height = 270
    ground_y = 204
    abyss_y = 286

    solids = [
        Box(64, ground_y, 280, 28),      # Medium wild cosmic landing platform
        Box(2130, ground_y, 390, 28),    # Far-right finish cosmic platform
        # Invisible side walls (excluded via solids[:-2] in renderer)
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]

    void_platforms = generate_void_platforms()

    # Mandatory Hidden Mini-Camera tucked slyly beneath the far-right cosmic platform!
    hidden_camera = HiddenCamera(x=2158.0, y=234.0, facing=-1)

    return LevelData(
        level_num=10,
        id="level_10_unknown_location",
        name="Unknown location",
        subtitle="Уровень 10 • Провал за текстуры • Космос и Чупакабр",
        theme="void",
        music_track="forest_glade_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=64.0,
        backvit_x=-120.0,
        dummy_x=278.0,
        solids=solids,
        platforms=[],
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        abyss_y=abyss_y,
        void_platforms=void_platforms,
    )


def create_hidden_village_level() -> LevelData:
    """Level 11: The hidden village (Vic exclusive!) — Dual-zone seamless story level:
    - Zone A: Withered, grey, dark & infected forest drained of life by Morgart, with Vell's giant glowing
      cyan stone portal, a broken suspension bridge (repaired by Vic Lv.4!), and an east clearing.
    - Zone B: Luminous Avatar/Pandora treehouse village over a dangerous abyss with stacked 2-story
      treehouses, hanging suspension bridges, adult bow-wielding villagers, and the King's Treehouse Castle!
    """
    width = 2480
    village_width = 2060
    height = 270
    ground_y = 212
    abyss_y = 286

    # Zone A: Withered Forest (west slab -> 390px chasm w/ broken suspension bridge -> east forest clearing!)
    solids = [
        Box(0, ground_y, 1185, height - ground_y),      # West withered forest (spawn, Backvit, Vell & Stone Portal)
        Box(1575, ground_y, width - 1575, height - ground_y),  # East withered forest clearing -> exit!
        # Invisible side walls (excluded via solids[:-2] in renderer)
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]
    forest_bridge = SuspensionBridge(x0=1185.0, x1=1575.0, y=float(ground_y), broken=True)
    portal_forest_box = Box(492, ground_y - 92, 76, 92)

    # Zone B: Hidden Avatar Treehouse Village (EVERY bridge & upper walkway connects cleanly edge-to-edge!)
    village_bridges = [
        SuspensionBridge(x0=234.0, x1=372.0, y=204.0, broken=False),   # Portal deck -> Treehouse 1 deck
        SuspensionBridge(x0=562.0, x1=700.0, y=204.0, broken=False),   # Treehouse 1 deck -> Treehouse 2 deck (flush!)
        SuspensionBridge(x0=920.0, x1=1082.0, y=204.0, broken=False),  # Treehouse 2 deck -> Royal Plaza (flush!)
        SuspensionBridge(x0=1340.0, x1=1548.0, y=204.0, broken=False), # Royal Plaza -> King's Treehouse Castle (flush!)
        # Upper 2nd-story hanging sky-bridges connecting the stacked treehouse balconies edge-to-edge!
        SuspensionBridge(x0=542.0, x1=716.0, y=114.0, broken=False),
        SuspensionBridge(x0=894.0, x1=1096.0, y=114.0, broken=False),
    ]
    village_solids = [
        Box(24, 204, 210, 24),    # Arrival deck with return Stone Portal (x=54)
        Box(372, 204, 190, 24),   # Treehouse 1 deck (stacked 2-story above!)
        Box(700, 204, 220, 24),   # Treehouse 2 deck (stacked 2-story above!)
        Box(1082, 204, 258, 24),  # Royal Village Plaza (King greets Vic here!)
        Box(1548, 204, 490, 28),  # King's Treehouse Castle & Banquet Hall!
        # Invisible side walls (excluded via village_solids[:-2] in renderer)
        Box(0, 0, 14, height),
        Box(village_width - 14, 0, 14, height),
    ]
    # 2nd-story stacked treehouse decks (every deck rests solidly above a lower deck; sky-bridges link them flush!)
    village_platforms = [
        Box(392, 114, 150, 12),   # 2nd-story deck directly above Treehouse 1
        Box(716, 114, 178, 12),   # 2nd-story deck directly above Treehouse 2
        Box(1096, 114, 152, 12),  # Upper lookout house directly above Royal Plaza
    ]
    village_vines = [
        VineProp(x=404.0, top_y=114.0, bottom_y=204.0, phase=0.4),
        VineProp(x=876.0, top_y=114.0, bottom_y=204.0, phase=1.8),
        VineProp(x=1112.0, top_y=114.0, bottom_y=204.0, phase=3.1),
    ]
    village_houses = [
        VillageTreehouse(x=416.0, y=204.0, tier=1),
        VillageTreehouse(x=416.0, y=114.0, tier=2),  # House stacked directly on top of house!
        VillageTreehouse(x=756.0, y=204.0, tier=1),
        VillageTreehouse(x=756.0, y=114.0, tier=2),  # House stacked directly on top of house!
        VillageTreehouse(x=1122.0, y=114.0, tier=2),
    ]
    # Adult Avatar villagers armed with glowing Vell-style energy bows across both floors!
    village_villagers = [
        VillageVillager(x=295.0, y=204.0, gender="male", facing=1, patrol_min=250.0, patrol_max=355.0),
        VillageVillager(x=470.0, y=204.0, gender="female", facing=-1, patrol_min=415.0, patrol_max=535.0),
        VillageVillager(x=462.0, y=114.0, gender="male", facing=1, patrol_min=410.0, patrol_max=520.0),
        VillageVillager(x=785.0, y=204.0, gender="female", facing=-1, patrol_min=725.0, patrol_max=895.0),
        VillageVillager(x=805.0, y=114.0, gender="male", facing=-1, patrol_min=735.0, patrol_max=860.0),
        VillageVillager(x=1156.0, y=114.0, gender="female", facing=1, patrol_min=1120.0, patrol_max=1230.0),
        VillageVillager(x=1435.0, y=204.0, gender="male", facing=-1, patrol_min=1370.0, patrol_max=1515.0),
    ]
    portal_village_box = Box(54, 204 - 92, 76, 92)

    # Mandatory Hidden Mini-Camera tucked slyly under the 2nd-story stacked Treehouse 2 roof eaves!
    hidden_camera = HiddenCamera(x=854.0, y=54.0, facing=-1)

    return LevelData(
        level_num=11,
        id="level_11_hidden_village",
        name="The hidden village",
        subtitle="Уровень 11 • Скрытая деревня (Только Вик) • Вик Ур. 4",
        theme="village",
        music_track="withered_forest_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=76.0,
        backvit_x=154.0,
        dummy_x=1130.0,
        solids=solids,
        platforms=[],
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        abyss_y=abyss_y,
        portal_forest_box=portal_forest_box,
        portal_village_box=portal_village_box,
        village_width=village_width,
        village_solids=village_solids,
        village_platforms=village_platforms,
        village_vines=village_vines,
        village_bridges=village_bridges,
        village_houses=village_houses,
        village_villagers=village_villagers,
        village_castle_x=1660,
        forest_bridge=forest_bridge,
    )


def create_level_editor_level() -> LevelData:
    """Level 12: Level editor — Continues through Morgart's withered infected forest into a boss encounter
    with the 250 HP Petrifying Tentacle Monster (25 HP tentacles, 2.5s petrifying eye bullets!).
    After victory, Backvit appears and teleports the hero into a large cosmic room in the style of
    Level 10 (Unknown location) — the LEVEL EDITOR!"""
    width = 1360
    editor_room_width = 960
    height = 270
    ground_y = 212

    # Zone A: Deep withered forest clearing where the Petrifying Tentacle Boss lurks!
    solids = [
        Box(0, ground_y, width, height - ground_y),
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]
    # Zone B: Large cosmic Level-10-style Level Editor Room!
    editor_room_solids = [
        Box(0, 212, editor_room_width, height - 212),
        Box(0, 0, 14, height),
        Box(editor_room_width - 14, 0, 14, height),
    ]
    # Mandatory Hidden Mini-Camera tucked slyly beside the holographic Level Editor Console inside the cosmic room!
    hidden_camera = HiddenCamera(x=524.0, y=136.0, facing=-1)

    return LevelData(
        level_num=12,
        id="level_12_level_editor",
        name="Level editor",
        subtitle="Уровень 12 • Окаменяющий монстр и Редактор уровней",
        theme="editor",
        music_track="withered_forest_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=76.0,
        backvit_x=640.0,
        dummy_x=820.0,
        solids=solids,
        platforms=[],
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        editor_room_width=editor_room_width,
        editor_room_solids=editor_room_solids,
        editor_console_x=438.0,
    )


def create_throne_room_level() -> LevelData:
    """Level 13: Throne room — Mourgarth's huge dark 2-floor chamber filled with cables, bulbs, pipes,
    levers, consoles, and his colossal mechanical throne!
    Home to MourgarthBoss (500 HP, 4 arms, 50 HP/hit), Phase 2 immortal crawling plug-cables (<300 HP),
    and Phase 3 4 Morgart Robots (<200 HP)!"""
    width = 1060
    height = 270
    ground_y = 212

    solids = [
        Box(0, ground_y, width, height - ground_y),
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]
    # 2nd-floor industrial catwalks + stepping bridges so players can climb up & dodge crawling floor cables!
    platforms = [
        Box(96, 170, 76, 10),     # Left step-up ledge
        Box(182, 134, 214, 12),   # Left 2nd-floor gallery
        Box(446, 168, 92, 10),    # Center step-up bridge
        Box(576, 134, 232, 12),   # Right 2nd-floor gallery
        Box(846, 170, 80, 10),    # Far-right step-up ledge
    ]
    # Industrial consoles with levers & blinking buttons across both floors
    throne_consoles = [
        (58.0, float(ground_y - 54)),
        (246.0, float(134 - 54)),
        (694.0, float(134 - 54)),
        (942.0, float(ground_y - 54)),
    ]
    # Mandatory Hidden Mini-Camera slyly tucked on an upper dark-tech conduit on the far-right 2nd floor!
    hidden_camera = HiddenCamera(x=974.0, y=72.0, facing=-1)

    return LevelData(
        level_num=13,
        id="level_13_throne_room",
        name="Throne room",
        subtitle="Уровень 13 • Замок Моргарта • Тронный зал",
        theme="throne",
        music_track="throne_room_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=78.0,
        backvit_x=132.0,
        dummy_x=740.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        throne_seat_x=660.0,
        throne_consoles=throne_consoles,
    )


def create_mourgarth_lair_level() -> LevelData:
    """Level 14: Moukgarth's lair — Same 2-floor Throne Chamber where Mourgarth revives with 500 HP & all 4 hero weapons!
    Below 250 HP:
    - As Masha: unavoidable crimson mouth-beam seals Masha in amber (level counts as passed, displays DEFEAT!).
    - As other heroes: Level 4 boss Hecatoncheir slams & shatters the floor -> fall into older, less alive lower vault
      -> ambush by 2x MorgartRobot+ & 2x Empowered Salamander (who says 'Ещё увидимся!' and flees!).
    - Completing as Phil upgrades Phil to Lv.4 (+20 HP, +5 atk, 2 Timeballs 2.5s freeze, [C] 2x Haste x2)!"""
    width = 1060
    height = 270
    ground_y = 212

    solids = [
        Box(0, ground_y, width, height - ground_y),
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]
    platforms = [
        Box(96, 170, 76, 10),
        Box(182, 134, 214, 12),
        Box(446, 168, 92, 10),
        Box(576, 134, 232, 12),
        Box(846, 170, 80, 10),
    ]
    throne_consoles = [
        (58.0, float(ground_y - 54)),
        (246.0, float(134 - 54)),
        (694.0, float(134 - 54)),
        (942.0, float(ground_y - 54)),
    ]
    # Brand-new Hidden Mini-Camera tucked slyly near the upper-left conduit!
    hidden_camera = HiddenCamera(x=126.0, y=118.0, facing=1)

    return LevelData(
        level_num=14,
        id="level_14_mourgarth_lair",
        name="Moukgarth's lair",
        subtitle="Уровень 14 • Логово Моргарта • 4 оружия и нижний зал",
        theme="lair",
        music_track="mourgarth_lair_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=180.0,
        backvit_x=-120.0,
        dummy_x=700.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        throne_seat_x=660.0,
        throne_consoles=throne_consoles,
    )


def create_communication_tower_level() -> LevelData:
    """Level 15: Communication tower — Vertical & Horizontal floating TV-cube tower!
    - Player spawns in the middle at the HIGHEST point on a medium-sized TV platform.
    - Left & right paths descend (with flat stretches & small climbs) via small & large CRT TV cubes.
    - Bottom-right houses a dense cluster of TV cubes forming the holographic TV-Monster boss arena!
    - Hidden Mini-Camera tucked beneath a left-side TV cube!"""
    width = 1360
    height = 560
    arena_y = 446

    cubes: List[TvCube] = []
    cid = 0

    def add_cube(x: float, y: float, w: float, h: float, *, arena: bool = False, spawn: bool = False, anchor: bool = False) -> None:
        nonlocal cid
        cubes.append(TvCube(cube_id=cid, x=x, y=y, w=w, h=h, is_arena=arena, is_spawn=spawn, is_anchor=anchor, static_phase=cid * 0.9))
        cid += 1

    # 1. Central HIGHEST spawn platform (medium-sized TV cluster!)
    add_cube(612, 108, 128, 42, spawn=True, anchor=True)

    # 2. Left scenic descending TV branch (with a small climb & flat stretch — hides the Mini-Camera!)
    add_cube(498, 146, 74, 34)
    add_cube(396, 174, 62, 30)
    add_cube(300, 160, 56, 30)  # Slight upward step!
    add_cube(206, 198, 86, 34)  # Flat stretch + larger cube
    add_cube(116, 254, 66, 32)
    add_cube(220, 314, 72, 32)
    add_cube(348, 368, 92, 34)
    add_cube(486, 404, 84, 34)
    add_cube(628, 422, 82, 34)  # Lower center bridge toward right boss arena!

    # 3. Right descending TV branch (faster route down to the bottom-right boss cluster!)
    add_cube(780, 148, 68, 32)
    add_cube(892, 194, 58, 28)
    add_cube(982, 180, 60, 28)  # Slight upward step!
    add_cube(1078, 232, 88, 34)  # Larger mid cube
    add_cube(958, 290, 64, 30)
    add_cube(832, 344, 68, 30)
    add_cube(722, 386, 74, 32)

    # 4. Bottom-right TV-CUBE CLUSTER forming the TV-Monster boss arena (flush edge-to-edge, ZERO gaps to fall through!)
    add_cube(756, arena_y, 80, 42, arena=True)
    add_cube(836, arena_y, 80, 46, arena=True)
    add_cube(916, arena_y, 84, 48, arena=True, anchor=True)  # Main center anchor cube (cannot be deleted!)
    add_cube(1000, arena_y, 80, 44, arena=True)
    add_cube(1080, arena_y, 84, 46, arena=True)
    add_cube(1164, arena_y, 80, 42, arena=True)
    # Upper flanking TV-cubes right inside the arena for vertical outplays & boss teleports!
    add_cube(876, arena_y - 46, 68, 28, arena=True)
    add_cube(1048, arena_y - 44, 68, 28, arena=True)

    solids = [
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]
    # Static mirror of cube tops (director dynamically rebuilds active solids from non-deleted cubes each frame!)
    platforms = [Box(c.x, c.y, c.w, 12.0) for c in cubes]

    # Hidden Mini-Camera tucked slyly underneath the left flat TV-cube (x=206..292, y=198+34=232)!
    hidden_camera = HiddenCamera(x=242.0, y=234.0, facing=1)

    return LevelData(
        level_num=15,
        id="level_15_communication_tower",
        name="Communication tower",
        subtitle="Уровень 15 • Башня связи • ТВ-Монстр (250 HP)",
        theme="tower",
        music_track="communication_tower_theme",
        width=width,
        height=height,
        ground_y=arena_y,
        spawn_x=668.0,
        spawn_y=108.0 - 30.0,
        backvit_x=-120.0,
        dummy_x=960.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        abyss_y=height + 40,
        tv_cubes=cubes,
    )


def create_fuel_mine_level() -> LevelData:
    """Level 16: Fuel mine — Bright alpine surface (crashed Morgart hover-aircraft on left, turquoise-rail minecart on right)
    -> Turquoise Crystal Cavern (250 HP Crystal Scorpion boss + 5 Centipedes; Art reaches Lv.4 Double Jump!)
    -> Underground Miner Village (3 unique miners + typical villagers, 2-branch dialogue choice -> 100 fuel -> refuel aircraft!)."""
    width = 1140
    height = 270
    ground_y = 224

    solids = [
        Box(0, ground_y, 964, height - ground_y),
        Box(0, 0, 14, height),
        Box(954, 0, width - 954, height),
    ]
    structures = [
        StoneStructure("ruin_tower", 268, 78, 86, 146),
        StoneStructure("arch", 516, 128, 114, 96),
        StoneStructure("pillar", 764, 102, 42, 122),
    ]
    torches = [
        TorchProp(302, ground_y - 44, phase=0.2),
        TorchProp(564, ground_y - 44, phase=1.8),
        TorchProp(792, ground_y - 44, phase=3.1),
    ]
    banners = [
        BannerProp(284, 116, (56, 168, 178)),
        BannerProp(534, 148, (158, 42, 54)),
    ]
    aircraft_box = Box(118.0, ground_y - 38.0, 72.0, 38.0)
    # Hidden Mini-Camera tucked slyly beside the upper crystal cavern mine beam (visible in the cavern zone!)
    hidden_camera = HiddenCamera(x=496.0, y=68.0, facing=-1)

    return LevelData(
        level_num=16,
        id="level_16_fuel_mine",
        name="Fuel mine",
        subtitle="Уровень 16 • Топливная шахта • Бирюзовый скорпион и шахтёры",
        theme="mine",
        music_track="fuel_mine_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=540.0,
        backvit_x=-120.0,
        dummy_x=740.0,
        solids=solids,
        platforms=[],
        structures=structures,
        torches=torches,
        banners=banners,
        modern_pipes=[],
        hidden_camera=hidden_camera,
        aircraft_box=aircraft_box,
        mine_cart_x=874.0,
    )


def create_edge_of_map_level() -> LevelData:
    """Level 17: The edge of the map — Begins mid-flight over the ocean -> lands on a giant Junk & Treasure Island
    (1 huge central platform + 4 adjoining islets/scrap ledges, 5 solid cover barricades blocking Trash Monster fireballs!)
    -> 500 HP Trash Monster Boss -> collapses to reveal Chupacabra inside the round head-cabin! (NO Kira!)"""
    width = 1480
    height = 270
    ground_y = 212
    abyss_y = 266

    # Huge central island platform (x=140..1220) + 2 adjoining sea islets on left & right!
    solids = [
        Box(18, 198, 92, 22),          # Left adjoining islet over the sea
        Box(140, ground_y, 1080, 58),  # Huge central scrap & treasure island platform!
        Box(1254, 194, 106, 22),       # Right adjoining islet #1
        Box(1382, 174, 82, 20),        # Far-right rocky reef islet (hides the new mechanical Camera-Dog!)
    ]
    # 2 elevated scrap-metal jump platforms above the island (height 40px so Phil & every hero can easily jump up!)
    platforms = [
        Box(272, 172, 88, 12),
        Box(992, 172, 92, 12),
    ]
    # 5 sturdy Scrap & Treasure Cover Barricades (42x34) across the island that physically block Trash Monster fireballs!
    junk_covers = [
        Box(290, ground_y - 34, 42, 34),
        Box(475, ground_y - 34, 42, 34),
        Box(668, ground_y - 34, 42, 34),
        Box(865, ground_y - 34, 42, 34),
        Box(1045, ground_y - 34, 42, 34),
    ]
    # Mandatory Hidden Mini-Camera (new Camera-Dog sprite!) perched on the far-right adjoining sea islet!
    hidden_camera = HiddenCamera(x=1414.0, y=157.0, facing=-1)

    return LevelData(
        level_num=17,
        id="level_17_edge_of_the_map",
        name="The edge of the map",
        subtitle="Уровень 17 • Край карты • Остров свалки и Мусоромонстр (350 HP)",
        theme="junk",
        music_track="junk_island_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=204.0,
        backvit_x=-120.0,
        dummy_x=820.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        abyss_y=abyss_y,
        junk_covers=junk_covers,
    )


def create_petersburg_level() -> LevelData:
    """Level 18: Petersburg — Historic Saint Petersburg courtyard (двор-колодец), narrow cobbled street,
    vaulted arch, поребрик, St. Isaac's dome & Admiralty spire skyline, gentle Baltic drizzle, courtyard cat,
    and an elite 4x Crimson Morgart Robot++ (200 HP, 100 HP red shield, 40 HP dmg)! Exclusively Kira & Art."""
    width = 1040
    height = 270
    ground_y = 220

    solids = [
        Box(0, ground_y, width, height - ground_y),
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]
    # v0.20.1 (envel-level-designer): Two ornate SPb iron entrance canopies giving Kira & Art a 2nd elevation tactic!
    platforms = [
        Box(318, 174, 78, 8),
        Box(692, 174, 78, 8),
    ]
    # Hidden Mini-Camera tucked slyly near the wrought-iron arch lantern above the Petersburg courtyard!
    hidden_camera = HiddenCamera(x=524.0, y=104.0, facing=-1)

    return LevelData(
        level_num=18,
        id="level_18_petersburg",
        name="Petersburg",
        subtitle="Уровень 18 • Санкт-Петербург • Двор-колодец и Красный робот++",
        theme="petersburg",
        music_track="petersburg_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=156.0,
        backvit_x=-120.0,
        dummy_x=740.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
    )


def create_comeback_morgarth_level() -> LevelData:
    """Level 19: Comeback Morgarth — The exact Scrap & Treasure Island from Level 17, plunged into
    dramatic starlit NIGHT! Exclusively Lena & Art.
    After a brief tense night intro, a Level-4-style Morgart Flying Dropship descends and deploys:
    - Classic Level 13 MourgarthBoss (500 HP, 4 arms, 50 HP/hit, 0.72s windup, 1.70s cd — NO hero weapons!)
    - 4 Morgart Robots, each carrying 1 Fireball!
    Defeating all of them triggers Mourgarth's ominous parting monologue ('final is close')!"""
    width = 1480
    height = 270
    ground_y = 212
    abyss_y = 266

    # Same Scrap & Treasure Island geometry as Level 17!
    solids = [
        Box(18, 198, 92, 22),          # Left adjoining islet over the moonlit sea
        Box(140, ground_y, 1080, 58),  # Huge central scrap & treasure island platform!
        Box(1254, 194, 106, 22),       # Right adjoining islet #1
        Box(1382, 174, 82, 20),        # Far-right rocky reef islet
    ]
    platforms = [
        Box(272, 172, 88, 12),
        Box(992, 172, 92, 12),
    ]
    junk_covers = [
        Box(290, ground_y - 34, 42, 34),
        Box(475, ground_y - 34, 42, 34),
        Box(668, ground_y - 34, 42, 34),
        Box(865, ground_y - 34, 42, 34),
        Box(1045, ground_y - 34, 42, 34),
    ]
    # Hidden Mini-Camera tucked on the moonlit LEFT sea islet!
    hidden_camera = HiddenCamera(x=54.0, y=189.0, facing=1)

    return LevelData(
        level_num=19,
        id="level_19_comeback_morgarth",
        name="Comeback Morgarth",
        subtitle="Уровень 19 • Ночная свалка • Возвращение Моргарта и 4 роботов",
        theme="junk_night",
        music_track="comeback_morgarth_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=220.0,
        backvit_x=-120.0,
        dummy_x=760.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
        abyss_y=abyss_y,
        junk_covers=junk_covers,
    )


def create_mothership_level() -> LevelData:
    """Level 20: Mothership — EXCLUSIVELY Vic (uses Vic's Repair ability!).
    Stage 1 (Scrap Island): Backvit tells Vic to repair Chupacabra's wrecked exoskeleton [E] and take off!
    Stage 2 (High-Altitude Flight): Vic flies in the repaired exoskeleton toward Mourgarth's giant Mothership;
      an overwhelming unavoidable missile barrage shoots down the exoskeleton onto the Mothership!
    Stage 3 (Mothership Cargo Warehouse & Combat Bay): Scene switches to the Mothership warehouse next to the
      smoking wrecked exoskeleton -> Avatar King greets Vic -> walk deeper -> defeat 3x Crimson Morgart Robot++
      (150 HP, 75 shield, 30 dmg) -> yellow butterfly flies out of the robot, transforms into Vell, faints, then
      wakes up & stands -> return to warehouse -> King & freed yellow-butterfly villagers fly away on the Mothership!"""
    width = 1280
    height = 270
    ground_y = 216

    solids = [
        Box(0, ground_y, width, height - ground_y),
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]
    # Elevated warehouse storage catwalks inside the Mothership hold & combat bay (clear of King's spot!)
    platforms = [
        Box(420, 174, 96, 10),
        Box(742, 172, 104, 10),
    ]
    # Hidden Mini-Camera tucked on an upper cargo beam inside the Mothership warehouse!
    hidden_camera = HiddenCamera(x=462.0, y=104.0, facing=-1)

    return LevelData(
        level_num=20,
        id="level_20_mothership",
        name="Mothership",
        subtitle="Уровень 20 • Корабль Моргарта • Экзоскелет, Король и Велл (Только Вик)",
        theme="mothership",
        music_track="mothership_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=176.0,
        backvit_x=114.0,
        dummy_x=920.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
    )


def create_filhdor_level() -> LevelData:
    """Level 21: 4K Filhdor — Starts on Scrap Island beside the parked hover-aircraft -> fly LEFT over ocean
    -> land back at the Fuel Mine surface -> descend to Crystal Cavern & defeat 250 HP Crystal Scorpion again
    -> arrive at the flourished, stately medieval town of 4K Filhdor -> villagers mine 100 crystal fuel
    -> ascend back up -> refuel hover-aircraft & fly away! (Exclusively Kira & Phil!)"""
    base = create_fuel_mine_level()
    # Place Hidden Mini-Camera cleanly perched on a stately guildhouse roof ridge in 4K Filhdor village!
    hidden_camera = HiddenCamera(x=812.0, y=102.0, facing=-1)
    return LevelData(
        level_num=21,
        id="level_21_filhdor",
        name="4K Filhdor",
        subtitle="Уровень 21 • 4K Filhdor • Свалка, шахта и похорошевшая деревня",
        theme="mine",
        music_track="filhdor_theme",
        width=base.width,
        height=base.height,
        ground_y=base.ground_y,
        spawn_x=340.0,
        backvit_x=-120.0,
        dummy_x=740.0,
        solids=base.solids,
        platforms=[],
        structures=base.structures,
        torches=base.torches,
        banners=base.banners,
        modern_pipes=[],
        hidden_camera=hidden_camera,
        aircraft_box=base.aircraft_box,
        mine_cart_x=base.mine_cart_x,
    )


def create_ruins_level() -> LevelData:
    """Level 22: The Ruins — Ancient rocky canyon ruins (All heroes EXCEPT Lena; Lena leaves roster after L22!).
    - Surrounded by towering ancient cliffs on left and right, with a stone arena floor below.
    - A winding path of small stone stepping platforms leads up to the central medium ruins platform where Lena awaits.
    - Lena confronts the hero, gets furious, and transforms into a 2x Salamander (Lair strength!).
    - After defeating her, Mourgarth (500 HP, 4-arm classic attacks + random unavoidable Masha-guitar 5s levitation wave!)
      and 4 Morgart Robots (INFINITE fireballs on 5s cooldown!) arrive by flying transport.
    - Defeating Mourgarth & all robots -> Mourgarth flies away teasing something grandiose!"""
    width = 1460
    height = 270
    ground_y = 212

    solids = [
        Box(0, ground_y, width, height - ground_y),
        # Towering rocky canyon cliffs enclosing both sides of the ancient ruins
        Box(0, 0, 62, ground_y),
        Box(width - 62, 0, 62, ground_y),
    ]
    # Small stepping platforms ascending from left & right crags up to the central medium ruins platform!
    platforms = [
        # Left ascending path of small stone platforms -> central platform
        Box(196, 178, 68, 12),
        Box(304, 154, 68, 12),
        Box(412, 134, 68, 12),
        # Central medium ruins platform (where Lena stands waiting!)
        Box(528, 126, 404, 14),
        # Right descending path of small stone platforms -> right cliffs
        Box(980, 134, 68, 12),
        Box(1088, 154, 68, 12),
        Box(1196, 178, 68, 12),
    ]
    torches = [
        TorchProp(140, ground_y - 24, 0.2),
        TorchProp(548, 126 - 24, 1.1),
        TorchProp(912, 126 - 24, 2.3),
        TorchProp(1312, ground_y - 24, 3.0),
    ]
    # Hidden Mini-Camera perched clearly on the rightmost small stepping platform beside the broken arch!
    hidden_camera = HiddenCamera(x=1224.0, y=166.0, facing=-1)

    return LevelData(
        level_num=22,
        id="level_22_the_ruins",
        name="The Ruins",
        subtitle="Уровень 22 • Древние руины • Тайна Лены, Моргарт и 4 робота",
        theme="ruins",
        music_track="ruins_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=114.0,
        backvit_x=-140.0,
        dummy_x=730.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=torches,
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
    )


def create_salamander_palace_level() -> LevelData:
    """Level 23: Salamander's Palace — Same 2-floor dark-tech castle hall as Mourgarth's Throne Room,
    now occupied SOLELY by Boss Salamander (4x stronger than Level 2, full stealth invisibility & illusion clones!).
    Exclusively Art!"""
    base = create_throne_room_level()
    # Fresh Hidden Mini-Camera location on the opposite upper 2nd-floor catwalk pillar!
    hidden_camera = HiddenCamera(x=242.0, y=126.0, facing=1)
    return LevelData(
        level_num=23,
        id="level_23_salamander_palace",
        name="Salamander's Palace",
        subtitle="Уровень 23 • Замок Моргарта • Босс Саламандра (×5) • Только Арт",
        theme="throne",
        music_track="salamander_palace_theme",
        width=base.width,
        height=base.height,
        ground_y=base.ground_y,
        spawn_x=96.0,
        backvit_x=-140.0,
        dummy_x=780.0,
        solids=base.solids,
        platforms=base.platforms,
        structures=base.structures,
        torches=base.torches,
        banners=base.banners,
        modern_pipes=base.modern_pipes,
        hidden_camera=hidden_camera,
    )


def create_showdown_level() -> LevelData:
    """Level 24: Showdown — Begins inside Salamander's Palace amidst violent seismic tremors -> transitions out
    into the vast dark-tech Castle Courtyard besieged by Mourgarth's hovering Mothership!
    - Playable by ALL heroes including Lena (when playing Lena, no separate Salamander NPC appears!).
    - Large courtyard platform with industrial pipes, cables, 2 tactical catwalk ledges, and hidden mini-camera."""
    width = 1480
    height = 270
    ground_y = 212
    solids = [
        Box(0, ground_y, width, height - ground_y),
        Box(0, 0, 14, height),
        Box(width - 14, 0, 14, height),
    ]
    # 2 tactical courtyard side ledges (44px above ground so every hero can jump up easily without double jump!)
    platforms = [
        Box(240, 168, 136, 12),
        Box(1124, 168, 136, 12),
    ]
    # Hidden Mini-Camera perched on the right courtyard conduit console
    hidden_camera = HiddenCamera(x=1226.0, y=156.0, facing=-1)
    return LevelData(
        level_num=24,
        id="level_24_showdown",
        name="Showdown",
        subtitle="Уровень 24 • Двор замка • Корабль Моргарта, союзники и Гигант (500 HP)",
        theme="showdown",
        music_track="showdown_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=420.0,
        backvit_x=-140.0,
        dummy_x=820.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
    )


def create_final_level() -> LevelData:
    """Level 25: Final — Grand 16-bit Finale in a vast overcast nighttime Petersburg courtyard-well (дом-колодец)!
    - Playable by ALL 5 heroes including Lena.
    - Centerpiece: Colossal Mourgarth Throne built from tangled pipes, cables & salvaged tech at x=720.
    - 4 wrought-iron Petersburg balcony ledges for multi-elevation aerial & melee tactics.
    - Hidden Mini-Camera #25 perched on the right iron cornice!"""
    width = 1440
    height = 270
    ground_y = 212
    solids = [
        Box(0, ground_y, width, height - ground_y),
        Box(0, 0, 16, height),
        Box(width - 16, 0, 16, height),
    ]
    # 4 Petersburg wrought-iron balcony ledges + 2 jumpable ledges right on Mourgarth's giant central Throne (x=720):
    # - Floor 1.5 balconies & Throne seat at y=166 (46px above ground -> 1 jump for EVERY hero incl. Phil & Vic!)
    # - Floor 2 balconies & Throne crown at y=122 (44px above Floor 1.5 -> 1 jump from the Throne seat!)
    platforms = [
        Box(120, 166, 136, 12),
        Box(310, 122, 124, 12),
        Box(672, 166, 96, 10),
        Box(686, 122, 68, 10),
        Box(1006, 122, 124, 12),
        Box(1184, 166, 136, 12),
    ]
    # Hidden Mini-Camera #25 perched visibly on the top handrail of the upper-right Petersburg balcony (Floor 2)!
    hidden_camera = HiddenCamera(x=1096.0, y=104.0, facing=-1)
    return LevelData(
        level_num=25,
        id="level_25_final",
        name="Final",
        subtitle="Уровень 25 • Финал • Ночной Питер, 25 заколдованных и Моргарт (500 HP)",
        theme="final_spb",
        music_track="final_theme",
        width=width,
        height=height,
        ground_y=ground_y,
        spawn_x=220.0,
        backvit_x=-140.0,
        dummy_x=720.0,
        solids=solids,
        platforms=platforms,
        structures=[],
        torches=[],
        banners=[],
        modern_pipes=[],
        hidden_camera=hidden_camera,
    )


def create_level_by_number(level_num: int) -> LevelData:
    if level_num == 2:
        return create_sewers_level()
    if level_num == 3:
        return create_farm_level()
    if level_num == 4:
        return create_castle_level()
    if level_num == 5:
        return create_living_quarter_level()
    if level_num == 6:
        return create_shop_level()
    if level_num == 7:
        return create_bridge_level()
    if level_num == 8:
        return create_forest_glade_level()
    if level_num == 9:
        return create_ravine_level()
    if level_num == 10:
        return create_unknown_location_level()
    if level_num == 11:
        return create_hidden_village_level()
    if level_num == 12:
        return create_level_editor_level()
    if level_num == 13:
        return create_throne_room_level()
    if level_num == 14:
        return create_mourgarth_lair_level()
    if level_num == 15:
        return create_communication_tower_level()
    if level_num == 16:
        return create_fuel_mine_level()
    if level_num == 17:
        return create_edge_of_map_level()
    if level_num == 18:
        return create_petersburg_level()
    if level_num == 19:
        return create_comeback_morgarth_level()
    if level_num == 20:
        return create_mothership_level()
    if level_num == 21:
        return create_filhdor_level()
    if level_num == 22:
        return create_ruins_level()
    if level_num == 23:
        return create_salamander_palace_level()
    if level_num == 24:
        return create_showdown_level()
    if level_num == 25:
        return create_final_level()
    return create_training_ground()
