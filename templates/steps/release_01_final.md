# Release

Read docs/release.md. Names: `tools/names.py release`. It says when an earlier try stopped halfway: keep what is there and make only the
missing parts. What is there differs from the approved test build: move that stage and VPK to the trash and make them again under the same name. Copy the approved test build with `tools/stage.py --base <its stage> --out <release
stage>`, run `tools/refcheck.py`, pack it under the release name and compare it with the test build (`tools/vpk.py compare`): the same files.
Take the test copy out of the game (`tools/install.py remove`), so the user can import the release into Deadlock Mod Manager.
Record it: skin.json release.* with `tools/steps.py set` (current, vpk, sha256, files, stage), releases/releases.md, SKIN.md "Current state".
Move test builds, their stage folders and caches to the trash with `tools/trash.py`; keep what a rebuild needs
and every path skin.json names (or set that key to null, e.g. effects.dir).
Run setup_check: 0 errors.

Report: the VPK path and SHA-256, and the user's own steps: import it into Deadlock Mod Manager, test it, upload it to GameBanana, fill in the AI
Usage section there.
