# +1 Leaf bare tree generator: the same tree at 5 growth stages.
# Run inside Blender: exec(open(r"d:/Roblox Rojo game code/assets/Trees/tree_gen.py").read())
# Blender units = metres. FBX export is scaled x3 (option A) so 1 m -> 3 studs.
import bpy, bmesh, math, random, os, json
from mathutils import Vector, Matrix, noise

OUT = r"d:/Roblox Rojo game code/assets/Trees"
EXPORT_SCALE = 3.0
BROWN = "#B5733C"
CRACK = "#3B2F4A"

# limbs = main limbs including the central leader. forks = children per fork, per level.
STAGES = [
    dict(name="Sapling",    H=1.5, r0=0.065, limbs=3, forks=[2],       trunk=0.50, crownW=0.45, gnarl=0.00, bend=0.04, flare=3, spots=10, tris=1200, cls="tree",  x=0.0),
    dict(name="Sprigling",  H=2.5, r0=0.14, limbs=4, forks=[2],       trunk=0.46, crownW=0.80, gnarl=0.02, bend=0.02, flare=4, spots=20, tris=1600, cls="tree", x=2.2),
    dict(name="Youngwood",  H=3.5, r0=0.25, limbs=5, forks=[2, 2],    trunk=0.42, crownW=1.25, gnarl=0.04, bend=0.0,  flare=4, spots=35, tris=2000, cls="tree", x=5.2),
    dict(name="Oakheart",   H=4.5, r0=0.38, limbs=6, forks=[2, 2],    trunk=0.40, crownW=1.75, gnarl=0.06, bend=0.0,  flare=5, spots=50, tris=3200, cls="tree", x=9.4),
    dict(name="GrandElder", H=6.0, r0=0.58, limbs=7, forks=[3, 2],    trunk=0.37, crownW=2.60, gnarl=0.10, bend=0.0,  flare=6, spots=70, tris=4800, cls="tree", x=15.2),
]


for _S in STAGES: _S["tip"] = max(0.026, _S["r0"] * 0.15)


def hexlin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c) + (1.0,)


def rng_for(*path):
    return random.Random("|".join(str(p) for p in path))


class Skel:
    def __init__(self):
        self.p, self.r, self.e, self.tips, self.along = [], [], [], [], []

    def add(self, p, r, parent=None):
        self.p.append(Vector(p)); self.r.append(r); i = len(self.p) - 1
        if parent is not None: self.e.append((parent, i))
        return i


def ray_ellipsoid(p, d, c, rw, rh):
    # distance along d from p (inside) to ellipsoid surface
    s = Vector((1 / rw, 1 / rw, 1 / rh))
    P = Vector(((p - c).x * s.x, (p - c).y * s.y, (p - c).z * s.z)); D = Vector((d.x * s.x, d.y * s.y, d.z * s.z))
    a = D.dot(D); b = 2 * P.dot(D); cc = P.dot(P) - 1
    disc = b * b - 4 * a * cc
    if disc < 0: return 0.0
    return max(0.0, (-b + math.sqrt(disc)) / (2 * a))


