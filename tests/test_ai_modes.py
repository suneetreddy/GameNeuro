import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from ai.q_learning import QLearner
from ai.learning_opponent import LearningOpponent
from ai.adaptive_opponent import AdaptiveOpponent
from game.engine import Game
from game.match import Match, STEP


def test_modes_and_missing_model_fallback():
    learner = QLearner()
    for mode, cls in (("Learning", LearningOpponent), ("Adaptive", AdaptiveOpponent)):
        match = Match(ai_enabled=True, ai_mode=mode, learner=learner)
        assert isinstance(match.ai, cls)
        assert match.active_mode == mode
        for _ in range(40):
            match.update(STEP)
        assert not learner.table
        assert Match(ai_enabled=True, ai_mode=mode).active_mode == "Classic"


def test_mode_selection_and_debug():
    game = Game()
    try:
        game.action("play")
        game.action("ai_mode")
        assert game.ai_mode == "Learning"
        game.action("ai_mode")
        assert game.ai_mode == "Adaptive"
        game.learner = None
        game.action("confirm")
        assert game.match.active_mode == "Classic"
        game.debug = True
        game.draw(1/60)
        game.learner = QLearner()
        game.action("restart")
        game.update(.5)
        game.draw(1/60)
        assert game.match.active_mode == "Adaptive"
    finally:
        pygame.quit()


def test_all_modes_render_and_advance():
    game = Game()
    try:
        game.learner = QLearner()
        game.action("play")
        for mode in ("Classic", "Learning", "Adaptive"):
            game.ai_mode = mode
            game.action("confirm")
            game.debug = True
            game.update(.5)
            game.draw(1/60)
            assert game.match.active_mode == mode
            assert game.match.elapsed > 0
    finally:
        pygame.quit()
