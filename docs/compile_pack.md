# Extract, compile, pack, install

## Out of the game
- `tools/vpk.py index --skin H/S --filter <text> --out work/index.txt` lists paths. The filter of `extract` is the start of a path.
- `tools/vpk.py extract --skin H/S --filter <start of the path>/ --out <folder> --decompile` takes files out of the game's own VPK.

## Compile (CSDK)
- Sources go into the skin's CSDK addon (content side) at their game paths; compiled files appear on the game side.
- `tools/compile.py --skin H/S --src <dir> --list <files> --name <short name>` copies, deletes old compiled files, runs the compiler, writes
  `reports/logs/compile_<name>.log` and stops if a compiled file is missing. `--dry-run` shows the plan. Several agents can call it: they wait for each other.
- Models that need CS2: docs/model.md. Images: docs/textures_icons.md.

## Names
`tools/names.py build` gives the next test build (`work/stage_v1a` and `releases/<hero>_<skin>_v1a.vpk`, then v1b ... v1z, v1aa), `tools/names.py release` the next
release (v1, v2 ...). Two agents never get the same name, and a finished name is never given out again (a release that stopped halfway keeps its name until it is done). Never make up a name.

## Stage
- A stage folder is the exact content of a VPK. `tools/stage.py --skin H/S --out <stage> [--base <stage> | --empty] --add <list>` copies the base and adds
  the compiled files. `src -> dest` in the list renames.
- It checks everything first and shows the folder only when it is complete, so an error never leaves half a stage. It never overwrites. If it refuses, the
  message says why: fix the list or the compile, and run it again with the same name.
- `tools/refcheck.py --skin H/S --stage <stage>`: every reference is found in the stage or the game, and no `effects.never_edit` file is inside.

## Pack and check
- `tools/vpk.py pack --skin H/S --stage <stage> --out <VPK>` never overwrites. The same stage gives the same VPK, byte for byte.
- `tools/vpk.py compare --skin H/S <previous>.vpk <new>.vpk`: only the files you meant to change may differ.
- Sounds: decode the packed files and compare them with the WAV files; check loop points and the loudness curve.

## Into the game
- `tools/install.py install --skin H/S --vpk <VPK>` puts a test build into the game's addons folder; `remove` takes it out; `status` shows it and names other
  mods that change the same files. It only touches the one file it put there itself. Deadlock has to be closed.
- The test copy goes into a free slot counted down from 99. Deadlock Mod Manager leaves it alone and may show it as an unknown mod.
- The finished release is imported into Deadlock Mod Manager by the user (docs/release.md).
