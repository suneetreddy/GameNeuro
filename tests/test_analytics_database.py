import sqlite3
import pytest
from analytics.database import Database


def test_atomic_duplicate_and_schema(tmp_path):
    db = Database(tmp_path / "test.sqlite3")
    db.initialize()
    match = ("id", "2026-01-01T00:00:00Z", "NEON", "VORTEX", "Classic", "Normal",
             12., "player", 2, 0, 0, "0.3.0", None, "completed")
    combat = [("NEON", 2, 0, 0, 1, 0, 0, 0, 0, 10., 0., 18., 1, 0, 0)]
    rounds = [(1, 6., "player", 100., 0., "knockout")]
    behaviour = ("balanced", 2, 0, 1., 0., 0., 0)
    assert db.save(match, combat, rounds, behaviour, [(0, 340., 940.)])
    assert not db.save(match, combat, rounds, behaviour, [])
    with sqlite3.connect(db.path) as conn:
        assert conn.execute("SELECT count(*) FROM matches").fetchone()[0] == 1
        assert conn.execute("SELECT version FROM schema_version").fetchone() == (1,)
        assert conn.execute("SELECT count(*) FROM combat").fetchone()[0] == 1


def test_invalid_child_rolls_back(tmp_path):
    db = Database(tmp_path / "test.sqlite3")
    match = ("id", "now", "a", "b", "Classic", "Easy", 0, None, 0, 0, 0, "v", None, "abandoned")
    with pytest.raises(sqlite3.ProgrammingError):
        db.save(match, [("bad",)], [], ("balanced", 0, 0, 0, 0, 0, 0), [])
    with sqlite3.connect(db.path) as conn:
        assert conn.execute("SELECT count(*) FROM matches").fetchone()[0] == 0
