---
description: Start a new skin from its brief - check the brief and references, write the step list, run the first wave, stop
argument-hint: "<hero>/<skin>"
disable-model-invocation: true
---
Skin: $ARGUMENTS = `<hero>/<skin>` (lowercase letters, digits and _). CLAUDE.md and its standing rules apply.
Run tools as `tools/.venv/Scripts/python.exe -B tools/<tool>.py ...` from the workspace root.

1. **Names first:** `tools/new_skin.py --check --hero <hero> --skin <skin>`. It refuses: tell the user why, with the closest hero names, and stop (A).
   tools/.venv is missing: the user runs /setup first.
   No `<hero>/<skin>/brief.md` yet: copy `templates/new_skin/brief.md` there, make the folder `<hero>/<skin>/reference/`, and stop (A).
2. Check the brief. Every section needs the user's own words ("none" or "no" counts; an empty "Style" means Deadlock). An image it lists must be there.
   Something missing: stop (A).
3. **References.** Tell the user in one or two lines what you found, and that drawings, images and videos give much better results than words.
   The hero's looks change, but there are only words, or no picture of the front and the back: say what would help most (front and back drawing first, then side, head, gun, a video or picture
   per effect), add the line `(asked for pictures: <date>)` at the end of brief.md, and stop (A). That line is already there: don't ask again, go on, and note it in SKIN.md.
   Videos: make the folder `<hero>/<skin>/reference/frames/`, then frames the agents can look at:
   `ffmpeg -i <video> -vf "fps=2,scale=640:-1,tile=4x4" <hero>/<skin>/reference/frames/<name>_%02d.jpg`
4. No skin.json yet: `tools/new_skin.py --hero <hero> --skin <skin> --name "<name>"`.
5. `tools/steps.py init --skin <hero>/<skin> --areas <model,effects,sounds,voice>`, only what the brief asks for: model if
   anything of the hero's body, clothes or gun changes; effects if the brief has effect ideas or something that glows or burns on the
   hero; sounds if it has a sound mood; voice if the voice effect is yes. A skin with only sounds is fine: then no 3D work runs.
   Running it again is fine: it only adds what is missing.
6. `tools/setup_check.py --skin <hero>/<skin>`: 0 errors. A missing program: tell the user to run /setup, stop (A).
   Style "Deadlock" and `tools/style_reference.py check` says it is missing or old: run `tools/style_reference.py build` in the background (about 5 minutes).
7. Sounds that have to be generated (the brief names no sound files of the user's own): `tools/sound/generate.py --check`. No key: say what it says and stop (A);
   the user adds the key, gives own sound files, or writes "none" under the sound mood.
8. progress.md: date, brief checked, the areas. Then run the first wave as `/skin-next` "Run the wave" says (`.claude/commands/skin-next.md`).

Stop (A): say what is missing or would help, then end with:
---
Waiting for you: <fill in <brief path>: <sections> / add <which images or videos> to <hero>/<skin>/reference/>, then /skin-new <hero>/<skin> again
Look at: nothing yet   |   Safe to /clear now: yes
Commands: /skin-new <hero>/<skin> (go on)
---
