"""Vertex and triangle counts of mesh DMX files, to compare the Blender import and the export test with the original.

  blender --background --factory-startup --python tools/model/dmx_counts.py -- A.dmx [B.dmx ...]

Per DmeMesh: verts, tris, distinct_tris (a triangle with the same 3 vertex indices as an earlier one is counted once).
Game meshes carry exact zero-area copies of some triangles (Lash 20,844, Wraith 37,060); Blender cannot hold a second face
on the same vertices, so its glTF import keeps distinct_tris faces. Check: Blender faces = distinct_tris, Blender vertices = verts.
Reads with the Blender Source 2 Tools datamodel reader (user add-on io_scene_valvesource2).
"""
import bpy, json, os, sys

sys.path.insert(0, os.path.join(bpy.utils.user_resource('SCRIPTS'), 'addons', 'io_scene_valvesource2'))
import datamodel as dm

for p in sys.argv[sys.argv.index('--') + 1:]:
    for e in dm.load(p).elements:
        if e.type != 'DmeMesh':
            continue
        tris, keys = 0, set()
        for fs in e['faceSets']:
            poly = []
            for v in list(fs['faces']) + [-1]:
                if v != -1:
                    poly.append(v); continue
                for k in range(1, len(poly) - 1):
                    tris += 1; keys.add(tuple(sorted((poly[0], poly[k], poly[k + 1]))))
                poly = []
        print('DMX', json.dumps(dict(file=os.path.basename(p), mesh=e.name, verts=len(e['currentState']['position$0']),
                                     tris=tris, distinct_tris=len(keys))))
