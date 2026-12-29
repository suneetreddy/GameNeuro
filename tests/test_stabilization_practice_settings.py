from collections import defaultdict

import pygame

from game.combat import Action, CombatPhase
from game.config import Settings
from game.engine import Game
from game.match import STEP
from game.navigation import State


def test_practice_is_stationary_and_never_recorded():
    game = Game()
    try:
        game.action("practice")
        game.action("confirm")
        assert game.practice and game.collector is None
        x = game.match.opponent.x
        game.match.player.x = x-80
        game.action("dummy_mode")
        assert game.match.dummy.mode == "Guard"
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_j))
        game.events()
        for _ in range(40):
            game.update(STEP, defaultdict(bool))
        assert game.match.opponent.x == x
        assert game.match.remaining == 60
        game.action("dummy_mode")
        assert game.match.dummy.mode == "Strike"
        game.action("pause")
        assert game.nav.state == State.PAUSE
        game.action("menu")
        game.action("play")
        game.action("confirm")
        assert not game.practice and game.collector is not None
    finally:
        game.collector = None
        pygame.quit()


def test_rebinding_survives_new_game_and_reset():
    game = Game()
    try:
        game.action("settings")
        game.action("controls")
        game.action("bind_light")
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_b))
        game.events()
        assert game.binding_message == "Binding saved"
        restarted = Game()
        assert restarted.settings.keys["light"] == "b"
        restarted.action("play")
        restarted.action("confirm")
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_b))
        restarted.events()
        restarted.update(STEP, defaultdict(bool))
        assert restarted.match.combatants[0].attack == Action.LIGHT
        restarted.action("settings")
        restarted.action("controls")
        restarted.action("reset_keys")
        assert Settings.load().keys["light"] == "j"
        restarted.collector = None
    finally:
        pygame.quit()


def test_implicit_arrow_bindings_cannot_conflict():
    pygame.init()
    try:
        settings = Settings()
        assert not settings.bind("light", pygame.K_LEFT)
        assert not settings.bind("heavy", pygame.K_UP)
        assert not settings.bind("light", pygame.K_k)
    finally:
        pygame.quit()


def test_invalid_settings_and_failed_binding_save(tmp_path, monkeypatch):
    path = tmp_path / "broken.json"
    path.write_text("{invalid", encoding="utf-8")
    assert Settings.load(path) == Settings()
    game = Game()
    try:
        monkeypatch.setattr(Settings, "save", lambda self, path=None: False)
        game.action("settings")
        game.action("controls")
        game.action("bind_light")
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_b))
        game.events()
        assert game.settings.keys["light"] == "j"
        assert "could not" in game.binding_message
    finally:
        pygame.quit()
