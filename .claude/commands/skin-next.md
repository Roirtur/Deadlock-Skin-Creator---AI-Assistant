---
description: Approve what you just looked at, run the next wave with all agents at the same time, stop
argument-hint: "[<hero>/<skin>] [your choice, e.g. variant 4]"
disable-model-invocation: true
---
The user's words: $ARGUMENTS. Skin: the one named there, or the one the guard opened for this session (its message says which). None: ask for `/skin-next <hero>/<skin>`.
CLAUDE.md and its standing rules apply. Run tools as `tools/.venv/Scripts/python.exe -B tools/<tool>.py --skin <hero>/<skin> ...`.
You lead the agents and talk to the user. You don't do the steps yourself: that keeps this session small and cheap.

## Approve
1. Read brief.md, SKIN.md and the end of progress.md. `setup_check.py`: 0 errors, or stop (A).
2. `steps.py status`. At a CHECKPOINT: `steps.py approve`, and a progress.md line with date, wave, "approved" and every choice the user made in their
   words (which voice variant, which sounds). A choice you need is missing: ask for it with an example they can type (`/skin-next variant 4`), stop (A).
   Not at a checkpoint: nothing is approved; the wave goes on where it stopped.

## Run the wave
**Blender first.** The wave still has steps in lane model_a: before you start any agent, check that Blender answers (blender MCP server, `get_objects_summary`).
No answer: ask the user to open Blender and leave it open, and stop (A). Nothing has run or cost anything yet.

3. A step that is "running" with no agent working on it (an earlier session stopped): start an agent for it again, tell it to look at what is there.
4. `steps.py ready` gives the steps that can start now, at most one per lane. For each one, all in the same message: `steps.py start <id>`, then start its
   `agent` in the background with this brief and nothing more:
   "Skin <hero>/<skin>. Step <id>, lane <lane>[, region: <region>]. Read "Rules for every step" in templates/steps/README.md, then <prompt>. Do it and report."
   For a step that is done again, add the user's feedback in their own words.
5. An agent is done: check that the files it names exist and look at one or two of its renders. Something clearly missing or wrong: send it back once with one plain
   line. Then `steps.py finish <id>`, one progress.md line (date, step, files, problems), and go to 4 at once: don't wait for the other lanes.
   Only you write progress.md. Nobody changes another lane's files.
6. An agent needs the user (open Blender, a decision that is theirs): let the other lanes finish what they can, then stop (A).
   An agent failed twice on the same thing: stop (A) with the real error.
7. `steps.py status` says CHECKPOINT: stop (B). "Every step is done": give the release path and the footer, and say that
   `/skin-finish` closes the skin once it is uploaded (nothing of it changes any more).

Quick lookups: the skin-scout agent (cheap). Never look into other skins; the guard refuses it.

Stop (B): what the wave made, in a few plain lines per area, and every problem with numbers. Show the renders next to the reference images.
Choices you need are plain questions here (which voice variant; is the sound plan with <n> generations ok).
Stop (A):
---
Waiting for you: <what to do or decide, in one or two plain lines; then /skin-next to go on>
Look at: <files, or "nothing">   |   Safe to /clear now: yes
Commands: /skin-next (approve and continue) · /skin-fix "<what to change>" · /skin-status (where am I)
---
Stop (B):
---
Waiting for you: <look at it, then /skin-next to approve all of it, or /skin-fix "..." for what should change; test build: start Deadlock and play the hero first>
Look at: <renders, listening folder or test build, with paths>   |   Safe to /clear now: yes
Commands: /skin-next (approve and continue) · /skin-fix "<what to change>" · /skin-status (where am I)
---
After the release wave the waiting line also has the user's own steps: import the VPK into Deadlock Mod Manager, upload it to GameBanana, fill in its AI Usage section.
