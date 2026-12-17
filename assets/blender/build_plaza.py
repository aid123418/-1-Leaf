"""Builds Plaza.blend: paths and plaza, shop stalls, farmer outfits and the Leaf Fountain, from the four sheets in assets/figcraft/references/.
Run: blender -b --factory-startup --python-exit-code 1 --python assets/blender/build_plaza.py
Sizes are in studs (3 studs = 1 m in the file). The front of everything is -Y.
Origins: paths, plaza and fountain share the plaza centre, so each piece only needs turning. Their z = 0 is the world's y = 0;
the fountain and stalls stand on z = 0 = the plaza top. A stall's origin is the shop's pivot. Outfit pieces use their body part's centre."""
import bpy, math, os, random, sys
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import build_plot as bp
OUT = os.path.join(HERE, "Plaza.blend"); S = bp.S; WOOD = bp.WOOD; BOARD = bp.CREAM
PLAZA_TOP, PATH_TOP, FLOOR = 1.8, 1.32, 1.0             # world heights
T, R, pi = Matrix.Translation, Matrix.Rotation, math.pi
# same table as build_plaza_textures.py (that file needs pillow, which Blender doesn't have)
CELLS = [(x, y) for y in (14, 12, 10, 8) for x in (12, 14)] + [(x, y) for y in (6, 4, 2, 0) for x in (8, 10, 12, 14)]
CREAM, TAN, WOODF, STRAW, LIME, GREEN, FILL, SKY, YEL, PINK, ORANGE, PURPLE, RED, GOLD, SOIL, DARK, FOAM, LEAFPURPLE = ((x, y, 2, 2) for x, y in CELLS[:18])
SHOPS = {"Tree": "4FBF3A", "Upgrade": "FF9F45", "Fertilizer": "FFD93D", "Robux": "A56BFF"}
ACCENT = {"Tree": GREEN, "Upgrade": ORANGE, "Fertilizer": YEL, "Robux": PURPLE}


def world_props():
    if "World_Props" in bpy.data.materials: return bpy.data.materials["World_Props"]
    m = bpy.data.materials.new("World_Props"); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .85
    def img(f): t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "..", "textures", f)); t.image.pack(); return t
    nt.links.new(img("World_Props_Color.png").outputs[0], b.inputs["Base Color"])
    t = img("Plot_Props_Normal.png"); t.image.colorspace_settings.name = "Non-Color"; n = nt.nodes.new("ShaderNodeNormalMap"); n.inputs[0].default_value = .7   # only the wood half has bumps
    nt.links.new(t.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs["Normal"]); return m


def studs():
    if "Path_Studs" in bpy.data.materials: return bpy.data.materials["Path_Studs"]
    m = bpy.data.materials.new("Path_Studs"); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .9
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "..", "textures", "Path_Studs_Color.png")); t.image.pack(); nt.links.new(t.outputs[0], b.inputs["Base Color"]); return m


def sw_uv(sw, a, b): return ((sw[0] + .3 + min(1, max(0, a)) * (sw[2] - .6)) / 16, (sw[1] + .25 + min(1, max(0, b)) * (sw[3] - .5)) / 16)


