"""Local SQLite storage for completed and abandoned human matches."""
from contextlib import closing
from pathlib import Path
import sqlite3
from game.paths import DATA_DIR

DEFAULT_DB = DATA_DIR / "gameplay.sqlite3"
SCHEMA_VERSION = 1
SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS matches (
 id TEXT PRIMARY KEY, timestamp TEXT NOT NULL, fighter TEXT NOT NULL,
 opponent TEXT NOT NULL, ai_mode TEXT NOT NULL, difficulty TEXT NOT NULL,
 duration REAL NOT NULL, winner TEXT, rounds_won INTEGER NOT NULL,
 rounds_lost INTEGER NOT NULL, rounds_drawn INTEGER NOT NULL,
 game_version TEXT NOT NULL, model_id TEXT, status TEXT NOT NULL
 CHECK(status IN ('completed','abandoned')));
CREATE TABLE IF NOT EXISTS combat (
 match_id TEXT REFERENCES matches(id), fighter TEXT, punches INTEGER, kicks INTEGER,
 specials INTEGER, hits INTEGER, blocked INTEGER, blocks INTEGER, dodges INTEGER,
 evasions INTEGER, damage_dealt REAL, damage_received REAL, stamina REAL,
 punch_hits INTEGER, kick_hits INTEGER, special_hits INTEGER,
 PRIMARY KEY(match_id,fighter));
CREATE TABLE IF NOT EXISTS rounds (
 match_id TEXT REFERENCES matches(id), number INTEGER, duration REAL,
 winner TEXT, health_player REAL, health_opponent REAL, outcome TEXT,
 PRIMARY KEY(match_id,number));
CREATE TABLE IF NOT EXISTS behaviour (
 match_id TEXT PRIMARY KEY REFERENCES matches(id), style TEXT, attacks INTEGER,
 defensive INTEGER, toward REAL, away REAL, still REAL, repeated INTEGER);
CREATE TABLE IF NOT EXISTS movement (
 match_id TEXT REFERENCES matches(id), sample INTEGER, player_x REAL,
 opponent_x REAL, PRIMARY KEY(match_id,sample));
CREATE TABLE IF NOT EXISTS event_counts (
 match_id TEXT REFERENCES matches(id), kind TEXT, count INTEGER,
 PRIMARY KEY(match_id,kind));
"""


class Database:
    def __init__(self, path=DEFAULT_DB):
        self.path = Path(path)

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=3)
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def initialize(self):
        with closing(self.connect()) as conn, conn:
            conn.executescript(SCHEMA)
            versions = conn.execute("SELECT version FROM schema_version").fetchall()
            if not versions:
                conn.execute("INSERT INTO schema_version VALUES (?)", (SCHEMA_VERSION,))
            elif versions != [(SCHEMA_VERSION,)]:
                raise ValueError("Unsupported analytics schema version")

    def save(self, match, combat, rounds, behaviour, movement, events=None):
        """Atomically insert a snapshot. A repeated ID leaves the original intact."""
        self.initialize()
        with closing(self.connect()) as conn, conn:
            cursor = conn.execute("INSERT INTO matches VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                                  "ON CONFLICT(id) DO NOTHING", match)
            if not cursor.rowcount:
                return False
            conn.executemany("INSERT INTO combat VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                             ((match[0], *row) for row in combat))
            conn.executemany("INSERT INTO rounds VALUES (?,?,?,?,?,?,?)",
                             ((match[0], *row) for row in rounds))
            conn.execute("INSERT INTO behaviour VALUES (?,?,?,?,?,?,?,?)", (match[0], *behaviour))
            conn.executemany("INSERT INTO movement VALUES (?,?,?,?)",
                             ((match[0], *row) for row in movement))
            conn.executemany("INSERT INTO event_counts VALUES (?,?,?)",
                             ((match[0], kind, count) for kind, count in (events or {}).items()))
        return True
