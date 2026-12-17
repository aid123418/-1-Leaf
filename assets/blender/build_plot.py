"""Builds Plot.blend: Plot_Base, Plot_Fence and Plot_Sign. Sizes below are in studs (3 studs = 1 m in the file).
Run: blender -b --factory-startup --python-exit-code 1 --python assets/blender/build_plot.py [-- OUT.blend]
The front of the plot is -Y, the side that faces the plaza."""
import bpy, bmesh, math, os, random, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[-1] if sys.argv[-1].endswith(".blend") and "--" in sys.argv else os.path.join(HERE, "Plot.blend")
S = 1 / 3
GRASS, YELLOW, LIP, SOIL = 28.0, 18.5, 17.0, 15.0      # outer radii
Z_GRASS, Z_YELLOW, Z_LIP, Z_SOIL = 1.0, 1.5, 2.2, 1.9  # top heights
RING, SEGMENTS = 26.4, 15
# Angles from the front (-Y), + towards +X. The plaza path (12 wide) crosses the fence 1.8 studs towards -X,
# measured in the map, so the entrance is moved 4 degrees that way.
GATE, SIGN_FAR = -20.0, 36.2
SIGN_W = 11.25                                         # between the two sign posts
SIDE_GATES = (2, 3, 12, 13)                            # segments left out where the ring path (10 wide, 82 degrees left and right) arrives
STEP = (360 - SIGN_FAR + GATE) / SEGMENTS
TILE = 15.0                                            # the soil texture covers 15 x 15 studs
# swatches in Plot_Props_*.png, in studs on a 16 x 16 sheet: x, y, width, height
WOOD, CREAM, YEL, LEAF, SIDE, CLAY, PEBBLE, PLAIN = (0, 0, 8, 16), (8, 8, 4, 8), (12, 12, 4, 4), (12, 8, 4, 4), (8, 4, 4, 4), (12, 4, 4, 4), (8, 0, 4, 4), (12, 0, 4, 4)
PINK = "FF8FC7"


def ring(a, r=RING): a = math.radians(a); return Vector((r * math.sin(a), -r * math.cos(a), 0))
def wave(x): return .22 * math.sin(2 * math.pi * x * 2 / TILE + .6) + .13 * math.sin(2 * math.pi * x * 5 / TILE + 2)
def lin(h): return [((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)] + [1]


def textured(name, bump=1.0):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .9
    for f in ("Color", "Normal"):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "..", "textures", f"{name}_{f}.png")); t.image.pack()
        if f == "Color": nt.links.new(t.outputs[0], b.inputs["Base Color"]); continue
        t.image.colorspace_settings.name = "Non-Color"; n = nt.nodes.new("ShaderNodeNormalMap"); n.inputs[0].default_value = bump
        nt.links.new(t.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs["Normal"])
    return m


def plain(name, hexa):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = lin(hexa); b.inputs["Roughness"].default_value = .45
    return m