class Mesh(bp.Mesh):
    def grid(s, rows, uv, facing, M=Matrix(), wrap=False):
        """Quads between rows of points. facing(centre) points to the outside, so faces never end up inside out."""
        n = len(rows[0]); V = [Vector(p) for r in rows for p in r]; F, U = [], []
        for j in range(len(rows) - 1):
            for i in range(n if wrap else n - 1):
                k = (i + 1) % n; q = [(j * n + i, uv(i, j)), (j * n + k, uv(i + 1, j)), ((j + 1) * n + k, uv(i + 1, j + 1)), ((j + 1) * n + i, uv(i, j + 1))]
                F.append(q)
        score = 0
        for q in F:
            p = [V[a] for a, _ in q]; nrm = (p[2] - p[0]).cross(p[3] - p[1]); score += nrm.dot(facing(sum(p, Vector()) / 4))
        if score < 0: F = [q[::-1] for q in F]
        s.add(V, [tuple(a for a, _ in q) for q in F], [t for q in F for _, t in q], M)

    def tube(s, pts, size, sw, n=10, M=Matrix(), up=(0, 0, 1), ends=True, across=None):
        """A round bar along pts. size = (half width, half thickness) per point. The ends are closed with a small cap."""
        pts = [Vector(p) for p in pts]; rows = []; up = Vector(up)
        if isinstance(size[0], (int, float)): size = [size] * len(pts)
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); side = d.cross(up) if across is None else Vector(across)
            side = side.normalized() if side.length > 1e-4 else d.orthogonal().normalized(); top = side.cross(d); a, b = size[i]
            rows.append([p + side * a * math.cos(2 * pi * k / n) + top * b * math.sin(2 * pi * k / n) for k in range(n)])
        L = [0]
        for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
        g = 2 * pi * max(a for a, _ in size)
        uv = (lambda i, j: ((.2 + i / n * min(g, 7.4)) / 16, (.3 + L[j]) / 16)) if sw is WOOD else (lambda i, j: sw_uv(sw, abs(2 * i / n - 1), .25 + .6 * (.5 + .5 * math.sin(2 * pi * i / n))))
        mids = [sum(r, Vector()) / n for r in rows]
        s.grid(rows, uv, lambda c: c - min(mids, key=lambda m: (m - c).length), M, wrap=True)
        if ends:
            for r, o in ((rows[0], pts[0] - pts[1]), (rows[-1], pts[-1] - pts[-2])):
                f = list(range(n)); nrm = (r[1] - r[0]).cross(r[2] - r[1])
                if nrm.dot(o) < 0: f = f[::-1]
                s.add(r, [tuple(f)], [uv(0, 0)] * n, M)

    def rod(s, a, b, r, sw=WOOD, n=10):
        """Straight bar with rounded ends."""
        a, b = Vector(a), Vector(b); d = (b - a).normalized()
        s.tube([a, a + d * r * .25, a + d * r * .8, b - d * r * .8, b - d * r * .25, b], [(r * k, r * k) for k in (.45, .85, 1, 1, .85, .45)], sw, n)

    def ball(s, c, r, sw, n=12, squash=.94, M=Matrix()):
        k = 7; s.lathe([(0 if j in (0, k) else r * math.sin(pi * j / k), -r * squash * math.cos(pi * j / k)) for j in range(k + 1)], sw, n, M @ T(c))

    def leaf(s, L, W, sw, M=Matrix(), thick=.09, lift=.35, k=6, front=1):
        """Chunky leaf that starts at the origin, grows along +X and curls up."""
        pts = [(L * i / k, 0, lift * L * math.sin(pi * .6 * i / k)) for i in range(k + 1)]
        s.tube(pts, [(max(.05, W / 2 * math.sin(pi * (.07 + .9 * i / k) ** .8)), thick * (.5 + math.sin(pi * i / k) * .5)) for i in range(k + 1)], sw, 8, M, up=(0, -front, .8))

    def block(s, w, d, h, sw, M=Matrix(), bevel=.12, steps=2, grain="z", seed=0): s.slab(bp.box(w, h), d, sw, bevel, M, grain, seed, steps)


def stadium(w, h, n=7): r = h / 2; return bp.arc(w / 2 - r, 0, r, -90, 90, n) + bp.arc(-w / 2 + r, 0, r, 90, 270, n)
FACE = R(pi / 2, 4, "X")                                # turns a lathe so its top faces the front (-Y)
def polar(a, r, z=0): a = math.radians(a); return Vector((r * math.sin(a), -r * math.cos(a), z))


# ---------------------------------------------------------------- small props, all standing on z = 0 and centred
def sprout(m, M=Matrix(), h=.7, L=.8, W=.5, sw=LIME, stem=.09):
    m.lathe([(stem * 1.3, -.1), (stem, h * .6), (stem * .8, h), (0, h + .04)], GREEN, 7, M)
    for a in (0, pi): m.leaf(L, W, sw, M @ T((0, 0, h * .9)) @ R(a, 4, "Z"), thick=max(.07, W * .16), lift=.45, front=1 if a == 0 else -1)
def pot(m, M=Matrix(), r=.55, h=.95):
    m.lathe([(0, 0), (r * .66, 0), (r * .74, .06), (r * .95, h * .68), (r * 1.18, h * .7), (r * 1.2, h * .94), (r * 1.1, h), (r * .95, h), (r * .9, h * .86)], ORANGE, 14, M); m.lathe([(r * .95, h * .84), (r * .5, h * .9), (0, h * .92)], SOIL, 14, M)
def round_tree(m, M=Matrix(), k=1.0, n=12):
    m.lathe([(.34 * k, -.3 * k), (.28 * k, .3 * k), (.3 * k, 1.3 * k)], WOODF, 9, M)
    for x, y, z, r, c in ((-.68, .12, 1.45, .74, FILL), (.7, .1, 1.42, .72, FILL), (0, -.05, 2.15, 1.02, LIME)): m.ball((x * k, y * k, z * k), r * k, c, n, .96, M)
def sack(m, M=Matrix(), k=1.0, body=CREAM, tie=YEL, front=True):
    m.lathe([(r * k, z * k) for r, z in ((0, 0), (.72, 0), (.92, .12), (1.06, .55), (1.0, 1.1), (.74, 1.6), (.46, 1.84))], body, 16, M)
    m.lathe([(r * k, z * k) for r, z in ((.46, 1.8), (.56, 1.84), (.56, 2.02), (.46, 2.06))], tie, 14, M)
    m.lathe([(r * k, z * k) for r, z in ((.44, 2.02), (.62, 2.28), (.78, 2.46), (.72, 2.52), (.4, 2.36), (0, 2.3))], body, 14, M)
    if front:
        F = M @ T((0, -1.05 * k, .62 * k)) @ R(-.10, 4, "X")
        m.slab(bp.box(.12 * k, .5 * k, 0, .1 * k), .1 * k, GREEN, .03 * k, F, steps=1)
        for a in (-1, 1): m.slab([(0, 0), (a * .22 * k, .02 * k), (a * .5 * k, .2 * k), (a * .56 * k, .46 * k), (a * .3 * k, .42 * k), (a * .06 * k, .2 * k)][::a], .12 * k, GREEN, .04 * k, F @ T((0, 0, .3 * k)), steps=1)
