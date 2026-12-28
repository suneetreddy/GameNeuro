"""Compact, versioned observations for tabular learning."""
from game.combat import Action, CombatPhase

STATE_VERSION = 2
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
    # Mirror the arena when facing left so both sides share learned states.
    relative_x = obs.x if obs.toward > 0 else 1280-obs.x
    boundary = 0 if relative_x < 210 else 2 if relative_x > 1070 else 1
    features = (distance, int(Action.SPECIAL in obs.available), resource_band(obs.health),
                resource_band(obs.enemy_health), resource_band(obs.stamina),
                combat_band(obs.enemy_phase), combat_band(obs.phase), boundary)
    state = 0
    for value, size in zip(features, DIMENSIONS):
        state = state * size + value
    return state
