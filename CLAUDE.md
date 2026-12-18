# +1 Leaf

A Roblox "grow-a-garden"-style idle game. Each player has a tree that grows leaves.
Players prune leaves, sell them for Tree Bucks, and spend Tree Bucks on better trees.
5 players per server, one plot each.

## Who I am
I'm a beginner. Explain what you build in plain language and tell me how to test it.
Keep replies short. Propose a short plan and wait for my approval before big changes.
One feature at a time.

## Folder rule (applies to every task)
Only open and target the folders and files the current task needs. Do not scan the
whole project or the whole vault. Do not open `LihFolk Vault V2/` unless a note links to
a specific file in it. Ask me if you're not sure which folder a task needs.

## Workflow rules
- Rojo project: write and edit scripts as FILES on disk. Do NOT edit scripts inside
  Studio through MCP, because Rojo can overwrite those edits.
- Use the Studio MCP tools for: inspecting the place, playtesting, reading the Output
  log, and building map objects (plots, shop stalls, NPCs).
- Folders (verify against default.project.json before assuming):
  src/server (Scripts, *.server.luau), src/client (LocalScripts, *.client.luau),
  src/shared (ModuleScripts, *.luau).
- Put all tunable numbers in src/shared/Config.luau so I can rebalance without code changes.
- Before writing Roblox API code, check current best practices. Do not use deprecated
  APIs (use task.wait, never wait()).
- Build loop for every feature: plan -> I approve -> build -> playtest -> update the vault.

## GitHub
- Repo: https://github.com/aid123418/-1-Leaf (branch main). Only commit and push when I ask.
- Never commit or push `vault/`, `.lihfolk/`, `.claude/` or `LihFolk Vault V2/`. They are in
  .gitignore. Stage only game files (src, assets, default.project.json, rokit.toml,
  README.md, .gitignore, CLAUDE.md), not `git add -A` blindly.

## Core rules (non-negotiable)
- The SERVER owns all game state: leaves, Tree Bucks, tier, upgrades. Clients only
  display it and send requests.
- Every RemoteEvent handler validates on the server: the player owns that tree, the
  request is allowed, the number is sane. Never trust values sent by the client.
- Rate-limit client requests such as prune clicks.

## Current status (check vault/Progress.md for the latest)
Built: circular arena with hill walls, 5 plots, shop area, forest, lighting. The 5 tree
stages, 5 leaf shapes, plot pieces and scatter trees are modelled and placed in Studio.
Modelled in Blender, waiting for my review, not in Studio yet: paths/plaza, stalls, farmer outfits
and fountain (`assets/blender/Plaza.blend`). Not built yet: planters;
all game code (Phases 1-9 below).

## What to do next, in this order
1. **Blender, batch by batch:** paths and plaza, shop stalls, farmer outfits, fountain.
   Reference sheets are in `assets/figcraft/references/`. Path, stall and farmer sheets are
   approved, and so is the fountain sheet (2026-12-16). For each batch: short plan, wait for my
   OK, build, previews, stop for review.
2. **Farmers** keep the normal Roblox R15 body. Only the outfit is modelled (straw hat,
   overalls, boots, one held item).
3. Planters later.
4. **Game code, Phase 1.** Plan first. Prompt saved in `vault/Next Prompts.md`. I choose
   whether this or the Blender batches come first.

## Build order (one feature at a time, server owns the numbers)
1. Foundation: Config.luau, saved data, secure remotes, plot assignment (assign a free
   plot on join, free it on leave, max 5 players).
2. Core loop: the tree grows 1 leaf per second up to its cap. The server rolls TYPE and
   maybe MUTATION for each new leaf. Leaves appear on LeafSpots. Pruning.
3. HUD.
4. Selling with juicy feedback (floating "+5", coin burst, sound). Sell value = base value
   x shape multiplier x mutation multiplier.
5. Tree tiers: swap Sapling -> Sprigling -> Youngwood -> Oakheart -> Grand Elder; each
   tier raises the leaf cap and luck.
6. Fertilizer boosts (faster growth than +1 per second).
7. First 5 minutes: starter leaves, a guaranteed early rare leaf, hint arrow, "Tree full!"
   nudge.
8. Return hooks: Leaf Book, gentle 7-day streak, starter checklist, capped offline growth.
9. Later: seasonal leaf, Grow Again prestige. Robux shop only when I ask.

