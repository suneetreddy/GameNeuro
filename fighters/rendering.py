"""Cached articulated sprites drawn from original polygons."""
from functools import lru_cache
import math
import pygame
from fighters.physics import Motion
from game.combat import Action, CombatPhase


def endpoint(point, length, angle):
    angle = math.radians(angle)
    return (point[0] + math.sin(angle)*length, point[1] + math.cos(angle)*length)


@lru_cache(maxsize=512)
def sprite(spec, motion, frame):
    phase = frame * math.tau / 12
    wave = math.sin(phase)
    heavy = spec.name == "VORTEX"
    accent = spec.accent
    dark = (16, 23, 39)
    armor = (43, 56, 78)
    edge = (91, 112, 139)
    shadow = (26, 35, 55)
    surface = pygame.Surface((160, 190), pygame.SRCALPHA)

    def polygon(points, color, border=None):
        pts = [(round(x), round(y)) for x,y in points]
        pygame.draw.polygon(surface, color, pts)
        if border:
            pygame.draw.lines(surface, border, True, pts, 1)
            if color in (armor, shadow):
                # A short upper rim gives each plate a consistent light source.
                top = sorted(pts, key=lambda p: p[1])[:2]
                pygame.draw.line(surface, (113, 132, 155), top[0], top[1], 1)

    def segment(a, b, width, color, border):
        dx,dy = b[0]-a[0], b[1]-a[1]
        length = max(1, math.hypot(dx,dy))
        nx,ny = -dy/length*width/2, dx/length*width/2
        polygon([(a[0]+nx,a[1]+ny),(b[0]+nx*.75,b[1]+ny*.75),
                 (b[0]-nx*.75,b[1]-ny*.75),(a[0]-nx,a[1]-ny)], color, border)

    if motion in (Motion.WALK_FORWARD, Motion.WALK_BACKWARD):
        sign = 1 if motion == Motion.WALK_FORWARD else -1
        stride = wave*35*sign
        bends = (12+stride, 12-stride)
        knees = (-18+stride*.5, -18-stride*.5)
    elif motion == Motion.CROUCH:
        blend = min(1, frame/5)
        bends = (-24+79*blend, 24+24*blend)
        knees = (-28-35*blend, 32-92*blend)
    elif motion == Motion.LAND:
        bend = 35 - frame*1.6
        bends, knees = (bend+8,bend), (-bend-12,-bend-9)
    elif motion == Motion.KICK or (motion == Motion.SPECIAL and heavy):
        extension = math.sin(math.pi * frame/11)
        bends, knees = (18, 12+extension*72), (-20, -14+extension*98)
    elif motion in (Motion.DODGE, Motion.HURT, Motion.KNOCKOUT):
        bend = math.sin(math.pi*frame/11) if motion != Motion.KNOCKOUT else 1
        bends, knees = (-24+66*bend, 24+8*bend), (-28-20*bend, 32-74*bend)
    elif motion == Motion.JUMP:
        tuck = min(1, frame/5)
        bends, knees = (-24+52*tuck, 24-36*tuck), (-28-17*tuck, 32-80*tuck)
    elif motion == Motion.FALL:
        bends, knees = (18,-5), (-16,-25)
    else:
        bends, knees = (-24+wave*2, 24+wave*2), (-28, 32)
    # Negative angles lean toward the back. Calculate feet first to anchor the floor.
    hip = (78, 0)
    chains = []
    for i in range(2):
        h = (hip[0]+(-5 if i == 0 else 5), 0)
        knee = endpoint(h, 28, bends[i])
        ankle = endpoint(knee, 28, knees[i])
        chains.append((h,knee,ankle))
    hip_y = 173 - max(c[2][1] for c in chains)
    if motion == Motion.IDLE:
        hip_y += wave*1.2
    chains = [[(x,y+hip_y) for x,y in chain] for chain in chains]
    for i,(h,k,a) in enumerate(chains):
        segment(h,k,15 if heavy else 13, shadow if i == 0 else armor, edge)
        segment(k,a,13 if heavy else 11, dark if i == 0 else armor, edge)
        segment((k[0],k[1]+3),(a[0],a[1]-5),4,accent, None)
        polygon([(k[0]-6,k[1]-5),(k[0]+4,k[1]-6),(k[0]+7,k[1]),
                 (k[0]+2,k[1]+5),(k[0]-6,k[1]+3)], shadow, edge)
        pygame.draw.line(surface, edge, (h[0]-3,h[1]+5), (k[0]-3,k[1]-5), 1)
        polygon([(a[0]-6,a[1]-5),(a[0]+4,a[1]-5),(a[0]+13,a[1]+1),
                 (a[0]+12,a[1]+5),(a[0]-7,a[1]+5)], dark, edge)
    y = hip_y
    lean = 6 if motion in (Motion.WALK_FORWARD, Motion.CROUCH, Motion.PUNCH, Motion.KICK) else 2
    shoulder = (78+lean,y-34)
    arm_swing = wave*20 if motion in (Motion.WALK_FORWARD,Motion.WALK_BACKWARD) else 0

    def arm(start, upper, fore, back):
        elbow = endpoint(start, 21, upper)
        hand = endpoint(elbow, 19, fore)
        segment(start,elbow,13 if heavy else 10,shadow if back else armor,edge)
        segment(elbow,hand,13 if heavy else 10,dark,edge)
        segment((elbow[0]*.7+hand[0]*.3,elbow[1]*.7+hand[1]*.3),
                (elbow[0]*.3+hand[0]*.7,elbow[1]*.3+hand[1]*.7),4,accent,None)
        polygon([(hand[0]-5,hand[1]-5),(hand[0]+4,hand[1]-5),
                 (hand[0]+6,hand[1]+3),(hand[0]-3,hand[1]+5)],armor,edge)

    arm((shoulder[0]-12,shoulder[1]+2), -25-arm_swing, 120-arm_swing, True)
    polygon([(68,y-3),(65+lean,y-29),(shoulder[0]-8,y-38),
             (shoulder[0]+12,y-35),(91,y-13),(88,y+4)],armor,edge)
    polygon([(68,y-28),(shoulder[0]+8,y-34),(87,y-22),(73,y-18)],dark,edge)
    polygon([(72,y-27),(81,y-25),(87,y-31),(85,y-23),(75,y-21)],accent)
    polygon([(68,y-5),(89,y-7),(89,y),(68,y+2)],dark,accent)
    for rib in range(3):
        yy = y-16+rib*4
        pygame.draw.line(surface, edge, (72, yy), (85, yy-2), 1)
    if motion in (Motion.PUNCH, Motion.SPECIAL) and not (motion == Motion.SPECIAL and heavy):
        extension = math.sin(math.pi * frame/11)
        upper, fore = -20 + 100*extension, 35 + 85*extension
    elif motion == Motion.BLOCK:
        upper, fore = 45, 135
    elif motion == Motion.VICTORY:
        upper, fore = 135, 155
    elif motion == Motion.IDLE:
        upper, fore = -15+wave*2, 125+wave*2
    else:
        upper, fore = -20+arm_swing, 35+arm_swing
    arm((shoulder[0]+10,shoulder[1]+2), upper, fore, False)
    if heavy:
        polygon([(shoulder[0]+3,y-37),(shoulder[0]+15,y-38),
                 (shoulder[0]+20,y-28),(shoulder[0]+6,y-25)],edge,dark)
    hx,hy = shoulder[0]+1,y-39
    polygon([(hx-10,hy+3),(hx-12,hy-9),(hx-5,hy-18),
             (hx+6,hy-19),(hx+12,hy-10),(hx+10,hy+1),(hx+2,hy+6)],armor,edge)
    polygon([(hx-9,hy-9),(hx+10,hy-12),(hx+9,hy-5),(hx-6,hy-3)],dark)
    polygon([(hx-7,hy-8),(hx+9,hy-10),(hx+8,hy-6),(hx-5,hy-5)],accent)
    pygame.draw.line(surface, (195, 249, 255) if not heavy else (255, 170, 219),
                     (hx-3,hy-8),(hx+6,hy-9), 1)
    pygame.draw.line(surface, edge, (hx-8,hy-14),(hx-2,hy-17), 1)
    if heavy:
        polygon([(hx-10,hy-1),(hx-5,hy+4),(hx+2,hy+6),(hx+7,hy+1),
                 (hx+3,hy+9),(hx-6,hy+7)], dark, edge)
    return pygame.transform.scale(surface, (232, 276))


