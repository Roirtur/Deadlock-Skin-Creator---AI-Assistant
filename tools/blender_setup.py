"""Runs inside a background Blender for tools/setup.py.

  blender --background --python tools/blender_setup.py -- list
  blender --background --python tools/blender_setup.py -- install A.zip B.zip      add-ons in the old (non-extension) format
  blender --background --python tools/blender_setup.py -- online                   allow online access (the MCP add-on needs it to start by itself)

Prints one line "SETUP {json}": Blender version, enabled add-ons, online access.
"""
import bpy, json, sys

cmd, *args = sys.argv[sys.argv.index('--') + 1:]
prefs = bpy.context.preferences
if cmd == 'install':
    for z in args:
        before = {a.module for a in prefs.addons}
        import addon_utils, zipfile
        with zipfile.ZipFile(z) as f: names = {n.split('/')[0] for n in f.namelist() if n.split('/')[1:]}
        bpy.ops.preferences.addon_install(filepath=z, overwrite=True)
        for m in addon_utils.modules(refresh=True):
            if m.__name__ in names and m.__name__ not in before: bpy.ops.preferences.addon_enable(module=m.__name__)
if cmd == 'online': prefs.system.use_online_access = True
if cmd != 'list': bpy.ops.wm.save_userpref()
print('SETUP ' + json.dumps(dict(version=list(bpy.app.version), addons=[a.module.split('.')[-1] for a in prefs.addons], online=prefs.system.use_online_access)), flush=True)
