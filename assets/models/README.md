# +1 Leaf models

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

- **Leaf colours:** Green #7ED957, Yellow #FFD93D, Red #F0445A, Purple #8747F0, Gold #FFA51F.
- **Plot colours:** pink #FF8FC7, yellow #FFD93D, sky blue #6EC6FF, orange #FF9F45, purple #A56BFF.

## Files

### Player trees

| File | Size in studs (X x Y x Z) | Triangles | Parts inside | Textures |
|---|---|---:|---|---|
| `Tree_Sapling.fbx` | 5.0 x 5.5 x 4.9 | 3,070 | `Tree_Sapling` 1,914<br>`Filler_Sapling` 1,140<br>`Cards_Sapling` 16 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png`<br>`Tree_Filler_Card.png` |
| `Tree_Sprigling.fbx` | 8.3 x 8.9 x 8.3 | 4,376 | `Tree_Sprigling` 3,022<br>`Filler_Sprigling` 1,330<br>`Cards_Sprigling` 24 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png`<br>`Tree_Filler_Card.png` |
| `Tree_Youngwood.fbx` | 12.3 x 11.8 x 12.3 | 6,476 | `Tree_Youngwood` 4,924<br>`Filler_Youngwood` 1,520<br>`Cards_Youngwood` 32 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png`<br>`Tree_Filler_Card.png` |
| `Tree_Oakheart.fbx` | 15.9 x 15.4 x 15.9 | 9,118 | `Tree_Oakheart` 6,730<br>`Filler_Oakheart` 2,340<br>`Cards_Oakheart` 48 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png`<br>`Tree_Filler_Card.png` |
| `Tree_GrandElder.fbx` | 20.4 x 20.0 x 20.8 | 11,932 | `Tree_GrandElder` 9,060<br>`Filler_GrandElder` 2,808<br>`Cards_GrandElder` 64 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png`<br>`Tree_Filler_Card.png` |

### Leaves

| File | Size in studs (X x Y x Z) | Triangles | Parts inside | Textures |
|---|---|---:|---|---|
| `Leaf_Oval.fbx` | 0.8 x 1.2 x 0.1 | 30 | `Leaf_Oval` 30 | `Leaf_Oval_Tint.png` |
| `Leaf_Oval_Sprig.fbx` | 1.5 x 1.9 x 2.7 | 90 | `Leaf_Oval_Sprig` 90 | `Leaf_Oval_Tint.png` |
| `Leaf_Chestnut.fbx` | 0.7 x 1.2 x 0.1 | 56 | `Leaf_Chestnut` 56 | `Leaf_Chestnut_Tint.png` |
| `Leaf_Chestnut_Sprig.fbx` | 1.4 x 1.9 x 2.7 | 168 | `Leaf_Chestnut_Sprig` 168 | `Leaf_Chestnut_Tint.png` |
| `Leaf_WhiteOak.fbx` | 1.0 x 1.2 x 0.1 | 50 | `Leaf_WhiteOak` 50 | `Leaf_WhiteOak_Tint.png` |
| `Leaf_WhiteOak_Sprig.fbx` | 1.7 x 1.9 x 2.7 | 150 | `Leaf_WhiteOak_Sprig` 150 | `Leaf_WhiteOak_Tint.png` |
| `Leaf_RedOak.fbx` | 1.0 x 1.2 x 0.1 | 50 | `Leaf_RedOak` 50 | `Leaf_RedOak_Tint.png` |
| `Leaf_RedOak_Sprig.fbx` | 1.7 x 1.9 x 2.8 | 150 | `Leaf_RedOak_Sprig` 150 | `Leaf_RedOak_Tint.png` |
| `Leaf_Jack.fbx` | 1.0 x 1.2 x 0.1 | 38 | `Leaf_Jack` 38 | `Leaf_Jack_Tint.png` |
| `Leaf_Jack_Sprig.fbx` | 1.7 x 1.9 x 2.7 | 114 | `Leaf_Jack_Sprig` 114 | `Leaf_Jack_Tint.png` |

### Plot

| File | Size in studs (X x Y x Z) | Triangles | Parts inside | Textures |
|---|---|---:|---|---|
| `Plot_Base.fbx` | 56.0 x 3.0 x 56.0 | 7,484 | `Plot_Base_Details` 2,052<br>`Plot_Base_Grass` 384<br>`Plot_Base_Rings` 3,648<br>`Plot_Base_Soil` 1,400 | `Plot_Props_Color.png`<br>`Plot_Props_Normal.png`<br>`Plot_Grass_Color.png`<br>`Plot_Grass_Normal.png`<br>`Plot_Soil_Color.png`<br>`Plot_Soil_Normal.png` |
| `Plot_Fence.fbx` | 53.8 x 6.2 x 52.8 | 8,246 | `Fence_Cap` x13, 154 each<br>`Fence_Post` x13, 196 each<br>`Fence_Segment` x11, 336 each | `Plot_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Plot_Sign.fbx` | 13.2 x 10.2 x 1.9 | 1,240 | `Plot_Sign_Cap` x2, 154 each<br>`Plot_Sign_Face` 108<br>`Plot_Sign_Frame` 824 | `Plot_Props_Color.png`<br>`Plot_Props_Normal.png` |

### Scatter trees

| File | Size in studs (X x Y x Z) | Triangles | Parts inside | Textures |
|---|---|---:|---|---|
| `Scatter_Round.fbx` | 6.3 x 10.6 x 5.2 | 714 | `Scatter_Round_Wood` 326<br>`Scatter_Round_Leaves` 388 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png` |
| `Scatter_Twin.fbx` | 8.9 x 12.0 x 5.6 | 968 | `Scatter_Twin_Wood` 386<br>`Scatter_Twin_Leaves` 582 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png` |
| `Scatter_Wide.fbx` | 11.7 x 12.0 x 7.5 | 1,452 | `Scatter_Wide_Wood` 482<br>`Scatter_Wide_Leaves` 970 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png` |
| `Scatter_Tall.fbx` | 6.5 x 15.8 x 5.9 | 1,214 | `Scatter_Tall_Wood` 438<br>`Scatter_Tall_Leaves` 776 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png` |
| `Scatter_Blossom.fbx` | 9.1 x 11.7 x 5.9 | 1,222 | `Scatter_Blossom_Wood` 446<br>`Scatter_Blossom_Leaves` 776 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png` |

## Good to know

- **Origins.** Trees: centre of the trunk at ground level (roots go below it). Leaves and sprigs: the stem.
  `Plot_Base`, `Plot_Fence` and `Plot_Sign` all share the plot's centre at floor level, so put all three at the same CFrame.
- **Plot front.** The entrance and sign are on the plot's front (-Z). Turn that side towards the plaza.
- **Sign text.** `Plot_Sign_Face` is a separate part so a SurfaceGui can go on its front.
- **Sapling and Sprigling size.** The setup script makes the Sapling 1.5x and the Sprigling 1.15x bigger than their FBX. `ModelPoints.luau` already includes that.
- **Sprigs** are three leaves on one stem. The trees' leaf spots are made for sprigs.
- **Leaf spots and the tree spot** are not in the FBX files. Use `src/shared/ModelPoints.luau`.
- **Plot grass** has no normal map in Studio: the grass turned plain white with it. The script removes it.
- **Left out on purpose:** `Preview_` objects, high-detail versions, and planters (not made yet).
