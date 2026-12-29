"""Plain renders of hero models for the style reference (called by tools/style_reference.py, in a background Blender).

  blender --background --factory-startup --python tools/model/render_heroes.py -- OUT_DIR SIZE hero1.glb hero2.glb ...

Writes OUT_DIR/<glb folder name>_<view>.png for the views front, side (three quarters), back and head.
"""
import bpy, math, os, re, sys
from mathutils import Vector

out, size, files = sys.argv[sys.argv.index('--') + 1], int(sys.argv[sys.argv.index('--') + 2]), sys.argv[sys.argv.index('--') + 3:]


def light(name, rot, energy, color):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.color = color; d.angle = 0.3
    o = bpy.data.objects.new(name, d); o.rotation_euler = [math.radians(x) for x in rot]; bpy.context.scene.collection.objects.link(o)


for f in files:
    key = os.path.basename(os.path.dirname(f))
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=f)
        sc = bpy.context.scene
        for c in list(bpy.data.collections):
            if c.name.startswith('glTF_not_exported'):
                for o in list(c.objects): bpy.data.objects.remove(o)
        for o in bpy.data.objects:
            if o.type == 'ARMATURE': o.data.pose_position = 'REST'
        for o in [o for o in bpy.data.objects if o.type == 'MESH' and re.search(r'inflated|outline|jitter|_fx|shadow', o.name.lower())]:
            bpy.data.objects.remove(o)  # other forms and effect shells the game shows only at certain moments
        bpy.context.view_layer.update()
        ms = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) > 20]
        pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
        lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
        mid = (lo + hi) / 2; r = max(hi - lo) / 2 * 1.06
        head = None
        for o in bpy.data.objects:
            if o.type == 'ARMATURE':
                for b in o.data.bones:
                    if b.name.lower() in ('head', 'head_0', 'neck_0') and (head is None or 'head' in b.name.lower()): head = o.matrix_world @ b.head_local
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
        w.node_tree.nodes['Background'].inputs[0].default_value = (0.32, 0.33, 0.36, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
        light('key', (45, 0, 60), 3.0, (1, .96, .9)); light('rim', (60, 0, 230), 2.0, (.85, .92, 1)); light('fill', (70, 0, 130), 1.0, (1, 1, 1))
        cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
        cd.type = 'ORTHO'; cd.clip_end = 10000; cd.clip_start = 0.001
        eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
        sc.render.engine = next(e for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE') if e in eng or e == 'BLENDER_EEVEE')
        sc.render.resolution_x = sc.render.resolution_y = size; sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'
        sc.eevee.taa_render_samples = 16
        # the glTF import faces -Y; angle = where the camera stands
        for view, ang in (('front', -90), ('side', -40), ('back', 90), ('head', -65)):
            c, half = (head + Vector((0, 0, r * .06)), r * .26) if view == 'head' and head else (mid, r)
            a = math.radians(ang); d = Vector((math.cos(a), math.sin(a), 0.08 if view != 'head' else 0.05)).normalized()
            cam.location = c + d * r * 6; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cd.ortho_scale = half * 2
            sc.render.filepath = os.path.join(out, f'{key}_{view}.png'); bpy.ops.render.render(write_still=True)
        print('RENDERED', key, flush=True)
    except Exception as e:
        print('FAILED', key, repr(e), flush=True)
