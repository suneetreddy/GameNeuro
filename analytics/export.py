"""Non-overwriting local CSV exports."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from analytics.processor import load_table, experiment
from analytics.experiment_paths import TRAINING, EVALUATION
from game.paths import REPORTS_DIR

SOURCES = {"matches": "matches", "combat": "combat", "rounds": "rounds", "behaviour": "behaviour",
           "training": TRAINING, "evaluation": EVALUATION}


def export_csv(kind, directory=None, database=None):
    if kind not in SOURCES:
        raise ValueError("Unknown export type")
    source = SOURCES[kind]
    frame = experiment(source) if kind in ("training", "evaluation") else load_table(source, database)
    if frame.empty:
        raise ValueError(f"No {kind} data to export")
    directory = Path(directory) if directory is not None else REPORTS_DIR
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = directory / f"{kind}-{stamp}-{uuid4().hex[:8]}.csv"
    with path.open("x", encoding="utf-8", newline="") as stream:
        frame.to_csv(stream, index=False)
    return path


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=SOURCES)
    parser.add_argument("--directory")
    args = parser.parse_args()
    try:
        print(f"Exported {export_csv(args.kind, args.directory)}")
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Export failed: {exc}\n")


if __name__ == "__main__":
    main()
