---
description: Where the skin is and what's next, on one short screen
argument-hint: "[<hero>/<skin>]"
disable-model-invocation: true
---
Read-only: change no file. Tools: `tools/.venv/Scripts/python.exe -B tools/steps.py ...`.

A skin with only a brief: say so, and that /skin-new goes on.
No skin named and none open in this session: `steps.py list` (names and state only), then say `/skin-open <hero>/<skin>` opens one.
Otherwise `steps.py status --skin <hero>/<skin>` and the newest lines of its progress.md. At most 10 lines:
`<display name> · release <current or none> · wave <n> of 4`, the steps as `✓ done · ▶ running · ◆ waiting for you · ○ to do`, the last open problem, and what comes next.
End with:
---
Waiting for you: <approve or fix; "a wave stopped halfway: /skin-next goes on"; or "fill in a brief and run /skin-new <hero>/<skin>">
Look at: <what the last stop showed, or "nothing">
Cheaper: type /clear first, then <the command above with <hero>/<skin> in it>
Commands: /skin-next <hero>/<skin> (approve and continue) · /skin-fix <hero>/<skin> "<what to change>" · /skin-status (where am I)
---
