"""Arena presentation composed from the existing city and fighter art."""
from arenas.city import NeonDistrict
from fighters.rendering import draw_fighter
from game.match import FLOOR_Y, LEFT_BOUND, RIGHT_BOUND
from game.config import CYAN, PINK
from game.combat import Action, CombatPhase
from game.match import MatchPhase
from game.match import STEP
import math
import pygame


class ArenaScene:
    def __init__(self):
        self.district = NeonDistrict()
        self.shake_surface = None

    def draw(self, surface, city, match, scanlines, ui):
        shake = match.events and match.event_age < .12 and any(e.kind == "hit" for e in match.events)
        if shake:
            if self.shake_surface is None:
                self.shake_surface = pygame.Surface(surface.get_size())
            self.paint(self.shake_surface, city, match, scanlines, ui)
            amplitude = max(1, int(4 * (1-match.event_age/.12)))
            surface.fill((8,12,28))
            surface.blit(self.shake_surface, (int(math.sin(match.elapsed*180)*amplitude),
                                               int(math.cos(match.elapsed*145)*amplitude)))
        else:
            self.paint(surface, city, match, scanlines, ui)

    def paint(self, surface, city, match, scanlines, ui):
        t = match.elapsed
        self.district.draw(surface, city, t, scanlines)
        # Fictional rooftop signage and pulsing trim.
        for x, title, color in ((155, "KAIRO / 09", CYAN), (925, "ION WORKS", PINK)):
            ui.panel(surface, (x, 350, 180, 37), color)
            ui.label(surface, title, (x+12, 357), 18, color)
        glow = int(140 + 90*math.sin(t*2))
        for x in (LEFT_BOUND, RIGHT_BOUND):
            pygame.draw.line(surface, (glow, 80, 135), (x, 535), (x, 580), 3)
            pygame.draw.line(surface, CYAN, (x-8, 580), (x+8, 580), 2)
        for index in sorted(range(2), key=lambda i: match.fighters[i].elevation, reverse=True):
            fighter, combat = match.fighters[index], match.combatants[index]
            previous = match.previous_positions[index]
            alpha = max(0, min(1, match.accumulator/STEP)) if match.phase == MatchPhase.FIGHT else 1
            position = (previous[0]+(fighter.x-previous[0])*alpha,
                        previous[1]+(fighter.elevation-previous[1])*alpha)
            if combat.phase == CombatPhase.DODGE:
                for n in (3, 2, 1):
                    draw_fighter(surface, fighter, FLOOR_Y, combat, offset=fighter.facing*n*11,
                                 opacity=35+(3-n)*20, position=position)
            victory = match.round_winner == index and match.phase in (MatchPhase.RESULT, MatchPhase.FINISHED)
            draw_fighter(surface, fighter, FLOOR_Y, combat, victory, position=position)
            if combat.phase in (CombatPhase.STARTUP, CombatPhase.ACTIVE):
                x = int(fighter.x + fighter.facing*32)
                y = int(FLOOR_Y-fighter.elevation-105)
                if combat.attack == Action.SPECIAL:
                    radius = 8 + int(7*abs(math.sin(t*24)))
                    if fighter.spec.name == "NEON":
                        pygame.draw.circle(surface, fighter.spec.accent, (x,y), radius, 2)
                        pygame.draw.line(surface, fighter.spec.accent, (x,y),
                                         (x+fighter.facing*radius*3,y), 3)
                    else:
                        y += 40
                        pygame.draw.arc(surface, fighter.spec.accent,
                                        (x-radius*2,y-radius,radius*4,radius*2), 0, math.pi*1.7, 4)
                elif combat.phase == CombatPhase.ACTIVE:
                    pygame.draw.line(surface, fighter.spec.accent, (x,y+12),
                                     (x+fighter.facing*35,y-12), 3)
        for event in match.events:
            age = match.event_age
            if age > .45:
                continue
            target = match.fighters[event.defender]
            x, y = int(target.x), int(FLOOR_Y-target.elevation-100)
            color = target.spec.accent if event.kind == "block" else (255,225,175)
            for n in range(9):
                angle = n*math.tau/9 + event.attacker
                distance = 8 + age*(45+n*8)
                pos = (int(x+math.cos(angle)*distance), int(y+math.sin(angle)*distance+age*age*60))
                pygame.draw.circle(surface, color, pos, max(1, int(3*(1-age/.45))))
            ui.label(surface, f"{event.damage:.0f}", (x+12, int(y-30-age*65)), 20, color)
