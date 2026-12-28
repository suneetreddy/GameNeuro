"""Delayed, read-only policy controller for playable and evaluated opponents."""
from ai.actions import Decision, command_for, valid_decisions
from ai.opponent import Command, DIFFICULTIES
from ai.state_encoder import encode
from game.combat import CombatPhase


class LearningOpponent:
    def __init__(self, learner, difficulty="Normal"):
        self.learner = learner
        self.timing = DIFFICULTIES[difficulty]
        self.state = "idle"
        self.command = Command()
        self.until_sample = self.delay = 0.0
        self.pending = None
        self.encoded = None
        self.selected = None
        self.available = ()
        self.q_values = {}
        self.adjustments = {}

    def adjust(self, obs):
        return {}

    def select(self, obs):
        self.encoded = encode(obs)
        self.available = valid_decisions(obs)
        row = self.learner.table.get(self.encoded)
        self.q_values = {a: float(row[a]) if row is not None else 0.0 for a in self.available}
        self.adjustments = self.adjust(obs)
        # Prefer a useful legal action when values tie or the state was unseen.
        if obs.enemy_phase in (CombatPhase.STARTUP, CombatPhase.ACTIVE) and obs.distance < 155:
            preferences = (Decision.BLOCK, Decision.DODGE, Decision.PUNCH)
        elif obs.distance >= 110:
            preferences = (Decision.APPROACH, Decision.SPECIAL, Decision.KICK)
        elif obs.stamina < 20:
            preferences = (Decision.RETREAT, Decision.WAIT, Decision.BLOCK)
        else:
            preferences = (Decision.PUNCH, Decision.KICK, Decision.SPECIAL)
        priority = {action: len(preferences)-i for i, action in enumerate(preferences)}
        self.selected = max(self.available, key=lambda a: (
            self.q_values[a] + self.adjustments.get(a, 0), priority.get(a, 0)))
        return command_for(self.selected, obs)

    def update(self, dt, obs):
        self.until_sample -= dt
        if self.until_sample <= 0 and self.pending is None:
            self.pending = self.select(obs)
            self.delay = self.timing.reaction
            self.until_sample = self.timing.interval
        if self.pending is not None:
            self.delay -= dt
            if self.delay <= 0:
                self.command, self.pending = self.pending, None
                self.state = "learning"
                return self.command
        from game.combat import Action
        return Command(self.command.direction, action=Action.BLOCK if self.command.action == Action.BLOCK else Action.NONE)
