"""Shared display and interface settings."""
from dataclasses import dataclass, field, asdict
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

WIDTH, HEIGHT = 1280, 720
VERSION = "0.4.0"
FPS = 60
NAVY = (8, 12, 28)
CYAN = (57, 235, 245)
PINK = (248, 55, 157)
PURPLE = (133, 77, 230)
WHITE = (233, 245, 255)
SILVER = (151, 173, 196)


DEFAULT_KEYS = {"left": "a", "right": "d", "jump": "w", "crouch": "s", "light": "j",
                "heavy": "k", "block": "l", "special": "u", "dodge": "space"}


def valid_keys(keys):
    import pygame
    if not isinstance(keys, dict) or set(keys) != set(DEFAULT_KEYS):
        return False
    aliases = {"left": pygame.K_LEFT, "right": pygame.K_RIGHT, "jump": pygame.K_UP, "crouch": pygame.K_DOWN}
    used = set()
    try:
        for action, name in keys.items():
            if not isinstance(name, str):
                return False
            codes = {pygame.key.key_code(name)}
            if action in aliases and name == DEFAULT_KEYS[action]:
                codes.add(aliases[action])
            if codes & (used | {pygame.K_ESCAPE, pygame.K_F3, pygame.K_RETURN, pygame.K_TAB}):
                return False
            used.update(codes)
    except (ValueError, KeyError, TypeError):
        return False
    return True


def settings_path():
    return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "GameNeuro" / "settings.json"


@dataclass
class Settings:
    fullscreen: bool = False
    show_fps: bool = False
    scanlines: bool = True
    quality: str = "Medium"
    master_volume: float = .75
    music_volume: float = .35
    effects_volume: float = .6
    muted: bool = False
    keys: dict = field(default_factory=lambda: DEFAULT_KEYS.copy())

    @classmethod
    def load(cls, path=None):
        result = cls()
        try:
            data = json.loads((path or settings_path()).read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return result
            for name in ("fullscreen", "show_fps", "scanlines", "muted"):
                if isinstance(data.get(name), bool):
                    setattr(result, name, data[name])
            if data.get("quality") in ("Low", "Medium", "High"):
                result.quality = data["quality"]
            for name in ("master_volume", "music_volume", "effects_volume"):
                value = data.get(name)
                if type(value) in (int, float) and 0 <= value <= 1:
                    setattr(result, name, value)
            keys = data.get("keys")
            if valid_keys(keys):
                result.keys = keys.copy()
        except (OSError, ValueError, TypeError):
            pass
        return result

    def save(self, path=None):
        path = path or settings_path()
        temporary = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(asdict(self), stream, indent=2)
            temporary.replace(path)
            return True
        except OSError:
            return False
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass

    def bind(self, action, key):
        import pygame
        if action not in self.keys:
            return False
        name = pygame.key.name(key)
        proposed = {**self.keys, action: name}
        if not name or not valid_keys(proposed):
            return False
        self.keys[action] = name
        return True