def grow_branch(S, sk, start_i, d, length, r0, r1, level, path, crown):
    rng = rng_for("b", *path)
    c, rw, rh = crown
    nseg = 3 if level >= 2 else 4
    pos = sk.p[start_i].copy(); prev = start_i; d = d.normalized()
    seg = length / nseg
    for k in range(1, nseg + 1):
        t = k / nseg
        # gentle upward curl plus gnarl wobble (stable per branch)
        wob = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.3)))
        d = (d + Vector((0, 0, 0.10)) + wob * (0.12 + S["gnarl"] * 2.5)).normalized()
        pos = pos + d * seg
        r = r0 + (r1 - r0) * t
        prev = sk.add(pos, r, prev)
        if level >= 1 and 0.3 < t < 0.95: sk.along.append(pos.copy())
    if level < len(S["forks"]):
        n = S["forks"][level]
        side = Vector((0, 0, 1)).cross(d)
        if side.length < 1e-4: side = Vector((1, 0, 0))
        side.normalize(); up2 = d.cross(side).normalized()
        phase = rng.uniform(0, math.tau)
        for j in range(n):
            ang = phase + j * math.tau / n
            spread = math.radians(rng.uniform(28, 40))
            cd = (d * math.cos(spread) + (side * math.cos(ang) + up2 * math.sin(ang)) * math.sin(spread))
            out = Vector((pos.x, pos.y, 0))
            if out.length > 1e-4: cd += out.normalized() * 0.25
            cd += Vector((0, 0, 0.15)); cd.normalize()
            room = ray_ellipsoid(pos, cd, c, rw, rh)
            L = max(length * 0.35, min(length * 0.85, room * 0.92))
            cr0 = r1 * 0.92; cr1 = max(S["tip"], cr0 * (0.6 if level + 1 == len(S["forks"]) else 0.7))
            grow_branch(S, sk, prev, cd, L, cr0, cr1, level + 1, path + (j,), crown)
    else:
        sk.tips.append((pos.copy(), d.copy()))


def build_skeleton(S):
    H, r0 = S["H"], S["r0"]
    S["tip"] = max(0.026, r0 * 0.15)
    sk = Skel()
    Ht = S["trunk"] * H
    zc = Ht + (H - Ht) * 0.45
    crown = (Vector((0, 0, zc)), S["crownW"], (H - Ht) * 0.58 + 0.02)
    # trunk: fat base, gentle taper, sapling S-bend
    base = sk.add((0, 0, -r0 * 0.3), r0 * 1.2)
    tn = 5; prev = base; trunk_nodes = []
    for k in range(1, tn + 1):
        t = k / tn
        x = S["bend"] * H * math.sin(math.pi * t * 1.2)
        g = S["gnarl"] * H * 0.15
        p = Vector((x + g * math.sin(t * 5.1), g * math.cos(t * 3.7) * 0.6, r0 * 0.35 + (Ht - r0 * 0.35) * t))
        prev = sk.add(p, r0 * (1.0 - 0.32 * t), prev); trunk_nodes.append(prev)
    # root flares
    for f in range(S["flare"]):
        rng = rng_for("root", f)
        a = f * math.tau / S["flare"] + rng.uniform(-0.12, 0.12)
        dr = Vector((math.cos(a), math.sin(a), 0))
        reach = r0 * rng.uniform(1.5, 1.9)
        m = sk.add(dr * reach * 0.55 + Vector((0, 0, r0 * 0.15)), r0 * 0.6, base)
        sk.add(dr * reach + Vector((0, 0, r0 * 0.1)), r0 * 0.34, m)
    # main limbs: leader from the top, side limbs from the upper trunk
    top = trunk_nodes[-1]; rtop = sk.r[top]
    for i in range(S["limbs"]):
        rng = rng_for("limb", i)
        if i == 0:
            d = Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 1)); attach = top
        else:
            az = math.radians(i * 137.5 + 20)
            tilt = math.radians(38 + 14 * ((i * 3) % 4) / 3)
            d = Vector((math.cos(az) * math.sin(tilt), math.sin(az) * math.sin(tilt), math.cos(tilt)))
            attach = trunk_nodes[-1] if i % 2 else trunk_nodes[-2]
        p = sk.p[attach]
        room = ray_ellipsoid(p, d.normalized(), *crown)
        L = room * (0.55 if len(S["forks"]) > 1 else 0.75)
        lr0 = rtop * (0.9 if i == 0 else 0.78); lr1 = lr0 * 0.7
        grow_branch(S, sk, attach, d, L, lr0, lr1, 0, (i,), crown)
    return sk


