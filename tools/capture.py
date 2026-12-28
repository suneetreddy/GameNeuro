"""Capture actual rendered screens with a deterministic, local headless match."""
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from game.engine import Game
from game.combat import Action, CombatPhase
from game.match import STEP


def main():
    output = Path("docs/screenshots")
    output.mkdir(parents=True, exist_ok=True)
    game = Game()
    try:
        game.time = 1
        game.draw(1/60)
        pygame.image.save(game.canvas, output / "menu.png")
        game.action("play")
        game.draw(1/60)
        pygame.image.save(game.canvas, output / "selection.png")
        game.action("confirm")
        for _ in range(600):
            match = game.match
            distance = abs(match.player.x-match.opponent.x)
            action = Action.HEAVY if distance < 120 else Action.NONE
            match.update(STEP, 1 if distance > 105 else 0, action=action)
            if match.combatants[0].phase == CombatPhase.ACTIVE:
                break
        game.draw(1/60)
        pygame.image.save(game.canvas, output / "gameplay.png")
    finally:
        game.collector = None
        pygame.quit()


if __name__ == "__main__":
    main()
