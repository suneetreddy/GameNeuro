"""Small synthesized interface and combat sounds. Audio is optional."""
from array import array
import math
import random

import pygame


class SoundEffects:
    def __init__(self):
        self.sounds = {}
        self.music = None
        self.music_channel = None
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
                "victory": (440, 880, .45, 0),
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

    def start_music(self, volume):
        """Synthesize a short original electronic loop when the mixer is available."""
        try:
            init = pygame.mixer.get_init()
            if not init or init[1] != -16:
                return
            rate, _, channels = init
            if self.music is None:
                samples = array("h")
                notes = (110, 164.81, 130.81, 196, 110, 146.83, 130.81, 98)
                beat = .25
                for i in range(int(rate * beat * len(notes))):
                    t = i / rate
                    step = min(len(notes)-1, int(t/beat))
                    local = t-step*beat
                    env = min(1, local*90) * max(0, 1-local/beat)**2
                    tone = math.sin(math.tau*notes[step]*t) + .3*math.sin(math.tau*notes[step]*2*t)
                    kick = math.sin(math.tau*(55*local + 2*(1-math.exp(-local*35)))) * math.exp(-local*24)
                    sample = int(3200 * (env*tone + .5*kick))
                    samples.extend([sample]*channels)
                self.music = pygame.mixer.Sound(buffer=samples)
            if self.music_channel is None or not self.music_channel.get_busy():
                self.music_channel = self.music.play(loops=-1)
            self.set_music_volume(volume)
        except (pygame.error, OSError):
            pass

    def set_music_volume(self, volume):
        if self.music_channel:
            self.music_channel.set_volume(0 if self.muted else volume)

    def play(self, name):
        if not self.muted and name in self.sounds:
            try:
                sound = self.sounds[name]
                sound.set_volume(self.volume)
                sound.play()
            except pygame.error:
                pass
