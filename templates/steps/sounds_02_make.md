# Sounds: make

Follow reports/sound_plan.md. Generate the sounds (`tools/sound/generate.py --skin <hero>/<skin> --text "..." --out source/sounds/raw/<name>.wav`, prompts as in the sound-effects skill; "Video game sound effect, ..." with what happens in the ability; length
close to the original; `--loop` for loops) or take the user's files. Several numbered originals: 3-4 different takes spread over the names.
Keep raw takes in source/sounds/raw/ and note the chosen one per file.
Edit with numpy/scipy and ffmpeg into source/sounds/final/<game path>/<original name>.wav: same rate and channels as the original, 16-bit,
starts right away, short fade at the end, true peak at most -1 dBTP, loops without a seam.
What enemies hear (gun, whizby, footsteps, impacts) is never louder or longer than the original.
Make a listening folder reports/listen/sounds/, one file per sound, named "<ability> - <moment>.wav".

Report: the folder, the 5 sounds to hear first, and every file that missed a limit, with numbers.
