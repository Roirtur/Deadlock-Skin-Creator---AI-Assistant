---
description: Close a finished skin so nothing of it changes any more, or open it again with "undo"
argument-hint: "<hero>/<skin> [undo]"
disable-model-invocation: true
---
The user's words: $ARGUMENTS. The skin is the one named there, or the one the guard opened for this session.

- Without "undo": `tools/.venv/Scripts/python.exe -B tools/steps.py close --skin <hero>/<skin>`. It also approves the release the user
  was just shown. It refuses while other steps are not done: say which, and stop.
- With "undo": `tools/.venv/Scripts/python.exe -B tools/steps.py unclose --skin <hero>/<skin>`. The skin can be changed again with /skin-fix.
Add one progress.md line (date, finished or opened again) and say the result in one line. Change nothing else.
