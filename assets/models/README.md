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

| `Path_*_Top`, `Plaza_Floor_Studs` | White | Overlay (solid) | Off |
| Other plaza, fountain, stall and farmer parts | White | Overlay (solid) | Off |
| `Stall_Feet`, `Stall_Awning_Stripes`, `Farmer_Hat_Band` | The shop colour, see below | No texture | Off |

- **Shop colours:** Tree #4FBF3A, Upgrade #FF9F45, Fertilizer #FFD93D, Robux #A56BFF.
- **Leaf colours:** Green #7ED957, Yellow #FFD93D, Red #F0445A, Purple #8747F0, Gold #FFA51F.
- **Plot colours:** pink #FF8FC7, yellow #FFD93D, sky blue #6EC6FF, orange #FF9F45, purple #A56BFF.

## Files

### Player trees

| File | Size in studs (X x Y x Z) | Triangles | Parts inside | Textures |
|---|---|---:|---|---|
| `Tree_Sapling.fbx` | 5.3 x 5.5 x 4.9 | 3,960 | `Tree_Sapling` 1,914<br>`Filler_Sapling` 2,030<br>`Cards_Sapling` 16 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png`<br>`Tree_Filler_Card.png` |
| `Tree_Sprigling.fbx` | 8.3 x 8.9 x 8.4 | 5,548 | `Tree_Sprigling` 3,022<br>`Filler_Sprigling` 2,502<br>`Cards_Sprigling` 24 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png`<br>`Tree_Filler_Card.png` |
| `Tree_Youngwood.fbx` | 12.3 x 11.8 x 12.6 | 8,110 | `Tree_Youngwood` 4,924<br>`Filler_Youngwood` 3,154<br>`Cards_Youngwood` 32 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png`<br>`Tree_Filler_Card.png` |
| `Tree_Oakheart.fbx` | 16.7 x 15.4 x 16.5 | 11,492 | `Tree_Oakheart` 6,730<br>`Filler_Oakheart` 4,714<br>`Cards_Oakheart` 48 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png`<br>`Tree_Filler_Card.png` |
| `Tree_GrandElder.fbx` | 21.1 x 20.0 x 21.3 | 15,118 | `Tree_GrandElder` 9,060<br>`Filler_GrandElder` 5,994<br>`Cards_GrandElder` 64 | `Tree_Bark_SoftStrokes_Color.png`<br>`Tree_Bark_SoftStrokes_Normal.png`<br>`Tree_Filler_Color.png`<br>`Tree_Filler_Card.png` |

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

### Paths and plaza

| File | Size in studs (X x Y x Z) | Triangles | Parts inside | Textures |
|---|---|---:|---|---|
| `Path_Ring.fbx` | 37.6 x 1.2 x 16.5 | 738 | `Path_Ring_Edge` 690<br>`Path_Ring_Top` 48 | `World_Props_Color.png`<br>`Plot_Props_Normal.png`<br>`Path_Studs_Color.png` |
| `Path_Plot.fbx` | 21.6 x 1.2 x 57.5 | 1,230 | `Path_Plot_Edge` 1,150<br>`Path_Plot_Top` 80 | `World_Props_Color.png`<br>`Plot_Props_Normal.png`<br>`Path_Studs_Color.png` |
| `Plaza_Floor.fbx` | 82.0 x 0.4 x 82.0 | 2,016 | `Plaza_Floor_Studs` 288<br>`Plaza_Floor_Trim` 1,728 | `Path_Studs_Color.png`<br>`World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Plaza_Edge.fbx` | 25.9 x 1.1 x 10.9 | 168 | `Plaza_Edge` 168 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |

### Fountain

| File | Size in studs (X x Y x Z) | Triangles | Parts inside | Textures |
|---|---|---:|---|---|
| `Plaza_Fountain.fbx` | 19.4 x 18.0 x 19.4 | 5,972 | `Fountain_Basin` 2,328<br>`Fountain_Stem` 1,072<br>`Fountain_Top` 928<br>`Fountain_Water` 1,644 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |

### Shop stalls

| File | Size in studs (X x Y x Z) | Triangles | Parts inside | Textures |
|---|---|---:|---|---|
| `Stall_Shared.fbx` | 19.0 x 20.8 x 11.9 | 5,584 | `Stall_Awning_Cream` 960<br>`Stall_Awning_Stripes` 816<br>`Stall_Feet` 956<br>`Stall_Frame` 2,320<br>`Stall_Sign` 532 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Stall_Tree.fbx` | 11.0 x 22.2 x 5.0 | 2,290 | `Stall_Goods_Tree` 1,750<br>`Stall_Topper_Tree` 540 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Stall_Upgrade.fbx` | 10.8 x 22.2 x 4.0 | 798 | `Stall_Goods_Upgrade` 690<br>`Stall_Topper_Upgrade` 108 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Stall_Fertilizer.fbx` | 10.7 x 22.0 x 5.3 | 2,085 | `Stall_Goods_Fertilizer` 1,567<br>`Stall_Topper_Fertilizer` 518 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Stall_Robux.fbx` | 10.2 x 22.3 x 5.2 | 2,384 | `Stall_Goods_Robux` 1,692<br>`Stall_Topper_Robux` 692 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |

### Farmers

| File | Size in studs (X x Y x Z) | Triangles | Parts inside | Textures |
|---|---|---:|---|---|
| `Farmer_Hat.fbx` | 3.4 x 1.5 x 3.4 | 788 | `Farmer_Hat` 644<br>`Farmer_Hat_Band` 144 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Farmer_Overalls.fbx` | 2.4 x 2.2 x 1.7 | 1,236 | `Farmer_Overalls_LeftLowerLeg` 108<br>`Farmer_Overalls_LeftUpperLeg` 108<br>`Farmer_Overalls_LowerTorso` 196<br>`Farmer_Overalls_RightLowerLeg` 108<br>`Farmer_Overalls_RightUpperLeg` 108<br>`Farmer_Overalls_UpperTorso` 608 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Farmer_Boot.fbx` | 1.3 x 1.5 x 2.0 | 244 | `Farmer_Boot` 244 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Farmer_Item_Fertilizer.fbx` | 2.0 x 2.4 x 2.1 | 518 | `Farmer_Item_Fertilizer` 518 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Farmer_Item_Robux.fbx` | 1.7 x 2.0 x 1.7 | 564 | `Farmer_Item_Robux` 564 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Farmer_Item_Tree.fbx` | 2.0 x 2.0 x 1.4 | 503 | `Farmer_Item_Tree` 503 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |
| `Farmer_Item_Upgrade.fbx` | 1.4 x 3.4 x 0.4 | 164 | `Farmer_Item_Upgrade` 164 | `World_Props_Color.png`<br>`Plot_Props_Normal.png` |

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
