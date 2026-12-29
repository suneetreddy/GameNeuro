"""Navigation state for the Day 1 interface."""
from enum import Enum, auto


class State(Enum):
    MENU = auto()
    SELECT = auto()
    ARENA = auto()
    SETTINGS = auto()
    HELP = auto()
    PAUSE = auto()
    RESULTS = auto()
    ANALYTICS = auto()
    CONTROLS = auto()
    ABOUT = auto()


class Navigation:
    def __init__(self):
        self.state = State.MENU
        self.selected = 0
        self.settings_return = State.MENU

    def dispatch(self, action):
        if action in ("play", "practice"):
            self.state = State.SELECT
        elif action == "help":
            self.state = State.HELP
        elif action == "controls":
            self.state = State.CONTROLS
        elif action == "about":
            self.state = State.ABOUT
        elif action == "analytics":
            self.state = State.ANALYTICS
        elif action == "settings":
            self.settings_return = self.state
            self.state = State.SETTINGS
        elif action == "select0":
            self.selected = 0
        elif action == "select1":
            self.selected = 1
        elif action == "confirm":
            self.state = State.ARENA
        elif action == "pause" and self.state == State.ARENA:
            self.state = State.PAUSE
        elif action == "resume":
            self.state = State.ARENA
        elif action == "restart":
            self.state = State.ARENA
        elif action == "back":
            if self.state == State.CONTROLS:
                self.state = State.SETTINGS
            elif self.state == State.SETTINGS:
                self.state = self.settings_return
            elif self.state == State.PAUSE:
                self.state = State.ARENA
            elif self.state == State.ARENA:
                self.state = State.PAUSE
            else:
                self.state = State.MENU
        elif action == "menu":
            self.state = State.MENU
