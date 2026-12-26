"""Headless checks for the Day 1 navigation and rendering flow."""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest
from game.engine import Game
from game.navigation import State
from fighters.characters import FIGHTERS


@pytest.fixture
def game():
    instance = Game()
    yield instance
    pygame.quit()


def test_initialization(game):
    assert game.nav.state == State.MENU
    assert game.canvas.get_size() == (1280, 720)
    assert game.running


def test_selection_and_preview(game):
    game.action("play")
    assert game.nav.state == State.SELECT
    game.action("select1")
    assert FIGHTERS[game.nav.selected].name == "VORTEX"
    game.action("confirm")
    assert game.nav.state == State.ARENA


def test_pause_and_settings_return(game):
    for action in ("play", "confirm", "pause", "settings"):
        game.action(action)
    assert game.nav.state == State.SETTINGS
    game.action("back")
    assert game.nav.state == State.PAUSE
    game.action("resume")
    assert game.nav.state == State.ARENA
    game.action("pause")
    game.action("menu")
    assert game.nav.state == State.MENU


def test_help_and_settings(game):
    game.action("help")
    assert game.nav.state == State.HELP
    game.action("back")
    game.action("settings")
    game.action("fps")
    game.action("scanlines")
    assert game.settings.show_fps
    assert not game.settings.scanlines
    game.action("back")
    assert game.nav.state == State.MENU


@pytest.mark.parametrize("state", list(State))
def test_all_screens_render(game, state):
    game.nav.state = state
    game.draw(1/60)
    assert game.ui.buttons


def test_scaled_pointer(game):
    assert game.logical_pos((640, 360)) == (640, 360)
    game.draw(1/60)
    assert game.ui.hit((150, 380)) == "play"
