"""Arena presentation composed from the existing city and fighter art."""
from arenas.city import NeonDistrict
from fighters.rendering import draw_fighter
from game.match import FLOOR_Y, LEFT_BOUND, RIGHT_BOUND
from game.config import CYAN, PINK
import math
import pygame


class ArenaScene:
    def __init__(self):
        self.district = NeonDistrict()

    def draw(self, surface, city, match, scanlines, ui):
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
        for fighter in sorted((match.player, match.opponent), key=lambda f: f.elevation, reverse=True):
            draw_fighter(surface, fighter, FLOOR_Y)
