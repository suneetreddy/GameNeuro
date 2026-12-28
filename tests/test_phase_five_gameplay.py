"""Regression tests for responsive movement, input and hit chains."""
from dataclasses import replace

import pygame
import pytest

from game.combat import Action, Combat, CombatPhase, resolve_hits
from game.config import Settings
from game.input import InputBuffer
from game.match import Match, STEP


def test_acceleration_braking_and_reversal():
    fighter = Match().player
    fighter.update(STEP, 1)
    assert 0 < fighter.velocity_x < fighter.movement.speed
    for _ in range(30):
        fighter.update(STEP, 1)
    speed = fighter.velocity_x
    fighter.update(STEP, -1)
    assert 0 < fighter.velocity_x < speed
    for _ in range(50):
        fighter.update(STEP)
    assert fighter.velocity_x == 0


def test_buffer_expiry_priority_and_recovery():
    fighter, combat = Match().player, Combat()
    buffer = InputBuffer(.18)
    combat.phase = CombatPhase.RECOVERY
    buffer.press(Action.LIGHT)
    buffer.press(Action.HEAVY)
    assert buffer.consume(.05, combat, fighter) == Action.NONE
    combat.phase = CombatPhase.READY
    assert buffer.consume(.01, combat, fighter) == Action.HEAVY
    buffer.press(Action.LIGHT)
    combat.phase = CombatPhase.STUN
    buffer.consume(.2, combat, fighter)
    assert not buffer.pending


def test_combo_links_scale_and_reset_on_interrupt():
    match = Match()
    a, b = match.fighters
    a.x, b.x = 300, 380
    c, other = match.combatants
    c.phase, c.attack = CombatPhase.ACTIVE, Action.LIGHT
    assert resolve_hits(match.fighters, match.combatants)[0].combo == 1
    c.hit = False
    event = resolve_hits(match.fighters, match.combatants)[0]
    assert event.combo == 2 and event.damage == pytest.approx(9)
    c.receive(a, 1, .1, 0)
    assert c.combo_count == 0


def test_settings_roundtrip_and_invalid_bindings(tmp_path):
    pygame.init()
    path = tmp_path / "settings.json"
    settings = Settings()
    assert not settings.bind("light", pygame.K_k)
    assert not settings.bind("light", pygame.K_ESCAPE)
    assert settings.bind("light", pygame.K_b)
    settings.quality = "Low"
    assert settings.save(path)
    assert Settings.load(path) == settings
    path.write_text('{"keys": {"light": "invalid"}, "quality": "broken"}', encoding="utf-8")
    assert Settings.load(path) == Settings()
    pygame.quit()
