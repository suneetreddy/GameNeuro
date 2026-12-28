"""Compact, versioned observations for tabular learning."""
from game.combat import CombatPhase

STATE_VERSION = 1
DIMENSIONS = (3, 2, 3, 3, 3, 3, 3, 3)
STATE_COUNT = 4374


def resource_band(value):
    return 0 if value < 30 else 1 if value < 70 else 2


def combat_band(phase):
    if phase in (CombatPhase.STARTUP, CombatPhase.ACTIVE):
        return 1
    if phase in (CombatPhase.READY, CombatPhase.BLOCK):
        return 0
    return 2


def encode(obs):
    distance = 0 if obs.distance < 100 else 1 if obs.distance < 240 else 2
    boundary = 0 if obs.x < 210 else 2 if obs.x > 1070 else 1
    features = (distance, int(obs.toward > 0), resource_band(obs.health),
                resource_band(obs.enemy_health), resource_band(obs.stamina),
                combat_band(obs.enemy_phase), combat_band(obs.phase), boundary)
    state = 0
    for value, size in zip(features, DIMENSIONS):
        state = state * size + value
    return state
