"""Export each chosen mesh to its own FBX, named after the object, with its child empties (LeafSpots)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import _common as c

p = c.parser(__doc__)
p.add_argument("--out", help="output folder (default: 'export' next to the .blend)")
p.add_argument("--scale", type=float, default=3.0, help="studs per metre (default 3, same as tree_gen.py)")
args = c.parse(p)
objs, out = c.targets(args.objects), c.out_dir(args.out, "export")

for obj in objs:
    spots = [k for k in obj.children if k.type == "EMPTY"]
    names = [k.name for k in spots]
    home = obj.matrix_world.copy()
    obj.matrix_world.translation = (0, 0, 0)
    for k in spots:  # LeafSpot_01_Sapling -> LeafSpot_01
        k.name = re.sub(r"^(LeafSpot_\d+)_.*", r"\1", k.name)
    bpy.ops.object.select_all(action="DESELECT")
    for o in [obj] + spots:
        o.hide_viewport = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj
    path = os.path.join(out, bpy.path.clean_name(obj.name) + ".fbx")
    # Same settings as assets/Trees/tree_gen.py, which avoid the 100x scale bug.
    with c.quiet():
        bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={"MESH", "EMPTY"}, global_scale=args.scale,
            apply_scale_options="FBX_SCALE_UNITS", axis_forward="Z", axis_up="Y", add_leaf_bones=False,
            bake_anim=False, path_mode="COPY", embed_textures=True, use_mesh_modifiers=True)
    for k, n in zip(spots, names):
        k.name = n
    obj.matrix_world = home
    print(f"{os.path.basename(path)}: {os.path.getsize(path) // 1024} KB, {len(spots)} empties")
print(f"Exported {len(objs)} FBX to {out}")
