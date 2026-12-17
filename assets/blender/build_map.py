"""Rebuilds the live Studio map in Map_Compare.blend with the new plaza models, and renders it from the same cameras as the Studio photos.
Run: blender -b --factory-startup --python-exit-code 1 --python assets/blender/build_map.py [-- models]     ("models" renders only the close-ups)
Positions come from assets/blender/map_data/ (read from Studio on 2026-12-16). Models are linked, so changes show up by themselves.
The farmers' bodies, the faces and the sign text are stand-ins: in the game they are Roblox R15 parts, a face and a SurfaceGui."""
import bpy, math, os, sys
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import build_plot as bp, build_plaza as pz
S = bp.S; DATA = os.path.join(HERE, "map_data"); SHOT = os.path.join(HERE, "previews", "compare"); ONLY_MODELS = "models" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; OUT = os.path.join(HERE, "Map_Compare.blend"); bpy.ops.wm.save_as_mainfile(filepath=OUT)
AX = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))          # Roblox x, y, z -> Blender (same as the exporter)
T = Matrix.Translation
def vec(s): return [float(v) for v in s.split(",")]
def frame(v):                                            # x, y, z + rotation vector
    r = Vector(v[3:6]); q = Matrix.Rotation(r.length, 3, r) if r.length > 1e-5 else Matrix.Identity(3)
    return T(AX @ Vector(v[:3])) @ (AX @ q @ AX.transposed()).to_4x4()
def studs(M): M = M.copy(); M.translation *= S; return M
def yaw(deg): return Matrix.Rotation(math.radians(deg), 4, "Z")                      # same direction as Roblox's Y turn
def link(file, names):
    with bpy.data.libraries.load(os.path.join(HERE, file), link=True, relative=True) as (a, b): b.collections = [n for n in a.collections if n.startswith(names)]
    return {c.name: c for c in b.collections}
def group(name): c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
def plain(hexa): return bp.plain("Map_" + hexa, hexa)
def put(src, M, into, tint=None):
    o = bpy.data.objects.new(src.name, src.data); into.objects.link(o); o.matrix_world = M
    if tint: o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = plain(tint)
    if src.modifiers: o.modifiers.new("SmoothCorners", "WEIGHTED_NORMAL").keep_sharp = False
    return o
def place(c, M, into): e = bpy.data.objects.new(c.name, None); e.instance_type = "COLLECTION"; e.instance_collection = c; into.objects.link(e); e.matrix_world = M; return e
def text(s, M, size, into, hexa="3B2F4A", width=None):
    c = bpy.data.curves.new("Preview_Text", "FONT"); c.body = s; c.size = size * S; c.align_x = c.align_y = "CENTER"; c.extrude = .02 * S; c.offset = .03 * S; c.materials.append(plain(hexa)); o = bpy.data.objects.new("Preview_Text", c); into.objects.link(o)
    bpy.context.view_layer.update(); k = min(1, width * S / o.dimensions.x) if width else 1; o.matrix_world = studs(M) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Scale(k, 4); return o


class Shapes:
    """Merges plain parts of one colour into one mesh."""
    def __init__(s): s.by = {}
    def add(s, kind, hexa, size, M):
        V, F = s.by.setdefault(hexa, ([], [])); o = len(V); x, y, z = (v / 2 for v in size)       # size is in Roblox axes: x, y (up), z
        if kind == "Bl": P = [(a * x, b * z, c * y) for c in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; Q = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
        elif kind == "Cy": n = 24 if y > 2 else 12; P = [(a * x, y * math.cos(6.28319 * i / n), y * math.sin(6.28319 * i / n)) for a in (-1, 1) for i in range(n)]; Q = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        else: n, k = 12, 7; r = min(x, y, z); P = [(r * math.sin(math.pi * j / k) * math.cos(6.28319 * i / n), r * math.sin(math.pi * j / k) * math.sin(6.28319 * i / n), -r * math.cos(math.pi * j / k)) for j in range(k + 1) for i in range(n)]; Q = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k) for i in range(n)]
        V += [(M @ Vector(p)) * S for p in P]; F += [tuple(a + o for a in q) for q in Q]
    def make(s, name, into, colours={}):
        for h, (V, F) in s.by.items():
            me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(plain(colours.get(h, h))); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.update(); me.set_sharp_from_angle(angle=.7); into.objects.link(bpy.data.objects.new(f"{name}_{h}", me))


