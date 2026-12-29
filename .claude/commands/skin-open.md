---
description: Choose the skin this session works on; all other custom skins stay closed
argument-hint: "<hero>/<skin>"
disable-model-invocation: true
---
The guard has read the user's command and opened $ARGUMENTS for this session (its message is above). If it didn't, say why.
Then run `tools/.venv/Scripts/python.exe -B tools/steps.py status --skin $ARGUMENTS` and give the result in a few lines. Change nothing.
A skin with no steps yet: say that /skin-new starts it.
