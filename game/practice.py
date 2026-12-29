"""A stationary, configurable training partner for local practice."""
from ai.opponent import Command
from game.combat import Action


class PracticeDummy:
    MODES = ("Idle", "Guard", "Strike")

    def __init__(self):
        self.mode = "Idle"
        self.timer = 0.0

    def cycle(self):
        self.mode = self.MODES[(self.MODES.index(self.mode)+1) % len(self.MODES)]
        self.timer = 0

    def update(self, dt, observation):
        self.timer = max(0, self.timer-dt)
        if self.mode == "Guard":
            return Command(action=Action.BLOCK)
        if self.mode == "Strike" and self.timer <= 0 and observation.distance < 110:
            if Action.LIGHT in observation.available:
                self.timer = 1.6
                return Command(action=Action.LIGHT)
        return Command()
