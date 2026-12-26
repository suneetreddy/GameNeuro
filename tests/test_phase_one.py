"""Phase 1 simulation and session tests."""
from collections import defaultdict
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest
from fighters.characters import FIGHTERS
from fighters.physics import Fighter, Motion, resolve_pair
from game.match import Match, LEFT_BOUND, RIGHT_BOUND
from game.engine import Game
from game.navigation import State


def test_horizontal_movement_is_time_based():
    a = Fighter(300, FIGHTERS[0])
    b = Fighter(300, FIGHTERS[0])
    for _ in range(60):
        a.update(1/60, 1)
    for _ in range(30):
        b.update(1/30, 1)
    assert a.x == pytest.approx(b.x)
    assert a.x == pytest.approx(610)


def test_jump_gravity_no_double_jump_and_ground():
    fighter = Fighter(300, FIGHTERS[0])
    fighter.update(1/120, jump=True)
    assert fighter.motion == Motion.JUMP
    velocity = fighter.velocity_y
    fighter.update(1/120, jump=True)
    assert fighter.velocity_y < velocity
    for _ in range(150):
        fighter.update(1/120)
    assert fighter.grounded
    assert fighter.elevation == 0
    assert fighter.velocity_y == 0


def test_animation_transitions():
    f = Fighter(300, FIGHTERS[0])
    f.update(.01)
    assert f.motion == Motion.IDLE
    f.update(.01, 1)
    assert f.motion == Motion.WALK_FORWARD
    f.update(.01, -1)
    assert f.motion == Motion.WALK_BACKWARD
    x = f.x
    f.update(.01, 1, crouch=True)
    assert f.motion == Motion.CROUCH
    assert f.x == x
    f.update(.01, jump=True)
    assert f.motion == Motion.JUMP
    seen = set()
    for _ in range(150):
        f.update(1/120)
        seen.add(f.motion)
    assert Motion.FALL in seen
    assert Motion.LAND in seen
    assert f.motion == Motion.IDLE


def test_boundaries():
    match = Match()
    for _ in range(500):
        match.update(1/60, -1)
    assert match.player.x == LEFT_BOUND + match.player.movement.half_width
    match.player.x = RIGHT_BOUND + 100
    match.opponent.x = RIGHT_BOUND + 100
    resolve_pair(match.player, match.opponent, LEFT_BOUND, RIGHT_BOUND)
    assert match.opponent.x <= RIGHT_BOUND - match.opponent.movement.half_width
    assert match.player.x < match.opponent.x


def test_collision_and_orientation():
    match = Match()
    for _ in range(300):
        match.update(1/60, 1)
    assert match.player.x < match.opponent.x
    gap = match.opponent.x - match.player.x
    assert gap >= match.player.movement.half_width + match.opponent.movement.half_width - 1e-6
    assert match.player.facing == 1
    assert match.opponent.facing == -1
    a, b = match.player, match.opponent
    a.x = b.x + 100
    a.face(b)
    b.face(a)
    assert a.facing == -1
    assert b.facing == 1


def test_timer_stops_at_zero_and_stats_unchanged():
    match = Match(1)
    assert match.player.spec == FIGHTERS[1]
    assert match.opponent.spec == FIGHTERS[0]
    match.update(12.5)
    assert match.remaining == pytest.approx(47.5)
    match.update(48)
    assert match.remaining == 0
    match.update(1)
    assert match.remaining == 0
    assert (match.player.health, match.opponent.stamina) == (100, 100)


@pytest.fixture
def game():
    g = Game()
    yield g
    pygame.quit()


def test_pause_resume_restart(game):
    game.action("play")
    game.action("select1")
    game.action("confirm")
    keys = defaultdict(bool, {pygame.K_d: True})
    game.update(.5, keys)
    x, remaining = game.match.player.x, game.match.remaining
    game.action("pause")
    game.update(3, keys)
    assert game.match.player.x == x
    assert game.match.remaining == remaining
    game.action("settings")
    game.update(1, keys)
    game.action("back")
    assert game.nav.state == State.PAUSE
    game.action("resume")
    game.update(.1, keys)
    assert game.match.player.x > x
    game.action("pause")
    game.action("restart")
    assert game.nav.state == State.ARENA
    assert game.match.player.x == 340
    assert game.match.opponent.x == 940
    assert game.match.remaining == 60
    assert game.match.player.spec == FIGHTERS[1]


def test_jump_event_and_render(game):
    game.action("play")
    game.action("confirm")
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_w))
    game.events()
    game.update(1/60, defaultdict(bool))
    assert game.match.player.motion == Motion.JUMP
    game.draw(1/60)
    assert game.ui.hit((1100, 660)) == "pause"
