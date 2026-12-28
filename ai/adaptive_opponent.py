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
        if category in ("aggressive", "repetitive") and threat and obs.distance < 155:
            return {Decision.BLOCK: .75, Decision.DODGE: .5}
        if category in ("defensive", "evasive"):
            if obs.distance >= 110:
                return {Decision.APPROACH: .5}
            action = Decision.KICK if category == "defensive" else Decision.SPECIAL
            return {action: .5}
        return {}
