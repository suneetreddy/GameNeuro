# Architecture

## Simulation

`game.match.Match` advances at 120 fixed steps per second. It owns round state, combatants, statistics and AI integration. `game.combat` defines action phases, stamina, collision, hit chains and damage. `fighters.physics` handles movement, gravity and body separation. Rendering interpolates between simulation positions without changing combat outcomes.

The local player uses `game.input.InputBuffer` for short-lived action presses. Blocking and movement use held inputs. Screen changes clear pending actions. Settings are validated and saved in the user's local application data directory.

## Presentation

`fighters.rendering` caches original articulated sprites. `arenas.city` builds the skyline and rooftop. Graphics quality controls atmospheric effects and rain. `ui` contains reusable widgets, previews and the HUD. The Pygame loop scales a logical 1280 × 720 canvas to the window.

## AI and data

Controllers consume observations and return the same commands used by the player. `ai.model_store` checks simulation compatibility before loading a Q-table. `training` runs headless matches for training and evaluation.

`analytics.collector` buffers telemetry for human matches. `analytics.database` writes local SQLite records. `analytics.processor` calculates summaries, and `analytics.visualizations` produces cached charts. Reports and CSV exports use these same records. Training data remains separate from human gameplay data.
