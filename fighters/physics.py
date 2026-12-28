"""Frame-independent movement for the Phase 1 arena."""
from dataclasses import dataclass
from enum import Enum, auto


class Motion(Enum):
    IDLE = auto()
    WALK_FORWARD = auto()
    WALK_BACKWARD = auto()
    JUMP = auto()
    FALL = auto()
    CROUCH = auto()
    LAND = auto()
    PUNCH = auto()
    KICK = auto()
    BLOCK = auto()
    DODGE = auto()
    SPECIAL = auto()
    HURT = auto()
    KNOCKOUT = auto()
    VICTORY = auto()


@dataclass(frozen=True)
class Movement:
    speed: float = 310.0
    gravity: float = 1700.0
    jump_velocity: float = 650.0
    half_width: float = 35.0
    standing_height: float = 175.0
    crouching_height: float = 115.0
    landing_duration: float = 0.16
    acceleration: float = 0.0
    braking: float = 0.0


@dataclass
class Fighter:
    x: float
    spec: object
    movement: Movement = Movement()
    elevation: float = 0.0
    velocity_y: float = 0.0
    facing: int = 1
    crouching: bool = False
    motion: Motion = Motion.IDLE
    animation_time: float = 0.0
    landing_left: float = 0.0
    moving: int = 0
    health: int = 100
    stamina: int = 100
    velocity_x: float = 0.0

    @property
    def grounded(self):
        return self.elevation <= 0 and self.velocity_y <= 0

    @property
    def height(self):
        return self.movement.crouching_height if self.crouching else self.movement.standing_height

    def face(self, other):
        if other.x != self.x:
            self.facing = 1 if other.x > self.x else -1

    def update(self, dt, direction=0, jump=False, crouch=False):
        direction = max(-1, min(1, direction))
        was_grounded = self.grounded
        self.crouching = bool(crouch and was_grounded)
        self.moving = 0 if self.crouching else direction
        target = self.moving * self.movement.speed
        rate = self.movement.acceleration if direction and not self.crouching else self.movement.braking
        if rate > 0:
            old = self.velocity_x
            change = max(-rate*dt, min(rate*dt, target-old))
            self.velocity_x += change
            # Integrate the ramp and any remaining time at the target speed.
            ramp = min(dt, abs(target-old)/rate)
            self.x += (old+self.velocity_x)*.5*ramp + target*(dt-ramp)
        else:
            self.velocity_x = target
            self.x += target * dt
        if jump and was_grounded and not self.crouching:
            self.velocity_y = self.movement.jump_velocity
        if self.velocity_y or self.elevation > 0:
            self.elevation += self.velocity_y * dt
            self.velocity_y -= self.movement.gravity * dt
            if self.elevation <= 0 and self.velocity_y <= 0:
                self.elevation = self.velocity_y = 0
                self.landing_left = self.movement.landing_duration
        self.landing_left = max(0, self.landing_left - dt)
        if not self.grounded:
            motion = Motion.JUMP if self.velocity_y > 0 else Motion.FALL
        elif self.crouching:
            motion = Motion.CROUCH
        elif self.landing_left > 0:
            motion = Motion.LAND
        elif self.moving:
            motion = Motion.WALK_FORWARD if self.moving == self.facing else Motion.WALK_BACKWARD
        else:
            motion = Motion.IDLE
        if motion != self.motion:
            self.motion = motion
            self.animation_time = 0
        else:
            self.animation_time += dt

    def clamp(self, left, right):
        bounded = max(left + self.movement.half_width, min(right - self.movement.half_width, self.x))
        if bounded != self.x:
            self.velocity_x = 0
        self.x = bounded


def resolve_pair(left_fighter, right_fighter, left_bound, right_bound):
    """Keep horizontal ordering while their vertical bodies overlap."""
    a, b = left_fighter, right_fighter
    a.clamp(left_bound, right_bound)
    b.clamp(left_bound, right_bound)
    if a.x > b.x:
        a, b = b, a
    if a.elevation >= b.elevation + b.height or b.elevation >= a.elevation + a.height:
        return
    distance = a.movement.half_width + b.movement.half_width
    overlap = distance - (b.x - a.x)
    if overlap <= 0:
        return
    # Resolve overlap without allowing either body outside the arena.
    a.x = b.x - distance
    if a.x < left_bound + a.movement.half_width:
        a.x = left_bound + a.movement.half_width
        b.x = min(right_bound - b.movement.half_width, a.x + distance)
