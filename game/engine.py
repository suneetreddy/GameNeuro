"""Pygame engine, navigation and arena simulation."""
import pygame
from game.config import WIDTH, HEIGHT, FPS, CYAN, PINK, WHITE, SILVER, Settings
from game.navigation import Navigation, State
from arenas.city import City
from fighters.characters import FIGHTERS, draw_portrait
from ui.widgets import Interface
from ui.hud import Hud
from game.match import Match
from game.arena_scene import ArenaScene


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("GameNeuro | Cyberpunk Fighters")
        self.settings = Settings()
        self.set_display()
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.nav = Navigation()
        self.ui = Interface()
        self.city = City()
        self.arena = ArenaScene()
        self.match = Match()
        self.hud = Hud(self.ui)
        self.jump_requested = False
        self.time = 0.0
        self.running = True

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
        if action == "exit":
            self.running = False
        elif action == "fullscreen":
            self.settings.fullscreen = not self.settings.fullscreen
            self.set_display()
        elif action == "fps":
            self.settings.show_fps = not self.settings.show_fps
        elif action == "scanlines":
            self.settings.scanlines = not self.settings.scanlines
        elif action:
            if action in ("confirm", "restart"):
                self.match.reset(self.nav.selected)
                self.jump_requested = False
            if action in ("pause", "back", "menu"):
                self.jump_requested = False
            self.nav.dispatch(action)

    def events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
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
            for i,(title,act) in enumerate((("Play","play"),("How to Play","help"),("Settings","settings"),("Exit","exit"))):
                button((98,360+i*60,395,48),title,act)
        elif state == State.SELECT:
            label("02 / FIGHTER SELECT", (65,38), 30, CYAN)
            for i,spec in enumerate(FIGHTERS):
                x = 90+i*565
                u.panel(s,(x,102,535,470),spec.accent)
                draw_portrait(s,(x+265,275),spec,1.05,self.time)
                label(spec.name,(x+24,430),38,spec.accent)
                label("HP 100  /  MOBILITY: BALANCED",(x+24,480),18,SILVER)
                button((x+24,514,480,42),"Selected" if self.nav.selected == i else "Select",f"select{i}",self.nav.selected == i)
            label(FIGHTERS[self.nav.selected].description,(94,585),18,SILVER)
            button((90,625,210,48),"Back","back")
            button((930,625,260,48),"Confirm","confirm")
        elif state == State.ARENA:
            self.arena.draw(s,self.city,self.match,self.settings.scanlines,u)
            self.hud.draw(s,self.match)
            button((1055,645,170,46),"Pause","pause")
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
            button((400,520,240,50),"Back","back")
        elif state == State.HELP:
            u.panel(s,(250,95,780,530))
            label("HOW TO PLAY",(292,125),38,CYAN)
            for i,line in enumerate(("Choose a fighter and enter Neon District.","A / D or Left / Right: move.","W or Up: jump. S or Down: crouch.","Enter confirms selection. Left / Right changes fighter.","Esc opens pause or returns to the previous screen.","The opponent stays idle in Phase 1.")):
                label(line,(292,200+i*44),20,SILVER)
            button((292,535,210,48),"Back","back")
        if state != State.ARENA:
            label("v0.1.0",(1160,685),16,SILVER)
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
        self.match.update(dt, int(bool(right))-int(bool(left)), self.jump_requested, crouch)
        self.jump_requested = False

    def run(self):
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
            pygame.quit()
