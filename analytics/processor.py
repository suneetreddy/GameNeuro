"""Pandas views of local human matches and separate experiment files."""
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd

from analytics.database import Database

TABLES = ("matches", "combat", "rounds", "behaviour", "movement", "event_counts")


def load_table(table, database=None):
    if table not in TABLES:
        raise ValueError("Unknown table")
    db = database or Database()
    db.initialize()
    with closing(db.connect()) as conn:
        return pd.read_sql_query(f"SELECT * FROM {table}", conn)


def history(database=None, start=None, end=None, fighter=None, mode=None, difficulty=None):
    frame = load_table("matches", database)
    if frame.empty:
        return frame
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True, errors="coerce")
    frame["duration"] = pd.to_numeric(frame["duration"], errors="coerce")
    frame = frame.dropna(subset=["id", "timestamp"]).drop_duplicates("id")
    frame = frame[frame.status == "completed"]
    for column, value in (("fighter", fighter), ("ai_mode", mode), ("difficulty", difficulty)):
        if value is not None:
            frame = frame[frame[column] == value]
    if start:
        frame = frame[frame.timestamp >= pd.to_datetime(start, utc=True)]
    if end:
        frame = frame[frame.timestamp < pd.to_datetime(end, utc=True)]
    return frame.sort_values("timestamp", ascending=False)


def ratio(a, b):
    return float(a / b) if b else 0.


def player_rows(database=None, **filters):
    matches = history(database, **filters)
    combat = load_table("combat", database)
    if matches.empty or combat.empty:
        return matches.iloc[:0].copy()
    frame = matches.merge(combat, left_on=["id", "fighter"], right_on=["match_id", "fighter"])
    for col in ("punches", "kicks", "specials", "hits", "blocks", "dodges", "evasions",
                "damage_dealt", "damage_received", "stamina", "punch_hits", "kick_hits", "special_hits"):
        frame[col] = pd.to_numeric(frame[col], errors="coerce").fillna(0).clip(lower=0)
    return frame


def summary(frame):
    n = len(frame)
    if not n:
        return dict(matches=0, wins=0, losses=0, draws=0, win_rate=0., duration=0.,
                    damage_dealt=0., damage_received=0., accuracy=0., punch=0., kick=0.,
                    special=0., defense=0., stamina=0., fighter=None)
    wins = int((frame.winner == "player").sum())
    losses = int((frame.winner == "opponent").sum())
    attacks = frame.punches + frame.kicks + frame.specials
    return dict(matches=n, wins=wins, losses=losses, draws=n-wins-losses,
                win_rate=ratio(wins, n), duration=float(frame.duration.mean()),
                damage_dealt=float(frame.damage_dealt.mean()), damage_received=float(frame.damage_received.mean()),
                accuracy=ratio(frame.hits.sum(), attacks.sum()),
                punch=ratio(frame.punch_hits.sum(), frame.punches.sum()),
                kick=ratio(frame.kick_hits.sum(), frame.kicks.sum()),
                special=ratio(frame.special_hits.sum(), frame.specials.sum()),
                defense=ratio(frame.blocks.sum()+frame.evasions.sum(), frame.blocks.sum()+frame.dodges.sum()),
                stamina=float(frame.stamina.mean()), fighter=frame.fighter.mode().iloc[0])


def grouped(frame, column):
    if column not in ("difficulty", "ai_mode", "fighter"):
        raise ValueError("Unsupported grouping")
    return {str(key): summary(group) for key, group in frame.groupby(column)} if not frame.empty else {}


def rolling(frame, window=5):
    if window < 1:
        raise ValueError("Window must be positive")
    if frame.empty:
        return pd.Series(dtype=float)
    return (frame.sort_values("timestamp").winner == "player").astype(float).rolling(window, min_periods=1).mean()


def experiment(path):
    path = Path(path)
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def evaluation_summary(frame):
    if frame.empty:
        return pd.DataFrame()
    required = {"policy", "result", "reward", "damage_dealt", "damage_received", "duration", "decision_ms"}
    if not required.issubset(frame.columns):
        raise ValueError("Incomplete evaluation columns")
    data = frame.assign(win=(frame.result == "win").astype(float),
                        draw=(frame.result == "draw").astype(float))
    return data.groupby("policy").agg(n=("win", "size"), win_rate=("win", "mean"),
                                      draw_rate=("draw", "mean"), reward=("reward", "mean"),
                                      damage_dealt=("damage_dealt", "mean"),
                                      damage_received=("damage_received", "mean"),
                                      duration=("duration", "mean"), decision_ms=("decision_ms", "mean"))


def movement_summary(frame):
    """Fractions of sampled positions within 110 units of an edge or centre."""
    if frame.empty:
        return {}
    x = frame.player_x.to_numpy(dtype=float)
    distance = np.abs(x - frame.opponent_x.to_numpy(dtype=float))
    valid = np.isfinite(x) & np.isfinite(distance)
    x, distance = x[valid], distance[valid]
    if not len(x):
        return {}
    return dict(edge=float(np.mean((x < 200) | (x > 1080))),
                centre=float(np.mean(np.abs(x-640) < 110)),
                distance=float(np.mean(distance)), samples=len(x))


def observation(frame):
    """Describe attack effectiveness only with at least five attempts per type."""
    if frame.empty:
        return None
    candidates = []
    for name, attempts, hits in (("punch", "punches", "punch_hits"),
                                  ("kick", "kicks", "kick_hits"),
                                  ("special", "specials", "special_hits")):
        n = frame[attempts].sum()
        if n >= 5:
            candidates.append((name, float(frame[hits].sum()/n), n))
    if len(candidates) < 2:
        return None
    common = max(candidates, key=lambda item: item[2])
    best = max(candidates, key=lambda item: item[1])
    if best[1] <= common[1]:
        return None
    return f"You use {common[0]} most among sampled attacks, while {best[0]} has higher recorded accuracy."