def skeleton_object(S, sk, coll):
    """Blockout: a cone per skeleton edge and a sphere per node (primitives, fused later)."""
    bm = bmesh.new()
    def nsides(r): return 16 if r > 0.15 else (12 if r > 0.05 else 8)
    for i, p in enumerate(sk.p):
        r = sk.r[i]; n = nsides(r)
        bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(6, n // 2), radius=r,
                                  matrix=Matrix.Translation(p))
    for a, b in sk.e:
        pa, pb = sk.p[a], sk.p[b]; d = pb - pa
        if d.length < 1e-5: continue
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        m = Matrix.Translation((pa + pb) / 2) @ rot
        bmesh.ops.create_cone(bm, cap_ends=True, segments=nsides(max(sk.r[a], sk.r[b])),
                              radius1=sk.r[a], radius2=sk.r[b], depth=d.length, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"Tree_{S['name']}_Blockout")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f"Tree_{S['name']}_Blockout", me)
    coll.objects.link(ob)
    return ob


def refine(S, blk, coll):
    """Fuse the blockout into one watertight shell (voxel remesh), smooth it, flatten the base."""
    me = blk.data.copy(); me.name = f"Tree_{S['name']}_High"
    ob = bpy.data.objects.new(f"Tree_{S['name']}_High", me); coll.objects.link(ob)
    ob.location = blk.location
    vs = S["tip"] * 0.55
    rm = ob.modifiers.new("Remesh", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = vs; rm.adaptivity = 0
    sm = ob.modifiers.new("Smooth", "LAPLACIANSMOOTH"); sm.iterations = 6; sm.lambda_factor = 0.6
    sm.use_volume_preserve = True
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); old = ob.data; ob.data = new; bpy.data.meshes.remove(old); new.name = ob.name
    bm = bmesh.new(); bm.from_mesh(new)
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0),
                                 plane_no=(0, 0, 1), clear_inner=True)
    cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if cut:
        f = bmesh.ops.edgeloop_fill(bm, edges=cut) if False else bmesh.ops.holes_fill(bm, edges=cut, sides=0)
        bmesh.ops.triangulate(bm, faces=f["faces"])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(new); bm.free()
    for p in new.polygons: p.use_smooth = True
    return ob


def get_coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c


def build_blockouts(names=None):
    out = {}
    for S in STAGES:
        if names and S["name"] not in names: continue
        name = f"Tree_{S['name']}"
        coll = get_coll(name)
        for o in list(coll.objects): bpy.data.objects.remove(o, do_unlink=True)
        sk = build_skeleton(S)
        ob = skeleton_object(S, sk, coll)
        ob.location.x = S["x"]
        S["_sk"] = sk
        hi = refine(S, ob, coll)
        ob.hide_set(True); ob.hide_render = True
        out[S["name"]] = dict(tips=len(sk.tips), high_tris=sum(len(f.vertices) - 2 for f in hi.data.polygons))
    return out


# ------------------------------------------------------------------ refine -> low poly, atlas, bake
LF_DIR = r"d:/Roblox Rojo game code/LihFolk Vault V2/skills/roblox-blender-modeling/scripts"
ATLAS = 1024


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def repair(ob, rounds=8):
    """Collapse decimation folds (flipped faces) and self-intersecting faces until the gate checks are clean."""
    L = lf(); me = ob.data; fixed = 0
    for _ in range(rounds):
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bad = set()
        for f in bm.faces:
            nb = [h for e in f.edges for h in e.link_faces if h is not f]
            if (len(nb) >= 2 and all(f.normal.dot(h.normal) < -0.3 for h in nb)) or f.calc_area() < 1e-9:
                bad.add(f.index)
        bm.to_mesh(me); bm.free()
        si = L.self_intersections(ob, max_examples=50)
        for pair in si.get("examples", []):
            for fi in (pair if isinstance(pair, (list, tuple)) else [pair]):
                if isinstance(fi, int): bad.add(fi)
        if not bad: break
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        faces = [bm.faces[i] for i in bad if i < len(bm.faces)]
        vs = {v for f in faces for v in f.verts}
        vs |= {e.other_vert(v) for v in list(vs) for e in v.link_edges}   # 1-ring, topology untouched
        for _k in range(4):
            new = {v: sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in vs}
            for v, c in new.items(): v.co = v.co.lerp(c, 0.7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free(); fixed += len(bad)
    merge_degenerate(ob)
    return fixed


def merge_degenerate(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_edges], context="VERTS")
    bm.to_mesh(ob.data); bm.free()


