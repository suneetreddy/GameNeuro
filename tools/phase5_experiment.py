"""Run a bounded, reproducible Phase 5 training and evaluation experiment."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from ai.state_encoder import STATE_COUNT
from training.evaluate import evaluate
from training.train import train


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[42, 142, 242])
    parser.add_argument("--episodes", type=int, default=30)
    parser.add_argument("--evaluation-episodes", type=int, default=5)
    parser.add_argument("--max-seconds", type=float, default=16)
    parser.add_argument("--output", type=Path, default=Path("experiments/phase5"))
    parser.add_argument("--model", type=Path, default=Path("models/agent.npz"))
    args = parser.parse_args()
    if not args.seeds or min(args.episodes, args.evaluation_episodes) < 1 or args.max_seconds <= 0:
        parser.error("Seeds and positive episode counts and time limit are required")
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    with TemporaryDirectory() as temp:
        for index, seed in enumerate(args.seeds):
            model = args.model if index == 0 else Path(temp) / f"agent-{seed}.npz"
            start = perf_counter()
            learner = train(args.episodes, seed, max_seconds=args.max_seconds, model_path=model,
                            metrics_path=args.output / f"training-{seed}.csv", progress=False)
            training_seconds = perf_counter()-start
            print(f"Seed {seed}: training {training_seconds:.1f}s, {len(learner.table)} states", flush=True)
            start = perf_counter()
            rows = evaluate(model, args.evaluation_episodes, 10000+index*1000,
                            max_seconds=args.max_seconds, output=args.output / f"evaluation-{seed}.csv")
            summary = {}
            for policy in ("random", "classic", "learning", "adaptive"):
                group = [r for r in rows if r["policy"] == policy]
                summary[policy] = {"n": len(group), "wins": sum(r["result"] == "win" for r in group),
                                   "draws": sum(r["result"] == "draw" for r in group),
                                   **{key: sum(r[key] for r in group)/len(group) for key in
                                      ("reward", "damage_dealt", "damage_received", "duration", "decision_ms")}}
            results.append(dict(seed=seed, training_seconds=training_seconds,
                                evaluation_seconds=perf_counter()-start, states=len(learner.table),
                                coverage=len(learner.table)/STATE_COUNT, policies=summary))
            print(json.dumps(results[-1], indent=2), flush=True)
    (args.output / "summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
