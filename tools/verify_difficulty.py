"""Measure playable AI responses against a deterministic local player."""
import argparse
from collections import Counter
import json
from pathlib import Path

from ai.model_store import load_model
from ai.opponent import Command, DIFFICULTIES
from game.combat import Action, CombatPhase
from game.match import Match, MatchPhase, STEP


def measure(mode, difficulty, learner, seeds, seconds):
    rows = []
    for seed in seeds:
        match = Match(ai_enabled=True, ai_mode=mode, difficulty=difficulty, learner=learner, seed=seed)
        counts = Counter()
        first = None
        stamina = 0.0
        original = match.ai.update

        def observe(dt, obs):
            nonlocal first
            if match.ai.until_sample-dt <= 0 and match.ai.pending is None:
                counts["decisions"] += 1
            cmd = original(dt, obs)
            if first is None and (cmd.direction or cmd.action != Action.NONE):
                first = match.elapsed
            return cmd

        match.ai.update = observe
        ticks = 0
        for _ in range(round(seconds/STEP)):
            if match.phase != MatchPhase.FIGHT:
                break
            distance = abs(match.player.x-match.opponent.x)
            before = match.combatants[1].phase
            action = Action.HEAVY if int(match.elapsed*2) % 4 == 0 else Action.LIGHT
            match.step(STEP, Command(match.player.facing if distance > 85 else 0,
                                     action=action if distance <= 105 else Action.NONE))
            combat = match.combatants[1]
            if combat.phase != before:
                if combat.phase == CombatPhase.STARTUP:
                    counts[combat.attack.value] += 1
                elif combat.phase in (CombatPhase.BLOCK, CombatPhase.DODGE):
                    counts[combat.phase.value] += 1
            move = match.opponent.moving
            toward = 1 if match.player.x > match.opponent.x else -1
            if move:
                counts["toward_seconds" if move == toward else "away_seconds"] += STEP
            stamina += match.opponent.stamina
            ticks += 1
        rows.append(dict(seed=seed, first_response_seconds=first, seconds=ticks*STEP,
                         mean_stamina=stamina/ticks, damage=match.stats[1].dealt, **counts))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=12)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.seconds < STEP or args.seconds > 60:
        parser.error("Seconds must be between one step and 60")
    learner, _ = load_model("models/agent.npz")
    results = {f"{mode}/{level}": measure(mode, level, learner, range(3), args.seconds)
               for mode in ("Classic", "Learning", "Adaptive") for level in DIFFICULTIES}
    output = json.dumps(results, indent=2)
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output)


if __name__ == "__main__":
    main()
