"""End-to-end regressions for local input and match persistence."""
from collections import defaultdict

import pygame
import pytest

from game.combat import Action, CombatPhase
from game.engine import Game
from game.match import STEP


@pytest.fixture
def game():
    instance = Game()
    instance.action("play")
    instance.action("confirm")
    instance.match.ai_enabled = False
    yield instance
    instance.collector = None
    pygame.quit()


def press(game, key):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    game.events()


@pytest.mark.parametrize("key,action", [(pygame.K_j, Action.LIGHT), (pygame.K_k, Action.HEAVY),
                                        (pygame.K_u, Action.SPECIAL), (pygame.K_SPACE, Action.DODGE)])
def test_keyboard_action_reaches_simulation(game, key, action):
    press(game, key)
    game.update(1/60, defaultdict(bool))
    combat = game.match.combatants[0]
    assert combat.attack == action if action != Action.DODGE else combat.phase == CombatPhase.DODGE


def test_buffer_survives_recovery_across_slow_render_frames(game):
    press(game, pygame.K_j)
    game.update(1/60, defaultdict(bool))
    game.update(.22, defaultdict(bool))
    assert game.match.combatants[0].phase == CombatPhase.RECOVERY
    press(game, pygame.K_k)
    game.update(.1, defaultdict(bool))
    game.update(.1, defaultdict(bool))
    assert game.match.combatants[0].attack == Action.HEAVY


def test_keyboard_attack_hits_target(game):
    game.match.player.x, game.match.opponent.x = 300, 380
    press(game, pygame.K_j)
    for _ in range(35):
        game.update(STEP, defaultdict(bool))
    assert game.match.opponent.health < 100


def test_quick_block_tap_is_not_lost_between_frames(game):
    press(game, pygame.K_l)
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_l))
    game.events()
    game.update(1/60, defaultdict(bool))
    assert game.match.combatants[0].phase == CombatPhase.BLOCK


def test_keyboard_combo_links_after_recovery(game):
    game.match.player.x, game.match.opponent.x = 300, 370
    press(game, pygame.K_j)
    for _ in range(29):
        game.update(STEP, defaultdict(bool))
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_j))
    game.events()
    press(game, pygame.K_j)
    for _ in range(36):
        game.update(STEP, defaultdict(bool))
    assert game.match.combatants[0].combo_count == 2


def test_stamina_rejection_is_visible(game):
    game.match.player.stamina = 0
    press(game, pygame.K_u)
    game.update(1/60, defaultdict(bool))
    assert game.combat_notice == "Not enough stamina"
    assert game.notice_left > 0


def test_cooldown_and_directional_dodge(game):
    game.match.combatants[0].cooldowns[Action.SPECIAL] = 2
    press(game, pygame.K_u)
    game.update(STEP, defaultdict(bool))
    assert game.combat_notice == "Action cooling down"
    press(game, pygame.K_SPACE)
    x = game.match.player.x
    game.update(STEP, defaultdict(bool, {pygame.K_d: True}))
    assert game.match.combatants[0].dodge_direction == 1
    assert game.match.player.x > x
