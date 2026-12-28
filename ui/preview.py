"""Original fighter previews shared by the menu and selection screen."""
from functools import lru_cache
import math
import pygame

from fighters.physics import Motion
from fighters.rendering import oriented_sprite


@lru_cache(maxsize=96)
def preview_art(spec, frame, size):
    art = oriented_sprite(spec, Motion.IDLE, frame, 1)
    bounds = art.get_bounding_rect()
    art = art.subsurface(bounds)
    height = size[1]
    return pygame.transform.scale(art, (round(art.get_width()*height/art.get_height()), height))


def preview(surface, rect, spec, time, ui):
    r = pygame.Rect(rect)
    ui.panel(surface, r, spec.accent)
    center = (r.centerx, r.bottom-35)
    pygame.draw.ellipse(surface, (24, 43, 63), (center[0]-r.width//3, center[1]-14, r.width*2//3, 28))
    for n in range(3):
        width = r.width*2//3-n*24
        pygame.draw.ellipse(surface, (42, 75, 94), (center[0]-width//2, center[1]-12+n*3, width, 23-n*6), 1)
    height = r.height-60
    width = round(height*232/276)
    frame = int(time*5) % 12
    art = preview_art(spec, frame, (width, height))
    surface.blit(art, (r.centerx-art.get_width()//2, r.bottom-height-25))
