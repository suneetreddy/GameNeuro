# Analytics guide

The dashboard, exports and reports use the Phase 5 seed-42 experiment in `experiments/phase5/`. The other seeds and aggregate results are available in that directory. See [learning.md](learning.md) for the current evaluation. The Phase 4 measurements below are historical.

## Architecture and privacy

The game attaches a bounded `analytics.collector.Collector` only to human matches. The fixed-step simulation reports accepted action activations, hits, blocks and measurable dodge evasions. Positions are sampled every 0.25 simulated seconds, up to 4,096 samples per match. Event counts and round results are buffered in memory. A single SQLite transaction saves the snapshot on completion or abandonment. Failed storage is reported in the console and play continues. A crash can lose the current unsaved match.

`analytics.database` initializes the versioned local schema in `data/gameplay.sqlite3`. Match IDs are random UUIDs. No account names or personal identifiers are collected. The data and reports directories ignore generated files. Completed matches feed performance summaries. Abandoned matches remain available for export and are excluded from win rates.

The tables are `matches` for metadata and status, `combat` for per-fighter counts and damage, `rounds` for results, `behaviour` for style and movement summaries, `movement` for sampled horizontal positions, and `event_counts` for aggregated events. `schema_version` records the schema version. Writes use parameterized SQL and foreign keys.

Pandas loads, filters and groups tables. NumPy calculates numerical movement statistics. SQLite provides local transactional storage. Matplotlib renders charts to PNG without opening windows. The dashboard caches data and charts until the database, experiment files or selection changes.

## Metrics and limitations

Win rate is player wins divided by completed matches, including draws in the denominator. Attack accuracy is unblocked damaging hits divided by accepted attack activations. Punch, kick and special effectiveness use the same ratio per attack type. Blocked attacks are counted separately. Defensive effectiveness is successful blocks plus measured evasions divided by successful blocks plus dodge activations. This measures observed outcomes and may exceed 100% if a dodge evades multiple attacks. Stamina is the sum of positive per-step stamina decreases. Damage includes chip damage. Empty denominators return zero.

Style is a heuristic requiring eight actions. Evasive play requires at least three dodges and frequent retreat or dodging. Repetitive play requires five attacks with at least 75% of attacks of one type. Defensive and aggressive styles compare blocks with attacks. Other sufficiently sampled play is balanced. Consecutive identical attacks are counted separately. Movement direction is relative to the opponent and sampled time is approximate. Position charts show horizontal occupancy. Edge and centre fractions use 110-unit bands. Observations require five attempts of each compared attack type.

## Use

Launch from the repository root.

    .\.venv\Scripts\python.exe main.py

Select Analytics from the main menu. Overview shows completed-match metrics. History supports paging. Player shows fighter comparisons and switches between attack and movement charts. AI switches between evaluation and training charts. Cycle the fighter, mode and difficulty filters on the human tabs. Export offers CSV files and an HTML report. Back returns to the menu.

Generate a local report and export CSV files from PowerShell.

    .\.venv\Scripts\python.exe -m analytics.reports
    .\.venv\Scripts\python.exe -m analytics.export matches
    .\.venv\Scripts\python.exe -m analytics.export combat
    .\.venv\Scripts\python.exe -m analytics.export rounds
    .\.venv\Scripts\python.exe -m analytics.export behaviour
    .\.venv\Scripts\python.exe -m analytics.export training
    .\.venv\Scripts\python.exe -m analytics.export evaluation

Outputs go to unique names under `reports/`. Open the generated report's `index.html` locally. Empty exports fail with a message. The report includes recorded human statistics and separate experiment summaries.

## Phase 4 AI evaluation history

The existing `training.evaluate` compares random valid actions, Classic, Learning and Adaptive under the same combat rules and opponent configurations. It uses frozen policies and matched held-out seeds. Each row represents one episode. Decision latency depends on the machine. The bundled evaluation uses two episodes per opponent, six opponents and a 20-second limit. The trained model uses 20 episodes, seed 42, and 200 of 4,374 possible states. Training won 5 of 20 episodes and averaged -48.08 reward.

| Policy | Episodes | Win rate | Draw rate | Mean reward | Damage dealt | Damage received |
| --- | --- | --- | --- | --- | --- | --- |
| Random | 12 | 16.7% | 0% | -62.69 | 40.8 | 83.3 |
| Classic | 12 | 83.3% | 0% | 60.58 | 91.6 | 50.7 |
| Learning | 12 | 83.3% | 0% | 63.50 | 92.5 | 48.6 |
| Adaptive | 12 | 83.3% | 0% | 61.80 | 92.4 | 50.2 |

These small samples do not establish a reliable advantage. Training CSV duration is simulated episode time, and wall-clock training duration was not recorded. Model coverage is visited states divided by the state space. See [learning.md](learning.md) for training and evaluation commands. Choose fresh output paths when running experiments to preserve existing results.

## Local overhead measurement

Three runs of 3,000 headless fixed steps took 0.097, 0.083 and 0.086 seconds without collection, and 0.100, 0.116 and 0.119 seconds with collection on the development machine. The median increased by about 35%, or roughly 10 microseconds per step. This short microbenchmark excludes rendering and the final database write. Results will vary by machine.

## Manual verification

Play a match to completion, open Analytics and inspect Overview, History and Player. Start another match and return to the menu from Pause to verify it is stored as abandoned. Cycle filters, switch charts, export each available dataset and open the report. Verify AI charts against the bundled CSV files. Run the headless test suite with `.\.venv\Scripts\python.exe -m pytest -q`.
