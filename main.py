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

async def main():
    SCREEN_WIDTH, SCREEN_HEIGHT = 1280, 720
    pygame.mixer.pre_init(44100, -16, 1, 2048)
    pygame.init()
    pygame.mixer.set_num_channels(16)
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Rhythm Game")
    def generateNote(targetTime):
        return {
            "time": targetTime,
            "hit": False,
            "lane": random.randint(0, 3),
            "missed": False,
        }
    def createPianoNote(frequency, duration=1.0, sampleRate=44100, sustain=False):
        samples = array.array("h")
        totalSamples = int(duration * sampleRate)
        for i in range(totalSamples):
            t = i / sampleRate
            wave = math.sin(2 * math.pi * frequency * t)
            decay = math.exp(-3.5 * t) if not sustain else 1.0
            sampleValue = int(wave * decay * 16000)
            samples.append(sampleValue)
        return pygame.mixer.Sound(buffer=samples)
    def createHitSound(duration=0.06, sampleRate=44100, hertz=800):
        samples = array.array("h")
        for i in range(int(duration * sampleRate)):
            t = i / sampleRate
            wave = math.sin(2 * math.pi * hertz * t) * math.exp(-60 * t)
            samples.append(int(wave * 16000))
        return pygame.mixer.Sound(buffer=samples)
    def createDrum(startFreq, endFreq, duration=0.2, sampleRate=44100, noise = 0.0):
        samples = array.array("h")
        total = int(duration * sampleRate)
        for i in range(total):
            t = i / sampleRate
            freq = startFreq + (endFreq - startFreq) * (t / duration)
            tone = math.sin(2 * math.pi * freq * t)
            dirty = random.uniform(-1, 1) * noise
            env = math.exp(-20 * t)
            samples.append(int((tone * (1 - noise) + dirty) * env * 12000))
        return pygame.mixer.Sound(buffer=samples)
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
    laneSounds = [
        createPianoNote(261.63),  # Lane 0 (Left): C4
        createPianoNote(293.66),  # Lane 1 (Up): D4
        createPianoNote(392.00),  # Lane 2 (Down): G4
        createPianoNote(440.00),  # Lane 3 (Right): A4
    ]
    defaultShort = laneSounds[:]
    holdSounds = [
        createPianoNote(261.63, sustain=True),  # Lane 0 (Left): C4
        createPianoNote(293.66, sustain=True),  # Lane 1 (Up): D4
        createPianoNote(392.00, sustain=True),  # Lane 2 (Down): G4
        createPianoNote(440.00, sustain=True),  # Lane 3 (Right): A4
    ]
    defaultLong = holdSounds[:]
    defaultBass = bassNotes[:]

    SONGS = [
        {
            "title": "Fast Paced",
            "bpm": 120,
            "notes": [
                (0, 0, 0), (0.5, 1, 0), (1, 2, 0), (1.5, 3, 0),
                (2, 2, 0), (2.5, 1, 0), (3, 0, 0), (3.5, 2, 0),
                (4, 0, 0), (4, 2, 0), (5, 1, 0), (5, 3, 0),
                (6, 0, 0), (6.5, 2, 0), (7, 1, 0), (7.5, 3, 0),
                (8, 0, 2), (8, 3, 1),
            ],
            "laneSounds": defaultShort,
            "holdSounds": defaultLong,
            "bassNotes": defaultBass,
            "beatsPerBass": 1
        },
        {
            "title": "Rush",
            "bpm": 136,
            "notes": [
                # Driving 16th-note pulse + drop
                (0, 0, 0), (0.25, 0, 0), (0.5, 0, 0), (0.75, 0, 0), (1, 0, 0.75),
                (2, 2, 0), (2.25, 2, 0), (2.5, 2, 0), (2.75, 2, 0), (3, 2, 0.75),
                (4, 3, 0), (4.25, 3, 0), (4.5, 3, 0), (4.75, 3, 0), (5, 3, 0.75),
                (6, 1, 0), (6.5, 2, 0), (7, 0, 1),
                # Second phrase with dual-hand chords
                (8, 0, 0), (8, 2, 0), (8.5, 1, 0), (9, 2, 0), (9.5, 3, 0),
                (10, 0, 0), (10, 3, 0), (10.5, 2, 0), (11, 1, 0), (11.5, 2, 0),
                (12, 0, 1.5), (12, 2, 1.5), (14, 1, 1.5), (14, 3, 1.5),
            ],
            "laneSounds": defaultShort,
            "holdSounds": defaultLong,
            "bassNotes": defaultBass,
            "beatsPerBass": 1
        },
        {
            "title": "Korobeiniki",
            "bpm": 140,
            "notes": [
                # Bar 1-2: E B C D* C B A A C E D* C
                (0, 3, 0), (1, 1, 0), (1.5, 2, 0), (2, 3, 0), (3, 2, 0), (3.5, 1, 0),
                (4, 0, 0), (5, 0, 0), (5.5, 2, 0), (6, 3, 0), (7, 2, 0), (7.5, 1, 0),

                # Bar 3-4: B* C D E C A A (hold)
                (8, 1, 0.75), (9.5, 2, 0), (10, 3, 0), (11, 3, 0),
                (12, 2, 0), (13, 0, 0), (14, 0, 1.5),

                # Bar 5-6: (rest) D* F* A G* F E* C E D* C
                (16.5, 2, 0.75), (18, 3, 0), (19, 3, 0), (20, 2, 0), (20.5, 1, 0),
                (21, 2, 0.75), (22.5, 2, 0), (23, 3, 0), (24, 2, 0), (24.5, 1, 0),

                # Bar 7-8: B B C D E C A A (hold)
                (25, 1, 0), (26, 1, 0), (26.5, 2, 0), (27, 3, 0), (28, 3, 0),
                (29, 2, 0), (30, 0, 0), (31, 0, 1.5),
            ],
            "laneSounds": [
                createPianoNote(220.00),  # Lane 0 (Left): A3
                createPianoNote(246.94),  # Lane 1 (Up): B3
                createPianoNote(261.63),  # Lane 2 (Down): C4
                createPianoNote(329.63),  # Lane 3 (Right): E4
            ],
            "holdSounds": [
                createPianoNote(220.00, sustain=True),  # Lane 0 (Left): A3
                createPianoNote(246.94, sustain=True),  # Lane 1 (Up): B3
                createPianoNote(261.63, sustain=True),  # Lane 2 (Down): C4
                createPianoNote(329.63, sustain=True),  # Lane 3 (Right): E4
            ],
            "bassNotes": [
                createPianoNote(110.00, duration=0.35),  # A2
                createPianoNote(82.41, duration=0.35),   # E2
                createPianoNote(110.00, duration=0.35),  # A2
                createPianoNote(82.41, duration=0.35),   # E2
            ],
            "beatsPerBass": 1
        },

    ]
    # LANE_CONFIG = 
    # {"key": pygame.K_a, "label": "A", "color": (255, 80, 120)},
    # {"key": pygame.K_s, "label": "S", "color": (255, 150, 80)},
    # {"key": pygame.K_d}
    selectedSong = 0
    selectedSetting = 0
    autoplay = False

    while True:
        # notes = [generateNote(i * 500 + 2000) for i in range(20)]



        # GAME CONSTANTS
        yHitValue = SCREEN_HEIGHT - 150
        xDividers = [SCREEN_WIDTH // 4 * i for i in range(1, 4)]
        font = pygame.font.Font("JetBrainsMono.ttf", 48)
        hudFont = pygame.font.Font("JetBrainsMono.ttf", 28)
        # X divider order: L, U, D, R
        KEYS: dict[Any, int] = {
            pygame.K_UP: 1,
            pygame.K_DOWN: 2,
            pygame.K_LEFT: 0,
            pygame.K_RIGHT: 3,
            pygame.K_d: 0,
            pygame.K_f: 1,
            pygame.K_j: 2,
            pygame.K_k: 3,
        }
        GOOD_HIT_WINDOW = 150
        PERFECT_HIT_WINDOW = 100
        good = 0
        perfect = 0
        missed = 0
        combo = 0
        score = 0
        maxCombo = 0
        laneFeedback = [-1000, -1000, -1000, -1000]
        judgment = ""
        timingText = ""
        timingColor = (200, 200, 200)
        judgmentColor = (255, 255, 255)
        judgmentTime = -1000
        waiting = True
        SCROLL_SPEED = 0.25
        LANE_COLORS = [
            (255, 80, 120),
            (80, 200, 255),
            (100, 255, 140),
            (255, 220, 80),
        ]
        while waiting:
            screen.fill((0, 0, 0))
            title = font.render("Rhythm Game", True, (255, 255, 255))
            screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, SCREEN_HEIGHT // 2 - title.get_height() // 2))
            startText = hudFont.render("Press Enter to Start", True, (255, 255, 255))
            screen.blit(startText, (SCREEN_WIDTH // 2 - startText.get_width() // 2, SCREEN_HEIGHT // 2 + title.get_height() // 2 + 10))

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    waiting = False
                    break
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_LEFT and selectedSetting == 0:
                        selectedSong = (selectedSong - 1) % len(SONGS)
                    elif event.key == pygame.K_RIGHT and selectedSetting == 0:
                        selectedSong = (selectedSong + 1) % len(SONGS)
                    elif event.key == pygame.K_LEFT and selectedSetting == 1:
                        SCROLL_SPEED = round(max(0.05, SCROLL_SPEED - 0.05), 2)
                    elif event.key == pygame.K_RIGHT and selectedSetting == 1:
                        SCROLL_SPEED = min(1.0, round(SCROLL_SPEED + 0.05, 2))
                    elif (event.key == pygame.K_RIGHT  or event.key == pygame.K_LEFT) and selectedSetting == 2:
                        autoplay = not autoplay



                    elif event.key == pygame.K_UP:
                        selectedSetting = (selectedSetting - 1) % 3
                    elif event.key == pygame.K_DOWN:
                        selectedSetting = (selectedSetting + 1) % 3
                    

            songTitle = SONGS[selectedSong]["title"]
            songText = hudFont.render(f"Selected Song: {songTitle}", True, (255, 255, 255))
            scrollSpeedText = hudFont.render(f"Scroll Speed: {'0.25(Default)' if SCROLL_SPEED == 0.25 else f'{SCROLL_SPEED:.2f}'}", True, (255, 255, 255))
            autoplayText = hudFont.render(f"Autoplay: {'ON' if autoplay else 'OFF'}", True, (255, 255, 255))
            if selectedSetting == 0:
                songText = hudFont.render(f"> Selected Song: {songTitle}", True, (255, 255, 255))
            elif selectedSetting == 1:
                scrollSpeedText = hudFont.render(f"> Scroll Speed: {'0.25(Default)' if SCROLL_SPEED == 0.25 else f'{SCROLL_SPEED:.2f}'}", True, (255, 255, 255))
            elif selectedSetting == 2:
                autoplayText = hudFont.render(f"> Autoplay: {'ON' if autoplay else 'OFF'}", True, (255, 255, 255))
            screen.blit(songText, (SCREEN_WIDTH // 2 - songText.get_width() // 2, SCREEN_HEIGHT // 2 + title.get_height() // 2 + startText.get_height() + 10))
            screen.blit(scrollSpeedText, (SCREEN_WIDTH // 2 - scrollSpeedText.get_width() // 2, SCREEN_HEIGHT // 2 + title.get_height() // 2 + startText.get_height() + songText.get_height() + 10))
            screen.blit(autoplayText, (SCREEN_WIDTH // 2 - autoplayText.get_width() // 2, SCREEN_HEIGHT // 2 + title.get_height() // 2 + startText.get_height() + songText.get_height() + scrollSpeedText.get_height() + 10))
            pygame.display.flip()
            
            await asyncio.sleep(1 / 60)
        SONG = SONGS[selectedSong]
        msPerBeat = 60000 / SONG["bpm"]
        notes = [
            {"time": 2000 + beat * msPerBeat, "lane": lane, "hit": False, "missed": False, "endTime": 2000 + (beat + holdBeats) * msPerBeat, "holding": False}
            for beat, lane, holdBeats in SONG["notes"]
        ]
        songDur = max((n["endTime"] for n in notes), default=0) + 1500
        for i in range(0, 3):
            countdownText = font.render(str(3 - i), True, (255, 255, 255))
            screen.fill((0, 0, 0))
            screen.blit(countdownText, (SCREEN_WIDTH // 2 - countdownText.get_width() // 2, SCREEN_HEIGHT // 2 - countdownText.get_height() // 2))
            pygame.display.flip()
            await asyncio.sleep(1)
        startTime = pygame.time.get_ticks()
        nextBeatMs = 2000.0
        beatCount = 0
        beatIntervalsMs = 60000 / SONG["bpm"]
        leftArrow = font.render("D", True, (255, 255, 255))
        rightArrow = font.render("F", True, (255, 255, 255))
        upArrow = font.render("J", True, (255, 255, 255))
        downArrow = font.render("K", True, (255, 255, 255))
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
                        for note in notes:
                            if note["lane"] == key and not note["hit"] and not note["missed"]:
                                scoreTime = abs(currentTime - note["time"])
                                if scoreTime <= GOOD_HIT_WINDOW:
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
                                        SONG["holdSounds"][note["lane"]].play(-1)
                                    else:
                                        SONG["laneSounds"][key].play()
                                    if scoreTime <= PERFECT_HIT_WINDOW:
                                        perfect += 1
                                        score += 300
                                        judgment, judgmentColor, judgmentTime = "PERFECT!", (0, 255, 200), currentTime
                                    else:
                                        good += 1
                                        score += 100
                                        judgment, judgmentColor, judgmentTime = "GOOD", (100, 255, 100), currentTime
                                    combo += 1
                                    if combo > maxCombo:
                                        maxCombo = combo
                                    break
                elif event.type == pygame.KEYUP:
                    if event.key in KEYS:
                        key = KEYS[event.key]
                        for note in notes:
                            if note["lane"] == key and note["holding"]:
                                note["holding"] = False
                                SONG["holdSounds"][note["lane"]].stop()
                                if currentTime < note["endTime"] - GOOD_HIT_WINDOW:
                                    combo = 0
                                    judgment, judgmentColor, judgmentTime = "MISS", (255, 80, 80), currentTime
                                    timingText = ""
                                break
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    # Pause
                    pauseStart = pygame.time.get_ticks()
                    for sound in SONG["holdSounds"]:
                        sound.stop()
                    for sound in SONG["laneSounds"]:
                        sound.stop()
                    for sound in SONG["bassSounds"]:
                        sound.stop()
                    paused = True
                    while paused:
                        screen.fill((0, 0, 0))
                        pauseText = font.render("Paused", True, (255, 255, 255))
                        screen.blit(pauseText, (SCREEN_WIDTH // 2 - pauseText.get_width() // 2, SCREEN_HEIGHT // 2 - pauseText.get_height() // 2))
                        resumeText = hudFont.render("Press Enter to Resume", True, (255, 255, 255))
                        screen.blit(resumeText, (SCREEN_WIDTH // 2 - resumeText.get_width() // 2, SCREEN_HEIGHT // 2 + pauseText.get_height() // 2 + 10))
                        pygame.display.flip()
                        for event in pygame.event.get():
                            if event.type == pygame.QUIT:
                                pygame.quit()
                                sys.exit()
                            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                                startTime += pygame.time.get_ticks() - pauseStart
                                paused = False
                                break
                        await asyncio.sleep(1 / 60)


            # 2. Movement and game logic
            for note in notes:
                if not note["hit"] and not note["missed"]:
                    if autoplay:
                        if currentTime >= note["time"]:
                                        note["hit"] = True
                                        laneFeedback[note["lane"]] = currentTime
                                        if note["endTime"] > note["time"]:
                                            note["holding"] = True
                                            SONG["holdSounds"][note["lane"]].play(-1)
                                        else:
                                            SONG["laneSounds"][note["lane"]].play()
                                        score += 300
                                        perfect += 1
                                        combo += 1
                                        if combo > maxCombo:
                                            maxCombo = combo
                                        judgment, judgmentColor, judgmentTime = "PERFECT!", (0, 255, 200), currentTime
                                        
                    if currentTime - note["time"] > GOOD_HIT_WINDOW:
                        note["missed"] = True
                        missed += 1
                        combo = 0
                        judgment, judgmentColor, judgmentTime = "MISS", (255, 80, 80), currentTime
                        timingText = ""
                elif note["holding"]:
                    score += 5
                    laneFeedback[note["lane"]] = currentTime
                    if currentTime > note["endTime"]:
                        note["holding"] = False
                        SONG["holdSounds"][note["lane"]].stop()
                        score += 200
                        judgment, judgmentColor, judgmentTime = "HELD!", (0, 255, 200), currentTime
            if currentTime >= nextBeatMs:
                if beatCount % 2 == 0:
                    kickSound.play()
                else:
                    snareSound.play()
                SONG["bassNotes"][(beatCount // SONG.get("beatsPerBass", 1)) % len(SONG["bassNotes"])].play()
                beatCount += 1
                nextBeatMs += beatIntervalsMs

            # 3. Rendering
            screen.fill((0, 0, 0))
            progress = min(1.0, max(0.0, currentTime / songDur if songDur > 0 else 0))
            pygame.draw.rect(screen, (40, 40, 40), (0, 0, SCREEN_WIDTH, 20))
            pygame.draw.rect(screen, (0, 255, 200), (0, 0, SCREEN_WIDTH * progress, 20))
            scoreText = hudFont.render(f"Perfect: {perfect} Good: {good} Missed: {missed} Combo: {combo}", True, (255, 255, 255))
            fontSurf = pygame.Surface((SCREEN_WIDTH, 100), pygame.SRCALPHA)

            for i in range(4):
                if currentTime - laneFeedback[i] < 100:
                    pygame.draw.rect(screen, (60, 60, 60), (i * SCREEN_WIDTH // 4, 0, SCREEN_WIDTH // 4, SCREEN_HEIGHT))
                pygame.draw.rect(screen, LANE_COLORS[i], (i * SCREEN_WIDTH // 4 + 10, yHitValue - 10, SCREEN_WIDTH // 4 - 20, 20), 5)

            lineThickness = 10 if currentTime - judgmentTime < 100 else 5
            pygame.draw.line(screen, (255, 255, 255), (0, yHitValue), (SCREEN_WIDTH, yHitValue), lineThickness)
            fontSurf.blit(leftArrow, (SCREEN_WIDTH // 4 * 0 + SCREEN_WIDTH // 8 - leftArrow.get_width() // 2, 50 - leftArrow.get_height() // 2))
            fontSurf.blit(upArrow, (SCREEN_WIDTH // 4 * 1 + SCREEN_WIDTH // 8 - upArrow.get_width() // 2, 50 - upArrow.get_height() // 2))
            fontSurf.blit(downArrow, (SCREEN_WIDTH // 4 * 2 + SCREEN_WIDTH // 8 - downArrow.get_width() // 2, 50 - downArrow.get_height() // 2))
            fontSurf.blit(rightArrow, (SCREEN_WIDTH // 4 * 3 + SCREEN_WIDTH // 8 - rightArrow.get_width() // 2, 50 - rightArrow.get_height() // 2))

            screen.blit(fontSurf, (0, SCREEN_HEIGHT - 110))
            screen.blit(scoreText, (SCREEN_WIDTH // 2 - scoreText.get_width() // 2, 26))    
            for x in xDividers:
                pygame.draw.line(screen, (255, 255, 255), (x, 0), (x, SCREEN_HEIGHT), 2)
            
            for note in notes:

                dist = note["time"] - currentTime
                y = yHitValue - (dist * SCROLL_SPEED)
                endDist = note["endTime"] - currentTime
                endY = yHitValue - (endDist * SCROLL_SPEED)
                if 0 < y < SCREEN_HEIGHT and not note["hit"]:
                    pygame.draw.rect(
                        screen,
                        LANE_COLORS[note["lane"]],
                        (note["lane"] * SCREEN_WIDTH // 4 + 10, y - 10, SCREEN_WIDTH // 4 - 20, 20)
                    )
                if note["endTime"] > note["time"] and (not note["hit"] or note["holding"]) and not note["missed"]:
                    bottom = yHitValue if note["holding"] else y
                    if bottom > endY:
                        pygame.draw.rect(
                            screen,
                            LANE_COLORS[note["lane"]],
                            (note["lane"] * SCREEN_WIDTH // 4 + 40, endY, SCREEN_WIDTH // 4 - 80, bottom - endY)
                        )
            if currentTime - judgmentTime < 300:
                if timingText:
                    tText = hudFont.render(timingText, True, timingColor)
                    screen.blit(tText, (SCREEN_WIDTH // 2 - tText.get_width() // 2, yHitValue - 90))
                jText = hudFont.render(judgment, True, judgmentColor)
                screen.blit(jText, (SCREEN_WIDTH // 2 - jText.get_width() // 2, yHitValue - 60))
            pygame.display.flip()
            await asyncio.sleep(1 / 60)
            endTime = max((n["endTime"] for n in notes), default=0) + 1500
            if currentTime > endTime:
                totalNotes = len(notes)
                accuracy = ((perfect + good) / totalNotes * 100) if totalNotes > 0 else 100.0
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
                break



        endScreen = True
        while endScreen:
            screen.fill((0, 0, 0))
            endText = font.render("Game Over", True, (255, 255, 255))
            screen.blit(endText, (SCREEN_WIDTH // 2 - endText.get_width() // 2, SCREEN_HEIGHT // 2 - endText.get_height() // 2))
            gradeText = hudFont.render(f"Grade: {grade}", True, (255, 255, 255))
            screen.blit(gradeText, (SCREEN_WIDTH // 2 - gradeText.get_width() // 2, SCREEN_HEIGHT // 2 + endText.get_height() // 2 + 10))
            summaryText = hudFont.render(f"Perfect: {perfect} Good: {good} Missed: {missed} Combo: {combo} Max Combo: {maxCombo} Score: {score}", True, (255, 255, 255))
            screen.blit(summaryText, (SCREEN_WIDTH // 2 - summaryText.get_width() // 2, SCREEN_HEIGHT // 2 + endText.get_height() // 2 + gradeText.get_height() + 10))
            restartText = hudFont.render("Press Enter to Restart", True, (255, 255, 255))
            screen.blit(restartText, (SCREEN_WIDTH // 2 - restartText.get_width() // 2, SCREEN_HEIGHT // 2 + endText.get_height() // 2 + summaryText.get_height() + gradeText.get_height() + 20))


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
