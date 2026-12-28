"""Headless checks for cached art and quality-dependent scenery."""
import pygame

from arenas.city import City
from fighters.characters import FIGHTERS
from fighters.physics import Motion
from fighters.rendering import oriented_sprite, sprite
from game.engine import Game


def test_sprite_orientation_and_transparency():
    pygame.init()
    try:
        for spec in FIGHTERS:
            art = sprite(spec, Motion.IDLE, 0)
            assert art.get_at((0, 0)).a == 0
            assert art.get_bounding_rect().height > 150
            assert oriented_sprite(spec, Motion.IDLE, 0, 1) is art
            assert oriented_sprite(spec, Motion.IDLE, 0, -1).get_size() == art.get_size()
    finally:
        pygame.quit()


def test_quality_and_window_sizes_render():
    game = Game()
    try:
        for quality in ("Low", "Medium", "High"):
            game.settings.quality = quality
            game.display = pygame.Surface((800, 600))
            game.draw(1/60)
            assert game.city.quality == quality
            assert game.logical_pos((400, 300)) == (640, 360)
    finally:
        pygame.quit()
