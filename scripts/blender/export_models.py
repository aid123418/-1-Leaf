"""Export every finished +1 Leaf model to assets/models/, and write ModelPoints.luau and the README.

Opens the .blend files itself and never saves them. Run from the project folder:
  blender.exe -b --factory-startup --python-exit-code 1 --python scripts/blender/export_models.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from bpy_extras.io_utils import axis_conversion
import _common as c

STUDS = 3.0                                            # studs per metre
BLEND, TEX = (os.path.join(c.ROOT, "assets", d) for d in ("blender", "textures"))
OUT = os.path.join(c.ROOT, "assets", "models")
POINTS = os.path.join(c.ROOT, "src", "shared", "ModelPoints.luau")
TO_ROBLOX = axis_conversion(to_forward="Z", to_up="Y")  # must match axis_forward / axis_up in fbx()

STAGES = ("Sapling", "Sprigling", "Youngwood", "Oakheart", "GrandElder")
STUDIO_SCALE = {"Sapling": 1.5, "Sprigling": 1.15}                         # resized in Studio, so leaf spots grow too; must match setup_models.luau
SPOTS = dict(zip(STAGES, (10, 20, 35, 50, 70)))
LEAVES = ("Oval", "Chestnut", "WhiteOak", "RedOak", "Jack")
SCATTER = ("Round", "Twin", "Wide", "Tall", "Blossom")
# material in the .blend -> textures to embed
LOOK = {
    "Tree_Bark": ("Tree_Bark_SoftStrokes_Color.png", "Tree_Bark_SoftStrokes_Normal.png"),
    "Tree_Filler": ("Tree_Filler_Color.png",),
    "Tree_Filler_Blossom": ("Tree_Filler_Color.png",),
    "Tree_Filler_Card": ("Tree_Filler_Card.png",),
    "Plot_Cap": (),
    "World_Props": ("World_Props_Color.png", "Plot_Props_Normal.png"),  # one atlas for plaza, stalls, farmers, fountain
    "Path_Studs": ("Path_Studs_Color.png",),
    "Stall_Tint": (),
    **{f"Plot_{n}": (f"Plot_{n}_Color.png", f"Plot_{n}_Normal.png") for n in ("Props", "Soil", "Grass")},
    **{f"Leaf_{n}_Tint_Green": (f"Leaf_{n}_Tint.png",) for n in LEAVES},
}
README = """# +1 Leaf models

One FBX per model, ready for the Studio importer. Textures are packed inside each FBX; the loose copies are in
`assets/textures/`. 1 unit = 1 stud.

Made by `scripts/blender/export_models.py`, which also writes this page and `src/shared/ModelPoints.luau`.
Don't edit either by hand. Change the Blender file, then run the script again.

## Importer settings

| Setting | Value | Why |
|---|---|---|
| Scale Unit | Stud | The files are already in studs |
| World Forward / World Up | Front / Top | Keeps the fronts facing the right way |
| Import Only As Model | On | Keeps the parts of one model together |
| Set Pivot to Scene Origin | On | Leaf spots are measured from this point |
| Merge Meshes | Off | Each part needs its own colour |
| Ignore Vertex Colors | Off | They hold the soft shading on wood and leaves |
| Anchored | **On** (it starts off) | Otherwise the models fall over |

**Then run the setup script.** Models always arrive grey, unanchored and stacked in one spot, because an FBX can't
carry those settings. Paste all of `scripts/studio/setup_models.luau` into Studio's Command Bar. It applies the table
below, anchors everything and lines the models up in `Workspace.ImportedModels`, outside the map at (0, 0, 900).

After importing, compare the model's size with the tables below. If it is about 100 times off, the scale is wrong.

## Tint settings

The setup script does this for you. The colour goes on the MeshPart, and the AlphaMode on its SurfaceAppearance.
A `TextureID` alone looks wrong, because it ignores the see-through parts. With `Overlay`, the see-through parts of
the texture show the MeshPart colour, so one texture works for every colour.

| Parts | MeshPart.Color | AlphaMode | DoubleSided |
|---|---|---|---|
| `Tree_*`, `Scatter_*_Wood` | #B5733C | Overlay | Off |
| `Filler_*`, `Scatter_*_Leaves` | #58A84B | Overlay | Off |
| `Scatter_Blossom_Leaves` | #FF8FC7 | Overlay | Off |
| `Cards_*` | White (the green is in the texture) | Transparency | On |
| `Leaf_*` | The leaf colour, see below | Overlay | On |
| `Plot_Base_*`, `Fence_Segment`, `Fence_Post`, `Plot_Sign_Frame`, `Plot_Sign_Face` | White (not tinted) | Overlay (the textures are solid) | Off |
| `Fence_Cap`, `Plot_Sign_Cap` | The plot's own colour, see below | No texture | Off |