def gift(m, M=Matrix(), k=1.0, box=PURPLE, lid=None, rib=YEL):
    lid = lid or box; w = 1.5 * k; q = 2 if k > 1.5 else 1; m.block(w, w, 1.15 * k, box, M @ T((0, 0, .575 * k)), .08 * k, q); m.block(w * 1.14, w * 1.14, .4 * k, lid, M @ T((0, 0, 1.3 * k)), .08 * k, q)
    for t in (0, pi / 2): m.block(.3 * k, w * 1.06, 1.14 * k, rib, M @ R(t, 4, "Z") @ T((0, 0, .58 * k)), .04 * k, 1); m.block(.32 * k, w * 1.2, .46 * k, rib, M @ R(t, 4, "Z") @ T((0, 0, 1.3 * k)), .05 * k, 1)
    for a in (0, pi): m.leaf(.85 * k, .52 * k, rib, M @ T((0, 0, 1.52 * k)) @ R(a, 4, "Z"), .13 * k, .62, front=1 if a == 0 else -1)
    m.ball((0, 0, 1.62 * k), .2 * k, rib, 7, .9, M)
ARROW = [(-.42, 0), (.42, 0), (.42, 1.45), (1.12, 1.45), (0, 2.75), (-1.12, 1.45), (-.42, 1.45)]
def arrow(m, sw, M=Matrix(), k=1.0, t=.8): m.slab([(x * k, z * k) for x, z in ARROW], t * k, sw, .1 * k, M, steps=3)
def gear(m, M=Matrix(), r=.75, t=.4, sw=YEL):
    pts = []
    for i in range(8):
        for a, q in ((-.15, .78), (-.1, 1), (.1, 1), (.15, .78)): th = 2 * pi * i / 8 + a * 2 * pi / 8 * 1.9; pts.append((r * q * math.sin(th), r - r * q * math.cos(th)))
    m.slab(pts, t, sw, .05, M, steps=1); m.lathe([(r * .42, -t / 2 - .04), (r * .36, t / 2 + .03), (0, t / 2 + .05)], CREAM, 14, M @ T((0, 0, r)) @ FACE)
def wrench(m, M=Matrix(), k=1.0):
    """Handle along +Z. The grip is at the origin."""
    m.slab([(x * k, z * k) for x, z in ((-.2, -.75), (.2, -.75), (.2, 1.0), (.52, 1.25), (.62, 1.65), (.5, 2.15), (.2, 2.3), (.2, 1.75), (-.2, 1.75), (-.2, 2.3), (-.5, 2.15), (-.62, 1.65), (-.52, 1.25), (-.2, 1.0))], .34 * k, YEL, .07 * k, M)


# ---------------------------------------------------------------- paths and plaza
# centre line of the path to Plot5, measured in Studio (x, z). All five are the same, 72 degrees apart.
MAP = [(-46.5, -63.9), (-45.5, -62.1), (-44.5, -58.2), (-43.8, -54.2), (-43.3, -50), (-43, -45.9), (-42.8, -41.8), (-42.4, -35.7), (-41.9, -29.5), (-40.8, -23.4), (-38.6, -17.7), (-34.7, -13.1)]


def smooth_line(p, n):
    """n even steps along a Catmull-Rom curve."""
    q = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]; fine = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(12): t = k / 12; fine.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    fine.append(p[-1]); L = [0]
    for a, b in zip(fine, fine[1:]): L.append(L[-1] + (b - a).length)
    out, j = [], 0
    for i in range(n + 1):
        w = L[-1] * i / n
        while j < len(L) - 2 and L[j + 1] < w: j += 1
        out.append(fine[j].lerp(fine[j + 1], (w - L[j]) / (L[j + 1] - L[j])))
    return out, L[-1]


def path_piece(name, line, width, col, seed):
    up = Vector((0, 0, 1)); e = .62; side = []
    for i in range(len(line)): d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized(); side.append(Vector((-d.y, d.x, 0)))
    at = lambda i, off, z: Vector((*(line[i] + side[i] * off).xy, z)); n = len(line); h = width / 2
    m = Mesh(); rows = [[at(i, o, PATH_TOP) for o in (h - e, 0, e - h)] for i in range(n)]
    m.grid(rows, lambda a, j: (rows[j][a].x / 8, rows[j][a].y / 8), lambda c: up); m.make(name + "_Top", studs(), col, False)
    m = Mesh(); prof = [(0, PATH_TOP - .02), (.05, PATH_TOP + .05), (.2, PATH_TOP + .08), (.42, PATH_TOP + .02), (.6, PATH_TOP - .14), (.62, FLOOR - .2)]     # tucks .2 into the floor
    for q in (1, -1):
        rows = [[at(i, q * (h - e + o), z) for o, z in prof] for i in range(n)]; mid = [at(i, q * (h - e), FLOOR) for i in range(n)]
        m.grid(rows, lambda a, j: sw_uv(TAN, .5, 1 - a / 5 * .7), lambda c: c - min(mid, key=lambda p: (p - c).length))
    g = random.Random(seed); k = max(3, round(len(line) / 4))
    for q in (1, -1):                                   # grass tufts that hide the seam
        for t in range(k):
            i = min(n - 3, 2 + int((t + g.uniform(.2, .8)) * (n - 4) / k)); p = at(i, q * (h + .12), FLOOR - .1)
            for b in range(3): m.lathe([(.2, 0), (.15, .5 * (1.25 if b == 1 else .9)), (.05, .85 * (1.25 if b == 1 else .9)), (0, .9 * (1.25 if b == 1 else .9))], GREEN if b != 1 else LIME, 5, T(p + side[i].cross(up) * (b - 1) * .3) @ R((b - 1) * .4, 4, side[i]))
    return m.make(name + "_Edge", world_props(), col)


