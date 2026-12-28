"""A delayed, seedable rule-based controller. It only sees sampled observations."""
from dataclasses import dataclass
from enum import Enum
import random

from game.combat import Action, CombatPhase


class AIState(str, Enum):
    IDLE = "idle"
    APPROACH = "approach"
    RETREAT = "retreat"
    ATTACK = "attack"
    DEFEND = "defend"
    DODGE = "dodge"
    RECOVER = "recover"


@dataclass(frozen=True)
class Difficulty:
    reaction: float
    interval: float
    defense: float
    special: float
    preferred_range: float


DIFFICULTIES = {
    "Easy": Difficulty(.38, .65, .28, .08, 82),
    "Normal": Difficulty(.22, .36, .62, .25, 92),
    "Hard": Difficulty(.13, .23, .84, .38, 105),
}


@dataclass(frozen=True)
class Command:
    direction: int = 0
    jump: bool = False
    crouch: bool = False
    action: Action = Action.NONE


@dataclass(frozen=True)
class Observation:
    distance: float
    toward: int
    health: float
    stamina: float
    enemy_phase: CombatPhase
    phase: CombatPhase
    available: frozenset
    x: float
    enemy_health: float = 100


class RuleOpponent:
    def __init__(self, difficulty="Normal", seed=0):
        self.difficulty = difficulty
        self.rules = DIFFICULTIES[difficulty]
        self.rng = random.Random(seed)
        self.state = AIState.IDLE
        self.command = Command()
        self.until_sample = 0.0
        self.pending = None
        self.delay = 0.0

    def decide(self, obs):
        r = self.rules
        if obs.phase not in (CombatPhase.READY, CombatPhase.BLOCK):
            return AIState.RECOVER, Command()
        threat = obs.enemy_phase in (CombatPhase.STARTUP, CombatPhase.ACTIVE)
        defense_chance = min(.95, r.defense + (.12 if obs.health < 30 else 0))
        if threat and obs.distance < 155 and self.rng.random() < defense_chance:
            if Action.DODGE in obs.available and self.rng.random() < .3:
                return AIState.DODGE, Command(action=Action.DODGE)
            if Action.BLOCK in obs.available:
                return AIState.DEFEND, Command(action=Action.BLOCK)
        if obs.stamina < 18:
            direction = -obs.toward if obs.distance < 140 and 160 < obs.x < 1120 else 0
            return AIState.RECOVER, Command(direction)
        if obs.distance > r.preferred_range + 30:
            return AIState.APPROACH, Command(obs.toward)
        retreating = obs.stamina < 40 or (obs.health < 30 and obs.stamina < 55)
        if obs.distance < r.preferred_range - 30 and retreating and 160 < obs.x < 1120:
            return AIState.RETREAT, Command(-obs.toward)
        if Action.SPECIAL in obs.available and self.rng.random() < r.special:
            return AIState.ATTACK, Command(action=Action.SPECIAL)
        for action in ((Action.HEAVY, Action.LIGHT) if obs.distance > 95 else (Action.LIGHT, Action.HEAVY)):
            if action in obs.available:
                return AIState.ATTACK, Command(action=action)
        return AIState.IDLE, Command()

    def update(self, dt, observe):
        self.until_sample -= dt
        if self.until_sample <= 0 and self.pending is None:
            self.pending = self.decide(observe)
            self.delay = self.rules.reaction
            self.until_sample = self.rules.interval
        if self.pending is not None:
            self.delay -= dt
            if self.delay <= 0:
                self.state, self.command = self.pending
                self.pending = None
                return self.command
        # Movement and blocking persist. Attacks and dodges are edge-triggered.
        action = Action.BLOCK if self.command.action == Action.BLOCK else Action.NONE
        return Command(self.command.direction, action=action)
