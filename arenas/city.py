"""Procedural city scenery shared by menus and the arena preview."""
import math
import random
import pygame
from game.config import WIDTH, HEIGHT, CYAN, PINK


class City:
    def __init__(self):
        self.quality = "Medium"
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
        self.traffic = [(rng.randrange(WIDTH), rng.randint(300, 415), rng.random()*2) for _ in range(12)]
        self.rain = [(rng.randrange(WIDTH), rng.randrange(HEIGHT)) for _ in range(95)]
        self.signs = [(115, 325, "KAIRO"), (430, 365, "ION 09"), (830, 320, "NOVA"), (1080, 380, "NIGHT")]
        self.sign_font = pygame.font.SysFont("consolas", 15, bold=True)
        self.sign_art = [self.sign_font.render(text, True, CYAN if i%2 == 0 else PINK)
                         for i, (_, _, text) in enumerate(self.signs)]
        self.atmosphere = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(180, 510):
            alpha = int(18 * math.sin((y-180)/330*math.pi))
            pygame.draw.line(self.atmosphere, (105, 65, 170, alpha), (0,y), (WIDTH,y))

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
        for i, ((x, y, _), art) in enumerate(zip(self.signs, self.sign_art)):
            pygame.draw.rect(surface, (16, 25, 45), (x-4, y-2, art.get_width()+8, 19))
            surface.blit(art, (x,y))
        if self.quality != "Low":
            surface.blit(self.atmosphere, (0,0))
            for x,y,speed in self.traffic:
                xx = int((x+time*(25+speed*24)) % (WIDTH+30))-15
                pygame.draw.line(surface, (73, 145, 166), (xx,y), (xx-9,y), 2)
        for x,y,p in self.lights:
            if math.sin(time*1.6+p) > .35:
                pygame.draw.rect(surface, (52, 133, 153), (x-45,y,4,5))
        for x,y,p in self.particles if self.quality != "Low" else ():
            xx = int((x + time*8 + 10*math.sin(time+p)) % WIDTH)
            yy = int((y - time*5) % HEIGHT)
            pygame.draw.circle(surface, (75, 119, 140), (xx,yy), 1)
        if self.quality == "High":
            for x,y in self.rain:
                xx, yy = int((x-time*70) % WIDTH), int((y+time*280) % HEIGHT)
                pygame.draw.line(surface, (52, 79, 105), (xx,yy), (xx-2,yy+7), 1)
        if scanlines:
            surface.blit(self.scanlines, (0,0))


class NeonDistrict:
    def __init__(self):
        self.roof = pygame.Surface((WIDTH, 160))
        self.roof.fill((13, 19, 34))
        for x in range(-400, 1700, 90):
            pygame.draw.line(self.roof, (37, 53, 73), (640+(x-640)//3, 2), (x, 160), 1)
        for y in (18, 43, 80, 130):
            pygame.draw.line(self.roof, (39, 50, 70), (0,y), (WIDTH,y), 1)
        for x in range(20, WIDTH, 120):
            pygame.draw.line(self.roof, PINK if x%240 < 120 else CYAN, (x,6), (x+45,6), 2)
        pygame.draw.line(self.roof, CYAN, (0,0), (WIDTH,0), 2)

    def draw(self, surface, city, time, scanlines):
        city.draw(surface, time, scanlines)
        surface.blit(self.roof, (0,560))