def paths(col):
    c = {n: bp.collection(n, col) for n in ("Path_Ring", "Path_Plot", "Plaza_Edge", "Plaza_Floor")}
    # 21 degrees, not 20: the outer corner would stop 1 stud short of the round lawn otherwise
    line = [polar(i * 21 / 12, 100) for i in range(13)]; path_piece("Path_Ring", line, 10, c["Path_Ring"], 4)
    line, L = smooth_line([Vector((-x, z, 0)) for x, z in MAP], 20); path_piece("Path_Plot", line, 12, c["Path_Plot"], 7); print(f"CHECK Path_Plot is {L:.1f} long, ends at radius {line[-1].length:.1f}"); e = (line[-1] - line[-2]).normalized(); assert max((line[-1] + Vector((-e.y, e.x, 0)) * q).length for q in (-6, 6)) < 43
    m = Mesh(); prof = [(40.9, PLAZA_TOP - .3), (40.9, PLAZA_TOP - .02), (41.1, PLAZA_TOP + .06), (41.5, PLAZA_TOP + .1), (43.0, PLAZA_TOP + .06), (43.6, PLAZA_TOP - .06), (43.9, PLAZA_TOP - .35), (44, FLOOR - .2)]; n = 12
    rows = [[polar(36 * i / n, r, z) for r, z in prof] for i in range(n + 1)]; d = [0]
    for a, b in zip(prof, prof[1:]): d.append(d[-1] + math.dist(a, b))
    m.grid(rows, lambda a, j: ((1 + d[a]) / 16, j / n * 2), lambda q: q - Vector((*(q.xy.normalized() * 42.4), PLAZA_TOP - .5))); m.make("Plaza_Edge", world_props(), c["Plaza_Edge"])
    m = Mesh(); n = 72; rs = (15.4, 28, 41); V = [[polar(i * 360 / n, r, PLAZA_TOP) for i in range(n + 1)] for r in rs]
    m.grid(V, lambda a, j: (V[j][a].x / 8, V[j][a].y / 8), lambda q: Vector((0, 0, 1))); m.make("Plaza_Floor_Studs", studs(), c["Plaza_Floor"], False)
    m = Mesh(); z = PLAZA_TOP
    m.lathe([(41, z - .3), (41, z)], TAN, n)
    m.lathe([(15.5, z - .05), (15.45, z + .07), (15.2, z + .12), (14.5, z + .12), (14.25, z + .07), (14.2, z - .05)], WOODF, n)
    m.lathe([(14.3, z), (7, z + .01), (0, z + .01)], (12, 14.9, 2, .9), 48)
    for i in range(8): p = polar(22.5 + 45 * i, 20); m.lathe([(1.2, z - .05), (1.16, z + .03), (1.05, z + .05), (0, z + .05)], (YEL, PINK)[i % 2], 18, T((p.x, p.y, 0)))
    m.make("Plaza_Floor_Trim", world_props(), c["Plaza_Floor"]); return c


# ---------------------------------------------------------------- stalls
EAVE, RIDGE, MID = 13.35, 16.4, 5.4