P = link("Plaza.blend", ("Path_", "Plaza_", "Stall_", "Farmer_")); obj = {o.name: o for c in P.values() for o in c.objects}

# ---------------------------------------------------------------- farmers: real body sizes and poses, read from Studio (shop space)
def cf(s): v = vec(s); return T(AX @ Vector(v[:3])) @ (AX @ Matrix((v[3:6], v[6:9], v[9:12])) @ AX.transposed()).to_4x4()
MIRROR = lambda s: ",".join(str(a * b) for a, b in zip(vec(s), (-1, 1, 1, 1, -1, -1, -1, 1, 1, -1, 1, 1)))
WAVE = ("1.311,7.056,6.4,-.423,-.906,0,.906,-.423,0,0,0,1", "1.789,7.526,6.4,-.94,-.342,0,.342,-.94,0,0,0,1", "2.05,8.243,6.4,-.94,-.342,0,.342,-.94,0,0,0,1")
HOLD = ("1.754,6.006,6.172,.99,-.139,0,.114,.811,-.574,.08,.568,.819", "1.833,5.703,5.627,.99,-.07,.121,.114,-.091,-.989,.08,.993,-.082", "1.886,5.773,4.868,.99,-.07,.121,.114,-.091,-.989,.08,.993,-.082")
LIFT = ("1.373,7.037,6.4,-.342,-.94,0,.94,-.342,0,0,0,1", "1.812,7.487,6.4,-.985,-.174,0,.174,-.985,0,0,0,1", "1.944,8.239,6.4,-.985,-.174,0,.174,-.985,0,0,0,1")
HIP = ("1.865,6.397,6.4,.707,-.707,0,.707,.707,0,0,0,1", "1.93,5.885,6.4,.707,.707,0,-.707,.707,0,0,0,1", "1.39,5.345,6.4,.707,.707,0,-.707,.707,0,0,0,1")
HUG = ("1.62,5.904,6.042,.99,.139,0,-.107,.759,-.643,-.089,.637,.766", "1.535,5.596,5.467,.99,.089,-.107,-.107,-.005,-.994,-.089,.996,.005", "1.467,5.6,4.707,.99,.089,-.107,-.107,-.005,-.994,-.089,.996,.005")
left = lambda a: tuple(MIRROR(s) for s in a)
# right arm, left arm, skin (stand-in mixes from the sheet), head tilt, item: position and tilt
FARMER = {"Tree": (WAVE, left(HOLD), "DFC19C", -6, (-1.89, 6.15, 4.5), 0), "Upgrade": (LIFT, left(HIP), "8A5B41", 6, (1.98, 8.3, 6.3), 10),
          "Fertilizer": (HUG, left(HUG), "EBD5B9", 7, (0, 5.45, 4.62), 0), "Robux": (HOLD, left(WAVE), "B5733C", 6, (1.89, 6.1, 4.45), 0)}
def body(part, hexa):
    n = f"Preview_{part}_{hexa}"
    if n in bpy.data.meshes: return bpy.data.meshes[n]
    w, h, d = pz.PART[part]; m = pz.Mesh(); m.block(w, d, h, pz.CREAM, bevel=min(.3, h * .4) if part != "Head" else .36, steps=3); o = m.make(n, plain(hexa), sc.collection, False); me = o.data; bpy.data.objects.remove(o); return me
