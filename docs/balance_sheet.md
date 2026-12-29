# Balance & Economy Sheet — Heroes of Envel (v0.20.0)

Living tuning specification maintained per `envel-game-designer`.

## 1. Playable Hero Progression Matrix
| Hero  | Base HP | Lv.2 HP | Lv.3 HP | Lv.4 HP | Base Atk | Lv.4 Atk | Signature Mechanics |
|-------|---------|---------|---------|---------|----------|----------|---------------------|
| Art   | 100     | 120     | 140     | 160     | 10 (+5 Sword) | 25 (+5 Sword) | Dual 25 HP Shields (can attack while shielded), 10 Blaster Fireballs (Lv.3), Grounded Double Jump (Lv.4) |
| Kira  | 100     | 120     | 140     | 160     | 5        | 20       | Dual Crossbows (**always 5+5 bolts**, damage scales **5 -> 10 -> 15**!), Creep bolt fetch, Unlimited Stealth Hood `[Ctrl]` from L18+ (5s reveal on hit) |
| Phil  | 100     | 120     | 140     | 160     | 5        | 20       | 2 Fireballs (scales 5->20, melts slow), 1 Freezeball (5s -50% slow), 2 Energyballs (×2 vs robots, Lv.3), 2 Timeballs (2.5s freeze) + 1× `[C]` Haste (Lv.4) |
| Vic   | 100     | 120     | 140     | 160     | 5 (+5 WS) | 20 (+5 WS) | Weak-Spot Visor (+5 dmg), Fireball scales with level (**10 -> 15 -> 20**, +5 WS, 5s cd), Repair Ability (Lv.4, L11 & L20) |
| Masha | 100     | 120     | —       | —       | 10       | 15 (Lv.2)| Flight (`2×Space`, Lv.2, L4 & L14 only) |
| Lena  | —       | —       | 140     | —       | —        | 15 (Lv.3)| Joins L15+ at Lv.3; Flight (`2×Space`) + 2 Guitar Timeballs (2.5s freeze) |

## 2. Boss & Elite Enemy Tuning (Easy 1.0× Baseline)
| Level | Enemy / Boss | HP | Shield | Damage | Key Counter-Play / Notes |
|-------|--------------|----|--------|--------|--------------------------|
| L2    | Shadow Lizard | 25 | 0 | 10 | Water drop ends level as win; dodge tongue telegraph |
| L3–19 | Morgart Robot | 50 | 25 | 10 | Backstabs bypass shield; L19 squad carries 1 Fireball (15 dmg) each |
| L5    | Karkinos Boss | 250 | 0 | 50 (claw) / 40 (wave) | Crouch dodges returning claw; 2s shockwave punishes hugging |
| L7    | Piggy Bank Boss | 250 | 0 | 25 (whip) / 50 (sit) | Tentacles hittable; ×2 crit on body; drops **101 physical coins** |
| L8    | Masked Vell / Trap Tree | 100 / 50 | 0 | 10 / 10 dps | Tier-2 mobility; randomized ambush tree |
| L12   | Glitch Stalker | 250 | 0 | 25 + 2.5s petrify | No blind spot underneath; Art shield blocks petrify bolts |
| L13   | Mourgarth Boss | 500 | 0 | 50 | 0.72s windup, 1.70s cd; <300 HP cables (2 hits free); <200 HP 4 robots |
| L14   | Armed Mourgarth / Robot+ | 500 / 100 | 50 / 50 | 1 weapon/time | Quake leap knocks off upper floors; Robot+ is 2× standard |
| L15   | TV-Monster Boss | 250 | 0 | 35 | Immune to projectiles; remote: fire, 3.5s trap (10s cd), 12.5s cube delete |
| L16   | Crystal Scorpion | 250 | 0 | 25 | Tail beam pulls & slows 2.5s; spits 5 Centipedes (35 HP / 3 dmg) |
| L17   | Trash Monster Boss | 250 | 0 | 25 | 5 solid covers block 25 fireballs; permanent weapon magnet (Vic immune; Art shield works & -5 melee) |
| L18, L20 | Crimson Robot++ (×3) | 150 | 75 | 30 | Exactly 3× standard Morgart Robot; L18 adds 2 iron canopies for flanking/stealth |
| L19   | Comeback Mourgarth + 4 Fireball Robots | 500 + 4×50 | 0 + 4×25 | 50 / 10+15 | Exact L13 Mourgarth + 4 robots with 1 fireball each on nighttime Scrap Island |

## 3. Difficulty & Coin Economy
- **Difficulties**: `Peaceful` (0 enemies), `Easy` (1.0× enemy dmg), `Medium` (1.5× float engine / rounded HUD), `Hard` (2.0×).
- **Physical Coins**: Every defeated enemy drops 1 physical coin (`PiggyBankBoss` drops 101). All reachable coins must be collected to complete a level; coins falling into abyss/water vanish harmlessly.
- **Shop Sinks** (Level 6/7 Backvit's Shop): 4 permanent upgrades × 100 coins = 400 coins + Level 7 Bridge Toll = 100 coins.
