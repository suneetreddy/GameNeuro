import pandas as pd
import pytest
from analytics import processor as p
from analytics.database import Database
from analytics.collector import Collector
from analytics.export import export_csv
from analytics.reports import generate
from game.match import Match


def test_empty_and_metrics(tmp_path):
    db = Database(tmp_path / "test.sqlite3")
    assert p.history(db).empty
    assert p.summary(p.player_rows(db))["win_rate"] == 0
    match = Match()
    c = Collector(match)
    c.counts[0].update(light=4, heavy=2, light_hits=2, heavy_hits=1, hits=3, blocks=1, dodge=1)
    match.wins = [2, 0]
    match.winner = 0
    c.save(db, match, True)
    frame = p.player_rows(db, fighter="NEON")
    result = p.summary(frame)
    assert result["win_rate"] == 1
    assert result["accuracy"] == .5
    assert result["punch"] == .5
    assert p.history(db, difficulty="Hard").empty
    assert p.rolling(frame).iloc[-1] == 1
    assert p.grouped(frame, "fighter")["NEON"]["matches"] == 1
    frame["hits"] = None
    assert p.summary(frame)["accuracy"] == 0


def test_exports_reports_and_evaluation(tmp_path):
    db = Database(tmp_path / "test.sqlite3")
    with pytest.raises(ValueError):
        export_csv("matches", tmp_path, db)
    match = Match()
    Collector(match).save(db, match, False)
    a = export_csv("matches", tmp_path, db)
    b = export_csv("matches", tmp_path, db)
    assert a != b and a.exists() and b.exists()
    assert generate(tmp_path, db).exists()
    data = pd.DataFrame([dict(policy="classic", result="win", reward=2, damage_dealt=3,
                              damage_received=1, duration=4, decision_ms=.1)])
    assert p.evaluation_summary(data).loc["classic", "win_rate"] == 1


def test_dashboard_navigation():
    import pygame
    from game.engine import Game
    from game.navigation import State
    game = Game()
    try:
        game.action("analytics")
        assert game.nav.state == State.ANALYTICS
        for tab in range(5):
            game.action(f"analytics_tab{tab}")
            game.draw(1/60)
        game.action("back")
        assert game.nav.state == State.MENU
    finally:
        pygame.quit()
