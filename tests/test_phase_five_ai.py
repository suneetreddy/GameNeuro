"""Phase 5 model compatibility and difficulty integration."""
import pytest
from dataclasses import replace

from ai.model_store import load_model
from ai.opponent import DIFFICULTIES
from ai.state_encoder import encode
from game.match import Match, STEP


def test_bundled_model_is_current_and_legacy_is_rejected():
    learner, metadata = load_model("models/agent.npz")
    assert learner.table and metadata["episodes"] == 30
    with pytest.raises(ValueError, match="Incompatible"):
        load_model("models/phase4_agent.npz")


def test_mirrored_observations_share_a_state():
    obs = Match().observation(0)
    assert encode(replace(obs, x=150, toward=1)) == encode(replace(obs, x=1130, toward=-1))


@pytest.mark.parametrize("mode", ("Classic", "Learning", "Adaptive"))
@pytest.mark.parametrize("difficulty", tuple(DIFFICULTIES))
@pytest.mark.parametrize("selected", (0, 1))
def test_modes_and_difficulties_use_shared_combat(mode, difficulty, selected):
    learner, _ = load_model("models/agent.npz")
    match = Match(selected=selected, ai_enabled=True, ai_mode=mode, difficulty=difficulty, learner=learner)
    for _ in range(120):
        match.update(STEP)
    assert match.active_mode == mode
    assert all(0 <= f.health <= 100 and 0 <= f.stamina <= 100 for f in match.fighters)
