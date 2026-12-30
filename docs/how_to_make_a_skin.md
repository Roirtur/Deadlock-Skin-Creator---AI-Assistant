# How to make a skin

You give the idea and the pictures, look at the results, test in game and approve. Agents do the work, several at the same time, and stop four times for you.
First time on this computer: `/setup`.

## 1. Write the brief
Run `/skin-new <hero>/<skin>` (hero and a short name, lowercase): it puts an empty `brief.md` in that folder.
Fill in every section in plain words, no numbers; write "none" or "no" where it doesn't apply.

**Add pictures. They matter more than the text.** Put them into the skin's `reference/` folder and say in the brief what each one shows:
- a drawing of the front and the back (rough is fine), then the side, the head and the gun
- a picture or a short video for every effect: how it looks, moves, starts and ends
- sound files or videos for the sound you have in mind

**Style**: leave "Deadlock" and the skin looks like the game's own heroes. For any other look, describe it there and add pictures of it.

## 2. Start
Open Blender first and leave it open, if the hero's looks change.
Run `/skin-new <hero>/<skin>` again. Claude checks the brief, says which pictures would still help, and starts the first wave.

## 3. The four stops
| Wave | What happens at the same time | At the stop you |
|---|---|---|
| 1 Plans | game files are taken out; model plan, effects plan, sound plan, voice samples | read the plans, choose a voice sample |
| 2 Shapes and sounds | two modelers build the body regions and the gun, then it's joined; effects; sounds and voice lines | look at the renders, listen |
| 3 Test build | weights and textures, export, compile, everything goes into your game | play the hero |
| 4 Release | the final VPK | import it into Deadlock Mod Manager, upload it |

Only what your brief asks for runs. A skin with only new sounds is fine, too.

At every stop you get a few lines, what to look at, and the commands:
- `/skin-next`: you approve everything shown; the next wave starts.
- `/skin-fix "what to change"`: only that changes (and what is built on it), then you look again. You can add a new picture and name it in the text.
- `/skin-status`: where the skin is and what's next.
- `/skin-finish`: after the last stop, approves the release and closes the skin. `/skin-finish <hero>/<skin> undo` opens it again.

A choice goes behind the command, for example `/skin-next variant 4` for the voice sample you like.

Use `/clear` at every stop: it saves a lot of tokens and nothing is lost. Then name the skin once: `/skin-next <hero>/<skin>`. For another skin, use `/clear` or a new session first.

## When Claude needs your hands
Sometimes the box asks you to open Blender, close Deadlock or sign in somewhere. Do it, then run `/skin-next`.

## What Claude never does
Change gameplay, edit files other heroes use, look at your other skins, touch your other mods, or make AI voices: voice effects only change the
game's own recordings. In the game folder it only adds and removes its own test build.

The step prompts are in `templates/steps/` if you want to read them.
