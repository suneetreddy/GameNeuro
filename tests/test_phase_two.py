"""Combat, controller and match regression tests."""
import pytest

from ai.opponent import AIState, DIFFICULTIES, Observation, RuleOpponent
from fighters.characters import FIGHTERS
from fighters.physics import Fighter
from game.combat import (Action, ATTACKS, Combat, CombatPhase, DODGE_INVULNERABLE,
                         hurtbox, resolve_hits)
from game.match import Match, MatchPhase, STEP


def pair():
    return [Fighter(300, FIGHTERS[0]), Fighter(380, FIGHTERS[1], facing=-1)], [Combat(), Combat()]


@pytest.mark.parametrize("action", [Action.LIGHT, Action.HEAVY, Action.SPECIAL])
def test_attack_phases_and_single_hit(action):
    fighters, combat = pair()
    assert combat[0].request(fighters[0], action)
    assert fighters[0].stamina == 100-ATTACKS[action].cost
    assert combat[0].phase == CombatPhase.STARTUP
    events, phases = [], set()
    for _ in range(180):
        combat[0].tick(fighters[0], STEP)
        phases.add(combat[0].phase)
        events.extend(resolve_hits(fighters, combat))
    assert {CombatPhase.ACTIVE, CombatPhase.RECOVERY, CombatPhase.READY} <= phases
    assert len(events) == 1
    assert fighters[1].health == pytest.approx(100-events[0].damage)


def test_range_facing_and_damage_scaling():
    fighters, combat = pair()
    fighters[0].x = 100
    combat[0].phase, combat[0].attack = CombatPhase.ACTIVE, Action.HEAVY
    assert not combat[0].hitbox(fighters[0]).overlaps(hurtbox(fighters[1]))
    assert not resolve_hits(fighters, combat)
    fighters[0].x, fighters[0].facing = 300, -1
    assert not resolve_hits(fighters, combat)
    fighters[0].facing = 1
    assert resolve_hits(fighters, combat)[0].damage == pytest.approx(17*.95)
    assert combat[1].phase == CombatPhase.STUN


def test_block_and_dodge_window():
    fighters, combat = pair()
    assert combat[1].request(fighters[1], Action.BLOCK)
    assert not combat[1].request(fighters[1], Action.LIGHT)
    combat[0].phase, combat[0].attack = CombatPhase.ACTIVE, Action.LIGHT
    event = resolve_hits(fighters, combat)[0]
    assert event.kind == "block"
    assert event.damage == 2.5
    assert fighters[1].stamina == 90
    combat[1].tick(fighters[1], STEP, False)
    assert combat[1].request(fighters[1], Action.DODGE)
    assert not combat[1].invulnerable
    combat[1].age = sum(DODGE_INVULNERABLE)/2
    combat[0].hit = False
    assert not resolve_hits(fighters, combat)
    combat[1].age = DODGE_INVULNERABLE[1]
    assert resolve_hits(fighters, combat)


def test_cooldown_stamina_regeneration_and_ko():
    fighters, combat = pair()
    f, c = fighters[0], combat[0]
    assert c.request(f, Action.SPECIAL)
    for _ in range(150):
        c.tick(f, STEP)
    assert not c.request(f, Action.SPECIAL)
    for _ in range(240):
        c.tick(f, STEP)
    assert f.stamina == 100
    f.stamina = 1
    assert not c.request(f, Action.LIGHT)
    c.receive(f, 200, .2, 10)
    assert f.health == 0 and c.phase == CombatPhase.KO
    assert not c.request(f, Action.DODGE)


def test_simultaneous_hits_allow_double_ko():
    fighters, combat = pair()
    fighters[0].health = fighters[1].health = 1
    for c in combat:
        c.phase, c.attack = CombatPhase.ACTIVE, Action.LIGHT
    assert len(resolve_hits(fighters, combat)) == 2
    assert all(f.health == 0 for f in fighters)


def test_ai_delay_and_restrictions():
    assert set(DIFFICULTIES) == {"Easy", "Normal", "Hard"}
    assert DIFFICULTIES["Easy"].reaction > DIFFICULTIES["Hard"].reaction
    ai = RuleOpponent("Hard", 42)
    obs = Observation(90, 1, 100, 0, CombatPhase.READY, CombatPhase.READY, frozenset(), 500)
    assert ai.update(STEP, obs).action == Action.NONE
    for _ in range(30):
        assert ai.update(STEP, obs).action == Action.NONE
    assert ai.state == AIState.RECOVER
    busy = Observation(80, 1, 100, 100, CombatPhase.READY, CombatPhase.STUN, frozenset(), 500)
    assert ai.decide(busy)[0] == AIState.RECOVER


def test_round_draw_timeout_and_match_win():
    m = Match()
    m.remaining = STEP
    m.update(STEP)
    assert m.phase == MatchPhase.RESULT and m.round_winner is None
    assert m.wins == [0, 0]
    m.update(2.5)
    assert m.round_number == 2 and m.phase == MatchPhase.FIGHT
    for _ in range(2):
        m.opponent.health = 0
        m.update(STEP)
        m.update(2.5)
    assert m.winner == 0 and m.phase == MatchPhase.FINISHED
    m.reset(1)
    assert m.wins == [0, 0] and m.winner is None
    assert all(f.health == f.stamina == 100 for f in m.fighters)


def test_timeout_uses_health_and_countdown_freezes_simulation():
    m = Match(intro=True)
    m.update(2)
    assert m.phase == MatchPhase.COUNTDOWN and m.remaining == 60
    m.update(1)
    m.player.health = 80
    m.remaining = STEP
    m.update(STEP)
    assert m.round_winner == 1 and m.wins == [0, 1]


def test_seeded_simulation_is_independent_of_frame_partition():
    a = Match(ai_enabled=True, seed=27)
    b = Match(ai_enabled=True, seed=27)
    for _ in range(600):
        a.update(2*STEP, 1, action=Action.LIGHT)
        b.update(STEP, 1, action=Action.LIGHT)
        b.update(STEP, 1, action=Action.LIGHT)
    assert a.wins == b.wins
    assert a.stats == b.stats
    for x, y in zip(a.fighters, b.fighters):
        assert (x.x, x.health, x.stamina) == pytest.approx((y.x, y.health, y.stamina))
    assert [c.phase for c in a.combatants] == [c.phase for c in b.combatants]
