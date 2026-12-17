# +1 Leaf

A Roblox idle game: grow a tree, prune its leaves, sell them, buy a better tree.

## Folders
- `src/`: game scripts, synced to Studio by Rojo (`server`, `client`, `shared`)
- `assets/figcraft/references/`: reference sheets
- `assets/blender/`: Blender sources
- `assets/models/`: finished FBX files, with import steps in its README
- `assets/textures/`: textures
- `scripts/blender/`: export and check scripts
- `scripts/studio/`: setup script to run in Studio after an import

## Run
1. `rojo serve`
2. Open the place in Roblox Studio and connect the Rojo plugin.

The map is saved in the Roblox place, not in this repo, so `rojo build` alone won't include it.