class Mesh:
    """Collects shapes (studs) with UVs, then makes one smooth object."""
    def __init__(s): s.V, s.F, s.U = [], [], []

    def add(s, V, F, uv, M=Matrix()):
        o = len(s.V); s.V += [M @ Vector(v) for v in V]; s.F += [tuple(i + o for i in f) for f in F]; s.U += uv

    def lathe(s, prof, sw, n=20, M=Matrix(), turn=0):
        """Spins (radius, z) points, bottom to top. Wood wraps in studs; a swatch runs bottom to top."""
        V, F, U, rows = [], [], [], []
        for r, z in prof:
            if r < 1e-6: rows.append([len(V)] * n); V.append((0, 0, z))
            else: rows.append(list(range(len(V), len(V) + n))); V += [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
        d = [0]
        for a, b in zip(prof, prof[1:]): d.append(d[-1] + math.dist(a, b))
        R = max(r for r, _ in prof)
        assert sw is not WOOD or turn + 2 * math.pi * R < 7.95, "wood runs off its side of the texture"
        def uv(i, j):
            if sw is WOOD: return ((turn + i / n * 2 * math.pi * R) / 16, (.4 + d[j]) / 16)
            t = abs(2 * i / n - 1); return ((sw[0] + .3 + t * (sw[2] - .6)) / 16, (sw[1] + .2 + d[j] / d[-1] * (sw[3] - .4)) / 16)
        for j in range(len(prof) - 1):
            for i in range(n):
                k = (i + 1) % n; q = [(rows[j][i], uv(i, j)), (rows[j][k], uv(i + 1, j)), (rows[j + 1][k], uv(i + 1, j + 1)), (rows[j + 1][i], uv(i, j + 1))]
                seen, f = set(), []
                for v, t in q:
                    if v not in seen: seen.add(v); f.append((v, t))
                if len(f) > 2: F.append(tuple(v for v, _ in f)); U += [t for _, t in f]
        s.add(V, F, U, M)

    def slab(s, pts, t, sw, bevel=.12, M=Matrix(), grain="z", seed=0, steps=2, tube=False):
        """An outline in x/z, t thick along y, with rounded edges. tube: a rail whose ends are hidden, so they are left out."""
        bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, -t / 2, z)) for x, z in pts])
        for v in bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]:
            if isinstance(v, bmesh.types.BMVert): v.co.y = t / 2
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        rim = [e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6]
        if len(pts) == 4: rim = list(bm.edges)
        if tube: rim = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 1e-6]
        bmesh.ops.bevel(bm, geom=rim, offset=bevel, segments=steps, profile=.5, affect="EDGES"); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if tube: bmesh.ops.delete(bm, geom=[q for q in bm.faces if abs(q.normal.x) > .9], context="FACES")
        bm.verts.index_update(); xs, zs = [p[0] for p in pts], [p[1] for p in pts]; g = random.Random(seed)
        across, along = (max(zs) - min(zs), max(xs) - min(xs)) if grain == "x" else (max(xs) - min(xs), max(zs) - min(zs))
        ou, ov = g.uniform(0, max(0, 8 - across - 2 * t)), g.uniform(0, max(0, 16 - along - .6)); U = []
        for q in bm.faces:
            side = abs(q.normal.x) > .8 and grain == "z" or abs(q.normal.z) > .8 and grain == "x"
            for l in q.loops:
                x, y, z = l.vert.co; x, z = x - min(xs), z - min(zs); a, b = (z, x) if grain == "x" else (x, z)
                if sw is WOOD: U.append(((ou + (y + t / 2 if side else a + t)) / 16, (ov + .3 + b) / 16))
                else: U.append(((sw[0] + .3 + min(1, max(0, a / across)) * (sw[2] - .6)) / 16, (sw[1] + .25 + min(1, max(0, b / along)) * (sw[3] - .5)) / 16))
        s.add([v.co[:] for v in bm.verts], [tuple(v.index for v in q.verts) for q in bm.faces], U, M); bm.free()

    def make(s, name, mat, col, weighted=True):
        me = bpy.data.meshes.new(name); me.from_pydata([v * S for v in s.V], [], s.F); L = me.uv_layers.new(name="UVMap")
        for i, t in enumerate(s.U): L.data[i].uv = t
        me.materials.append(mat); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.validate(); me.update()
        ob = bpy.data.objects.new(name, me); col.objects.link(ob)
        if weighted: ob.modifiers.new("SmoothCorners", "WEIGHTED_NORMAL").keep_sharp = False
        return ob


def box(w, h, x=0, z=0): return [(x - w / 2, z - h / 2), (x + w / 2, z - h / 2), (x + w / 2, z + h / 2), (x - w / 2, z + h / 2)]
def arc(cx, cz, r, a0, a1, n): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def collection(name, parent=None):
    c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c); return c


def put(name, src, col, at, turn=0):
    o = bpy.data.objects.new(name, src.data); col.objects.link(o); o.location = Vector(at) * S; o.rotation_euler.z = turn
    if src.modifiers: o.modifiers.new("SmoothCorners", "WEIGHTED_NORMAL").keep_sharp = False
    return o


def post(h, r):
    """Wooden post with a cream collar. It goes .4 studs into the ground; the buried end is left open. Returns the mesh and the cap height."""
    m = Mesh(); m.lathe([(r * 1.25, -.4), (r * 1.2, .04), (r * 1.03, .6), (r * .93, h - .08)], WOOD, 14, turn=2.2)
    m.lathe([(r * .9, h - .18), (r * 1.28, h - .08), (r * 1.3, h + .1), (r * 1.12, h + .24), (r * .5, h + .26)], CREAM, 14); return m


