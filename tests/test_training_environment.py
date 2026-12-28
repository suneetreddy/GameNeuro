import json

import numpy as np
import pytest

from ai.actions import Decision
from ai.model_store import load_model, save_model
from ai.q_learning import QLearner
from ai.rewards import calculate
from training.environment import TrainingEnv


def test_rewards():
    assert calculate(10, 4, 2, "win", blocked=5, invalid=True) == pytest.approx(35.9)
    assert calculate(0, 0, 0, "loss") == -30
    assert calculate(0, 0, 0, "draw") == 0


def test_environment_seed_and_limit():
    def run():
        env = TrainingEnv("aggressive", decision_interval=.05, max_seconds=.15)
        state, valid = env.reset(17)
        transitions = []
        while not env.done:
            t = env.step(Decision.APPROACH)
            transitions.append(t)
        with pytest.raises(RuntimeError):
            env.step(Decision.WAIT)
        return state, valid, transitions
    assert run() == run()
    assert run()[2][-1].done


def test_model_round_trip_and_validation(tmp_path):
    q = QLearner(seed=4)
    q.values(12)[Decision.KICK] = 3.5
    path = tmp_path / "model.npz"
    save_model(path, q, 4, 5)
    restored, meta = load_model(path)
    assert meta["episodes"] == 5
    np.testing.assert_array_equal(restored.values(12), q.values(12))
    with path.open("wb") as stream:
        np.savez(stream, states=np.array([12]), values=np.zeros((1, 8)),
                 metadata=np.array(json.dumps({"algorithm": "wrong"})))
    with pytest.raises(ValueError, match="Incompatible"):
        load_model(path)
    with pytest.raises(ValueError):
        load_model(tmp_path / "missing.npz")
    path.write_bytes(b"PK\x03\x04broken")
    with pytest.raises(ValueError):
        load_model(path)
