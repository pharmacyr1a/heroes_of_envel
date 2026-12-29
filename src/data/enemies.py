"""Declarative enemy definitions for Level 1 (Training Ground) and Level 2 (Sewers)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EnemyConfig:
    id: str
    name: str
    max_hp: int
    shield_hp: int
    move_speed: float
    melee_damage: int
    attack_cooldown: float
    attack_windup: float
    attack_range: int
    can_move: bool
    can_attack: bool
    can_guard: bool


TRAINING_DUMMY_STATIC = EnemyConfig(
    id="dummy_static",
    name="Тренировочный монстр",
    max_hp=1,
    shield_hp=0,
    move_speed=0.0,
    melee_damage=0,
    attack_cooldown=99.0,
    attack_windup=99.0,
    attack_range=0,
    can_move=False,
    can_attack=False,
    can_guard=False,
)

TRAINING_DUMMY_ENHANCED = EnemyConfig(
    id="dummy_enhanced",
    name="Усиленный манекен",
    max_hp=10,
    shield_hp=10,
    move_speed=46.0,
    melee_damage=1,
    attack_cooldown=1.65,
    attack_windup=0.58,
    attack_range=20,
    can_move=True,
    can_attack=True,
    can_guard=True,
)

ROBO_RAT_CFG = EnemyConfig(
    id="robo_rat",
    name="Робо-крыса",
    max_hp=10,
    shield_hp=0,
    move_speed=94.0,  # Fast!
    melee_damage=5,
    attack_cooldown=0.95,  # Medium delay
    attack_windup=0.30,
    attack_range=18,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

SHADOW_LIZARD_CFG = EnemyConfig(
    id="shadow_lizard",
    name="Большая ящерица",
    max_hp=25,
    shield_hp=0,
    move_speed=64.0,
    melee_damage=10,
    attack_cooldown=1.05,  # Medium delay
    attack_windup=0.40,
    attack_range=30,  # Slightly longer melee reach than rats & dummies
    can_move=True,
    can_attack=True,
    can_guard=False,
)

MORGART_ROBOT_CFG = EnemyConfig(
    id="morgart_robot",
    name="Робот Моргарта",
    max_hp=50,
    shield_hp=25,
    move_speed=68.0,        # Medium movement speed
    melee_damage=10,        # 10 HP per hit
    attack_cooldown=0.78,   # Faster-than-average delay between strikes
    attack_windup=0.32,
    attack_range=21,        # Below-average attack reach
    can_move=True,
    can_attack=True,
    can_guard=True,
)

FLYING_ROBOT_CFG = EnemyConfig(
    id="flying_robot",
    name="Летающий робот",
    max_hp=50,              # Same 50 HP as ordinary Morgart Robots!
    shield_hp=0,            # Shieldless!
    move_speed=108.0,
    melee_damage=10,        # 10 HP aerial strike from above (bypasses Art's Lv.1 & Lv.2 side shields!)
    attack_cooldown=2.0,
    attack_windup=0.45,
    attack_range=24,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

HECATONCHEIR_CFG = EnemyConfig(
    id="hecatoncheir",
    name="Гекатонхейр",
    max_hp=150,
    shield_hp=0,
    move_speed=84.0,
    melee_damage=0,         # Does not attack during jetpack chase — only obstacles kill!
    attack_cooldown=99.0,
    attack_windup=99.0,
    attack_range=0,
    can_move=True,
    can_attack=False,
    can_guard=False,
)

KARKINOS_CFG = EnemyConfig(
    id="karkinos",
    name="Karkinos",
    max_hp=250,             # 250 HP giant living-gate stone crab boss!
    shield_hp=0,
    move_speed=0.0,
    melee_damage=50,        # Huge 50 HP dodgeable claw strikes!
    attack_cooldown=1.35,
    attack_windup=0.72,
    attack_range=170,
    can_move=False,
    can_attack=True,
    can_guard=False,
)

ZOMBIE_VEGGIE_CFG = EnemyConfig(
    id="zombie_veggie",
    name="Зомби-овощ",
    max_hp=25,              # 25 HP very fast jumping/biting purple zombie pumpkin!
    shield_hp=0,
    move_speed=138.0,       # Very fast!
    melee_damage=5,         # Rapid 5 HP bites & strikes!
    attack_cooldown=0.38,   # Short delay between strikes!
    attack_windup=0.22,
    attack_range=20,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

PIGGY_BANK_CFG = EnemyConfig(
    id="piggy_bank",
    name="Копилка-монстр",
    max_hp=250,             # 250 HP black-and-gold tentacle piggy bank boss!
    shield_hp=0,
    move_speed=68.0,        # Nimble stalking boss!
    melee_damage=25,        # 25 HP side tentacle whips (50 HP sit-slam if player hides underneath!)
    attack_cooldown=0.82,
    attack_windup=0.42,
    attack_range=96,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

VELL_ARCHER_CFG = EnemyConfig(
    id="vell_archer",
    name="Велл",
    max_hp=100,             # 100 HP agile Tier-2 treetop archer!
    shield_hp=0,
    move_speed=142.0,       # Very nimble!
    melee_damage=10,        # 10 HP energy bow arrows (unblockable by Art's shield from above!)
    attack_cooldown=1.35,
    attack_windup=0.44,
    attack_range=320,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

CARNIVOROUS_TREE_CFG = EnemyConfig(
    id="carnivorous_tree",
    name="Дерево-ловушка",
    max_hp=100,             # 100 HP grabbing trap plant on both floors!
    shield_hp=0,
    move_speed=0.0,
    melee_damage=25,        # 25 HP/sec while holding the player!
    attack_cooldown=1.0,
    attack_windup=0.25,
    attack_range=52,
    can_move=False,
    can_attack=True,
    can_guard=False,
)

CYBER_BEE_CFG = EnemyConfig(
    id="cyber_bee",
    name="Кибер-пчела",
    max_hp=1,               # 1 HP each, attacking in nimble spread-out swarms!
    shield_hp=0,
    move_speed=116.0,
    melee_damage=2,         # 2 HP close melee sting, snappy cadence!
    attack_cooldown=0.82,
    attack_windup=0.20,
    attack_range=32,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

GLITCH_STALKER_CFG = EnemyConfig(
    id="glitch_stalker",
    name="Окаменяющий монстр",
    max_hp=250,             # 250 HP hovering red-tentacle puppet boss!
    shield_hp=0,
    move_speed=72.0,
    melee_damage=25,        # 25 HP tentacle lash strikes, medium delay!
    attack_cooldown=1.15,   # Medium delay between strikes
    attack_windup=0.45,
    attack_range=96,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

MOURGARTH_CFG = EnemyConfig(
    id="mourgarth",
    name="Mourgarth",
    max_hp=500,             # 500 HP colossal 4-armed main villain boss!
    shield_hp=0,
    move_speed=78.0,
    melee_damage=50,        # Devastating 50 HP single 4-arm sweep!
    attack_cooldown=1.70,   # Fair tactical recovery window between attacks!
    attack_windup=0.72,     # Clear readable windup telegraph!
    attack_range=104,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

MOURGARTH_ARMED_CFG = EnemyConfig(
    id="mourgarth_armed",
    name="Mourgarth (4 оружия)",
    max_hp=500,             # Revives with 500 HP wielding all 4 hero weapons!
    shield_hp=50,           # Art's 50 HP shield (can keep attacking while shield is active!)
    move_speed=84.0,
    melee_damage=20,
    attack_cooldown=0.95,
    attack_windup=0.42,
    attack_range=120,
    can_move=True,
    can_attack=True,
    can_guard=True,
)

MORGART_ROBOT_PLUS_CFG = EnemyConfig(
    id="morgart_robot_plus",
    name="Робот Моргарта+",
    max_hp=100,             # 2x ordinary MorgartRobot HP (2 x 50)!
    shield_hp=50,           # 2x shield HP (2 x 25), attacks even while shield is open!
    move_speed=136.0,       # 2x speed (2 x 68)!
    melee_damage=20,        # 2x melee damage (2 x 10)!
    attack_cooldown=0.45,   # Faster strike cadence!
    attack_windup=0.22,
    attack_range=26,
    can_move=True,
    can_attack=True,
    can_guard=True,
)

TV_MONSTER_CFG = EnemyConfig(
    id="tv_monster",
    name="ТВ-Монстр",
    max_hp=250,             # 250 HP holographic CRT boss!
    shield_hp=0,
    move_speed=0.0,         # Teleports across TV cubes instead of walking!
    melee_damage=35,        # v0.15.3: 35 HP punch (single or double hand — always 35 HP!)
    attack_cooldown=2.5,    # v0.15.2: raised from 1.35s (>1.25s) to 2.5s between melee strikes!
    attack_windup=0.45,
    attack_range=44,
    can_move=False,
    can_attack=True,
    can_guard=False,
)

SCORPION_CFG = EnemyConfig(
    id="crystal_scorpion",
    name="Бирюзовый скорпион",
    max_hp=250,             # 250 HP turquoise crystal scorpion boss (Level 16: Fuel mine)
    shield_hp=0,
    move_speed=86.0,        # Aggressive pursuit across the suspended platform!
    melee_damage=25,        # 25 HP claw/paw & tail beam strikes
    attack_cooldown=1.05,   # Snappy boss tempo!
    attack_windup=0.38,
    attack_range=86,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

CENTIPEDE_CFG = EnemyConfig(
    id="centipede",
    name="Сороконожка",
    max_hp=35,              # 35 HP minion
    shield_hp=0,
    move_speed=68.0,        # Nimble swarm pressure!
    melee_damage=3,         # 3 HP strikes
    attack_cooldown=0.80,
    attack_windup=0.20,
    attack_range=16,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

TRASH_MONSTER_CFG = EnemyConfig(
    id="trash_monster",
    name="Мусоромонстр",
    max_hp=250,             # v0.18.1: 250 HP giant scrap boss (Level 17: The edge of the map)
    shield_hp=0,
    move_speed=36.0,        # Slow heavy walking speed!
    melee_damage=25,        # v0.18.1: 25 HP on ALL attacks (claw hit, wheel-charge & machine-gun fireballs!)
    attack_cooldown=2.0,    # Slow heavy melee cadence
    attack_windup=0.68,
    attack_range=78,
    can_move=True,
    can_attack=True,
    can_guard=False,
)

MORGART_ROBOT_CRIMSON_CFG = EnemyConfig(
    id="morgart_robot_crimson",
    name="Красный робот Моргарта++",
    max_hp=150,             # v0.20.0: 3x standard Morgart Robot (50*3 = 150 HP)!
    shield_hp=75,           # 3x standard 25 HP shield (blazing crimson shield!)
    move_speed=170.0,       # Swift elite hunter!
    melee_damage=30,        # 3x standard 10 HP damage!
    attack_cooldown=0.48,
    attack_windup=0.24,
    attack_range=32,
    can_move=True,
    can_attack=True,
    can_guard=True,
)
