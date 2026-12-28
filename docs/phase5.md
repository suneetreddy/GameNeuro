# Phase 5 release candidate

## Changes

Movement now accelerates and brakes over short intervals. Rendering interpolates positions. Pressed attacks have a short buffer and successful linked hits receive damage scaling. Directional dodges use the held direction, with a backward default. Settings support rebinding, graphics quality and independent audio levels.

The visual pass adds articulated poses, revised armour details, animated previews, layered city effects and a clearer HUD. The interface includes keyboard focus, fighter selection, controls and an About screen. Original procedural audio includes an optional looping electronic track. Analytics uses the Phase 5 experiment and a consistent chart palette.

## Measurements

The Windows development machine rendered 180 warm headless frames per quality level using `python -m tools.profile_render`.

| Quality | Median | 95th percentile |
| --- | --- | --- |
| Low | 10.07 ms | 12.24 ms |
| Medium | 11.89 ms | 16.61 ms |
| High | 12.22 ms | 36.03 ms |

These timings cover drawing the logical canvas. They exclude display presentation and simulation updates. High showed larger occasional delays. Actual frame rates depend on hardware and window size.

The full automated suite passed 84 tests. Tests cover movement, input, settings, hit chains, both fighters across modes and difficulties, model compatibility, analytics, rendering and the Windows launcher's missing-environment path. The game launched and the updated menu rendered on the desktop. Interactive input verification was interrupted by detected user input. Combat feel and audio quality still require human review.

## Manual approval checklist

- Launch using the batch file from a folder containing spaces.
- Play both fighters at each difficulty and in all three AI modes.
- Check movement reversals, jump landings, directional dodges, buffering and linked hits.
- Rebind keys, restart the game and verify settings persist.
- Check graphics levels, window resizing, audio levels and mute.
- Pause, resume, restart and finish a match. Review history, charts, exports and reports.
- Confirm the final experience before publishing v1.0.0.

## Limitations

Fighter art remains procedural. The models cover roughly 5–6% of the state space and Classic led the bounded evaluation by win rate. The short evaluation does not establish performance across all play styles. Human review of responsiveness, graphics and audio remains open.

## Release preparation

Draft notes are in [release-notes-v1.0.0.md](release-notes-v1.0.0.md). After manual approval, update the application version and model compatibility metadata as needed, rerun the complete suite and verify a clean installation. Then create the `v1.0.0` tag on the approved commit and publish the release notes. No final tag or GitHub release has been published.
