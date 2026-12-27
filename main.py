from typing import Any
import asyncio
import sys

# pyrefly: ignore[missing-import]
import pygame

# pyrefly: ignore[missing-import]
import js
import random
import time
import array
import math

# pyrefly: ignore[missing-import]
from pyscript import window
import json

async def main():
    SCREEN_WIDTH, SCREEN_HEIGHT = 1280, 720
    pygame.mixer.pre_init(44100, -16, 1, 2048)
    pygame.init()
    pygame.mixer.set_num_channels(32)
    laneChannels = [pygame.mixer.Channel(i) for i in range(8)]
    bassChannel = pygame.mixer.Channel(8)
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

    pygame.display.set_caption("Rhythm Game")

    def generateNote(targetTime):
        return {
            "time": targetTime,
            "hit": False,
            "lane": random.randint(0, 3),
            "missed": False,
        }

    def createPianoNote(frequency, duration=1.0, sampleRate=44100, sustain=False, instrument="piano"):
        samples = array.array("h")
        totalSamples = int(duration * sampleRate)
        for i in range(totalSamples):
            t = i / sampleRate
            phase = 2 * math.pi * frequency * t

            if instrument == "chiptune":
                # Crisp 8-bit NES square wave
                wave = 1.0 if math.sin(phase) >= 0 else -1.0
                decay = math.exp(-1.5 * t) if not sustain else 1.0
                volume = 9000

            elif instrument == "guitar":
                # Bright, crunchy sawtooth + overtone pluck
                saw = 2.0 * ((frequency * t) % 1.0) - 1.0
                overtone = 0.5 * math.sin(2 * phase)
                wave = (saw + overtone) / 1.5
                decay = math.exp(-4.5 * t) if not sustain else math.exp(-0.8 * t)
                volume = 12000

            elif instrument == "flute":
                # Breath-like blend with gentle vibrato and soft fade-in
                vibrato = math.sin(2 * math.pi * 5.5 * t) * 0.004 * frequency
                breathPhase = 2 * math.pi * (frequency + vibrato) * t
                wave = 0.8 * math.sin(breathPhase) + 0.2 * math.sin(2 * breathPhase)
                attack = min(1.0, t / 0.08)
                decay = attack * (math.exp(-1.2 * t) if not sustain else 1.0)
                volume = 16000

            elif instrument == "organ":
                # Classic drawbar organ (fundamental + octave + fifth)
                wave = (
                    0.5 * math.sin(phase) +
                    0.3 * math.sin(2 * phase) +
                    0.2 * math.sin(3 * phase)
                )
                decay = 1.0 if sustain else (1.0 if t < duration * 0.85 else math.exp(-15 * (t - duration * 0.85)))
                volume = 14000

            else:
                # Default "piano" (enhanced with subtle 2nd harmonic warmth)
                wave = 0.8 * math.sin(phase) + 0.2 * math.sin(2 * phase)
                decay = math.exp(-3.5 * t) if not sustain else 1.0
                volume = 16000

            sampleValue = int(max(-32767, min(32767, wave * decay * volume)))
            samples.append(sampleValue)
        return pygame.mixer.Sound(buffer=samples)

    def createHitSound(duration=0.06, sampleRate=44100, hertz=800, style="click"):
        samples = array.array("h")
        for i in range(int(duration * sampleRate)):
            t = i / sampleRate
            if style == "blip":
                # Retro arcade square blip
                wave = (1.0 if math.sin(2 * math.pi * hertz * t) >= 0 else -1.0) * math.exp(-45 * t)
                volume = 9000
            elif style == "wood":
                # Hollow marimba/woodblock tap
                wave = (math.sin(2 * math.pi * hertz * t) + 0.5 * math.sin(2 * math.pi * (hertz * 2.5) * t)) * math.exp(-70 * t)
                volume = 14000
            else:
                # Original percussive hit sound
                wave = math.sin(2 * math.pi * hertz * t) * math.exp(-60 * t)
                volume = 16000
            samples.append(int(max(-32767, min(32767, wave * volume))))
        return pygame.mixer.Sound(buffer=samples)

    def createDrum(startFreq, endFreq, duration=0.2, sampleRate=44100, noise=0.0, punch=1.0):
        samples = array.array("h")
        total = int(duration * sampleRate)
        for i in range(total):
            t = i / sampleRate
            # Exponential pitch drop gives kicks and toms much heavier punch
            progress = (t / duration) ** punch
            freq = startFreq + (endFreq - startFreq) * progress
            tone = math.sin(2 * math.pi * freq * t)
            dirty = random.uniform(-1, 1) * noise
            env = math.exp(-20 * t)
            sampleValue = int(max(-32767, min(32767, (tone * (1 - noise) + dirty) * env * 14000)))
            samples.append(sampleValue)
        return pygame.mixer.Sound(buffer=samples)

    def getSetting(key):
        try:
            return window.localStorage.getItem(key)
        except Exception:
            return None

    def setSetting(key, value):
        try:
            window.localStorage.setItem(key, str(value))
        except Exception:
            pass

    kickSound = createDrum(150, 40, duration=0.18, noise=0.05)
    snareSound = createDrum(220, 120, duration=0.11, noise=0.65)
    bassNotes = [
        createPianoNote(130.81, duration=0.35),  # C3
        createPianoNote(146.83, duration=0.35),  # D3
        createPianoNote(196.00, duration=0.35),  # G3
        createPianoNote(164.81, duration=0.35),  # E3
    ]
    hitSound = createHitSound()
    hitSoundBack = createHitSound(hertz=1200)
    defaultFreqs = [
        261.63,  # C4
        293.66,  # D4
        329.63,  # E4
        349.23,  # F4
        392.00,  # G4
        440.00,  # A4
        493.88,  # B4
        523.25,  # C5
    ]
    defaultShort = [createPianoNote(f) for f in defaultFreqs]
    defaultLong = [createPianoNote(f, sustain=True) for f in defaultFreqs]
    defaultBass = bassNotes[:]
    def makeSongSounds(freqs, instrument="piano"):
        return (
            [createPianoNote(f, instrument=instrument) for f in freqs],
            [createPianoNote(f, sustain=True, instrument=instrument) for f in freqs],
        )

    INSTRUMENT_SOUNDS = {
        inst: makeSongSounds(defaultFreqs, instrument=inst) for inst in ["piano", "chiptune", "guitar", "flute", "organ"]
    }


    korobeinikiShort, korobeinikiLong = makeSongSounds(
        [
            220.00,  # 0 (A): A3
            246.94,  # 1 (S): B3
            261.63,  # 2 (D): C4
            293.66,  # 3 (F): D4
            329.63,  # 4 (J): E4
            349.23,  # 5 (K): F4
            415.30,  # 6 (L): G#4
            440.00,  # 7 (;): A4
        ],
        instrument = "chiptune",
    )

    mountainShort, mountainLong = makeSongSounds(
        [
            110.00,  # 0 (A): A2
            123.47,  # 1 (S): B2
            130.81,  # 2 (D): C3
            146.83,  # 3 (F): D3
            155.56,  # 4 (J): D#3
            164.81,  # 5 (K): E3
            174.61,  # 6 (L): F3
            220.00,  # 7 (;): A3
        ]
    )
    rushEShort, rushELong = makeSongSounds(
        [
            329.63,  # 0 (A): E4
            349.23,  # 1 (S): F4
            415.30,  # 2 (D): G#4
            440.00,  # 3 (F): A4
            493.88,  # 4 (J): B4
            523.25,  # 5 (K): C5
            587.33,  # 6 (L): D5
            659.25,  # 7 (;): E5
        ]
    )
    piratesCarribbeanShort, piratesCarribbeanLong = makeSongSounds(
        [
            110.00,  # 0 (A): A2 (low pickup note)
            146.83,  # 1 (S): D3
            174.61,  # 2 (D): F3
            196.00,  # 3 (F): G3
            220.00,  # 4 (J): A3
            233.08,  # 5 (K): A#3
            261.63,  # 6 (L): C4
            293.66,  # 7 (;): D4
        ]
    )


    SONGS = [
        {
            "title": "Fast Paced",
            "bpm": 60,
            "notes": [
                # Full 8-lane ascending & descending run (C4 -> C5 -> C4)
                (0, 0, 0),
                (0.5, 1, 0),
                (1, 2, 0),
                (1.5, 3, 0),
                (2, 4, 0),
                (2.5, 5, 0),
                (3, 6, 0),
                (3.5, 7, 0),
                (4, 6, 0),
                (4.5, 5, 0),
                (5, 4, 0),
                (5.5, 3, 0),
                (6, 2, 0),
                (6.5, 1, 0),
                (7, 0, 0),
                (7.5, 4, 0),
                # Two-hand chords & octaves
                (8, 0, 0),
                (8, 4, 0),
                (9, 1, 0),
                (9, 5, 0),
                (10, 2, 0),
                (10, 6, 0),
                (11, 3, 0),
                (11, 7, 0),
                (12, 0, 0),
                (12.5, 2, 0),
                (13, 4, 0),
                (13.5, 7, 0),
                (14, 0, 1.5),
                (14, 7, 1.5),
            ],
            "laneSounds": defaultShort,
            "holdSounds": defaultLong,
            "bassNotes": defaultBass,
            "beatsPerBass": 1,
        },
        {
            "title": "Rush",
            "bpm": 136,
            "notes": [
                # Driving 16th-note pulse across left & right hands
                (0, 0, 0),
                (0.25, 0, 0),
                (0.5, 0, 0),
                (0.75, 0, 0),
                (1, 4, 0.75),
                (2, 2, 0),
                (2.25, 2, 0),
                (2.5, 2, 0),
                (2.75, 2, 0),
                (3, 6, 0.75),
                (4, 3, 0),
                (4.25, 3, 0),
                (4.5, 3, 0),
                (4.75, 3, 0),
                (5, 7, 0.75),
                (6, 5, 0),
                (6.5, 4, 0),
                (7, 0, 1),
                # Second phrase with wide 8-lane chords & cascades
                (8, 0, 0),
                (8, 4, 0),
                (8.5, 2, 0),
                (9, 4, 0),
                (9.5, 7, 0),
                (10, 1, 0),
                (10, 5, 0),
                (10.5, 3, 0),
                (11, 5, 0),
                (11.5, 6, 0),
                (12, 7, 0),
                (12.25, 6, 0),
                (12.5, 5, 0),
                (12.75, 4, 0),
                (13, 3, 0),
                (13.25, 2, 0),
                (13.5, 1, 0),
                (13.75, 0, 0),
                (14, 0, 1.5),
                (14, 4, 1.5),
                (14, 7, 1.5),
            ],
            "laneSounds": defaultShort,
            "holdSounds": defaultLong,
            "bassNotes": defaultBass,
            "beatsPerBass": 1,
        },{
            "title": "Korobeiniki",
            "bpm": 150,
            "notes": [
                # --- A SECTION (Bars 1-8: First Pass) ---
                # Part 1 (Bars 1-4)
                (0.0, 4, 0), (1.0, 1, 0), (1.5, 2, 0), (2.0, 3, 0), (3.0, 2, 0), (3.5, 1, 0),
                (4.0, 0, 0), (5.0, 0, 0), (5.5, 2, 0), (6.0, 4, 0), (7.0, 3, 0), (7.5, 2, 0),
                (8.0, 1, 0.75), (9.5, 2, 0), (10.0, 3, 0), (11.0, 4, 0),
                (12.0, 2, 0), (13.0, 0, 0), (14.0, 0, 1.5),
                # Part 2 (Bars 5-8 — added E4 pickup on 16.0)
                (16.0, 4, 0), (16.5, 3, 0.75), (18.0, 5, 0), (19.0, 7, 0), (20.0, 6, 0), (20.5, 5, 0),
                (21.0, 4, 0.75), (22.5, 2, 0), (23.0, 4, 0), (24.0, 3, 0), (24.5, 2, 0),
                (25.0, 1, 0), (26.0, 1, 0), (26.5, 2, 0), (27.0, 3, 0),
                (28.0, 4, 0), (29.0, 2, 0), (30.0, 0, 0), (31.0, 0, 0.75),

                # --- A SECTION REPEAT (Bars 9-16: Second Pass) ---
                # Part 1 (Bars 9-12)
                (32.0, 4, 0), (33.0, 1, 0), (33.5, 2, 0), (34.0, 3, 0), (35.0, 2, 0), (35.5, 1, 0),
                (36.0, 0, 0), (37.0, 0, 0), (37.5, 2, 0), (38.0, 4, 0), (39.0, 3, 0), (39.5, 2, 0),
                (40.0, 1, 0.75), (41.5, 2, 0), (42.0, 3, 0), (43.0, 4, 0),
                (44.0, 2, 0), (45.0, 0, 0), (46.0, 0, 1.5),
                # Part 2 (Bars 13-16 — added E4 pickup on 48.0)
                (48.0, 4, 0), (48.5, 3, 0.75), (50.0, 5, 0), (51.0, 7, 0), (52.0, 6, 0), (52.5, 5, 0),
                (53.0, 4, 0.75), (54.5, 2, 0), (55.0, 4, 0), (56.0, 3, 0), (56.5, 2, 0),
                (57.0, 1, 0), (58.0, 1, 0), (58.5, 2, 0), (59.0, 3, 0),
                (60.0, 4, 0), (61.0, 2, 0), (62.0, 0, 0), (63.0, 0, 0.75),

                # --- B SECTION BRIDGE (Bars 17-20: Half-note section) ---
                (64.0, 4, 1.5), (66.0, 2, 1.5), (68.0, 3, 1.5), (70.0, 1, 1.5),
                (72.0, 2, 1.5), (74.0, 0, 1.5), (76.0, 6, 1.5), (78.0, 1, 1.5),

                # --- A' RESOLUTION (Bars 21-24 — added E4 pickup on 80.0) ---
                (80.0, 4, 0), (80.5, 3, 0.75), (82.0, 5, 0), (83.0, 7, 0), (84.0, 6, 0), (84.5, 5, 0),
                (85.0, 4, 0.75), (86.5, 2, 0), (87.0, 4, 0), (88.0, 3, 0), (88.5, 2, 0),
                (89.0, 1, 0), (90.0, 1, 0), (90.5, 2, 0), (91.0, 3, 0),
                (92.0, 4, 0), (93.0, 2, 0), (94.0, 0, 0), (95.0, 0, 0.75),
            ],
            "laneSounds": korobeinikiShort,
            "holdSounds": korobeinikiLong,
            "bassNotes": [
                createPianoNote(110.00, duration=0.35),  # A2
                createPianoNote(82.41, duration=0.35),   # E2
            ],
            "beatsPerBass": 1,
        },{
            "title": "Chill",
            "bpm": 96,
            "notes": [
                # Syncopated lo-fi chords & melody across all 8 keys
                (0, 0, 0.75),
                (0, 2, 0.75),
                (1, 4, 0),
                (1.5, 6, 0),
                (2, 7, 0.75),
                (3, 5, 0),
                (4, 1, 0),
                (4, 3, 0),
                (5, 5, 0),
                (5.5, 4, 0),
                (6, 2, 1.5),
                (6, 6, 1.5),
                (8, 3, 0.75),
                (9, 5, 0),
                (9.5, 6, 0),
                (10, 7, 0.75),
                (11, 4, 0),
                (12, 0, 0),
                (12, 4, 0),
                (13, 2, 0),
                (13.5, 5, 0),
                (14, 0, 1.5),
                (14, 7, 1.5),
            ],
            "laneSounds": defaultShort,
            "holdSounds": defaultLong,
            "bassNotes": defaultBass,
            "beatsPerBass": 1,
        },
        {
            "title": "Ode to Joy",
            "bpm": 124,
            "notes": [
                # Bar 1-2: E E F G | G F E D (lanes 2, 3, 4)
                (0, 2, 0),
                (1, 2, 0),
                (2, 3, 0),
                (3, 4, 0),
                (4, 4, 0),
                (5, 3, 0),
                (6, 2, 0),
                (7, 1, 0),
                # Bar 3-4: C C D E | E D D (hold)
                (8, 0, 0),
                (9, 0, 0),
                (10, 1, 0),
                (11, 2, 0),
                (12, 2, 0.75),
                (13.5, 1, 0),
                (14, 1, 1.5),
                # Bar 5-6: E E F G | G F E D (with octave harmony on lane 7)
                (16, 2, 0),
                (16, 7, 0),
                (17, 2, 0),
                (18, 3, 0),
                (19, 4, 0),
                (20, 4, 0),
                (20, 7, 0),
                (21, 3, 0),
                (22, 2, 0),
                (23, 1, 0),
                # Bar 7-8: C C D E | D C C (hold with C4+C5 octave)
                (24, 0, 0),
                (25, 0, 0),
                (26, 1, 0),
                (27, 2, 0),
                (28, 1, 0.75),
                (29.5, 0, 0),
                (30, 0, 1.5),
                (30, 7, 1.5),
            ],
            "laneSounds": defaultShort,
            "holdSounds": defaultLong,
            "bassNotes": [
                createPianoNote(130.81, duration=0.4),  # C3
                createPianoNote(98.00, duration=0.4),  # G2
            ],
            "beatsPerBass": 1,
        },
        {
            "title": "Hall of the Mountain King",
            "bpm": 132,
            "notes": [
                # True chromatic melody: A B C D E C E | D# B D# | D Bb(B) D
                (0, 0, 0),
                (0.5, 1, 0),
                (1, 2, 0),
                (1.5, 3, 0),
                (2, 5, 0),
                (2.5, 2, 0),
                (3, 5, 0.75),
                (4, 4, 0),
                (4.5, 1, 0),
                (5, 4, 0.75),
                (6, 3, 0),
                (6.5, 1, 0),
                (7, 3, 0.75),
                # Second phrase climbing up to F3 & A3 (lanes 6 & 7)
                (8, 0, 0),
                (8.5, 1, 0),
                (9, 2, 0),
                (9.5, 3, 0),
                (10, 5, 0),
                (10.5, 2, 0),
                (11, 5, 0),
                (11.5, 6, 0),
                (12, 7, 0),
                (12.5, 5, 0),
                (13, 2, 0),
                (13.5, 5, 0),
                (14, 0, 1.5),
                (14, 7, 1.5),
            ],
            "laneSounds": mountainShort,
            "holdSounds": mountainLong,
            "bassNotes": [
                createPianoNote(55.00, duration=0.35),  # A1
                createPianoNote(82.41, duration=0.35),  # E2
            ],
            "beatsPerBass": 1,
        },
        {
            "title": "Rush E",
            "bpm": 140,
            "notes": [
                # 1. Iconic accelerating E4 (lane 0 = A)
                (0.0, 0, 0),
                (1.0, 0, 0),
                (1.5, 0, 0),
                (2.0, 0, 0),
                (2.25, 0, 0),
                (2.5, 0, 0),
                (2.75, 0, 0),
                (3.0, 0, 0),
                (3.125, 0, 0),
                (3.25, 0, 0),
                (3.375, 0, 0),
                (3.5, 0, 0),
                (3.625, 0, 0),
                (3.75, 0, 0),
                (3.875, 0, 0),
                # 2. Bar 1-2: E E E E | E E E E | E F E G#(D#) E | A4 C5
                (4.0, 0, 0),
                (4.25, 0, 0),
                (4.5, 0, 0),
                (4.75, 0, 0),
                (5.0, 0, 0),
                (5.25, 0, 0),
                (5.5, 0, 0),
                (5.75, 0, 0),
                (6.0, 0, 0),
                (6.25, 1, 0),
                (6.5, 0, 0),
                (6.75, 2, 0),
                (7.0, 0, 0),
                (7.5, 3, 0),
                (8.0, 5, 0.5),  # Climbs to A4 -> C5!
                # 3. Bar 3-4: D5 D5 D5 D5 | D5 C5 B4 D5 | C5 C5 C5 C5 | C5 B4 A4 C5
                (9.0, 6, 0),
                (9.25, 6, 0),
                (9.5, 6, 0),
                (9.75, 6, 0),
                (10.0, 6, 0),
                (10.25, 5, 0),
                (10.5, 4, 0),
                (10.75, 6, 0),
                (11.0, 5, 0),
                (11.25, 5, 0),
                (11.5, 5, 0),
                (11.75, 5, 0),
                (12.0, 5, 0),
                (12.25, 4, 0),
                (12.5, 3, 0),
                (12.75, 5, 0),
                # 4. Bar 5-6: B4 B4 B4 B4 | A4 B4 G#4 E4 -> Resolve on A4
                (13.0, 4, 0),
                (13.25, 4, 0),
                (13.5, 4, 0),
                (13.75, 4, 0),
                (14.0, 3, 0),
                (14.25, 4, 0),
                (14.5, 2, 0),
                (14.75, 0, 0),
                (15.0, 3, 1.5),
                (15.0, 5, 1.5),
                (15.0, 7, 1.5),  # A-minor chord (A4-C5-E5)
            ],
            "laneSounds": rushEShort,
            "holdSounds": rushELong,
            "bassNotes": [
                createPianoNote(110.00, duration=0.35),  # A2
                createPianoNote(82.41, duration=0.35),  # E2
            ],
            "beatsPerBass": 1,
        },{
            "title": "He's a Pirate",
            "bpm": 180,
            "notes": [
                # Intro Ostinato: D3 D3 D3 D3 | D3 D3 D3 D3
                (0.0, 1, 0), (1.0, 1, 0), (1.5, 1, 0),
                (2.0, 1, 0), (3.0, 1, 0), (3.5, 1, 0),
                (4.0, 1, 0), (5.0, 1, 0), (5.5, 1, 0),
                (6.0, 1, 0), (7.0, 0, 0), (7.5, 1, 0),  # Pickup: A2 D3

                # Phrase 1: F3 F3 G3 | A3 A3 A#3 | A3 G3 A3 D3
                (8.0, 2, 0), (9.0, 2, 0), (9.5, 3, 0),
                (10.0, 4, 0), (11.0, 4, 0), (11.5, 5, 0),
                (12.0, 4, 0), (13.0, 3, 0), (13.5, 4, 0),
                (14.0, 1, 1.0), (15.0, 1, 0), (15.5, 2, 0),  # Pickup: D3 F3

                # Phrase 2: G3 G3 A3 | A#3 A#3 A3 | G3 A3 D3
                (16.0, 3, 0), (17.0, 3, 0), (17.5, 4, 0),
                (18.0, 5, 0), (19.0, 5, 0), (19.5, 4, 0),
                (20.0, 3, 0), (21.0, 4, 0), (21.5, 1, 0),
                (22.0, 1, 1.0), (23.0, 1, 0), (23.5, 2, 0),  # Pickup: D3 F3

                # Phrase 3 (High Climax): G3 G3 A#3 | C4 D4 D4 | D4 C4 A#3 | C4 A3 D3
                (24.0, 3, 0), (25.0, 3, 0), (25.5, 5, 0),
                (26.0, 6, 0), (27.0, 7, 0), (27.5, 7, 0),
                (28.0, 7, 0), (29.0, 6, 0), (29.5, 5, 0),
                (30.0, 6, 0), (30.5, 4, 0), (31.0, 1, 1.5),
            ],
            "laneSounds": piratesCarribbeanShort,
            "holdSounds": piratesCarribbeanLong,
            "bassNotes": [
                createPianoNote(73.42, duration=0.35),   # D2
                createPianoNote(55.00, duration=0.35),   # A1
            ],
            "beatsPerBass": 2.0,
        }
    ]
    savedSongs = json.loads(getSetting("customSongs") or "[]")
    for s in savedSongs:
        sShort, sLong = makeSongSounds(s.get("freqs", defaultFreqs), instrument=s.get("instrument", "piano"))
        SONGS.append({
            "title": s["title"],
            "bpm": s["bpm"],
            "notes": [tuple(n) for n in s["notes"]],
            "laneSounds": sShort,
            "holdSounds": sLong,
            "bassNotes": defaultBass,
            "beatsPerBass": s.get("beatsPerBass", 1),
            "custom": True,
        })

    LANE_CONFIG = [
        {"key": pygame.K_a, "label": "A", "color": (255, 80, 120)},
        {"key": pygame.K_s, "label": "S", "color": (255, 150, 80)},
        {"key": pygame.K_d, "label": "D", "color": (255, 220, 80)},
        {"key": pygame.K_f, "label": "F", "color": (100, 255, 140)},
        {"key": pygame.K_j, "label": "J", "color": (80, 200, 255)},
        {"key": pygame.K_k, "label": "K", "color": (120, 140, 255)},
        {"key": pygame.K_l, "label": "L", "color": (200, 120, 255)},
        {"key": pygame.K_SEMICOLON, "label": ";", "color": (255, 120, 200)},
    ]
    NUM_LANES = len(LANE_CONFIG)
    KEYS = {lane["key"]: i for i, lane in enumerate(LANE_CONFIG)}
    NOTES_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    def midiToFreq(midi):
        return round(440.0 * (2 ** ((midi - 69) / 12)), 2)
    def midiToName(midi):
        return f"{NOTES_NAMES[midi % 12]}{(midi // 12) - 1}"
    selectedSong = 0
    selectedSetting = 0
    autoplay = False
    songRate = 1.0
    offsetMs = int(getSetting("offsetMs") or 0)


    quitToMenu = False
    restartSong = False
    while True:
        # notes = [generateNote(i * 500 + 2000) for i in range(20)]

        # GAME CONSTANTS
        yHitValue = SCREEN_HEIGHT - 150
        LANE_WIDTH = SCREEN_WIDTH // NUM_LANES
        xDividers = [LANE_WIDTH * i for i in range(1, NUM_LANES)]
        font = pygame.font.Font("JetBrainsMono.ttf", 48)
        hudFont = pygame.font.Font("JetBrainsMono.ttf", 28)

        GOOD_HIT_WINDOW = 150
        PERFECT_HIT_WINDOW = 100
        good = 0
        perfect = 0
        missed = 0
        combo = 0
        score = 0
        maxCombo = 0
        multiplier = 1.0
        hp = 50.0
        laneFeedback = [-1000] * NUM_LANES
        judgment = ""
        timingText = ""
        timingColor = (200, 200, 200)
        judgmentColor = (255, 255, 255)
        judgmentTime = -1000
        quitToMenu = False
        waiting = not restartSong
        restartSong = False
        SCROLL_SPEED = 0.25
        pygame.key.set_repeat(360, 65)
        while waiting:
            screen.fill((0, 0, 0))
            title = font.render("Rhythm Game", True, (255, 255, 255))
            screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 80))
            startText = hudFont.render("Press Enter to Start", True, (255, 255, 255))
            screen.blit(startText, (SCREEN_WIDTH // 2 - startText.get_width() // 2, 140))


            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    if selectedSetting == 5:
                        calStart = pygame.time.get_ticks()
                        nextClick = 500
                        diffs = []
                        calibrating = True
                        while calibrating:
                            calTime = pygame.time.get_ticks() - calStart
                            if calTime >= nextClick and nextClick <= 4000:
                                hitSound.play()
                                nextClick += 500
                            screen.fill((0, 0, 0))
                            cTitle = font.render(
                                "Audio Calibration", True, (255, 255, 255)
                            )
                            cSub = hudFont.render(
                                f"Press SPACE on beep ({len(diffs)}/8)",
                                True,
                                (255, 255, 255),
                            )
                            screen.blit(
                                cTitle,
                                (
                                    SCREEN_WIDTH // 2 - cTitle.get_width() // 2,
                                    SCREEN_HEIGHT // 2 - cTitle.get_height() // 2,
                                ),
                            )
                            screen.blit(
                                cSub,
                                (
                                    SCREEN_WIDTH // 2 - cSub.get_width() // 2,
                                    SCREEN_HEIGHT // 2 + cTitle.get_height() // 2 + 10,
                                ),
                            )
                            pygame.display.flip()
                            for cevent in pygame.event.get():
                                if cevent.type == pygame.QUIT:
                                    pygame.quit()
                                    sys.exit()
                                if cevent.type == pygame.KEYDOWN:
                                    if cevent.key == pygame.K_ESCAPE:
                                        calibrating = False
                                    elif (
                                        cevent.key == pygame.K_SPACE and len(diffs) < 8
                                    ):
                                        nearestBeat = round(calTime / 500) * 500
                                        diffs.append(calTime - nearestBeat)
                                        if len(diffs) == 8:
                                            offsetMs = int(sum(diffs) / len(diffs))
                                            setSetting("offsetMs", offsetMs)
                                            calibrating = False
                            if calTime > 4500:
                                if diffs:
                                    offsetMs = int(sum(diffs) / len(diffs))
                                    setSetting("offsetMs", offsetMs)
                                calibrating = False
                            await asyncio.sleep(1 / 60)
                    
                    elif selectedSetting == 6:
                        raw = window.prompt("Paste your song data here:")
                        if raw:
                            try:
                                data = json.loads(raw)
                                sShort, sLong = makeSongSounds(data.get("freqs", defaultFreqs), instrument=data.get("instrument", "piano"))
                                newSong = {
                                    "title": str(data.get("title", f"Imported {len(SONGS) + 1}")),
                                    "bpm": int(data.get("bpm", 120)),
                                    "notes": [(float(b), int(l), float(h)) for b, l, h in data["notes"]],
                                    "laneSounds": sShort,
                                    "holdSounds": sLong,
                                    "bassNotes": defaultBass,
                                    "beatsPerBass": float(data.get("beatsPerBass", 1)),
                                    "custom": True,
                                }
                                SONGS.append(newSong)
                                savedSongs.append({
                                    "title": newSong["title"],
                                    "bpm": newSong["bpm"],
                                    "notes": newSong["notes"],
                                    "freqs": data.get("freqs", defaultFreqs),
                                    "instrument": data.get("instrument", "piano"),
                                    "beatsPerBass": newSong["beatsPerBass"],
                                })
                                setSetting("customSongs", json.dumps(savedSongs))
                                selectedSong = len(SONGS) - 1
                                hitSound.play()
                            except Exception as e:
                                window.alert(f"Failed to import song: {e}")
                    elif selectedSetting == 7:
                        editing = True
                        scrollBeat = 0.0
                        leftMargin = 105
                        topMargin = 60
                        bottomBar = 90
                        gridBottom = SCREEN_HEIGHT - bottomBar
                        rowHeight = (gridBottom - topMargin) // NUM_LANES
                        beatWidth = 70
                        editorNotes = []
                        draggingNote = None
                        isPlaying = False
                        playStart = 0
                        editorBpm = 120
                        editorMidis = [60, 62, 64, 65, 67, 69, 71, 72]
                        bassRates = [0.5, 1.0, 2.0, 4.0]
                        bassRateIdx = 1
                        snapDiv = 2
                        showHelp = False
                        # editor Notes format: (beat, lane, 0)
                        instruments = ["piano", "guitar", "chiptune", "flute", "organ"]
                        instIdx = 0
                        soundShort, soundLong = INSTRUMENT_SOUNDS[instruments[instIdx]]
                        soundShort = list(soundShort)
                        soundLong = list(soundLong)
                        while editing:
                            visibleBeats = int((SCREEN_WIDTH - leftMargin) / beatWidth) + 2
                            screen.fill((15, 15, 20))
                            for b in range(int(scrollBeat), int(scrollBeat) + visibleBeats):
                                bx = leftMargin + (b - scrollBeat) * beatWidth
                                if (b // 4) % 2 == 1:
                                    pygame.draw.rect(screen, (25, 28, 36), (bx, topMargin, beatWidth, gridBottom - topMargin))
                                if snapDiv == 4:
                                    pygame.draw.line(screen, (32, 35, 45), (bx + beatWidth // 4, topMargin), (bx + beatWidth // 4, gridBottom), 1)
                                    pygame.draw.line(screen, (32, 35, 45), (bx + (beatWidth * 3) // 4, topMargin), (bx + (beatWidth * 3) // 4, gridBottom), 1)

                                pygame.draw.line(screen, (60, 65, 80), (bx, topMargin), (bx, gridBottom), 2)
                                pygame.draw.line(screen, (32, 35, 45), (bx + beatWidth // 2, topMargin), (bx + beatWidth // 2, gridBottom), 1)





                                
                            eTitle = font.render(f"Song Editor - {instruments[instIdx].upper()} | Bass: {bassRates[bassRateIdx]} | Snap: 1/{snapDiv}", True, (255, 120, 220))
                            eSub = hudFont.render(
                                "H: Controls & Help | Space: Play  | Enter: Save | ESC: Exit", True, (200, 200, 200)
                            )
                            screen.blit(
                                eTitle,
                                (
                                    SCREEN_WIDTH // 2 - eTitle.get_width() // 2,
                                    topMargin - eTitle.get_height(),
                                ),
                            )
                            screen.blit(
                                eSub,
                                (20,gridBottom + 30),
                            )
                            if isPlaying:
                                currBeat = (pygame.time.get_ticks() - playStart) / (60000 / editorBpm)
                                for beat, lane, hold in editorNotes:
                                    if prevBeat < beat <= currBeat:
                                        if hold > 0:
                                            laneChannels[lane].play(soundLong[lane], loops=-1)
                                        else:
                                            laneChannels[lane].play(soundShort[lane])
                                    if hold > 0 and prevBeat < (beat + hold) <= currBeat:
                                        laneChannels[lane].stop()
                                prevBeat = currBeat
                                px = leftMargin + (currBeat - scrollBeat) * beatWidth
                                if px >= leftMargin:
                                    pygame.draw.line(screen, (255, 255, 255), (px, topMargin), (px, gridBottom), 4)
                                if currBeat > lastBeat + 1.0:
                                    isPlaying = False
                                    for ch in laneChannels:
                                        ch.stop()

                            pygame.draw.rect(screen, (15, 15, 20), (0, topMargin, leftMargin, gridBottom - topMargin))
                            for row in range(NUM_LANES + 1):
                                ry = topMargin + row * rowHeight
                                pygame.draw.line(screen, (45, 50, 65), (leftMargin, ry), (SCREEN_WIDTH, ry), 2)
                                if row < NUM_LANES:
                                    landIdx = (NUM_LANES - 1) - row
                                    noteName = midiToName(editorMidis[landIdx])
                                    lbl = hudFont.render(f"{LANE_CONFIG[landIdx]['label']} {noteName}", True, LANE_CONFIG[landIdx]["color"])
                                    screen.blit(lbl, (leftMargin // 2 - lbl.get_width() // 2, ry + rowHeight // 2 - lbl.get_height() // 2))
                            for beat, lane, hold in editorNotes:
                                nx = leftMargin + (beat - scrollBeat) * beatWidth
                                ny = topMargin + ((NUM_LANES - 1) - lane) * rowHeight
                                if nx + (hold * beatWidth) >= leftMargin:
                                    if hold > 0:
                                        tailStart = max(leftMargin, nx + 2)
                                        tailEnd = nx + 2 + int(hold * beatWidth)
                                        if tailEnd > tailStart:
                                            pygame.draw.rect(screen, LANE_CONFIG[lane]["color"], (tailStart, ny + rowHeight // 4, tailEnd - tailStart, (rowHeight // 2)), 2)

                                    if nx >= leftMargin:
                                        pygame.draw.rect(screen, LANE_CONFIG[lane]["color"], (nx + 2, ny + 2, (beatWidth // snapDiv) - 2, rowHeight - 2))
                            if showHelp:
                                boxW, boxH = 760, 420
                                bx, by =(SCREEN_WIDTH - boxW) // 2, (SCREEN_HEIGHT - boxH) // 2
                                pygame.draw.rect(screen, (20, 2, 30), (bx, by, boxW, boxH))
                                pygame.draw.rect(screen, (255, 120, 220), (bx, by, boxW, boxH), 3)

                                helpLines = [
                                    "Click Grid: Add / Delete Note",
                                    "Click + Drag: Stretch Hold Note",
                                    "Hover Sidebar + Scroll / W / S: Tune Pitch",
                                    "TAB: Switch Instrument | M: Bass Rate",
                                    "G: Toggle 1/2 & 1/4 Grid Snap",
                                    "Left / Right: Scroll (Hold Shift for Fast)",
                                    "B: Set BPM | SPACE: Play | ENTER: Save",
                                ]
                                for i, line in enumerate(helpLines):
                                    hSurf = hudFont.render(line, True, (240, 240, 240))
                                    screen.blit(hSurf, (bx + 30, by + 30 + i * 50))

                                
                            pygame.display.flip()
                            for eevent in pygame.event.get():
                                if eevent.type == pygame.QUIT:
                                    pygame.quit()
                                    sys.exit()
                                if eevent.type == pygame.KEYDOWN:
                                    if eevent.key == pygame.K_b:
                                        bpmText = str(editorBpm)
                                        settingBpm = True
                                        while settingBpm:
                                            screen.fill((0, 0, 0))
                                            nTitle = font.render(
                                                "Set BPM:", True, (255, 255, 255)
                                            )
                                            nInput = hudFont.render(
                                                f"{bpmText}_",
                                                True,
                                                (0, 255, 200)
                                            )
                                            screen.blit(nTitle, (SCREEN_WIDTH // 2 - nTitle.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
                                            screen.blit(nInput, (SCREEN_WIDTH // 2 - nInput.get_width() // 2, SCREEN_HEIGHT // 2 + 20))
                                            pygame.display.flip()
                                            for bevent in pygame.event.get():
                                                if bevent.type == pygame.QUIT:
                                                    pygame.quit()
                                                    sys.exit()
                                                if bevent.type == pygame.KEYDOWN:
                                                    if bevent.key == pygame.K_ESCAPE:
                                                        settingBpm = False
                                                    elif bevent.key == pygame.K_RETURN:
                                                        try:
                                                            editorBpm = max(30, min(300, int(bpmText)))
                                                            settingBpm = False
                                                        except ValueError:
                                                            bpmText = str(editorBpm)
                                                    elif bevent.key == pygame.K_BACKSPACE:
                                                        bpmText = bpmText[:-1]
                                                    else:
                                                        char = bevent.unicode
                                                        if char.isdigit():
                                                            bpmText += char
                                            await asyncio.sleep(1 / 60)
                                    elif eevent.key == pygame.K_TAB:
                                        instIdx = (instIdx + 1) % len(instruments)
                                        customFreqs = [midiToFreq(m) for m in editorMidis]
                                        soundShort, soundLong = makeSongSounds(customFreqs, instrument=instruments[instIdx])
                                    elif eevent.key == pygame.K_ESCAPE:
                                        editing = False
                                        for ch in laneChannels:
                                            ch.stop()
                                    elif eevent.key == pygame.K_RIGHT:
                                        scrollBeat += 5.0 if (eevent.mod & pygame.KMOD_SHIFT) else 0.5
                                    elif eevent.key == pygame.K_LEFT:
                                        step = 5.0 if (eevent.mod & pygame.KMOD_SHIFT) else 0.5
                                        scrollBeat = max(0.0, scrollBeat - step)
                                    elif eevent.key == pygame.K_m:
                                        bassRateIdx = (bassRateIdx + 1) % len(bassRates)
                                    elif eevent.key == pygame.K_g:
                                        snapDiv = 4 if snapDiv == 2 else 2
                                    elif eevent.key == pygame.K_h:
                                        showHelp = not showHelp
                                    elif eevent.key == pygame.K_RETURN:
                                        if editorNotes:
                                            notes = sorted(editorNotes)
                                            step = "bpm"
                                            bpmText = str(editorBpm)
                                            naming = True
                                            title = ""
                                            while naming:
                                                screen.fill((0, 0, 0))
                                                if step == "bpm":
                                                    nTitle = font.render(
                                                        "Set BPM:", True, (255, 255, 255)
                                                    )
                                                    nInput = hudFont.render(
                                                        f"{bpmText}_",
                                                        True,
                                                        (0, 255, 200)
                                                    )
                                                    screen.blit(nTitle, (SCREEN_WIDTH // 2 - nTitle.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
                                                    screen.blit(nInput, (SCREEN_WIDTH // 2 - nInput.get_width() // 2, SCREEN_HEIGHT // 2 + 20))
                                                elif step == "title":
                                                    nTitle = font.render(
                                                        "Name Your Song:", True, (255, 255, 255)
                                                    )
                                                    nInput = hudFont.render(
                                                        f"{title}_",
                                                        True,
                                                        (0, 255, 200)
                                                    )
                                                    screen.blit(nTitle, (SCREEN_WIDTH // 2 - nTitle.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
                                                    screen.blit(nInput, (SCREEN_WIDTH // 2 - nInput.get_width() // 2, SCREEN_HEIGHT // 2 + 20))
                                                pygame.display.flip()
                                                for nevent in pygame.event.get():
                                                    if nevent.type == pygame.QUIT:
                                                        pygame.quit()
                                                        sys.exit()
                                                    if nevent.type == pygame.KEYDOWN:
                                                        if nevent.key == pygame.K_ESCAPE:
                                                            naming = False
                                                        elif nevent.key == pygame.K_RETURN:
                                                            if step == "bpm":
                                                                try:
                                                                    editorBpm = max(30, min(300, int(bpmText)))
                                                                    step = "title"
                                                                except ValueError:
                                                                    bpmText = str(editorBpm)
                                                            elif step == "title":
                                                                naming = False
                                                                SONGS.append({
                                                                    "title": title or f"Custom Song {len(SONGS) + 1}",
                                                                    "bpm": editorBpm,
                                                                    "notes": notes,
                                                                    "laneSounds": soundShort,
                                                                    "holdSounds": soundLong,
                                                                    "instrument": instruments[instIdx],
                                                                    "bassNotes": defaultBass,
                                                                    "beatsPerBass": bassRates[bassRateIdx],
                                                                    "custom": True,
                                                                })
                                                                selectedSong = len(SONGS) - 1
                                                                savedSongs.append({
                                                                    "title": title or f"Custom Song {len(SONGS)}",
                                                                    "bpm": editorBpm,
                                                                    "notes": notes,
                                                                    "instrument": instruments[instIdx],
                                                                    "freqs": [midiToFreq(m) for m in editorMidis],
                                                                    "beatsPerBass": bassRates[bassRateIdx],
                                                                })
                                                                setSetting("customSongs", json.dumps(savedSongs))
                                                                window.navigator.clipboard.writeText(json.dumps(savedSongs[-1]))
                                                                js.alert("Song saved and copied to clipboard!")
                                                                editing = False
                                                        elif step == "bpm":
                                                            if nevent.key == pygame.K_BACKSPACE:
                                                                bpmText = bpmText[:-1]
                                                            else:
                                                                char = nevent.unicode
                                                                if char.isdigit():
                                                                    bpmText += char
                                                        elif step == "title":
                                                            if nevent.key == pygame.K_BACKSPACE:
                                                                title = title[:-1]
                                                            else:
                                                                char = nevent.unicode
                                                                if char.isprintable():
                                                                    title += char
                                                await asyncio.sleep(1 / 60)




                                    elif eevent.key == pygame.K_SPACE:
                                        isPlaying = not isPlaying
                                        if isPlaying:
                                            playStart = pygame.time.get_ticks()
                                            prevBeat = -1.0
                                            lastBeat = max((b + h for b, l, h in editorNotes), default=0)
                                        else:
                                            for ch in laneChannels:
                                                ch.stop()
                                    elif eevent.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_w, pygame.K_s):
                                        mx, my = pygame.mouse.get_pos()
                                        if mx < leftMargin and topMargin <= my < topMargin + NUM_LANES * rowHeight:
                                            hoveredRow = (my - topMargin) // rowHeight
                                            lane = (NUM_LANES - 1) - hoveredRow
                                            delta = 1 if eevent.key in (pygame.K_UP, pygame.K_w) else -1
                                            editorMidis[lane] = max(36, min(96, editorMidis[lane] + delta))
                                            newFreq = midiToFreq(editorMidis[lane])
                                            soundShort[lane] = createPianoNote(newFreq, instrument=instruments[instIdx])
                                            soundLong[lane] = createPianoNote(newFreq, instrument=instruments[instIdx], sustain=True)
                                            laneChannels[lane].play(soundShort[lane])
                                        
                                            

                                
                                if eevent.type == pygame.MOUSEBUTTONDOWN and eevent.button == 1 and not showHelp:
                                    mx, my = eevent.pos
                                    if leftMargin <= mx and topMargin <= my < topMargin + NUM_LANES * rowHeight:
                                        clickedRow = (my - topMargin) // rowHeight
                                        lane = (NUM_LANES - 1) - clickedRow
                                        beat = int(((mx - leftMargin) / beatWidth + scrollBeat) * snapDiv) / snapDiv
                                        existing = next((n for n in editorNotes if n[0] == beat and n[1] == lane), None)
                                        if existing:
                                            editorNotes.remove(existing)
                                        else:
                                            editorNotes.append((beat, lane, 0.0))
                                            laneChannels[lane].play(soundShort[lane])
                                            draggingNote = (beat, lane)
                                elif eevent.type == pygame.MOUSEMOTION and draggingNote:
                                    mx, _ = eevent.pos
                                    startBeat, lane = draggingNote
                                    currBeat = int(((mx - leftMargin) / beatWidth + scrollBeat) * snapDiv) / snapDiv
                                    newHold = max(0.0, currBeat - startBeat)
                                    existing = next((n for n in editorNotes if n[0] == startBeat and n[1] == lane), None)
                                    if existing and existing[2] != newHold:
                                        editorNotes.remove(existing)
                                        editorNotes.append((startBeat, lane, newHold))
                                elif eevent.type == pygame.MOUSEBUTTONUP and eevent.button == 1:
                                    draggingNote = None
                                elif eevent.type == pygame.MOUSEWHEEL:
                                    mx, my = pygame.mouse.get_pos()
                                    if mx < leftMargin and topMargin <= my < topMargin + NUM_LANES * rowHeight:
                                        hoveredRow = (my - topMargin) // rowHeight
                                        lane = (NUM_LANES - 1) - hoveredRow
                                        editorMidis[lane] = max(36, min(96, editorMidis[lane] + eevent.y))
                                        newFreq = midiToFreq(editorMidis[lane])
                                        soundShort[lane] = createPianoNote(newFreq, instrument=instruments[instIdx])
                                        soundLong[lane] = createPianoNote(newFreq, instrument=instruments[instIdx], sustain=True)
                                        laneChannels[lane].play(soundShort[lane])

                                        
                            await asyncio.sleep(1 / 60)
                    else:
                        waiting = False
                        break
                if event.type == pygame.KEYDOWN:
                    hitSoundBack.play()
                    if event.key == pygame.K_LEFT and selectedSetting == 0:
                        selectedSong = (selectedSong - 1) % len(SONGS)
                    elif event.key == pygame.K_RIGHT and selectedSetting == 0:
                        selectedSong = (selectedSong + 1) % len(SONGS)
                    elif event.key == pygame.K_LEFT and selectedSetting == 1:
                        SCROLL_SPEED = round(max(0.05, SCROLL_SPEED - 0.05), 2)
                    elif event.key == pygame.K_RIGHT and selectedSetting == 1:
                        SCROLL_SPEED = min(1.0, round(SCROLL_SPEED + 0.05, 2))
                    elif (
                        event.key == pygame.K_RIGHT or event.key == pygame.K_LEFT
                    ) and selectedSetting == 2:
                        autoplay = not autoplay
                    elif event.key == pygame.K_LEFT and selectedSetting == 3:
                        offsetMs = max(-500, ((offsetMs - 1) // 10) * 10)
                        setSetting("offsetMs", offsetMs)
                    elif event.key == pygame.K_RIGHT and selectedSetting == 3:
                        offsetMs = min(500, ((offsetMs // 10) + 1) * 10)
                        setSetting("offsetMs", offsetMs)
                    elif event.key == pygame.K_LEFT and selectedSetting == 4:
                        songRate = round(max(0.5, songRate - 0.05), 2)
                    elif event.key == pygame.K_RIGHT and selectedSetting == 4:
                        songRate = round(min(2.0, songRate + 0.05), 2)

                    elif event.key == pygame.K_UP:
                        selectedSetting = (selectedSetting - 1) % len(menuItems)
                    elif event.key == pygame.K_DOWN:
                        selectedSetting = (selectedSetting + 1) % len(menuItems)
                    elif event.key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                        if SONGS[selectedSong].get("custom"):
                            numBuiltIn = len(SONGS) - len(savedSongs)
                            savedSongs.pop(selectedSong - numBuiltIn)
                            setSetting("customSongs", json.dumps(savedSongs))
                            SONGS.pop(selectedSong)
                            selectedSong = max(0, selectedSong - 1)
                            hitSoundBack.play()

            songTitle = SONGS[selectedSong]["title"]
            slug = f"{songTitle.replace(' ', '_')}_{songRate:.2f}"
            bestScore = int(getSetting(f"bestScore_{slug}") or 0)
            bestGrade = getSetting(f"bestGrade_{slug}") or "N/A"
            bestBadge = getSetting(f"bestBadge_{slug}") or ""
            badgeTag = f" [{bestBadge}]" if bestBadge else ""
            bestLabel = f" [Best: {bestScore} ({bestGrade}){badgeTag}]" if bestScore > 0 else ""
            menuItems = [
                (f"Selected Song: {songTitle}{bestLabel}{" [DEL: Delete Song]" if SONGS[selectedSong].get("custom") else ""}", (255, 255, 255)),
                (f"Scroll Speed: {'0.25(Default)' if SCROLL_SPEED == 0.25 else f'{SCROLL_SPEED:.2f}'}", (255, 255, 255)),
                (f"Autoplay: {'ON' if autoplay else 'OFF'}", (255, 255, 255)),
                (f"Offset: {offsetMs} ms", (255, 255, 255)),
                (f"Song Speed: {songRate:.2f}x", (255, 255, 255)),
                ("Auto-Calibrate Offset (Press Enter)", (0, 255, 200)),
                ("Import Song (Press Enter)", (120, 200, 255)),
                ("Song Editor (Press Enter)", (255, 120, 220)),
            ]

            # baseY = SCREEN_HEIGHT // 2 + title.get_height() // 2 + startText.get_height() + 10
            baseY = 200
            for idx, (label, color) in enumerate(menuItems):
                prefix = "> " if selectedSetting == idx else ""
                
                surf = hudFont.render(f"{prefix}{label}", True, color)
                screen.blit(surf, (SCREEN_WIDTH // 2 - surf.get_width() // 2, baseY + idx * 34))

            pygame.display.flip()

            await asyncio.sleep(1 / 60)
        pygame.key.set_repeat(0)
        SONG = SONGS[selectedSong]
        msPerBeat = 60000 / (SONG["bpm"] * songRate)
        notes = [
            {
                "time": 2000 + offsetMs + beat * msPerBeat,
                "lane": lane,
                "hit": False,
                "missed": False,
                "endTime": 2000 + offsetMs + (beat + holdBeats) * msPerBeat,
                "holding": False,
            }
            for beat, lane, holdBeats in SONG["notes"]
        ]
        songDur = max((n["endTime"] for n in notes), default=0) + 1500
        for i in range(0, 3):
            countdownText = font.render(str(3 - i), True, (255, 255, 255))
            screen.fill((0, 0, 0))
            screen.blit(
                countdownText,
                (
                    SCREEN_WIDTH // 2 - countdownText.get_width() // 2,
                    SCREEN_HEIGHT // 2 - countdownText.get_height() // 2,
                ),
            )
            pygame.display.flip()
            await asyncio.sleep(1)
        startTime = pygame.time.get_ticks()
        nextBeatMs = 2000.0 + offsetMs
        beatCount = 0
        beatIntervalsMs = msPerBeat
        laneLabels = [
            font.render(lane["label"], True, (255, 255, 255)) for lane in LANE_CONFIG
        ]
        particles = []
        fontSurf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for i in range(NUM_LANES):
            laneX = i * LANE_WIDTH
            label = laneLabels[i]
            fontSurf.blit(
                label,
                (
                    laneX + LANE_WIDTH // 2 - label.get_width() // 2,
                    50 - label.get_height() // 2,
                ),
            )
        laneGlowSurfs = []
        for i in range(NUM_LANES):
            glow = pygame.Surface((LANE_WIDTH, yHitValue), pygame.SRCALPHA)
            r, g, b = LANE_CONFIG[i]["color"]
            glow.fill((r, g, b, 70))
            laneGlowSurfs.append(glow)
        while True:
            currentTime = pygame.time.get_ticks() - startTime
            # 1. Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key in KEYS:
                        key = KEYS[event.key]

                        # hitSound.play()
                        laneFeedback[key] = currentTime
                        hitSomething = False
                        for note in notes:
                            if (
                                note["lane"] == key
                                and not note["hit"]
                                and not note["missed"]
                            ):
                                scoreTime = abs(currentTime - note["time"])
                                if scoreTime <= GOOD_HIT_WINDOW:
                                    hitSomething = True
                                    diff = int(currentTime - note["time"])
                                    if abs(diff) <= 15:
                                        timingText = ""
                                    elif diff < 0:
                                        timingText = f"{abs(diff)}ms Early"
                                        timingColor = (100, 200, 255)
                                    else:
                                        timingText = f"{diff}ms Late"
                                        timingColor = (255, 180, 80)
                                    note["hit"] = True
                                    if note["endTime"] > note["time"]:
                                        note["holding"] = True
                                        laneChannels[key].play(SONG["holdSounds"][key], loops=-1)
                                    else:
                                        laneChannels[key].play(SONG["laneSounds"][key])
                                    multiplier = min(4.0, 1.0 + (combo // 10) * 0.5)
                                    if scoreTime <= PERFECT_HIT_WINDOW:
                                        perfect += 1
                                        score += int(300 * songRate * multiplier)
                                        judgment, judgmentColor, judgmentTime = (
                                            "PERFECT!",
                                            (0, 255, 200),
                                            currentTime,
                                        )
                                        hp = min(100.0, hp + 2.5)
                                    else:
                                        good += 1
                                        score += int(100 * songRate * multiplier)
                                        judgment, judgmentColor, judgmentTime = (
                                            "GOOD",
                                            (100, 255, 100),
                                            currentTime,
                                        )
                                        hp = min(100.0, hp + 1.0)
                                    combo += 1
                                    if combo > maxCombo:
                                        maxCombo = combo
                                    cx = key * LANE_WIDTH + LANE_WIDTH // 2
                                    for _ in range(8):
                                        particles.append(
                                            {
                                                "x": cx,
                                                "y": yHitValue,
                                                "vx": random.uniform(-4, 4),
                                                "vy": random.uniform(-6, -1),
                                                "life": random.randint(20, 40),
                                                "color": LANE_CONFIG[key]["color"],
                                            }
                                        )
                                    break
                        if not hitSomething:
                            hp = max(0.0, hp - 2.0)
                    elif event.key == pygame.K_ESCAPE:
                        # Pause
                        pauseStart = pygame.time.get_ticks()
                        for ch in laneChannels:
                            ch.stop()
                        bassChannel.stop()
                        paused = True
                        pauseChoice = 0
                        pauseItems = ["Resume", "Restart Song", "Quit to Menu"]
                        while paused:
                            screen.fill((0, 0, 0))
                            pauseText = font.render("Paused", True, (255, 255, 255))
                            screen.blit(
                                pauseText,
                                (
                                    SCREEN_WIDTH // 2 - pauseText.get_width() // 2,
                                    SCREEN_HEIGHT // 2 - pauseText.get_height() // 2,
                                ),
                            )
                            for idx, item in enumerate(pauseItems):
                                prefix = "> " if pauseChoice == idx else ""
                                color = (0, 255, 200) if pauseChoice == idx else (255, 255, 255)
                                itemText = hudFont.render(f"{prefix}{item}", True, color)
                                screen.blit(
                                    itemText,
                                    (
                                        SCREEN_WIDTH // 2 - itemText.get_width() // 2,
                                        SCREEN_HEIGHT // 2
                                        + pauseText.get_height() // 2
                                        + 10
                                        + idx * 36,
                                    ),
                                )
                            
                            pygame.display.flip()
                            for event in pygame.event.get():
                                if event.type == pygame.QUIT:
                                    pygame.quit()
                                    sys.exit()
                                if (
                                    event.type == pygame.KEYDOWN
                                    and event.key == pygame.K_RETURN
                                ):
                                    if pauseChoice == 0:
                                        startTime += pygame.time.get_ticks() - pauseStart
                                        paused = False
                                        break
                                    elif pauseChoice == 1:
                                        restartSong = True
                                        paused = False
                                        break
                                    elif pauseChoice == 2:
                                        quitToMenu = True
                                        paused = False
                                        break
                                if event.type == pygame.KEYDOWN and event.key == pygame.K_UP:
                                    pauseChoice = (pauseChoice - 1) % 3
                                elif event.type == pygame.KEYDOWN and event.key == pygame.K_DOWN:
                                    pauseChoice = (pauseChoice + 1) % 3

                            await asyncio.sleep(1 / 60)
                elif event.type == pygame.KEYUP:
                    if event.key in KEYS:
                        key = KEYS[event.key]
                        for note in notes:
                            if note["lane"] == key and note["holding"]:
                                note["holding"] = False
                                laneChannels[key].stop()
                                if currentTime < note["endTime"] - GOOD_HIT_WINDOW:
                                    missed += 1
                                    hp = max(0.0, hp - 8.0)
                                    combo = 0
                                    judgment, judgmentColor, judgmentTime = (
                                        "MISS",
                                        (255, 80, 80),
                                        currentTime,
                                    )
                                    timingText = ""
                                break
                    
            if quitToMenu or restartSong:
                break
            # 2. Movement and game logic
            for note in notes:
                if not note["hit"] and not note["missed"]:
                    if autoplay:
                        if currentTime >= note["time"]:
                            note["hit"] = True
                            laneFeedback[note["lane"]] = currentTime
                            if note["endTime"] > note["time"]:
                                note["holding"] = True
                                laneChannels[note["lane"]].play(SONG["holdSounds"][note["lane"]], loops=-1)
                            else:
                                laneChannels[note["lane"]].play(SONG["laneSounds"][note["lane"]])
                            multiplier = min(4.0, 1.0 + (combo // 10) * 0.5)
                            score += int(300 * songRate * multiplier)
                            perfect += 1
                            combo += 1
                            if combo > maxCombo:
                                maxCombo = combo
                            judgment, judgmentColor, judgmentTime = (
                                "PERFECT!",
                                (0, 255, 200),
                                currentTime,
                            )

                    if currentTime - note["time"] > GOOD_HIT_WINDOW:
                        note["missed"] = True
                        missed += 1
                        hp = max(0.0, hp - 8.0)
                        combo = 0
                        judgment, judgmentColor, judgmentTime = (
                            "MISS",
                            (255, 80, 80),
                            currentTime,
                        )
                        timingText = ""
                elif note["holding"]:
                    score += int(round(5 * (songRate ** 2)))
                    laneFeedback[note["lane"]] = currentTime
                    if currentTime > note["endTime"]:
                        note["holding"] = False
                        laneChannels[note["lane"]].stop()
                        score += int(200 * songRate)
                        judgment, judgmentColor, judgmentTime = (
                            "HELD!",
                            (0, 255, 200),
                            currentTime,
                        )
                        laneFeedback[note["lane"]] = currentTime
            if currentTime >= nextBeatMs:
                if beatCount % 2 == 0:
                    kickSound.play()
                else:
                    snareSound.play()
                bassChannel.play(
                SONG["bassNotes"][int(beatCount // SONG.get("beatsPerBass", 1)) % len(SONG["bassNotes"])]
                )
                beatCount += 1
                nextBeatMs += beatIntervalsMs
            if hp <= 0 and not autoplay:
                for ch in laneChannels:
                    ch.stop()
                bassChannel.stop()
                grade = "F"
                clearBadge = ""
                break
            # 3. Rendering
            screen.fill((0, 0, 0))
            progress = min(1.0, max(0.0, currentTime / songDur if songDur > 0 else 0))
            pygame.draw.rect(screen, (40, 40, 40), (0, 0, SCREEN_WIDTH, 20))
            pygame.draw.rect(screen, (0, 255, 200), (0, 0, SCREEN_WIDTH * progress, 20))
            multiplier = min(4.0, 1.0 + (combo // 10) * 0.5)
            scoreText = hudFont.render(
                f"Score: {score} Perfect: {perfect} Good: {good} Missed: {missed} Combo: {combo} ({multiplier:.1f}x) HP: {int(hp)}%",
                True,
                (255, 255, 255),
            )
            keysPressed = pygame.key.get_pressed()
            for i in range(NUM_LANES):
                laneX = LANE_WIDTH * i
                if currentTime - laneFeedback[i] < 100:
                    screen.blit(laneGlowSurfs[i], (laneX, 0))
                if keysPressed[LANE_CONFIG[i]["key"]]:
                    pygame.draw.rect(
                        screen,
                        LANE_CONFIG[i]["color"],
                        (laneX + 8, yHitValue - 10, LANE_WIDTH - 16, 20),
                    )
                pygame.draw.rect(
                    screen,
                    LANE_CONFIG[i]["color"],
                    (laneX + 8, yHitValue - 10, LANE_WIDTH - 16, 20),
                    5,
                )
            lineThickness = 10 if currentTime - judgmentTime < 100 else 5
            pygame.draw.line(
                screen,
                (255, 255, 255),
                (0, yHitValue),
                (SCREEN_WIDTH, yHitValue),
                lineThickness,
            )

            screen.blit(fontSurf, (0, SCREEN_HEIGHT - 110))
            screen.blit(scoreText, (SCREEN_WIDTH // 2 - scoreText.get_width() // 2, 26))
            hpColor = (0, 255, 200) if hp > 50 else ((255, 200, 60) if hp > 25 else (255, 70, 70))
            pygame.draw.rect(screen, (40, 40, 40), (20, 62, 220, 14))
            pygame.draw.rect(screen, hpColor, (20, 62, int(2.2 * hp), 14))
            for i, x in enumerate(xDividers, start=1):
                color = (0, 255, 200) if i == 4 else (90, 90, 90)
                width = 4 if i == 4 else 1
                pygame.draw.line(screen, color, (x, 0), (x, SCREEN_HEIGHT), width)

            for note in notes:
                dist = note["time"] - currentTime
                y = yHitValue - (dist * SCROLL_SPEED)
                endDist = note["endTime"] - currentTime
                endY = yHitValue - (endDist * SCROLL_SPEED)

                lane = note["lane"]
                laneX = lane * LANE_WIDTH
                noteColor = LANE_CONFIG[lane]["color"]
                if 0 < y < SCREEN_HEIGHT and not note["hit"]:
                    pygame.draw.rect(
                        screen, noteColor, (laneX + 8, y - 10, LANE_WIDTH - 16, 20)
                    )
                if (
                    note["endTime"] > note["time"]
                    and (not note["hit"] or note["holding"])
                    and not note["missed"]
                ):
                    bottom = yHitValue if note["holding"] else y
                    if bottom > endY:
                        holdPad = max(12, LANE_WIDTH // 4)
                        pygame.draw.rect(
                            screen,
                            noteColor,
                            (
                                laneX + holdPad,
                                endY,
                                LANE_WIDTH - holdPad * 2,
                                bottom - endY,
                            ),
                        )
            for p in particles[:]:
                p["x"] += p["vx"]
                p["y"] += p["vy"]
                p["life"] -= 1
                if p["life"] <= 0:
                    particles.remove(p)
                else:
                    pygame.draw.circle(
                        screen, p["color"], (int(p["x"]), int(p["y"])), 3
                    )
            if currentTime - judgmentTime < 300:
                if timingText:
                    tText = hudFont.render(timingText, True, timingColor)
                    screen.blit(
                        tText,
                        (SCREEN_WIDTH // 2 - tText.get_width() // 2, yHitValue - 90),
                    )
                jText = hudFont.render(judgment, True, judgmentColor)
                screen.blit(
                    jText, (SCREEN_WIDTH // 2 - jText.get_width() // 2, yHitValue - 60)
                )
            pygame.display.flip()
            await asyncio.sleep(1 / 60)
            if currentTime > songDur:
                totalNotes = len(notes)
                accuracy = (
                    ((perfect * 1.0 + good * 0.5) / totalNotes * 100) if totalNotes > 0 else 100.0
                )
                if accuracy >= 95:
                    grade = "S"
                elif accuracy >= 90:
                    grade = "A"
                elif accuracy >= 80:
                    grade = "B"
                elif accuracy >= 70:
                    grade = "C"
                else:
                    grade = "D"
                clearBadge = "AP" if (missed == 0 and good == 0 and totalNotes > 0) else ("FC" if missed == 0 and totalNotes > 0 else "")
                if not autoplay:
                    slug = f"{SONG['title'].replace(' ', '_')}_{songRate:.2f}"
                    bestKey = f"bestScore_{slug}"
                    prevBest = int(getSetting(bestKey) or 0)
                    if score > prevBest:
                        setSetting(bestKey, score)
                        setSetting(f"bestGrade_{slug}", grade)
                    badgeRank = {
                        "": 0,
                        "FC": 1,
                        "AP": 2,
                    }
                    prevBadge = getSetting(f"bestBadge_{slug}") or ""
                    if badgeRank[clearBadge] > badgeRank[prevBadge]:
                        setSetting(f"bestBadge_{slug}", clearBadge)
                break

        if not quitToMenu and not restartSong:
            endScreen = True
            while endScreen:
                screen.fill((0, 0, 0))
                endText = font.render("Game Over", True, (255, 255, 255))
                screen.blit(
                    endText,
                    (
                        SCREEN_WIDTH // 2 - endText.get_width() // 2,
                        SCREEN_HEIGHT // 2 - endText.get_height() // 2,
                    ),
                )
                badgeSuffix = f" [{clearBadge}]" if clearBadge else ""
                gradeText = hudFont.render(f"Grade: {grade}{badgeSuffix}", True, (255, 255, 255))
                screen.blit(
                    gradeText,
                    (
                        SCREEN_WIDTH // 2 - gradeText.get_width() // 2,
                        SCREEN_HEIGHT // 2 + endText.get_height() // 2 + 10,
                    ),
                )
                summaryText = hudFont.render(
                    f"Perfect: {perfect} Good: {good} Missed: {missed} Combo: {combo} Max Combo: {maxCombo} Score: {score}",
                    True,
                    (255, 255, 255),
                )
                screen.blit(
                    summaryText,
                    (
                        SCREEN_WIDTH // 2 - summaryText.get_width() // 2,
                        SCREEN_HEIGHT // 2
                        + endText.get_height() // 2
                        + gradeText.get_height()
                        + 10,
                    ),
                )
                restartText = hudFont.render(
                    "Press Enter to Restart", True, (255, 255, 255)
                )
                screen.blit(
                    restartText,
                    (
                        SCREEN_WIDTH // 2 - restartText.get_width() // 2,
                        SCREEN_HEIGHT // 2
                        + endText.get_height() // 2
                        + summaryText.get_height()
                        + gradeText.get_height()
                        + 20,
                    ),
                )

                pygame.display.flip()
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        pygame.quit()
                        sys.exit()
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                        endScreen = False
                        break
                await asyncio.sleep(1 / 60)


asyncio.run(main())
