# Voice: variants to choose from

Read docs/voice_lines.md. The originals are in reference/game_voice/. Take 5 lines of different lengths:
a ping, a short warning, a pain line, a kill line, a line of 3-5 s.
Make 8 variants of the brief's voice style with DSP only (`tools/voice/render.py`, one preset per variant in source/voice/presets/), from "still
clearly the hero" (1) to "strongly changed but understandable" (8). No AI audio, no voice cloning.
Render the originals and all variants of each line into reports/listen/voice/, with an index.md: one line per variant on how it sounds.

Report: the folder, which variants keep the short lines clear, and that the user chooses one by typing `/skin-next variant <number>`.
