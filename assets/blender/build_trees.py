"""Builds assets/blender/Trees.blend: one tree at 5 growth stages, plus LeafSpots aimed for the 3-leaf sprigs.
Run from the project folder (overwrites Trees.blend, so copy it first if you edited it by hand):
blender -b --factory-startup --python-exit-code 1 --python assets/blender/build_trees.py
All numbers here are in studs; the file is in metres (3 studs = 1 m)."""
import bpy, math, os, random
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
#        name        height crown crownTall spots tips trunkR fork limbs sprig triangles clumps cards
STAGES = [("Sapling",     4.5,  2.6,  2.5, 10,  5,  .50, 1.3, 3, .85, 1900, 6,  4),
          ("Sprigling",   7.5,  4.0,  4.2, 20, 10,  .80, 2.3, 3, 1.05, 3000, 7,  6),
          ("Youngwood",  10.5,  6.2,  5.6, 35, 18, 1.15, 3.4, 4, 1.1, 4800, 8,  8),
          ("Oakheart",   13.5,  8.4,  6.8, 50, 25, 1.65, 4.4, 5, 1.2, 6600, 10, 12),
          ("GrandElder", 18.0, 10.6, 10.0, 70, 34, 2.60, 5.8, 6, 1.2, 9000, 12, 16)]
