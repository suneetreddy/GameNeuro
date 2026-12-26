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
        bends, knees = (55, 48), (-63, -60)
    elif motion == Motion.LAND:
        bend = 35 - frame*1.6
        bends, knees = (bend+8,bend), (-bend-12,-bend-9)
    elif motion == Motion.KICK or (motion == Motion.SPECIAL and heavy):
        bends, knees = (18, 35 + wave*55), (-20, -15 + wave*10)
    elif motion in (Motion.DODGE, Motion.HURT, Motion.KNOCKOUT):
        bends, knees = (42, 32), (-48, -42)
    elif motion == Motion.JUMP:
        bends, knees = (28,-12), (-45,-48)
    elif motion == Motion.FALL:
        bends, knees = (18,-5), (-16,-25)
    else:
        bends, knees = (12+wave*2, -13+wave*2), (-14, 15)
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

    arm((shoulder[0]-12,shoulder[1]+2), 20-arm_swing, 55-arm_swing, True)
    polygon([(68,y-3),(65+lean,y-29),(shoulder[0]-8,y-38),
             (shoulder[0]+12,y-35),(91,y-13),(88,y+4)],armor,edge)
    polygon([(68,y-28),(shoulder[0]+8,y-34),(87,y-22),(73,y-18)],dark,edge)
    polygon([(72,y-27),(81,y-25),(87,y-31),(85,y-23),(75,y-21)],accent)
    polygon([(68,y-5),(89,y-7),(89,y),(68,y+2)],dark,accent)
    if motion in (Motion.PUNCH, Motion.SPECIAL) and not (motion == Motion.SPECIAL and heavy):
        extension = max(0, wave) if motion == Motion.PUNCH else .8
        upper, fore = -20 + 100*extension, 35 + 85*extension
    elif motion == Motion.BLOCK:
        upper, fore = 45, 135
    elif motion == Motion.VICTORY:
        upper, fore = 135, 155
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
    return pygame.transform.scale(surface, (232, 276))


def draw_fighter(surface, fighter, floor_y, combat=None, victory=False, offset=0, opacity=255):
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
        frame = min(6, int(6 * combat.age / (attack.startup + attack.active)))
    elif motion in (Motion.WALK_FORWARD, Motion.WALK_BACKWARD, Motion.IDLE):
        frame = int(fighter.animation_time * (10 if fighter.motion != Motion.IDLE else 5)) % 12
    elif motion == Motion.LAND:
        frame = min(11, int((1-fighter.landing_left/fighter.movement.landing_duration)*12))
    else:
        frame = 0
    art = sprite(fighter.spec, motion, frame)
    if fighter.facing < 0:
        art = pygame.transform.flip(art, True, False)
    if motion == Motion.KNOCKOUT:
        art = pygame.transform.rotate(art, -75 * fighter.facing)
    elif motion == Motion.HURT:
        art = art.copy()
        art.fill((255, 135, 135, 85), special_flags=pygame.BLEND_RGBA_ADD)
    if opacity < 255:
        art = art.copy()
        art.set_alpha(opacity)
    x = round(fighter.x + offset)
    shadow_width = max(25, 94-int(fighter.elevation*.18))
    pygame.draw.ellipse(surface, (8,12,23), (x-shadow_width//2,floor_y-5,shadow_width,9))
    if motion == Motion.KNOCKOUT:
        surface.blit(art, (x-art.get_width()//2, round(floor_y-art.get_height()-fighter.elevation)))
    else:
        surface.blit(art, (x-116, round(floor_y-258-fighter.elevation)))
