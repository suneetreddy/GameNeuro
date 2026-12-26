"""Procedural city scenery shared by menus and the arena preview."""
import math
import random
import pygame
from game.config import WIDTH, HEIGHT, CYAN, PINK


class City:
    def __init__(self):
        rng = random.Random(42)
        self.layers = []
        self.lights = []
        for layer, base in enumerate(((19, 25, 53), (23, 30, 57), (22, 30, 49))):
            image = pygame.Surface((WIDTH + 160, HEIGHT), pygame.SRCALPHA)
            x = 0
            while x < WIDTH + 160:
                w = rng.randint(35, 88) + layer * 10
                top = rng.randint(235, 340) + layer * 49
                pygame.draw.rect(image, base, (x, top, w, HEIGHT - top))
                pygame.draw.line(image, (47, 58, 88), (x, top), (x+w-1, top), 2)
                if rng.random() < .55:
                    pygame.draw.line(image, base, (x+w//2, top), (x+w//2, top-22), 3)
                for wx in range(x+8, x+w-5, 12):
                    for wy in range(top+13, 595, 17):
                        if rng.random() < .36:
                            color = rng.choice(((43, 85, 107), (81, 48, 94), (67, 78, 105)))
                            pygame.draw.rect(image, color, (wx, wy, 4, 7))
                            if layer == 2 and rng.random() < .12:
                                self.lights.append((wx, wy, rng.random()*6))
                x += w + rng.randint(3, 12)
            self.layers.append(image)
        self.sky = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            t = y / HEIGHT
            pygame.draw.line(self.sky, (int(8+23*t), int(12+11*t), int(30+27*t)), (0,y), (WIDTH,y))
        self.scanlines = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(0, HEIGHT, 5):
            pygame.draw.line(self.scanlines, (0,0,0,28), (0,y), (WIDTH,y))
        self.stars = [(rng.randrange(WIDTH), rng.randrange(220)) for _ in range(95)]
        self.particles = [(rng.randrange(WIDTH), rng.randrange(HEIGHT), rng.random()*6) for _ in range(40)]

    def draw(self, surface, time, scanlines=False):
        surface.blit(self.sky, (0,0))
        for x,y in self.stars:
            pygame.draw.circle(surface, (77, 91, 127), (x,y), 1)
        # A distant atmospheric disc.
        pygame.draw.circle(surface, (55, 37, 83), (1000, 160), 76, 2)
        pygame.draw.circle(surface, (40, 33, 69), (1000, 160), 65, 1)
        for i, layer in enumerate(self.layers):
            offset = int(45 + math.sin(time*.18+i)* (8+i*7))
            surface.blit(layer, (-offset, 0))
        for x,y,p in self.lights:
            if math.sin(time*1.6+p) > .35:
                pygame.draw.rect(surface, (52, 133, 153), (x-45,y,4,5))
        for x,y,p in self.particles:
            xx = int((x + time*8 + 10*math.sin(time+p)) % WIDTH)
            yy = int((y - time*5) % HEIGHT)
            pygame.draw.circle(surface, (75, 119, 140), (xx,yy), 1)
        if scanlines:
            surface.blit(self.scanlines, (0,0))


class NeonDistrict:
    def draw(self, surface, city, time, scanlines):
        city.draw(surface, time, scanlines)
        pygame.draw.rect(surface, (13, 19, 34), (0, 560, WIDTH, 160))
        pygame.draw.line(surface, CYAN, (0,560), (WIDTH,560), 2)
        for x in range(-400, 1700, 90):
            pygame.draw.line(surface, (37, 53, 73), (640+(x-640)//3, 562), (x, 720), 1)
        for y in (578, 603, 640, 690):
            pygame.draw.line(surface, (39, 50, 70), (0,y), (WIDTH,y), 1)
        for x in range(20, WIDTH, 120):
            pygame.draw.line(surface, PINK if x%240 < 120 else CYAN, (x,566), (x+45,566), 2)
