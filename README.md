# GameNeuro — Cyberpunk Fighters

**Fight. Learn. Adapt. Evolve.**

GameNeuro is a single-player 2D fighting game built with Python and Pygame. Its fixed-step combat simulation supports a rule-based opponent, a frozen Q-learning policy and a behaviour-adaptive policy. Local analytics record completed and abandoned matches.

Phase 5 is a release candidate pending manual gameplay approval. The application retains its previous version identifier until release approval.

![GameNeuro main menu](docs/screenshots/menu.png)

## Play on Windows

Install Python 3.12, then run these commands in the project directory.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\Launch_GameNeuro.bat
```

After setup, double-click `Launch_GameNeuro.bat` or run `.\.venv\Scripts\python.exe main.py` from PowerShell. The launcher checks the local environment and keeps errors visible. Audio is optional.

![Fighter selection](docs/screenshots/selection.png)

![A match in Neon District](docs/screenshots/gameplay.png)

Screenshots are actual Pygame renders captured with `python -m tools.capture` in the project environment.

## Controls

| Key | Action |
| --- | --- |
| A / D | Move |
| W / S | Jump / crouch |
| J / K | Light / heavy attack |
| L | Hold to block |
| U | Special attack |
| Space | Dodge in the held direction, or backward when neutral |
| Esc | Pause or return |
| F3 | Toggle AI and collision debugging |

Rebind keys in Settings → Controls. Attack presses can be buffered briefly during recovery. Light → light, light → heavy and heavy → special can link on successful hits within the combo window. Linked hits scale down in damage, and interruption or expiry resets the chain. The first fighter to win two rounds wins the match.

Select Practice for a stationary dummy. Cycle its Idle, Guard and Strike modes in the arena. Practice does not enter match history. See the [stabilization report](docs/stabilization.md) for verification and data paths.

## Features

- Original articulated procedural fighters, animated skyline, rooftop scenery and combat effects.
- Fixed-step movement with acceleration, braking and directional dodges.
- Low, Medium and High graphics settings, optional synthesized audio, and saved controls and volume preferences.
- NEON favours movement and quick light attacks. VORTEX trades some speed for stronger heavy attacks and impact.
- Classic, Learning and Adaptive opponents with Easy, Normal and Hard reaction settings.
- SQLite match history, pandas and NumPy analysis, Matplotlib charts, CSV exports and local HTML reports.

## Architecture

```mermaid
flowchart LR
    UI[UI and input] --> M[Fixed-step match]
    AI[AI controllers] --> M
    M --> F[Fighter physics and combat]
    M --> R[Procedural rendering]
    M --> C[Telemetry collector]
    C --> DB[(SQLite)]
    DB --> A[Analytics and reports]
    T[Headless training] --> M
    T --> Q[Versioned Q-table]
    Q --> AI
```

`game/` owns sessions and combat, `fighters/` owns movement and art, `arenas/` owns scenery, and `ui/` owns interface components. `ai/` contains controllers and model storage. `training/` runs headless experiments. See [architecture](docs/architecture.md), [learning](docs/learning.md) and [analytics](docs/analytics.md).

## AI evaluation

Three training seeds used 30 episodes each, capped at 16 simulated seconds. Evaluation used five held-out episodes per opponent, six opponents and three seeds. Each policy therefore has 90 episodes. Exploration was disabled for learned policies.

| Policy | Wins | Draws | Mean reward | Damage dealt | Damage received |
| --- | ---: | ---: | ---: | ---: | ---: |
| Random | 20.0% | 0% | -53.42 | 42.7 | 78.0 |
| Classic | 75.6% | 0% | 43.35 | 78.8 | 50.2 |
| Learning | 73.3% | 0% | 46.15 | 77.6 | 44.7 |
| Adaptive | 71.1% | 5.6% | 46.04 | 77.6 | 45.5 |

Classic led this bounded experiment. Results and coverage are in [experiments/phase5](experiments/phase5/summary.json). The bundled model uses seed 42, chosen in advance.

## Development

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m tools.profile_render
```

See [the Phase 5 report](docs/phase5.md) for measurements, limitations, manual checks and release preparation. Training commands are in [learning.md](docs/learning.md).

## Assets and license

Art, scenery and sound are generated locally from original code. See [asset notes](assets/README.md) and [LICENSE](LICENSE). Development included AI-assisted implementation and testing.
