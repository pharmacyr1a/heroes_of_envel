"""Ultra-concise, punchy Russian dialogues for Heroes of Envel (Levels 1-20).

Philosophy: Show, don't tell. Zero tutorial walls, zero boss-mechanic spoilers,
1-2 crisp character lines only at key story moments!
"""

from __future__ import annotations

from typing import List

INTRO_DIALOGUE: List[str] = [
    "Баквит: О, новые герои! Разомнись на манекене впереди.",
]

WAVE2_BARK = ""
WAVE3_BARK = ""

VICTORY_DIALOGUES: dict[str, List[str]] = {
    "art": [
        "Баквит: Держи меч! И прыгай в трубу справа — в канализации прорыв.",
    ],
    "phil": [
        "Баквит: Держи фризболл! И прыгай в трубу справа — в канализации прорыв.",
    ],
    "kira": [
        "Баквит: Метко! Прыгай в трубу справа — в канализации прорыв.",
    ],
    "vic": [
        "Баквит: Точно! Прыгай в трубу справа — в канализации прорыв.",
    ],
}

SEWERS_INTRO_BARK = ""
SEWERS_RATS_BARK = ""
SEWERS_LIZARD_BARK = ""

LIZARD_DEFEAT_DIALOGUE: List[str] = [
    "Ящерица: Ох, зря вы зашли в эту игру...",
]

SEWERS_BACKVIT_END_DIALOGUE: List[str] = [
    "Баквит: Фух, прорвались! Помоги теперь на ферме с урожаем.",
]

FARM_INTRO_DIALOGUE: List[str] = [
    "Фермер: Герой! Помоги снести фрукты в ящик у избы.",
]

FARM_AMBUSH1_BARK = ""
FARM_AMBUSH2_BARK = ""

FARM_VICTORY_DIALOGUE: List[str] = [
    "Фермер: Спасибо! Осторожней — роботы Моргарта ищут тебя.",
]

FARM_BACKVIT_BOSS_DIALOGUE: List[str] = [
    "Баквит: Пора в замок — там тебя ждёт настоящий босс.",
]

CASTLE_FLYERS_BARK = ""

CASTLE_BOSS_DIALOGUE: List[str] = [
    "Баквит: Это Гекатонхейр! В лоб не взять — беги влево к пропасти!",
]

CASTLE_JETPACK_BARK = ""

CASTLE_BACKVIT_WIN_DIALOGUE: List[str] = [
    "Баквит: Сильно! Дальше путь за большими воротами.",
]

QUARTER_INTRO_BARK = ""
QUARTER_CREEP_KIRA_BARK = ""
QUARTER_CREEP_OTHER_BARK = ""
QUARTER_KARKINOS_BARK = ""

QUARTER_BACKVIT_SHOP_DIALOGUE: List[str] = [
    "Баквит: Ворота открыты! Заглядывай теперь в мой магазин.",
]

SHOP_SHOCK_DIALOGUE: List[str] = [
    "Баквит: Зомби-овощи в моём магазине! Выбивай их!",
]

SHOP_CLEARED_DIALOGUE: List[str] = [
    "Баквит: Спасибо! Закупайся — и дальше по мосту в лес.",
]

BRIDGE_GATE_BARK = ""
BRIDGE_PIGGY_BARK = ""
BRIDGE_WIN_BARK = ""

FOREST_INTRO_BARK = ""
VELL_ELLIPSIS_DIALOGUE: List[str] = [
    "Велл: ...",
]
FOREST_TREE_BARK = ""
FOREST_RESCUE_BARK = ""
VELL_MORSE_DIALOGUE: List[str] = [
    "Велл: ... .--. .- ... .. -... ---  («Спасибо. Прости...»)",
]

RAVINE_INTRO_BARK = ""
RAVINE_PILLARS_BARK = ""

VOID_FOREST_BARK = ""
CHUPA_STEAL_ART_DIALOGUE: List[str] = [
    "Чупакабр: Какой блестящий меч! Хе-хе, догоняй!",
]
CHUPA_TAUNT_OTHER_DIALOGUE: List[str] = [
    "Чупакабр: Игроки здесь?! Не догоните!",
]
CHUPA_APOLOGY_ART_DIALOGUE: List[str] = [
    "Чупакабр: Прости-прости! Забирай меч, я побежал!",
]
CHUPA_APOLOGY_OTHER_DIALOGUE: List[str] = [
    "Чупакабр: Прости за погоню — я побежал!",
]