def stall_parts(col):
    c = {n: bp.collection(n, col) for n in ("Stall_Shared", *(f"Stall_{s}" for s in SHOPS))}; shared = c["Stall_Shared"]; props = world_props(); tint = bp.plain("Stall_Tint", SHOPS["Tree"])
    m = Mesh()
    for i, (x, y) in enumerate(((-7.3, 1.6), (7.3, 1.6), (-7.3, 9.2), (7.3, 9.2))): m.lathe([(.74, .2), (.72, 1), (.68, 7), (.7, EAVE + .5)], WOOD, 12, T((x, y, 0)), turn=.4 + i * .8)
    m.block(15.3, 4.0, .75, WOOD, T((0, 2.1, 5.12)), .18, grain="x", seed=3)                                                   # counter, top at 5.5
    for i in range(8): m.block(1.62, .4, 4.3, BOARD, T(((i - 3.5) * 1.66, 2.0, 2.7)), .09, 1, seed=i)                          # front planks
    for x in (-7.15, 7.15):
        for i in range(4): m.block(1.66, .36, 4.5, BOARD, T((x, 2.95 + i * 1.7, 2.75)) @ R(pi / 2, 4, "Z"), .08, 1, seed=i)     # side planks
        m.block(6.6, .5, .55, WOOD, T((x, 5.4, 5.1)) @ R(pi / 2, 4, "Z"), .12, 1, "x", 40 + int(x))
    ang = math.atan2(3.3, 12.6)
    for k in (-1, 1): m.block(12.9, .3, .6, WOOD, T((0, 1.68 - .03 * k, 2.75)) @ R(k * ang, 4, "Y"), .1, 1, "x", 8 + k)
    m.block(13.4, .55, .7, WOOD, T((0, 1.65, .62)), .14, 1, "x", 5)
    E = T((0, 1.42, 2.75)) @ FACE; m.lathe([(1.85, -.2), (1.85, .12), (1.74, .26), (1.5, .28), (1.42, .18), (1.42, 0)], WOODF, 24, E)
    for i in range(7): m.block(1.9, .45, 8.9, SOIL, T(((i - 3) * 1.93, 9.2, 4.9)), .09, 1)                                      # back wall
    m.block(14, .8, .6, WOOD, T((0, 9.2, 9.5)), .15, 1, "x", 9)
    for x in (-4.7, 4.7):
        m.block(3.5, 1.4, .3, WOOD, T((x, 8.35, 6.9)), .09, 1, "x", 14)
        for dx in (0,): m.lathe([(0, 0), (.36, 0), (.4, .1), (.4, .8), (.3, .95), (.3, 1.1), (0, 1.12)], CREAM, 9, T((x + dx, 8.3, 7.05)))
        for dx in (-1.05, 1.05): m.lathe([(.32, .88), (.32, 1.1), (0, 1.14)], WOODF, 8, T((x + dx, 8.3, 7.05)))
    m.block(11.5, 3.8, 2.7, WOODF, T((0, 6.95, 1.55)), .12, 1)                                                                  # step the farmer stands on, top at 2.9
    m.make("Stall_Frame", props, shared)
    m = Mesh()
    for x in (-7.3, 7.3):
        for y in (1.6, 9.2): m.ball((x, y, .85), 1.2, PURPLE, 14)
    m.lathe([(1.46, 0), (1.46, .16), (0, .17)], PURPLE, 20, E)
    for x in (-4.7, 4.7):
        for dx in (-1.05, 1.05): m.lathe([(0, 0), (.36, 0), (.4, .1), (.4, .75), (.3, .9)], PURPLE, 8, T((x + dx, 8.3, 7.05)))
    m.make("Stall_Feet", tint, shared)
    # awning: 7 stripes, each a solid wedge with a rounded flap on both sides
    w = 18.4 / 7; a, b = Mesh(), Mesh(); turn = R(-pi / 2, 4, "Z")          # slab's x becomes -Y, its thickness becomes X
    for i in range(7):
        m = a if i % 2 == 0 else b; x = (i - 3) * w; half = 5.45
        m.slab([(-half, EAVE), (half, EAVE), (half, EAVE + .25), (0, RIDGE), (-half, EAVE + .25)], w, CREAM, .07, T((x, MID, 0)) @ turn, steps=1)
        for y in (MID - half, MID + half): m.slab([(-w / 2 + .03, .3)] + [(-(w / 2 - .03) * math.cos(t), -1.55 * math.sin(t)) for t in (pi * k / 8 for k in range(9))] + [(w / 2 - .03, .3)], .32, CREAM, .09, T((x, y, EAVE)), steps=1)
    a.make("Stall_Awning_Stripes", tint, shared)
    b.rod((-9.5, MID - 5.55, EAVE + .12), (9.5, MID - 5.55, EAVE + .12), .42); b.rod((-9.5, MID + 5.55, EAVE + .12), (9.5, MID + 5.55, EAVE + .12), .42); b.rod((-9.5, MID, RIDGE + .05), (9.5, MID, RIDGE + .05), .48)
    b.make("Stall_Awning_Cream", props, shared)
    m = Mesh(); y = MID - 1.1; z = 18.8
    m.slab(stadium(13.6, 3.5), .9, WOOD, .16, T((0, y, z)), "x", 2)
    for q in (-1, 1): m.slab(stadium(12.5, 2.45, 9), .16, CREAM, .05, T((0, y + q * .48, z)), steps=1)
    for x in (-3.6, 3.6): m.lathe([(.36, -2.9), (.34, 0)], WOOD, 8, T((x, y, z - 1)), turn=1)
    m.make("Stall_Sign", props, shared)
    # what makes each shop different
    icon = T((0, 1.2, 2.75)); top = T((0, y, 20.4)); C = 5.5
    for s in SHOPS:
        t, m = Mesh(), Mesh()
        if s == "Tree":
            round_tree(t, top, 1.12, 14); q = icon @ T((0, 0, -1.05)) @ Matrix.Scale(.5, 4, (0, 1, 0))
            m.lathe([(.16, 0), (.13, .9)], WOODF, 7, q)
            for x, z_, r in ((-.42, 1.05, .45), (.42, 1.05, .45), (0, 1.5, .56)): m.ball((x, 0, z_), r, CREAM, 10, .95, q)
            P = T((-4.4, 1.6, C)); pot(m, P, .72, 1.15); m.lathe([(.14, .9), (.11, 2.0)], WOODF, 7, P)
            for x, z_, r, k in ((-.4, 2.1, .5, FILL), (.42, 2.1, .48, FILL), (0, 2.7, .7, LIME)): m.ball((x, 0, z_), r, k, 11, .95, P)
            P = T((3.9, 1.7, C)) @ Matrix.Scale(1.35, 4, (1, 0, 0)); m.lathe([(0, 0), (1.05, 0), (1.15, .12), (1.3, .85), (1.36, 1.0), (1.25, 1.08), (1.1, .95), (1.0, .6)], WOODF, 18, P)
            for x, y_, k in ((-.75, -.1, LIME), (0, -.25, YEL), (.75, -.1, RED), (.3, .5, LIME), (-.35, .5, GOLD)): m.ball((3.9 + x * 1.2, 1.7 + y_, C + 1.15), .56, k, 8)
        elif s == "Upgrade":
            arrow(t, ORANGE, top @ T((0, 0, -.1)), 1.35); arrow(m, CREAM, icon @ T((0, 0, -.95)), .68, .5)
            P = T((-4.2, 1.7, C)); m.block(2.9, 1.5, 1.35, ORANGE, P @ T((0, 0, .675)), .14); m.block(3.02, 1.62, .4, ORANGE, P @ T((0, 0, 1.4)), .07, 1); m.block(.6, .3, .5, YEL, P @ T((0, -.75, 1.0)), .07, 1)
            m.tube([(-.75, 0, 1.45), (-.75, 0, 2.0), (-.55, 0, 2.2), (.55, 0, 2.2), (.75, 0, 2.0), (.75, 0, 1.45)], (.15, .15), DARK, 8, P, up=(0, 1, 0))
            gear(m, T((4.1, 1.7, C)), 1.05, .5)
        elif s == "Fertilizer":
            sack(t, top @ T((0, 0, -.1)), 1.42); sprout(m, icon @ T((0, 0, -.8)), .95, .95, .62, GREEN, .12)
            sack(m, T((-4.8, 1.8, C)), 1.0); sack(m, T((-3.0, 1.35, C)), .72, STRAW)
            P = T((4.2, 1.6, C)); m.lathe([(0, 0), (.55, 0), (.66, .12), (.66, 1.15), (.5, 1.42), (.28, 1.55), (.28, 1.75)], SKY, 14, P); m.lathe([(.34, 1.7), (.36, 1.76), (.36, 2.05), (.28, 2.12), (0, 2.12)], CREAM, 12, P); m.lathe([(.4, 0), (.4, .06), (0, .07)], YEL, 14, P @ T((0, -.62, .66)) @ FACE)
        else:
            gift(t, top, 1.75, PURPLE); gift(m, icon @ T((0, .05, -.85)) @ Matrix.Scale(.4, 4, (0, 1, 0)), .88, CREAM)
            gift(m, T((-4.2, 1.8, C)), 1.3, PINK, None, CREAM); gift(m, T((4.1, 1.6, C)), .85, SKY)
        t.make(f"Stall_Topper_{s}", props, c[f"Stall_{s}"]); m.make(f"Stall_Goods_{s}", props, c[f"Stall_{s}"])
    return c


