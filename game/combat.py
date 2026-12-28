"""Deterministic combat rules shared by every controller."""
from dataclasses import dataclass, field
from enum import Enum


class Action(str, Enum):
    NONE = "none"
    LIGHT = "light"
    HEAVY = "heavy"
    SPECIAL = "special"
    BLOCK = "block"
    DODGE = "dodge"


class CombatPhase(str, Enum):
    READY = "ready"
    STARTUP = "startup"
    ACTIVE = "active"
    RECOVERY = "recovery"
    BLOCK = "block"
    DODGE = "dodge"
    STUN = "stun"
    KO = "ko"


@dataclass(frozen=True)
class Attack:
    startup: float
    active: float
    recovery: float
    cooldown: float
    cost: float
    damage: float
    reach: float
    height: float
    knockback: float
    stun: float


ATTACKS = {
    Action.LIGHT: Attack(.09, .08, .19, .38, 9, 10, 85, 45, 85, .16),
    Action.HEAVY: Attack(.24, .11, .36, .76, 19, 17, 118, 50, 145, .25),
    Action.SPECIAL: Attack(.43, .16, .48, 3.0, 38, 25, 155, 65, 190, .32),
}
DODGE_COST = 18
DODGE_DURATION = .34
DODGE_INVULNERABLE = (.04, .22)
DODGE_COOLDOWN = 1.1
BLOCK_COST = 5.0
BLOCK_DRAIN = 8.0
REGEN_RATE = 18.0
REGEN_DELAY = .65
COMBO_WINDOW = .75
COMBO_LINKS = {(Action.LIGHT, Action.LIGHT), (Action.LIGHT, Action.HEAVY),
               (Action.HEAVY, Action.SPECIAL)}


def combo_scale(count):
    return max(.6, 1 - .1 * max(0, count-1))


@dataclass(frozen=True)
class Box:
    left: float
    bottom: float
    right: float
    top: float

    def overlaps(self, other):
        return (self.left < other.right and self.right > other.left
                and self.bottom < other.top and self.top > other.bottom)


@dataclass
class Combat:
    phase: CombatPhase = CombatPhase.READY
    attack: Action | None = None
    age: float = 0
    stun_left: float = 0
    regen_delay: float = 0
    push: float = 0
    hit: bool = False
    cooldowns: dict = field(default_factory=dict)
    dodge_direction: int = 0
    last_hit: Action | None = None
    combo_count: int = 0
    combo_left: float = 0

    @property
    def invulnerable(self):
        return self.phase == CombatPhase.DODGE and DODGE_INVULNERABLE[0] <= self.age < DODGE_INVULNERABLE[1]

    def available(self, fighter, action):
        if fighter.health <= 0 or self.phase not in (CombatPhase.READY, CombatPhase.BLOCK):
            return False
        if self.phase == CombatPhase.BLOCK and action != Action.BLOCK:
            return False
        if self.cooldowns.get(action, 0) > 1e-8:
            return False
        cost = ATTACKS[action].cost if action in ATTACKS else DODGE_COST if action == Action.DODGE else BLOCK_COST if action == Action.BLOCK else 0
        return fighter.stamina >= cost

    def request(self, fighter, action):
        if action == Action.NONE or not self.available(fighter, action):
            return False
        if action == Action.BLOCK:
            if self.phase != CombatPhase.BLOCK:
                fighter.stamina -= BLOCK_COST
            self.phase = CombatPhase.BLOCK
        elif action == Action.DODGE:
            fighter.stamina -= DODGE_COST
            self.phase, self.age = CombatPhase.DODGE, 0
            self.cooldowns[action] = DODGE_COOLDOWN
            self.regen_delay = REGEN_DELAY
        elif action in ATTACKS:
            definition = ATTACKS[action]
            fighter.stamina -= definition.cost
            self.attack, self.age, self.hit = action, 0, False
            self.phase = CombatPhase.STARTUP
            self.cooldowns[action] = definition.cooldown
            self.regen_delay = REGEN_DELAY
        return True

    def tick(self, fighter, dt, blocking=False):
        self.combo_left = max(0, self.combo_left-dt)
        if not self.combo_left:
            self.combo_count, self.last_hit = 0, None
        for action in self.cooldowns:
            self.cooldowns[action] = max(0, self.cooldowns[action] - dt)
        self.regen_delay = max(0, self.regen_delay - dt)
        if self.phase == CombatPhase.KO:
            return
        if self.phase == CombatPhase.BLOCK:
            fighter.stamina = max(0, fighter.stamina - BLOCK_DRAIN * dt)
            self.regen_delay = REGEN_DELAY
            if not blocking or fighter.stamina <= 0:
                self.phase = CombatPhase.READY
        elif self.phase in (CombatPhase.STARTUP, CombatPhase.ACTIVE, CombatPhase.RECOVERY):
            self.age += dt
            attack = ATTACKS[self.attack]
            recovery = attack.recovery * fighter.spec.recovery_scale
            startup = attack.startup * (fighter.spec.light_speed if self.attack == Action.LIGHT else 1)
            if self.age < startup:
                self.phase = CombatPhase.STARTUP
            elif self.age < startup + attack.active:
                self.phase = CombatPhase.ACTIVE
            elif self.age < startup + attack.active + recovery:
                self.phase = CombatPhase.RECOVERY
            else:
                self.phase, self.attack, self.age = CombatPhase.READY, None, 0
        elif self.phase == CombatPhase.DODGE:
            self.age += dt
            if self.age >= DODGE_DURATION:
                self.phase, self.age = CombatPhase.READY, 0
        elif self.phase == CombatPhase.STUN:
            self.stun_left = max(0, self.stun_left - dt)
            if self.stun_left <= 0:
                self.phase = CombatPhase.READY
        if self.regen_delay <= 0 and self.phase == CombatPhase.READY:
            fighter.stamina = min(100, fighter.stamina + REGEN_RATE * dt)

    def hitbox(self, fighter):
        if self.phase != CombatPhase.ACTIVE or self.attack is None:
            return None
        attack = ATTACKS[self.attack]
        start = fighter.x + fighter.facing * 20
        end = fighter.x + fighter.facing * attack.reach
        bottom = fighter.elevation + 65
        return Box(min(start, end), bottom, max(start, end), bottom + attack.height)

    def receive(self, fighter, damage, stun, push):
        fighter.health = max(0, min(100, fighter.health - damage))
        self.attack = None
        self.push = push
        self.stun_left = stun
        self.phase = CombatPhase.KO if fighter.health <= 0 else CombatPhase.STUN
        self.combo_count, self.combo_left, self.last_hit = 0, 0, None