def farmer(shop, M, into):
    """M: the shop's pivot, in studs."""
    ra, la, skin, tilt, at, lean = FARMER[shop]; acc = pz.SHOPS[shop]; blue = "6EC6FF"
    def bit(part, hexa, F): o = bpy.data.objects.new(f"Preview_{part}", body(part, hexa)); into.objects.link(o); o.matrix_world = studs(M @ F)
    def wear(name, F, tint=None): put(obj[name], studs(M @ F), into, tint)
    p = lambda x, y, z=6.4: T(AX @ Vector((x, y, z)))
    bit("UpperTorso", acc, p(0, 5.644)); bit("LowerTorso", blue, p(0, 4.437)); wear("Farmer_Overalls_UpperTorso", p(0, 5.644)); wear("Farmer_Overalls_LowerTorso", p(0, 4.437))
    for s, x in (("Left", -.575), ("Right", .575)):
        bit("UpperLeg", blue, p(x, 3.723)); bit("LowerLeg", blue, p(x, 2.826)); wear(f"Farmer_Overalls_{s}UpperLeg", p(x, 3.723)); wear(f"Farmer_Overalls_{s}LowerLeg", p(x, 2.826)); wear("Farmer_Boot", p(x, 2.079))
    for arm in (ra, la):
        for part, f in zip(("UpperArm", "LowerArm", "Hand"), arm): bit(part, skin if part == "Hand" else acc, cf(f))
    head = p(0, 7.279) @ Matrix.Rotation(math.radians(-tilt), 4, "Y"); bit("Head", skin, head); wear("Farmer_Hat", head); wear("Farmer_Hat_Band", head, acc)
    for x in (-.27, .27):                                # the face
        if shop == "Upgrade" and x > 0: f = pz.Mesh(); f.tube([(x + .15 * math.cos(a), 0, .05 + .1 * math.sin(a)) for a in (math.pi * k / 6 for k in range(7))], (.035, .035), pz.DARK, 6, up=(0, 1, 0))
        else: f = pz.Mesh(); f.lathe([(.1, 0), (.1, .03), (0, .04)], pz.DARK, 12, T((x, 0, .06)) @ pz.FACE @ Matrix.Scale(1.5, 4, (0, 1, 0)))
        f.lathe([(.11, 0), (.1, .015), (0, .02)], pz.PINK, 12, T((x * 1.65, .03, -.17)) @ pz.FACE); o = f.make("Preview_Face", pz.world_props(), into, False); o.matrix_world = studs(M @ head @ T((0, -.665, 0)))
    f = pz.Mesh(); f.slab([(-.24, -.16), *[(-.24 * math.cos(a), -.16 - .25 * math.sin(a)) for a in (math.pi * k / 8 for k in range(1, 8))], (.24, -.16)], .05, pz.DARK, .015, steps=1); f.slab(bp.box(.34, .07, 0, -.205), .07, pz.CREAM, .015, steps=1); o = f.make("Preview_Face", pz.world_props(), into, False); o.matrix_world = studs(M @ head @ T((0, -.67, 0)))
    wear(f"Farmer_Item_{shop}", p(*at) @ Matrix.Rotation(math.radians(lean), 4, "Y"))
def stall(shop, M, into):
    for o in [*P["Stall_Shared"].objects, *P[f"Stall_{shop}"].objects]: put(o, studs(M), into, pz.SHOPS[shop] if o.name in ("Stall_Feet", "Stall_Awning_Stripes") else None)
    for q in (-1, 1): text(shop + " Shop", M @ (T((0, pz.MID - 1.1 + q * .58, 18.8)) @ yaw(0 if q < 0 else 180)), 2.1, into, width=10.8)


# ---------------------------------------------------------------- light and cameras
w = sc.world = bpy.data.worlds.new("Sky"); nt = w.node_tree; nt.nodes.clear(); N = lambda t: nt.nodes.new("ShaderNode" + t); sky, fill, ray, mix, end = N("Background"), N("Background"), N("LightPath"), N("MixShader"), N("OutputWorld")
sky.inputs[0].default_value = bp.lin("6EC6FF"); fill.inputs[0].default_value = (1, 1, 1, 1); fill.inputs[1].default_value = .6
for a, b in ((ray.outputs["Is Camera Ray"], mix.inputs[0]), (fill.outputs[0], mix.inputs[1]), (sky.outputs[0], mix.inputs[2]), (mix.outputs[0], end.inputs[0])): nt.links.new(a, b)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 1.9; sun.data.angle = .12; sc.collection.objects.link(sun)
sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 32; sc.view_settings.view_transform = "Standard"; sc.render.resolution_x, sc.render.resolution_y = 1452, 852
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = "VERTICAL"; cam.data.clip_end = 2000
def shoot(name, at, look, fov=70, light=(.26, .11, .96)):
    sun.rotation_euler = Vector(light).to_track_quat("Z", "Y").to_euler(); cam.location = Vector(at) * S; cam.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); cam.data.angle_y = math.radians(fov)
    sc.render.filepath = os.path.join(SHOT, name + ".png"); bpy.ops.render.render(write_still=True)
