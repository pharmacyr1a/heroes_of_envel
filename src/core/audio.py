"""Audio manager for 16-bit WAV SFX and looping dark-fantasy BGM tracks.

Upgraded per `envel-2d-audio-engineer`:
- 16-voice mixer budget with per-SFX anti-clipping retrigger cooldown (0.04s).
- True 2D stereo panning & distance attenuation (`play_spatial`) for diegetic world sounds.
- Smooth music fade-in transitions (`fade_ms`) and adaptive dialogue ducking (`set_music_ducking`).
"""

from __future__ import annotations

import time
from typing import Dict, Optional

import pygame

from src.core.settings import MUSIC_DIR, SFX_DIR


class AudioManager:
    """Loads and plays 16-bit WAV sound effects and looping music with separate volume sliders."""

    MIN_RETRIGGER_SEC = 0.04

    def __init__(self, sfx_volume: float = 0.75, music_volume: float = 0.55) -> None:
        self.volume = max(0.0, min(1.0, sfx_volume))
        self.music_volume = max(0.0, min(1.0, music_volume))
        self._duck_mult = 1.0
        self.enabled = False
        self._sounds: Dict[str, pygame.mixer.Sound] = {}
        self._last_played: Dict[str, float] = {}
        self._current_track: str = ""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.enabled = True
            self._load_all()
        except pygame.error:
            self.enabled = False

    def _load_all(self) -> None:
        if not SFX_DIR.exists():
            return
        for wav in SFX_DIR.glob("*.wav"):
            try:
                snd = pygame.mixer.Sound(str(wav))
                snd.set_volume(self.volume)
                self._sounds[wav.stem] = snd
            except pygame.error:
                pass

    def _apply_effective_music_volume(self) -> None:
        if not self.enabled:
            return
        try:
            pygame.mixer.music.set_volume(max(0.0, min(1.0, self.music_volume * self._duck_mult)))
        except pygame.error:
            pass

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, volume))
        for snd in self._sounds.values():
            snd.set_volume(self.volume)

    def set_music_volume(self, volume: float) -> None:
        self.music_volume = max(0.0, min(1.0, volume))
        self._apply_effective_music_volume()

    def set_music_ducking(self, mult: float) -> None:
        """Smoothly ducks music during quiet story dialogues and restores full volume in combat."""
        target = max(0.25, min(1.0, float(mult)))
        if abs(target - self._duck_mult) >= 0.02:
            self._duck_mult = target
            self._apply_effective_music_volume()

    def play_music(self, track_name: str, fade_ms: int = 520) -> None:
        """Starts looping a 16-bit WAV BGM track with smooth fade-in (no-op if already playing)."""
        if not self.enabled or track_name == self._current_track:
            return
        path = MUSIC_DIR / f"{track_name}.wav"
        if not path.exists():
            return
        try:
            pygame.mixer.music.load(str(path))
            self._apply_effective_music_volume()
            pygame.mixer.music.play(-1, fade_ms=max(0, int(fade_ms)))
            self._current_track = track_name
        except pygame.error:
            pass

    def stop_music(self, fade_ms: int = 240) -> None:
        self._current_track = ""
        if self.enabled:
            try:
                if fade_ms > 0:
                    pygame.mixer.music.fadeout(fade_ms)
                else:
                    pygame.mixer.music.stop()
            except pygame.error:
                pass

    def _can_trigger(self, name: str) -> bool:
        now = time.monotonic()
        prev = self._last_played.get(name, 0.0)
        if now - prev < self.MIN_RETRIGGER_SEC:
            return False
        self._last_played[name] = now
        return True

    def play(self, name: str, volume_scale: float = 1.0) -> None:
        """Centered 2D SFX (UI, player voice/level-up, dialogue)."""
        if not self.enabled or self.volume <= 0.0 or not self._can_trigger(name):
            return
        snd: Optional[pygame.mixer.Sound] = self._sounds.get(name)
        if snd is not None:
            snd.set_volume(max(0.0, min(1.0, self.volume * volume_scale)))
            snd.play()

    def play_spatial(
        self,
        name: str,
        world_x: float,
        listener_x: float,
        volume_scale: float = 1.0,
        max_dist: float = 420.0,
    ) -> None:
        """2D stereo-panned & distance-attenuated diegetic SFX (enemies, coins, explosions, projectiles)."""
        if not self.enabled or self.volume <= 0.0 or not self._can_trigger(name):
            return
        snd: Optional[pygame.mixer.Sound] = self._sounds.get(name)
        if snd is None:
            return
        dx = float(world_x) - float(listener_x)
        dist = abs(dx)
        if dist >= max_dist:
            return
        atten = max(0.12, 1.0 - (dist / max_dist) ** 1.35)
        pan = max(-0.82, min(0.82, dx / 220.0))  # -0.82 left .. +0.82 right
        base_vol = max(0.0, min(1.0, self.volume * volume_scale * atten))
        left_v = base_vol * (1.0 - max(0.0, pan))
        right_v = base_vol * (1.0 + min(0.0, pan))
        ch = snd.play()
        if ch is not None:
            try:
                ch.set_volume(left_v, right_v)
            except pygame.error:
                pass
