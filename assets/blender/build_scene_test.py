"""Builds Scene_Test.blend: the finished models LINKED (not copied) into one scene at the real map spacing, then renders it.
Run: blender -b --factory-startup --python-exit-code 1 --python assets/blender/build_scene_test.py
Model changes show up by themselves. Re-run this only if a tree's LeafSpots move, because the leaves are placed by this script.
Studs, 3 = 1 m. The plaza centre is at (0, -100); plots stand on a ring of radius 100, 72 degrees apart."""
import bpy, math, os, random, sys
from collections import Counter
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import build_plot as bp
S, FLOOR = 1 / 3, .55                         # the lawn top is 1.0, so a plot is a small step up
PLAZA = Vector((0, -100, 0)); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
OUT = os.path.join(HERE, "Scene_Test.blend"); bpy.ops.wm.save_as_mainfile(filepath=OUT)      # saved first, so links can be relative
rg = random.Random(12)


def link(file, kind, names):
    with bpy.data.libraries.load(os.path.join(HERE, file), link=True, relative=True) as (a, b): setattr(b, kind, names(getattr(a, kind)) if callable(names) else names)
    return getattr(b, kind)
def group(name): c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
def place(coll, at, turn=0, size=1, into=None):
    e = bpy.data.objects.new(coll.name, None); e.instance_type = "COLLECTION"; e.instance_collection = coll; e.matrix_world = Matrix.Translation(Vector(at) * S) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(size, 4); into.objects.link(e); return e
def spot(angle, r=100): a = math.radians(angle); return PLAZA + Vector((math.sin(a) * r, math.cos(a) * r, 0))
def floor(x, y):
    t = min(1, max(0, (math.hypot(x, y + 100) - 131) / 42)); return FLOOR + 15 * t * t * (3 - 2 * t) + .5 * t * math.sin(x / 9) * math.cos(y / 11)


# ---- ground and paths (stand-ins, only for this scene)
land = group("Ground"); green, cream, orange = bp.plain("Test_Ground", "4FBF3A"), bp.plain("Test_Cream", "FFF6E0"), bp.plain("Test_Player", "FF9F45")
for m in (green, cream): next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Roughness"].default_value = 1
def surface(name, V, F, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([Vector(v) * S for v in V], [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(mat); o = bpy.data.objects.new(name, me); land.objects.link(o)
n = 110; xs, ys = [-90 + 260 * i / n for i in range(n + 1)], [-130 + 220 * i / n for i in range(n + 1)]
surface("Ground", [(x, y, floor(x, y)) for y in ys for x in xs], [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)], green)
def path(name, pts, w):
    V = []
    for i, p in enumerate(pts): d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); k = Vector((-d.y, d.x, 0)) * w / 2; V += [p + k + Vector((0, 0, .7)), p - k + Vector((0, 0, .7))]
    surface(name, V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)], cream)
# measured in Studio on Plot5, then turned so its plot is at the origin facing -Y (all five are the same)
MAP = [(-46.5, -63.9), (-45.5, -62.1), (-44.5, -58.2), (-43.8, -54.2), (-43.3, -50), (-43, -45.9), (-42.8, -41.8), (-42.4, -35.7), (-41.9, -29.5), (-40.8, -23.4), (-38.6, -17.7), (-34.7, -13.1)]
WALK = [Vector((-abs((x + 58.8) * .809 - (z + 80.9) * .588), -((x + 58.8) * .588 + (z + 80.9) * .809), 0)) for x, z in MAP]