os.makedirs(SHOT, exist_ok=True)

if ONLY_MODELS:
    show = group("Showroom"); side = (-.5, -.7, .9)
    for i, s in enumerate(pz.SHOPS): M = T(((i - 1.5) * 24, 0, 0)); stall(s, M, show); farmer(s, M @ T((0, 0, 1.0)), show); farmer(s, T(((i - 1.5) * 7, -200 - 6.4, -1.9)), show)
    place(P["Plaza_Fountain"], T((0, 300 * S, 0)), show)
    for k in range(3): place(P["Path_Ring"], T((300 * S, 0, 0)) @ yaw(21 * k - 31.5), show)
    place(P["Plaza_Floor"], T((300 * S, 0, 0)), show); [place(P["Path_Plot"], T((300 * S, 0, 0)) @ yaw(72 * k), show) for k in range(5)]; [place(P["Plaza_Edge"], T((300 * S, 0, 0)) @ yaw(36 * k), show) for k in range(10)]
    floor = Shapes(); floor.add("Bl", "4FBF3A", (240, 1, 240), T((300, 0, .5))); floor.make("Floor", show)
    shoot("model_stalls", (-14, -74, 22), (0, 4, 11), 42, side); shoot("model_stall_close", (-50, -27, 13), (-36, 4, 10.5), 52, side); shoot("model_stall_back", (40, 45, 22), (24, 4, 10), 45, side)
    shoot("model_farmers", (0, -226, 5.2), (0, -200, 3.7), 30, side); shoot("model_farmers_back", (4, -176, 6), (0, -200, 3.6), 30, (.5, .7, .9))
    shoot("model_fountain", (-12, 268, 21), (0, 300, 8), 40, side); shoot("model_paths", (300, -118, 48), (300, -45, 0), 55, side); shoot("model_path_close", (262, -62, 14), (285, -50, 0), 60, side); sys.exit()

# ---------------------------------------------------------------- the map
new = group("New_Models"); shared = T((0, 0, 0))
for k in range(5):
    place(P["Path_Plot"], yaw(72 * k), new)              # the model is Plot5's path; the other four are the same, turned
    for q in range(2): place(P["Path_Ring"], yaw(-180 + 72 * k + 15 + 21 * q), new)