| `Path_*_Top`, `Plaza_Floor_Studs` | White | Overlay (solid) | Off |
| Other plaza, fountain, stall and farmer parts | White | Overlay (solid) | Off |
| `Stall_Feet`, `Stall_Awning_Stripes`, `Farmer_Hat_Band` | The shop colour, see below | No texture | Off |

- **Shop colours:** Tree #4FBF3A, Upgrade #FF9F45, Fertilizer #FFD93D, Robux #A56BFF.
- **Leaf colours:** Green #7ED957, Yellow #FFD93D, Red #F0445A, Purple #8747F0, Gold #FFA51F.
- **Plot colours:** pink #FF8FC7, yellow #FFD93D, sky blue #6EC6FF, orange #FF9F45, purple #A56BFF.

## Files

{{FILES}}

## Good to know

- **Origins.** Trees: centre of the trunk at ground level (roots go below it). Leaves and sprigs: the stem.
  `Plot_Base`, `Plot_Fence` and `Plot_Sign` all share the plot's centre at floor level, so put all three at the same CFrame.
- **Plot front.** The entrance and sign are on the plot's front (-Z). Turn that side towards the plaza.
- **Sign text.** `Plot_Sign_Face` is a separate part so a SurfaceGui can go on its front.
- **Sapling and Sprigling size.** The setup script makes the Sapling 1.5x and the Sprigling 1.15x bigger than their FBX. `ModelPoints.luau` already includes that.
- **Sprigs** are three leaves on one stem. The trees' leaf spots are made for sprigs.
- **Leaf spots and the tree spot** are not in the FBX files. Use `src/shared/ModelPoints.luau`.
- **Plot grass** has no normal map in Studio: the grass turned plain white with it. The script removes it.
- **Stalls** are `Stall_Shared` (frame, awning, sign) plus one `Stall_<Shop>` (topper and goods) at the same CFrame.
- **Farmers** keep the R15 body: `Farmer_Overalls` parts each match one R15 body part, `Farmer_Boot` goes on both feet, and one `Farmer_Item_<Shop>` in the hand.
- **Left out on purpose:** `Preview_` objects, high-detail versions, and planters (not made yet).
"""


def simple_material(old):
    """Same name, but with the texture plugged straight in: FBX can't store the tint mixing."""
    textures = LOOK[old.name]
    old["look"] = name = old.name
    if not textures:
        return
    old.name += "_old"
    mat = bpy.data.materials.new(name.replace("_Tint_Green", ""))
    mat["look"] = name
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.9
    for i, file in enumerate(textures):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(os.path.join(TEX, file), check_existing=True)
        if i == 0:
            links.new(node.outputs[0], shader.inputs["Base Color"])
        else:
            node.image.colorspace_settings.name = "Non-Color"
            bump = nodes.new("ShaderNodeNormalMap")
            links.new(node.outputs[0], bump.inputs["Color"])
            links.new(bump.outputs[0], shader.inputs["Normal"])
    old.user_remap(mat)


def fbx(name, objects):
    """Write NAME.fbx with meshes only. Returns the README rows, one per different part."""
    rows, corners = {}, []
    bpy.context.view_layer.update()
    for o in objects:
        assert o.type == "MESH" and not o.name.startswith("Preview_") and len(o.data.materials) == 1, o.name
        look = o.data.materials[0]["look"]
        with c.evaluated(o) as mesh:
            tris = len(mesh.loop_triangles)
            corners += [TO_ROBLOX @ (o.matrix_world @ v.co) * STUDS for v in mesh.vertices]
        part = o.name.rstrip("0123456789").rstrip("_")
        row = rows.setdefault(part, [0, tris, look])
        assert row[1:] == [tris, look], o.name
        row[0] += 1
        assert tris <= 20000, o.name
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.hide_viewport = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    with c.quiet():
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={"MESH"},
            global_scale=STUDS, apply_scale_options="FBX_SCALE_UNITS", axis_forward="Z", axis_up="Y",
            add_leaf_bones=False, bake_anim=False, path_mode="COPY", embed_textures=True,
            use_mesh_modifiers=True, use_triangles=True, colors_type="SRGB")
    size = [max(v[i] for v in corners) - min(v[i] for v in corners) for i in range(3)]
    return name, rows, " x ".join(f"{v:.1f}" for v in size)


def open_blend(name):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, name + ".blend"))
    for mat in [m for m in bpy.data.materials if m.name in LOOK]:
        simple_material(mat)
    return bpy.data.objects


def vec(v):
    return "Vector3.new(%s)" % ", ".join("%g" % (round(x, 4) + 0.0) for x in v)


os.makedirs(OUT, exist_ok=True)
groups, lua = {}, []

