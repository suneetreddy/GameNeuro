"""Arena HUD with fixed Phase 1 values."""
import pygame
from game.config import CYAN, PINK, WHITE, SILVER


class Hud:
    def __init__(self, interface):
        self.ui = interface
        self.icons = {}
        from fighters.characters import FIGHTERS, draw_portrait
        for spec in FIGHTERS:
            portrait = pygame.Surface((72, 72), pygame.SRCALPHA)
            draw_portrait(portrait, (36, 51), spec, .47)
            self.icons[spec.name] = portrait

    def draw(self, surface, match):
        ui = self.ui
        for fighter, x, accent in ((match.player, 32, match.player.spec.accent), (match.opponent, 786, match.opponent.spec.accent)):
            ui.panel(surface, (x, 20, 462, 89), accent)
            surface.blit(self.icons[fighter.spec.name], (x+5, 28))
            ui.label(surface, fighter.spec.name, (x+82, 26), 24, WHITE)
            ui.label(surface, "100", (x+397, 29), 18, SILVER)
            pygame.draw.rect(surface, (33, 46, 65), (x+82, 57, 362, 15))
            pygame.draw.rect(surface, accent, (x+82, 57, int(362*fighter.health/100), 15))
            pygame.draw.rect(surface, (33, 46, 65), (x+82, 80, 362, 6))
            pygame.draw.rect(surface, (133, 77, 230), (x+82, 80, int(362*fighter.stamina/100), 6))
            ui.label(surface, "STAMINA", (x+82, 88), 14, SILVER)
        ui.panel(surface, (516, 20, 248, 89))
        import math
        timer = f"{math.ceil(match.remaining):02d}"
        ui.label(surface, timer, (609, 24), 48, WHITE)
        ui.label(surface, "ROUND  1", (590, 78), 18, CYAN)
