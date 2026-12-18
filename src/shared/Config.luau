--!strict
-- Every tunable number for +1 Leaf. Change values here to rebalance; no other code needs to change.
-- Read by both server and client, so never put secrets here.
-- All numbers are placeholders (see vault/Plans/Economy Test.md for where the tree numbers came from).

local Config = {}

-- Saved data -------------------------------------------------------------------
Config.Data = {
	StoreName = "PlayerData_v1", -- never rename after launch, or everyone loses their save. Studio adds _STUDIO.
	KeyPrefix = "User_", -- "User_<UserId>": lets Roblox auto-delete a player's data on a privacy request
	SchemaVersion = 1, -- bump only together with a new migration in Main
}

-- Server -------------------------------------------------------------------------
Config.MaxPlayers = 5 -- one plot each. Also set Server Size = 5 in Game Settings > Places.

-- Trees ---------------------------------------------------------------------------
-- A tree is one entry here plus one model. `id` is saved in player data: never rename an id.
export type Tree = {
	id: string,
	family: string,
	tier: number,
	displayName: string,
	model: string,
	leafCap: number,
	growth: number, -- leaves per second
	cost: number, -- Tree Bucks
	colourLuck: number, -- multiplier
	shapeLuck: number, -- multiplier
	leafTable: string,
}

Config.Trees = {
	{ id = "classic_sapling", family = "classic", tier = 1, displayName = "Sapling", model = "Tree_Sapling", leafCap = 50, growth = 1, cost = 0, colourLuck = 1, shapeLuck = 1, leafTable = "default" },
	{ id = "classic_sprigling", family = "classic", tier = 2, displayName = "Sprigling", model = "Tree_Sprigling", leafCap = 100, growth = 1.5, cost = 500, colourLuck = 1.3, shapeLuck = 1.15, leafTable = "default" },
	{ id = "classic_youngwood", family = "classic", tier = 3, displayName = "Youngwood", model = "Tree_Youngwood", leafCap = 200, growth = 2, cost = 15_000, colourLuck = 1.7, shapeLuck = 1.35, leafTable = "default" },
	{ id = "classic_oakheart", family = "classic", tier = 4, displayName = "Oakheart", model = "Tree_Oakheart", leafCap = 350, growth = 3, cost = 400_000, colourLuck = 2.3, shapeLuck = 1.65, leafTable = "default" },
	{ id = "classic_grandelder", family = "classic", tier = 5, displayName = "Grand Elder", model = "Tree_GrandElder", leafCap = 500, growth = 4, cost = 15_000_000, colourLuck = 3.2, shapeLuck = 2, leafTable = "default" },
} :: { Tree }

Config.StarterTreeId = "classic_sapling"

-- Leaves: value x chance. Lists, so a new colour/shape/mutation is one new line. ---------
export type LeafKind = { name: string, value: number, chance: number }

Config.Colours = {
	{ name = "Green", value = 1, chance = 0.60 },
	{ name = "Yellow", value = 3, chance = 0.25 },
	{ name = "Red", value = 10, chance = 0.10 },
	{ name = "Purple", value = 40, chance = 0.04 },
	{ name = "Gold", value = 200, chance = 0.01 },
} :: { LeafKind }

-- value = sell multiplier
Config.Shapes = {
	{ name = "Oval", value = 1, chance = 0.55 },
	{ name = "Chestnut", value = 1.5, chance = 0.25 },
	{ name = "WhiteOak", value = 2, chance = 0.12 },
	{ name = "RedOak", value = 3, chance = 0.06 },
	{ name = "Jack", value = 5, chance = 0.02 },
} :: { LeafKind }

-- Each leaf rolls each mutation independently, so these chances do not add to 100%.
-- Rule: Rainbow must always have the biggest multiplier and the lowest chance.
Config.Mutations = {
	{ name = "Dewy", value = 1.5, chance = 0.10 },
	{ name = "Frosted", value = 2, chance = 0.05 },
	{ name = "Starlit", value = 5, chance = 0.01 },
	{ name = "Rainbow", value = 10, chance = 0.002 },
} :: { LeafKind }

-- Pruning: true = picked one by one in the close-up, false = collected by "Prune all".
Config.PickByHandDefaults = {
	Green = false,
	Yellow = false,
	Red = true,
	Purple = true,
	Gold = true,
	Dewy = true,
	Frosted = true,
	Starlit = true,
	Rainbow = true,
} :: { [string]: boolean }

-- Rate limits for player requests: burst = how many at once, perSecond = refill speed. ---
Config.RateLimits = {
	SetPickByHand = { burst = 10, perSecond = 4 },
}

-- Lookups and checks ---------------------------------------------------------------
function Config.GetTree(id: string): Tree?
	for _, tree in Config.Trees do
		if tree.id == id then
			return tree
		end
	end
	return nil
end

-- Returns a list of problems (empty = all good). The server runs this at startup.
function Config.Check(): { string }
	local problems = {}
	local function sumTo1(list: { LeafKind }, label: string)
		local total = 0
		for _, kind in list do
			total += kind.chance
		end
		if math.abs(total - 1) > 1e-6 then
			table.insert(problems, `{label} chances add up to {total * 100}%, not 100%`)
		end
	end
	sumTo1(Config.Colours, "Colour")
	sumTo1(Config.Shapes, "Shape")

	local rainbow: LeafKind? = nil
	for _, m in Config.Mutations do
		if m.name == "Rainbow" then
			rainbow = m
		end
	end
	if not rainbow then
		table.insert(problems, "Rainbow mutation is missing")
	else
		for _, m in Config.Mutations do
			if m ~= rainbow and (m.value >= rainbow.value or m.chance <= rainbow.chance) then
				table.insert(problems, `Mutation {m.name} breaks the rule: Rainbow must have the biggest multiplier and lowest chance`)
			end
		end
	end

	local seen = {}
	local lastCost = -1
	for _, tree in Config.Trees do
		if seen[tree.id] then
			table.insert(problems, `Tree id {tree.id} is used twice`)
		end
		seen[tree.id] = true
		if tree.cost <= lastCost then
			table.insert(problems, `Tree {tree.id} should cost more than the tree before it`)
		end
		lastCost = tree.cost
	end
	if not Config.GetTree(Config.StarterTreeId) then
		table.insert(problems, "StarterTreeId is not in Config.Trees")
	end

	local kinds = {}
	for _, list in { Config.Colours, Config.Mutations } do
		for _, kind in list do
			kinds[kind.name] = true
			if Config.PickByHandDefaults[kind.name] == nil then
				table.insert(problems, `PickByHandDefaults is missing {kind.name}`)
			end
		end
	end
	for name in Config.PickByHandDefaults do
		if not kinds[name] then
			table.insert(problems, `PickByHandDefaults has unknown kind {name}`)
		end
	end
	return problems
end

return Config
