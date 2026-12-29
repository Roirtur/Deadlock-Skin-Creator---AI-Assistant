# Release

1. The test build is already in the game (`tools/install.py`). The user plays the hero and approves with `/skin-next`. Until then a part is "UNVERIFIED (estimate)".
2. Name and stage folder come from `tools/names.py release`. The release has the same files as the approved test build (`tools/vpk.py compare`).
   A released VPK is never overwritten.
3. Take the test copy out: `tools/install.py remove --skin H/S`.
4. Write down in the same run:
   - `skin.json` `release` with `tools/steps.py set`: current, vpk, sha256, files, stage.
   - `releases/releases.md`: version, date, files, bytes, SHA-256, what is in it, accepted misses with numbers.
   - `SKIN.md` "Current state" and "Accepted misses".
5. Clean up with `tools/trash.py PATH --reason "..."`: old stage folders, test VPKs, extracted files, temporary renders. Keep everything a rebuild needs: the stage
   folder of the release, the sources, the approved sounds and presets, the game originals they were measured against, the reports.
6. `tools/setup_check.py --skin H/S`: 0 errors.

The user's own steps: import the VPK into Deadlock Mod Manager (its page for adding your own mod files) and keep only the new version on; upload it to GameBanana and fill in the
AI Usage section.
