"""Train a sparse Q-table against shared headless matches."""
import argparse
import csv
from pathlib import Path
from time import perf_counter

from ai.model_store import save_model
from ai.q_learning import Parameters, QLearner
from training.environment import OPPONENTS, TrainingEnv

FIELDS = ("episode", "seed", "opponent", "reward", "winner", "damage_dealt",
          "damage_received", "duration", "epsilon", "visited_states")


def train(episodes=100, seed=42, opponent="mixed", max_seconds=60,
          parameters=None, model_path="models/agent.npz", metrics_path="training_metrics.csv",
          progress=True):
    if episodes < 1:
        raise ValueError("Episodes must be positive")
    learner = QLearner(parameters, seed)
    path = Path(metrics_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    started = perf_counter()
    recent = []
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for episode in range(episodes):
            kind = OPPONENTS[episode % len(OPPONENTS)] if opponent == "mixed" else opponent
            env = TrainingEnv(kind, max_seconds=max_seconds)
            state, valid = env.reset(seed + episode)
            total = 0.0
            while not env.done:
                action = learner.choose(state, valid)
                t = env.step(action)
                learner.update(state, action, t.reward, t.state, t.valid, t.done)
                state, valid = t.state, t.valid
                total += t.reward
            info = t.info
            writer.writerow(dict(episode=episode + 1, seed=seed + episode, opponent=kind,
                                 reward=total, winner=info["result"], damage_dealt=info["damage_dealt"],
                                 damage_received=info["damage_received"], duration=info["duration"],
                                 epsilon=learner.epsilon, visited_states=len(learner.table)))
            recent.append((total, info["result"] == "win"))
            learner.decay()
            if progress and ((episode + 1) % max(1, episodes // 10) == 0 or episode + 1 == episodes):
                window = recent[-100:]
                print(f"{episode+1}/{episodes} reward={sum(x[0] for x in window)/len(window):.2f} "
                      f"wins={sum(x[1] for x in window)/len(window):.1%} epsilon={learner.epsilon:.3f} "
                      f"states={len(learner.table)} elapsed={perf_counter()-started:.1f}s", flush=True)
    save_model(model_path, learner, seed, episodes)
    return learner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--alpha", type=float, default=.1)
    parser.add_argument("--gamma", type=float, default=.95)
    parser.add_argument("--epsilon", type=float, default=1)
    parser.add_argument("--epsilon-min", type=float, default=.05)
    parser.add_argument("--decay", type=float, default=.995)
    parser.add_argument("--opponent", choices=(*OPPONENTS, "mixed"), default="mixed")
    parser.add_argument("--max-seconds", type=float, default=60)
    parser.add_argument("--model", default="models/agent.npz")
    parser.add_argument("--metrics", default="training_metrics.csv")
    args = parser.parse_args()
    p = Parameters(args.alpha, args.gamma, args.epsilon, args.epsilon_min, args.decay)
    train(args.episodes, args.seed, args.opponent, args.max_seconds, p, args.model, args.metrics)


if __name__ == "__main__":
    main()
