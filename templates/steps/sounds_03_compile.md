# Sounds: compile

Compile the approved sounds of source/sounds/final/ in the skin's CSDK addon (`tools/compile.py`; a sound whose original loops gets its marker by itself).
Decode the compiled files and check that each one is the same as its WAV and that loops loop. List them in work/build_lists/sounds.txt.
The test build is made in its own step.

Report: number of files, and any that failed.
