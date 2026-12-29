# Phase 5 stabilization

## Findings and fixes

The original keyboard-to-combat tests for individual actions passed. A new regression reproduced a buffered attack disappearing across slow render frames. The buffer was consumed once per rendered frame, before the fixed simulation steps ran. It now advances on simulation steps. Jump requests survive frames without a step, short block taps receive a brief guard window, and repeated key-down events are ignored until release. Rejected inputs show stamina, cooldown or recovery feedback.

The SQLite default path depended on the process working directory. It now resolves to `data/gameplay.sqlite3` under the application directory. Report and experiment paths use the same root. Existing databases were preserved. A failed save previously disappeared after a console message. Failed snapshots can now be retried from the menu, results or analytics. Duplicate IDs remain idempotent and successful saves invalidate the dashboard cache.

Practice provides a stationary dummy with Idle, Guard and Strike settings. Practice sessions never create normal match records. Strike delivers a spaced light attack for testing defense and dodges.

Settings use `%LOCALAPPDATA%\GameNeuro\settings.json` on Windows. Rebinding checks implicit arrow-key aliases for conflicts, writes settings atomically and reports save failures. Invalid settings fall back to defaults.

## Difficulty verification

`python -m tools.verify_difficulty --output experiments/new-difficulty.json` runs three seeded matches per mode and difficulty against the same scripted player, capped at 12 simulated seconds. It records first response, decision counts, accepted attacks and defenses, movement time, stamina and damage. The [recorded results](../experiments/stabilization_difficulty.json) contain individual runs.

| Mode | Easy first response | Normal | Hard |
| --- | ---: | ---: | ---: |
| Classic | 0.383 s | 0.225 s | 0.133 s |
| Learning | 0.383 s | 0.225 s | 0.133 s |
| Adaptive | 0.383 s | 0.225 s | 0.133 s |

Classic recorded 38, 61 and 152 decisions across the three Easy, Normal and Hard runs. Its block activations were 0, 1 and 12. Learned modes also changed action and movement patterns, with higher sampling frequency at Hard. Match lengths varied, so decision totals are not normalized rates. All modes share combat costs and health rules. These short scripted runs do not establish a consistent win-rate ranking.

The input and path fixes leave the standard combat simulation and model state space unchanged. Retraining was unnecessary.

## Verification

The complete suite passed 105 tests. The isolated integration tests exercise keyboard events, hits, buffered links, short block taps, practice exclusion, settings restart and reset, completed-match history, export, report generation and save retry. They use temporary databases and settings. The Windows game window and menu launched. Computer-use input was interrupted by detected user input, so interactive combat feel remains unverified.

## Manual checks

1. Open Practice, choose each fighter and move into range. Press J, K, U and Space separately. Hold L to block. Try J, J, K with presses near the end of recovery.
2. Cycle the dummy to Guard and Strike. Test a directional dodge with A or D plus Space. Check the feedback when stamina is low.
3. Complete a normal match, open Analytics → History and Player, then export a CSV and generate a report. Restart and check the same match remains visible.
4. Rebind a key in Settings → Controls, restart, verify it works, and restore defaults. Cycle each AI mode and difficulty in Play.

If individual attacks still fail, record the fighter, bound key, whether the game was in countdown or combat, approximate frame rate, stamina and a short sequence of presses. Individual activation passed in the isolated tests, and the reported full manual failure has not been reproduced in the live window.

Final v1.0.0 publication remains pending manual approval.