BARK = os.environ.get("BARK", "SoftStrokes")      # or LongGrooves, ChunkyPlates: same UVs, so only the texture changes
GROUND = .3
SHEET = 8.0        # the bark texture covers 8 x 8 studs and holds 8 plates side by side
UP = Vector((0, 0, 1))
lin = lambda h: Vector([((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (0, 2, 4)])
BROWN, PLUM, FILLER = lin("B5733C"), lin("3B2F4A"), lin("58A84B")
WHITE, SHADE = Vector((1, 1, 1)), Vector((.16, .18, .42))     # vertex colours only darken, so MeshPart.Color recolours the whole tree


def bezier(p, n):
    return [(1-t)**3*p[0]+3*t*(1-t)**2*p[1]+3*t*t*(1-t)*p[2]+t**3*p[3] for t in (i/n for i in range(n+1))]


class Skeleton:
    """Branches as tapering tubes. They are only a blockout: skin() fuses them into one smooth mesh."""
    def __init__(self, calm, r0): self.tubes, self.calm, self.r0 = [], calm, r0

    def tube(self, pts, rad, rng, light, shape=None, after=None):
        pts = [Vector(p) for p in pts]; n = len(pts); t = (pts[1]-pts[0]).normalized(); x = Vector(after[1]) if after else t.orthogonal().normalized(); X, Y, T, S = [], [], [], [0]
        for i in range(n):
            nt = (pts[min(i+1, n-1)]-pts[max(i-1, 0)]).normalized(); x = t.rotation_difference(nt)@x; x = (x-nt*x.dot(nt)).normalized(); t = nt
            X.append(x.copy()); Y.append(nt.cross(x)); T.append(nt)
            if i: S.append(S[-1]+(pts[i]-pts[i-1]).length)
        up = self.tubes[after[0]] if after else None; r = sum(rad)/len(rad)
        g = min(2.6, 8/(6*self.r0)*math.sqrt(self.r0/r))                                                   # every trunk is 8 plates round, thinner wood gets finer grooves
        if up and .77 < g/up["g"] < 1.3: g = up["g"]
        g = min(g, (SHEET-.6)/S[-1]); plates = min(8, max(1, round(6*r*g))); S = [q*g for q in S]     # a very long branch stretches its bark a little to fit the sheet
        v = up["v0"]+after[2]*up["g"] if after else 0
        if up and abs(up["g"]-g) < .01 and up["m"]/plates <= 1.45 and v+S[-1] < SHEET-.1:                # main branch: let the parent's bark run on
            self.tubes.append(dict(p=np.array(pts), r=np.array(rad), x=np.array(X), y=np.array(Y), s=np.array(S)/g, g=g, m=up["m"], u0=up["u0"], v0=v, light=light, shape=None, chain=up["chain"])); return
        # pick a calm part of the bark sheet, so thin twigs don't get a crack running right around them
        pick = min(((self.calm(u, v, plates, S[-1])+rng.uniform(0, .02), u, v) for u in range(9-min(plates, 8)) for v in [rng.uniform(.2, (SHEET-.2-S[-1])*(1 if plates == 1 else .3)) for _ in range(8)]))
        self.tubes.append(dict(p=np.array(pts), r=np.array(rad), x=np.array(X), y=np.array(Y), s=np.array(S)/g, g=g, m=plates, u0=pick[1], v0=pick[2], light=light, shape=shape, chain=len(self.tubes)))

    def blockout(self, sides=14):
        V, F = [], []
        for t in self.tubes:
            o = len(V); n = len(t["p"])
            for i in range(n):
                for k in range(sides):
                    a = 2*math.pi*k/sides; d = t["x"][i]*math.cos(a)+t["y"][i]*math.sin(a)
                    V.append(t["p"][i]+d*t["r"][i]*(t["shape"](d, t["s"][i]) if t["shape"] else 1))
            for i in range(n-1):
                for k in range(sides): q = (k+1) % sides; F.append((o+i*sides+k, o+i*sides+q, o+(i+1)*sides+q, o+(i+1)*sides+k))
            F += [tuple(o+k for k in range(sides))[::-1], tuple(o+(n-1)*sides+k for k in range(sides))]
        return V, F

    def locate(self, Q):
        """Nearest branch for each point: (tube index, distance / radius)."""
        best = np.full(len(Q), 1e9); who = np.zeros(len(Q), int); L = np.zeros(len(Q)); W = np.full(len(Q), 1e-9)
        for i, t in enumerate(self.tubes):
            d, s, _ = self.project(t, Q, True); r = np.interp(s, t["s"], t["r"]); q = d/r; m = q < best; best[m] = q[m]; who[m] = i
            w = np.exp(-5*np.minimum(q, 20)); L += w*(t["light"][0]+(t["light"][1]-t["light"][0])*np.clip(s/t["s"][-1], 0, 1)); W += w
        return who, L/W

    def project(self, t, Q, clamp=False):
        """Distance, length along the branch and angle around it, for each point."""
        A, B = t["p"][:-1], t["p"][1:]; D = B-A; ll = (D*D).sum(1); k = ((Q[:, None]-A)*D).sum(2)/ll; kc = np.clip(k, 0, 1)
        C = A+kc[..., None]*D; d = np.linalg.norm(Q[:, None]-C, axis=2); j = d.argmin(1); i = np.arange(len(Q)); f = kc[i, j]; s = t["s"][j]+f*np.sqrt(ll[j])
        if clamp: return d[i, j], s, None
        raw = k[i, j]; s = np.where((j == 0) & (raw < 0) | (j == len(A)-1) & (raw > 1), t["s"][j]+raw*np.sqrt(ll[j]), s)     # run past the ends instead of smearing
        x = t["x"][j]*(1-f)[:, None]+t["x"][j+1]*f[:, None]; y = t["y"][j]*(1-f)[:, None]+t["y"][j+1]*f[:, None]; v = Q-C[i, j]
        return d[i, j], s, np.arctan2((v*y).sum(1), (v*x).sum(1))


def ball_end(pts, rad, flat=1):
    """Round off the end of a branch."""
    d = (pts[-1]-pts[-2]).normalized(); r = rad[-1]; e = pts[-1]
    return pts+[e+d*r*q*flat for q in (.4, .7, .9, .99)], rad+[r*math.sqrt(1-q*q) for q in (.4, .7, .9, .99)]


def crown_spots(n, R, H, top, seed):
    """Evenly spread points on a dome, then pushed apart."""
    rng = random.Random(seed); P = []
    for i in range(n):
        z = 1-(i+.5)/n*1.10; a = i*2.399963+rng.uniform(-.12, .12); q = math.sqrt(1-z*z)
        P.append(Vector((q*math.cos(a), q*math.sin(a), z)))
    S = lambda p: Vector((p.x*R, p.y*R, p.z*H+top-H))
    for _ in range(150):
        W = [S(p) for p in P]
        for i in range(n):
            f = Vector()
            for j in range(n):
                if i != j: d = W[i]-W[j]; f += d/(d.length**4+1e-6)
            f = Vector((f.x/R, f.y/R, f.z/H)); P[i] = (P[i]+f.normalized()*.012).normalized(); P[i].z = max(P[i].z, -.12); P[i].normalize()
    return [S(p) for p in P], [Vector((p.x/R, p.y/R, p.z/H)).normalized() for p in P]


def cluster(idx, pts, k, rng):
    """Split points into k compact groups."""
    C = [pts[idx[0]]]
    while len(C) < k: C.append(max((pts[i] for i in idx), key=lambda p: min((p-c).length for c in C)))
    for _ in range(12):
        G = [[] for _ in C]
        for i in idx: G[min(range(len(C)), key=lambda c: (pts[i]-C[c]).length)].append(i)
        G = [g for g in G if g]; C = [sum((pts[i] for i in g), Vector())/len(g) for g in G]
    return G


def skin(sk, tris, r0):
    """Fuse the blockout into one smooth mesh, then reduce it."""
    V, F = sk.blockout(); me = bpy.data.meshes.new("skin"); me.from_pydata(V, [], F); ob = bpy.data.objects.new("skin", me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    m = ob.modifiers.new("fuse", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .042; bpy.ops.object.modifier_apply(modifier="fuse")
    n = len(ob.data.vertices); co = np.empty(n*3); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    R = np.zeros(n); best = np.full(n, 1e9)
    for t in sk.tubes:
        near = np.where((np.abs(co-t["p"].mean(0)) < np.ptp(t["p"], axis=0)/2+t["r"].max()*2+.3).all(1))[0]
        if len(near): d, s, _ = sk.project(t, co[near], True); r = np.interp(s, t["s"], t["r"]); q = d/r; w = q < best[near]; best[near[w]] = q[w]; R[near[w]] = r[w]
    g = ob.vertex_groups.new(name="thick")                                      # melt the joints: thick wood more, thin twigs barely
    lv = np.clip(((R-.10)/(.55+.25*r0))*10, 1, 10).astype(int)
    for q in range(1, 11): g.add(np.where(lv == q)[0].tolist(), q/10, "REPLACE")
    m = ob.modifiers.new("melt", "SMOOTH"); m.factor = .5; m.iterations = int(22+26*r0); m.vertex_group = "thick"; bpy.ops.object.modifier_apply(modifier="melt")
    g = ob.vertex_groups.new(name="keep"); lv = np.clip(10-(R-.2)*18, 1, 10).astype(int)     # spend the triangles on thin twigs and round tips
    for q in range(1, 11): g.add(np.where(lv == q)[0].tolist(), q*.06, "REPLACE")
    for t in sk.tubes:
        if t.get("tip"): g.add(np.where(np.linalg.norm(co-t["p"][-3], axis=1) < t["r"][-5]*1.5)[0].tolist(), .93, "REPLACE")
    m = ob.modifiers.new("reduce", "DECIMATE"); m.vertex_group = "keep"; m.invert_vertex_group = True; m.vertex_group_factor = 1; m.ratio = min(1, tris/sum(len(p.vertices)-2 for p in ob.data.polygons)); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="reduce")
    bm = bmesh.new(); bm.from_mesh(ob.data)                                     # flat underside, GROUND studs below the grass line
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], dist=.01, plane_co=(0, 0, -GROUND), plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.triangulate(bm, faces=bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)["faces"]); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(ob.data); bm.free()
    me = ob.data; V = np.array([v.co[:] for v in me.vertices]); F = [tuple(p.vertices) for p in me.polygons]
    # keep only the main piece
    par = list(range(len(V)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for f in F: par[root(f[0])] = root(f[1]); par[root(f[1])] = root(f[2])
    R = [root(i) for i in range(len(V))]; main = max(set(R), key=R.count); lost = len(V)-R.count(main); ids = [i for i in range(len(V)) if R[i] == main]; new = {o: i for i, o in enumerate(ids)}
    bpy.data.objects.remove(ob)
    return V[ids], [tuple(new[i] for i in f) for f in F if f[0] in new], lost


def bark_uv(sk, V, F):
    """Wrap the bark along each branch. Plates repeat every 1/8 of the sheet, so any shift by 1/8 still lines up."""
    F = np.array(F); C = V[F].mean(1); who, _ = sk.locate(C); share = {}
    for i, f in enumerate(F):
        for a, b in ((0, 1), (1, 2), (2, 0)): share.setdefault(frozenset((f[a], f[b])), []).append(i)
    near = [[] for _ in F]
    for q in share.values():
        if len(q) == 2: near[q[0]].append(q[1]); near[q[1]].append(q[0])
    for _ in range(4):                                                          # tidy the zigzag border between two branches
        old = who.copy()
        for i, q in enumerate(near):
            v = [old[j] for j in q]; w = max(set(v), key=v.count) if v else old[i]
            if v.count(w) >= 2: who[i] = w
    seam = np.zeros(len(V))
    for e, q in share.items():
        if len(q) == 2 and sk.tubes[who[q[0]]]["chain"] != sk.tubes[who[q[1]]]["chain"]: seam[list(e)] = 1
    uv = np.zeros((len(F), 3, 2))
    for i, t in enumerate(sk.tubes):
        f = np.where(who == i)[0]
        if not len(f): continue
        _, _, ac = sk.project(t, C[f]); _, s, a = sk.project(t, V[F[f]].reshape(-1, 3)); a = a.reshape(-1, 3); s = s.reshape(-1, 3)
        a = ac[:, None]+(a-ac[:, None]+np.pi) % (2*np.pi)-np.pi
        u = (t["u0"]+t["m"]*(a/(2*np.pi)+.5))/8
        over = np.ceil((u.max(1)-1)*8-1e-9).clip(0)/8; u -= over[:, None]; under = np.ceil((-u.min(1))*8-1e-9).clip(0)/8; u += under[:, None]
        uv[f, :, 0] = u; uv[f, :, 1] = (t["v0"]+s*t["g"])/SHEET
    return np.clip(uv, 0, 1), seam


def build(stage, xpos, mat, calm):
    name, H, R, Hc, n, ntip, r0, fork, limbs, sprig, tris, nclump, ncard = stage
    rng = random.Random(11); sk = Skeleton(calm, r0)
    allspots, allnormals = crown_spots(n, R, Hc, H, 4); pick = [0]          # every LeafSpot sits on this dome; a spread-out half of them become branch tips
    while len(pick) < ntip: pick.append(max((i for i in range(n) if i not in pick), key=lambda i: min((allspots[i]-allspots[j]).length for j in pick)))
    mid = Vector((0, 0, H-Hc*.75)); spots, normals, n = [mid+(allspots[i]-mid)*.86+UP*(.10*Hc if allspots[i].z < H-Hc*.8 else 0) for i in pick], [allnormals[i] for i in pick], ntip
    tipr = .15+.075*min(1.2, r0)
    radius = lambda k: max(tipr*1.25, r0*.92*(k/n)**.43)                   # more leaves behind it = thicker branch
    # trunk: gentle S-bend, waist in the middle, soft flare at the ground
    bend = Vector((.10, -.05, 0))*H*.5
    tp = [Vector((0, 0, -.35)), Vector((0, 0, fork*.35)), bend*.9+UP*fork*.68, bend*.55+UP*fork]
    P = bezier(tp, 18); rad = [r0*(1+.34*math.exp(-max(p.z, 0)/(r0*.8)))*(1-.16*min(1, max(p.z, 0)/fork)) for p in P]
    nroot = 3 if r0 < .4 else 4 if r0 < .6 else 5 if r0 < 2 else 6; ra = [2*math.pi*i/nroot+rng.uniform(-.22, .22)+.5 for i in range(nroot)]
    def lobes(d, s): az = math.atan2(d[1], d[0]); return 1+.05*math.sin(3*az+s*.6)+.04*math.sin(5*az-s*.4)
    P, rad = ball_end(P, rad, .5); sk.tube(P, rad, rng, (-.6, .05), lobes)
    for a in ra:                                                          # roots: start inside the trunk, slide down and out
        d = Vector((math.cos(a), math.sin(a), 0)); side = Vector((-d.y, d.x, 0))*rng.uniform(-.45, .45)*r0; ln = r0*rng.uniform(1.9, 2.4)
        rr = r0*rng.uniform(.44, .54)
        P = bezier([d*r0*.45+UP*r0*1.35, d*r0*1.0+UP*r0*.35, d*ln*.7+side*.2+UP*rr*.25, d*ln+side-UP*rr*.15], 14)
        P, rad = ball_end(P, [rr*(1.1-.48*(j/14)) for j in range(15)]); sk.tube(P, rad, rng, (-.35, -.7))
    tips = {}
    def grow(start, tan, r_parent, idx, depth, after=None):
        """One branch that carries the spots in idx: runs toward them, then splits."""
        k = len(idx); c = sum((spots[i] for i in idx), Vector())/k
        if k == 1:
            i = idx[0]; e = spots[i]; L = (e-start).length; out = (normals[i]*.75+UP*.7).normalized()     # tips curl outward and up, like the reference
            pts = bezier([start, start+tan*L*.40, e-out*L*.38, e], 12); r1 = min(radius(1)*1.5, r_parent*.95)
            P, q = ball_end(pts, [r1+(tipr-r1)*j/12 for j in range(13)], 1.15); sk.tube(P, q, rng, (.2+.1*depth, 1), None, after); sk.tubes[-1]["tip"] = True; tips[i] = out; return
        f = .50 if k > 6 else .58; e = start.lerp(c.lerp(Vector((0, 0, H-Hc)), .10), f); L = (e-start).length; d2 = ((c-start).normalized()+UP*.25).normalized()
        wob = Vector([rng.uniform(-1, 1) for _ in range(3)])*L*.13; r1 = min(radius(k), r_parent*.95); r2 = max(radius(k)*.82, tipr*1.2)
        pts = bezier([start, start+tan*L*.42, e-d2*L*.35+wob, e], 14); end = (pts[-1]-pts[-2]).normalized()
        P, q = ball_end(pts, [r1+(r2-r1)*j/14 for j in range(15)]); sk.tube(P, q, rng, (.04*depth, .04*depth+.1), None, after); me = len(sk.tubes)-1; t = sk.tubes[me]; run = (me, t["x"][14].tolist(), t["s"][14]-r2*.3)
        groups = cluster(idx, spots, 2 if k < 6 else 3, rng); main = max(groups, key=len)
        for g in groups:
            aim = (sum((spots[i] for i in g), Vector())/len(g)-e).normalized(); grow(e-end*r2*.3, (end*.8+aim*.6).normalized(), r2, g, depth+1, run if g is main else None)
    for g in cluster(list(range(n)), [Vector((p.x, p.y, p.z*.45)) for p in spots], limbs, rng):
        c = sum((spots[i] for i in g), Vector())/len(g); d = Vector((c.x, c.y, 0)); d = d.normalized() if d.length > R*.2 else Vector()
        st = bezier(tp, 40)[int(40*(rng.uniform(.82, .95) if d.length else .97))]; grow(st-UP*r0*.35+d*r0*.1, (UP+d*.75).normalized(), r0*.86, g, 1)
    V, F, lost = skin(sk, tris, r0); uv, seam = bark_uv(sk, V, F)
    me = bpy.data.meshes.new("Tree_"+name); me.from_pydata((V/3).tolist(), [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
    me.polygons.foreach_set("use_smooth", [True]*len(F)); me.materials.append(mat); me.update()
    # baked light: ambient occlusion by rays, darker roots, lighter thin branches
    g = [Vector((x, y, 0)) for x, y in ((-60, -60), (60, -60), (60, 60), (-60, 60))]; m = len(V); vv = [Vector(v) for v in V]
    bvh = BVHTree.FromPolygons(vv+g, F+[(m, m+1, m+2, m+3)]); body = BVHTree.FromPolygons(vv, F); reach = 1+r0*1.2; _, light = sk.locate(V)
    dirs = [Vector((math.sqrt(1-z*z)*math.cos(i*2.4), math.sqrt(1-z*z)*math.sin(i*2.4), z)) for i in range(96) for z in [(i+.5)/96]]
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
    for i, p in enumerate(vv):
        nm = me.vertices[i].normal; q = UP.rotation_difference(nm); hits = [bvh.ray_cast(p+nm*.04, q@d, reach) for d in dirs]
        ao = max(0, min(1, 1.5*sum(1-.6*h[3]/reach for h in hits if h[0])/len(dirs)-.12)+.22*seam[i]); t = light[i]
        c = WHITE.lerp(SHADE, min(.75, .46*ao+.22*max(-t, 0)+.07*(1-max(t, 0)))); ca.data[i].color = (*c, 1)
    me.color_attributes.active_color = ca
    ob = bpy.data.objects.new("Tree_"+name, me); col = bpy.data.collections.new("Tree_"+name); bpy.context.scene.collection.children.link(col); col.objects.link(ob)
    ob.location = (xpos/3, 0, 0); ob["sprig_scale"] = sprig
    fill, cards, shell = canopy(name, allspots, spots, body, R, Hc, H, nclump, ncard, ob, col)
    def lie(p, nm):
        """Sprig grows up along the foliage, so its leaves face the player instead of pointing at them."""
        up = UP-nm*nm.z; up = up.normalized() if up.length > .35 else nm
        return p+nm*.15, (up+nm*.75).normalized(), nm
    points = []
    for j, i in enumerate(pick):                                          # at the tip, or on the leaves if the tip ends inside a clump
        hit = body.ray_cast(spots[j]+tips[j]*(tipr*3), -tips[j], tipr*6); q = hit[0] or spots[j]; out = shell.ray_cast(q+tips[j]*5, -tips[j], 5)
        points.append(lie(out[0], out[1]) if out[0] else (q, (tips[j]+allnormals[i]*.4).normalized(), allnormals[i]))
    core = Vector((0, 0, H-Hc*.85))
    for i in range(len(allspots)):                                        # the rest grow out of the clumps and the middle of branches
        if i in pick: continue
        p = allspots[i]; d = (core-p).normalized(); h = min((q for q in (shell.ray_cast(p-d*3, d), body.ray_cast(p-d*3, d)) if q[0]), key=lambda q: q[3], default=None)
        if h: points.append(lie(h[0], h[1]))
        else: q = body.find_nearest(p); points.append(lie(q[0], allnormals[i]))
    for j, (p, out, face) in enumerate(sorted(points, key=lambda q: -q[0].z), 1):
        e = bpy.data.objects.new(f"LeafSpot_{j:02d}_{name}", None); e.empty_display_type = "ARROWS"; e.empty_display_size = .12
        col.objects.link(e); e.parent = ob; e["face"] = face; e.location = p/3; e.rotation_mode = "QUATERNION"; e.rotation_quaternion = UP.rotation_difference(out)
    return ob, points, lost, shell, fill, cards


def canopy(name, allspots, tips, body, R, Hc, H, nclump, ncard, tree, col):
    """Always-there filler: lumpy clumps inside the crown, plus a few leaf cards in the gaps. Returns both meshes and a ray-cast shell of the clumps."""
    rng = random.Random(21); core = Vector((0, 0, H-Hc*.62)); dirs = []
    for i in range(nclump-1):                                             # ring(s) of clumps around the crown, one on top
        low = i < round((nclump-1)*.62); m = round((nclump-1)*.62); k = i if low else i-m; c = m if low else nclump-1-m; a = 2*math.pi*k/c+(.3 if low else .9)
        dirs.append((a, -.17 if low else .30, .62 if low else .40))
    cen = [core+Vector((math.cos(a)*R*q, math.sin(a)*R*q, z*Hc)) for a, z, q in dirs]+[core+UP*Hc*.42]
    V, F, who = [], [], []
    size = {6: .50, 7: .48, 8: .46, 10: .42, 12: .40}[nclump]*(R+Hc)/2
    def clump(c, r):
        balls = [(c, r*.78)]
        for q in range(7):
            a = q*2.4+rng.uniform(-.3, .3); z = 1-(q+.5)/7*1.7; w = math.sqrt(max(0, 1-z*z)); balls.append((c+Vector((math.cos(a)*w, math.sin(a)*w, z*.8))*r*.52, r*rng.uniform(.44, .56)))
        bm = bmesh.new()
        for o, b in balls: bmesh.ops.create_icosphere(bm, subdivisions=3, radius=b, matrix=Matrix.Translation(o))
        me = bpy.data.meshes.new("c"); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new("c", me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
        for o in bpy.context.selected_objects: o.select_set(False)
        ob.select_set(True); m = ob.modifiers.new("f", "REMESH"); m.mode = "VOXEL"; m.voxel_size = r*.09; bpy.ops.object.modifier_apply(modifier="f")
        m = ob.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = 3; bpy.ops.object.modifier_apply(modifier="s")
        n = sum(len(p.vertices)-2 for p in ob.data.polygons); m = ob.modifiers.new("d", "DECIMATE"); m.ratio = min(1, (235 if nclump > 8 else 190)*min(1, r/size)/n); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d")
        o = len(V); V.extend([v.co.copy() for v in ob.data.vertices]); F.extend([tuple(i+o for i in p.vertices) for p in ob.data.polygons]); who.extend([(c, r)]*len(ob.data.polygons)); bpy.data.objects.remove(ob)
    for c in cen: clump(c, size*rng.uniform(.92, 1.08))
    env = BVHTree.FromPolygons(V, F); zmin = min(v.z for v in V)
    def outside(p):
        """True when p is not under the crown's outer surface, seen from the middle of the crown."""
        d = p-core; L = d.length; u = d/L; h = env.ray_cast(core+u*(L+30), -u, L+30)
        return not h[0] or (h[0]-core).length < L
    bare = [v.co*3 for v in tree.data.vertices if v.co.z*3 > zmin+size*.3 and outside(v.co*3)]      # wood poking out of the crown gets a small clump, so a pruned tree never shows bare stubs
    added = 0
    while bare:
        p = max(bare, key=lambda q: (q-core).length); clump(p+(core-p).normalized()*size*.15, size*.5); added += 1
        bare = [q for q in bare if (q-p).length > size*.55]
    print("CLUMPS", name, "small clumps over bare wood:", added)
    env = BVHTree.FromPolygons(V, F)
    shell = BVHTree.FromPolygons(V, F); span = 3.2+size*1.5
    uv = []
    for f, (c, r) in zip(F, who):                                         # wrap the painted leaves from 6 sides
        nm = (V[f[1]]-V[f[0]]).cross(V[f[2]]-V[f[0]]); ax = max(range(3), key=lambda i: abs(nm[i])); u, v = [(1, 2), (0, 2), (0, 1)][ax]
        sz = max(span, r*2.7); uv += [(min(1, max(0, .5+(V[i][u]-c[u])/sz)), min(1, max(0, .5+(V[i][v]-c[v])/sz))) for i in f]
    both = BVHTree.FromPolygons(V+[v.co*3 for v in tree.data.vertices], F+[tuple(len(V)+i for i in p.vertices) for p in tree.data.polygons])
    def finish(kind, V, F, uv, mat):
        me = bpy.data.meshes.new(kind+"_"+name); me.from_pydata([v/3 for v in V], [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [q for p in uv for q in p]); me.polygons.foreach_set("use_smooth", [True]*len(F)); me.materials.append(mat); me.update()
        ob = bpy.data.objects.new(kind+"_"+name, me); col.objects.link(ob); ob.location = tree.location; return ob
    fill = finish("Filler", V, F, uv, filler_material()); ca = fill.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); ds = [Vector((math.sqrt(1-z*z)*math.cos(i*2.4), math.sqrt(1-z*z)*math.sin(i*2.4), z)) for i in range(48) for z in [(i+.5)/48]]
    for i, p in enumerate(V):
        nm = fill.data.vertices[i].normal; q = UP.rotation_difference(nm); ao = sum(1-h[3]/2.5 for h in (both.ray_cast(p+nm*.06, q@d, 2.5) for d in ds) if h[0])/48
        ca.data[i].color = (*WHITE.lerp(SHADE, min(.6, .55*ao+.20*max(0, .35-nm.z))), 1)
    fill.data.color_attributes.active_color = ca
    # cards: the emptiest places left in the crown
    test = [Vector((math.cos(i*2.4)*math.sqrt(1-z*z)*R*q, math.sin(i*2.4)*math.sqrt(1-z*z)*R*q, 0))+core+UP*z*Hc*.62*q for q in (.55, .70) for i in range(160) for z in [-.35+1.3*(i+.5)/160]]
    CV, CF, CU, put = [], [], [], []; w = size*.50
    tries = 0
    while len(put) < ncard and test and tries < 200:
        tries += 1
        free = [(min([shell.find_nearest(p)[3]]+[(p-q).length*.8 for q in put]), j) for j, p in enumerate(test)]; p = test.pop(max(free)[1])
        q = UP.rotation_difference((p-core).normalized()); a = rng.uniform(0, 6.28); X = q@Vector((math.cos(a), math.sin(a), 0))*w; Y = q@Vector((-math.sin(a), math.cos(a), 0))*w; Z = q@UP*w*.6; o = len(CV)
        if any(outside(v) for v in (p-X-Y-Z, p+X-Y-Z, p+X+Y-Z, p-X+Y-Z, p-Y+Z, p+Y+Z)): continue     # a card sticking out of the crown shows edge-on: skip that spot
        put.append(p)
        CV += [p-X-Y-Z, p-Y+Z, p+X-Y-Z, p+X+Y-Z, p+Y+Z, p-X+Y-Z]; CU_ = [(.02, .02), (.5, .02), (.98, .02), (.98, .98), (.5, .98), (.02, .98)]     # bent down the middle, so it is never edge-on
        for f in ((0, 1, 4), (0, 4, 5), (1, 2, 3), (1, 3, 4)): CF.append(tuple(o+i for i in f)); CU += [CU_[i] for i in f]
    print("CARDS", name, len(put), "of", ncard)
    return fill, finish("Cards", CV, CF, CU, card_material()), shell


def tint_material(name, color, normal, tint, rough):
    """Texture over (one colour x vertex shading). The one colour is MeshPart.Color in Roblox."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = rough; L = nt.links.new
    def img(f, data):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "..", "textures", f)); t.image.pack()
        if data: t.image.colorspace_settings.name = "Non-Color"
        return t
    c = img(color, False); c.image.alpha_mode = "CHANNEL_PACKED"; vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"
    mul, mx = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix"); mul.name = mul.label = "MeshPart.Color"
    for q in (mul, mx): q.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1; mul.inputs[7].default_value = (*tint, 1)
    L(vc.outputs[0], mul.inputs[6]); L(c.outputs[1], mx.inputs[0]); L(mul.outputs[2], mx.inputs[6]); L(c.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs["Base Color"])
    if normal: n = img(normal, True); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = .7; L(n.outputs[0], nm.inputs[1]); L(nm.outputs[0], b.inputs["Normal"])
    return m


def material(): return tint_material("Tree_Bark", f"Tree_Bark_{BARK}_Color.png", f"Tree_Bark_{BARK}_Normal.png", BROWN, .85)
def filler_material(): return tint_material("Tree_Filler", "Tree_Filler_Color.png", None, FILLER, .95)


def card_material():
    if "Tree_Filler_Card" in bpy.data.materials: return bpy.data.materials["Tree_Filler_Card"]
    m = bpy.data.materials.new("Tree_Filler_Card"); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .95
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "..", "textures", "Tree_Filler_Card.png")); t.image.pack(); cut = nt.nodes.new("ShaderNodeMath"); cut.operation = "GREATER_THAN"; cut.inputs[1].default_value = .5
    nt.links.new(t.outputs[0], b.inputs["Base Color"]); nt.links.new(t.outputs[1], cut.inputs[0]); nt.links.new(cut.outputs[0], b.inputs["Alpha"]); return m


def load_sprigs():
    """(vertices in studs, triangles) of each 3-leaf sprig. Triangles at the stem are left out: they are meant to touch the twig."""
    out = {}
    for n in ("Oval", "Chestnut", "WhiteOak", "RedOak", "Jack"):
        with bpy.data.libraries.load(os.path.join(HERE, f"Leaf_{n}.blend")) as (a, b): b.meshes = [f"Leaf_{n}_Sprig"]
        me = b.meshes[0]; me.calc_loop_triangles(); V = np.array([v.co[:] for v in me.vertices])*3
        out[n] = (V, [tuple(t.vertices) for t in me.loop_triangles if np.linalg.norm(V[list(t.vertices)].mean(0)) > .45]); bpy.data.meshes.remove(me)
    return out


def fit_sprigs(ob, sprigs, shell):
    """Turn and tilt every LeafSpot so a +30% sprig of any shape misses the wood and its neighbours. Returns what still touches."""
    S = ob["sprig_scale"]; es = sorted((c for c in ob.children if c.type == 'EMPTY'), key=lambda c: c.name); wood = BVHTree.FromPolygons([v.co*3 for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])
    V = np.vstack([v for v, _ in sprigs.values()]); F, o = [], 0
    for v, f in sprigs.values(): F += [tuple(i+o for i in t) for t in f]; o += len(v)
    def tree_of(e, q, v, f, size): return BVHTree.FromPolygons((v*S*size@np.array(q.to_matrix()).T+np.array(e.location)*3).tolist(), f)
    base = [e.rotation_quaternion.copy() for e in es]; now = [tree_of(e, q, V, F, 1.3) for e, q in zip(es, base)]
    near = [[j for j, b in enumerate(es) if j != i and (a.location-b.location).length*3 < 8*S] for i, a in enumerate(es)]
    tilts = [(0, 0)]+[(t, d) for t in (15, 30) for d in range(0, 360, 60)]
    for sweep in range(3):
        for i, e in enumerate(es):
            best = None; face = Vector(e["face"])
            for t, d in tilts:
                for yaw in range(0, 120, 20):
                    q = base[i]@Quaternion((0, 0, 1), math.radians(d))@Quaternion((1, 0, 0), math.radians(t))@Quaternion((0, 0, 1), math.radians(yaw))
                    b = tree_of(e, q, V, F, 1.3); cost = 2*len(b.overlap(wood))+len(b.overlap(shell))+sum(len(b.overlap(now[j])) for j in near[i])+t*.05+2*(1-abs((q@Vector((0, 1, 0))).dot(face)))
                    if best is None or cost < best[0]: best = (cost, q, b)
                if best[0] <= .5: break
            e.rotation_quaternion = best[1]; now[i] = best[2]
    for e in es: del e["face"]
    res = {}
    for size in (1, 1.3):
        worst = [0, 0, 0]
        for v, f in sprigs.values():
            T = [tree_of(e, e.rotation_quaternion, v, f, size) for e in es]
            worst[0] = max(worst[0], sum(bool(t.overlap(wood)) for t in T)); worst[1] = max(worst[1], sum(bool(T[i].overlap(T[j])) for i in range(len(T)) for j in near[i] if j > i))
            worst[2] = max(worst[2], sum(bool(t.overlap(shell)) for t in T))
        res[size] = worst
    return res


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); mat = material(); x = 0
    im = next(i for i in bpy.data.images if "Bark" in i.name and "Color" in i.name); A = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(A); A = A.reshape(1024, 1024, 4)[..., 3]
    calm = lambda u, v, m, L: float(A[int(v/SHEET*1024):int((v+L)/SHEET*1024)+1, u*128:min(u+m, 8)*128].mean()) if m < 4 else 0
    sprigs = load_sprigs()
    for st in STAGES:
        x += st[2]+1.5; ob, tips, lost, shell, fill, cards = build(st, x, mat, calm); x += st[2]+1.5
        print("TREE", st[0], "tris", len(ob.data.polygons), "spots", len(tips), "size studs", [round(d*3, 1) for d in ob.dimensions], "loose verts dropped", lost, "| filler", len(fill.data.polygons)+len(cards.data.polygons), "| worst shape, sprigs touching [wood, each other, clumps]:", {} if os.environ.get("QUICK") else fit_sprigs(ob, sprigs, shell))
    for i in bpy.data.images: i.filepath = "//../textures/"+os.path.basename(i.filepath.replace("\\", "/"))
    bpy.ops.wm.save_as_mainfile(filepath=os.environ.get("OUT", os.path.join(HERE, "Trees.blend")))
