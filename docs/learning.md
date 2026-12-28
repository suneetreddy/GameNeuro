# Phase 3 learning guide

## Architecture

The headless environment in `training/environment.py` runs `game.match.Match` at the same 120 Hz as play. Each episode ends at the end of one round or at a configurable time limit. The trainer chooses an action every 0.25 seconds, applies it through the normal command interface and receives the change in combat statistics. A time-limited episode is scored by current health.

`ai/state_encoder.py` encodes observations, `ai/actions.py` maps decisions to commands, `ai/q_learning.py` learns values, and `ai/rewards.py` scores outcomes. `ai/model_store.py` stores numeric arrays and JSON metadata in a compressed NPZ archive with pickle disabled. The game loads `models/agent.npz` and falls back to Classic when loading fails. The policy controllers are read-only during play.

## States and actions

A state is a combination of the following features, encoded as one integer. The product of the category counts is 4,374 possible states.

| Feature | Categories | Purpose |
| --- | --- | --- |
| Distance | below 100, 100 to below 240, 240 and above | Choose range and movement |
| Direction | opponent left or right | Move relative to the opponent |
| Agent health | below 30, 30 to below 70, 70 and above | Represent survival pressure |
| Opponent health | same bands | Represent remaining pressure |
| Agent stamina | same bands | Represent resource availability |
| Opponent phase | ready/block, startup/active, other | Represent immediate threats |
| Agent phase | ready/block, startup/active, other | Represent recovery and restrictions |
| Arena position | x below 210, 210 through 1070, above 1070 | Avoid moving beyond the edges |

Decisions are wait, approach, retreat, light punch, heavy kick, block, dodge and special. Movement is relative to the observed opponent. The available-action mask uses combat availability, including stamina and cooldowns. The combat engine checks requests again when delayed commands arrive.

## Learning and rewards

Q-learning estimates the future value of an action in a state. After a transition, the update is

    Q(s,a) += alpha * (reward + gamma * max_valid Q(next_state,a) - Q(s,a))

The future term is zero at the end of an episode. Epsilon-greedy selection explores a random valid action with probability epsilon and otherwise chooses the highest-valued valid action. Epsilon decays once per episode to a configured floor. Defaults are alpha 0.1, gamma 0.95, epsilon 1, minimum 0.05 and decay 0.995. The CLI exposes all five values.

The default reward is damage dealt minus damage received, plus 30 for a win or minus 30 for a loss. It subtracts 0.05 per simulated second and 1 for an invalid decision. Successful blocks add 0.2 times the damage received while blocking. There is no reward for simply selecting block or another action. Draws have no terminal bonus.

## Modes and behaviour

Classic uses the finite-state opponent. Learning uses the saved Q-values without exploration, with a simple legal-action preference for ties. Adaptive adds small context-dependent preferences for defense against threats or pressure against evasive and defensive play. Both modes use the selected difficulty for observation delay and decision interval. All modes share health, stamina and combat rules.

The tracker keeps a rolling window of 64 action activations and sampled movement observations. It records successful hits and classifies behaviour after sufficient observations and three consistent classifications. Categories are aggressive, defensive, repetitive, evasive and balanced. This is statistical behaviour analysis. No separate classifier or live Q-learning is trained.

## Commands

Run from the repository root in PowerShell.

    .\.venv\Scripts\python.exe main.py
    .\.venv\Scripts\python.exe -m training.train --episodes 20 --seed 42 --max-seconds 20 --model models/agent.npz --metrics experiments/training.csv
    .\.venv\Scripts\python.exe -m training.evaluate --model models/agent.npz --episodes 2 --seed 10000 --max-seconds 20 --output experiments/evaluation.csv
    .\.venv\Scripts\python.exe -m pytest -q

For a longer optional experiment, use a different output path, for example

    .\.venv\Scripts\python.exe -m training.train --episodes 2000 --seed 42 --model models/long-run.npz --metrics long-run.csv

Long runs can take substantially more CPU time. Training defaults to mixed Easy, Normal, Hard, aggressive and defensive opponents. Use `--opponent` to select one. Evaluation also includes a held-out counter opponent and uses separate seeds. Evaluation reports per-policy win and draw rates, mean reward, damage, duration and decision latency. CSV rows retain individual episodes.

## Recorded experiment

The bundled model used 20 episodes, seed 42, a 20-second limit and default parameters. It visited 200 states, won 5 of 20 episodes and averaged −48.08 reward. The compressed model is approximately 3.8 KB.

Evaluation used two episodes per opponent across six opponents, with seeds 10000 and 10001 and a 20-second limit. These are small samples and do not establish a reliable advantage.

| Policy | Wins | Draws | Mean reward | Damage dealt | Damage received | Seconds |
| --- | --- | --- | --- | --- | --- | --- |
| Random | 16.7% | 0% | −62.69 | 40.8 | 83.3 | 15.1 |
| Classic | 83.3% | 0% | 60.58 | 91.6 | 50.7 | 13.8 |
| Learning | 83.3% | 0% | 63.50 | 92.5 | 48.6 | 13.7 |
| Adaptive | 83.3% | 0% | 61.80 | 92.4 | 50.2 | 14.3 |

See `experiments/training.csv` and `experiments/evaluation.csv` for individual results and measured decision times. Latencies vary by machine. Evaluation uses NEON as the evaluated fighter and the same opponent configuration for each policy. The short time limit can decide rounds by health before the normal 60-second timeout.

## Manual verification and limitations

Select Play, choose a fighter, cycle the mode button and confirm. Repeat for Classic, Learning and Adaptive. Toggle F3 to inspect the state, legal actions, Q-values and behaviour adjustments where applicable. Try repeated attacks and blocks against Adaptive and allow time for the rolling classification to change. Change difficulty and verify the opponent remains subject to stamina and cooldowns.

The model covers only a fraction of the state space. Unseen states use equal Q-values and a legal tie preference. The small experiment cannot establish superiority over Classic. Behaviour tracking uses coarse statistics and can misclassify short sequences. The model does not learn during gameplay.
