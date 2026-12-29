# {{NAME}}: skin handoff

Read this first in a new session, then `progress.md`. Machine values (paths, addon, release) are in `skin.json`.

## Current state
- Release: none yet. Fill in from `releases/releases.md` after the first release.
- In progress: see the `steps` list in `skin.json` (`/skin-status`); it is the only place that says where the skin is.
- Brief: `brief.md` (the user's words; decisions below replace it where they differ).

## Design
- Concept: `reference/` (what each file shows).
- Decisions taken with the user (they replace the concept where they differ):

## Skin-specific rules
- Files shared with other heroes that must never be replaced (also in `skin.json` effects.never_edit):
- One-time permissions the user gave (what, when, and that they cover nothing else):

## Accepted misses
- (target, measured value, why it is accepted, who accepted it)

## What each release contains
- (see `releases/releases.md`)

## Where things are
- Sources needed to rebuild: `source/` (blend files, approved sounds, voice presets, effect sources, scripts)
- Stage folder of the current release: `work/stage_vN/`
- Reports and logs: `reports/`
