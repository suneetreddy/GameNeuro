from analytics.collector import Collector, classify
from analytics.database import Database
from collections import Counter
from game.combat import Action
from game.match import Match
import sqlite3


def test_collection_activations_sampling_and_completion(tmp_path):
    match = Match()
    collector = Collector(match, sample_interval=.1, max_samples=3)
    match.observer = collector
    for _ in range(120):
        match.update(1/120, action=Action.LIGHT)
    assert 1 < collector.counts[0]["light"] < 5
    assert len(collector.samples) == 3
    match.opponent.health = 0
    match.end_round()
    assert collector.rounds[0][-1] == "knockout"
    db = Database(tmp_path / "test.sqlite3")
    assert collector.save(db, match, True)
    assert not collector.save(db, match, True)
    with sqlite3.connect(db.path) as conn:
        assert conn.execute("SELECT status FROM matches").fetchone() == ("completed",)
        assert conn.execute("SELECT count(*) FROM movement").fetchone() == (3,)


def test_style_minimum_and_rules():
    assert classify(Counter(), Counter()) == "insufficient data"
    assert classify(Counter(light=10), Counter()) == "repetitive"
    assert classify(Counter(block=10), Counter()) == "defensive"