# ---------------------------------------------------------------- farmers: outfit pieces, each centred on the body part it is welded to
PART = {"UpperTorso": (2.23, 1.95, 1.15), "LowerTorso": (2.29, .46, 1.15), "UpperLeg": (1.14, 1.57, 1.12), "LowerLeg": (1.14, 1.50, 1.12), "Foot": (1.16, .36, 1.15),
        "UpperArm": (1.15, 1.43, 1.15), "LowerArm": (1.15, 1.29, 1.15), "Hand": (1.13, .36, 1.18), "Head": (1.33, 1.36, 1.33)}     # measured: width, height, depth


def farmers(col):
    c = {n: bp.collection(n, col) for n in ("Farmer_Outfit", "Farmer_Items")}; out, props = c["Farmer_Outfit"], world_props()
    m = Mesh(); b = -.12                                # hat: brim, then crown. It hides the top of the head.
    z = lambda v: v + .42
    m.lathe([(.7, z(-.05)), (1.2, z(-.08)), (1.62, z(-.02)), (1.72, z(.06)), (1.64, z(.13)), (1.2, z(.1)), (.95, z(.12)), (.93, z(.45)), (.89, z(.8)), (.8, z(1.06)), (.63, z(1.24)), (.36, z(1.34)), (0, z(1.37))], STRAW, 28); m.make("Farmer_Hat", props, out)
    m = Mesh(); m.lathe([(.94, z(.1)), (1.0, z(.13)), (.99, z(.46)), (.92, z(.5))], PURPLE, 24); m.make("Farmer_Hat_Band", bp.plain("Stall_Tint", SHOPS["Tree"]), out)
    W, H, D = PART["UpperTorso"]; m = Mesh()            # bib, straps and waist
    m.block(W + .14, D + .16, .72, SKY, T((0, 0, -H / 2 + .34)), .14); m.block(1.42, .16, 1.25, SKY, T((0, -D / 2 - .06, -.12)), .07); m.block(.66, .1, .46, SKY, T((0, -D / 2 - .16, -.18)), .04, 1)
    m.block(.74, .05, .07, DARK, T((0, -D / 2 - .2, .06)), .02, 1)
    for x in (-.52, .52):
        m.tube([(x, -D / 2 - .1, .34), (x, -D / 2 - .1, H / 2 - .12), (x, -D / 2 + .12, H / 2 + .07), (x * .9, D / 2 - .12, H / 2 + .07), (x * .75, D / 2 + .08, H / 2 - .16), (-x * .95, D / 2 + .08, -.35)], (.16, .07), SKY, 8, up=(1, 0, 0))
        m.lathe([(.19, 0), (.19, .08), (.12, .13), (0, .14)], YEL, 12, T((x, -D / 2 - .13, .4)) @ FACE)
    m.make("Farmer_Overalls_UpperTorso", props, out)
    m = Mesh(); W, H, D = PART["LowerTorso"]; m.block(W + .13, D + .15, H + .14, SKY, bevel=.13)
    for x in (-.5, .5): m.block(.55, .08, .42, SKY, T((x, D / 2 + .08, .02)), .03, 1)
    m.make("Farmer_Overalls_LowerTorso", props, out)
    for side in ("Left", "Right"):
        m = Mesh(); W, H, D = PART["UpperLeg"]; m.block(W + .02, D + .1, H - .1, SKY, bevel=.2); m.make(f"Farmer_Overalls_{side}UpperLeg", props, out)
        m = Mesh(); W, H, D = PART["LowerLeg"]; m.block(W - .02, D + .04, H * .62, SKY, T((0, 0, .28)), .16); m.make(f"Farmer_Overalls_{side}LowerLeg", props, out)
    # boot: on the foot part, its shaft covers the lower leg. The toe points to the front. Mirrored by using it twice, it is symmetrical.
    m = Mesh(); half = PART["Foot"][1] / 2
    m.slab([(-.68, -half), (1.12, -half), (1.2, -half + .25), (1.1, .28), (.78, .46), (.64, .62), (.62, 1.02), (-.66, 1.02)], 1.2, SOIL, .13, R(-pi / 2, 4, "Z"))
    m.slab([(-.72, -half - .02), (1.17, -half - .02), (1.24, -half + .1), (-.75, -half + .1)], 1.25, DARK, .04, R(-pi / 2, 4, "Z"), steps=1)
    m.block(1.26, 1.4, .36, TAN, T((0, .02, 1.12)), .12); m.make("Farmer_Boot", props, out)
    items = c["Farmer_Items"]                           # origin: where the hand holds it
    m = Mesh(); P = T((0, 0, -.45)); pot(m, P, .6, .95); sprout(m, P @ T((0, 0, .85)), .62, 1.0, .68); m.make("Farmer_Item_Tree", props, items)
    m = Mesh(); wrench(m, k=1.12); m.make("Farmer_Item_Upgrade", props, items)
    m = Mesh(); sack(m, T((0, 0, -1.05)), .95, CREAM, WOODF); m.make("Farmer_Item_Fertilizer", props, items)
    m = Mesh(); gift(m, T((0, 0, -.2)), .92, PINK); m.make("Farmer_Item_Robux", props, items); return c


