"""Bounded match telemetry. Disk writes occur once at match exit."""
from collections import Counter
from datetime import datetime, timezone
from uuid import uuid4

from game.combat import Action, ATTACKS
from game.config import VERSION
from game.match import ROUND_SECONDS

ATTACK_NAMES = (Action.LIGHT, Action.HEAVY, Action.SPECIAL)


def classify(counts, movement):
    attacks = sum(counts[a.value] for a in ATTACK_NAMES)
    defense = counts["block"]
    dodges = counts["dodge"]
    if attacks + defense + dodges < 8:
        return "insufficient data"
    if dodges >= 3 and dodges + movement["away"] > .45 * (attacks + defense + dodges):
        return "evasive"
    if attacks >= 5 and max(counts[a.value] for a in ATTACK_NAMES) >= .75 * attacks:
        return "repetitive"
    if defense > attacks:
        return "defensive"
    if attacks > 1.5 * defense:
        return "aggressive"
    return "balanced"


class Collector:
    def __init__(self, match, sample_interval=.25, max_samples=4096, model_id=None):
        if sample_interval <= 0 or max_samples < 1:
            raise ValueError("Invalid sampling settings")
        self.id = str(uuid4())
        self.timestamp = datetime.now(timezone.utc).isoformat()
        self.fighters = [f.spec.name for f in match.fighters]
        self.mode = match.active_mode
        self.difficulty = match.difficulty
        self.model_id = model_id
        self.interval, self.limit = sample_interval, max_samples
        self.next_sample = self.time = 0.
        self.counts = [Counter(), Counter()]
        self.moves = Counter()
        self.samples, self.rounds = [], []
        self.events = Counter({"match_start": 1, "round_start": 1})
        self.round_number = 1
        self.evaded = set()
        self.last_attack = None
        self.repeated = 0

    def step(self, match, dt, activations, events, attacks, spent, evaded, decision):
        self.time += dt
        if decision:
            self.events["ai_selection"] += 1
        if match.round_number != self.round_number:
            self.round_number = match.round_number
            self.events["round_start"] += 1
            self.evaded.clear()
        for i, action in enumerate(activations):
            c = self.counts[i]
            c["stamina"] += spent[i]
            if action is not None:
                c[action.value] += 1
                if i == 0 and action in ATTACKS:
                    self.repeated += int(action == self.last_attack)
                    self.last_attack = action
                self.events["attack_activation" if action in ATTACKS else action.value + "_activation"] += 1
                self.evaded.discard(i)
        for i in evaded:
            if i not in self.evaded:
                self.counts[1-i]["evasions"] += 1
                self.evaded.add(i)
                self.events["evasion"] += 1
        for e in events:
            a, b = self.counts[e.attacker], self.counts[e.defender]
            a["dealt"] += e.damage
            b["received"] += e.damage
            self.events["damage"] += 1
            if e.kind == "hit":
                a["hits"] += 1
                if attacks[e.attacker]:
                    a[attacks[e.attacker].value + "_hits"] += 1
                self.events["hit"] += 1
            else:
                a["blocked"] += 1
                b["blocks"] += 1
                self.events["block"] += 1
        if self.time + 1e-9 >= self.next_sample:
            a, b = match.fighters
            if len(self.samples) < self.limit:
                self.samples.append((len(self.samples), a.x, b.x))
            direction = a.moving * (1 if b.x > a.x else -1)
            self.moves["toward" if direction > 0 else "away" if direction < 0 else "still"] += self.interval
            self.next_sample = self.time + self.interval

    def round_end(self, match):
        a, b = match.fighters
        winner = "player" if a.health > b.health else "opponent" if b.health > a.health else "draw"
        ko = min(a.health, b.health) <= 0
        self.rounds.append((match.round_number, ROUND_SECONDS-match.remaining, winner,
                            a.health, b.health, "knockout" if ko else "timeout"))
        self.events["round_complete"] += 1
        if ko:
            self.events["knockout"] += 1

    def snapshot(self, match, completed):
        rows = []
        for name, c in zip(self.fighters, self.counts):
            rows.append((name, c["light"], c["heavy"], c["special"], c["hits"], c["blocked"],
                         c["blocks"], c["dodge"], c["evasions"], c["dealt"], c["received"],
                         c["stamina"], c["light_hits"], c["heavy_hits"], c["special_hits"]))
        c = self.counts[0]
        attacks = sum(c[a.value] for a in ATTACK_NAMES)
        style = classify(c, self.moves)
        events = self.events.copy()
        events["match_complete" if completed else "match_abandoned"] = 1
        events["missed_attack"] = max(0, attacks - c["hits"] - c["blocked"])
        summary = (style, attacks, c["block"] + c["dodge"], self.moves["toward"],
                   self.moves["away"], self.moves["still"],
                   self.repeated)
        record = (self.id, self.timestamp, *self.fighters, self.mode, self.difficulty, self.time,
                  ("player" if match.winner == 0 else "opponent" if match.winner == 1 else None)
                  if completed else None, match.wins[0], match.wins[1],
                  sum(r[2] == "draw" for r in self.rounds), VERSION, self.model_id,
                  "completed" if completed else "abandoned")
        return record, rows, self.rounds.copy(), summary, self.samples.copy(), events

    def save(self, database, match, completed):
        return database.save(*self.snapshot(match, completed))
