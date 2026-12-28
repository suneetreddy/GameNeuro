from ai.actions import Decision
from dataclasses import replace
from ai.adaptive_opponent import AdaptiveOpponent
from ai.behaviour_tracker import BehaviourTracker
from ai.learning_opponent import LearningOpponent
from ai.q_learning import QLearner
from game.combat import Action, CombatPhase
from game.match import Match, STEP
from training.evaluate import evaluate
from training.train import train


def test_tracker_counts_activations_not_held_frames():
    match = Match()
    tracker = BehaviourTracker()
    match.attach_tracker(0, tracker)
    for _ in range(10):
        match.update(STEP, action=Action.BLOCK)
    counts, _ = tracker.statistics()
    assert counts["block"] == 1


def test_adaptive_adjustment_and_frozen_policy():
    tracker = BehaviourTracker()
    for _ in range(10):
        tracker.record(.25, Action.LIGHT, 1, 0)
    assert tracker.classification in ("aggressive", "repetitive")
    learner = QLearner()
    ai = AdaptiveOpponent(learner, tracker)
    obs = Match().observation(1)
    ai.select(replace(obs, distance=90, enemy_phase=CombatPhase.STARTUP))
    assert ai.adjustments[Decision.BLOCK] >= 2
    assert 0 < ai.adjustments[Decision.DODGE] < ai.adjustments[Decision.BLOCK]
    assert not learner.table
    assert isinstance(LearningOpponent(learner).update(.3, obs).direction, int)


def test_training_and_evaluation_are_bounded_and_reproducible(tmp_path):
    def run(suffix):
        return train(2, 12, "aggressive", .1, model_path=tmp_path / f"{suffix}.npz",
                     metrics_path=tmp_path / f"{suffix}.csv", progress=False)
    a, b = run("a"), run("b")
    assert a.table.keys() == b.table.keys()
    for key in a.table:
        assert (a.table[key] == b.table[key]).all()
    rows = evaluate(tmp_path / "a.npz", 1, 200, ("Easy",), .1, tmp_path / "eval.csv")
    assert {r["policy"] for r in rows} == {"random", "classic", "learning", "adaptive"}
