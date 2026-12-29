"""Hero Wardrobe & Skins Registry for Heroes of Envel.

Unlock & pricing rules (internal tier numbers are NEVER shown in the UI):
  - 100 coins: unlocked from the start
  - 200 coins: unlocked from the start
  - 300 coins: unlocked after first meeting Mourgarth (Level 13+)
  - 400 coins: unlocked after finding all 25 mini-cameras
  - 500 coins: unlocked after clearing all 25 levels in a row without dying
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from src.data.heroes import HEROES, HeroConfig

RGB = Tuple[int, int, int]


@dataclass(frozen=True)
class HeroSkin:
    skin_id: str
    hero_id: str
    name: str
    price: int
    unlock_rule: str  # "always" | "mourgarth_met" | "all_cameras" | "ironman_all_levels"
    effect_desc: str
    accent_color: RGB
    sprite_folder_key: str = ""  # Empty = base hero sprites; non-empty = skins/<key>_<state>.png


# Encyclopedia-style bios displayed inside the Fitting Room (WardrobeScene)
HERO_WARDROBE_BIOS: Dict[str, str] = {
    "art": (
        "Лидер четвёрки и храбрый Рыцарь Щита. Всегда прикрывает друзей энергощитом "
        "и первым вступает в бой с роботами Моргарта. После первого испытания получает меч Баквита."
    ),
    "kira": (
        "Быстрая и скрытная охотница с парными мини-арбалетами. Обожает своего питомца Крипа, "
        "который со временем вырастает в могучего крылатого союзника."
    ),
    "phil": (
        "Изобретательный маг стихий с боевым посохом. Укрощает огонь, лёд, энергию и само время, "
        "а на максимальном уровне ускоряет себя вдвое."
    ),
    "vic": (
        "Спокойный и внимательный инженер команды. Его визор мгновенно находит слабые точки "
        "даже у самых грозных боссов, а золотые руки чинят трубы, мосты и экзоскелеты."
    ),
    "masha": (
        "Смелая гитаристка с зелёным моноклем, появившаяся в замке. Умеет парить над полем боя "
        "и всегда готова поддержать героев музыкой и отвагой."
    ),
    "lena": (
        "Таинственная воительница с гитарой времени. Свободно летает, останавливает врагов "
        "таймболлами и хранит тёмную тайну Саламандры."
    ),
}


HERO_SKINS: Dict[str, tuple[HeroSkin, ...]] = {
    "art": (
        HeroSkin(
            skin_id="default",
            hero_id="art",
            name="Классический Арт",
            price=0,
            unlock_rule="always",
            effect_desc="Оригинальный образ Рыцаря Щита из Энвелла.",
            accent_color=(220, 62, 58),
            sprite_folder_key="",
        ),
        HeroSkin(
            skin_id="art_blue",
            hero_id="art",
            name="Синий Арт",
            price=100,
            unlock_rule="always",
            effect_desc="Весь красный цвет заменён на синий как у Филла; искры от ударов синие.",
            accent_color=(78, 154, 242),
            sprite_folder_key="art_blue",
        ),
        HeroSkin(
            skin_id="art_school",
            hero_id="art",
            name="Школьный Арт",
            price=200,
            unlock_rule="always",
            effect_desc="Школьная жилетка и рюкзак; при беге слегка колышутся элементы одежды.",
            accent_color=(186, 54, 68),
            sprite_folder_key="art_school",
        ),
        HeroSkin(
            skin_id="art_corrupted",
            hero_id="art",
            name="Искажённый Арт",
            price=300,
            unlock_rule="mourgarth_met",
            effect_desc="Образ под властью Моргарта; при взмахе за мечом тянется глитч-след.",
            accent_color=(72, 236, 244),
            sprite_folder_key="art_corrupted",
        ),
        HeroSkin(
            skin_id="art_alpine",
            hero_id="art",
            name="Альпийский Арт",
            price=400,
            unlock_rule="all_cameras",
            effect_desc="Зимняя куртка, шарф и очки; после победы над врагом — мягкая вспышка и искры.",
            accent_color=(138, 214, 255),
            sprite_folder_key="art_alpine",
        ),
        HeroSkin(
            skin_id="art_legendary",
            hero_id="art",
            name="Легендарный Арт",
            price=500,
            unlock_rule="ironman_all_levels",
            effect_desc="Золотой паладинский доспех кибер-рыцаря; при комбо 3×+ — золотистая вспышка.",
            accent_color=(255, 216, 78),
            sprite_folder_key="art_legendary",
        ),
    ),
    "kira": (
        HeroSkin(
            skin_id="default",
            hero_id="kira",
            name="Классическая Кира",
            price=0,
            unlock_rule="always",
            effect_desc="Оригинальный образ Тени Арбалетов из Энвелла.",
            accent_color=(172, 92, 232),
            sprite_folder_key="",
        ),
        HeroSkin(
            skin_id="kira_yellow",
            hero_id="kira",
            name="Жёлтая Кира",
            price=100,
            unlock_rule="always",
            effect_desc="Весь фиолетовый цвет заменён на жёлтый; лёгкие жёлтые частицы при выстреле.",
            accent_color=(248, 212, 62),
            sprite_folder_key="kira_yellow",
        ),
        HeroSkin(
            skin_id="kira_school",
            hero_id="kira",
            name="Школьная Кира",
            price=200,
            unlock_rule="always",
            effect_desc="Школьная майка со звездой, рваные джинсы и хвостик; волосы трясутся при беге.",
            accent_color=(158, 74, 214),
            sprite_folder_key="kira_school",
        ),
        HeroSkin(
            skin_id="kira_corrupted",
            hero_id="kira",
            name="Искажённая Кира",
            price=300,
            unlock_rule="mourgarth_met",
            effect_desc="Образ под властью Моргарта; при беге остаётся шлейф-двойник из пикселей.",
            accent_color=(72, 242, 250),
            sprite_folder_key="kira_corrupted",
        ),
        HeroSkin(
            skin_id="kira_alpine",
            hero_id="kira",
            name="Альпийская Кира",
            price=400,
            unlock_rule="all_cameras",
            effect_desc="Зимняя парка и охотничьи арбалеты; особый звук выстрелов и лёгкий дымок.",
            accent_color=(148, 218, 255),
            sprite_folder_key="kira_alpine",
        ),
        HeroSkin(
            skin_id="kira_legendary",
            hero_id="kira",
            name="Легендарная Кира",
            price=500,
            unlock_rule="ironman_all_levels",
            effect_desc="Теневой лесной ассасин и панк-рокер; после выстрела в воздухе парят светлые перья.",
            accent_color=(98, 242, 168),
            sprite_folder_key="kira_legendary",
        ),
    ),
    "phil": (
        HeroSkin(
            skin_id="default",
            hero_id="phil",
            name="Классический Филл",
            price=0,
            unlock_rule="always",
            effect_desc="Оригинальный образ Мага Посоха из Энвелла.",
            accent_color=(78, 154, 242),
            sprite_folder_key="",
        ),
        HeroSkin(
            skin_id="phil_red",
            hero_id="phil",
            name="Красный Филл",
            price=100,
            unlock_rule="always",
            effect_desc="Весь синий цвет заменён на красный как у Арта; красно-кристаллические искры.",
            accent_color=(226, 66, 62),
            sprite_folder_key="phil_red",
        ),
        HeroSkin(
            skin_id="phil_school",
            hero_id="phil",
            name="Школьный Филл",
            price=200,
            unlock_rule="always",
            effect_desc="Бордовый свитер, светлые джинсы и рюкзак; при касте вспыхивают аркадные иконки.",
            accent_color=(162, 62, 114),
            sprite_folder_key="phil_school",
        ),
        HeroSkin(
            skin_id="phil_corrupted",
            hero_id="phil",
            name="Искажённый Филл",
            price=300,
            unlock_rule="mourgarth_met",
            effect_desc="Образ под властью Моргарта; заклинания с цифровым шумом, зелёными и фиолетовыми искрами.",
            accent_color=(158, 92, 246),
            sprite_folder_key="phil_corrupted",
        ),
        HeroSkin(
            skin_id="phil_alpine",
            hero_id="phil",
            name="Альпийский Филл",
            price=400,
            unlock_rule="all_cameras",
            effect_desc="Зимняя шуба мага и нордическая шапка; при касте идёт лёгкий снежный ветерок.",
            accent_color=(142, 218, 255),
            sprite_folder_key="phil_alpine",
        ),
        HeroSkin(
            skin_id="phil_legendary",
            hero_id="phil",
            name="Легендарный Филл",
            price=500,
            unlock_rule="ironman_all_levels",
            effect_desc="Архимаг-алхимик в звёздном плаще; при ходьбе за ним тянется звёздная пыль.",
            accent_color=(255, 222, 92),
            sprite_folder_key="phil_legendary",
        ),
    ),
    "vic": (
        HeroSkin(
            skin_id="default",
            hero_id="vic",
            name="Классический Вик",
            price=0,
            unlock_rule="always",
            effect_desc="Оригинальный образ Зоркого Инженера из Энвелла.",
            accent_color=(98, 214, 114),
            sprite_folder_key="",
        ),
        HeroSkin(
            skin_id="vic_burgundy",
            hero_id="vic",
            name="Бордовый Вик",
            price=100,
            unlock_rule="always",
            effect_desc="Весь зелёный цвет заменён на тёмно-красный; выстрелы дают яркую красную вспышку.",
            accent_color=(196, 46, 58),
            sprite_folder_key="vic_burgundy",
        ),
        HeroSkin(
            skin_id="vic_school",
            hero_id="vic",
            name="Школьный Вик",
            price=200,
            unlock_rule="always",
            effect_desc="Зелёные очки, жилетка и перчатка; при выстреле летят бумажки, искры и горит заряд.",
            accent_color=(142, 186, 86),
            sprite_folder_key="vic_school",
        ),
        HeroSkin(
            skin_id="vic_corrupted",
            hero_id="vic",
            name="Искажённый Вик",
            price=300,
            unlock_rule="mourgarth_met",
            effect_desc="Образ под властью Моргарта; красные лазерные трассеры и лёгкий дымок из ранца.",
            accent_color=(244, 68, 84),
            sprite_folder_key="vic_corrupted",
        ),
        HeroSkin(
            skin_id="vic_alpine",
            hero_id="vic",
            name="Альпийский Вик",
            price=400,
            unlock_rule="all_cameras",
            effect_desc="Горная куртка, меховая шапка и снежные очки; при атаке сыпятся мелкие шестерёнки.",
            accent_color=(148, 224, 248),
            sprite_folder_key="vic_alpine",
        ),
        HeroSkin(
            skin_id="vic_legendary",
            hero_id="vic",
            name="Легендарный Вик",
            price=500,
            unlock_rule="ironman_all_levels",
            effect_desc="Стимпанк-инженер и тактический спецназ; при каждом выстреле выходит облачко пара.",
            accent_color=(236, 178, 76),
            sprite_folder_key="vic_legendary",
        ),
    ),
    "masha": (
        HeroSkin(
            skin_id="default",
            hero_id="masha",
            name="Классическая Маша",
            price=0,
            unlock_rule="always",
            effect_desc="Оригинальный образ смелой гитаристки с зелёным моноклем.",
            accent_color=(62, 232, 182),
            sprite_folder_key="",
        ),
        HeroSkin(
            skin_id="masha_swamp",
            hero_id="masha",
            name="Болотная Маша",
            price=100,
            unlock_rule="always",
            effect_desc="Весь бирюзовый цвет заменён на болотный; при атаке — мелкая болотная вспышка.",
            accent_color=(122, 156, 68),
            sprite_folder_key="masha_swamp",
        ),
        HeroSkin(
            skin_id="masha_alpine",
            hero_id="masha",
            name="Альпийская Маша",
            price=400,
            unlock_rule="all_cameras",
            effect_desc="Зимняя куртка с мехом, шарф и нордическая шапка; при ударе вылетают маленькие ноты.",
            accent_color=(148, 224, 248),
            sprite_folder_key="masha_alpine",
        ),
    ),
    "lena": (
        HeroSkin(
            skin_id="default",
            hero_id="lena",
            name="Классическая Лена",
            price=0,
            unlock_rule="always",
            effect_desc="Оригинальный образ таинственной воительницы с гитарой времени.",
            accent_color=(66, 218, 178),
            sprite_folder_key="",
        ),
        HeroSkin(
            skin_id="lena_swamp",
            hero_id="lena",
            name="Болотная Лена",
            price=100,
            unlock_rule="always",
            effect_desc="Бирюзовый цвет заменён на болотный; при ударе появляется мелкая болотная вспышка.",
            accent_color=(122, 156, 68),
            sprite_folder_key="lena_swamp",
        ),
        HeroSkin(
            skin_id="lena_alpine",
            hero_id="lena",
            name="Альпийская Лена",
            price=400,
            unlock_rule="all_cameras",
            effect_desc="Зимняя парка, меховые сапоги и тёплая шапка; при ударе сыпятся музыкальные ноты.",
            accent_color=(148, 224, 248),
            sprite_folder_key="lena_alpine",
        ),
        HeroSkin(
            skin_id="lena_salamander",
            hero_id="lena",
            name="Саламандра",
            price=500,
            unlock_rule="ironman_all_levels",
            effect_desc="Истинный облик Саламандры; при ударе — хвосты, лапки ящериц, зелёные молнии и размытость.",
            accent_color=(62, 246, 108),
            sprite_folder_key="lena_salamander",
        ),
    ),
}


def get_skins_for_hero(hero_id: str) -> tuple[HeroSkin, ...]:
    if hero_id in HERO_SKINS:
        return HERO_SKINS[hero_id]
    # Default fallback skin for heroes whose extra skins will be added next
    h_acc = next((h.accent_color for h in HEROES if h.id == hero_id), (220, 224, 236))
    h_name = next((h.name for h in HEROES if h.id == hero_id), hero_id)
    return (
        HeroSkin(
            skin_id="default",
            hero_id=hero_id,
            name=f"Классический ({h_name})",
            price=0,
            unlock_rule="always",
            effect_desc="Стандартный облик героя. Новые скины появятся скоро!",
            accent_color=h_acc,
            sprite_folder_key="",
        ),
    )


def get_skin(hero_id: str, skin_id: str) -> HeroSkin:
    skins = get_skins_for_hero(hero_id)
    for sk in skins:
        if sk.skin_id == skin_id:
            return sk
    return skins[0]


def is_skin_unlocked(skin: HeroSkin, progression) -> tuple[bool, str]:
    """Checks milestone unlock condition for a skin. Returns (unlocked, lock_reason)."""
    if skin.skin_id == "default" or skin.unlock_rule == "always":
        return True, ""
    if progression.is_skin_owned(skin.skin_id):
        return True, ""
    if skin.unlock_rule == "mourgarth_met":
        met = (
            "mourgarth" in progression.encountered_enemies
            or "mourgarth_armed" in progression.encountered_enemies
            or "final_mourgarth" in progression.encountered_enemies
            or progression.unlocked_level >= 13
            or 13 in progression.completed_levels
        )
        return (True, "") if met else (False, "После первой встречи с Моргартом")
    if skin.unlock_rule == "all_cameras":
        done = ("all_cameras" in progression.unlocked_achievements) or len(progression.found_cameras) >= 25
        return (True, "") if done else (False, f"Найди все 25 мини-камер ({len(progression.found_cameras)}/25)")
    if skin.unlock_rule == "ironman_all_levels":
        done = ("ironman_all_levels" in progression.unlocked_achievements) or progression.flawless_streak >= 25
        return (True, "") if done else (False, f"Пройди все уровни подряд без смертей ({progression.flawless_streak}/25)")
    return True, ""


def wardrobe_visible_heroes(progression) -> List[HeroConfig]:
    """Returns heroes visible in the Fitting Room strictly following story progression:
    - Base 4 (Art, Kira, Phil, Vic) always visible.
    - Masha appears ONLY once Level 4 is reached/completed.
    - Lena appears ONLY once Level 15 is reached/completed.
    """
    show_masha = progression.unlocked_level >= 4 or (4 in progression.completed_levels)
    show_lena = progression.unlocked_level >= 15 or (15 in progression.completed_levels)
    out: List[HeroConfig] = []
    for h in HEROES:
        if not h.playable:
            continue
        if h.id == "masha" and not show_masha:
            continue
        if h.id == "lena" and not show_lena:
            continue
        out.append(h)
    return out
