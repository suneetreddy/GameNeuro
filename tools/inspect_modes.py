"""Compare playable AI modes under the same scripted player input."""
from collections import Counter

from ai.model_store import load_model
from ai.opponent import Command
from game.combat import Action
from game.match import Match, MatchPhase, STEP


def main():
    learner, meta = load_model("models/agent.npz")
    print(f"Loaded seed {meta['seed']}, {len(learner.table)} states")
    for difficulty in ("Easy", "Normal", "Hard"):
        for mode in ("Classic", "Learning", "Adaptive"):
            stats = Counter()
            for seed in range(3):
                match = Match(ai_enabled=True, ai_mode=mode, difficulty=difficulty,
                              learner=learner, seed=seed)
                for _ in range(round(12/STEP)):
                    if match.phase != MatchPhase.FIGHT:
                        break
                    distance = abs(match.player.x-match.opponent.x)
                    direction = match.player.facing if distance > 85 else 0
                    match.step(STEP, Command(
                        direction=direction, action=Action.LIGHT if distance <= 100 else Action.NONE))
                    if hasattr(match.ai, "encoded") and match.ai.encoded is not None:
                        stats["seen_ticks" if match.ai.encoded in learner.table else "unseen_ticks"] += 1
                opponent = match.stats[1]
                stats.update(hits=opponent.attacks, blocks=opponent.blocks, dodges=opponent.dodges,
                             damage=round(opponent.dealt))
            print(difficulty, mode, dict(stats))


if __name__ == "__main__":
    main()