# Level 11: The hidden village
VILLAGE_BACKVIT_INTRO: List[str] = [
    "Баквит: Моргарт высосал жизнь из леса. Вперёд, Вик!",
]
VILLAGE_PORTAL_BARK = ""
VILLAGE_EXPLORE_BARK = ""
VILLAGE_KING_GREET: List[str] = [
    "Король: Спасибо за спасение моей дочери, принцессы Велл.",
    "Король: Прошу к столу в мой замок.",
]
VILLAGE_KING_FEAST_PEARL: List[str] = [
    "Король: Возьми Жемчужину леса — она укажет путь.",
    "Вик: Спасибо, Ваше Величество!",
]
VILLAGE_PEARL_BARK = ""
VILLAGE_BRIDGE_BARK = ""
VILLAGE_VELL_MORSE_WARNING: List[str] = [
    "Велл: -- --- .-. --. .- .-. -  («Моргарт у нас! Берегись!»)",
]

# Level 12: Level editor
EDITOR_FOREST_BARK = ""
EDITOR_BOSS_BARK = ""
EDITOR_BACKVIT_DIALOGUE: List[str] = [
    "Баквит: Отличный бой! Покажу тебе кое-что особое.",
]
EDITOR_ROOM_BARK = "Редактор уровней."
EDITOR_WARP_CASTLE_DIALOGUE: List[str] = [
    "Баквит: Это Редактор уровней — отсюда перенесу тебя прямо к Моргарту.",
]

# Level 13: Throne room
THRONE_MOURGARTH_INTRO: List[str] = [
    "Моргарт: Ха-ха! Добро пожаловать в мой Тронный зал.",
]
THRONE_PHASE2_BARK = ""
THRONE_PHASE3_BARK = ""
THRONE_WIN_BARK = ""
THRONE_MOURGARTH_REVIVE_DIALOGUE: List[str] = [
    "Моргарт: Рано радуетесь! Я скоро вернусь — уже с вашим оружием!",
]

# Level 14: Moukgarth's lair
LAIR_INTRO_BARK = ""
LAIR_MASHA_AMBER_DIALOGUE: List[str] = [
    "Моргарт: Прощай, Маша...",
]
LAIR_SALAMANDER_ESCAPE_DIALOGUE: List[str] = [
    "Ящерица: Ещё увидимся!",
]
LAIR_BACKVIT_ENDING_DIALOGUE: List[str] = [
    "Баквит: Не расслабляйся — ты ещё встретишься с Моргартом.",
]

# Level 15: Communication tower
TOWER_INTRO_BARK = ""
TOWER_BOSS_BARK = ""
TOWER_BACKVIT_SEA_DIALOGUE: List[str] = [
    "Баквит: Дальше остров за морем — придётся перелететь.",
]

# Level 16: Fuel mine
MINE_INTRO_BARK = ""
MINE_NO_FUEL_BARK = "Нужно топливо."
MINE_SCORPION_BARK = ""
MINE_VILLAGE_GREET_DIALOGUE: List[str] = [
    "Мира: Нужны кристаллы? Шахту занял скорпион.",
    "Бром: Вы его случайно не одолели?",
]
MINE_VILLAGE_MINED_DIALOGUE: List[str] = [
    "Бром: Держи 100 кристаллов! Вагонетка отвезёт наверх.",
]
MINE_VILLAGE_NO_KILL_DIALOGUE: List[str] = [
    "Бром: Тогда мы не сможем добыть топливо... Прощай.",
]
MINE_VILLAGE_REMEMBERED_DIALOGUE: List[str] = [
    "Герой: Стойте — я же победил его!",
    "Мира: Ха-ха, тогда за кирки!",
]

# Level 17: The edge of the map
JUNK_INTRO_BARK = ""
JUNK_BOSS_BARK = ""
JUNK_CHUPA_ULTIMATUM_DIALOGUE: List[str] = [
    "Чупакабр: Ага, Крип! Забираю его себе — ха-ха-ха!",
]

# Level 18: Petersburg
SPB_INTRO_BARK = ""
SPB_AMBUSH_BARK = ""

SPB_BACKVIT_OUTRO: list[str] = [
    "Баквит: Неплохо! Но Моргарт возвращается на свалку.",
]

# Level 19: Comeback Morgarth
COMEBACK_INTRO_BARK = ""
COMEBACK_AMBUSH_BARK = ""

