# Development guidelines

## Architecture

Keep engine and session state in game/, fighter movement and rendering in fighters/, scenery in arenas/, and interface components in ui/. Keep simulation independent of rendering where practical. Add AI, training and analytics only in their planned phases.

## Development approach

Develop phase by phase. Keep code readable, modular and suitable for an intermediate developer. Use free and open-source technologies, preserve working functionality and update relevant documentation. Use delta time for simulation and animation. Prefer original procedural assets and CPU-friendly rendering. Maintain Windows compatibility and avoid unnecessary dependencies.

## Verification

Run `.\.venv\Scripts\python.exe -m pytest -q` after changes. Preserve existing tests and add coverage for new behavior. Use headless Pygame tests where practical. Report actual results and limitations.

## Incremental development and automatic Git workflow

Divide each phase into logical, independently testable implementation steps. Commit and push each meaningful completed step at a natural checkpoint. Keep related changes together and use separate commits for unrelated work.

At the beginning of each development task, check Git status, the current branch and origin. Fetch the latest remote changes and check for conflicts before modifying files. Stop and inform the user if authentication, merge conflicts or destructive operations require intervention.

Before each commit, review the modified files, run relevant tests and confirm the implementation works. Check for sensitive information and unnecessary files. Fix test failures before committing. Stage only relevant files and use a descriptive conventional message with feat:, fix:, docs:, test:, refactor:, perf: or chore:.

Automatically push successful commits to main under the user's standing approval for routine Git operations. Use the configured author identity and accurate timestamps. Verify that commits reach the default branch.

There is no minimum or maximum daily commit count. Code quality and genuine development progress determine commit frequency. Never create empty, artificial, incomplete or unnecessary commits, split tightly related work, or make trivial changes for contribution counts. Never force push, rewrite history, backdate commits or fabricate activity.

Stop and inform the user if test failures remain unresolved. At the end of each development task, report commits and push statuses. At the end of each phase, run the complete test suite and report all commits, commit URLs, test results and push statuses. This policy applies to future development sessions and Codex chats in this repository. Start a new phase only when requested.

## Repository exclusions

Preserve LICENSE, .gitignore and Git configuration. Never commit credentials, API keys, authentication tokens, sensitive personal information, .venv, caches or temporary files.

## Completion reports

Report implemented features, test results, commit message, commit SHA, push status, GitHub commit URL and remaining issues.
