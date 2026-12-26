"""Small synthesized interface and combat sounds. Audio is optional."""
from array import array
import math
import random

import pygame


class SoundEffects:
    def __init__(self):
        self.sounds = {}
        self.volume = .45
        self.muted = False
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(frequency=22050, size=-16, channels=2)
            rate, size, channels = pygame.mixer.get_init()
            if size != -16:
                return
            # Start frequency, end frequency, seconds, noise amount.
            recipes = {
                "menu": (620, 830, .07, 0),
                "light": (240, 90, .10, .28),
                "heavy": (150, 55, .18, .4),
                "block": (720, 260, .13, .25),
                "special": (180, 880, .32, .15),
                "dodge": (420, 120, .13, .12),
                "round": (440, 660, .25, 0),
                "ko": (180, 45, .4, .22),
            }
            rng = random.Random(14)
            for name, (start, end, seconds, noise) in recipes.items():
                samples = array("h")
                phase = 0.0
                count = int(rate*seconds)
                for i in range(count):
                    t = i/count
                    phase += math.tau*(start+(end-start)*t)/rate
                    wave = (1-noise)*math.sin(phase) + noise*rng.uniform(-1, 1)
                    envelope = min(1, t*35) * (1-t)**2
                    sample = int(10000*wave*envelope)
                    samples.extend([sample]*channels)
                self.sounds[name] = pygame.mixer.Sound(buffer=samples)
        except (pygame.error, OSError):
            self.sounds.clear()

    def play(self, name):
        if not self.muted and name in self.sounds:
            try:
                sound = self.sounds[name]
                sound.set_volume(self.volume)
                sound.play()
            except pygame.error:
                pass
