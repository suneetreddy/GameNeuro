"""Headless integration checks for the playable Phase 2 screens."""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from collections import defaultdict
import pygame

from game.combat import Action
from game.engine import Game
from game.match import MatchPhase, STEP
from game.navigation import State


def test_difficulty_debug_and_results_flow():
    game = Game()
    try:
        game.action("play")
        game.action("difficulty")
        assert game.difficulty == "Hard"
        game.action("confirm")
        assert game.match.difficulty == "Hard"
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F3))
        game.events()
        assert game.debug
        game.match.player.x = 400
        game.match.opponent.x = 480
        game.match.update(STEP, action=Action.SPECIAL)
        game.draw(1/60)
        game.match.wins[0] = 1
        game.match.opponent.health = 0
        game.match.update(STEP)
        game.update(2.6, defaultdict(bool))
        assert game.match.phase == MatchPhase.FINISHED
        assert game.nav.state == State.RESULTS
        game.draw(1/60)
        assert game.ui.hit((400, 420)) == "restart"
        game.action("restart")
        assert game.nav.state == State.ARENA
        assert game.match.wins == [0, 0]
    finally:
        pygame.quit()


def test_audio_controls_and_failure_tolerance():
    game = Game()
    try:
        game.action("mute")
        assert game.audio.muted
        old_volume = game.audio.volume
        game.action("volume")
        assert game.audio.volume != old_volume
        game.audio.sounds.clear()
        game.audio.play("special")
        game.action("settings")
        game.draw(1/60)
    finally:
        pygame.quit()
