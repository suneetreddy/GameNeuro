"""Short-lived edge-triggered combat input for the local player."""
from game.combat import Action, CombatPhase

PRIORITY = (Action.DODGE, Action.SPECIAL, Action.HEAVY, Action.LIGHT)


class InputBuffer:
    def __init__(self, window=.18):
        self.window = window
        self.clear()

    def clear(self):
        self.pending = {}

    def press(self, action):
        if action in PRIORITY:
            self.pending[action] = self.window

    def consume(self, dt, combat, fighter, blocking=False):
        action = Action.BLOCK if blocking else Action.NONE
        if not blocking and combat.phase in (CombatPhase.READY, CombatPhase.BLOCK):
            action = next((a for a in PRIORITY if a in self.pending and combat.available(fighter, a)), Action.NONE)
            if action != Action.NONE:
                self.pending.clear()
        self.pending = {a: left-dt for a, left in self.pending.items() if left-dt > 0}
        return action
