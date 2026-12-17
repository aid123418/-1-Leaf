"""Builds Scatter_Trees.blend: 5 small decoration trees that share the player trees' bark and leaf-clump textures.
No LeafSpots and no clickable leaves. Run from the project folder:
blender -b --factory-startup --python-exit-code 1 --python assets/blender/build_scatter.py [-- OUT.blend]
Numbers are in studs (3 studs = 1 m). Each trunk goes DEEP studs below ground so it can stand on a slope."""
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import build_trees as bt

OUT = sys.argv[-1] if sys.argv[-1].endswith(".blend") and "--" in sys.argv else os.path.join(HERE, "Scatter_Trees.blend")
DEEP = 1.8
LEAF_SPAN = 6.8          # studs covered by the clump texture, so its painted leaves match the player trees
PINK = bt.lin("FF8FC7")
#  name       trunk radius, fork height, trunk lean, wood triangles, clumps (x, y, z, radius), which clumps get a limb
VARIANTS = [
    ("Round",   .74, 3.3, (-.28, 0), 300, [(-.45, 0, 6.5, 2.7), (1.45, .5, 5.5, 2.0)], (0,)),
    ("Twin",    .86, 3.1, (-.15, .1), 370, [(.2, 1.1, 8.3, 2.2), (-2.3, -.3, 6.5, 2.2), (2.1, .1, 7.4, 2.5)], (1, 2)),
    ("Wide",   1.10, 3.0, (.1, -.1),  460, [(-1.7, 1.5, 7.9, 2.2), (1.9, 1.2, 8.2, 2.3), (-3.6, -.2, 6.2, 2.2), (3.7, .1, 6.3, 2.3), (0, -1.7, 6.9, 2.4)], (2, 3, 4)),
    ("Tall",    .92, 5.0, (.3, .1),   420, [(1.1, 1.2, 8.3, 2.0), (.1, .4, 12.3, 2.0), (-1.5, .1, 8.8, 2.2), (.9, -.6, 10.6, 2.4)], (2, 3)),
    ("Blossom", .86, 3.0, (-.2, 0),   420, [(-1.3, 1.3, 8.0, 2.0), (1.4, 1.2, 8.0, 2.1), (-2.4, -.7, 6.4, 2.2), (2.2, -.7, 6.4, 2.3)], (2, 3, 0))]
CLUMP_TRIS = 195


def clump(c, r, rng):
    """One lumpy ball of foliage, made the same way as on the player trees."""
    c = Vector(c); balls = [(c, r * .78)]; bm = bmesh.new()
    for q in range(7):
        a = q * 2.4 + rng.uniform(-.3, .3); z = 1 - (q + .5) / 7 * 1.7; w = math.sqrt(max(0, 1 - z * z)); balls.append((c + Vector((math.cos(a) * w, math.sin(a) * w, z * .8)) * r * .52, r * rng.uniform(.44, .56)))
    for o, b in balls: bmesh.ops.create_icosphere(bm, subdivisions=3, radius=b, matrix=Matrix.Translation(o))
    me = bpy.data.meshes.new("c"); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new("c", me); bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    def apply(kind, **k):
        m = ob.modifiers.new("m", kind)
        for a, v in k.items(): setattr(m, a, v)
        bpy.ops.object.modifier_apply(modifier="m")
    apply("REMESH", mode="VOXEL", voxel_size=r * .09); apply("SMOOTH", factor=.5, iterations=3)
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons); apply("DECIMATE", ratio=CLUMP_TRIS / n, use_collapse_triangulate=True)
    V, F = [v.co.copy() for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons]; bpy.data.objects.remove(ob); return V, F


def mesh(name, V, F, uv, mat, col):
    me = bpy.data.meshes.new(name); me.from_pydata([Vector(v) / 3 for v in V], [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uv).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(F)); me.materials.append(mat); me.update(); ob = bpy.data.objects.new(name, me); col.objects.link(ob); return ob


def shade(ob, V, world, reach, n, colour):
    """Baked soft shadow as vertex colours: they only darken, so MeshPart.Color still recolours the tree."""
    ds = [Vector((math.sqrt(1 - z * z) * math.cos(i * 2.4), math.sqrt(1 - z * z) * math.sin(i * 2.4), z)) for i in range(n) for z in [(i + .5) / n]]; ca = ob.data.color_attributes.new("Col", "BYTE_COLOR", "POINT")
    for i, p in enumerate(V):
        p = Vector(p); nm = ob.data.vertices[i].normal; q = bt.UP.rotation_difference(nm); ao = sum(1 - h[3] / reach for h in (world.ray_cast(p + nm * .05, q @ d, reach) for d in ds) if h[0]) / n
        ca.data[i].color = (*bt.WHITE.lerp(bt.SHADE, colour(i, ao, nm)), 1)
    ob.data.color_attributes.active_color = ca