# ---------------------------------------------------------------- fountain, z = 0 is the plaza top
def fountain(col):
    c = bp.collection("Plaza_Fountain", col); props = world_props()
    m = Mesh(); m.lathe([(9.7, -.1), (9.7, .45), (9.62, .62), (9.3, .72)], WOODF, 44)
    m.lathe([(9.2, .6), (9.18, 2.1), (9.5, 2.25), (9.68, 2.5), (9.62, 2.8), (9.35, 2.98), (8.6, 2.98), (8.3, 2.8), (8.25, 1.6)], CREAM, 44)
    for i in range(10):
        a = -72 + 36 * i; p = polar(a, 9.2); M = T((p.x, p.y, 1.42)) @ R(math.radians(a), 4, "Z"); k = (LIME, YEL, RED, LEAFPURPLE, GOLD)[i % 5]
        o = [(.46 * math.sin(pi * t) ** .8 * q, -.68 + 1.36 * t) for q, ts in ((1, [j / 6 for j in range(7)]), (-1, [1 - j / 6 for j in range(1, 6)])) for t in ts]
        m.slab(o, .34, k, .08, M, steps=1); m.block(.08, .1, .8, CREAM, M @ T((0, -.17, -.02)), .02, 1)
    m.make("Fountain_Basin", props, c)
    m = Mesh(); m.lathe([(2.7, 1.5), (2.65, 2.1), (2.2, 3.1), (1.75, 4.4), (1.55, 5.8)], CREAM, 24); m.lathe([(1.5, 5.6), (2.0, 5.65), (2.12, 5.85), (2.12, 6.55), (2.0, 6.75), (1.45, 6.8)], WOODF, 24)
    m.lathe([(1.5, 6.7), (1.55, 7.4), (2.0, 7.85), (3.4, 8.6), (4.45, 9.6), (4.8, 10.2), (4.95, 10.5), (4.85, 10.75), (4.6, 10.85), (4.3, 10.75), (4.15, 10.3)], CREAM, 32); m.make("Fountain_Stem", props, c)
    m = Mesh(); m.lathe([(0, 2.14), (3, 2.14), (8.3, 2.1)][::-1], SKY, 40); m.lathe([(4.2, 10.45), (2, 10.5), (0, 10.5)], SKY, 28)
    for i in range(5):
        a = 72 * i; P = [polar(a, r, z) for r, z in ((4.1, 10.5), (4.7, 10.98), (5.3, 10.95), (5.85, 10.2), (6.25, 8.6), (6.5, 6.4), (6.65, 4.2), (6.7, 2.1))]; tang = polar(a + 90, 1)
        m.tube(P, [(w_, .34) for w_ in (.5, .55, .55, .53, .5, .5, .54, .62)], SKY, 10, ends=False, across=tang)
        m.tube([p + polar(a, .3) + Vector((0, 0, .1 if j < 3 else 0)) for j, p in enumerate(P[1:-1])], [(.05 + .1 * math.sin(pi * (j + .5) / 6), .07) for j in range(6)], FOAM, 6, across=tang)
        q = polar(a, 6.75); m.lathe([(1.25, 2.1), (1.15, 2.26), (.8, 2.34), (0, 2.36)], FOAM, 16, T((q.x, q.y, 0)) @ R(math.radians(a), 4, "Z") @ Matrix.Scale(.72, 4, (0, 1, 0)))
    m.make("Fountain_Water", props, c)
    m = Mesh(); m.lathe([(1.25, 10.3), (1.15, 10.75), (.85, 11.3), (.8, 11.9), (1.0, 12.1)], CREAM, 18); m.ball((0, 0, 13.3), 1.5, CREAM, 22, .98)
    m.lathe([(.36, 14.6), (.3, 15.2), (.2, 15.5)], GREEN, 9)
    for a in (0, pi):
        M = T((0, 0, 14.95)) @ R(a, 4, "Z"); f = 1 if a == 0 else -1; L, W, k = 3.5, 2.15, 8; mid = [Vector((L * t, 0, 3.5 * t - .75 * t * t * t * t)) for t in (j / k for j in range(k + 1))]
        m.tube(mid, [(max(.1, W / 2 * math.sin(pi * (.06 + .9 * j / k) ** .85)), .26 * (.5 + .5 * math.sin(pi * j / k))) for j in range(k + 1)], LIME, 10, M, up=(0, -f, .7))
        m.tube([p + Vector((-.12, -.2 * f, .14)) for p in mid[1:-1]], (.05, .05), CREAM, 5, M)
    m.make("Fountain_Top", props, c); return c


