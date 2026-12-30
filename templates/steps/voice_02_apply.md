# Voice: apply to all lines

Take the preset the user chose (progress.md names it; set skin.json voice.preset and voice.masters) and apply it to all of the hero's voice lines
(`tools/voice/batch.py`, in the background: it can take over 10 minutes; after a crash or a stop: the same command with `--resume`): same length, loudness close to the original, true peak at most -1 dBTP after compiling.
Compile with `tools/compile.py --encoding voice`, measure the decoded files, and lower the limiter ceiling of every line above -1 dBTP until none is.
List the files in work/build_lists/voice.txt. Make a listening folder reports/listen/voice_all/ with 20 lines of all kinds.

Report: the folder, and every line that missed a limit, with numbers.