# ---- two plots
plots, trees = group("Plots"), group("Player_Trees"); plot = link("Plot.blend", "collections", ["Plot"])[0]
sprigs = {s: (link(f"Leaf_{s}.blend", "meshes", [f"Leaf_{s}_Sprig"])[0], {m.name.rsplit("_", 1)[1]: m for m in link(f"Leaf_{s}.blend", "materials", lambda a, s=s: [m for m in a if f"Leaf_{s}_Tint_" in m or m == f"Leaf_{s}_TintShiny_Gold"])}) for s in ("Oval", "Chestnut", "WhiteOak", "RedOak", "Jack")}
HOMES = [(0, "GrandElder"), (72, "Sapling")]; reach = {}
for angle, stage in HOMES:
    turn = math.radians(-angle); place(plot, spot(angle), turn, into=plots); R = Matrix.Rotation(turn, 4, "Z"); path(f"Path_{stage}", [spot(angle) + R @ p for p in WALK], 12)
    coll = link("Trees.blend", "collections", ["Tree_" + stage])[0]; tree = next(o for o in coll.objects if o.name == "Tree_" + stage); home = Matrix.Translation((spot(angle) + Vector((0, 0, bp.Z_SOIL))) * S) @ R
    e = place(coll, (0, 0, 0), into=trees); e.matrix_world = home @ Matrix.Translation(-tree.location); far = 0
    for q in (o for o in coll.objects if o.type == "EMPTY"):
        s = rg.choices(list(sprigs), [55, 25, 12, 6, 2])[0]; me, mats = sprigs[s]; c = rg.choices(["Green", "Yellow", "Red", "Purple", "Gold"], [56, 22, 10, 7, 5])[0]
        o = bpy.data.objects.new(f"Leaf_{c}", me); trees.objects.link(o); o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = mats.get(c) or mats["Green"]
        o.matrix_world = home @ Matrix.LocRotScale(q.location, q.rotation_quaternion, None) @ Matrix.Scale(tree["sprig_scale"] * (1.3 if rg.random() < .17 else 1), 4)
        far = max(far, max((o.matrix_world @ v.co / S - spot(angle)).xy.length for v in me.vertices))
    reach[stage] = far
path("Ring_Path", [spot(a) for a in range(16, 57, 2)], 10); path("Ring_Path_Left", [spot(-a) for a in range(16, 50, 2)], 10)

# ---- scatter trees on the slope, bushes (a scatter crown on the ground) and a few rocks
wood = group("Scatter"); kinds = link("Scatter_Trees.blend", "collections", lambda a: [c for c in a if c.startswith("Scatter_")]); P, bury, clear = [], 9, 99
while len(P) < 42:
    a, r = rg.uniform(-32, 100), rg.uniform(138, 172); p = spot(a, r)
    if all((p - q).length > 8.5 for q, _ in P): P.append((p, kinds[len(P) % 5]))
for p, k in P:
    size = rg.uniform(.8, 1.2); z = floor(p.x, p.y); e = place(k, (p.x, p.y, z), rg.uniform(0, 6.28), size, wood); trunk = next(o for o in k.objects if o.name.endswith("_Wood"))
    f = max(v.co.xy.length * 3 for v in trunk.data.vertices if v.co.z * 3 < -1.2) * size; bury = min(bury, min(floor(p.x + f * math.cos(t * .39), p.y + f * math.sin(t * .39)) for t in range(16)) - (z - 1.8 * size))
    crown = max((v.co.xy.length * 3 for o in k.objects for v in o.data.vertices)) * size; clear = min(clear, min((p - spot(a)).length for a, _ in HOMES) - bp.GRASS - crown)
decor = group("Decorations"); crown = next(o for c in kinds for o in c.objects if o.name == "Scatter_Round_Leaves").data; low = min(v.co.z for v in crown.vertices)
def rock(x, y, r):
    m = bp.Mesh(); m.lathe([(r * 1.02, -.5), (r, r * .25), (r * .8, r * .62), (r * .42, r * .84), (0, r * .9)], bp.PEBBLE, 10, Matrix.Translation((x, y, floor(x, y))) @ Matrix.Rotation(rg.uniform(0, 6), 4, "Z") @ Matrix.Diagonal((1.35, .95, 1, 1))); m.make("Test_Rock", cream, decor)
for a, r in ((-19, 124), (30, 128), (43, 131), (40, 76), (93, 120), (24, 133)):
    p = spot(a, r); o = bpy.data.objects.new("Bush", crown); decor.objects.link(o); k = rg.uniform(.5, .7); o.scale = (k,) * 3; o.rotation_euler.z = rg.uniform(0, 6); o.location = (p.x * S, p.y * S, floor(p.x, p.y) * S - low * k - .62 * k)
    rock(p.x + 4.2, p.y - 1.5, rg.uniform(.8, 1.4)); rock(p.x + 5.9, p.y - .4, rg.uniform(.5, .8))
