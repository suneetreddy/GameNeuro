"""Pygame analytics browser. Charts are cached until data or selection changes."""
from pathlib import Path
from io import BytesIO
import sqlite3
import pygame

from analytics.database import Database
from analytics.experiment_paths import TRAINING, EVALUATION


class Dashboard:
    tabs = ("Overview", "History", "Player", "AI", "Export")

    def __init__(self):
        self.tab = 0
        self.page = 0
        self.filters = {"fighter": None, "mode": None, "difficulty": None}
        self.chart = 0
        self.key = self.surface = None
        self.data_key = self.data = None
        self.message = ""

    def action(self, action):
        if action.startswith("analytics_tab"):
            self.tab = int(action[-1])
            self.page = self.chart = 0
        elif action == "analytics_next":
            self.page += 1
        elif action == "analytics_prev":
            self.page = max(0, self.page-1)
        elif action == "analytics_chart":
            self.chart = 1-self.chart
        elif action.startswith("analytics_filter_"):
            name = action.removeprefix("analytics_filter_")
            choices = {"fighter": (None, "NEON", "VORTEX"),
                       "mode": (None, "Classic", "Learning", "Adaptive"),
                       "difficulty": (None, "Easy", "Normal", "Hard")}[name]
            self.filters[name] = choices[(choices.index(self.filters[name])+1) % len(choices)]
            self.page = 0
        elif action.startswith("analytics_export_"):
            from analytics.export import export_csv
            try:
                self.message = "Exported " + str(export_csv(action.removeprefix("analytics_export_")))
            except (OSError, ValueError, sqlite3.Error) as exc:
                self.message = f"Export failed: {exc}"
        elif action == "analytics_report":
            from analytics.reports import generate
            try:
                self.message = "Report: " + str(generate())
            except (OSError, ValueError, sqlite3.Error) as exc:
                self.message = f"Report failed: {exc}"

    def draw(self, surface, ui, dt):
        from analytics import processor as p, visualizations as v
        from game.config import CYAN, SILVER, WHITE, PINK
        label = lambda text, x, y, size=20, color=WHITE: ui.label(surface, str(text), (x, y), size, color)
        button = lambda rect, text, action, active=False: ui.button(surface, rect, text, action, dt, active)
        ui.panel(surface, (35, 30, 1210, 650))
        label("ANALYTICS / LOCAL", 65, 45, 30, CYAN)
        for i, tab in enumerate(self.tabs):
            button((65+i*224, 95, 212, 42), tab, f"analytics_tab{i}", i == self.tab)
        button((65, 620, 160, 42), "Back", "back")
        if self.tab in (0, 1, 2):
            for i, name in enumerate(self.filters):
                button((245+i*260, 620, 248, 42), f"{name}: {self.filters[name] or 'All'}",
                       "analytics_filter_" + name)
        try:
            if self.tab == 4:
                for i, kind in enumerate(("matches", "combat", "rounds", "behaviour", "training", "evaluation")):
                    button((80+(i%3)*350, 180+(i//3)*65, 330, 48), "Export " + kind,
                           "analytics_export_" + kind)
                button((80, 320, 330, 48), "Generate HTML report", "analytics_report")
                label(self.message[:100], 80, 400, 18, SILVER)
                return
            db = Database()
            stamp = db.path.stat().st_mtime_ns if db.path.exists() else 0
            exp = tuple(Path(n).stat().st_mtime_ns if Path(n).exists() else 0 for n in (TRAINING, EVALUATION))
            data_key = (tuple(self.filters.values()), stamp, exp)
            if data_key != self.data_key:
                self.data = (p.history(db, **self.filters), p.player_rows(db, **self.filters),
                             p.load_table("behaviour", db), p.load_table("movement", db),
                             p.evaluation_summary(p.experiment(EVALUATION)), p.experiment(TRAINING))
                self.data_key = data_key
            matches, players, styles, movement, ev, training = self.data
            stats = p.summary(players)
            if self.tab == 0:
                lines = ["Completed matches  " + str(stats["matches"]),
                         f"Win rate  {stats['win_rate']:.1%}",
                         f"Average damage  {stats['damage_dealt']:.1f}",
                         f"Attack accuracy  {stats['accuracy']:.1%}"]
                if not matches.empty:
                    styles = styles[styles.match_id == matches.iloc[0].id]
                else:
                    styles = styles.iloc[:0]
                lines.append("Latest style  " + (str(styles.iloc[0].style) if not styles.empty else "No data"))
            elif self.tab == 1:
                lines = ["Recent completed matches" if not matches.empty else "No completed matches yet. Play a match to begin."]
                start = min(self.page*7, max(0, len(matches)-1))
                for _, row in matches.iloc[start:start+7].iterrows():
                    lines.append(f"{str(row.timestamp)[:10]}  {row.fighter}  {row.ai_mode}  {row.difficulty}  {row.winner}  {row.duration:.0f}s")
                button((850, 555, 150, 42), "Previous", "analytics_prev")
                button((1010, 555, 150, 42), "Next", "analytics_next")
                if start+7 >= len(matches):
                    self.page = start//7
            elif self.tab == 2:
                lines = [f"Punch / kick / special  {stats['punch']:.1%} / {stats['kick']:.1%} / {stats['special']:.1%}",
                         f"Defense effectiveness  {stats['defense']:.1%}",
                         f"Average stamina  {stats['stamina']:.1f}"]
                for name, group in p.grouped(players, "fighter").items():
                    lines.append(f"{name}  {group['matches']} matches  {group['win_rate']:.1%} wins")
                move = p.movement_summary(movement[movement.match_id.isin(matches.id)])
                if move:
                    lines.append(f"Edge {move['edge']:.0%} / centre {move['centre']:.0%}")
                    lines.append(f"Mean distance {move['distance']:.0f}")
                note = p.observation(players)
                if note:
                    lines.append(note[:55])
                button((850, 555, 310, 42), "Switch chart", "analytics_chart")
            else:
                lines = ["Frozen AI evaluation / seed 42 model"]
                for name, row in ev.iterrows():
                    lines.append(f"{name}: n={row.n:.0f}  wins {row.win_rate:.1%}  reward {row.reward:.1f}")
                lines.append(f"Training episodes: {len(training)} / model: agent.npz")
                button((850, 555, 310, 42), "Training / evaluation", "analytics_chart")
            for i, line in enumerate(lines):
                label(line, 80, 165+i*44, 20, SILVER)
            if self.tab in (0, 2, 3):
                key = (self.tab, self.chart, tuple(self.filters.values()), stamp, exp)
                if key != self.key:
                    self.surface = None
                    if self.tab == 3:
                        data = (v.training_chart(training) if self.chart else
                                v.evaluation_chart(ev))
                    elif self.tab == 2 and self.chart:
                        data = v.movement_chart(movement[movement.match_id.isin(matches.id)])
                    else:
                        data = v.player_chart(players)
                    if data:
                        image = pygame.image.load(BytesIO(data), "chart.png")
                        self.surface = pygame.transform.smoothscale(image, (480, 300))
                    self.key = key
                if self.surface:
                    surface.blit(self.surface, (700, 200))
                else:
                    label("Insufficient recorded data", 750, 250, 20, PINK)
        except (OSError, ValueError, sqlite3.Error, ImportError) as exc:
            label(f"Analytics unavailable: {exc}"[:95], 80, 520, 18, PINK)
