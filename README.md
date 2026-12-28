# GameNeuro — Cyberpunk Fighters

**Fight. Learn. Adapt. Evolve.**

GameNeuro is a single-player, side-view 2D fighting game built with Python and Pygame. Version 0.4.0 adds local player analytics and an analytics dashboard.

## Installation and launch

On Windows, install Python 3.12 and run these commands from the project directory for a fresh environment.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

For an existing environment, use the final command to launch.

## Controls

| Input | Action |
| --- | --- |
| A / Left, D / Right | Move |
| W / Up | Jump |
| S / Down | Crouch |
| J | Light punch |
| K | Heavy kick |
| L (hold) | Block |
| Space | Dodge |
| U | Special attack |
| Esc | Pause or return |
| F3 | Toggle AI and collision debug overlay |
| Enter | Confirm selection |
| Mouse | Select buttons |

Choose a fighter, cycle Classic, Learning or Adaptive mode, and select a difficulty. Holding an attack repeats it when its cooldown and stamina allow. Blocking drains stamina and reduces damage. Dodging costs stamina and has a brief invulnerability window.

## Fighters and match rules

- NEON moves slightly faster and has a faster light attack and a cyan special.
- VORTEX has stronger heavy attacks, greater knockback, slightly slower movement and longer recovery. Its special uses magenta energy.
- Both begin each round with 100 health and 100 stamina. Stamina regenerates after a delay.
- The first fighter to win two rounds wins the match. Each round lasts 60 seconds. A knockout wins the round. At timeout, higher health wins. Equal health or simultaneous knockout draws the round without awarding a win.
- Results show the score, elapsed match time, damage, successful hits, blocks and dodges. Rematch, Change Fighter and Main Menu are available.

## Opponent difficulty

Easy uses slower reactions and fewer defensive and special actions. Normal balances spacing, attacks and defense. Hard reacts faster and manages distance and stamina more carefully. All levels use the same combat rules as the player. Decisions use delayed observations and a seedable random generator.

Learning and Adaptive use difficulty to set reaction delay and decision frequency. Learning uses a frozen Q-table. Adaptive adds small preferences based on recent player behaviour. A missing or incompatible model triggers a warning and Classic fallback. Press F3 for policy details.

## Architecture

```text
game/combat.py       Attack definitions, combat phases, collision and events
game/match.py        Fixed-step simulation, rounds, statistics and observations
game/engine.py       Input, navigation and Pygame loop
game/arena_scene.py  Arena presentation and combat effects
game/audio.py        Original synthesized sound effects
fighters/            Fighter attributes, movement and procedural art
ai/opponent.py       Rule-based finite-state controller and difficulty settings
arenas/              Procedural city scenery
ui/                  Widgets and live HUD
tests/               Headless simulation and interface tests
training/            Headless environment, training and evaluation commands
models/              Small versioned Q-table
experiments/         Recorded training and evaluation CSV files
analytics/           Telemetry, SQLite storage, analysis, charts and reports
```

The simulation advances at 120 fixed steps per second. Use `Match(ai_enabled=True, difficulty="Normal", seed=0)` for a headless match with the rule-based opponent. `Match.observation(index)` returns a controller observation. `Match.update` accepts movement, jump, crouch and a discrete `Action` from `game.combat`. Without `ai_enabled`, the opponent stays idle for controlled tests.

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests use SDL's dummy drivers for headless execution. For a manual check, play both fighters at each difficulty, try every combat action, watch stamina and cooldowns, pause and resume, then finish or rematch a match. Toggle F3 to inspect boxes and AI decisions.

## Known limitations

Graphics and sound are procedural. Audio is optional and the game continues if the mixer cannot initialize. Draws can extend a match beyond three rounds. The bundled model has limited state coverage. Human match analytics are stored locally.

## Training and evaluation

See [learning documentation](docs/learning.md) for commands, model details and measured results. Training overwrites the specified output files. Choose different paths to preserve the bundled experiment.

Select Analytics from the main menu for match history, performance, charts and exports. See the [analytics guide](docs/analytics.md) for metric definitions, privacy, report commands and evaluation results.

See [ROADMAP.md](ROADMAP.md) for the phase plan.
