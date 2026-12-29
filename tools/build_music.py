"""Pure-Python 16-bit dark fantasy BGM synthesizer (menu, training ground, sewers).

Generates seamless looping 16-bit WAV soundtracks with zero external dependencies.
"""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 22050

# MIDI note number -> frequency (Hz)
def _midi(note: int) -> float:
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def _pulse(phase: float, duty: float = 0.25) -> float:
    p = phase % 1.0
    return 1.0 if p < duty else -1.0


def _tri(phase: float) -> float:
    p = phase % 1.0
    return 4.0 * abs(p - 0.5) - 1.0


def _saw(phase: float) -> float:
    return 2.0 * (phase % 1.0) - 1.0


def _write_wav(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        wf = wave.open(str(path), "wb")
    except PermissionError:
        if path.exists():
            return
        raise
    with wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        buf = bytearray()
        # Simple 1-pole low-pass warmth filter so 16-bit chiptune sounds lush & atmospheric
        prev = 0.0
        for s in samples:
            y = prev * 0.35 + s * 0.65
            prev = y
            val = int(max(-1.0, min(1.0, y)) * 30000)
            buf.extend(struct.pack("<h", val))
        wf.writeframes(bytes(buf))


def _render_track(
    bpm: float,
    melody: list[int],
    bass: list[int],
    arp_chords: list[tuple[int, int, int]],
    drum_pattern: list[int],  # 0=rest, 1=kick, 2=snare, 3=hat
    lead_duty: float = 0.25,
    lead_vol: float = 0.14,
    bass_vol: float = 0.20,
    arp_vol: float = 0.09,
) -> list[float]:
    step_sec = 60.0 / bpm / 2.0  # 8th-note steps
    total_steps = len(melody)
    total_samples = int(round(total_steps * step_sec * SAMPLE_RATE))
    out = [0.0] * total_samples

    # Simple deterministic noise for soft retro drums
    n_state = 1234567

    def next_noise() -> float:
        nonlocal n_state
        n_state = (1103515245 * n_state + 12345) & 0x7FFFFFFF
        return (n_state / 0x3FFFFFFF) - 1.0

    for i in range(total_samples):
        t = i / SAMPLE_RATE
        step_f = t / step_sec
        step = int(step_f) % total_steps
        u = step_f - int(step_f)  # 0..1 within current 8th-note

        val = 0.0

        # 1. Lead melody (expressive pulse with soft envelope)
        m_note = melody[step]
        if m_note > 0:
            env = min(1.0, u * 14.0) * (1.0 - u * 0.55)
            freq = _midi(m_note)
            val += lead_vol * env * (0.7 * _pulse(t * freq, lead_duty) + 0.3 * _tri(t * freq))

        # 2. Dark brooding bassline (triangle + soft saw)
        b_note = bass[step % len(bass)]
        if b_note > 0:
            b_env = min(1.0, u * 18.0) * (1.0 - u * 0.35)
            bf = _midi(b_note)
            val += bass_vol * b_env * (0.75 * _tri(t * bf) + 0.25 * _saw(t * bf))

        # 3. Gothic 16-bit harpsichord/bell arpeggio (16th-note subdivisions)
        chord = arp_chords[(step // 4) % len(arp_chords)]
        arp_idx = int(step_f * 2) % 3
        af = _midi(chord[arp_idx])
        arp_u = (step_f * 2) % 1.0
        val += arp_vol * (1.0 - arp_u * 0.75) * _pulse(t * af, 0.18)

        # 4. Retro percussion
        d = drum_pattern[step % len(drum_pattern)]
        if d == 1 and u < 0.45:
            # Punchy 16-bit kick
            kf = 125.0 * (1.0 - u * 1.4) + 38.0
            val += 0.24 * (1.0 - u * 2.1) * math.sin(2.0 * math.pi * kf * (u * step_sec))
        elif d == 2 and u < 0.35:
            # Soft gated snare
            val += 0.14 * (1.0 - u * 2.8) * next_noise()
        elif d == 3 and u < 0.14:
            # Crisp closed hi-hat
            val += 0.06 * (1.0 - u * 7.0) * next_noise()

        out[i] = val

    # Tiny 20ms crossfade at loop seam so looping is 100% click-free
    fade = min(400, total_samples // 20)
    for k in range(fade):
        w = k / fade
        out[k] *= w
        out[total_samples - 1 - k] *= w
    return out


def build_all_music(music_dir: Path) -> None:
    # 1. Menu & World Map Theme — Atmospheric D-minor Gothic Dark Fantasy (104 BPM)
    menu_melody = [
        62, 0, 65, 69, 67, 0, 65, 64, 62, 0, 57, 0, 60, 62, 64, 0,
        65, 0, 69, 72, 70, 0, 69, 67, 69, 0, 64, 0, 62, 0, 0, 0,
        74, 0, 72, 70, 69, 0, 65, 67, 69, 0, 64, 65, 62, 0, 57, 0,
        58, 0, 62, 65, 64, 0, 61, 64, 62, 0, 0, 0, 57, 0, 0, 0,
    ]
    menu_bass = [
        38, 0, 38, 0, 41, 0, 41, 0, 38, 0, 33, 0, 36, 0, 40, 0,
        41, 0, 41, 0, 46, 0, 46, 0, 45, 0, 40, 0, 38, 0, 38, 0,
    ]
    menu_chords = [
        (50, 53, 57), (53, 57, 60), (50, 53, 57), (48, 52, 55),
        (53, 57, 60), (46, 50, 53), (45, 49, 52), (50, 53, 57),
    ]
    menu_drums = [1, 0, 3, 0, 2, 0, 3, 0]
    _write_wav(
        music_dir / "menu_theme.wav",
        _render_track(104.0, menu_melody, menu_bass, menu_chords, menu_drums, lead_duty=0.28, lead_vol=0.13),
    )

    # 2. Level 1: Training Ground — Driving Heroic Medieval Alpine Dark Fantasy (126 BPM, E-minor)
    train_melody = [
        64, 64, 67, 71, 69, 0, 67, 66, 64, 0, 59, 64, 67, 0, 66, 0,
        71, 0, 72, 71, 69, 67, 66, 64, 66, 0, 63, 0, 64, 0, 59, 0,
        76, 0, 74, 72, 71, 0, 67, 71, 72, 0, 71, 69, 67, 0, 66, 0,
        67, 69, 71, 74, 72, 71, 69, 66, 64, 0, 64, 0, 59, 0, 0, 0,
    ]
    train_bass = [
        40, 40, 40, 43, 45, 0, 45, 43, 40, 40, 35, 40, 43, 0, 42, 0,
        47, 47, 48, 47, 45, 43, 42, 40, 42, 42, 39, 42, 40, 0, 35, 0,
    ]
    train_chords = [
        (52, 55, 59), (57, 60, 64), (52, 55, 59), (55, 59, 62),
        (59, 62, 66), (57, 60, 64), (54, 57, 63), (52, 55, 59),
    ]
    train_drums = [1, 3, 2, 3, 1, 1, 2, 3]
    _write_wav(
        music_dir / "training_theme.wav",
        _render_track(126.0, train_melody, train_bass, train_chords, train_drums, lead_duty=0.22, lead_vol=0.14),
    )

    # 3. Level 2: Sewers — Gritty Underground TMNT-meets-Dark-Fantasy Groove (118 BPM, C-minor / Phrygian)
    sewer_melody = [
        60, 0, 61, 60, 63, 0, 67, 0, 66, 0, 63, 61, 60, 0, 55, 0,
        60, 0, 63, 67, 68, 0, 67, 63, 61, 0, 60, 58, 60, 0, 0, 0,
        72, 0, 70, 68, 67, 0, 63, 67, 66, 0, 67, 63, 61, 0, 60, 0,
        63, 0, 61, 60, 58, 0, 55, 58, 60, 0, 60, 0, 55, 0, 0, 0,
    ]
    sewer_bass = [
        36, 36, 37, 36, 39, 0, 43, 39, 42, 0, 39, 37, 36, 36, 31, 34,
        36, 36, 39, 43, 44, 0, 43, 39, 37, 0, 36, 34, 36, 0, 31, 0,
    ]
    sewer_chords = [
        (48, 51, 55), (49, 53, 56), (48, 51, 54), (48, 51, 55),
        (48, 51, 55), (56, 60, 63), (49, 53, 56), (48, 51, 55),
    ]
    sewer_drums = [1, 3, 3, 1, 2, 3, 1, 3]
    _write_wav(
        music_dir / "sewers_theme.wav",
        _render_track(118.0, sewer_melody, sewer_bass, sewer_chords, sewer_drums, lead_duty=0.14, lead_vol=0.13, bass_vol=0.22),
    )

    # 4. Level 3: Farm — Bright Pastoral Light-Fantasy Melody (114 BPM, G-major)
    farm_melody = [
        67, 0, 71, 74, 76, 0, 74, 71, 72, 0, 71, 69, 67, 0, 62, 0,
        64, 0, 67, 71, 69, 0, 67, 66, 67, 0, 74, 0, 71, 0, 0, 0,
        79, 0, 76, 74, 76, 0, 71, 74, 72, 0, 69, 71, 67, 0, 64, 0,
        67, 69, 71, 74, 72, 71, 69, 66, 67, 0, 74, 0, 67, 0, 0, 0,
    ]
    farm_bass = [
        43, 0, 43, 0, 48, 0, 48, 0, 48, 0, 45, 0, 43, 0, 38, 0,
        40, 0, 43, 0, 45, 0, 42, 0, 43, 0, 38, 0, 43, 0, 38, 0,
    ]
    farm_chords = [
        (55, 59, 62), (60, 64, 67), (60, 64, 67), (55, 59, 62),
        (52, 55, 59), (50, 54, 57), (55, 59, 62), (55, 59, 62),
    ]
    farm_drums = [1, 0, 3, 0, 2, 0, 3, 3]
    _write_wav(
        music_dir / "farm_theme.wav",
        _render_track(114.0, farm_melody, farm_bass, farm_chords, farm_drums, lead_duty=0.35, lead_vol=0.13, bass_vol=0.17, arp_vol=0.10),
    )

    # 5. Level 4: Castle — Intriguing, Suspenseful Dark-Fantasy Boss & Chase Theme (132 BPM, A-harmonic minor!)
    castle_melody = [
        69, 0, 72, 71, 69, 0, 68, 0, 69, 71, 72, 0, 76, 0, 75, 0,
        76, 0, 77, 76, 74, 0, 72, 71, 69, 0, 68, 71, 69, 0, 64, 0,
        81, 0, 80, 77, 76, 0, 72, 76, 77, 0, 76, 74, 72, 0, 71, 0,
        72, 74, 76, 77, 80, 0, 76, 71, 69, 0, 68, 0, 69, 0, 0, 0,
    ]
    castle_bass = [
        45, 45, 45, 48, 45, 45, 44, 44, 45, 45, 48, 48, 52, 52, 51, 51,
        52, 52, 53, 52, 50, 50, 48, 47, 45, 45, 44, 47, 45, 45, 40, 44,
    ]
    castle_chords = [
        (57, 60, 64), (56, 59, 64), (57, 60, 64), (52, 56, 59),
        (53, 57, 60), (50, 53, 57), (52, 56, 59), (57, 60, 64),
    ]
    castle_drums = [1, 3, 1, 3, 2, 3, 1, 2]
    _write_wav(
        music_dir / "castle_theme.wav",
        _render_track(132.0, castle_melody, castle_bass, castle_chords, castle_drums, lead_duty=0.18, lead_vol=0.14, bass_vol=0.21, arp_vol=0.12),
    )

    # 6. Level 5: The Living Quarter — Intriguing Light+Dark Medieval Fantasy Theme (122 BPM, D-Dorian / D-minor!)
    quarter_melody = [
        62, 0, 65, 69, 71, 0, 69, 65, 67, 0, 65, 64, 62, 0, 57, 0,
        62, 0, 69, 72, 74, 0, 72, 71, 69, 0, 67, 65, 64, 0, 61, 0,
        74, 0, 72, 71, 69, 0, 65, 69, 71, 0, 69, 67, 65, 0, 64, 0,
        65, 67, 69, 72, 71, 69, 67, 64, 62, 0, 69, 0, 62, 0, 0, 0,
    ]
    quarter_bass = [
        38, 38, 0, 41, 45, 45, 0, 41, 43, 43, 0, 40, 38, 38, 33, 36,
        38, 38, 45, 48, 50, 0, 48, 47, 45, 45, 43, 41, 40, 40, 37, 40,
    ]
    quarter_chords = [
        (50, 53, 57), (55, 59, 62), (55, 58, 62), (50, 53, 57),
        (50, 53, 57), (57, 60, 64), (52, 55, 59), (50, 53, 57),
    ]
    quarter_drums = [1, 0, 3, 1, 2, 3, 1, 3]
    _write_wav(
        music_dir / "quarter_theme.wav",
        _render_track(122.0, quarter_melody, quarter_bass, quarter_chords, quarter_drums, lead_duty=0.25, lead_vol=0.14, bass_vol=0.19, arp_vol=0.13),
    )

    # 7. Level 6: The Shop — Lively Medieval Alpine Market & Zombie-Veggie Ambush Theme (128 BPM, G-minor/major!)
    shop_melody = [
        67, 70, 74, 0, 72, 70, 69, 67, 65, 67, 70, 0, 69, 0, 62, 0,
        67, 70, 74, 77, 75, 74, 72, 70, 74, 0, 72, 70, 69, 0, 67, 0,
        79, 0, 77, 75, 74, 70, 74, 0, 75, 0, 74, 72, 70, 67, 70, 0,
        72, 74, 75, 74, 72, 70, 69, 66, 67, 0, 74, 0, 67, 0, 0, 0,
    ]
    shop_bass = [
        43, 43, 50, 43, 46, 46, 53, 46, 48, 48, 55, 48, 50, 50, 45, 50,
        43, 43, 50, 43, 46, 46, 53, 46, 48, 48, 50, 50, 43, 43, 43, 0,
    ]
    shop_chords = [
        (55, 58, 62), (58, 62, 65), (60, 63, 67), (50, 54, 57),
        (55, 58, 62), (58, 62, 65), (60, 63, 67), (55, 58, 62),
    ]
    shop_drums = [1, 3, 2, 3, 1, 1, 2, 3]
    _write_wav(
        music_dir / "shop_theme.wav",
        _render_track(128.0, shop_melody, shop_bass, shop_chords, shop_drums, lead_duty=0.25, lead_vol=0.14, bass_vol=0.19, arp_vol=0.13),
    )

    # 8. Level 7: The Bridge — VERY EPIC Dark-Fantasy Boss Battle Theme (154 BPM, E-minor heroic gallop!)
    bridge_melody = [
        76, 0, 76, 79, 83, 0, 81, 79, 78, 0, 79, 78, 76, 0, 71, 0,
        72, 0, 76, 79, 81, 0, 79, 76, 78, 0, 83, 81, 78, 0, 75, 0,
        88, 0, 86, 84, 83, 0, 79, 83, 84, 0, 83, 81, 79, 0, 78, 0,
        79, 81, 83, 84, 86, 84, 83, 78, 76, 0, 83, 0, 76, 0, 0, 0,
    ]
    bridge_bass = [
        40, 40, 40, 47, 40, 40, 43, 47, 42, 42, 42, 47, 40, 40, 35, 39,
        36, 36, 36, 43, 45, 45, 43, 40, 42, 42, 47, 45, 47, 47, 39, 47,
    ]
    bridge_chords = [
        (52, 55, 59), (52, 55, 59), (54, 59, 63), (52, 55, 59),
        (48, 52, 55), (57, 60, 64), (59, 63, 66), (52, 55, 59),
    ]
    bridge_drums = [1, 1, 3, 2, 1, 1, 2, 3]
    _write_wav(
        music_dir / "bridge_boss_theme.wav",
        _render_track(154.0, bridge_melody, bridge_bass, bridge_chords, bridge_drums, lead_duty=0.22, lead_vol=0.16, bass_vol=0.22, arp_vol=0.14),
    )

    # 9. Level 8: Forest Glade — Mystical Avatar/Pandora Bioluminescent Forest Theme (116 BPM, F-Lydian soaring!)
    forest_melody = [
        65, 0, 69, 72, 76, 0, 74, 72, 71, 0, 72, 74, 72, 0, 69, 0,
        65, 0, 72, 74, 77, 0, 76, 74, 72, 0, 71, 69, 67, 0, 69, 0,
        81, 0, 79, 77, 76, 0, 72, 76, 79, 0, 77, 76, 74, 0, 72, 0,
        74, 76, 77, 79, 81, 0, 76, 72, 74, 0, 72, 0, 69, 0, 0, 0,
    ]
    forest_bass = [
        41, 41, 0, 48, 41, 0, 45, 48, 43, 43, 0, 50, 45, 0, 48, 0,
        41, 41, 0, 48, 46, 0, 50, 46, 48, 48, 0, 43, 45, 0, 48, 0,
    ]
    forest_chords = [
        (53, 57, 60), (55, 59, 62), (57, 60, 64), (53, 57, 60),
        (53, 57, 60), (58, 62, 65), (55, 59, 62), (57, 60, 64),
    ]
    forest_drums = [1, 0, 3, 1, 0, 2, 3, 0]
    _write_wav(
        music_dir / "forest_glade_theme.wav",
        _render_track(116.0, forest_melody, forest_bass, forest_chords, forest_drums, lead_duty=0.42, lead_vol=0.14, bass_vol=0.18, arp_vol=0.16),
    )

    # 10. Level 9: The Ravine — Frantic Buzzing Dark-Forest Ravine & Moving Pillars Theme (146 BPM, C-Phrygian!)
    ravine_melody = [
        72, 73, 72, 0, 75, 73, 72, 70, 72, 0, 79, 0, 77, 75, 73, 72,
        72, 73, 75, 77, 79, 77, 75, 73, 75, 0, 73, 72, 70, 0, 67, 0,
        84, 85, 84, 82, 79, 0, 77, 79, 80, 79, 77, 75, 73, 0, 72, 0,
        73, 75, 77, 79, 80, 79, 77, 73, 72, 0, 79, 0, 72, 0, 0, 0,
    ]
    ravine_bass = [
        36, 36, 37, 36, 36, 36, 43, 36, 37, 37, 44, 37, 36, 36, 34, 36,
        36, 36, 39, 41, 43, 41, 39, 37, 39, 39, 37, 36, 34, 34, 31, 34,
    ]
    ravine_chords = [
        (48, 51, 55), (49, 53, 56), (48, 51, 55), (46, 50, 53),
        (48, 51, 55), (53, 56, 60), (49, 53, 56), (48, 51, 55),
    ]
    ravine_drums = [1, 3, 1, 2, 1, 3, 2, 3]
    _write_wav(
        music_dir / "ravine_theme.wav",
        _render_track(146.0, ravine_melody, ravine_bass, ravine_chords, ravine_drums, lead_duty=0.18, lead_vol=0.14, bass_vol=0.20, arp_vol=0.15),
    )

    # 11. Level 10: Unknown Location — Surreal Cosmic Glitch-Void Chase Theme (138 BPM, F#-whole-tone/minor ethereal!)
    void_melody = [
        66, 0, 70, 73, 78, 0, 77, 73, 72, 0, 73, 75, 73, 0, 69, 0,
        66, 0, 73, 78, 81, 0, 80, 78, 75, 0, 73, 70, 69, 0, 73, 0,
        85, 0, 84, 81, 78, 0, 75, 78, 80, 0, 78, 75, 73, 0, 70, 0,
        72, 73, 75, 78, 81, 0, 78, 73, 70, 0, 69, 0, 66, 0, 0, 0,
    ]
    void_bass = [
        42, 0, 42, 49, 42, 0, 46, 49, 44, 0, 44, 51, 45, 0, 49, 0,
        42, 0, 49, 54, 45, 0, 52, 49, 47, 0, 49, 46, 42, 0, 49, 45,
    ]
    void_chords = [
        (54, 57, 61), (54, 58, 62), (56, 59, 63), (57, 61, 64),
        (54, 57, 61), (57, 60, 64), (59, 63, 66), (54, 57, 61),
    ]
    void_drums = [1, 3, 0, 1, 2, 3, 1, 0]
    _write_wav(
        music_dir / "unknown_location_theme.wav",
        _render_track(138.0, void_melody, void_bass, void_chords, void_drums, lead_duty=0.14, lead_vol=0.14, bass_vol=0.19, arp_vol=0.17),
    )

    # 12. Level 11 Zone A: Withered Infected Forest — Haunting Drained Ash-Forest Theme (92 BPM, D-Dorian/Aeolian bleak)
    withered_melody = [
        62, 0, 0, 65, 64, 0, 62, 0, 57, 0, 0, 60, 58, 0, 57, 0,
        62, 0, 65, 69, 67, 0, 65, 0, 64, 0, 62, 0, 57, 0, 0, 0,
        69, 0, 0, 67, 65, 0, 64, 0, 62, 0, 60, 0, 58, 0, 57, 0,
        60, 0, 62, 0, 64, 0, 62, 0, 57, 0, 0, 0, 50, 0, 0, 0,
    ]
    withered_bass = [
        38, 0, 0, 38, 36, 0, 0, 36, 34, 0, 0, 34, 33, 0, 0, 33,
        38, 0, 0, 41, 40, 0, 0, 38, 34, 0, 0, 36, 33, 0, 38, 0,
    ]
    withered_chords = [
        (50, 53, 57), (48, 52, 55), (46, 50, 53), (45, 48, 52),
        (50, 53, 57), (53, 57, 60), (46, 50, 53), (45, 48, 52),
    ]
    withered_drums = [1, 0, 0, 0, 2, 0, 3, 0]
    _write_wav(
        music_dir / "withered_forest_theme.wav",
        _render_track(92.0, withered_melody, withered_bass, withered_chords, withered_drums, lead_duty=0.50, lead_vol=0.12, bass_vol=0.18, arp_vol=0.11),
    )

    # 13. Level 11 Zone B: The Hidden Village — Lush Avatar/Pandora Mystical Canopy Village Theme (112 BPM, G-Lydian!)
    village_melody = [
        67, 0, 71, 74, 78, 0, 76, 74, 73, 0, 74, 76, 74, 0, 71, 0,
        67, 0, 74, 76, 79, 0, 78, 76, 74, 0, 73, 71, 69, 0, 71, 0,
        83, 0, 81, 79, 78, 0, 74, 78, 81, 0, 79, 78, 76, 0, 74, 0,
        76, 78, 79, 81, 83, 0, 79, 76, 78, 0, 74, 0, 71, 0, 67, 0,
    ]
    village_bass = [
        43, 43, 0, 50, 43, 0, 47, 50, 45, 45, 0, 52, 47, 0, 50, 0,
        43, 43, 0, 50, 48, 0, 52, 48, 50, 50, 0, 45, 47, 0, 50, 0,
    ]
    village_chords = [
        (55, 59, 62), (57, 61, 64), (59, 62, 66), (55, 59, 62),
        (55, 59, 62), (60, 64, 67), (57, 61, 64), (59, 62, 66),
    ]
    village_drums = [1, 0, 3, 1, 0, 2, 3, 1]
    _write_wav(
        music_dir / "hidden_village_theme.wav",
        _render_track(112.0, village_melody, village_bass, village_chords, village_drums, lead_duty=0.38, lead_vol=0.14, bass_vol=0.17, arp_vol=0.16),
    )

    # 14. Level 12: Level Editor — Mysterious Cosmic Glitch-Boss & Blueprint Synth Theme (128 BPM, E-minor cyber-arcane!)
    editor_melody = [
        64, 0, 67, 71, 76, 0, 75, 71, 72, 0, 71, 67, 66, 0, 67, 0,
        64, 0, 71, 76, 79, 0, 78, 76, 74, 0, 72, 71, 67, 0, 71, 0,
        83, 0, 81, 79, 76, 0, 72, 76, 78, 0, 76, 74, 71, 0, 67, 0,
        72, 74, 76, 79, 83, 0, 78, 75, 76, 0, 71, 0, 64, 0, 0, 0,
    ]
    editor_bass = [
        40, 40, 0, 47, 40, 0, 43, 47, 48, 48, 0, 43, 47, 0, 42, 0,
        40, 40, 0, 47, 45, 0, 52, 47, 48, 48, 0, 45, 47, 0, 42, 47,
    ]
    editor_chords = [
        (52, 55, 59), (48, 52, 55), (50, 54, 57), (51, 54, 59),
        (52, 55, 59), (55, 59, 62), (48, 52, 55), (51, 54, 59),
    ]
    editor_drums = [1, 0, 3, 2, 1, 3, 2, 0]
    _write_wav(
        music_dir / "level_editor_theme.wav",
        _render_track(128.0, editor_melody, editor_bass, editor_chords, editor_drums, lead_duty=0.22, lead_vol=0.14, bass_vol=0.19, arp_vol=0.16),
    )

    # 15. Level 13: Throne Room (Mourgarth Boss) — Intense Gothic-Techno Final Overlord Theme (142 BPM, C-minor/Phrygian!)
    throne_melody = [
        72, 0, 75, 74, 72, 0, 71, 67, 68, 0, 72, 74, 75, 0, 74, 71,
        72, 0, 79, 77, 75, 0, 74, 72, 71, 0, 68, 67, 71, 0, 74, 0,
        84, 0, 83, 79, 80, 0, 79, 75, 77, 0, 75, 74, 72, 0, 71, 67,
        72, 74, 75, 79, 84, 0, 83, 79, 75, 0, 74, 71, 72, 0, 0, 0,
    ]
    throne_bass = [
        36, 36, 48, 36, 39, 36, 43, 35, 36, 36, 44, 36, 43, 43, 35, 43,
        36, 36, 48, 36, 41, 41, 44, 41, 43, 43, 35, 38, 43, 35, 38, 43,
    ]
    throne_chords = [
        (48, 51, 55), (44, 48, 51), (41, 44, 48), (43, 47, 50),
        (48, 51, 55), (51, 55, 58), (44, 48, 51), (43, 47, 50),
    ]
    throne_drums = [1, 3, 2, 1, 1, 3, 2, 3]
    _write_wav(
        music_dir / "throne_room_theme.wav",
        _render_track(142.0, throne_melody, throne_bass, throne_chords, throne_drums, lead_duty=0.18, lead_vol=0.15, bass_vol=0.20, arp_vol=0.17),
    )

    # 16. Level 14: Moukgarth's Lair — Relentless 4-Weapon Boss Showdown & Shattered Vault Theme (148 BPM, D-minor!)
    lair_melody = [
        74, 0, 77, 76, 74, 0, 73, 69, 70, 0, 74, 77, 81, 0, 79, 77,
        76, 0, 74, 73, 74, 0, 69, 0, 70, 74, 77, 81, 86, 0, 85, 81,
        86, 0, 82, 81, 79, 0, 77, 76, 77, 0, 74, 73, 74, 0, 69, 0,
        74, 76, 77, 81, 86, 0, 85, 81, 77, 0, 76, 73, 74, 0, 0, 0,
    ]
    lair_bass = [
        38, 38, 50, 38, 41, 38, 45, 37, 38, 38, 46, 38, 45, 45, 37, 45,
        38, 38, 50, 38, 43, 43, 46, 43, 45, 45, 37, 40, 45, 37, 40, 45,
    ]
    lair_chords = [
        (50, 53, 57), (46, 50, 53), (43, 46, 50), (45, 49, 52),
        (50, 53, 57), (53, 57, 60), (46, 50, 53), (45, 49, 52),
    ]
    lair_drums = [1, 3, 2, 3, 1, 1, 2, 3]
    _write_wav(
        music_dir / "mourgarth_lair_theme.wav",
        _render_track(148.0, lair_melody, lair_bass, lair_chords, lair_drums, lead_duty=0.16, lead_vol=0.15, bass_vol=0.20, arp_vol=0.18),
    )

    # 17. Level 15: Communication Tower — Glitchy CRT Signal & Hologram Boss Theme (136 BPM, E-minor!)
    tower_melody = [
        76, 0, 79, 83, 82, 0, 79, 76, 74, 0, 76, 79, 81, 0, 79, 74,
        76, 0, 84, 83, 79, 0, 76, 74, 71, 0, 74, 76, 79, 0, 0, 0,
        88, 0, 86, 83, 84, 0, 83, 79, 81, 0, 79, 76, 74, 0, 71, 74,
        76, 79, 83, 88, 86, 0, 83, 82, 79, 0, 76, 74, 76, 0, 0, 0,
    ]
    tower_bass = [
        40, 40, 52, 40, 43, 40, 47, 39, 40, 40, 48, 40, 45, 45, 38, 45,
        40, 40, 52, 40, 43, 43, 47, 43, 47, 47, 39, 42, 47, 39, 42, 47,
    ]
    tower_chords = [
        (52, 55, 59), (48, 52, 55), (50, 54, 57), (47, 50, 54),
        (52, 55, 59), (55, 59, 62), (48, 52, 55), (47, 51, 54),
    ]
    tower_drums = [1, 3, 2, 0, 1, 3, 2, 3]
    _write_wav(
        music_dir / "communication_tower_theme.wav",
        _render_track(136.0, tower_melody, tower_bass, tower_chords, tower_drums, lead_duty=0.14, lead_vol=0.14, bass_vol=0.19, arp_vol=0.18),
    )

    # 18. Level 16: Fuel Mine — Mysterious Crystalline Cavern & Scorpion Boss Theme (118 BPM, F#-minor!)
    mine_melody = [
        78, 0, 81, 85, 83, 0, 81, 78, 76, 0, 78, 81, 83, 0, 81, 76,
        78, 0, 86, 85, 81, 0, 78, 76, 73, 0, 76, 78, 81, 0, 0, 0,
        90, 0, 88, 85, 86, 0, 85, 81, 83, 0, 81, 78, 76, 0, 73, 76,
        78, 81, 85, 90, 88, 0, 85, 84, 81, 0, 78, 76, 78, 0, 0, 0,
    ]
    mine_bass = [
        42, 42, 54, 42, 45, 42, 49, 41, 42, 42, 50, 42, 47, 47, 40, 47,
        42, 42, 54, 42, 45, 45, 49, 45, 49, 49, 41, 44, 49, 41, 44, 49,
    ]
    mine_chords = [
        (54, 57, 61), (50, 54, 57), (52, 56, 59), (49, 52, 56),
        (54, 57, 61), (57, 61, 64), (50, 54, 57), (49, 53, 56),
    ]
    mine_drums = [1, 0, 2, 0, 1, 3, 2, 0]
    _write_wav(
        music_dir / "fuel_mine_theme.wav",
        _render_track(118.0, mine_melody, mine_bass, mine_chords, mine_drums, lead_duty=0.25, lead_vol=0.14, bass_vol=0.18, arp_vol=0.17),
    )

    # 19. Level 17: The Edge of the Map — High-Seas Scrap Island & Trash Monster Mechanical Groove (126 BPM, A-minor/Mixolydian!)
    junk_melody = [
        69, 0, 72, 76, 79, 0, 76, 74, 72, 0, 74, 76, 72, 0, 69, 0,
        69, 0, 76, 79, 81, 0, 79, 76, 74, 0, 72, 71, 69, 0, 67, 0,
        81, 0, 79, 76, 77, 0, 76, 74, 76, 0, 74, 72, 71, 0, 72, 74,
        76, 79, 81, 84, 81, 0, 79, 76, 74, 0, 72, 71, 69, 0, 0, 0,
    ]
    junk_bass = [
        45, 45, 0, 52, 43, 43, 0, 50, 41, 41, 0, 48, 40, 40, 47, 43,
        45, 45, 52, 45, 48, 48, 55, 48, 43, 43, 50, 43, 40, 44, 47, 45,
    ]
    junk_chords = [
        (57, 60, 64), (55, 59, 62), (53, 57, 60), (52, 56, 59),
        (57, 60, 64), (60, 64, 67), (55, 59, 62), (52, 56, 59),
    ]
    junk_drums = [1, 0, 2, 1, 1, 3, 2, 3]
    _write_wav(
        music_dir / "junk_island_theme.wav",
        _render_track(126.0, junk_melody, junk_bass, junk_chords, junk_drums, lead_duty=0.22, lead_vol=0.14, bass_vol=0.20, arp_vol=0.16),
    )

    # 20. Level 18: Petersburg — Atmospheric Saint Petersburg Post-Punk / Indie-Rock 16-bit Theme (122 BPM, E-minor!)
    spb_melody = [
        76, 0, 79, 78, 76, 0, 74, 71, 72, 0, 76, 74, 71, 0, 0, 0,
        76, 0, 79, 81, 79, 0, 78, 76, 74, 0, 76, 74, 71, 0, 67, 0,
        83, 0, 81, 79, 76, 0, 79, 78, 76, 0, 74, 72, 71, 0, 69, 71,
        72, 0, 74, 76, 78, 0, 76, 74, 71, 0, 67, 69, 64, 0, 0, 0,
    ]
    spb_bass = [
        40, 40, 40, 47, 40, 40, 47, 43, 48, 48, 48, 43, 47, 47, 42, 47,
        40, 40, 40, 47, 43, 43, 47, 43, 45, 45, 48, 45, 47, 47, 42, 45,
    ]
    spb_chords = [
        (52, 55, 59), (52, 55, 59), (48, 52, 55), (47, 50, 54),
        (52, 55, 59), (55, 59, 62), (45, 48, 52), (47, 51, 54),
    ]
    spb_drums = [1, 0, 2, 0, 1, 0, 2, 3]
    _write_wav(
        music_dir / "petersburg_theme.wav",
        _render_track(122.0, spb_melody, spb_bass, spb_chords, spb_drums, lead_duty=0.28, lead_vol=0.14, bass_vol=0.22, arp_vol=0.15),
    )

    # 19. Level 19 Comeback Morgarth — Dramatic nocturnal D-minor boss return theme (134 BPM)!
    cb_melody = [
        62, 0, 65, 69, 70, 0, 69, 65, 64, 0, 67, 69, 65, 0, 64, 61,
        62, 0, 69, 74, 73, 0, 70, 69, 67, 65, 64, 62, 61, 0, 64, 0,
    ]
    cb_bass = [
        38, 38, 45, 38, 46, 46, 45, 43, 40, 40, 45, 40, 38, 41, 40, 37,
        38, 38, 45, 50, 49, 49, 46, 45, 43, 41, 40, 38, 37, 37, 45, 37,
    ]
    cb_chords = [
        (50, 53, 57), (46, 50, 53), (45, 49, 52), (50, 53, 57),
        (50, 53, 57), (49, 52, 55), (46, 50, 53), (45, 49, 52),
    ]
    cb_drums = [1, 3, 2, 1, 1, 3, 2, 3]
    _write_wav(
        music_dir / "comeback_morgarth_theme.wav",
        _render_track(134.0, cb_melody, cb_bass, cb_chords, cb_drums, lead_duty=0.25, lead_vol=0.16, bass_vol=0.24, arp_vol=0.16),
    )

    # 20. Level 20 Mothership — Soaring high-altitude sci-fi battleship theme (138 BPM, C minor / heroic synth!)
    ms_melody = [
        60, 0, 67, 72, 70, 67, 63, 67, 65, 0, 68, 72, 74, 0, 72, 70,
        72, 0, 75, 79, 77, 75, 74, 72, 70, 67, 68, 70, 72, 0, 67, 0,
    ]
    ms_bass = [
        36, 36, 43, 36, 39, 39, 43, 39, 41, 41, 48, 41, 43, 43, 46, 43,
        36, 36, 43, 48, 46, 46, 43, 41, 39, 39, 41, 43, 36, 36, 43, 36,
    ]
    ms_chords = [
        (48, 51, 55), (51, 55, 58), (53, 56, 60), (55, 58, 62),
        (48, 51, 55), (53, 56, 60), (51, 55, 58), (48, 55, 60),
    ]
    ms_drums = [1, 3, 2, 1, 1, 2, 3, 2]
    _write_wav(
        music_dir / "mothership_theme.wav",
        _render_track(138.0, ms_melody, ms_bass, ms_chords, ms_drums, lead_duty=0.30, lead_vol=0.15, bass_vol=0.23, arp_vol=0.16),
    )

    # 21. Level 21: 4K Filhdor — Noble, uplifting medieval crystal-town theme (D major / Mixolydian, bright & stately!)
    fil_melody = [
        62, 0, 66, 69, 74, 0, 73, 69, 71, 69, 66, 64, 66, 0, 62, 0,
        67, 0, 71, 74, 76, 0, 74, 73, 74, 71, 69, 66, 69, 0, 66, 0,
    ]
    fil_bass = [
        38, 38, 45, 38, 43, 43, 47, 43, 45, 45, 49, 45, 38, 38, 45, 38,
        43, 43, 50, 43, 45, 45, 52, 45, 47, 47, 45, 43, 38, 38, 45, 38,
    ]
    fil_chords = [
        (50, 54, 57), (55, 59, 62), (57, 61, 64), (50, 54, 57),
        (55, 59, 62), (57, 61, 64), (59, 62, 66), (50, 57, 62),
    ]
    fil_drums = [1, 0, 3, 0, 2, 0, 3, 1]
    _write_wav(
        music_dir / "filhdor_theme.wav",
        _render_track(124.0, fil_melody, fil_bass, fil_chords, fil_drums, lead_duty=0.25, lead_vol=0.16, bass_vol=0.20, arp_vol=0.18),
    )

    # 22. Level 22: The Ruins — Ancient mystical & ominous F# minor / Phrygian rock-temple battle theme (130 BPM)!
    ruins_melody = [
        66, 0, 67, 70, 73, 0, 70, 67, 66, 0, 64, 66, 67, 0, 66, 61,
        66, 0, 73, 76, 75, 0, 73, 70, 73, 70, 67, 66, 64, 0, 66, 0,
    ]
    ruins_bass = [
        42, 42, 49, 42, 43, 43, 49, 43, 42, 42, 40, 42, 43, 43, 42, 37,
        42, 42, 49, 54, 51, 51, 49, 46, 49, 46, 43, 42, 40, 40, 42, 42,
    ]
    ruins_chords = [
        (54, 57, 61), (55, 58, 62), (54, 57, 61), (52, 56, 59),
        (54, 57, 61), (59, 62, 66), (55, 58, 62), (54, 61, 66),
    ]
    ruins_drums = [1, 3, 2, 1, 1, 3, 2, 2]
    _write_wav(
        music_dir / "ruins_theme.wav",
        _render_track(130.0, ruins_melody, ruins_bass, ruins_chords, ruins_drums, lead_duty=0.28, lead_vol=0.16, bass_vol=0.24, arp_vol=0.16),
    )

    # 23. Level 23: Salamander's Palace — Fierce Gothic-Tech Boss Duel in E minor (136 BPM, menacing & royal!)
    spal_melody = [
        64, 0, 67, 71, 72, 0, 71, 67, 66, 0, 69, 71, 67, 0, 66, 63,
        64, 0, 71, 76, 75, 0, 72, 71, 69, 67, 66, 64, 63, 0, 67, 0,
    ]
    spal_bass = [
        40, 40, 47, 40, 48, 48, 47, 45, 42, 42, 47, 42, 40, 43, 42, 39,
        40, 40, 47, 52, 51, 51, 48, 47, 45, 43, 42, 40, 39, 39, 47, 39,
    ]
    spal_chords = [
        (52, 55, 59), (48, 52, 55), (47, 51, 54), (52, 55, 59),
        (52, 55, 59), (51, 54, 57), (48, 52, 55), (47, 51, 54),
    ]
    spal_drums = [1, 3, 2, 1, 1, 2, 3, 2]
    _write_wav(
        music_dir / "salamander_palace_theme.wav",
        _render_track(136.0, spal_melody, spal_bass, spal_chords, spal_drums, lead_duty=0.25, lead_vol=0.17, bass_vol=0.24, arp_vol=0.16),
    )

    # 24. Level 24: Showdown — Colossal heroic-tragic courtyard siege theme in C minor (142 BPM, pounding drums!)
    sd_melody = [
        60, 0, 67, 68, 70, 0, 68, 67, 65, 0, 67, 72, 74, 0, 72, 70,
        72, 0, 75, 79, 77, 0, 75, 74, 72, 70, 68, 67, 65, 0, 67, 0,
    ]
    sd_bass = [
        36, 36, 43, 36, 39, 39, 43, 39, 41, 41, 48, 41, 43, 43, 46, 43,
        36, 36, 43, 48, 46, 46, 43, 41, 39, 39, 41, 43, 36, 36, 43, 36,
    ]
    sd_chords = [
        (48, 51, 55), (51, 55, 58), (53, 56, 60), (55, 58, 62),
        (48, 51, 55), (53, 56, 60), (51, 55, 58), (55, 59, 62),
    ]
    sd_drums = [1, 3, 2, 1, 1, 2, 3, 2]
    _write_wav(
        music_dir / "showdown_theme.wav",
        _render_track(142.0, sd_melody, sd_bass, sd_chords, sd_drums, lead_duty=0.25, lead_vol=0.17, bass_vol=0.25, arp_vol=0.17),
    )

    # 25. Level 25: Final — Grand 16-bit Finale in Overcast Night Petersburg (D harmonic minor, 148 BPM, epic & tragic!)
    fin_melody = [
        62, 0, 69, 70, 74, 0, 73, 69, 70, 0, 69, 67, 65, 67, 69, 0,
        74, 0, 77, 81, 79, 77, 76, 74, 73, 0, 76, 79, 81, 0, 74, 0,
    ]
    fin_bass = [
        38, 38, 45, 38, 46, 46, 45, 43, 41, 41, 45, 41, 43, 43, 45, 37,
        38, 38, 45, 50, 46, 46, 45, 43, 45, 45, 49, 45, 38, 38, 45, 38,
    ]
    fin_chords = [
        (50, 53, 57), (46, 50, 53), (45, 49, 52), (50, 53, 57),
        (50, 53, 57), (53, 57, 60), (46, 50, 53), (45, 49, 52),
    ]
    fin_drums = [1, 3, 2, 1, 1, 2, 3, 2]
    _write_wav(
        music_dir / "final_theme.wav",
        _render_track(148.0, fin_melody, fin_bass, fin_chords, fin_drums, lead_duty=0.25, lead_vol=0.18, bass_vol=0.26, arp_vol=0.18),
    )
