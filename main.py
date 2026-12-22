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
    pygame.mixer.pre_init(44100, -16, 1, 512)
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Rhythm Game")
    def generateNote(targetTime):
        return {
            "time": targetTime,
            "hit": False,
            "lane": random.randint(0, 3),
            "missed": False,
        }
    def createPianoNote(frequency, duration=1.0, sampleRate=44100):
        samples = array.array("h")
        totalSamples = int(duration * sampleRate)
        for i in range(totalSamples):
            t = i / sampleRate
            wave = math.sin(2 * math.pi * frequency * t)
            decay = math.exp(-3.5 * t)
            sampleValue = int(wave * decay * 32767)
            samples.append(sampleValue)
        return pygame.mixer.Sound(buffer=samples)
    def createHitSound(duration=0.06, sampleRate=44100, hertz=800):
        samples = array.array("h")
        for i in range(int(duration * sampleRate)):
            t = i / sampleRate
            wave = math.sin(2 * math.pi * hertz * t) * math.exp(-60 * t)
            samples.append(int(wave * 32767))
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
            samples.append(int((tone * (1 - noise) + dirty) * env * 22000))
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
    SONGS = [
        {
            "title": "Fast Paced",
            "bpm": 100,
            "notes": [
                (0, 0), (0.5, 1), (1, 2), (1.5, 3),
                (2, 2), (2.5, 1), (3, 0), (3.5, 2),
                (4, 0), (4, 2), (5, 1), (5, 3),
                (6, 0), (6.5, 2), (7, 1), (7.5, 3),
                (8, 0), (8, 3),
            ],
        },


    ]
    selectedSong = 0

    while True:
        # notes = [generateNote(i * 500 + 2000) for i in range(20)]



        # GAME CONSTANTS
        yHitValue = SCREEN_HEIGHT - 150
        SCROLL_SPEED = 0.25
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
        judgmentColor = (255, 255, 255)
        judgmentTime = -1000
        waiting = True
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
                    if event.key == pygame.K_LEFT:
                        selectedSong = (selectedSong - 1) % len(SONGS)
                    elif event.key == pygame.K_RIGHT:
                        selectedSong = (selectedSong + 1) % len(SONGS)
            songTitle = SONGS[selectedSong]["title"]
            songText = hudFont.render(f"Selected Song: {songTitle}", True, (255, 255, 255))
            screen.blit(songText, (SCREEN_WIDTH // 2 - songText.get_width() // 2, SCREEN_HEIGHT // 2 + title.get_height() // 2 + startText.get_height() + 20))
            pygame.display.flip()
            
            await asyncio.sleep(1 / 60)
        SONG = SONGS[selectedSong]
        msPerBeat = 60000 / SONG["bpm"]
        notes = [
            {"time": 2000 + beat * msPerBeat, "lane": lane, "hit": False, "missed": False}
            for beat, lane in SONG["notes"]
        ]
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
        leftArrow = font.render("◀", True, (255, 255, 255))
        rightArrow = font.render("▶", True, (255, 255, 255))
        upArrow = font.render("▲", True, (255, 255, 255))
        downArrow = font.render("▼", True, (255, 255, 255))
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


                        hitSound.play()
                        laneFeedback[key] = currentTime
                        for note in notes:
                            if note["lane"] == key and not note["hit"] and not note["missed"]:
                                scoreTime = abs(currentTime - note["time"])
                                if scoreTime <= GOOD_HIT_WINDOW:

                                    note["hit"] = True
                                    laneSounds[key].play()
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


            # 2. Movement and game logic
            for note in notes:
                if not note["hit"] and not note["missed"]:
                    if currentTime - note["time"] > GOOD_HIT_WINDOW:
                        note["missed"] = True
                        missed += 1
                        combo = 0
                        judgment, judgmentColor, judgmentTime = "MISS", (255, 80, 80), currentTime
            if currentTime >= nextBeatMs:
                if beatCount % 2 == 0:
                    kickSound.play()
                else:
                    snareSound.play()
                bassNotes[beatCount % len(bassNotes)].play()
                beatCount += 1
                nextBeatMs += beatIntervalsMs
            # 3. Rendering
            screen.fill((0, 0, 0))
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
            screen.blit(scoreText, (SCREEN_WIDTH // 2 - scoreText.get_width() // 2, 10))    
            for x in xDividers:
                pygame.draw.line(screen, (255, 255, 255), (x, 0), (x, SCREEN_HEIGHT), 2)
            
            for note in notes:
                dist = note["time"] - currentTime
                y = yHitValue - (dist * SCROLL_SPEED)
                if 0 < y < SCREEN_HEIGHT and not note["hit"]:
                    pygame.draw.rect(
                        screen,
                        LANE_COLORS[note["lane"]],
                        (note["lane"] * SCREEN_WIDTH // 4 + 10, y - 10, SCREEN_WIDTH // 4 - 20, 20)
                    )
            if currentTime - judgmentTime < 300:
                jText = hudFont.render(judgment, True, judgmentColor)
                screen.blit(jText, (SCREEN_WIDTH // 2 - jText.get_width() // 2, yHitValue - 60))
            pygame.display.flip()
            await asyncio.sleep(1 / 60)
            endTime = max((n["time"] for n in notes), default=0) + 1500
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
