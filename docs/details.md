# Details

## Setup
`/setup` needs one message: what you already have and where. What you name is never installed a second time; if it isn't at the place you gave, setup asks. **What you
don't mention counts as not installed**: if it isn't found in its usual place, it gets installed.

```
/setup I have Steam and Deadlock, Blender is in D:\Apps\Blender 5.3, the CSDK is in E:\Reduced_CSDK_13. I don't have the mod manager.
/setup nothing
/setup --check
```

`--check` only looks. The first time can take up to an hour (the CSDK is 1.7 GB). You can run it again at any time; what is there is left alone.

| It gets | From |
|---|---|
| Git, ffmpeg, Python, Steam, [Deadlock Mod Manager](https://deadlockmods.app), Blender 5.1 or newer | winget |
| Source2Viewer-CLI, Blender Source 2 Tools, Robust Weight Transfer | their GitHub releases |
| Blender MCP | projects.blender.org |
| the other Blender add-ons | extensions.blender.org |
| Reduced CSDK 13 | [deadlockmodding.pages.dev](https://deadlockmodding.pages.dev/modding-tools/csdk-13) (community page, Google Drive) |

Setup also makes the folder `style_reference/` from your own game files, and writes your paths to `tools/defaults.local.json`. Both stay on your computer.
`tools/defaults.json` only holds shared settings and placeholder paths: don't put yours there.

Only you can do these: sign in to Steam and install Deadlock, answer the Windows permission questions, close Blender while its add-ons are installed, and restart
Claude Code once at the end. Generated sounds need an ElevenLabs account; that is optional, your own sound files work without it.

## Blender add-ons
| Add-on | What the agents use it for |
|---|---|
| Blender Source 2 Tools | export to the game's DMX format (needed) |
| Blender MCP | lets Claude work in the open Blender window (needed) |
| Robust Weight Transfer | puts the body's bone weights on new clothes and armor (needed) |
| MeshDataTransfer | copies weights, UVs and shapes between similar meshes |
| Mio3 UV | straightens, aligns and packs UVs |
| FTW3DForge Image Projector | puts your drawing onto the model and bakes it into the texture |
| glTF 2.0 and Cycles (part of Blender) | import of the game's model; baking |

Not needed: PolyQuilt (works only by mouse), Rigify (adds bones, which breaks the hero), Pose Library, Node Wrangler, Hydra Storm, VR Scene Inspection, Manage
UI translations. They do no harm if you have them.

## The four stops
| Stop | You look at |
|---|---|
| 1 | the plans, and voice samples to choose from |
| 2 | the finished shapes, the effects, and the sounds to listen to |
| 3 | a test build, already in your game |
| 4 | the release, ready for Deadlock Mod Manager and GameBanana |

`/skin-status` shows where a skin is, `/skin-open <hero>/<skin>` picks the skin for a new session.

## The agents
Your session only leads the agents, so a smaller model is enough for it: `/model sonnet` saves tokens.

| Agent | Model | Work |
|---|---|---|
| 2 × `skin-modeler` | Opus 5.6, medium | shapes, gun, weights, UVs, textures, effect models and icons; each has its own half and its own files |
| `skin-effects` | Sonnet 5.6, medium | particles |
| `skin-sound` | Sonnet 5.6, medium | sounds and voice lines |
| `skin-integrator` | Sonnet 5.6, medium | takes files out of the game, compiles, puts the test build into the game, release |
| `skin-scout` | Haiku 5.5 | quick lookups |

Change a model or effort at the top of the files in `.claude/agents/`.

## The style
`style_reference/deadlock_heroes.pdf` shows all playable heroes, front, side, back and head, so the agents see how Deadlock looks. It is made from your game files and must not
be shared. **Want another look?** Write it under "Style" in the brief and add pictures of it: then the Deadlock look isn't used at all.
After a game update, `tools/style_reference.py build --force` makes it again.

## The guard
`.claude/hooks/skin_guard.py` runs before Claude's file and command actions, for the main session and all agents. It refuses everything that reads your other skins, the trash
folder or your installed mods, so a new skin never copies an old one.
- `/skin-new`, `/skin-next`, `/skin-fix` and `/skin-open` open only the skin you name.
- `/skin-unlock` turns the guard off for one session. Use it when Claude should look at older skins or work on the workflow itself, not to make a skin.
- It sends nothing anywhere and changes no files, except a small note in `.claude/state/` about which skin is open.
- It stops normal file access. It isn't a security sandbox.

## Update to a new version
Download the new zip and unzip it over the old folder. Your skins, your paths and the style reference are not in the zip, so they stay. Changes you made to the workflow's own
files are replaced.

## For maintainers: releases
`VERSION` holds the version number. Change it (for example `1.0.0` to `1.1.0`) and push to `main`: GitHub builds the zip and publishes the release by itself
(`.github/workflows/release.yml`). A push that doesn't change the number publishes nothing. Before a release, run `tools/selftest.py`.
