"""Declarative hero definitions for Heroes of Envel.

Adding a new character (such as Ilya) only requires filling out a HeroConfig entry
and supplying its spritesheet + ability class.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class HeroConfig:
    id: str
    name: str
    title: str
    accent_color: Tuple[int, int, int]
    playable: bool
    max_hp: int = 100
    move_speed: float = 112.0
    jump_velocity: float = -268.0
    melee_damage: int = 5
    melee_cooldown: float = 0.55
    melee_range: int = 24
    ability_name: str = ""
    ability_summary: str = ""
    description: str = ""
    allowed_levels: Tuple[int, ...] = ()  # Empty = all levels (unless story-locked); non-empty = restricted!


HEROES: tuple[HeroConfig, ...] = (
    HeroConfig(
        id="art",
        name="Арт",
        title="Рыцарь Щита",
        accent_color=(220, 62, 58),
        playable=True,
        ability_name="Энергощит (25 HP)",
        ability_summary="Щит на 25 HP. Можно атаковать мечом и бластером даже с включённым щитом!",
        description="Отважный боец в красном. Держит удары щитом и может атаковать, не опуская его; за 1-й уровень получает меч +5.",
    ),
    HeroConfig(
        id="kira",
        name="Кира",
        title="Тень Арбалетов",
        accent_color=(172, 92, 232),
        playable=True,
        move_speed=120.0,
        ability_name="2 мини-арбалета",
        ability_summary="2x5 стрел на уровень (5 урона), быстрый прямой выстрел без наведения.",
        description="Ловкая охотница в фиолетовом. Стреляет из двух мини-арбалетов по прямой с низкой задержкой.",
    ),
    HeroConfig(
        id="phil",
        name="Филл",
        title="Маг Посоха",
        accent_color=(78, 154, 242),
        playable=True,
        ability_name="Фаерболл (посох)",
        ability_summary="5 урона, кд 10 сек, всего 2 фаерболла на уровень.",
        description="Колдун в синем. Управляет стихиями посохом; после 0-го уровня открывает замедляющий Фризболл.",
    ),
    HeroConfig(
        id="vic",
        name="Вик",
        title="Зоркий Инженер",
        accent_color=(98, 214, 114),
        playable=True,
        ability_name="Слабое место (+5)",
        ability_summary="Видит уязвимую точку врага и наносит в неё +5 урона.",
        description="Изобретатель в зелёном. Его визор подсвечивает слабые точки противников, недоступные остальным.",
    ),
    HeroConfig(
        id="masha",
        name="Маша",
        title="Музыкант-Гитаристка",
        accent_color=(82, 224, 178),
        playable=True,
        max_hp=100,
        move_speed=114.0,
        melee_damage=5,
        ability_name="Полёт (на 2 ур.)",
        ability_summary="На 1 ур. — базовая атака (5 HP). На 2 ур. — полёт на двойное нажатие Пробела!",
        description="Смелая девушка с электрогитарой и зелёным моноклем. Доступна на 4 (Castle) и 14 (Moukgarth's lair) уровнях.",
        allowed_levels=(4, 14),
    ),
    HeroConfig(
        id="lena",
        name="Лена",
        title="Музыкант Времени",
        accent_color=(82, 224, 178),
        playable=True,
        max_hp=140,
        move_speed=114.0,
        melee_damage=15,
        ability_name="Гитара-Таймболл (2 шт.)",
        ability_summary="Полёт (2×Space) и 2 таймболла из гитары (остановка врага на 2,5 сек)!",
        description="Стартует сразу на 3 уровне (заменяет Машу с 15 уровня). Владеет полётом и таймболлами из гитары.",
        allowed_levels=(),
    ),
)

HERO_MAP = {hero.id: hero for hero in HEROES}
PLAYABLE_HEROES = tuple(hero for hero in HEROES if hero.playable)
