"""Live match HUD with a trailing health bar."""
import pygame
from game.config import CYAN, PINK, WHITE, SILVER
from game.combat import Action


class Hud:
    def __init__(self, interface):
        self.ui = interface
        self.trails = {}
        self.last_time = None
        self.icons = {}
        from fighters.characters import FIGHTERS, draw_portrait
        for spec in FIGHTERS:
            portrait = pygame.Surface((72, 72), pygame.SRCALPHA)
            draw_portrait(portrait, (36, 51), spec, .47)
            self.icons[spec.name] = portrait

    def draw(self, surface, match):
        ui = self.ui
        dt = max(0, min(.1, match.elapsed-self.last_time)) if self.last_time is not None else 0
        self.last_time = match.elapsed
        for index, (fighter, x, accent) in enumerate(((match.player, 32, match.player.spec.accent), (match.opponent, 786, match.opponent.spec.accent))):
            key = fighter.spec.name
            trail = self.trails.get(key, fighter.health)
            trail = fighter.health if fighter.health >= trail else max(fighter.health, trail-35*dt)
            self.trails[key] = trail
            ui.panel(surface, (x, 20, 462, 89), accent)
            surface.blit(self.icons[fighter.spec.name], (x+5, 28))
            ui.label(surface, fighter.spec.name, (x+82, 26), 24, WHITE)
            ui.label(surface, f"{fighter.health:.0f}", (x+397, 29), 18, SILVER)
            pygame.draw.rect(surface, (33, 46, 65), (x+82, 57, 362, 15))
            pygame.draw.rect(surface, (255, 181, 96), (x+82, 57, int(362*trail/100), 15))
            health_color = (255, 75, 95) if fighter.health <= 25 else accent
            pygame.draw.rect(surface, health_color, (x+82, 57, int(362*fighter.health/100), 15))
            pygame.draw.rect(surface, (33, 46, 65), (x+82, 80, 362, 6))
            stamina_color = (255, 181, 96) if fighter.stamina < 20 else (133, 77, 230)
            pygame.draw.rect(surface, stamina_color, (x+82, 80, int(362*fighter.stamina/100), 6))
            ui.label(surface, f"STAMINA {fighter.stamina:.0f}", (x+82, 88), 14, SILVER)
            cooldown = match.combatants[index].cooldowns.get(Action.SPECIAL, 0)
            ui.label(surface, "SPECIAL READY" if cooldown <= 0 and fighter.stamina >= 38 else "SPECIAL CHARGING",
                     (x+265, 88), 14, accent if cooldown <= 0 else SILVER)
        ui.panel(surface, (516, 20, 248, 89))
        import math
        timer = f"{math.ceil(match.remaining):02d}"
        ui.label(surface, timer, (609, 24), 48, WHITE)
        ui.label(surface, f"ROUND {match.round_number}  {match.wins[0]}:{match.wins[1]}", (548, 78), 18, CYAN)
        for index, combat in enumerate(match.combatants):
            if combat.combo_count >= 2 and combat.combo_left > 0:
                x = 55 if index == 0 else 975
                ui.panel(surface, (x, 150, 245, 52), match.fighters[index].spec.accent)
                ui.label(surface, f"{combat.combo_count} HIT CHAIN", (x+15, 160), 24,
                         match.fighters[index].spec.accent)
