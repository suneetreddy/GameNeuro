# Learning and evaluation

## Policy

The headless environment runs the same 120 Hz match simulation as play. A trainer selects a decision every 0.25 simulated seconds. The Q-table is sparse and is stored as numeric arrays and JSON metadata. The loader checks the state, action, game and simulation versions. The archived `models/phase4_agent.npz` is incompatible with the current simulation and is rejected.

The state combines distance, special availability, both health bands, stamina, both combat phases and arena position. The arena position is mirrored when the opponent is on the left, so both sides share states. Distance has three bands, special availability two, and each remaining feature three. There are 4,374 possible states. Decisions are wait, approach, retreat, light, heavy, block, dodge and special. Combat availability masks invalid actions.

The update is `Q(s,a) += alpha * (reward + gamma * max_valid Q(next,a) - Q(s,a))`. The future term is zero for terminal transitions. The reward is damage dealt minus damage received, plus 30 for a win or minus 30 for a loss. It subtracts 0.05 per simulated second and 1 for an invalid action. Blocking adds 0.2 times blocked damage.

Classic uses delayed rules. Learning uses frozen Q-values and contextual tie preferences for unseen states. Adaptive adds bounded preferences based on recent observed behaviour. Difficulty changes reaction delay and decision interval. All modes share the same combat rules.

## Reproduce

Run from the project directory. Choose fresh output paths to preserve bundled results.

```powershell
.\.venv\Scripts\python.exe -m tools.phase5_experiment --output experiments/new-run --model models/new-run.npz
.\.venv\Scripts\python.exe -m training.train --episodes 30 --seed 42 --max-seconds 16 --model models/new-agent.npz --metrics new-training.csv
.\.venv\Scripts\python.exe -m training.evaluate --model models/new-agent.npz --episodes 5 --seed 10000 --max-seconds 16 --output new-evaluation.csv
```

The experiment runner uses the first seed for the output model and temporary models for the remaining seeds. It writes per-episode CSV files and a JSON summary. Training and evaluation can consume CPU time. Evaluation uses frozen policies, matched opponents and held-out seeds. Time-limited rounds are scored by health.

## Phase 5 results

Training seeds 42, 142 and 242 each used 30 episodes, mixed opponents and a 16-second limit. They visited 225, 231 and 242 states respectively, covering 5.14%, 5.28% and 5.53% of the state space. The final run took 4.72, 5.77 and 5.54 seconds for training and 27.90, 23.48 and 23.76 seconds for evaluation. Wall time varies with machine load.

Each policy played 90 episodes across six opponents and three held-out seed groups. Evaluation seeds began at 10000, 11000 and 12000. Classic won 68/90, Learning won 66/90, Adaptive won 64/90 with five draws, and Random won 18/90. See [summary](../experiments/phase5/summary.json) and the adjacent CSV files for rewards, damage, durations and decision latency.

Classic led this experiment. The short episodes, limited coverage and shared opponent configurations constrain conclusions. The earlier Phase 4 results remain in `experiments/training.csv` and `experiments/evaluation.csv` for historical reference.

Run `.\.venv\Scripts\python.exe -m tools.inspect_modes` to compare modes against a scripted player at each difficulty. In the three-seed Easy sample, Learning and Adaptive produced the same aggregate hit and damage counts. Normal and Hard showed different responses. These short samples do not establish a consistent difference in every match.

The held-out seeds were reused during policy refinement, so the results are exploratory. An earlier threat preference produced 63/90 Learning wins and 62/90 Adaptive wins. A proactive guarding trial produced 47/90 Adaptive wins, and a short-guard variant produced 25/90. Both guarding variants were rejected. The retained policy produced the results above. A fresh evaluation seed set is needed for an independent final comparison.