def cap(r):
    """Round ball cap sitting in the collar at z = 0. The hidden underside is left open."""
    m = Mesh(); m.lathe([(x, z * .96) for x, z in arc(0, r * .9, r, -60, 90, 6)[:-1]] + [(0, r * 1.9 * .96)], PLAIN, 14); return m


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rg = random.Random(3)
    props, soil, grass = textured("Plot_Props", .7), textured("Plot_Soil", .8), textured("Plot_Grass", .9); pink = plain("Plot_Cap", PINK)
    plot = collection("Plot"); base, fence, sign = (collection(n, plot) for n in ("Plot_Base", "Plot_Fence", "Plot_Sign"))

    # ---- base
    n = 96; m = Mesh(); rs = (17.6, 22.5, GRASS - .35); V = [tuple(ring(i * 360 / n, r) + Vector((0, 0, Z_GRASS))) for r in rs for i in range(n)]
    F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(2) for i in range(n)]
    m.add(V, F, [(V[i][0] / 8, V[i][1] / 8) for f in F for i in f]); m.make("Plot_Base_Grass", grass, base, False)
    m = Mesh(); m.lathe([(GRASS, 0), (GRASS, .62), (GRASS - .1, .86), (GRASS - .35, Z_GRASS)], SIDE, n)
    m.lathe([(YELLOW, .9), (YELLOW, 1.28), (YELLOW - .08, 1.43), (YELLOW - .26, Z_YELLOW), (16.6, Z_YELLOW)], YEL, n)
    m.lathe([(LIP, 1.4), (LIP, 1.75)] + arc(LIP - .45, 1.75, .45, 18, 90, 4) + arc(SOIL + .45, 1.75, .45, 90, 162, 4) + [(SOIL, 1.5)], PLAIN, n); m.make("Plot_Base_Rings", props, base, False)
    # soil: strips along the rows, shaped like the painted furrows
    m = Mesh(); R, ny, nx = SOIL + .35, 50, 14; V, F, U = [], [], []
    def top(x, y):
        edge = min(1, max(0, (SOIL - math.hypot(x, y)) / 1.5)); return Z_SOIL - .06 + .17 * edge * math.cos((((y + wave(x)) / 2.5) % 1 - .5) * 2 * math.pi)
    for j in range(ny + 1):
        y = -R + 2 * R * j / ny; y = max(-R * .9985, min(R * .9985, y)); w = math.sqrt(R * R - y * y); V += [(-w + 2 * w * i / nx, y, 0) for i in range(nx + 1)]
    V = [(x, y, top(x, y)) for x, y, _ in V]; F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    m.add(V, F, [(V[i][0] / TILE, V[i][1] / TILE) for f in F for i in f]); m.make("Plot_Base_Soil", soil, base, False)
    # sprouts and pebbles: kept outside the Grand Elder's roots (6.9)
    m = Mesh(); spots = []
    def spot(gap):
        while True:
            a, r = rg.uniform(0, 360), rg.uniform(8.4, 13.6); p = ring(a, r)
            if all((p - q).length > gap for q in spots): spots.append(p); return p
    for i in range(9):
        p = spot(2.6); row = round((p.y + wave(p.x)) / 2.5 - .5) + .5; p.y = row * 2.5 - wave(p.x); M = Matrix.Translation((p.x, p.y, top(p.x, p.y))) @ Matrix.Rotation(rg.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(rg.uniform(.85, 1.2), 4)
        m.lathe([(.13, -.15), (.10, .35), (.08, .62), (0, .66)], LEAF, 6, M)
        for side in (0, math.pi):
            n_, W, f, uv = 5, [], [], []                # one rounded leaf, folded a little along the middle
            for low in (0, 1):
                for k in range(n_ + 1):
                    t = k / n_; wd = .36 * math.sin(math.pi * min(1, .06 + t * .94) ** .8) + .02; z = .42 * t - .16 * t * t - .07 * low * math.sin(math.pi * t)
                    W += [(1.1 * t, q * wd, z + .11 * abs(q) * math.sin(math.pi * t)) for q in (-1, 0, 1)]
            o = 3 * (n_ + 1)
            for k in range(n_):
                for q in (0, 1): a = 3 * k + q; f += [(a, a + 3, a + 4, a + 1), (o + a, o + a + 1, o + a + 4, o + a + 3)]
                for q in (0, 2): a = 3 * k + q; r_ = (a, o + a, o + a + 3, a + 3); f.append(r_ if q == 0 else r_[::-1])
            f += [(3 * n_, o + 3 * n_, o + 3 * n_ + 1, 3 * n_ + 1), (3 * n_ + 1, o + 3 * n_ + 1, o + 3 * n_ + 2, 3 * n_ + 2)]
            uv = [((LEAF[0] + 2 + W[i][1] * 4) / 16, (LEAF[1] + 1.2 + W[i][0] * 2.2) / 16) for q in f for i in q]; m.add(W, f, uv, M @ Matrix.Translation((0, 0, .55)) @ Matrix.Rotation(side, 4, "Z"))
    for i in range(10):
        p = spot(1.6); r = rg.uniform(.24, .42); M = Matrix.Translation((p.x, p.y, top(p.x, p.y) - .05)) @ Matrix.Rotation(rg.uniform(0, 6.28), 4, "Z") @ Matrix.Diagonal((1.3, rg.uniform(.85, 1.05), 1, 1))
        m.lathe([(r * .8, -.1), (r, r * .2), (r * .82, r * .55), (r * .42, r * .78), (0, r * .84)], PEBBLE, 9, M)
    m.make("Plot_Base_Details", props, base)
    e = bpy.data.objects.new("TreeSpot", None); e.empty_display_size = .5; e.location = (0, 0, Z_SOIL * S); base.objects.link(e)

    # ---- fence: one segment, one post, one cap, repeated
    nodes = [SIGN_FAR + i * STEP for i in range(SEGMENTS + 1)]; L = 2 * RING * math.sin(math.radians(STEP / 2)); up = Matrix.Translation
    m = Mesh()
    for k, z in enumerate((.95, 2.2)): m.slab(box(L - .5, .55), .42, WOOD, .13, up((0, .28, z)), "x", 20 + k, steps=1, tube=True)
    for i in range(4): w = .52; m.slab([(-w, .3), (w, .3), (w, 2.75)] + arc(0, 2.75, w, 25, 155, 5) + [(-w, 2.75)], .46, CREAM, .12, up(((i - 1.5) * (L - 1.3) / 4, -.1, 0)), seed=i, steps=1)
    parts = collection("Plot_Fence_Parts"); seg = m.make("Fence_Segment", props, parts); pst = post(4.0, .62).make("Fence_Post", props, parts); cp = cap(.86).make("Fence_Cap", pink, parts)
    for i, (a, b) in enumerate(zip(nodes, nodes[1:])):
        if i + 1 in SIDE_GATES: continue
        p, q = ring(a), ring(b); d = q - p; put(f"Fence_Segment_{i + 1:02}", seg, fence, (p + q) / 2 + Vector((0, 0, Z_GRASS)), math.atan2(d.y, d.x))
    for i, a in enumerate(nodes[1:]):
        if i + 1 in SIDE_GATES and i + 2 in SIDE_GATES: continue      # no post in the middle of a gate
        put(f"Fence_Post_{i + 1:02}", pst, fence, ring(a) + Vector((0, 0, Z_GRASS))); put(f"Fence_Cap_{i + 1:02}", cp, fence, ring(a) + Vector((0, 0, Z_GRASS + 4.22)))

    # ---- sign: shares the fence's last spot and is turned square to the plaza
    w = SIGN_W / 2; m = post(7.8, .72); tmp, m = m, Mesh()
    for x in (-w, w): m.add(tmp.V, tmp.F, tmp.U, up((x, 0, 0)))
    for k, (bw, bh, x, z) in enumerate(((SIGN_W - 1.0, .85, 0, 7.05), (SIGN_W - 1.0, .85, 0, 3.0))): m.slab(box(bw, bh), 1.0, WOOD, .2, up((x, 0, z)), "x", 33 + k)
    for x in (-1, 1): m.slab(box(.8, 4.1), .9, WOOD, .18, up((x * (w - 1.0), 0, 5.02)), "z", 12 + x)
    at = ring(SIGN_FAR) - Vector((w, 0, -Z_GRASS)); board = m.make("Plot_Sign_Frame", props, sign); board.location = at * S
    m = Mesh(); m.slab(box(SIGN_W - 2.5, 3.5), .5, CREAM, .06, up((0, 0, 0)), "x"); f = m.make("Plot_Sign_Face", props, sign); f.location = (at + Vector((0, 0, 5.02))) * S
    sc_ = cap(.98).make("Sign_Cap", pink, parts)
    for i, x in enumerate((-w, w)): put(f"Plot_Sign_Cap_{i + 1}", sc_, sign, at + Vector((x, 0, 8.02)))
    bpy.context.view_layer.layer_collection.children["Plot_Fence_Parts"].exclude = True

    # ---- self-check: the path must fit through the entrance, and the sign must stay on the grass
    left, right = ring(GATE).x + .76, at.x - w - .88
    assert left < -1.8 - 6 and right > -1.8 + 5, (left, right)
    for side in (82, 360 - 82):                         # 10 studs of path, plus the posts, fit in each side gate
        assert any(nodes[a - 1] + 1.7 < side - 11 and side + 11 < nodes[b] - 1.7 for a, b in (SIDE_GATES[:2], SIDE_GATES[2:]))
    assert max((at + Vector((x, 0, 0))).length for x in (-w, w)) + 1 < GRASS and (at + Vector((-w, 0, 0))).length - 1 > YELLOW
    tri = lambda o: (o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.calc_loop_triangles(), len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.loop_triangles))[1]
    total = 0
    for c in (base, fence, sign):
        n_ = [(o.name, tri(o)) for o in c.objects if o.type == "MESH"]; total += sum(t for _, t in n_); print("TRIS", c.name, sum(t for _, t in n_), [x for x in n_ if c is not fence or x[0].endswith("_01")])
    print("TRIS plot total", total, "| entrance", round(left, 1), "to", round(right, 1), "| segment", round(L, 2), "| sign x", round(at.x, 1), "y", round(at.y, 1))
    bpy.ops.wm.save_as_mainfile(filepath=OUT)


if __name__ == "__main__": build()