ob = open_blend("Trees")
groups["Player trees"] = files = []
lua.append("\tTrees = {")
for s in STAGES:
    tree = ob[f"Tree_{s}"]
    spots = sorted((k for k in tree.children if k.name.startswith("LeafSpot_")), key=lambda k: k.name)
    assert len(spots) == SPOTS[s], s
    grow = STUDIO_SCALE.get(s, 1)
    lua += [f"\t\t{s} = {{", f"\t\t\tSprigScale = {tree['sprig_scale'] * grow:.3g},", "\t\t\tLeafSpots = {"]
    for e in spots:
        local = tree.matrix_world.inverted() @ e.matrix_world
        turn = TO_ROBLOX @ local.to_3x3().normalized() @ TO_ROBLOX.inverted()
        lua.append("\t\t\t\tCFrame.fromMatrix(%s, %s, %s)," % tuple(
            vec(v) for v in (TO_ROBLOX @ local.translation * STUDS * grow, turn.col[0], turn.col[1])))
    lua += ["\t\t\t},", "\t\t},"]
    parts = [ob[f"{k}_{s}"] for k in ("Tree", "Filler", "Cards")]
    for o in parts:
        o.location = (0, 0, 0)
    files.append(fbx(f"Tree_{s}", parts))
lua.append("\t},")

groups["Leaves"] = files = []
for n in LEAVES:
    ob = open_blend(f"Leaf_{n}")
    for name in (f"Leaf_{n}", f"Leaf_{n}_Sprig"):
        ob[name].location = (0, 0, 0)
        files.append(fbx(name, [ob[name]]))

ob = open_blend("Plot")
spot = ob["TreeSpot"].matrix_world.translation * STUDS
lua += ["\tPlot = {", f"\t\tTreeSpot = CFrame.new({vec(TO_ROBLOX @ spot)}),", "\t},"]
groups["Plot"] = [fbx(n, sorted((o for o in bpy.data.collections[n].objects if o.type == "MESH"), key=lambda o: o.name))
                  for n in ("Plot_Base", "Plot_Fence", "Plot_Sign")]

ob = open_blend("Scatter_Trees")
groups["Scatter trees"] = files = []
for n in SCATTER:
    parts = [ob[f"Scatter_{n}_{k}"] for k in ("Wood", "Leaves")]
    for o in parts:
        o.location = (0, 0, 0)
    files.append(fbx(f"Scatter_{n}", parts))

ob = open_blend("Plaza")
col = lambda n: sorted((o for o in bpy.data.collections[n].objects if o.type == "MESH"), key=lambda o: o.name)
groups["Paths and plaza"] = [fbx(n, col(n)) for n in ("Path_Ring", "Path_Plot", "Plaza_Floor", "Plaza_Edge")]
groups["Fountain"] = [fbx("Plaza_Fountain", col("Plaza_Fountain"))]
groups["Shop stalls"] = [fbx(n, col(n)) for n in ("Stall_Shared", "Stall_Tree", "Stall_Upgrade", "Stall_Fertilizer", "Stall_Robux")]
groups["Farmers"] = [fbx("Farmer_Hat", [ob["Farmer_Hat"], ob["Farmer_Hat_Band"]]),
                     fbx("Farmer_Overalls", [o for o in col("Farmer_Outfit") if o.name.startswith("Farmer_Overalls")]),
                     fbx("Farmer_Boot", [ob["Farmer_Boot"]])] + [fbx(o.name, [o]) for o in col("Farmer_Items")]

with open(POINTS, "w", encoding="utf-8", newline="\n") as f:
    f.write("""--!strict
-- Generated by scripts/blender/export_models.py. Don't edit by hand: run the script again.
-- Everything is in studs, measured from the model's origin (its pivot).
-- LeafSpots: sprig:PivotTo(tree:GetPivot() * spot). The sprig's stem lands on the spot and it grows the right way.
-- SprigScale: how much bigger the sprigs are on that tree.
-- TreeSpot: the top of the soil, where the tree's pivot goes: plot:GetPivot() * plotPoints.TreeSpot

return {
""" + "\n".join(lua) + "\n}\n")

table = []
for title, files in groups.items():
    table += [f"### {title}", "", "| File | Size in studs (X x Y x Z) | Triangles | Parts inside | Textures |", "|---|---|---:|---|---|"]
    for name, rows, size in files:
        total = sum(n * t for n, t, _ in rows.values())
        inside = "<br>".join(f"`{p}`" + (f" x{n}, {t:,} each" if n > 1 else f" {t:,}") for p, (n, t, _) in rows.items())
        textures = dict.fromkeys(t for _, _, look in rows.values() for t in LOOK[look])
        table.append(f"| `{name}.fbx` | {size} | {total:,} | {inside} | {'<br>'.join(f'`{t}`' for t in textures)} |")
    table.append("")

with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write(README.replace("{{FILES}}", "\n".join(table).rstrip()))
print("Exported", sum(map(len, groups.values())), "FBX files to", OUT)
