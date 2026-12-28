"""Keep automated gameplay telemetry out of the user's local database."""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pytest
from analytics.database import Database


@pytest.fixture(autouse=True)
def isolated_analytics_database(tmp_path, monkeypatch):
    original = Database.__init__

    def initialize(self, path=None):
        original(self, path if path is not None else tmp_path / "gameplay.sqlite3")

    monkeypatch.setattr(Database, "__init__", initialize)
    monkeypatch.setattr("game.config.settings_path", lambda: tmp_path / "settings.json")
