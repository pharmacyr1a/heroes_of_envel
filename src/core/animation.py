"""Sprite-sheet loader and frame-by-frame animation controller."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pygame

from src.core.settings import SPRITES_DIR, TILES_DIR


@dataclass
class AnimationClip:
    frames_right: List[pygame.Surface]
    frames_left: List[pygame.Surface]
    fps: float = 8.0
    loop: bool = True


class SpriteCache:
    """Loads and slices horizontal PNG sprite strips with automatic caching."""

    def __init__(self) -> None:
        self._images: Dict[Path, pygame.Surface] = {}
        self._strips: Dict[Tuple[Path, int, int], Tuple[List[pygame.Surface], List[pygame.Surface]]] = {}

    def load_image(self, path: Path) -> pygame.Surface:
        if path not in self._images:
            surf = pygame.image.load(str(path)).convert_alpha()
            self._images[path] = surf
        return self._images[path]

    def load_strip(
        self,
        path: Path,
        frame_w: int,
        frame_h: int,
    ) -> Tuple[List[pygame.Surface], List[pygame.Surface]]:
        key = (path, frame_w, frame_h)
        if key in self._strips:
            return self._strips[key]

        sheet = self.load_image(path)
        count = max(1, sheet.get_width() // frame_w)
        right_frames: List[pygame.Surface] = []
        left_frames: List[pygame.Surface] = []
        for i in range(count):
            frame = pygame.Surface((frame_w, frame_h), pygame.SRCALPHA)
            frame.blit(sheet, (0, 0), pygame.Rect(i * frame_w, 0, frame_w, frame_h))
            right_frames.append(frame)
            left_frames.append(pygame.transform.flip(frame, True, False))
        self._strips[key] = (right_frames, left_frames)
        return right_frames, left_frames

    def load_hero_clips(self, prefix: str, frame_w: int = 0, frame_h: int = 0, skin_id: str = "default") -> Dict[str, AnimationClip]:
        spec = {
            "idle": (6.5, True),
            "run": (13.0, True),
            "sprint": (17.0, True),
            "crouch": (4.0, True),
            "jump": (8.0, False),
            "fall": (8.0, False),
            "melee": (17.0, False),
            "skill": (12.0, False),
            "hurt": (10.0, False),
            "death": (6.0, False),
        }
        # Resolve optional hero skin prefix (e.g. prefix="art_sword", skin_id="art_blue" -> "skins/art_blue_sword")
        eff_prefix = prefix
        if skin_id and skin_id != "default":
            base_hero = prefix.split("_", 1)[0]
            suffix = prefix[len(base_hero) :]
            cand_prefix = f"skins/{skin_id}{suffix}"
            if (SPRITES_DIR / f"{cand_prefix}_idle.png").exists():
                eff_prefix = cand_prefix
            elif (SPRITES_DIR / f"skins/{skin_id}_idle.png").exists():
                eff_prefix = f"skins/{skin_id}"
        clips: Dict[str, AnimationClip] = {}
        for state, (fps, loop) in spec.items():
            path = SPRITES_DIR / f"{eff_prefix}_{state}.png"
            if not path.exists():
                path = SPRITES_DIR / f"{prefix}_{state}.png"
            if path.exists():
                sheet = self.load_image(path)
                sh = frame_h if frame_h > 0 else sheet.get_height()
                if frame_w > 0:
                    sw = frame_w
                elif sh == 64:
                    sw = 56  # v0.0.2 hero sprites
                elif sh == 54:
                    sw = 48  # v0.0.1 backup hero sprites
                else:
                    sw = 36
                r, l = self.load_strip(path, sw, sh)
                clips[state] = AnimationClip(r, l, fps=fps, loop=loop)
        return clips

    def load_tile(self, filename: str) -> pygame.Surface:
        return self.load_image(TILES_DIR / filename)


class AnimationController:
    """Plays named AnimationClips with one-shot lock support, hit-flash, and freeze tint."""

    def __init__(self, clips: Dict[str, AnimationClip], initial: str = "idle") -> None:
        self.clips = clips
        self.state = initial
        self.time = 0.0
        self.finished = False

    def set_clips(self, clips: Dict[str, AnimationClip]) -> None:
        self.clips = clips
        if self.state not in self.clips:
            self.state = "idle"
            self.time = 0.0

    def play(self, state: str, restart: bool = False) -> None:
        if state not in self.clips:
            return
        if state != self.state or restart:
            self.state = state
            self.time = 0.0
            self.finished = False

    def update(self, dt: float) -> None:
        clip = self.clips.get(self.state)
        if not clip:
            return
        self.time += dt
        total = len(clip.frames_right) / max(0.1, clip.fps)
        if not clip.loop and self.time >= total:
            self.finished = True
            self.time = total

    def current_frame_index(self) -> int:
        clip = self.clips.get(self.state)
        if not clip:
            return 0
        idx = int(self.time * clip.fps)
        if clip.loop:
            return idx % len(clip.frames_right)
        return min(idx, len(clip.frames_right) - 1)

    def current_frame(
        self,
        facing: int = 1,
        flash_white: bool = False,
        frost_tint: bool = False,
    ) -> Optional[pygame.Surface]:
        clip = self.clips.get(self.state)
        if not clip:
            return None
        frames = clip.frames_right if facing >= 0 else clip.frames_left
        idx = int(self.time * clip.fps)
        if clip.loop:
            idx %= len(frames)
        else:
            idx = min(idx, len(frames) - 1)
        surf = frames[idx]
        if flash_white:
            tinted = surf.copy()
            tinted.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
            return tinted
        if frost_tint:
            tinted = surf.copy()
            tinted.fill((55, 130, 195, 0), special_flags=pygame.BLEND_RGBA_ADD)
            return tinted
        return surf
