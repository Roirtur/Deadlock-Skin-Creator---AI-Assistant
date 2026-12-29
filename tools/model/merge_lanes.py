"""Join the work files of the two modelers. Never changes the two input files.

  blender --background A.blend --python tools/model/merge_lanes.py -- parts   B.blend OUT.blend
  blender --background A.blend --python tools/model/merge_lanes.py -- surface B.blend OUT.blend

A.blend = the file of lane model_a, B.blend = the file of lane model_b, OUT.blend = a new name from tools/names.py.

parts    (before the fit pass) both lanes started from the same plan file. Takes the collection "lane_b" of B into A, with its objects on
         A's own armature, and joins the "drop" marks (a face attribute on the original meshes: faces the new parts replace).
surface  (before the final export) both lanes started from the same fit file: A has the weights, B the UVs and materials. Copies UV maps,
         material slots, material per face, smooth faces and sharp edges from B to the meshes with the same name in A.
         Refuses if a mesh of B is missing in A or its vertices, edges or faces differ: then one lane changed the shapes and has to redo its work.

Prints "MERGED {json}", or "ERROR ..." and exit code 1 without writing OUT.
"""
import bpy, json, os, sys
import numpy as np


def die(msg):
    print('ERROR', msg, flush=True); sys.stdout.flush(); os._exit(1)


def load(path, collection=None):
    """Append all objects of another file: {object: its name in that file}, {material: its name in that file}, and the collection.
    Blender may rename them here (.001)."""
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        names = list(src.objects); dst.objects = list(names); mats = list(src.materials); dst.materials = list(mats)
        if collection:
            if collection not in src.collections: die(f'{path} has no collection "{collection}": lane model_b builds all its parts there')
            dst.collections = [collection]
    return {o: n for o, n in zip(dst.objects, names) if o}, {m: n for m, n in zip(dst.materials, mats) if m}, dst.collections[0] if collection else None


def armature():
    a = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    if len(a) != 1: die(f'A must have exactly one armature, it has {len(a)}')
    return a[0]


def drops(me):
    """The "drop" mark per face as a bool array."""
    out = np.zeros(len(me.polygons), dtype=bool); at = me.attributes.get('drop')
    if at and at.domain == 'FACE' and at.data_type == 'BOOLEAN': at.data.foreach_get('value', out)
    return out


def remove(objs):
    for o in objs:
        d = o.data; bpy.data.objects.remove(o)
        if d and d.users == 0 and isinstance(d, bpy.types.Mesh): bpy.data.meshes.remove(d)
        elif d and d.users == 0 and isinstance(d, bpy.types.Armature): bpy.data.armatures.remove(d)


def parts(b):
    arm = armature(); mine_a = {o.name: o for o in bpy.data.objects}
    if bpy.data.collections.get('lane_b'): die('A already has a collection "lane_b": this merge was done before')
    # 1. the marks on the original meshes, which both files have
    old_mats = {m.name: m for m in bpy.data.materials}; name, mats, col = load(b, collection='lane_b'); mine = set(col.all_objects); marks = 0
    clash = sorted(name[o] for o in mine if o.type == 'MESH' and name[o] in mine_a)
    if clash: die(f'both lanes have objects called {clash}: rename them in one file')
    for x, n in name.items():
        o = mine_a.get(n)
        if x in mine or x.type != 'MESH' or o is None or o.type != 'MESH': continue
        if len(o.data.polygons) != len(x.data.polygons): die(f'the original mesh {n} was cut in one of the files: mark faces with "drop", delete them only in the fit pass')
        d = drops(x.data)
        if d.any():
            at = o.data.attributes.get('drop') or o.data.attributes.new('drop', 'BOOLEAN', 'FACE'); at.data.foreach_set('value', drops(o.data) | d); marks += int(d.sum())
    # 2. the new parts
    bpy.context.scene.collection.children.link(col)
    for o in mine:
        for s in o.material_slots:   # the same material in both files stays one material
            if s.material in mats and mats[s.material] in old_mats: s.material = old_mats[mats[s.material]]
        for m in o.modifiers:
            if m.type == 'ARMATURE': m.object = arm
            for k in ('target', 'object', 'auxiliary_target'):   # e.g. Shrinkwrap onto the body: use A's body, not the copy
                t = getattr(m, k, None)
                if t in name and t not in mine and name[t] in mine_a: setattr(m, k, mine_a[name[t]])
        if o.parent and o.parent not in mine:
            w = o.matrix_world.copy(); bone = o.parent_type, o.parent_bone; o.parent = arm if o.parent.type == 'ARMATURE' else mine_a.get(name.get(o.parent))
            if o.parent == arm and bone[0] == 'BONE': o.parent_type, o.parent_bone = bone
            bpy.context.view_layer.update(); o.matrix_world = w
    got = [o.name for o in mine]; remove([o for o in name if o not in mine]); armature()
    return dict(mode='parts', added=sorted(got), drop_marks_from_b=marks)


