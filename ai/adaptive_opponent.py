"""Bounded statistical adjustments to a frozen Q-policy."""
from ai.actions import Decision
from ai.learning_opponent import LearningOpponent
from game.combat import CombatPhase


class AdaptiveOpponent(LearningOpponent):
    def __init__(self, learner, tracker, difficulty="Normal"):
        super().__init__(learner, difficulty)
        self.tracker = tracker
        self.state = "adaptive"

    def adjust(self, obs):
        category = self.tracker.classification
        threat = obs.enemy_phase in (CombatPhase.STARTUP, CombatPhase.ACTIVE)
        weight = max(2.0, max((abs(v) for v in self.q_values.values()), default=0) * .2)
        if category in ("aggressive", "repetitive") and threat and obs.distance < 155:
            return {Decision.BLOCK: weight, Decision.DODGE: weight*.7}
        if category in ("defensive", "evasive"):
            if obs.distance >= 110:
                return {Decision.APPROACH: weight}
            action = Decision.KICK if category == "defensive" else Decision.SPECIAL
            return {action: weight}
        return {}