for k in range(10): place(P["Plaza_Edge"], yaw(36 * k), new)
place(P["Plaza_Floor"], Matrix(), new); place(P["Plaza_Fountain"], T((0, 0, pz.PLAZA_TOP * S)), new)
SPOT = {"Tree": (22.83, -7.42, 108), "Upgrade": (14.11, 19.42, 36), "Fertilizer": (-14.11, 19.42, -36), "Robux": (-22.83, -7.42, -108)}
for s, (x, z, ry) in SPOT.items(): M = T((-x, z, 0)) @ yaw(ry); stall(s, M @ T((0, 0, pz.PLAZA_TOP)), new); farmer(s, M @ T((0, 0, 2.8)), new)
plots = group("Plots"); L = link("Plot.blend", ("Plot_Base", "Plot_Fence", "Plot_Sign")); trees = link("Trees.blend", ("Tree_Sapling", "Tree_GrandElder"))
def tree(stage, M, k): c = trees["Tree_" + stage]; place(c, studs(M) @ Matrix.Scale(k, 4) @ Matrix.Translation(-next(o for o in c.objects if o.name == "Tree_" + stage).location), plots)
CAPS = {1: (58.78, -80.9, 144, "FFD93D"), 2: (95.11, 30.9, 72, "FF8FC7"), 3: (0, 100, 0, "FF9F45"), 4: (-95.11, 30.9, -72, "A56BFF"), 5: (-58.78, -80.9, -144, "6EC6FF")}
for i, (x, z, ry, cap) in CAPS.items():
    M = T((-x, z, .45)) @ yaw(ry)
    for n in ("Plot_Base", "Plot_Fence", "Plot_Sign"):
        for o in L[n].objects:
            if o.type == "MESH": put(o, studs(M) @ Matrix.LocRotScale(o.location, o.rotation_euler, None), plots, cap if "Cap" in o.name else None)
    f = next(o for o in L["Plot_Sign"].objects if o.name == "Plot_Sign_Face").location / S; text(f"Plot {i}", M @ T(f + Vector((0, -.3, .55))), 1.5, plots); text("Free plot!", M @ T(f + Vector((0, -.3, -.8))), 1.2, plots, "FF9F45"); tree("Sapling", M @ T((0, 0, 1.9)), 1.5)
old = group("From_Studio"); forest = group("Forest"); kinds = link("Scatter_Trees.blend", ("Scatter_",)); shapes = Shapes(); seen = 0
for line in open(os.path.join(DATA, "map_parts.txt")):
    p = line.strip().split("|")
    if p[0] in ("GROUND", "MOUND", "PROP"): shapes.add(p[1], p[2], vec(p[3]), frame(vec(p[4])))
    elif p[0] == "MESH" and p[1].endswith("_Wood"): place(kinds[p[1][:-5]], studs(frame(vec(p[4]))) @ Matrix.Scale(float(p[3]), 4), forest); seen += 1
    elif p[0] == "MESH" and p[1].startswith("Tree_"): tree(p[1][5:], frame(vec(p[4])), float(p[3]))
for line in open(os.path.join(DATA, "flowers.txt")):
    p = line.strip().split("|")
    if p[0] == "F": c = vec(p[2]); M = T(AX @ Vector(c)); shapes.add("Cy", p[1], (.35, 1.6, 1.6), M @ Matrix.Rotation(math.pi / 2, 4, "Y")); shapes.add("Ba", "ff9f45" if p[1] == "ffd93d" else "ffd93d", (.7, .7, .7), M @ T((0, 0, .2))); shapes.add("Bl", "4fbf3a", (.3, 1.6, .3), M @ T((0, 0, -.8)))
shapes.add("Cy", "ff8fc7", (.4, 12, 12), T((14, -22, 2.0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")); shapes.make("Parts", old, {"348e40": "3DB558"})      # floor colour as it looks in Studio's light
# 'n' in the file: no hill there
rows = [[float(v) if v != "n" else -9 for v in l.strip().split("|")[2].split(",")] for l in open(os.path.join(DATA, "terrain.txt"))]; n = len(rows); V = [(-(-560 + 10 * i) * S, (-560 + 10 * j) * S, rows[i][j] * S) for i in range(n) for j in range(n)]
me = bpy.data.meshes.new("Hills"); me.from_pydata(V, [], [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]); hill = plain("4CBB57"); next(n for n in hill.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Roughness"].default_value = 1; me.materials.append(hill); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); old.objects.link(bpy.data.objects.new("Hills", me))
if me.polygons[0].normal.z < 0: me.flip_normals()
assert seen > 300, seen
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); total = fresh = 0
names = tuple(o.name for c in P.values() for o in c.objects)
for i in dg.object_instances:
    if i.object.type == "MESH" and i.object.original.name.split(".")[0] in names: d = i.object.data; d.calc_loop_triangles(); fresh += len(d.loop_triangles)
print("MAP trees", seen, "| triangles in the new models", fresh)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
shoot("after_top", (0, 1, 330), (0, 0, 0)); shoot("after_overview", (0, -190, 110), (0, 0, 0)); shoot("after_plaza", (0, -62, 28), (0, 0, 8))
