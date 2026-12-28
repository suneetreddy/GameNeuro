"""Reusable interface drawing and pointer navigation."""
import math
import pygame
from game.config import CYAN, PINK, WHITE, SILVER


class Interface:
    def __init__(self):
        self.fonts = {}
        for size in (14, 16, 18, 20, 24, 30, 38, 48, 72, 88):
            self.fonts[size] = pygame.font.SysFont("consolas", size, bold=size >= 24)
        self.buttons = []
        self.hover = None
        self.amount = {}

    def label(self, surface, text, pos, size=20, color=WHITE):
        surface.blit(self.fonts[size].render(text, True, color), pos)

    def panel(self, surface, rect, accent=CYAN):
        r = pygame.Rect(rect)
        panel = pygame.Surface(r.size, pygame.SRCALPHA)
        panel.fill((11, 19, 37, 232))
        surface.blit(panel, r)
        pygame.draw.rect(surface, (45, 66, 89), r, 1)
        pygame.draw.line(surface, accent, r.topleft, (r.x+36,r.y), 2)

    def button(self, surface, rect, label, action, dt, active=False):
        r = pygame.Rect(rect)
        focused = len(self.buttons) == getattr(self, "focus", -1)
        self.buttons.append((r, action))
        hovered = r.collidepoint(getattr(self, "pointer", pygame.mouse.get_pos())) or active or focused
        value = self.amount.get(action, 0.0)
        value += (float(hovered)-value)*min(1, dt*12)
        self.amount[action] = value
        fill = (int(18+value*12), int(29+value*28), int(48+value*30))
        pygame.draw.rect(surface, fill, r)
        color = tuple(int(a+(b-a)*value) for a,b in zip((50,75,99), CYAN))
        pygame.draw.rect(surface, color, r, 1)
        pygame.draw.rect(surface, CYAN if hovered else (51,94,112), (r.x,r.y,3,r.height))
        self.label(surface, label, (r.x+18,r.y+(r.height-24)//2), 24, WHITE if hovered else SILVER)
        self.label(surface, "›", (r.right-27,r.y+(r.height-24)//2), 24, color)

    def hit(self, pos):
        return next((action for rect, action in self.buttons if rect.collidepoint(pos)), None)
