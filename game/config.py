"""Shared display and interface settings."""
from dataclasses import dataclass

WIDTH, HEIGHT = 1280, 720
VERSION = "0.2.0"
FPS = 60
NAVY = (8, 12, 28)
CYAN = (57, 235, 245)
PINK = (248, 55, 157)
PURPLE = (133, 77, 230)
WHITE = (233, 245, 255)
SILVER = (151, 173, 196)


@dataclass
class Settings:
    fullscreen: bool = False
    show_fps: bool = False
    scanlines: bool = True