def make_low(S):
    hi = bpy.data.objects[f"Tree_{S['name']}_High"]
    coll = bpy.data.collections[f"Tree_{S['name']}"]
    old = bpy.data.objects.get(f"Tree_{S['name']}")
    if old: bpy.data.objects.remove(old, do_unlink=True)
    me = hi.data.copy(); ob = bpy.data.objects.new(f"Tree_{S['name']}", me); coll.objects.link(ob)
    ob.location = hi.location
    dm = ob.modifiers.new("Decimate", "DECIMATE"); dm.ratio = min(1.0, S["tris"] / max(1, tri_count(hi)))
    tm = ob.modifiers.new("Tri", "TRIANGULATE")
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); o2 = ob.data; ob.data = new; bpy.data.meshes.remove(o2); new.name = ob.name
    S["_repaired"] = repair(ob)
    for p in new.polygons: p.use_smooth = True
    while new.uv_layers: new.uv_layers.remove(new.uv_layers[0])
    new.uv_layers.new(name="UVMap")
    return ob


def atlas_uvs(lows):
    bpy.ops.object.select_all(action="DESELECT")
    for o in lows: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = lows[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")


def _nodes(mat):
    mat.use_nodes = True; nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    return nt, nt.nodes, nt.links


def proc_bark():
    """Procedural stylised bark (high-poly bake source): brown plates, dark purple cracks, cracks recessed."""
    m = bpy.data.materials.get("TreeBark_Procedural") or bpy.data.materials.new("TreeBark_Procedural")
    nt, N, L = _nodes(m)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.4, 1.4, 0.45)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5
    mx = N.new("ShaderNodeMix"); mx.data_type = "VECTOR"; mx.inputs["Factor"].default_value = 0.12
    L.new(mp.outputs["Vector"], mx.inputs[4]); L.new(nz.outputs["Color"], mx.inputs[5])
    vo = N.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 1.3
    L.new(mx.outputs[1], vo.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.085
    mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
    L.new(vo.outputs["Distance"], mr.inputs["Value"])
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"
    col.inputs[6].default_value = hexlin(BROWN); col.inputs[7].default_value = hexlin(CRACK)
    L.new(mr.outputs["Result"], col.inputs["Factor"])
    bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.7; bu.invert = True
    bu.inputs["Distance"].default_value = 0.02
    L.new(mr.outputs["Result"], bu.inputs["Height"])
    bs = N.new("ShaderNodeBsdfPrincipled"); bs.inputs["Roughness"].default_value = 0.9
    L.new(col.outputs[2], bs.inputs["Base Color"]); L.new(bu.outputs["Normal"], bs.inputs["Normal"])
    out = N.new("ShaderNodeOutputMaterial"); L.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return m


def baked_bark(imgs, name="TreeBark"):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, N, L = _nodes(m)
    tc = N.new("ShaderNodeTexImage"); tc.image = imgs["Color"]
    tn = N.new("ShaderNodeTexImage"); tn.image = imgs["Normal"]
    nm = N.new("ShaderNodeNormalMap")
    bs = N.new("ShaderNodeBsdfPrincipled"); bs.inputs["Roughness"].default_value = 0.9
    L.new(tc.outputs["Color"], bs.inputs["Base Color"]); L.new(tn.outputs["Color"], nm.inputs["Color"])
    L.new(nm.outputs["Normal"], bs.inputs["Normal"])
    out = N.new("ShaderNodeOutputMaterial"); L.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return m, (tc, tn)


def bake_all(lows):
    sc = bpy.context.scene
    prev_engine = sc.render.engine
    sc.render.engine = "CYCLES"; sc.cycles.samples = 4; sc.cycles.device = "CPU"
    proc = proc_bark()
    mapn = next(n for n in proc.node_tree.nodes if n.type == "MAPPING")
    bk = sc.render.bake
    bk.use_selected_to_active = True; bk.margin = 8; bk.use_clear = False
    paths = {}
    for lo in lows:
        S = next(s for s in STAGES if f"Tree_{s['name']}" == lo.name)
        tag = f"Tree_{S['name']}_Bark"
        imgs = {}
        for k, cs in (("Color", "sRGB"), ("Normal", "Non-Color")):
            im = bpy.data.images.get(f"{tag}_{k}")
            if im: bpy.data.images.remove(im)
            im = bpy.data.images.new(f"{tag}_{k}", ATLAS, ATLAS, alpha=False)
            im.colorspace_settings.name = cs
            im.generated_color = (0.5, 0.5, 1, 1) if k == "Normal" else (0.71, 0.451, 0.235, 1)
            imgs[k] = im
        mat, (tc, tn) = baked_bark(imgs, tag)
        lo.data.materials.clear(); lo.data.materials.append(mat)
        kk = min(4.0, max(0.4, 0.25 / S["r0"]))          # crack size follows tree size
        mapn.inputs["Scale"].default_value = (1.4 * kk, 1.4 * kk, 0.45 * kk)
        for k, node in (("Color", tc), ("Normal", tn)):
            mat.node_tree.nodes.active = node
            hi = bpy.data.objects[f"Tree_{S['name']}_High"]
            hi.hide_set(False); hi.hide_render = False
            hi.data.materials.clear(); hi.data.materials.append(proc)
            bk.cage_extrusion = S["tip"] * 0.8; bk.max_ray_distance = S["tip"] * 4
            bpy.ops.object.select_all(action="DESELECT")
            hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
            if k == "Color":
                bk.use_pass_direct = False; bk.use_pass_indirect = False; bk.use_pass_color = True
                bpy.ops.object.bake(type="DIFFUSE")
            else:
                bk.normal_space = "TANGENT"
                bpy.ops.object.bake(type="NORMAL")
            hi.hide_set(True)
        for k, im in imgs.items():
            im.filepath_raw = os.path.join(OUT, f"{im.name}.png"); im.file_format = "PNG"; im.save()
            paths[im.name] = im.filepath_raw
    sc.render.engine = prev_engine
    return paths


# ------------------------------------------------------------------ leaf spots
def leaf_spots(S, lo):
    for c in list(lo.children):
        if c.type == "EMPTY": bpy.data.objects.remove(c, do_unlink=True)
    sk = build_skeleton(S)
    tips = [(p + d * S["tip"] * 0.8) for p, d in sk.tips]
    along = list(sk.along)
    n = S["spots"]; chosen = []
    def fps(pool, k):
        pool = list(pool)
        if not pool or k <= 0: return
        if not chosen:
            pool.sort(key=lambda p: -p.z); chosen.append(pool.pop(0)); k -= 1
        while pool and k > 0:
            best = max(pool, key=lambda p: min((p - c).length for c in chosen))
            pool.remove(best); chosen.append(best); k -= 1
    fps(tips, min(n, len(tips)))
    fps(along, n - len(chosen))
    chosen.sort(key=lambda p: (-p.z, math.atan2(p.y, p.x)))
    spots = []
    for i, p in enumerate(chosen, 1):
        e = bpy.data.objects.new(f"LeafSpot_{i:02d}_{S['name']}", None)
        e.empty_display_type = "SPHERE"; e.empty_display_size = 0.06 * S["H"] / 3
        lo.users_collection[0].objects.link(e)
        e.parent = lo; e.location = p
        spots.append([round(v * EXPORT_SCALE, 3) for v in (p.x, p.z, -p.y)])
    with open(os.path.join(OUT, f"Tree_{S['name']}_LeafSpots.json"), "w") as f:
        json.dump({"tree": f"Tree_{S['name']}", "units": "studs, Roblox axes (x, y up, z), relative to tree base",
                   "spots": spots}, f, indent=1)
    return len(spots)


# ------------------------------------------------------------------ gate + export
def lf():
    import sys, importlib
    if LF_DIR not in sys.path: sys.path.append(LF_DIR)
    import lihfolk_bpy; importlib.reload(lihfolk_bpy); return lihfolk_bpy


def gate_tree(S):
    L = lf(); lo = bpy.data.objects[f"Tree_{S['name']}"]
    loc = lo.location.copy(); lo.location = (0, 0, 0)
    ok, fails, rep = L.gate(lo, S["cls"])
    lo.location = loc
    keep = {k: rep.get(k) for k in ("tris", "dimensions", "non_manifold_edges", "boundary_edges", "ngons",
                                     "uv_out_of_0_1", "materials", "texel_px_per_stud") if k in rep}
    return dict(passed=ok, fails=fails, **keep)


def export_tree(S):
    lo = bpy.data.objects[f"Tree_{S['name']}"]
    loc = lo.location.copy(); lo.location = (0, 0, 0)
    kids = [c for c in lo.children if c.type == "EMPTY"]
    oldnames = [c.name for c in kids]
    for c in kids: c.name = c.name.rsplit("_", 1)[0]          # LeafSpot_01_Sapling -> LeafSpot_01
    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    for c in kids: c.select_set(True)
    bpy.context.view_layer.objects.active = lo
    path = os.path.join(OUT, f"Tree_{S['name']}.fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
        global_scale=EXPORT_SCALE, apply_scale_options="FBX_SCALE_UNITS", axis_forward="Z", axis_up="Y",
        add_leaf_bones=False, bake_anim=False, path_mode="COPY", embed_textures=True, use_mesh_modifiers=True)
    for c, n in zip(kids, oldnames): c.name = n
    lo.location = loc
    return path


# ------------------------------------------------------------------ preview renders (Eevee, sky blue, soft daylight)
REN = os.path.join(OUT, "renders")


def setup_render():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    w = bpy.data.worlds.get("TreePreviewWorld") or bpy.data.worlds.new("TreePreviewWorld")
    w.use_nodes = True; nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    sky = hexlin("#6EC6FF")
    b1 = nt.nodes.new("ShaderNodeBackground"); b1.inputs[0].default_value = sky; b1.inputs[1].default_value = 1.0
    b2 = nt.nodes.new("ShaderNodeBackground"); b2.inputs[0].default_value = (0.85, 0.92, 1.0, 1); b2.inputs[1].default_value = 0.45
    lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMixShader")
    wo = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(b2.outputs[0], mx.inputs[1])
    nt.links.new(b1.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], wo.inputs[0])
    sc.world = w
    sun = bpy.data.objects.get("TreePreview_Sun")
    if not sun:
        sun = bpy.data.objects.new("TreePreview_Sun", bpy.data.lights.new("TreePreview_Sun", "SUN"))
        sc.collection.objects.link(sun)
    sun.data.energy = 3.2; sun.data.angle = math.radians(12); sun.data.color = (1.0, 0.97, 0.9)
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    cam = bpy.data.objects.get("TreePreview_Cam")
    if not cam:
        cam = bpy.data.objects.new("TreePreview_Cam", bpy.data.cameras.new("TreePreview_Cam"))
        sc.collection.objects.link(cam)
    cam.data.lens = 50
    sc.camera = cam
    os.makedirs(REN, exist_ok=True)
    return cam


def _frame(cam, obs, view, pad=1.15):
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = (mn + mx) / 2; rad = (mx - mn).length / 2
    d = Vector(VIEWS[view] if isinstance(view, str) else view).normalized()
    cam.location = ctr + d * rad * 2.6 * pad
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()


def render(obs, name, view, size=(900, 900)):
    sc = bpy.context.scene; cam = setup_render()
    show = set(obs) | {c for o in obs for c in o.children}
    hidden = []
    for o in sc.objects:
        if o.type in {"MESH", "CURVE", "EMPTY"} and o not in show and not o.hide_render:
            o.hide_render = True; hidden.append(o)
    for o in obs: o.hide_render = False
    sc.render.resolution_x, sc.render.resolution_y = size
    _frame(cam, obs, view)
    sc.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)
    for o in hidden: o.hide_render = False
    return sc.render.filepath


VIEWS = {"front": (0, -1, 0.12), "threequarter": (0.75, -1, 0.45)}
