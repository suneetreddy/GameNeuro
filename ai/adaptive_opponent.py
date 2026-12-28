"""Bounded statistical adjustments to a frozen Q-policy."""
from ai.actions import Decision
from ai.learning_opponent import LearningOpponent


class AdaptiveOpponent(LearningOpponent):
    def __init__(self, learner, tracker, difficulty="Normal"):
        super().__init__(learner, difficulty)
        self.tracker = tracker
        self.state = "adaptive"

    def adjust(self):
        preferences = {
            "aggressive": (Decision.BLOCK, Decision.DODGE),
            "repetitive": (Decision.BLOCK, Decision.DODGE),
            "defensive": (Decision.APPROACH, Decision.KICK),
            "evasive": (Decision.APPROACH, Decision.SPECIAL),
        }
        return {action: .75 for action in preferences.get(self.tracker.classification, ())}
