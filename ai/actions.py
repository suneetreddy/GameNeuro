"""Relative decisions translated into the same commands used by classic AI."""
from enum import IntEnum

from ai.opponent import Command
from game.combat import Action, CombatPhase

ACTION_VERSION = 1


class Decision(IntEnum):
    WAIT = 0
    APPROACH = 1
    RETREAT = 2
    PUNCH = 3
    KICK = 4
    BLOCK = 5
    DODGE = 6
    SPECIAL = 7


COMBAT_ACTIONS = {Decision.PUNCH: Action.LIGHT, Decision.KICK: Action.HEAVY,
                  Decision.BLOCK: Action.BLOCK, Decision.DODGE: Action.DODGE,
                  Decision.SPECIAL: Action.SPECIAL}


def valid_decisions(obs):
    valid = [Decision.WAIT]
    if obs.phase == CombatPhase.READY:
        if not (obs.toward < 0 and obs.x <= 125 or obs.toward > 0 and obs.x >= 1155):
            valid.append(Decision.APPROACH)
        if not (obs.toward > 0 and obs.x <= 125 or obs.toward < 0 and obs.x >= 1155):
            valid.append(Decision.RETREAT)
    valid.extend(d for d, action in COMBAT_ACTIONS.items() if action in obs.available)
    return tuple(valid)


def command_for(decision, obs):
    if decision == Decision.APPROACH:
        return Command(direction=obs.toward)
    if decision == Decision.RETREAT:
        return Command(direction=-obs.toward)
    return Command(action=COMBAT_ACTIONS.get(decision, Action.NONE))
