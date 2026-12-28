"""Bounded statistics of actual activations and sampled movement."""
from collections import Counter, deque

from game.combat import Action


class BehaviourTracker:
    def __init__(self, window=64, minimum=8):
        self.window = window
        self.minimum = minimum
        self.reset()

    def reset(self):
        self.samples = deque(maxlen=self.window)
        self.classification = "balanced"
        self.candidate = "balanced"
        self.streak = 0
        self.until_move = 0.0

    def record(self, dt, activation, movement, hits):
        if activation is not None:
            self.samples.append((activation.value, hits))
        elif hits:
            self.samples.append(("hit", hits))
        self.until_move -= dt
        if self.until_move <= 0:
            self.samples.append(("toward" if movement > 0 else "away" if movement < 0 else "still", 0))
            self.until_move = .25
            self.classify()
        elif activation is not None:
            self.classify()

    def statistics(self):
        return Counter(kind for kind, _ in self.samples), sum(hits for _, hits in self.samples)

    def classify(self):
        counts, _ = self.statistics()
        actions = sum(counts[a.value] for a in Action if a != Action.NONE)
        if len(self.samples) < self.minimum or actions < 3:
            return
        attacks = sum(counts[a.value] for a in (Action.LIGHT, Action.HEAVY, Action.SPECIAL))
        defense = counts["block"]
        evade = counts["dodge"] + counts["away"]
        if counts["dodge"] >= 3 and evade > actions * .45:
            candidate = "evasive"
        elif actions >= 5 and max(counts[a.value] for a in (Action.LIGHT, Action.HEAVY, Action.SPECIAL)) >= actions * .75:
            candidate = "repetitive"
        elif defense > attacks:
            candidate = "defensive"
        elif attacks > defense * 1.5:
            candidate = "aggressive"
        else:
            candidate = "balanced"
        self.streak = self.streak + 1 if candidate == self.candidate else 1
        self.candidate = candidate
        if self.streak >= 3:
            self.classification = candidate
