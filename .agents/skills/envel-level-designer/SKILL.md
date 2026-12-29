---
name: envel-level-designer
description: 2D Spatial Storytelling, Pacing & Encounter Architect for Heroes of Envel. Use when creating, auditing, or upgrading any of the 50 levels for layout readability, environmental storytelling, 2.5D depth, and multi-tactic combat arenas.
---

# Heroes of Envel — Level Designer (2D Side-Scroller Edition)

Adapted from `level-designer.md` specifically for **Heroes of Envel** (`480×270` 16-bit 2.5D parallax platformer).

## Core Spatial Rules
1. **3-Second Visual Readability**: The critical path, interactive objects (pipes, gates, vines, covers, repairable wrecks, shop doors), and hazards (water, abysses) must read visually through color, lighting, and landmarks without tutorial text spam.
2. **At Least 2 Tactical Approaches Per Arena**: Avoid flat empty boxes when possible — provide elevation ledges, cover barricades, or flanking space so melee, ranged, stealth, and flight heroes each have rewarding spatial decisions.
3. **Pacing Rhythm**: Alternate beats intentionally:
   `Atmosphere / Intro (2–3s) → Traversal / Environmental Clue → Combat Escalation → Climax / Boss → Breathing Room & Coin Collection → Story Payoff`.
4. **Environmental Storytelling (`src/world/level_storytelling.py`)**: Every level tells what happened *before* the player arrived through grounded props, scorch marks, warning markers, broken gear, and light pools — never blocking hitboxes or sightlines.
5. **Mandatory 2.5D Multi-Plane Craft**: Every level uses:
   - `z-far` backdrop (Nano Banana or 16-bit panorama)
   - `z-mid` horizon haze + volumetric light rays (`ParallaxDepthFX.render_mid_atmosphere`)
   - `z-play` crisp terrain, storytelling props, actors, and physical coins
   - `z-near` outer-margin foreground framing at `1.28×` parallax + subtle vignette (`ParallaxDepthFX.render_near_foreground`)
   - Hidden clickable `10×8` Mini-Camera placed with visual fairness (never buried behind opaque terrain!).
