# Development guidelines

## Architecture

Keep engine and session state in game/, fighter movement and rendering in fighters/, scenery in arenas/, and interface components in ui/. Keep simulation independent of rendering where practical. Add AI, training and analytics only in their planned phases.

## Development approach

Develop phase by phase. Keep code readable, modular and suitable for an intermediate developer. Use free and open-source technologies, preserve working functionality and update relevant documentation. Use delta time for simulation and animation. Prefer original procedural assets and CPU-friendly rendering. Maintain Windows compatibility and avoid unnecessary dependencies.

## Verification

Run `.\.venv\Scripts\python.exe -m pytest -q` after changes. Preserve existing tests and add coverage for new behavior. Use headless Pygame tests where practical. Report actual results and limitations.

## Git workflow

At the beginning of each development task, check Git status, the current branch and origin. Fetch the latest remote changes and check for conflicts before modifying files. Stop and inform the user if conflicts, authentication, failing tests or destructive operations require intervention.

After a meaningful feature, fix, test improvement or phase, run relevant tests and review the changes. Check for sensitive information and unnecessary files. Stage only relevant project files, create a descriptive conventional commit and push tested changes to main. The user has standing approval for legitimate, tested commits and pushes to this repository's main branch.

Use feat:, fix:, docs:, test:, refactor:, perf: or chore: as appropriate. Commit at logical milestones using the configured author identity and accurate timestamps. Verify that the commit reaches the default branch. Commit genuine work during active sessions only. Never create empty commits, artificial changes or backdated contributions. Never force push or rewrite history.

## Repository exclusions

Preserve LICENSE, .gitignore and Git configuration. Never commit credentials, API keys, authentication tokens, sensitive personal information, .venv, caches or temporary files.

## Completion reports

Report implemented features, test results, commit message, commit SHA, push status, GitHub commit URL and remaining issues.
