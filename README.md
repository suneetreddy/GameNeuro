# GameNeuro — Cyberpunk Fighters

**Fight. Learn. Adapt. Evolve.**

GameNeuro is a single-player, side-view 2D cyberpunk fighting game built with Python and Pygame. Phase 1 provides the game foundation and a movement sandbox in the Neon District rooftop arena.

## Features

- Animated menus, fighter selection and original procedural character art
- NEON and VORTEX with balanced movement attributes
- Frame-independent movement, jumping, gravity, crouching and body collision
- Articulated idle, walk, jump, fall, crouch and landing animations
- Layered city scenery, animated signage, floor lighting and fighter shadows
- HUD with portraits, health, stamina, round number and a 60-second countdown
- Pause, resume, restart, main menu, fullscreen, FPS and scanline settings
- Resizable window with a 1280×720 logical canvas and a 60 FPS target

The opponent remains idle and faces the player. Health and stamina stay at 100. The timer stops at zero and no winner is declared. Combat, opponent decision-making, learning and analytics are future work. Settings apply for the current session.

## Installation

Use Python 3.12 on Windows. If the existing virtual environment works, use it without reinstalling dependencies. For a fresh environment only, run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Launch

From the project directory, run

```powershell
.\.venv\Scripts\python.exe main.py
```

## Controls

| Input | Action |
| --- | --- |
| A / Left | Move left |
| D / Right | Move right |
| W / Up | Jump |
| S / Down | Crouch while grounded |
| Esc | Pause or return |
| Enter | Start selection or confirm |
| Left / Right on selection | Change fighter |
| Mouse | Select interface buttons |

Crouching holds the fighter in place. Jumping requires a new key press while grounded.

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests use headless SDL where no display driver is specified.

## Architecture

```text
game/        Engine, configuration, navigation and match state
fighters/    Character definitions, movement and articulated rendering
arenas/      Procedural city and rooftop scenery
ui/          Interface widgets and HUD
ai/          Reserved for future opponent logic
training/    Reserved for future learning workflows
analytics/   Reserved for future player analysis
assets/      Procedural asset documentation
tests/       Automated tests
main.py      Entry point
```

## Development status

Phase 0 and Phase 1 are complete. Phase 2 will introduce combat mechanics and traditional AI. Later phases cover Q-learning, adaptation, analytics and publication. See ROADMAP.md.
