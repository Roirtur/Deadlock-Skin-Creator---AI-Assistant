---
description: Install and connect everything the workflow needs. Say in the same message what you already have and where it is.
argument-hint: "<what you already have, and where> | nothing | --check"
disable-model-invocation: true
---
The user's message: $ARGUMENTS

1. **The message is required.** It must say which of these the user already has, and best where: Steam, Deadlock, Deadlock Mod Manager, Blender, Reduced CSDK 13.
   Only `--check`: run `powershell -ExecutionPolicy Bypass -File tools/setup.ps1 --check`, give the result, stop.
   Empty, or it says nothing about them: install nothing. Show this and stop:
   > Tell me first what you already have and where, so nothing is installed twice. For example:
   > `/setup I have Steam and Deadlock, Blender is in D:\Apps\Blender 5.3, the CSDK is in E:\Reduced_CSDK_13. I don't have the mod manager.`
   > Nothing installed yet? Type `/setup nothing`.
   > What you don't mention counts as not installed: if it isn't found in its usual place, it gets installed.
2. Turn the message into the option `--have`: `NAME=PATH`, or only `NAME` when they don't know where. Names: steam, deadlock, modmanager, blender, csdk; or `nothing`.
   Example: `--have steam deadlock "blender=D:/Apps/Blender 5.3" "csdk=E:/Reduced_CSDK_13"`. Use only what they said, never guess a path. Always write paths with `/` and without a slash at the end, whatever the user typed.
   Say in one short list how you understood it: has / doesn't have / not mentioned. Really unclear: ask one question and stop.
3. Say in one line: the first time can take up to an hour (the CSDK is 1.7 GB), Windows may ask for permission a few times, and Blender must be closed.
   Until the Python environment is there, Claude Code may show "hook failed" notices: that is the guard, which needs it. They stop by themselves.
4. Run `powershell -ExecutionPolicy Bypass -File tools/setup.ps1 --have ...` in the background. What is already there is left alone. One part only: add
   `--only blender` (parts: programs, game, s2v, csdk, blender, mcp, skills, paths, style, test). Every path that is found is saved by itself.
5. For every line that isn't ok:
   - ERROR: read the message, fix the cause and run that part again. Get programs only from the sources named in tools/setup.py. Never turn off a
     Windows protection. Still failing after two tries: tell the user the message and the page to get it from.
   - NEEDS YOU: only the user can do it (sign in to Steam and install Deadlock, give the right path, say yes to a Windows question, close Blender). Tell them in one
     plain line each, wait, and run setup again.
   Never ask for a password or a key in the chat.
6. End with a short list: what was there, what was installed, what is left. Something new was installed: restart Claude Code once.
   Generated sounds need an ElevenLabs account; that is optional, the user's own sound files work without it.
   Then: "Start a skin with /skin-new <hero>/<skin>."
