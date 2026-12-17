"""Check meshes against the Blender Modeling Guide. Prints PASS/FAIL per rule; exit code 1 if any fail."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import _common as c

LIMIT = 20000
# (vertices, triangles) of Blender's default primitives.
# shortcut: only default segment counts are recognised, add a pair if you use other ones.
PRIMITIVES = {(4, 2): "plane", (8, 12): "cube", (482, 960): "UV sphere", (42, 80): "ico sphere",
              (64, 124): "cylinder", (33, 62): "cone", (576, 1152): "torus"}
DEFAULT_NAME = re.compile(r"^(Cube|Sphere|Icosphere|Cylinder|Cone|Torus|Plane|Circle|Grid|Suzanne)(\.\d+)?$")

p = c.parser(__doc__)
p.add_argument("--tolerance", type=float, default=0.15, help="how far a colour may be from the palette, 0-1 (default 0.15)")
p.add_argument("--coverage", type=float, default=0.9, help="share of a texture that must match (default 0.9)")
p.add_argument("--allow", default="", help="extra approved hex colours for this model only, e.g. BEE5FF,8747F0")
args = c.parse(p)
PALETTE = np.array([c.hex_to_srgb(h) for h in c.palette() + [h for h in args.allow.split(",") if h]])


def leftover_primitives(obj, mesh):
    if DEFAULT_NAME.match(obj.name):
        return ["default name"]
    parent = list(range(len(mesh.vertices)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for e in mesh.edges:
        parent[root(e.vertices[0])] = root(e.vertices[1])
    verts, tris = {}, {}
    for i in range(len(parent)):
        verts[root(i)] = verts.get(root(i), 0) + 1
    for t in mesh.loop_triangles:
        r = root(t.vertices[0])
        tris[r] = tris.get(r, 0) + 1
    return sorted({PRIMITIVES[k] for k in ((verts[r], tris.get(r, 0)) for r in verts) if k in PRIMITIVES})


def match(colours):
    """Share of sRGB colours that sit close to a palette colour."""
    dist = np.linalg.norm(colours[:, None, :] - PALETTE[None], axis=2).min(axis=1) / 3 ** 0.5
    return float((dist <= args.tolerance).mean())


def texture_colours(mesh, slot, image, tint=None):
    """Colours at random points on the mesh, so unused texture space is ignored.
    tint: linear colour showing through the image's alpha, like MeshPart.Color with AlphaMode Overlay,
    or (vertex shading attribute, linear colour) for trees: the two are multiplied."""
    tris = [t for t in mesh.loop_triangles if t.material_index == slot]
    if not tris or not mesh.uv_layers.active or not image.size[0]:
        return None
    uv = np.empty(len(mesh.loops) * 2, np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    corner = uv.reshape(-1, 2)[np.array([t.loops[:] for t in tris])]
    area = np.array([t.area for t in tris])
    rng = np.random.default_rng(0)
    pick, spot = rng.choice(len(tris), 5000, p=area / area.sum()), rng.dirichlet((1, 1, 1), 5000)[:, :, None]
    point = (corner[pick] * spot).sum(axis=1) % 1
    if tint is not None and isinstance(tint[0], str):
        layer = mesh.color_attributes.get(tint[0])
        if not layer or layer.domain != "POINT":
            return None
        col = np.array([v.color[:3] for v in layer.data])
        shade = tint[1]
        tint = (col[np.array([t.vertices[:] for t in tris])[pick]] * spot).sum(axis=1) * np.array(shade)
    w, h = image.size
    px = np.empty(w * h * image.channels, np.float32)
    image.pixels.foreach_get(px)
    px = px.reshape(h, w, image.channels)
    hit = px[(point[:, 1] * h).astype(int) % h, (point[:, 0] * w).astype(int) % w]
    if tint is None or image.channels < 4:
        return hit[:, :3]
    alpha = hit[:, 3:]
    return np.array([c.to_srgb(v) for v in np.array([c.to_linear(v) for v in hit[:, :3]]) * alpha + np.array(tint) * (1 - alpha)])


def palette_problems(obj, mesh):
    if not any(s.material for s in obj.material_slots):
        return ["no material"]
    used, bad = {t.material_index for t in mesh.loop_triangles}, []
    for i, slot in enumerate(obj.material_slots):
        mat = slot.material
        if i not in used or not mat:
            continue
        nodes = mat.node_tree.nodes if mat.node_tree else []
        bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            bad.append(f"{mat.name}: no Principled shader to read")
            continue
        base = bsdf.inputs["Base Color"]
        if not base.is_linked:
            share = match(np.array([c.to_srgb(base.default_value[:3])]))
        else:
            node, tint = base.links[0].from_node, None
            if node.type == "MIX" and node.inputs[7].is_linked:  # tinted leaf: A = tint colour, B = overlay image
                tint = node.inputs[6].default_value[:3]
                if node.inputs[6].is_linked:  # tree: A = vertex shading x one colour
                    mul = node.inputs[6].links[0].from_node
                    tint = (mul.inputs[6].links[0].from_node.layer_name, mul.inputs[7].default_value[:3])
                node = node.inputs[7].links[0].from_node
            if node.type != "TEX_IMAGE" or not node.image:
                bad.append(f"{mat.name}: colour isn't a baked image")
                continue
            colours = texture_colours(mesh, i, node.image, tint)
            if colours is None:
                bad.append(f"{mat.name}: texture or UVs missing")
                continue
            share = match(colours)
        if share < args.coverage:
            bad.append(f"{mat.name}: {share:.0%} on palette")
    return bad


fails = {"no leftover primitives": [], "smooth shading": [], f"under {LIMIT:,} triangles": [], "palette colours": []}
prim, smooth, budget, colour = fails.values()
objs = c.targets(args.objects)
for obj in objs:
    with c.evaluated(obj) as mesh:
        if found := leftover_primitives(obj, mesh):
            prim.append(f"{obj.name} ({', '.join(found)})")
        if flat := sum(not f.use_smooth for f in mesh.polygons):
            smooth.append(f"{obj.name} ({flat} flat faces)")
        if len(mesh.loop_triangles) >= LIMIT:
            budget.append(f"{obj.name} ({len(mesh.loop_triangles):,})")
        colour += [f"{obj.name} ({b})" for b in palette_problems(obj, mesh)]
for rule, bad in fails.items():
    print(f"{'FAIL' if bad else 'PASS'}  {rule}" + (": " + "; ".join(bad) if bad else ""))
print(f"Checked {len(objs)}: {', '.join(o.name for o in objs)}")
sys.stdout.flush()
if any(fails.values()):
    sys.exit(1)
