# Development guidelines

## Architecture

Keep engine and session state in game/, fighter movement and rendering in fighters/, scenery in arenas/, and interface components in ui/. Keep simulation independent of rendering where practical. Add AI, training and analytics only in their planned phases.

## Development approach

Develop phase by phase. Keep code readable, modular and suitable for an intermediate developer. Use free and open-source technologies, preserve working functionality and update relevant documentation. Use delta time for simulation and animation. Prefer original procedural assets and CPU-friendly rendering. Maintain Windows compatibility and avoid unnecessary dependencies.

## Verification

Run `.\.venv\Scripts\python.exe -m pytest -q` after changes. Preserve existing tests and add coverage for new behavior. Use headless Pygame tests where practical. Report actual results and limitations.

## Incremental development and automatic Git workflow

Organize development into phases with small, meaningful, independently testable milestones within each phase. Commit and push each completed milestone without waiting for the entire phase. Examples include a feature or component, gameplay mechanic, bug fix, AI improvement, meaningful tests, performance improvement, functional refactor or relevant documentation update.

At the beginning of each development task, check Git status, the current branch and origin. Fetch the latest remote changes and check for conflicts before modifying files. Stop and inform the user if authentication, merge conflicts or destructive operations require intervention.

Before every commit, review the modified files, run relevant automated tests, verify the implementation works and check for sensitive information and unnecessary files. Fix failing tests before committing. Stage only relevant project files and use a descriptive conventional message with feat:, fix:, docs:, test:, refactor:, perf: or chore:.

Automatically push each successful commit to this repository. The user has standing approval for routine commits and pushes to main. Use the configured author identity and accurate timestamps. Verify that commits reach the default branch.

Commit frequency follows genuine development progress without a fixed daily quota. Avoid empty commits, trivial formatting for contributions, artificial splitting of tightly related changes, incomplete implementations and repeated insignificant documentation changes. Never force push, rewrite history, backdate commits or fabricate activity.

At the end of each phase, run the complete test suite and report all commits, commit URLs, test results and push statuses. Apply this workflow to future development tasks and Codex chats in this repository. Start a new development phase only when requested.

## Repository exclusions

Preserve LICENSE, .gitignore and Git configuration. Never commit credentials, API keys, authentication tokens, sensitive personal information, .venv, caches or temporary files.

## Completion reports

Report implemented features, test results, commit message, commit SHA, push status, GitHub commit URL and remaining issues.
