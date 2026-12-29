# Deadlock Skin Creator

Make your own Deadlock hero skins with [Claude Code](https://claude.com/claude-code). You bring the idea and the pictures; a team of AI agents changes the hero's
model, textures, effects and sounds, and puts a test build into your game.

**[⬇ Download the latest version](../../releases/latest)** (Windows)

## Start

1. **Download** the zip and unzip it into its own new folder with a short path, for example `C:\DeadlockSkins`.
2. **Open that folder in Claude Code**: the one with `CLAUDE.md` in it.
3. **Set up.** Say what you already have and where, so nothing is installed twice:
   ```
   /setup I have Steam and Deadlock. Blender is in D:\Apps\Blender 5.3. I don't have the rest.
   ```
   Nothing installed yet? `/setup nothing`
4. **Make a skin:**
   ```
   /skin-new haze/my_skin
   ```
   Fill in the short form it creates, add your pictures, and type the same command again.

You look at the result four times: the plans, the shapes and sounds, a test build in your game, and the finished skin.
`/skin-next` approves, `/skin-fix "what to change"` changes something.

> 💡 **Show, don't only tell.** Drawings, images and videos give much better skins than words. Even a rough front and back sketch helps a lot.

## You need

- Windows 10 or 11 and about 20 GB of free space
- [Git for Windows](https://git-scm.com/downloads/win) is best installed first; without it `/setup` gets it
- Claude Code with a paid plan or API key (a whole skin uses a lot of it: see [What it costs](docs/details.md#what-it-costs))
- a Steam account with access to Deadlock

`/setup` gets the rest: Blender and its add-ons, the CSDK, Source2Viewer, Deadlock Mod Manager and more.

## Good to know

- ⚠️ **Scripts run on your computer.** This folder contains a *guard*: a small script that Claude Code runs before file and command actions. It keeps the agents away from your
  other skins and mods, so every skin is original. Claude Code asks if you trust the folder when you open it. You can read the script first:
  [skin_guard.py](.claude/hooks/skin_guard.py).
- The setup is new and hasn't been tested from start to finish on a fresh PC. If something fails, please open an issue.
- Skins are only visual and sound changes. Gameplay files are never touched.

## More

- [How to make a skin](docs/how_to_make_a_skin.md): the full guide
- [Details](docs/details.md): setup, add-ons, agents, style, the guard, updates and releases

---

A fan project, not connected to Valve. No game files are included. [MIT license](LICENSE); the included skills by others are listed in
[THIRD_PARTY.md](THIRD_PARTY.md).