COMEBACK_MOURGARTH_OUTRO: list[str] = [
    "Моргарт: Скоро увидимся... Финал близко.",
]

# Level 20: Mothership
MOTHERSHIP_BACKVIT_REPAIR: list[str] = [
    "Баквит: Почини экзоскелет [E] и догоняй корабль!",
]
MOTHERSHIP_KING_GREET: list[str] = [
    "Король: Вик! Всё племя в плену — победи охрану дальше по отсеку!",
]
MOTHERSHIP_VELL_MORSE: list[str] = [
    "Велл: ... .--. .- ... .. -... ---  («Спасибо! Назад к отцу!»)",
]
MOTHERSHIP_TRIBE_ESCAPE: list[str] = [
    "Король: Племя свободно! Летим к друзьям!",
]

# Level 21: 4K Filhdor
FILHDOR_CHUPA_INTRO: List[str] = [
    "Чупакабра: Ха! Ищешь своего Крипа? Попробуй сначала догони меня!",
    "Кира: А ну стой! Отдай Крипа сейчас же!",
]

FILHDOR_CHUPA_DEFEATED: List[str] = [
    "Чупакабра: Ладно-ладно, забирай! Он всё равно вымахал огромным!",
    "Кира: Крип?! Как же ты вырос! На плечо уже не поместишься — зато снова вместе!",
]

FILHDOR_VILLAGE_GREET: List[str] = [
    "Мира: Смотрите, как расцвёл наш Филдор! Опять скорпион мешал?",
    "Бром: Раз вы его одолели — сейчас принесём 100 кристаллов топлива!",
]
FILHDOR_VILLAGE_MINED: List[str] = [
    "Бром: Держите 100 свежих кристаллов! Доброго полёта назад!",
]

# Level 22: The Ruins
RUINS_LENA_INTRO: List[str] = [
    "Лена: Стой! Что ты здесь делаешь?!",
    "Лена: Тебе не стоило лезть в эти руины... Хватит! Ты меня разозлил!",
]

RUINS_MOURGARTH_OUTRO: List[str] = [
    "Моргарт: Ха-ха... Вы думали, это конец?",
    "Моргарт: Я готовлю кое-что по-настоящему грандиозное. Скоро встретимся!",
]

# Level 23: Salamander's Palace
PALACE_SALAMANDER_OUTRO: List[str] = [
    "Саламандра: Довольно, Арт... Ты доказал свою силу.",
    "Саламандра: У нас общий враг. Финал близок — объединимся и остановим Моргарта вместе.",
]

# Level 24: Showdown
SHOWDOWN_RUMBLE_SALAMANDER: List[str] = [
    "Саламандра: Слышишь этот грохот?! Это прилетел Моргарт!",
    "Саламандра: Выходим во двор — примем бой там!",
]

SHOWDOWN_RUMBLE_LENA: List[str] = [
    "Лена: Стены трясутся... Это корабль Моргарта!",
    "Лена: Пора выходить во двор и встретить его!",
]

SHOWDOWN_ALLIES_SALAMANDER: List[str] = [
    "Саламандра: Думаешь, армия есть только у Моргарта? У меня уцелели двое бойцов — в бой!",
]

SHOWDOWN_VELL_SACRIFICE: List[str] = [
    "Велл: Прости...",
]

SHOWDOWN_VIC_EXO_READY: List[str] = [
    "Вик: Велл... я не подведу! [E] — активировать Экзоскелет!",
]

# Level 25: Final — Grand 16-bit Finale in Overcast Night Petersburg
FINAL_INTRO_MOURGARTH: List[str] = [
    "Моргарт: Добро пожаловать домой, герои. Весь этот город теперь принадлежит мне.",
    "Моргарт: Попробуйте пройти сквозь моих подданных!",
]

FINAL_MOURGARTH_RISES: List[str] = [
    "Моргарт: Впечатляет... Вы освободили их всех.",
    "Моргарт: Тогда познайте всю мою истинную мощь — на этот раз без пощады!",
]

FINAL_LENA_AMBER_OUTRO: List[str] = [
    "Моргарт: Если я паду... ты останешься в янтаре навсегда, Лена...",
]

FINAL_VICTORY_OUTRO: List[str] = [
    "Баквит: Моргарт пал окончательно! Над Петербургом снова чистое небо — вы спасли Энвелл!",
]
