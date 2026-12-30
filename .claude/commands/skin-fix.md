---
description: Change something you were shown, in your own words, and stop so you can look again
argument-hint: "\"<what to change, in plain words>\" [<hero>/<skin>]"
disable-model-invocation: true
---
Feedback and skin: $ARGUMENTS. The skin is the one named there, or the one the guard opened for this session.
CLAUDE.md and its standing rules apply. Nothing is approved by a fix.

1. Read brief.md, SKIN.md, the newest entries of progress.md and `tools/steps.py status --skin <hero>/<skin>`.
2. Find the step(s) the feedback is about, in any wave. Unclear, or it would change gameplay, a file other heroes use or the game folder: stop (A) of
   `/skin-next` with at most 3 plain questions. The user named a new picture or video: put it in reference/ (frames for a video) and use it.
3. **Small 3D fix first.** The model was already exported (model_11_final_export is done or waiting) and the change keeps the meshes (moving or resizing a part, weights, colors,
   textures; nothing new, cut or unwrapped): `tools/steps.py reopen <id> --small`, one 3D step instead of up to five. It reports that it can't be done that way: the normal way.
   `tools/steps.py reopen <id> --dry` shows what would be made again: the step and the finished steps built on it. 3 or more 3D steps: that is the expensive
   kind, so say in one line which ones and ask before you start (stop (A)), unless the user already said to go ahead. Then `tools/steps.py reopen <id>`.
   They want effects, sounds or voice that the skin doesn't have yet: add their words to brief.md and run `tools/steps.py init --skin <hero>/<skin> --areas <area>` (model, effects, sounds or voice).
   A sound needs more generations than approved (sounds.generations): ask how many more, then `tools/steps.py set sounds.generations <new total>`.
   The skin is already released: add nothing by hand; reopen the step, and the release step makes the next version.
4. Write the feedback in progress.md in the user's own words. Then run the wave as `/skin-next` "Run the wave" says (`.claude/commands/skin-next.md`), giving each
   agent the feedback: the named thing changes, everything else stays as it was. Steps that are only repeated because an earlier one changed get that told, too.
   A sound the user approved by ear changes only if the feedback names it.
5. Stop (B) as in `/skin-next`: before -> after for what changed, any problem, the footer.
