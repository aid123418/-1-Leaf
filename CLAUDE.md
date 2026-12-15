# +1 Leaf

A Roblox "grow-a-garden"-style idle game. Each player has a tree that grows leaves.
Players prune leaves, sell them for Tree Bucks, and spend Tree Bucks on better trees.
5 players per server, one plot each.

## Who I am
I'm a beginner. Explain what you build in plain language and tell me how to test it.
Propose a short plan and wait for my approval before big changes. One feature at a time.

## Workflow rules
- Rojo project: write and edit scripts as FILES on disk. Do NOT edit scripts inside
  Studio through MCP, because Rojo can overwrite those edits.
- Use the Studio MCP tools for: inspecting the place, playtesting, reading the Output
  log, and building map objects (plots, tree models, shop stand).
- Folders (verify against default.project.json before assuming):
  src/server (Scripts, *.server.luau), src/client (LocalScripts, *.client.luau),
  src/shared (ModuleScripts, *.luau).
- Put all tunable numbers in src/shared/Config.luau so I can rebalance without code changes.
- Before writing Roblox API code, check current best practices. Do not use deprecated
  APIs (use task.wait, never wait()).
- Keep replies short. Don't re-read the whole project each time. Ask me if unclear.

## Core rules (non-negotiable)
- The SERVER owns all game state: leaves, Tree Bucks, tier, upgrades. Clients only
  display it and send requests.
- Every RemoteEvent handler validates on the server: the player owns that tree, the
  request is allowed, the number is sane. Never trust values sent by the client.
- Rate-limit client requests such as prune clicks.

## Game design (v1)
**Plots:** 5 plots in Workspace.Plots (Plot1..Plot5). Assign a free plot when a player
joins, free it when they leave. Max players per server = 5.

**Tree growth:** the tree grows 1 leaf per second until it reaches its tier's leaf cap
(starting cap 50). Each new leaf rolls a TYPE and maybe a MUTATION when it grows.

**Pruning:** clicking my own tree prunes ready leaves into my inventory.
(Default: one click prunes all current leaves. Change in Config if we prefer one at a time.)

**Selling:** a sell stand converts inventory leaves to Tree Bucks.
Sell value = leaf base value x mutation multiplier.

**Leaf types** (placeholder values, tune in Config):
| Type      | Base value | Base chance |
|-----------|-----------:|------------:|
| Green     | 1          | 60%         |
| Yellow    | 3          | 25%         |
| Red       | 10         | 10%         |
| Purple    | 40         | 4%          |
| Gold      | 200        | 1%          |

**Mutations** (placeholder, each leaf rolls independently):
Dewy x1.5 (10%), Frosted x2 (5%), Golden x5 (1%), Rainbow x10 (0.2%).

**Tree tiers** (placeholder): luck shifts chances toward rarer

## Map
- Circular arena. Terrain hills form the outer wall all the way around so players
  can't leave. Ground is NOT flat: gentle rolling terrain inside.
- The walkable floor uses a STUDS look (classic Roblox studs). Everything else
  (hills, rocks, trees, props) uses normal non-stud materials.
  Note: smooth Terrain voxels may not show studs. Check what's possible and
  propose a solution before building. Fallback: studded floor parts (Plastic)
  for the walkable areas, and Terrain for hills and rolling ground.
- 5 plots arranged in a ring around the center, each with a tree spot and its
  own marker. Keep plot floors flat enough for the tree to stand on.
- Center: a small shop area with four stands (below).
- Build terrain and models through the Studio MCP tools. Terrain code can freeze
  Studio, so build it in small chunks with task.wait() between chunks.

## Shops (center of the circle)
Each stand has an NPC (a simple character model) standing behind it, with a
BillboardGui title floating above it.
| Title          | Purpose (v1 assumption, change if wrong)                        |
|----------------|-----------------------------------------------------------------|
| Tree shop      | Sell leaves for Tree Bucks. Buy tree tiers and tree mutations.  |
| Upgrade Shop   | Placeholder for future upgrades. Stand only, no function yet.   |
| Fertilizer shop| Buy growth boosts: leaf growth faster than +1 per second.       |
| Robux Shop     | Placeholder for ALL paid features. Stand only, no purchases yet.|
Shop prompts open a simple UI. All purchases are validated and processed on the server.

## Real money
Do not add any Robux purchase code until I ask. When we do, it needs Roblox's
developer products or game passes set up on my account first, and it must
follow Roblox's rules.

## Art style (applies to EVERYTHING we build)
Audience: mostly kids. Bright, friendly, cartoony, simple, readable at a glance.
Think chunky toy-like shapes, not realism. No scary, gory, or dark imagery.

**Palette** (use these, don't invent new colors without asking):
- Grass green: #7ED957 (light) / #4FBF3A (mid)
- Sky blue: #6EC6FF
- Sunny yellow: #FFD93D
- Bubblegum pink: #FF8FC7
- Orange: #FF9F45
- Purple: #A56BFF
- Warm wood brown: #B5733C
- Cream/white: #FFF6E0
- Outline/dark accent: #3B2F4A (soft dark purple, never pure black)

**Shapes and materials:**
- Rounded, chunky, slightly oversized props. Use Ball, Cylinder, and rounded parts;
  avoid sharp, spiky or thin things.
- SmoothPlastic for most props. Wood/Grass only where they help.
- Walkable floors keep the stud look. Everything else is smooth.
- Neon only for small glowing accents (shop signs, rare leaves).
- Lots of saturated color, but keep each area to 2-3 main colors so it isn't messy.
- Ground: the walkable floor is STUDS (classic Roblox studded parts), NOT grass terrain.
  Terrain is only used for the hill walls around the edge.
- NPCs: all shop NPCs are Roblox characters (R15 rigs), not custom creatures.
- Forest: decorative cartoon trees ring the inside edge of the arena.

**Lighting and atmosphere:**
- Bright daytime, soft shadows, a light blue sky, a few puffy clouds.
- Slightly warm color correction, gentle bloom. Subtle, not blinding.

**Leaves, tree, and rarity:**
- Each leaf type has its own clear color (see leaf table). Rare leaves get a sparkle or glow.
- The tree is a chunky cartoon tree with a fat trunk and a big round canopy.

**UI style:**
- Rounded corners on everything, bold rounded font (a Fredoka-style font if available),
  big buttons, high contrast text with a dark outline, bright button colors.
- Text sizes readable on phones. Keep each screen simple.

**Rule:** apply this to every new thing. When unsure, ask me with 2-3 options.

## Project memory (vault)
My notes live in the `vault/` folder (an Obsidian vault of markdown files).
- At the start of each session, read `vault/Index.md` ONLY. Open other notes only
  when the task needs them. Don't read the whole vault.
- At the end of each session, or when I say "update the vault": update
  `vault/Progress.md` (what we did, what's next), add new choices to
  `vault/Decisions.md`, and keep `vault/Index.md` accurate.
- Keep notes short and factual. Summarize, don't paste code or long logs.
- Never put secrets or logins in the vault.
- `vault/Index.md` links to other notes with [[wikilinks]]. Read the Index first,
  then open only the linked notes relevant to the task. Don't read the whole vault.
- When you create a note, link it from the Index, and link related notes to each other.