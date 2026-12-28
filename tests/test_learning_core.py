from dataclasses import replace
from math import prod

import pytest

from ai.actions import Decision, command_for, valid_decisions
from ai.q_learning import Parameters, QLearner
from ai.state_encoder import DIMENSIONS, STATE_COUNT, encode, resource_band
from game.combat import Action, CombatPhase
from game.match import Match


def test_encoding_boundaries():
    obs = Match().observation(0)
    assert prod(DIMENSIONS) == STATE_COUNT
    assert [resource_band(x) for x in (0, 29, 30, 69, 70, 100)] == [0, 0, 1, 1, 2, 2]
    for field, values in (("distance", (99, 100, 240)), ("x", (209, 210, 1071)),
                          ("enemy_health", (0, 30, 70))):
        states = {encode(replace(obs, **{field: value})) for value in values}
        assert len(states) == 3
        assert all(0 <= state < STATE_COUNT for state in states)


def test_action_mask_and_relative_commands():
    obs = replace(Match().observation(0), toward=-1, x=125, available=frozenset({Action.LIGHT}))
    assert valid_decisions(obs) == (Decision.WAIT, Decision.RETREAT, Decision.PUNCH)
    assert command_for(Decision.RETREAT, obs).direction == 1
    assert valid_decisions(replace(obs, phase=CombatPhase.STUN, available=frozenset())) == (Decision.WAIT,)


def test_q_update_mask_terminal_and_decay():
    q = QLearner(Parameters(alpha=.5, gamma=.9, decay=.5, epsilon_min=.2), seed=42)
    q.values(1)[Decision.KICK] = 10
    q.values(1)[Decision.PUNCH] = 100
    q.update(0, Decision.WAIT, 2, 1, [Decision.KICK])
    assert q.values(0)[Decision.WAIT] == pytest.approx(5.5)
    q.update(0, Decision.WAIT, 2, 1, [], terminal=True)
    assert q.values(0)[Decision.WAIT] == pytest.approx(3.75)
    q.decay()
    q.decay()
    q.decay()
    assert q.epsilon == .2
    assert q.choose(1, [Decision.KICK, Decision.WAIT], explore=False) == Decision.KICK


def test_seeded_exploration():
    a, b = QLearner(seed=23), QLearner(seed=23)
    choices = (Decision.PUNCH, Decision.KICK)
    first = [a.choose(0, choices) for _ in range(50)]
    assert first == [b.choose(0, choices) for _ in range(50)]
    assert len(set(first)) == 2