## Game design (v1)
**Tree tiers** (placeholder, tune in Config): leaf caps 50 / 100 / 200 / 350 / 500;
costs free / 500 / 15k / 400k / 15M Tree Bucks; growth 1 / 1.5 / 2 / 3 / 4 leaves per second. Higher tiers shift chances toward rarer
leaves.

**Leaf types** (placeholder values, tune in Config):
| Type   | Base value | Base chance |
|--------|-----------:|------------:|
| Green  | 1          | 60%         |
| Yellow | 3          | 25%         |
| Red    | 10         | 10%         |
| Purple | 40         | 4%          |
| Gold   | 200        | 1%          |
Red and purple should stand out as the high/mythical-tier leaves.

**Mutations** (placeholder, each leaf rolls independently):
Dewy x1.5 (10%), Frosted x2 (5%), Starlit x5 (1%), Rainbow x10 (0.2%).

**Leaf shapes** (placeholder, each leaf rolls one; multiplies the sell value):
Oval x1 (55%), Chestnut x1.5 (25%), White Oak x2 (12%), Red Oak x3 (6%), Jack x5 (2%).

**Pruning:**
- Common leaves: one click collects them.
- Rarer leaves: picked one per click in a zoomed-in close-up view, with the background
  slightly blurred.
- A settings menu lets players turn individual clicking on or off per leaf type and per
  mutation.

**Selling:** a sell stand converts inventory leaves to Tree Bucks.

## Map
- Circular arena. Terrain hills form the outer wall all the way around so players can't
  leave. Gentle rolling terrain inside.
- The walkable floor uses a studs look. Everything else (hills, rocks, trees, props) uses
  normal non-stud materials. Terrain voxels may not show studs; if that's a problem,
  use studded floor parts for walkable areas and Terrain for hills. Propose a solution
  before building.
- 5 plots in a ring around the center, each with a tree spot and its own marker
  (Workspace.Plots: Plot1..Plot5). Keep plot floors flat for the tree.
- Center: a small shop area around a fountain.
- Build terrain in small chunks with task.wait() between chunks (terrain code can freeze
  Studio).

## Shops (center of the circle)
Each stand has a happy, posed farmer NPC behind it and a BillboardGui title above it.
| Title           | Purpose                                                          |
|-----------------|------------------------------------------------------------------|
| Tree shop       | Sell leaves for Tree Bucks. Buy tree tiers.                      |
| Upgrade Shop    | Options proposed: sell bonus, bigger branches, auto-pruner, lucky soil. I haven't picked yet; ask me before building. |
| Fertilizer shop | Buy growth boosts.                                               |
| Robux Shop      | Placeholder for ALL paid features. Stand only, no purchases yet. |
Shop prompts open a simple UI. All purchases are validated and processed on the server.

## Real money
Do not add any Robux purchase code until I ask. When we do, it needs Roblox developer
products or game passes set up on my account first, and it must follow Roblox's rules.

## Art style (applies to EVERYTHING we build)
Audience: mostly kids. Bright, friendly, cartoony, simple, readable at a glance.
Chunky toy-like shapes, not realism. No scary, gory, or dark imagery.

