"""Headless single-round episodes using the exact playable Match simulation."""
from dataclasses import dataclass

from ai.actions import Decision, command_for, valid_decisions
from ai.opponent import Command, RuleOpponent
from ai.rewards import calculate
from ai.state_encoder import encode
from game.combat import Action, CombatPhase
from game.match import Match, MatchPhase, STEP


class ScriptedOpponent(RuleOpponent):
    def __init__(self, style, seed):
        super().__init__("Normal", seed)
        self.style = style

    def decide(self, obs):
        from ai.opponent import AIState
        if obs.phase not in (CombatPhase.READY, CombatPhase.BLOCK):
            return AIState.RECOVER, Command()
        if self.style == "defensive":
            if Action.BLOCK in obs.available and obs.distance < 150:
                return AIState.DEFEND, Command(action=Action.BLOCK)
            if obs.distance < 110:
                return AIState.RETREAT, Command(-obs.toward)
        if obs.distance > 90:
            return AIState.APPROACH, Command(obs.toward)
        for action in (Action.LIGHT, Action.HEAVY, Action.SPECIAL):
            if action in obs.available:
                return AIState.ATTACK, Command(action=action)
        return AIState.IDLE, Command()


OPPONENTS = ("Easy", "Normal", "Hard", "aggressive", "defensive")
EVALUATION_OPPONENTS = (*OPPONENTS, "counter")


class CounterOpponent(RuleOpponent):
    """Held-out spacing and counter timing, never used by mixed training."""
    def decide(self, obs):
        from ai.opponent import AIState
        threat = obs.enemy_phase in (CombatPhase.STARTUP, CombatPhase.ACTIVE)
        if threat and obs.distance < 160 and Action.DODGE in obs.available:
            return AIState.DODGE, Command(action=Action.DODGE)
        if obs.distance > 115:
            return AIState.APPROACH, Command(obs.toward)
        if Action.HEAVY in obs.available:
            return AIState.ATTACK, Command(action=Action.HEAVY)
        return AIState.RECOVER, Command()


def make_opponent(kind, seed):
    if kind == "counter":
        return CounterOpponent("Hard", seed)
    if kind in ("Easy", "Normal", "Hard"):
        return RuleOpponent(kind, seed)
    if kind in ("aggressive", "defensive"):
        return ScriptedOpponent(kind, seed)
    raise ValueError(f"Unknown opponent: {kind}")


@dataclass
class Transition:
    state: int
    valid: tuple
    reward: float
    done: bool
    info: dict


class TrainingEnv:
    def __init__(self, opponent="Normal", decision_interval=.25, max_seconds=60, weights=None):
        if decision_interval < STEP or max_seconds < STEP:
            raise ValueError("Intervals must be at least one simulation step")
        self.opponent = opponent
        self.steps = max(1, round(decision_interval / STEP))
        self.max_seconds = max_seconds
        self.weights = weights
        self.match = None
        self.done = True

    def reset(self, seed=0):
        self.match = Match(seed=seed, ai_enabled=True)
        self.match.ai = make_opponent(self.opponent, seed)
        self.time = self.blocked = 0.0
        self.done = False
        return self.observe()

    def observe(self):
        obs = self.match.observation(0)
        return encode(obs), valid_decisions(obs)

    def step(self, decision):
        if self.done:
            raise RuntimeError("Reset before stepping a finished episode")
        obs = self.match.observation(0)
        invalid = decision not in valid_decisions(obs)
        command = command_for(Decision.WAIT if invalid else decision, obs)
        return self.step_command(command, invalid)

    def step_command(self, command, invalid=False, controller=None):
        if self.done:
            raise RuntimeError("Reset before stepping a finished episode")
        before = self.match.stats[0]
        dealt, received = before.dealt, before.received
        duration = blocked = 0.0
        for tick in range(self.steps):
            # Keep block held; other combat inputs are activated once.
            if controller is not None:
                cmd = controller(self.match.observation(0))
            else:
                cmd = command if tick == 0 or command.action == Action.BLOCK else Command(command.direction)
            self.match.step(STEP, cmd)
            duration += STEP
            if self.match.events and self.match.event_age == 0:
                blocked += sum(e.damage for e in self.match.events if e.kind == "block" and e.defender == 0)
            if self.match.phase != MatchPhase.FIGHT or self.time + duration >= self.max_seconds:
                break
        self.time += duration
        self.done = self.match.phase != MatchPhase.FIGHT or self.time >= self.max_seconds
        result = None
        if self.done:
            winner = self.match.round_winner if self.match.phase != MatchPhase.FIGHT else (
                0 if self.match.player.health > self.match.opponent.health else
                1 if self.match.player.health < self.match.opponent.health else None)
            result = "win" if winner == 0 else "loss" if winner == 1 else "draw"
        reward = calculate(before.dealt-dealt, before.received-received, duration, result,
                           blocked, invalid, self.weights)
        state, valid = self.observe()
        return Transition(state, valid, reward, self.done,
                          {"result": result, "damage_dealt": before.dealt,
                           "damage_received": before.received, "duration": self.time})
