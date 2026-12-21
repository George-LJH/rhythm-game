from typing import Any
import asyncio
import sys
# pyrefly: ignore[missing-import]
import pygame
# pyrefly: ignore[missing-import]
import js
import random
import time
async def main():
    SCREEN_WIDTH, SCREEN_HEIGHT = 1280, 720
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
    notes = [generateNote(i * 500 + 2000) for i in range(1000)]

    # GAME CONSTANTS
    yHitValue = SCREEN_HEIGHT - 150
    SCROLL_SPEED = 0.5 
    xDividers = [SCREEN_WIDTH // 4 * i for i in range(1, 4)]
    font = pygame.font.Font("JetBrainsMono.ttf", 48)
    # X divider order: L, U, D, R
    KEYS: dict[Any, int] = {
        pygame.K_UP: 1,
        pygame.K_DOWN: 2,
        pygame.K_LEFT: 0,
        pygame.K_RIGHT: 3,
    }
    GOOD_HIT_WINDOW = 100
    PERFECT_HIT_WINDOW = 50
    good = 0
    perfect = 0
    missed = 0
    combo = 0
    for i in range(0, 3):
        countdownText = font.render(str(3 - i), True, (255, 255, 255))
        screen.fill((0, 0, 0))
        screen.blit(countdownText, (SCREEN_WIDTH // 2 - countdownText.get_width() // 2, SCREEN_HEIGHT // 2 - countdownText.get_height() // 2))
        pygame.display.flip()
        await asyncio.sleep(1)
    startTime = pygame.time.get_ticks()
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
                    for note in notes:
                        if note["lane"] == key and not note["hit"]:
                            scoreTime = abs(currentTime - note["time"])
                            if scoreTime <= GOOD_HIT_WINDOW:

                                note["hit"] = True
                                if scoreTime <= PERFECT_HIT_WINDOW:
                                    perfect += 1
                                else:
                                    good += 1
                                combo += 1
                                break


        # 2. Movement and game logic
        for note in notes:
            if not note["hit"] and not note["missed"]:
                if currentTime - note["time"] > GOOD_HIT_WINDOW:
                    note["missed"] = True
                    missed += 1
                    combo = 0
        # 3. Rendering
        screen.fill((0, 0, 0))
        pygame.draw.line(screen, (255, 255, 255), (0, yHitValue), (SCREEN_WIDTH, yHitValue), 5)
        scoreText = font.render(f"Perfect: {perfect} Good: {good} Missed: {missed} Combo: {combo}", True, (255, 255, 255))
        fontSurf = pygame.Surface((SCREEN_WIDTH, 100), pygame.SRCALPHA)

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
                pygame.draw.rect(screen, (255, 0, 0), (note["lane"] * SCREEN_WIDTH // 4 + 10, y, SCREEN_WIDTH // 4 - 20, 20))
        pygame.display.flip()

        await asyncio.sleep(1 / 60)


asyncio.run(main())