def surface(b):
    arm = armature(); ms = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}; old_mats = list(bpy.data.materials); tmp, mats, _ = load(b); done = []
    pairs = {}
    for x, n in tmp.items():
        if x.type != 'MESH': continue
        if n not in ms: die(f'mesh {n} is in B only')
        pairs[n] = x
    lost = set(ms) - set(pairs)
    if lost: die(f'meshes in A only: {sorted(lost)}')
    for n, x in pairs.items():
        a, c = ms[n].data, x.data
        if [len(a.vertices), len(a.edges), len(a.loops), len(a.polygons)] != [len(c.vertices), len(c.edges), len(c.loops), len(c.polygons)]: die(f'{n}: the shapes differ (A {len(a.vertices)} vertices, {len(a.polygons)} faces; B {len(c.vertices)}, {len(c.polygons)})')
        va, vb = np.zeros(len(a.loops), 'i'), np.zeros(len(a.loops), 'i'); a.loops.foreach_get('vertex_index', va); c.loops.foreach_get('vertex_index', vb)
        if (va != vb).any(): die(f'{n}: the face order differs, the shapes were changed in one lane')
        pa, pb = np.zeros(len(a.vertices) * 3, 'f'), np.zeros(len(a.vertices) * 3, 'f'); a.vertices.foreach_get('co', pa); c.vertices.foreach_get('co', pb)
        if len(pa) and np.abs(pa - pb).max() > max(1e-3, np.ptp(pa) * 1e-4): die(f'{n}: vertices were moved in one lane')
    for n, x in pairs.items():
        a, c = ms[n].data, x.data
        while a.uv_layers: a.uv_layers.remove(a.uv_layers[0])
        for u in c.uv_layers:
            uv = np.zeros(len(c.loops) * 2, 'f'); u.uv.foreach_get('vector', uv); w = a.uv_layers.new(name=u.name, do_init=False); w.uv.foreach_set('vector', uv); w.active_render = u.active_render
        if c.uv_layers.active: a.uv_layers.active_index = c.uv_layers.active_index
        a.materials.clear()
        for m in c.materials: a.materials.append(m)
        for prop, col, kind in (('material_index', 'polygons', 'i'), ('use_smooth', 'polygons', '?'), ('use_edge_sharp', 'edges', '?')):
            v = np.zeros(len(getattr(a, col)), kind); getattr(c, col).foreach_get(prop, v); getattr(a, col).foreach_set(prop, v)
        a.update(); done.append(n)
    remove(list(tmp)); armature()
    # B's materials replace A's: they get their own names back
    for m in old_mats: m.use_fake_user = False; m.name = 'replaced_' + m.name
    for m, n in mats.items(): m.name = n
    wrong = [n for m, n in mats.items() if m.name != n]
    if wrong: die(f'material names could not be kept: {wrong}')
    return dict(mode='surface', meshes=sorted(done))


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    if len(a) != 3 or a[0] not in ('parts', 'surface'): die('usage: ... -- parts|surface B.blend OUT.blend')
    mode, b, out = a[0], os.path.abspath(a[1]), os.path.abspath(a[2])
    if not os.path.isfile(b): die(f'missing: {b}')
    if os.path.exists(out): die(f'{out} exists: take a new name from tools/names.py')
    if not bpy.data.filepath: die('open A.blend before --python')
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    r = (parts if mode == 'parts' else surface)(b)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, check_existing=False); print('MERGED', json.dumps(dict(r, out=out)), flush=True)


try: main()
except Exception as e: die(repr(e))
