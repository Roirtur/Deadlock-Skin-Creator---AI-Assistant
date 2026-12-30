# tools

Run with `tools/.venv/Scripts/python.exe -B tools/<tool>.py --skin <hero>/<skin> ...` from the workspace root.
Every value that belongs to a skin comes from `<hero>/<skin>/skin.json`; shared settings from `tools/defaults.json`, the paths of this computer from `tools/defaults.local.json` (written by `/setup`, never shared).
`--help` on any tool prints its full usage. With `--skin`, file paths are relative to the skin folder.

| Tool | Does |
|---|---|
| `setup.ps1`, `setup.py`, `blender_setup.py` | `/setup`: installs and connects everything; `--check` only looks |
| `selftest.py` | Tests the tools and the guard in a throwaway copy of the workspace (about 20 seconds) |
| `setup_check.py` | Checks a skin folder, skin.json (and its "steps" list), machine tools, the release VPK hash and stage. Read-only. 0 errors before work |
| `new_skin.py` | Checks the hero name against the game, copies `templates/new_skin/` to `<hero>/<skin>/`, fills in names and paths, runs setup_check |
| `steps.py` | The step list of a skin: waves, lanes, what can start now, approve, reopen. The only tool that changes it |
| `names.py` | The next free name for a .blend file, a test build or a release. The only place that decides numbers |
| `trash.py` | Moves files to the trash folder and writes down why. Refuses files that must stay |
| `vpk.py` | `index` (game VPK paths), `list` (CRC + size per file), `extract` (game or any VPK, `--decompile`), `pack` (stage -> VPK, never overwrites), `compare` (SHA-256 of every inner file) |
| `compile.py` | Copies sources into the CSDK addon, loop markers as in the game's own files, the list images need, voice `encoding.txt`, runs resourcecompiler, log, missing-output check |
| `stage.py` | New stage = base stage + compiled files; checks everything first, all or nothing; never overwrites; prints changed/added |
| `refcheck.py` | References inside a stage resolved in the stage or the game; never_edit files flagged |
| `sheet.py` | Several pictures on one sheet, so an agent looks once |
| `usage.py` | Tokens per step of a skin, from Claude Code's own logs |
| `install.py` | Puts a test build into the game, takes it out, shows clashes with other mods. Touches only its own file |
| `style_reference.py` | One PDF with all playable heroes from the game's own files; `page` gives pages as images |
| `snapshot.py` | Hash a folder tree to TSV / compare two snapshots (before/after any move or rebuild) |
| `model/stage_model.py` | Compiled model (CSDK or CS2) + materials matching `model.materials_regex` -> stage, reference check |
| `model/merge_lanes.py` | Joins the .blend files of the two modelers (background Blender) |
| `model/check_vmdl.py` | Work .vmdl vs original .vmdl, block by block; missing DMX/texture references |
| `model/dmx_counts.py` | Vertices, triangles and distinct triangles of mesh DMX files (background Blender): the import and export-test check |
| `model/render_heroes.py` | The renders of the style reference (called by `style_reference.py`) |
| `particles/kv3.py`, `particles/diff.py` | KV3 reader / short printer; structural diff of two .vpcf |
| `sound/measure.py` | Length, whether the original loops, LUFS (with 0.4 s padding), true peak, start, last sample (ffmpeg) |
| `sound/generate.py` | One sound effect from the user's own ElevenLabs account; `--check` says if a key is there |
| `sound/shared.py` | Which events and heroes use each of the hero's sound files; never-played files |
| `voice/render.py`, `voice/batch.py` | DSP voice effect from a preset; batch over the skin's voice lines with per-file ceilings |

`bin/s2v/` holds Source2Viewer-CLI; `.venv/` the Python environment (numpy, scipy, Pillow; Python 3.12).