@lru_cache(maxsize=512)
def oriented_sprite(spec, motion, frame, facing):
    art = sprite(spec, motion, frame)
    return pygame.transform.flip(art, True, False) if facing < 0 else art


def draw_fighter(surface, fighter, floor_y, combat=None, victory=False, offset=0, opacity=255,
                 position=None):
    motion = fighter.motion
    if victory:
        motion = Motion.VICTORY
    elif combat:
        if combat.phase in (CombatPhase.STARTUP, CombatPhase.ACTIVE, CombatPhase.RECOVERY):
            motion = {Action.LIGHT: Motion.PUNCH, Action.HEAVY: Motion.KICK,
                      Action.SPECIAL: Motion.SPECIAL}[combat.attack]
        else:
            motion = {CombatPhase.BLOCK: Motion.BLOCK, CombatPhase.DODGE: Motion.DODGE,
                      CombatPhase.STUN: Motion.HURT, CombatPhase.KO: Motion.KNOCKOUT}.get(combat.phase, motion)
    if motion in (Motion.PUNCH, Motion.KICK, Motion.SPECIAL) and combat:
        from game.combat import ATTACKS
        attack = ATTACKS[combat.attack]
        startup = attack.startup * (fighter.spec.light_speed if combat.attack == Action.LIGHT else 1)
        total = startup + attack.active + attack.recovery * fighter.spec.recovery_scale
        peak = startup + attack.active / 2
        progress = (combat.age / peak * .5 if combat.age < peak else
                    .5 + .5*(combat.age-peak)/(total-peak))
        frame = min(11, max(0, round(progress*11)))
    elif motion in (Motion.WALK_FORWARD, Motion.WALK_BACKWARD, Motion.IDLE):
        frame = int(fighter.animation_time * (20 if fighter.motion != Motion.IDLE else 5)) % 12
    elif motion == Motion.LAND:
        frame = min(11, int((1-fighter.landing_left/fighter.movement.landing_duration)*12))
    elif motion in (Motion.CROUCH, Motion.JUMP):
        frame = min(11, int(fighter.animation_time*70))
    elif motion == Motion.DODGE and combat:
        from game.combat import DODGE_DURATION
        frame = min(11, int(combat.age/DODGE_DURATION*11))
    elif motion == Motion.HURT and combat:
        frame = max(0, min(11, int((1-combat.stun_left/.32)*11)))
    else:
        frame = 0
    art = oriented_sprite(fighter.spec, motion, frame, fighter.facing)
    if motion == Motion.KNOCKOUT:
        art = pygame.transform.rotate(art, -75 * fighter.facing)
    elif motion == Motion.HURT:
        art = art.copy()
        art.fill((55, 20, 20), special_flags=pygame.BLEND_RGB_ADD)
    if opacity < 255:
        art = art.copy()
        art.set_alpha(opacity)
    px, elevation = position or (fighter.x, fighter.elevation)
    x = round(px + offset)
    shadow_width = max(25, 94-int(elevation*.18))
    pygame.draw.ellipse(surface, (8,12,23), (x-shadow_width//2,floor_y-5,shadow_width,9))
    if motion == Motion.KNOCKOUT:
        surface.blit(art, (x-art.get_width()//2, round(floor_y-art.get_height()-elevation)))
    else:
        surface.blit(art, (x-116, round(floor_y-258-elevation)))