def build(v, x, bark, leaves, calm):
    name, r0, fork, lean, tris, clumps, limbs = v; rng = random.Random("leaf" + name); sk = bt.Skeleton(calm, r0); lean = Vector((*lean, 0))
    col = bpy.data.collections.new("Scatter_" + name); bpy.context.scene.collection.children.link(col)
    top = lean + bt.UP * fork; P = [Vector((0, 0, -DEEP - .4 + (DEEP + .4) * i / 4)) for i in range(4)] + bt.bezier([Vector(), bt.UP * fork * .35, lean * 1.5 + bt.UP * fork * .68, top], 14)
    R = [r0 * (1 + .42 * math.exp(-max(p.z, 0) / (r0 * .8))) * (1 - .16 * min(1, max(p.z, 0) / fork)) for p in P]; turn = rng.uniform(0, 6)
    def toes(d, s): return 1 + .13 * math.exp(-max(s - DEEP, 0) / (r0 * .9)) * math.cos(5 * math.atan2(d[1], d[0]) + turn)      # soft root bumps at the foot
    P, R = bt.ball_end(P, R, .9); sk.tube(P, R, rng, (-.6, .05), toes)
    for k in limbs:
        c = Vector(clumps[k][:3]); st = lean * 1.02 + bt.UP * (fork - r0 * 1.15); e = c - (c - st).normalized() * clumps[k][3] * .4; L = (e - st).length; d = Vector((c.x, c.y, 0)); d = d.normalized() if d.length > .8 else Vector()
        r1 = r0 * (.86 if len(limbs) == 1 else .74); Q = bt.bezier([st, st + (bt.UP + d * (.25 if len(limbs) == 1 else .6)).normalized() * L * .4, e - (c - st).normalized() * L * .25 - bt.UP * .15 * L, e], 14)
        Q, q = bt.ball_end(Q, [r1 + (r0 * .42 - r1) * j / 14 for j in range(15)]); sk.tube(Q, q, rng, (.05, .5))
    V, F, lost = bt.skin(sk, tris, r0); uv, seam = bt.bark_uv(sk, V, F); wood = mesh(f"Scatter_{name}_Wood", V, F, uv, bark, col)
    LV, LF, LU = [], [], []
    for c in clumps:
        cv, cf = clump(c[:3], c[3], rng); o = len(LV); LV += cv
        for f in cf:                                        # wrap the painted leaves from 6 sides
            nm = (cv[f[1]] - cv[f[0]]).cross(cv[f[2]] - cv[f[0]]); ax = max(range(3), key=lambda i: abs(nm[i])); a, b = [(1, 2), (0, 2), (0, 1)][ax]
            LF.append(tuple(i + o for i in f)); LU += [(.5 + (cv[i][a] - c[a]) / LEAF_SPAN, .5 + (cv[i][b] - c[b]) / LEAF_SPAN) for i in f]
    assert 0 <= np.min(LU) and np.max(LU) <= 1; fill = mesh(f"Scatter_{name}_Leaves", LV, LF, LU, leaves, col)
    g = [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)]; n, m = len(V), len(V) + len(LV)
    tree = [tuple(p) for p in V] + [tuple(p) for p in LV]; TF = F + [tuple(n + i for i in f) for f in LF]
    _, light = sk.locate(V); body = BVHTree.FromPolygons([tuple(p) for p in V] + g, F + [(n, n + 1, n + 2, n + 3)]); both = BVHTree.FromPolygons(tree, TF)
    shade(wood, V, body, 1 + r0 * 1.2, 96, lambda i, ao, nm: min(.75, .46 * min(1, max(0, 1.5 * ao - .02) + .22 * seam[i]) + .22 * max(-light[i], 0) + .07 * (1 - max(light[i], 0))) if V[i][2] > -.05 else .35)
    soft = .6 if name == "Blossom" else 1               # full shadows turn the pink purple
    shade(fill, LV, both, 2.5, 48, lambda i, ao, nm: soft * min(.6, .55 * ao + .20 * max(0, .35 - nm.z)))
    for o in (wood, fill): o.location.x = x / 3
    col.instance_offset = (x / 3, 0, 0); total = len(F) + len(LF); low = min(p[2] for p in V)
    assert 500 <= total <= 1500 and -2 <= low <= -1, (name, total, low)
    H = max(p[2] for p in LV); W = max(p[0] for p in LV) - min(p[0] for p in LV); print(f"SCATTER {name}: {total} triangles (wood {len(F)}, leaves {len(LF)}), {W:.1f} wide, {H:.1f} high, {-low:.1f} below ground, lost {lost}")


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); bt.GROUND = DEEP; bark, green = bt.material(), bt.filler_material()
    pink = bt.tint_material("Tree_Filler_Blossom", "Tree_Filler_Color.png", None, PINK, .95)
    im = next(i for i in bpy.data.images if "Bark" in i.name and "Color" in i.name); A = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(A); A = A.reshape(1024, 1024, 4)[..., 3]
    calm = lambda u, v, m, L: float(A[int(v / bt.SHEET * 1024):int((v + L) / bt.SHEET * 1024) + 1, u * 128:min(u + m, 8) * 128].mean()) if m < 4 else 0
    for i, v in enumerate(VARIANTS): build(v, (i - 2) * 13, bark, pink if v[0] == "Blossom" else green, calm)
    assert not [o for o in bpy.data.objects if o.type == "EMPTY"]
    for i in bpy.data.images: i.filepath = "//../textures/" + os.path.basename(i.filepath.replace("\\", "/"))
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
