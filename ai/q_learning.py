"""Sparse tabular Q-learning with masked epsilon-greedy decisions."""
from dataclasses import dataclass
import numpy as np

from ai.actions import Decision
from ai.state_encoder import STATE_COUNT


@dataclass
class Parameters:
    alpha: float = .1
    gamma: float = .95
    epsilon: float = 1.0
    epsilon_min: float = .05
    decay: float = .995

    def __post_init__(self):
        if not (0 < self.alpha <= 1 and 0 <= self.gamma <= 1
                and 0 <= self.epsilon_min <= self.epsilon <= 1 and 0 < self.decay <= 1):
            raise ValueError("Invalid Q-learning parameters")


class QLearner:
    def __init__(self, parameters=None, seed=0):
        self.parameters = parameters or Parameters()
        self.epsilon = self.parameters.epsilon
        self.rng = np.random.default_rng(seed)
        self.table = {}

    def values(self, state):
        if not 0 <= state < STATE_COUNT:
            raise ValueError("Invalid state")
        return self.table.setdefault(state, np.zeros(len(Decision), dtype=np.float64))

    def choose(self, state, valid, explore=True):
        valid = tuple(valid)
        if not valid:
            raise ValueError("At least one action is required")
        values = self.values(state)
        if explore and self.rng.random() < self.epsilon:
            return valid[int(self.rng.integers(len(valid)))]
        return max(valid, key=lambda action: values[action])

    def update(self, state, action, reward, next_state, next_valid, terminal=False):
        p = self.parameters
        future = 0 if terminal else max(self.values(next_state)[a] for a in next_valid)
        row = self.values(state)
        row[action] += p.alpha * (reward + p.gamma * future - row[action])

    def decay(self):
        self.epsilon = max(self.parameters.epsilon_min, self.epsilon * self.parameters.decay)
