"""Evaluate frozen policies against held-out opponent seeds."""
import argparse
import csv
from pathlib import Path
from time import perf_counter

from ai.actions import command_for
from ai.adaptive_opponent import AdaptiveOpponent
from ai.behaviour_tracker import BehaviourTracker
from ai.learning_opponent import LearningOpponent
from ai.model_store import load_model
from ai.opponent import RuleOpponent
from ai.opponent import Command
from game.match import STEP
from training.environment import EVALUATION_OPPONENTS, TrainingEnv
import numpy as np


def evaluate(model, episodes=5, seed=10000, opponents=EVALUATION_OPPONENTS, max_seconds=60,
             output="evaluation.csv"):
    learner, _ = load_model(model)
    rng = np.random.default_rng(seed)
    rows = []
    for opponent in opponents:
        for policy in ("random", "classic", "learning", "adaptive"):
            for episode in range(episodes):
                env = TrainingEnv(opponent, max_seconds=max_seconds)
                state, valid = env.reset(seed + episode)
                tracker = BehaviourTracker()
                env.match.attach_tracker(1, tracker)
                controller = (RuleOpponent("Normal", seed + episode) if policy == "classic" else
                              AdaptiveOpponent(learner, tracker) if policy == "adaptive" else
                              LearningOpponent(learner))
                total = latency = decisions = 0

                def live_controller(obs):
                    nonlocal latency, decisions
                    sampled = controller.until_sample <= 0 and controller.pending is None
                    if sampled:
                        start = perf_counter()
                    command = controller.update(STEP, obs)
                    if sampled:
                        latency += perf_counter() - start
                        decisions += 1
                    return command

                while not env.done:
                    if policy == "random":
                        obs = env.match.observation(0)
                        start = perf_counter()
                        action = valid[int(rng.integers(len(valid)))]
                        cmd = command_for(action, obs)
                        latency += perf_counter() - start
                        decisions += 1
                        t = env.step_command(cmd)
                    else:
                        t = env.step_command(Command(), controller=live_controller)
                    state, valid = t.state, t.valid
                    total += t.reward
                rows.append(dict(policy=policy, opponent=opponent, seed=seed + episode,
                                 reward=total, result=t.info["result"],
                                 damage_dealt=t.info["damage_dealt"],
                                 damage_received=t.info["damage_received"],
                                 duration=t.info["duration"], decision_ms=1000*latency/decisions))
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="models/agent.npz")
    parser.add_argument("--episodes", type=int, default=5)
    parser.add_argument("--seed", type=int, default=10000)
    parser.add_argument("--max-seconds", type=float, default=60)
    parser.add_argument("--output", default="evaluation.csv")
    parser.add_argument("--opponent", choices=(*EVALUATION_OPPONENTS, "all"), default="all")
    args = parser.parse_args()
    if args.episodes < 1:
        parser.error("Episodes must be positive")
    rows = evaluate(args.model, args.episodes, args.seed,
                    EVALUATION_OPPONENTS if args.opponent == "all" else (args.opponent,),
                    args.max_seconds, args.output)
    for policy in ("random", "classic", "learning", "adaptive"):
        group = [r for r in rows if r["policy"] == policy]
        avg = lambda key: sum(r[key] for r in group) / len(group)
        print(f"{policy}: wins={sum(r['result']=='win' for r in group)/len(group):.1%} "
              f"draws={sum(r['result']=='draw' for r in group)/len(group):.1%} "
              f"reward={avg('reward'):.2f} dealt={avg('damage_dealt'):.1f} "
              f"received={avg('damage_received'):.1f} seconds={avg('duration'):.1f} "
              f"decision_ms={avg('decision_ms'):.3f}")


if __name__ == "__main__":
    main()
