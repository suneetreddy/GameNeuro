"""Versioned NumPy archives containing only numeric arrays and JSON text."""
from dataclasses import asdict
import json
from pathlib import Path
from zipfile import BadZipFile

import numpy as np

from ai.actions import ACTION_VERSION, Decision
from ai.q_learning import Parameters, QLearner
from ai.state_encoder import STATE_COUNT, STATE_VERSION
from game.config import VERSION

MODEL_GAME_VERSION = VERSION
SIMULATION_VERSION = "phase5-1"


def save_model(path, learner, seed, episodes):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = {"algorithm": "tabular-q-learning", "state_version": STATE_VERSION,
                "action_version": ACTION_VERSION, "parameters": asdict(learner.parameters),
                "seed": seed, "episodes": episodes, "game_version": MODEL_GAME_VERSION,
                "simulation_version": SIMULATION_VERSION}
    states = sorted(learner.table)
    values = np.array([learner.table[s] for s in states], dtype=np.float64).reshape(-1, len(Decision))
    with path.open("wb") as stream:
        np.savez_compressed(stream, states=np.array(states, dtype=np.int64), values=values,
                            metadata=np.array(json.dumps(metadata)))


def load_model(path):
    try:
        with np.load(path, allow_pickle=False) as archive:
            if set(archive.files) != {"states", "values", "metadata"}:
                raise ValueError("Unexpected model fields")
            metadata = json.loads(str(archive["metadata"].item()))
            expected = {"algorithm": "tabular-q-learning", "state_version": STATE_VERSION,
                        "action_version": ACTION_VERSION, "simulation_version": SIMULATION_VERSION}
            if (any(metadata.get(k) != v for k, v in expected.items())
                    or metadata.get("game_version") != MODEL_GAME_VERSION):
                raise ValueError("Incompatible model version")
            states, values = archive["states"], archive["values"]
            if (states.ndim != 1 or states.dtype.kind not in "iu" or len(states) > STATE_COUNT
                    or len(set(states.tolist())) != len(states) or np.any(states < 0)
                    or np.any(states >= STATE_COUNT) or values.shape != (len(states), len(Decision))
                    or values.dtype.kind != "f" or not np.isfinite(values).all()):
                raise ValueError("Invalid Q-table")
            learner = QLearner(Parameters(**metadata["parameters"]), metadata["seed"])
            learner.table = {int(s): row.copy() for s, row in zip(states, values)}
            return learner, metadata
    except (OSError, BadZipFile, KeyError, TypeError, AttributeError, json.JSONDecodeError, EOFError) as exc:
        raise ValueError(f"Cannot load model: {exc}") from exc