def hurtbox(fighter):
    width = fighter.movement.half_width * .7
    return Box(fighter.x-width, fighter.elevation, fighter.x+width, fighter.elevation+fighter.height)


@dataclass(frozen=True)
class CombatEvent:
    kind: str
    attacker: int
    defender: int
    damage: float = 0
    combo: int = 0


def resolve_hits(fighters, combatants):
    """Collect both hits before applying them, allowing simultaneous knockouts."""
    hits = []
    for i, (fighter, combat) in enumerate(zip(fighters, combatants)):
        j = 1-i
        target, defense = fighters[j], combatants[j]
        box = combat.hitbox(fighter)
        if box and not combat.hit and not defense.invulnerable and box.overlaps(hurtbox(target)):
            attack = ATTACKS[combat.attack]
            damage = attack.damage
            if combat.attack == Action.HEAVY:
                damage *= fighter.spec.heavy_scale
            blocked = defense.phase == CombatPhase.BLOCK and target.stamina >= BLOCK_COST
            count = (combat.combo_count+1 if combat.combo_left > 0 and
                     (combat.last_hit, combat.attack) in COMBO_LINKS else 1)
            damage *= combo_scale(count)
            hits.append((i, j, attack, damage, blocked, fighter.facing, fighter.spec.impact_scale, count, combat.attack))
            combat.hit = True
    events = []
    for i, j, attack, damage, blocked, facing, impact, count, action in hits:
        target, defense = fighters[j], combatants[j]
        previous_health = target.health
        if blocked:
            target.stamina = max(0, target.stamina - BLOCK_COST)
            defense.regen_delay = REGEN_DELAY
            damage *= .25
            target.health = max(0, target.health-damage)
            if target.health <= 0:
                defense.receive(target, 0, 0, 0)
        else:
            defense.receive(target, damage, attack.stun, facing * attack.knockback * impact)
        if not blocked:
            combatants[i].combo_count = count
            combatants[i].combo_left = COMBO_WINDOW
            combatants[i].last_hit = action
        else:
            combatants[i].combo_count, combatants[i].combo_left, combatants[i].last_hit = 0, 0, None
        actual_damage = min(damage, previous_health)
        events.append(CombatEvent("block" if blocked else "hit", i, j, actual_damage, 0 if blocked else count))
    return events