def tris(o): e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; e.calc_loop_triangles(); return len(e.loop_triangles)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p, s, f, w = (bp.collection(n) for n in ("Paths", "Stalls", "Farmers", "Fountain")); cp = paths(p); cs = stall_parts(s); cf = farmers(f); cw = fountain(w)
    bpy.context.view_layer.update(); count = lambda c: sum(tris(o) for o in c.objects)
    size = lambda obs: [round(max(v.co[i] for o in obs for v in o.data.vertices) / S - min(v.co[i] for o in obs for v in o.data.vertices) / S, 1) for i in range(3)]
    for c, cap in ((cp["Path_Ring"], 900), (cp["Path_Plot"], 1500), (cp["Plaza_Edge"], 600), (cp["Plaza_Floor"], 3000), (cw, 6000)):
        n = count(c); print("TRIS", c.name, n, "of", cap, size(c.objects)); assert n < cap, c.name
    shared = count(cs["Stall_Shared"])
    for n in SHOPS:
        k = shared + count(cs[f"Stall_{n}"]); t = tris(bpy.data.objects[f"Stall_Topper_{n}"]); print("TRIS stall", n, k, "of 8000, topper", t, "of 800", size(list(cs["Stall_Shared"].objects) + list(cs[f"Stall_{n}"].objects))); assert k < 8000 and t < 800
        o = count(cf["Farmer_Outfit"]) + tris(bpy.data.objects["Farmer_Boot"]) + tris(bpy.data.objects[f"Farmer_Item_{n}"]); print("TRIS farmer", n, o, "of 5000"); assert o < 5000
    print("TRIS each", {o.name: tris(o) for o in bpy.data.objects if o.name.startswith(("Stall", "Farmer", "Fountain"))})
    assert tris(bpy.data.objects["Farmer_Hat"]) + tris(bpy.data.objects["Farmer_Hat_Band"]) < 1200 and tris(bpy.data.objects["Farmer_Boot"]) < 600
    bpy.ops.wm.save_as_mainfile(filepath=OUT)


if __name__ == "__main__": build()
