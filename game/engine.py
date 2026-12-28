"""Pygame engine, navigation and arena simulation."""
import pygame
import sqlite3
from game.config import WIDTH, HEIGHT, FPS, CYAN, PINK, WHITE, SILVER, VERSION, Settings
from game.navigation import Navigation, State
from arenas.city import City
from fighters.characters import FIGHTERS, draw_portrait
from ui.widgets import Interface
from ui.hud import Hud
from game.match import Match
from game.arena_scene import ArenaScene
from game.combat import Action
from game.match import MatchPhase
from ai.opponent import DIFFICULTIES
from game.audio import SoundEffects
from ai.model_store import load_model


class Game:
    def __init__(self):
        pygame.init()
        self.audio = SoundEffects()
        pygame.display.set_caption("GameNeuro | Cyberpunk Fighters")
        self.settings = Settings()
        self.set_display()
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.nav = Navigation()
        from analytics.dashboard import Dashboard
        self.dashboard = Dashboard()
        self.ui = Interface()
        self.city = City()
        self.arena = ArenaScene()
        self.match = Match(ai_enabled=True)
        self.collector = None
        self.analytics_message = ""
        self.difficulty = "Normal"
        self.ai_mode = "Classic"
        self.learner = None
        self.model_warning = None
        try:
            from pathlib import Path
            model = Path(__file__).resolve().parent.parent / "models" / "agent.npz"
            self.learner, _ = load_model(model)
        except ValueError as exc:
            self.model_warning = str(exc)
        self.debug = False
        self.hud = Hud(self.ui)
        self.jump_requested = False
        self.time = 0.0
        self.running = True
        self.last_audio_state = None
        self.last_event_time = None

    def set_display(self):
        flags = pygame.FULLSCREEN if self.settings.fullscreen else pygame.RESIZABLE
        self.display = pygame.display.set_mode((WIDTH, HEIGHT), flags)

    def viewport(self):
        w,h = self.display.get_size()
        scale = min(w/WIDTH, h/HEIGHT)
        size = (max(1,int(WIDTH*scale)), max(1,int(HEIGHT*scale)))
        return pygame.Rect((w-size[0])//2, (h-size[1])//2, *size)

    def logical_pos(self, pos):
        r = self.viewport()
        if not r.collidepoint(pos):
            return (-1,-1)
        return ((pos[0]-r.x)*WIDTH/r.width, (pos[1]-r.y)*HEIGHT/r.height)

    def action(self, action):
        if action:
            self.audio.play("menu")
        if action == "exit":
            self.running = False
        elif action and action.startswith("analytics_"):
            self.dashboard.action(action)
        elif action == "fullscreen":
            self.settings.fullscreen = not self.settings.fullscreen
            self.set_display()
        elif action == "fps":
            self.settings.show_fps = not self.settings.show_fps
        elif action == "scanlines":
            self.settings.scanlines = not self.settings.scanlines
        elif action == "difficulty":
            levels = list(DIFFICULTIES)
            self.difficulty = levels[(levels.index(self.difficulty)+1) % len(levels)]
        elif action == "ai_mode":
            modes = ("Classic", "Learning", "Adaptive")
            self.ai_mode = modes[(modes.index(self.ai_mode)+1) % len(modes)]
        elif action == "mute":
            self.audio.muted = not self.audio.muted
        elif action == "volume":
            levels = (0, .25, .5, .75, 1)
            self.audio.volume = next((v for v in levels if v > self.audio.volume), 0)
        elif action:
            if action in ("confirm", "restart"):
                self.finish_telemetry(False)
                self.match.difficulty = self.difficulty
                self.match.ai_mode = self.ai_mode
                self.match.learner = self.learner
                self.match.reset(self.nav.selected)
                from analytics.collector import Collector
                self.collector = Collector(self.match, model_id="agent.npz" if self.match.active_mode != "Classic" else None)
                self.match.observer = self.collector
                self.jump_requested = False
            if action in ("menu", "play") and self.collector:
                self.finish_telemetry(False)
            if action in ("pause", "back", "menu"):
                self.jump_requested = False
            self.nav.dispatch(action)

    def finish_telemetry(self, completed):
        if not self.collector:
            return
        from analytics.database import Database
        try:
            self.collector.save(Database(), self.match, completed)
            self.analytics_message = "Match analytics saved"
        except (OSError, sqlite3.Error, ValueError) as exc:
            self.analytics_message = f"Analytics unavailable: {exc}"
            print(self.analytics_message)
        finally:
            self.match.observer = None
            self.collector = None

    def events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F3:
                    self.debug = not self.debug
                elif event.key == pygame.K_ESCAPE:
                    if self.nav.state == State.MENU:
                        self.running = False
                    else:
                        self.action("back")
                elif self.nav.state == State.ARENA and event.key in (pygame.K_w, pygame.K_UP):
                    self.jump_requested = True
                elif event.key == pygame.K_RETURN:
                    if self.nav.state == State.MENU:
                        self.action("play")
                    elif self.nav.state == State.SELECT:
                        self.action("confirm")
                elif self.nav.state == State.SELECT and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    self.nav.selected = 1-self.nav.selected
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.action(self.ui.hit(self.logical_pos(event.pos)))

    def draw(self, dt):
        s, u = self.canvas, self.ui
        u.buttons = []
        state = self.nav.state
        if state == State.PAUSE or (state == State.SETTINGS and self.nav.settings_return == State.PAUSE):
            self.arena.draw(s,self.city,self.match,self.settings.scanlines,u)
            self.hud.draw(s,self.match)
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((5,9,20,115))
            s.blit(shade,(0,0))
        elif state != State.ARENA:
            self.city.draw(s, self.time, self.settings.scanlines)
        # Hover uses the same coordinates as clicks on resized displays.
        u.pointer = self.logical_pos(pygame.mouse.get_pos())
        label = lambda t,p,z=20,c=WHITE: u.label(s,t,p,z,c)
        button = lambda r,t,a,active=False: u.button(s,r,t,a,dt,active)
        if state == State.MENU:
            u.panel(s,(66,110,570,530))
            label("GN / COMBAT SYSTEMS", (95,137), 18, CYAN)
            label("GameNeuro", (91,171), 72)
            label("CYBERPUNK FIGHTERS", (96,260), 30, PINK)
            label("Fight. Learn. Adapt. Evolve.", (97,310), 20, SILVER)
            for i,(title,act) in enumerate((("Play","play"),("Analytics","analytics"),("How to Play","help"),("Settings","settings"),("Exit","exit"))):
                button((98,342+i*58,395,48),title,act)
        elif state == State.ANALYTICS:
            self.dashboard.draw(s, u, dt)
        elif state == State.SELECT:
            label("02 / FIGHTER SELECT", (65,38), 30, CYAN)
            for i,spec in enumerate(FIGHTERS):
                x = 90+i*565
                u.panel(s,(x,102,535,470),spec.accent)
                draw_portrait(s,(x+265,275),spec,1.05,self.time)
                label(spec.name,(x+24,430),38,spec.accent)
                label(f"HP 100  /  MOBILITY: {spec.mobility.upper()}",(x+24,480),18,SILVER)
                button((x+24,514,480,42),"Selected" if self.nav.selected == i else "Select",f"select{i}",self.nav.selected == i)
            label(FIGHTERS[self.nav.selected].description,(94,585),18,SILVER)
            button((490,625,300,48),f"AI / {self.difficulty}","difficulty")
            button((310,625,170,48),self.ai_mode,"ai_mode")
            if self.model_warning and self.ai_mode != "Classic":
                label("Model unavailable: Classic fallback", (490, 603), 16, PINK)
            button((90,625,210,48),"Back","back")
            button((930,625,260,48),"Confirm","confirm")
        elif state == State.ARENA:
            self.arena.draw(s,self.city,self.match,self.settings.scanlines,u)
            self.hud.draw(s,self.match)
            label(f"AI / {self.match.active_mode}", (790, 112), 16, CYAN)
            if self.match.active_mode != self.match.ai_mode:
                label("Model unavailable", (950, 112), 16, PINK)
            if self.match.phase != MatchPhase.FIGHT:
                if self.match.phase == MatchPhase.COUNTDOWN:
                    import math
                    message = str(max(1, math.ceil(self.match.phase_left)))
                elif self.match.phase == MatchPhase.RESULT:
                    winner = self.match.round_winner
                    message = "DRAW" if winner is None else f"{self.match.fighters[winner].spec.name} WINS"
                else:
                    message = "FIGHT"
                label(message,(480,180),48,CYAN)
            elif self.match.intro and self.match.remaining > 59.4:
                label("FIGHT",(550,180),48,CYAN)
            if self.debug:
                self.draw_debug(s)
            button((1055,645,170,46),"Pause","pause")
        elif state == State.RESULTS:
            u.panel(s,(285,75,710,570))
            won = self.match.winner == 0
            label("VICTORY" if won else "DEFEAT",(325,100),48,CYAN if won else PINK)
            label(f"{self.match.player.spec.name} / {self.match.opponent.spec.name}",(325,165),24,WHITE)
            stat = self.match.stats[0]
            lines = (f"Rounds  {self.match.wins[0]} - {self.match.wins[1]}",
                     f"Time  {self.match.elapsed:.1f}s",
                     f"Damage dealt / received  {stat.dealt:.0f} / {stat.received:.0f}",
                     f"Hits / blocks / dodges  {stat.attacks} / {stat.blocks} / {stat.dodges}")
            for i,line in enumerate(lines):
                label(line,(325,215+i*43),20,SILVER)
            for i,(title,act) in enumerate((("Rematch","restart"),("Change Fighter","play"),("Main Menu","menu"))):
                button((325,398+i*65,620,52),title,act)
        elif state == State.PAUSE:
            u.panel(s,(390,115,500,485))
            label("PAUSED",(435,145),38,CYAN)
            for i,(t,a) in enumerate((("Resume","resume"),("Restart","restart"),("Settings","settings"),("Main Menu","menu"))):
                button((435,225+i*75,410,55),t,a)
        elif state == State.SETTINGS:
            u.panel(s,(360,85,560,550))
            label("SETTINGS",(400,115),38,CYAN)
            for i,(name,act,on) in enumerate((("Fullscreen","fullscreen",self.settings.fullscreen),("FPS counter","fps",self.settings.show_fps),("Scanlines","scanlines",self.settings.scanlines))):
                button((400,195+i*75,480,54),f"{name}  /  {'ON' if on else 'OFF'}",act)
            button((400,420,230,54),f"Audio / {'OFF' if self.audio.muted else 'ON'}","mute")
            button((640,420,240,54),f"Vol / {self.audio.volume:.0%}","volume")
            button((400,520,240,50),"Back","back")
        elif state == State.HELP:
            u.panel(s,(250,95,780,530))
            label("HOW TO PLAY",(292,125),38,CYAN)
            for i,line in enumerate(("Choose a fighter and difficulty.","A / D or Left / Right: move.","W or Up: jump. S or Down: crouch.","J: punch   K: kick   U: special","Hold L: block   Space: dodge","F3: debug overlay. Esc: pause or return.")):
                label(line,(292,200+i*44),20,SILVER)
            button((292,535,210,48),"Back","back")
        if state != State.ARENA:
            label(f"v{VERSION}",(1160,685),16,SILVER)
        if self.settings.show_fps:
            label(f"{self.clock.get_fps():.0f} FPS",(20,685),16,CYAN)

    def update(self, dt, keys=None):
        if self.nav.state != State.ARENA:
            self.jump_requested = False
            return
        if keys is None:
            keys = pygame.key.get_pressed()
        left = keys[pygame.K_a] or keys[pygame.K_LEFT]
        right = keys[pygame.K_d] or keys[pygame.K_RIGHT]
        crouch = keys[pygame.K_s] or keys[pygame.K_DOWN]
        action = next((a for key,a in ((pygame.K_l,Action.BLOCK),(pygame.K_SPACE,Action.DODGE),
                      (pygame.K_u,Action.SPECIAL),(pygame.K_k,Action.HEAVY),(pygame.K_j,Action.LIGHT))
                      if keys[key]), Action.NONE)
        self.match.update(dt, int(bool(right))-int(bool(left)), self.jump_requested, crouch, action)
        audio_state = (self.match.phase, tuple((c.phase,c.attack) for c in self.match.combatants))
        if audio_state != self.last_audio_state:
            if self.match.phase == MatchPhase.COUNTDOWN:
                self.audio.play("round")
            elif self.match.phase == MatchPhase.RESULT:
                self.audio.play("ko" if any(f.health <= 0 for f in self.match.fighters) else "round")
            for combat in self.match.combatants:
                if combat.phase.value == "startup" and combat.attack:
                    self.audio.play(combat.attack.value)
                elif combat.phase.value == "dodge":
                    self.audio.play("dodge")
            self.last_audio_state = audio_state
        event_time = round(self.match.elapsed-self.match.event_age, 4)
        if self.match.events and event_time != self.last_event_time:
            if any(e.kind == "block" for e in self.match.events):
                self.audio.play("block")
            self.last_event_time = event_time
        if self.match.phase == MatchPhase.FINISHED:
            self.finish_telemetry(True)
            self.nav.state = State.RESULTS
        self.jump_requested = False

    def draw_debug(self, surface):
        from game.combat import ATTACKS, hurtbox
        for fighter, combat in zip(self.match.fighters, self.match.combatants):
            for box, color in ((hurtbox(fighter), CYAN),(combat.hitbox(fighter), PINK)):
                if box:
                    from game.match import FLOOR_Y
                    rect = pygame.Rect(box.left, FLOOR_Y-box.top, box.right-box.left, box.top-box.bottom)
                    pygame.draw.rect(surface, color, rect, 2)
        ai = self.match.ai
        fighter = self.match.opponent
        combat = self.match.combatants[1]
        state = ai.state.value if hasattr(ai.state, "value") else ai.state
        lines = [f"{self.match.active_mode} / {state} / {self.difficulty}",
                 f"Command {ai.command.action.value} / movement {ai.command.direction:+d}",
                 f"Distance {abs(fighter.x-self.match.player.x):.0f}  HP {fighter.health:.0f}  STA {fighter.stamina:.0f}",
                 f"Attack cooldown {max((combat.cooldowns.get(a, 0) for a in ATTACKS), default=0):.2f}s",
                 f"Model {'available' if self.learner is not None else 'unavailable'}"]
        if hasattr(ai, "encoded"):
            lines.extend((f"State {ai.encoded} / {ai.selected.name if ai.selected is not None else '-'}",
                          "Available " + ", ".join(a.name for a in ai.available),
                          "Q " + " ".join(f"{a.name}:{v:.1f}" for a, v in ai.q_values.items())))
        if hasattr(ai, "tracker"):
            lines.append(f"Player {ai.tracker.classification} / " +
                         " ".join(f"{a.name}:+{v}" for a, v in ai.adjustments.items()))
        self.ui.panel(surface,(20,120,720, 12 + 25*len(lines)))
        for i,line in enumerate(lines):
            self.ui.label(surface,line,(30,125+i*26),18,CYAN)

    def run(self):
        self.match.intro = True
        try:
            while self.running:
                dt = min(self.clock.tick(FPS)/1000, .1)
                self.time += dt
                self.events()
                self.update(dt)
                self.draw(dt)
                r = self.viewport()
                self.display.fill((0,0,0))
                self.display.blit(pygame.transform.scale(self.canvas,r.size),r)
                pygame.display.flip()
        finally:
            self.finish_telemetry(False)
            pygame.quit()
