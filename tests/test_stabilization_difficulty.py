import pytest

from ai.model_store import load_model
from tools.verify_difficulty import measure


@pytest.mark.parametrize("mode", ("Classic", "Learning", "Adaptive"))
def test_difficulty_changes_response_timing_and_sampling(mode):
    learner, _ = load_model("models/agent.npz")
    easy = measure(mode, "Easy", learner, [0], 1)[0]
    hard = measure(mode, "Hard", learner, [0], 1)[0]
    assert hard["first_response_seconds"] < easy["first_response_seconds"]
    assert hard["decisions"] > easy["decisions"]
    assert 0 <= hard["mean_stamina"] <= 100