**Palette** (use these, don't invent new colours without asking):
- Grass green #7ED957 (light) / #4FBF3A (mid)
- Filler leaf green #58A84B (background foliage only, never clickable leaves)
- Sky blue #6EC6FF
- Sunny yellow #FFD93D
- Bubblegum pink #FF8FC7
- Orange #FF9F45
- Purple #A56BFF / #6E35D9 (deep, for leaves)
- Leaf red #F0445A / #B3173A (deep)
- Leaf gold #FFA51F (orange-gold, plus a shine)
- Warm wood brown #B5733C (a darker wood shade is still undecided; ask me)
- Soil brown #8A5B41 (tilled soil in plots and planters)
- Cream #FFF6E0
- Path edge tan #E7CCAC (cream + wood)
- Straw #FFE88E (farmer hats only)
- Outline / dark accent #3B2F4A (soft dark purple, never pure black)

**One-time colour exception (user approved 2026-12-16):** `Plaza_Fountain` only may also use foam
#BEE5FF and leaf purple #8747F0. Don't add them to the palette or use them on other new models.
Check the fountain with `check_rules.py ... --allow BEE5FF,8747F0`.

**UI theme "Sunny Workshop":** bright with contrast but not eye-blinding. About 60% calm
cream + wood-brown frames, 30% dark #3B2F4A text/outlines, 10% bright for buttons and
rarity. One accent colour per panel: Tree shop green #4FBF3A, Upgrade orange #FF9F45,
Fertilizer yellow #FFD93D, Robux purple #A56BFF, pink #FF8FC7 for rewards. No Neon in the
UI. Fredoka font, rounded corners, phone-size buttons, readable text with a dark outline.
Keep each screen simple.

**Shapes and materials:**
- Rounded, chunky, slightly oversized props. Avoid sharp, spiky or thin things.
- SmoothPlastic for most props. Wood or Grass only where they help.
- Walkable floors keep the stud look. Everything else is smooth.
- Neon only for small glowing accents (shop signs, rare leaves), never in the UI.
- Keep each area to 2-3 main colours so it isn't messy.
- NPCs are Roblox characters (R15 rigs), not custom creatures.
- Forest: decorative cartoon trees ring the inside edge of the arena.

**Lighting:** bright daytime, soft shadows, light blue sky, a few puffy clouds, slightly
warm colour correction, gentle bloom.

**Leaves and trees:** each leaf type has its own clear colour; rare leaves get a sparkle
or glow. The tree is a chunky cartoon tree with a fat trunk and a big round canopy.

**Rule:** apply this to every new thing. When unsure, ask me with 2-3 options.

## 3D models (Blender)
Finished and in the game: 5 tree stages, 5 leaf shapes, plot pieces, 5 scatter trees.
New models: reference sheet first, then Blender, and no import until I approve the model.
After every import, run `scripts/studio/setup_models.luau`. The Sapling (1.5x) and
Sprigling (1.15x) are resized there and in `export_models.py`; keep both in step.
- Smooth shading, not flat.
- No primitives in the final model: blockout first, then refine.
- Model at higher detail, then bake down to low poly.
- Roblox caps imported meshes at 20,000 triangles. Split big assets into parts.
- Leaves: very simple shapes with the detail in the texture, because there are many.
  One tint texture per shape; colours come from the table above.

## Blender CLI
Scripts in `scripts/blender/` that run Blender with no window. They never save over the
.blend. Run from the project folder in PowerShell (`blender` is not on PATH):

```
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b FILE.blend --factory-startup --python-exit-code 1 --python scripts/blender/NAME.py -- ARGS
```

| Script | What it does | Extra options |
|---|---|---|
| `tri_count.py` | Triangles per mesh, as one JSON line | none |
| `export_fbx.py` | One FBX per object, named after it, with its LeafSpots | `--out DIR` (default `export/` next to the .blend), `--scale 3` (studs per metre) |
| `render_previews.py` | Front, side, 3/4, top on #6EC6FF, plus `lineup.png` if 2+ objects | `--out DIR` (default `previews/` next to the .blend), `--size 800` |
| `check_rules.py` | PASS/FAIL per Modeling Guide rule; exit code 1 if any fail. Reads tinted (Overlay) textures | `--tolerance 0.15`, `--coverage 0.9` (colour match) |
| `export_models.py` | Exports all finished models to `assets/models/`, and rewrites its README and `src/shared/ModelPoints.luau`. Opens the .blend files itself | none (no FILE.blend needed) |
| `_common.py` | Shared helpers for the others. Don't run it directly | none |

- All take `--objects NAME,NAME`. Without it they use visible meshes and skip `*_High`.
- `check_rules.py` reads its colours from the **Palette** list in this file. Add approved
  colours there first, or models that use them will fail.

## Project memory (vault)
My notes live in the `vault/` folder (an Obsidian vault of markdown files).
- At the start of each session, read `vault/Index.md` ONLY. Open other notes only when
  the task needs them. Don't read the whole vault.
- `vault/Index.md` links to other notes with [[wikilinks]]. Read the Index, then open only
  the linked notes relevant to the task.
- At the end of each session, or when I say "update the vault": update
  `vault/Progress.md` (what we did, what's next), add new choices to `vault/Decisions.md`,
  and keep `vault/Index.md` accurate.
- When you create a note, link it from the Index, and link related notes to each other.
- Keep notes short and factual. Summarize, don't paste code or long logs.
- Never put secrets or logins in the vault.

Blender CLI: "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe".
For batch work run it headless: blender -b "file.blend" --python script.py
Write scripts in a scripts/blender/ folder, never edit the .blend in place without a backup copy.
Modeling rules: read vault/Rules/Modeling/Blender Modeling Guide.md only when doing 3D work.