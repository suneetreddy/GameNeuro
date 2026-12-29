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
from game.input import InputBuffer
from game.config import DEFAULT_KEYS
from ui.preview import preview


class Game:
    def __init__(self):
        pygame.init()
        self.audio = SoundEffects()
        pygame.display.set_caption("GameNeuro | Cyberpunk Fighters")
        self.settings = Settings.load()
        self.sync_audio()
        self.input_buffer = InputBuffer()
        self.pressed_keys = set()
        self.block_grace = 0.0
        self.combat_notice = ""
        self.notice_left = 0.0
        self.binding = None
        self.binding_message = ""
        self.settings_message = ""
        self.focus = -1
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
        self.practice = False
        self.intro_enabled = False
        self.collector = None
        self.pending_saves = {}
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

    def sync_audio(self):
        self.audio.volume = self.settings.master_volume * self.settings.effects_volume
        self.audio.muted = self.settings.muted
        self.audio.set_music_volume(self.settings.master_volume * self.settings.music_volume)

    def key_code(self, name):
        return pygame.key.key_code(self.settings.keys[name])

    def save_settings(self):
        saved = self.settings.save()
        self.settings_message = "" if saved else "Settings could not be saved"
        return saved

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
        elif action == "dummy_mode" and self.match.dummy:
            self.match.dummy.cycle()
        elif action in ("play", "practice"):
            if self.collector:
                self.finish_telemetry(False)
            self.practice = action == "practice"
            self.nav.dispatch(action)
        elif action == "retry_analytics":
            self.retry_analytics()
        elif action and action.startswith("analytics_"):
            self.dashboard.action(action)
        elif action == "fullscreen":
            self.settings.fullscreen = not self.settings.fullscreen
            self.set_display()
        elif action == "fps":
            self.settings.show_fps = not self.settings.show_fps
        elif action == "scanlines":
            self.settings.scanlines = not self.settings.scanlines
        elif action == "quality":
            levels = ("Low", "Medium", "High")
            self.settings.quality = levels[(levels.index(self.settings.quality)+1) % 3]
        elif action == "reset_keys":
            self.settings.keys = DEFAULT_KEYS.copy()
            self.binding_message = "Defaults restored"
        elif action and action.startswith("bind_"):
            self.binding = action[5:]
            self.binding_message = "Press a key, or Esc to cancel"
        elif action in ("master_volume", "music_volume", "effects_volume"):
            value = getattr(self.settings, action)
            setattr(self.settings, action, next((v for v in (0, .25, .5, .75, 1) if v > value), 0))
        elif action == "difficulty":
            levels = list(DIFFICULTIES)
            self.difficulty = levels[(levels.index(self.difficulty)+1) % len(levels)]
        elif action == "ai_mode":
            modes = ("Classic", "Learning", "Adaptive")
            self.ai_mode = modes[(modes.index(self.ai_mode)+1) % len(modes)]
        elif action == "mute":
            self.settings.muted = not self.settings.muted
        elif action == "volume":
            levels = (0, .25, .5, .75, 1)
            self.settings.effects_volume = next((v for v in levels if v > self.settings.effects_volume), 0)
        elif action:
            if action in ("confirm", "restart"):
                self.finish_telemetry(False)
                self.match.difficulty = self.difficulty
                self.match.ai_mode = self.ai_mode
                self.match.learner = self.learner
                self.match.practice = self.practice
                self.match.ai_enabled = not self.practice
                self.match.intro = self.intro_enabled and not self.practice
                self.match.reset(self.nav.selected)
                if not self.practice:
                    from analytics.collector import Collector
                    self.collector = Collector(self.match, model_id="agent.npz" if self.match.active_mode != "Classic" else None)
                    self.match.observer = self.collector
                self.jump_requested = False
            if action in ("menu", "play") and self.collector:
                self.finish_telemetry(False)
            if action in ("pause", "back", "menu"):
                self.jump_requested = False
            self.nav.dispatch(action)
        if action in ("fullscreen", "fps", "scanlines", "quality", "mute", "volume", "master_volume",
                      "music_volume", "effects_volume", "reset_keys"):
            self.sync_audio()
            self.save_settings()
        if self.nav.state != State.ARENA or action in ("confirm", "restart", "resume"):
            self.input_buffer.clear()
            self.pressed_keys.clear()
            self.block_grace = 0
            self.combat_notice, self.notice_left = "", 0
            self.jump_requested = False
        if action != "bind_" and self.nav.state != State.CONTROLS:
            self.binding = None
        self.focus = -1

    def finish_telemetry(self, completed):
        if not self.collector:
            return
        snapshot = self.collector.snapshot(self.match, completed)
        self.pending_saves[snapshot[0][0]] = snapshot
        self.match.observer = None
        self.collector = None
        self.retry_analytics()

    def retry_analytics(self):
        from analytics.database import Database
        for match_id, snapshot in list(self.pending_saves.items()):
            try:
                Database().save(*snapshot)
                del self.pending_saves[match_id]
                self.dashboard.data_key = self.dashboard.key = None
            except (OSError, sqlite3.Error, ValueError) as exc:
                print(f"Analytics save failed: {exc}")
        self.analytics_message = ("Analytics save failed. Retry available." if self.pending_saves
                                  else "Match analytics saved")

    def events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYUP:
                self.pressed_keys.discard(event.key)
            elif event.type == pygame.WINDOWFOCUSLOST:
                self.pressed_keys.clear()
                self.input_buffer.clear()
                self.block_grace = 0
            elif event.type == pygame.KEYDOWN:
                if self.binding:
                    previous_keys = self.settings.keys.copy()
                    if event.key == pygame.K_ESCAPE:
                        self.binding_message = "Binding cancelled"
                    elif self.settings.bind(self.binding, event.key):
                        if self.save_settings():
                            self.binding_message = "Binding saved"
                        else:
                            self.settings.keys = previous_keys
                            self.binding_message = "Binding could not be saved"
                    else:
                        self.binding_message = "Key already used or reserved"
                    self.binding = None
                elif event.key == pygame.K_F3:
                    self.debug = not self.debug
                elif event.key == pygame.K_ESCAPE:
                    if self.nav.state == State.MENU:
                        self.running = False
                    else:
                        self.action("back")
                elif self.nav.state == State.ARENA:
                    if event.key in self.pressed_keys:
                        continue
                    self.pressed_keys.add(event.key)
                    if self.match.phase != MatchPhase.FIGHT:
                        self.combat_notice, self.notice_left = "Wait for the next round", 1.3
                        continue
                    if event.key == self.key_code("block"):
                        self.block_grace = .12
                    if event.key == self.key_code("jump") or (event.key == pygame.K_UP and self.settings.keys["jump"] == "w"):
                        self.jump_requested = True
                    for name, action in (("light", Action.LIGHT), ("heavy", Action.HEAVY),
                                         ("special", Action.SPECIAL), ("dodge", Action.DODGE)):
                        if event.key == self.key_code(name):
                            self.input_buffer.press(action)
                elif event.key in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN) and self.ui.buttons:
                    step = -1 if event.key == pygame.K_UP else 1
                    self.focus = (self.focus + step) % len(self.ui.buttons)
                elif event.key == pygame.K_RETURN:
                    if 0 <= self.focus < len(self.ui.buttons):
                        self.action(self.ui.buttons[self.focus][1])
                    elif self.nav.state == State.MENU:
                        self.action("play")
                    elif self.nav.state == State.SELECT:
                        self.action("confirm")
                elif self.nav.state == State.SELECT and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    self.nav.selected = 1-self.nav.selected
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.action(self.ui.hit(self.logical_pos(event.pos)))

    def draw(self, dt):
        s, u = self.canvas, self.ui
        self.city.quality = self.settings.quality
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
        u.focus = self.focus
        label = lambda t,p,z=20,c=WHITE: u.label(s,t,p,z,c)
        button = lambda r,t,a,active=False: u.button(s,r,t,a,dt,active)
        if state == State.MENU:
            preview(s, (705, 92, 500, 490), FIGHTERS[0 if int(self.time/5)%2 == 0 else 1], self.time, u)
            label("NEON DISTRICT / COMBAT ARCHIVE", (720, 602), 18, SILVER)
            u.panel(s,(66,110,570,530))
            label("GN / COMBAT SYSTEMS", (95,137), 18, CYAN)
            label("GameNeuro", (91,171), 72)
            label("CYBERPUNK FIGHTERS", (96,260), 30, PINK)
            label("Fight. Learn. Adapt. Evolve.", (97,310), 20, SILVER)
            for i,(title,act) in enumerate((("Play","play"),("Practice","practice"),("Analytics","analytics"),("How to Play","help"),("Settings","settings"),("About","about"),("Exit","exit"))):
                button((98,342+i*42,395,39),title,act)
            if self.pending_saves:
                button((720, 630, 390, 42), "Retry pending analytics", "retry_analytics")
        elif state == State.ANALYTICS:
            self.dashboard.draw(s, u, dt)
            if self.pending_saves:
                button((955, 40, 265, 42), "Retry pending saves", "retry_analytics")
        elif state == State.SELECT:
            label("PRACTICE / FIGHTER SELECT" if self.practice else "02 / FIGHTER SELECT", (65,38), 30, CYAN)
            for i,spec in enumerate(FIGHTERS):
                x = 90+i*565
                u.panel(s,(x,102,535,470),spec.accent)
                preview(s, (x+16, 114, 503, 305), spec, self.time, u)
                label("CYBER STRIKER" if i == 0 else "ARMORED BRAWLER", (x+30, 124), 16, spec.accent)
                label(spec.name,(x+24,430),38,spec.accent)
                label(f"HP {spec.health} / SPEED {spec.speed_scale:.2f} / HEAVY {spec.heavy_scale:.2f}",(x+24,480),18,SILVER)
                button((x+24,514,480,42),"Selected" if self.nav.selected == i else "Select",f"select{i}",self.nav.selected == i)
            label(FIGHTERS[self.nav.selected].description,(94,585),18,SILVER)
            mode_info = {"Classic": "Rule-based spacing and reactions", "Learning": "Frozen Q-table decisions",
                         "Adaptive": "Q-table with behaviour adjustments"}
            label(mode_info[self.ai_mode], (94, 608), 14, CYAN)
            if not self.practice:
                button((490,625,300,48),f"AI / {self.difficulty}","difficulty")
                button((310,625,170,48),self.ai_mode,"ai_mode")
            else:
                label("Stationary dummy / no match history", (330, 640), 20, CYAN)
            if self.model_warning and self.ai_mode != "Classic":
                label("Model unavailable: Classic fallback", (490, 603), 16, PINK)
            button((90,625,210,48),"Back","back")
            button((930,625,260,48),"Confirm","confirm")
        elif state == State.ARENA:
            self.arena.draw(s,self.city,self.match,self.settings.scanlines,u)
            self.hud.draw(s,self.match)
            if self.notice_left > 0:
                label(self.combat_notice, (450, 610), 20, PINK)
            label("PRACTICE" if self.practice else f"AI / {self.match.active_mode} / {self.difficulty}", (790, 112), 16, CYAN)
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
            if self.practice:
                button((30, 645, 260, 46), f"Dummy / {self.match.dummy.mode}", "dummy_mode")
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
            if self.pending_saves:
                button((705, 112, 270, 42), "Retry save", "retry_analytics")
                label("Analytics save failed", (325, 374), 16, PINK)
            for i,(title,act) in enumerate((("Rematch","restart"),("Change Fighter","play"),("Main Menu","menu"))):
                button((325,398+i*65,620,52),title,act)
        elif state == State.PAUSE:
            u.panel(s,(390,115,500,485))
            label("PAUSED",(435,145),38,CYAN)
            for i,(t,a) in enumerate((("Resume","resume"),("Restart","restart"),("Settings","settings"),("Main Menu","menu"))):
                button((435,225+i*75,410,55),t,a)
        elif state == State.SETTINGS:
            u.panel(s,(310,55,660,610))
            label("SETTINGS",(350,80),38,CYAN)
            options = (("Fullscreen", "fullscreen", self.settings.fullscreen), ("FPS counter", "fps", self.settings.show_fps),
                       ("Scanlines", "scanlines", self.settings.scanlines))
            for i,(name,act,on) in enumerate(options):
                button((350,140+i*48,580,42),f"{name} / {'ON' if on else 'OFF'}",act)
            button((350,284,580,42),f"Graphics / {self.settings.quality}","quality")
            for i,(name,act) in enumerate((("Master", "master_volume"),("Music", "music_volume"),("Effects", "effects_volume"))):
                button((350,332+i*48,580,42),f"{name} / {getattr(self.settings, act):.0%}",act)
            button((350,476,280,42),f"Mute / {'ON' if self.audio.muted else 'OFF'}","mute")
            button((640,476,290,42),"Controls","controls")
            button((350,565,280,46),"Back","back")
            if self.settings_message:
                label(self.settings_message, (650, 565), 16, PINK)
        elif state == State.CONTROLS:
            u.panel(s,(310,35,660,650))
            label("CONTROLS",(350,55),38,CYAN)
            for i,(name,key) in enumerate(self.settings.keys.items()):
                button((350,105+i*48,580,42),f"{name.title()} / {key.upper()}",f"bind_{name}")
            label(self.binding_message,(350,545),18,PINK)
            button((350,580,280,44),"Reset","reset_keys")
            button((640,580,290,44),"Back","back")
        elif state == State.ABOUT:
            u.panel(s,(280,130,720,440))
            label("ABOUT / GAMENEURO",(320,160),38,CYAN)
            label("An original Python and Pygame fighting game.",(320,245),24,WHITE)
            label("Procedural art and audio • Local analytics",(320,300),20,SILVER)
            button((320,490,240,48),"Back","back")
        elif state == State.HELP:
            u.panel(s,(250,95,780,530))
            label("HOW TO PLAY",(292,125),38,CYAN)
            k = {a: key.upper() for a, key in self.settings.keys.items()}
            for i,line in enumerate(("Choose a fighter and difficulty.",f"{k['left']} / {k['right']}: move.",
                                     f"{k['jump']}: jump. {k['crouch']}: crouch.",
                                     f"{k['light']}: light   {k['heavy']}: heavy   {k['special']}: special",
                                     f"Hold {k['block']}: block   {k['dodge']}: dodge",
                                     "Chain light, light, heavy. F3: debug. Esc: pause.")):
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
        left = keys[self.key_code("left")] or (self.settings.keys["left"] == "a" and keys[pygame.K_LEFT])
        right = keys[self.key_code("right")] or (self.settings.keys["right"] == "d" and keys[pygame.K_RIGHT])
        crouch = keys[self.key_code("crouch")] or (self.settings.keys["crouch"] == "s" and keys[pygame.K_DOWN])
        blocking = bool(keys[self.key_code("block")])

        def next_action():
            if self.match.phase != MatchPhase.FIGHT:
                self.input_buffer.clear()
                self.block_grace = 0
                return Action.NONE
            guard = blocking or self.block_grace > 0
            self.block_grace = max(0, self.block_grace-1/120)
            return self.input_buffer.consume(1/120, self.match.combatants[0], self.match.player, guard)

        steps = self.match.update(dt, int(bool(right))-int(bool(left)), self.jump_requested, crouch,
                                  input_source=next_action)
        self.notice_left = max(0, self.notice_left-dt)
        notice = self.input_buffer.pop_notice()
        if notice:
            self.combat_notice, self.notice_left = notice, 1.3
        audio_state = (self.match.phase, tuple((c.phase,c.attack) for c in self.match.combatants))
        if audio_state != self.last_audio_state:
            if self.match.phase == MatchPhase.COUNTDOWN:
                self.audio.play("round")
            elif self.match.phase == MatchPhase.FINISHED:
                self.audio.play("victory")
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
        if steps:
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
        self.intro_enabled = True
        self.audio.start_music(self.settings.master_volume * self.settings.music_volume)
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
