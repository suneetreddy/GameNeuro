"""Short-lived edge-triggered combat input for the local player."""
from game.combat import Action, ATTACKS, BLOCK_COST, CombatPhase, DODGE_COST

PRIORITY = (Action.DODGE, Action.SPECIAL, Action.HEAVY, Action.LIGHT)


class InputBuffer:
    def __init__(self, window=.18):
        self.window = window
        self.clear()

    def clear(self):
        self.pending = {}
        self.notice = ""

    def press(self, action):
        if action in PRIORITY:
            self.pending[action] = self.window

    def consume(self, dt, combat, fighter, blocking=False):
        action = Action.BLOCK if blocking else Action.NONE
        if blocking and combat.phase == CombatPhase.READY and fighter.stamina < BLOCK_COST:
            self.notice = "Not enough stamina"
            action = Action.NONE
        if not blocking and combat.phase == CombatPhase.READY:
            action = next((a for a in PRIORITY if a in self.pending and combat.available(fighter, a)), Action.NONE)
            if action != Action.NONE:
                self.pending.clear()
            else:
                for a in PRIORITY:
                    if a not in self.pending:
                        continue
                    cost = ATTACKS[a].cost if a in ATTACKS else DODGE_COST
                    cooldown = combat.cooldowns.get(a, 0)
                    if fighter.stamina < cost:
                        self.notice = "Not enough stamina"
                        del self.pending[a]
                    elif cooldown > self.pending[a]:
                        self.notice = "Action cooling down"
                        del self.pending[a]
        remaining = {}
        for a, left in self.pending.items():
            if left-dt > 1e-9:
                remaining[a] = left-dt
            else:
                self.notice = "Release block first" if blocking else "Still recovering"
        self.pending = remaining
        return action

    def pop_notice(self):
        notice, self.notice = self.notice, ""
        return notice
