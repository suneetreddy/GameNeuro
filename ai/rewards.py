"""Outcome-based reward, measured over one decision interval."""
from dataclasses import dataclass


@dataclass(frozen=True)
class RewardWeights:
    damage: float = 1.0
    received: float = 1.0
    win: float = 30.0
    loss: float = 30.0
    blocked_damage: float = .2
    time: float = .05
    invalid: float = 1.0


def calculate(dealt, received, duration, result=None, blocked=0, invalid=False, weights=None):
    """Result is win, loss, draw, or None for an ongoing round."""
    w = weights or RewardWeights()
    return (w.damage * dealt - w.received * received + w.blocked_damage * blocked
            - w.time * duration - w.invalid * int(invalid)
            + (w.win if result == "win" else -w.loss if result == "loss" else 0))
