"""Completed match persistence through the dashboard, using an isolated database."""
from collections import defaultdict
from pathlib import Path
import sqlite3
import subprocess
import sys

import pygame

from analytics.database import DEFAULT_DB, Database
from analytics import processor
from analytics.export import export_csv
from analytics.reports import generate
from game.engine import Game
from game.match import STEP
from game.navigation import State


def test_default_database_is_anchored_to_project():
    assert DEFAULT_DB == Path(__file__).resolve().parents[1] / "data" / "gameplay.sqlite3"


def test_launch_from_another_directory_uses_same_paths(tmp_path):
    root = Path(__file__).resolve().parents[1]
    code = ("import sys; sys.path.insert(0, sys.argv[1]); "
            "from analytics.database import Database; from analytics.experiment_paths import EVALUATION; "
            "print(Database().path); print(EVALUATION)")
    result = subprocess.run([sys.executable, "-c", code, str(root)], cwd=tmp_path,
                            capture_output=True, text=True, check=True)
    assert result.stdout.splitlines() == [str(root / "data/gameplay.sqlite3"),
                                           str(root / "experiments/phase5/evaluation-42.csv")]


def test_completed_match_reaches_history(tmp_path):
    game = Game()
    try:
        game.action("analytics")
        game.draw(1/60)
        assert game.dashboard.data[0].empty
        game.action("menu")
        game.action("play")
        game.action("confirm")
        game.match.ai_enabled = False
        for _ in range(2):
            game.match.opponent.health = 0
            game.update(STEP, defaultdict(bool))
            game.update(2.6, defaultdict(bool))
        assert game.nav.state == State.RESULTS
        db = Database()
        history = processor.history(db)
        assert len(history) == 1
        assert processor.summary(processor.player_rows(db))["matches"] == 1
        game.finish_telemetry(True)
        assert len(processor.history(db)) == 1
        assert export_csv("matches", tmp_path, db).exists()
        assert generate(tmp_path, db).exists()
        game.action("menu")
        game.action("analytics")
        game.action("analytics_tab1")
        game.draw(1/60)
        assert game.dashboard.data[0].iloc[0].id == history.iloc[0].id
    finally:
        game.collector = None
        pygame.quit()


def test_failed_save_can_be_retried_without_duplicates(monkeypatch):
    game = Game()
    try:
        game.action("play")
        game.action("confirm")
        original = Database.save

        def unavailable(*args, **kwargs):
            raise sqlite3.OperationalError("storage unavailable")

        monkeypatch.setattr(Database, "save", unavailable)
        game.finish_telemetry(False)
        assert game.pending_saves
        assert "failed" in game.analytics_message
        monkeypatch.setattr(Database, "save", original)
        game.action("retry_analytics")
        game.action("retry_analytics")
        assert not game.pending_saves
        assert len(processor.load_table("matches", Database())) == 1
    finally:
        game.collector = None
        pygame.quit()