m = bp.Mesh()                                  # a 5-stud stand-in player, for scale
m.lathe([(0, 0), (.8, 0), (.95, .3), (1.0, 2.2), (1.05, 3.2), (.8, 3.7), (.45, 3.85), (0, 3.9)], bp.CLAY, 14); m.lathe([(0, 3.7), (.5, 3.75), (.68, 4.1), (.68, 4.6), (.5, 4.92), (0, 5.0)], bp.PLAIN, 14)
o = m.make("Test_Player_5_studs", orange, decor); o.location = Vector((-4.5, -34, .7)) * S

# ---- light, sky, cameras
w = sc.world = bpy.data.worlds.new("Sky"); nt = w.node_tree; nt.nodes.clear(); N = lambda t: nt.nodes.new("ShaderNode" + t); sky, fill, ray, mix, end = N("Background"), N("Background"), N("LightPath"), N("MixShader"), N("OutputWorld")
sky.inputs[0].default_value = bp.lin("6EC6FF"); fill.inputs[0].default_value = (1, 1, 1, 1); fill.inputs[1].default_value = .62
for a, b in ((ray.outputs["Is Camera Ray"], mix.inputs[0]), (fill.outputs[0], mix.inputs[1]), (sky.outputs[0], mix.inputs[2]), (mix.outputs[0], end.inputs[0])): nt.links.new(a, b)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 2.2; sun.data.angle = .2; sun.rotation_euler = (math.radians(48), 0, math.radians(-35)); sc.collection.objects.link(sun)
def cam(name, at, look, fov):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(c); c.location = Vector(at) * S; c.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); c.data.angle = math.radians(fov); c.data.clip_end = 1000; return c
far = spot(72); CAMS = [cam("Cam_Eye", (-17, -58, 6.2), (4, 0, 8.5), 72), cam("Cam_Above", (58, -180, 112), (50, -30, 0), 66), cam("Cam_Eye_Neighbour", (40, -22, 6.2), (far.x, far.y, 4), 75), cam("Cam_Eye_From_Neighbour", (72, -52, 7), (0, 2, 8), 60)]
sc.camera = CAMS[0]; sc.render.engine = "BLENDER_EEVEE"; sc.view_settings.view_transform = "Standard"; sc.render.resolution_x, sc.render.resolution_y = 1700, 1000

# ---- checks and totals
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); count, parts = Counter(), Counter()
for i in dg.object_instances:
    if i.object.type != "MESH": continue
    me = i.object.data; me.calc_loop_triangles(); n = i.object.original.name; k = "test ground, paths, player" if n.startswith(("Ground", "Path", "Ring", "Test_Player")) else "bushes and rocks" if n.startswith(("Bush", "Test_Rock")) else "scatter trees" if n.startswith("Scatter") else "leaves" if n.startswith("Leaf_") else "player trees" if n.startswith(("Tree_", "Filler_", "Cards_")) else "plots"
    count[k] += len(me.loop_triangles); parts[k] += 1
print("SCENE triangles", sum(count.values()), dict(count), "| pieces", sum(parts.values()), dict(parts))
gap = (spot(0) - spot(72)).length - 2 * bp.GRASS; print(f"SCENE grass gap between plots {gap:.1f} | leaf reach {({k: round(v, 1) for k, v in reach.items()})} inside soil {bp.SOIL} | scatter feet buried at least {bury:.2f} | scatter crowns clear of the plots by {clear:.1f}")
assert gap > 0 and bury > 0 and clear > 0 and max(reach.values()) < bp.SOIL
linked = [l.filepath for l in bpy.data.libraries]; assert all(l.startswith("//") for l in linked) and len(linked) == 8, linked; print("SCENE linked from", sorted(linked))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
for c in CAMS: sc.camera = c; sc.render.filepath = os.path.join(HERE, "previews", "scene", c.name[4:].lower() + ".png"); bpy.ops.render.render(write_still=True)
