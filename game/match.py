"""Fixed-step match simulation. Rendering and input are optional."""
from dataclasses import dataclass, replace
from enum import Enum

from ai.opponent import Command, Observation, RuleOpponent
from fighters.characters import FIGHTERS
from fighters.physics import Fighter, resolve_pair
from game.combat import Action, Combat, CombatPhase, resolve_hits
from game.practice import PracticeDummy

LEFT_BOUND = 90
RIGHT_BOUND = 1190
FLOOR_Y = 560
ROUND_SECONDS = 60.0
STEP = 1 / 120


class MatchPhase(str, Enum):
    COUNTDOWN = "countdown"
    FIGHT = "fight"
    RESULT = "result"
    FINISHED = "finished"


@dataclass
class Statistics:
    dealt: float = 0
    received: float = 0
    attacks: int = 0
    blocks: int = 0
    dodges: int = 0


class Match:
    def __init__(self, selected=0, difficulty="Normal", seed=0, ai_enabled=False, intro=False,
                 ai_mode="Classic", learner=None, practice=False):
        self.observer = None
        self.difficulty, self.seed = difficulty, seed
        self.ai_enabled, self.intro = ai_enabled, intro
        self.ai_mode, self.learner = ai_mode, learner
        self.practice = practice
        self.reset(selected)

    @property
    def fighters(self):
        return self.player, self.opponent

    def reset(self, selected):
        self.trackers = {}
        self.selected = selected
        self.wins = [0, 0]
        self.stats = [Statistics(), Statistics()]
        self.elapsed = self.accumulator = 0.0
        self.round_number = 1
        self.winner = self.round_winner = None
        self.events = []
        self.event_age = 0.0
        self.ai = RuleOpponent(self.difficulty, self.seed)
        self.start_round()

    def start_round(self):
        for tracker in self.trackers.values():
            tracker.reset()
        self.events = []
        self.event_age = 0
        self.player = Fighter(340, FIGHTERS[self.selected])
        self.opponent = Fighter(940, FIGHTERS[1-self.selected], facing=-1)
        for fighter in self.fighters:
            fighter.movement = replace(fighter.movement, speed=fighter.movement.speed * fighter.spec.speed_scale,
                                       acceleration=2800, braking=3600)
        self.combatants = [Combat(), Combat()]
        self.dummy = PracticeDummy() if self.practice else None
        self.previous_positions = [(f.x, f.elevation) for f in self.fighters]
        self.remaining = ROUND_SECONDS
        self.phase = MatchPhase.COUNTDOWN if self.intro else MatchPhase.FIGHT
        self.phase_left = 3.0 if self.intro else 0
        self.ai = RuleOpponent(self.difficulty, self.seed + self.round_number - 1)
        self.active_mode = "Classic"
        if self.ai_enabled and self.learner is not None and self.ai_mode in ("Learning", "Adaptive"):
            from ai.learning_opponent import LearningOpponent
            from ai.adaptive_opponent import AdaptiveOpponent
            from ai.behaviour_tracker import BehaviourTracker
            if self.ai_mode == "Adaptive":
                tracker = BehaviourTracker()
                self.attach_tracker(0, tracker)
                self.ai = AdaptiveOpponent(self.learner, tracker, self.difficulty)
            else:
                self.ai = LearningOpponent(self.learner, self.difficulty)
            self.active_mode = self.ai_mode

    def observation(self, index):
        a, b = self.fighters[index], self.fighters[1-index]
        combat, enemy = self.combatants[index], self.combatants[1-index]
        return Observation(abs(a.x-b.x), 1 if b.x > a.x else -1, a.health,
                           a.stamina, enemy.phase, combat.phase,
                           frozenset(action for action in Action if action != Action.NONE and combat.available(a, action)), a.x, b.health)

    def attach_tracker(self, index, tracker):
        self.trackers[index] = tracker

    def end_round(self):
        a, b = self.fighters
        self.round_winner = 0 if a.health > b.health else 1 if b.health > a.health else None
        if self.observer:
            self.observer.round_end(self)
        if self.round_winner is not None:
            self.wins[self.round_winner] += 1
        self.phase = MatchPhase.RESULT
        self.phase_left = 2.5
        if max(self.wins) >= 2:
            self.winner = self.wins.index(2)

    def step(self, dt, command):
        if self.phase == MatchPhase.FINISHED:
            return
        self.elapsed += dt
        self.event_age += dt
        if self.event_age > .45:
            self.events.clear()
        if self.phase == MatchPhase.COUNTDOWN:
            self.phase_left -= dt
            if self.phase_left <= 1e-8:
                self.phase = MatchPhase.FIGHT
            return
        if self.phase == MatchPhase.RESULT:
            self.phase_left -= dt
            if self.phase_left <= 1e-8:
                if self.winner is not None:
                    self.phase = MatchPhase.FINISHED
                else:
                    self.round_number += 1
                    self.start_round()
            return
        if not self.practice:
            self.remaining = max(0, self.remaining-dt)
        self.previous_positions = [(f.x, f.elevation) for f in self.fighters]
        decision = (self.observer and self.ai_enabled and getattr(self.ai, "until_sample", 1) <= 0
                    and getattr(self.ai, "pending", None) is None)
        other = (self.dummy.update(dt, self.observation(1)) if self.practice else
                 self.ai.update(dt, self.observation(1)) if self.ai_enabled else Command())
        stamina_before = [f.stamina for f in self.fighters] if self.observer else None
        commands = (command, other)
        activations = [None, None]
        for index, (fighter, combat, cmd) in enumerate(zip(self.fighters, self.combatants, commands)):
            combat.tick(fighter, dt, cmd.action == Action.BLOCK)
            if cmd.action != Action.NONE:
                before = combat.phase
                if combat.request(fighter, cmd.action) and before != combat.phase:
                    activations[index] = cmd.action
                    if cmd.action == Action.DODGE:
                        combat.dodge_direction = cmd.direction or -fighter.facing
                        self.stats[0 if fighter is self.player else 1].dodges += 1
            locked = combat.phase != CombatPhase.READY
            direction = 0 if locked else cmd.direction
            if locked or cmd.crouch:
                fighter.velocity_x = 0
            fighter.update(dt, direction, cmd.jump and not locked, cmd.crouch and not locked)
            if combat.phase == CombatPhase.DODGE:
                fighter.x += combat.dodge_direction * 370 * dt
            fighter.x += combat.push * dt
            combat.push *= max(0, 1-10*dt)
        dummy_x = self.opponent.x
        resolve_pair(*self.fighters, LEFT_BOUND, RIGHT_BOUND)
        if self.practice:
            self.opponent.x = dummy_x
        self.player.face(self.opponent)
        self.opponent.face(self.player)
        if self.observer:
            attack_types = [c.attack for c in self.combatants]
            from game.combat import hurtbox
            evaded = []
            for i, combat in enumerate(self.combatants):
                box = combat.hitbox(self.fighters[i])
                if (box and not combat.hit and self.combatants[1-i].invulnerable
                        and box.overlaps(hurtbox(self.fighters[1-i]))):
                    evaded.append(i)
        events = resolve_hits(self.fighters, self.combatants)
        if self.practice:
            self.combatants[1].push = 0
            self.opponent.stamina = 100
        if self.observer:
            spent = [max(0, old-f.stamina) for old, f in zip(stamina_before, self.fighters)]
            self.observer.step(self, dt, activations, events, attack_types, spent, evaded, decision)
        for index, tracker in self.trackers.items():
            fighter, enemy = self.fighters[index], self.fighters[1-index]
            movement = fighter.moving * (1 if enemy.x > fighter.x else -1)
            hits = sum(e.attacker == index and e.kind == "hit" for e in events)
            tracker.record(dt, activations[index], movement, hits)
        if events:
            self.events, self.event_age = events, 0
        for event in events:
            self.stats[event.attacker].dealt += event.damage
            self.stats[event.defender].received += event.damage
            if event.kind == "hit":
                self.stats[event.attacker].attacks += 1
            else:
                self.stats[event.defender].blocks += 1
        if self.practice:
            for i, fighter in enumerate(self.fighters):
                if fighter.health <= 0:
                    fighter.health = fighter.stamina = 100
                    self.combatants[i] = Combat()
            return
        if min(f.health for f in self.fighters) <= 0 or self.remaining <= 1e-8:
            self.remaining = max(0, self.remaining) if self.remaining > 1e-8 else 0
            self.end_round()

    def update(self, dt, direction=0, jump=False, crouch=False, action=Action.NONE, edge_actions=False,
               input_source=None):
        if dt <= 0:
            return
        self.accumulator += dt
        command = Command(direction, jump, crouch, action)
        steps = 0
        while self.accumulator + 1e-10 >= STEP:
            if input_source is not None:
                command = replace(command, action=input_source())
            self.step(STEP, command)
            steps += 1
            self.accumulator -= STEP
            command = Command(direction, False, crouch, Action.NONE if edge_actions and action != Action.BLOCK else action)
        return steps
