"""Generate a self-contained local HTML report with PNG charts."""
import argparse
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from uuid import uuid4

from analytics import processor as p, visualizations as v
from analytics.experiment_paths import TRAINING, EVALUATION
from game.config import VERSION
from game.paths import REPORTS_DIR


def generate(directory=None, database=None):
    directory = Path(directory) if directory is not None else REPORTS_DIR
    folder = Path(directory) / ("report-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                                + "-" + uuid4().hex[:8])
    folder.mkdir(parents=True, exist_ok=False)
    players = p.player_rows(database)
    stats = p.summary(players)
    training = p.experiment(TRAINING)
    evaluation = p.evaluation_summary(p.experiment(EVALUATION))
    movement = p.load_table("movement", database)
    sections = []

    def chart(name, data):
        if data:
            (folder / (name + ".png")).write_bytes(data)
            return f'<img src="{name}.png" alt="{name} chart">'
        return "<p>Insufficient recorded data.</p>"

    sections.append("<h2>Human performance</h2>" +
                    ("<pre>" + escape(str(stats)) + "</pre>" if stats["matches"] else "<p>No completed matches.</p>"))
    sections.append(chart("player", v.player_chart(players)))
    for column in ("fighter", "difficulty", "ai_mode"):
        groups = p.grouped(players, column)
        if groups:
            sections.append(f"<h3>By {escape(column)}</h3><pre>" + escape(str(groups)) + "</pre>")
    sections.append("<h2>Behaviour</h2>" + (p.load_table("behaviour", database).to_html(index=False)
                                           if not players.empty else "<p>No completed matches.</p>"))
    if p.observation(players):
        sections.append("<p>" + escape(p.observation(players)) + "</p>")
    sections.append("<pre>" + escape(str(p.movement_summary(movement))) + "</pre>")
    sections.append(chart("movement", v.movement_chart(movement)))
    sections.append("<h2>AI evaluation</h2><p>Frozen policies, matched opponents and seeds. "
                    "Sample counts appear in the table.</p>" +
                    (evaluation.to_html() if not evaluation.empty else "<p>No evaluation data.</p>"))
    sections.append(chart("evaluation", v.evaluation_chart(evaluation)))
    sections.append("<h2>Training</h2>" + (f"<p>{len(training)} recorded episodes.</p>" if not training.empty else "<p>No training data.</p>"))
    if not training.empty:
        sections.append("<pre>" + escape(str(dict(mean_reward=float(training.reward.mean()),
                        win_rate=float((training.winner == "win").mean()),
                        visited_states=int(training.visited_states.max()),
                        simulated_seconds=float(training.duration.sum())))) + "</pre>")
    sections.append(chart("training", v.training_chart(training)))
    body = ("<!doctype html><meta charset='utf-8'><title>GameNeuro analytics</title>"
            "<style>body{font:16px system-ui;max-width:1000px;margin:2em auto;color:#18263a}"
            "img{max-width:100%}td,th{padding:.4em}pre{white-space:pre-wrap}</style>"
            f"<h1>GameNeuro analytics</h1><p>Version {escape(VERSION)} · "
            f"{datetime.now(timezone.utc).isoformat()} · model models/agent.npz</p>"
            + "".join(sections) + "<h2>Limitations</h2><p>Movement is sampled. Style uses heuristic rules. "
            "Small evaluation samples have high uncertainty. Human, training and evaluation data are separate.</p>")
    path = folder / "index.html"
    path.write_text(body, encoding="utf-8")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory")
    args = parser.parse_args()
    try:
        print(f"Report: {generate(args.directory)}")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Report failed: {exc}\n")


if __name__ == "__main__":
    main()
