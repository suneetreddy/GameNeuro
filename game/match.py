"""Arena session state, independent of rendering."""
import math
from fighters.characters import FIGHTERS
from fighters.physics import Fighter, resolve_pair

LEFT_BOUND = 90
RIGHT_BOUND = 1190
FLOOR_Y = 560
ROUND_SECONDS = 60.0


class Match:
    def __init__(self, selected=0):
        self.reset(selected)

    def reset(self, selected):
        self.selected = selected
        self.player = Fighter(340, FIGHTERS[selected])
        self.opponent = Fighter(940, FIGHTERS[1-selected], facing=-1)
        self.remaining = ROUND_SECONDS
        self.round_number = 1
        self.elapsed = 0.0

    def update(self, dt, direction=0, jump=False, crouch=False):
        if dt <= 0:
            return
        self.remaining = max(0.0, self.remaining - dt)
        self.elapsed += dt
        # Small integration steps keep collision and jumping consistent at low FPS.
        steps = max(1, math.ceil(dt / (1/120)))
        step = dt / steps
        for i in range(steps):
            self.player.face(self.opponent)
            self.opponent.face(self.player)
            self.player.update(step, direction, jump and i == 0, crouch)
            self.opponent.update(step)
            resolve_pair(self.player, self.opponent, LEFT_BOUND, RIGHT_BOUND)
            self.player.face(self.opponent)
            self.opponent.face(self.player)
