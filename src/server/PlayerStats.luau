--!strict
-- The server owns every player stat (Tree Bucks, tree, leaves, settings). It lives in the saved
-- profile; the client gets read-only copies as player attributes. A hacked client can change its own
-- copy of an attribute, but that change never reaches the server or the save.
-- Only server code calls AddBucks/SpendBucks; no remote ever takes an amount from the client.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")
local ServerStorage = game:GetService("ServerStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Net = require(ReplicatedStorage.LihFolk.Net)
local PlayerData = require(ServerScriptService.Server.PlayerData)

local T = Net.T
local MAX_BUCKS = 1e15 -- far above any price; keeps numbers exact and saveable

local PlayerStats = {}

local function pickByHandDefaults(): { [string]: boolean }
	return table.clone(Config.PickByHandDefaults)
end

local function syncAttributes(player: Player, data: { [string]: any })
	player:SetAttribute("TreeBucks", data.Stats.TreeBucks)
	player:SetAttribute("TreeId", data.Stats.TreeId)
	for kind, byHand in data.Settings.PickByHand do
		player:SetAttribute(`PickByHand_{kind}`, byHand)
	end
end

local function isWholeAmount(n: any): boolean
	return type(n) == "number" and n == n and n > 0 and n <= MAX_BUCKS and n % 1 == 0
end

-- Server only. Returns false (and changes nothing) for a bad amount or unloaded player.
function PlayerStats.AddBucks(player: Player, amount: number): boolean
	local profile = PlayerData.Get(player)
	if not profile or not isWholeAmount(amount) then
		return false
	end
	profile.Data.Stats.TreeBucks = math.min(profile.Data.Stats.TreeBucks + amount, MAX_BUCKS)
	PlayerData.MarkDirty(profile)
	player:SetAttribute("TreeBucks", profile.Data.Stats.TreeBucks)
	return true
end

-- Server only. Spends only if the player can afford it. No yield between check and write.
function PlayerStats.SpendBucks(player: Player, amount: number): boolean
	local profile = PlayerData.Get(player)
	if not profile or not isWholeAmount(amount) or profile.Data.Stats.TreeBucks < amount then
		return false
	end
	profile.Data.Stats.TreeBucks -= amount
	PlayerData.MarkDirty(profile)
	player:SetAttribute("TreeBucks", profile.Data.Stats.TreeBucks)
	return true
end

function PlayerStats.Init()
	PlayerData.RegisterSlice("Stats", function()
		return {
			TreeBucks = 0,
			TreeId = Config.StarterTreeId,
			Leaves = {}, -- "Colour_Shape_Mutation" -> count (filled in Phase 2)
		}
	end)
	PlayerData.RegisterSlice("Settings", function()
		return { PickByHand = pickByHandDefaults() }
	end)

	PlayerData.Loaded:Connect(function(player: Player, profile: any)
		local data = profile.Data
		-- A saved tree id that no longer exists falls back safely; nothing else is touched.
		if not Config.GetTree(data.Stats.TreeId) then
			warn(`[PlayerStats] {player.UserId} had unknown tree '{data.Stats.TreeId}', using starter tree`)
			data.Stats.TreeId = Config.StarterTreeId
			PlayerData.MarkDirty(profile)
		end
		-- New leaf kinds added to Config get their default; removed kinds are dropped.
		local pick = data.Settings.PickByHand
		for kind, default in Config.PickByHandDefaults do
			if type(pick[kind]) ~= "boolean" then
				pick[kind] = default
			end
		end
		for kind in pick do
			if Config.PickByHandDefaults[kind] == nil then
				pick[kind] = nil
			end
		end
		syncAttributes(player, data)
	end)

	-- Studio-only test hook (ServerStorage is never visible to clients, and this is not created live).
	if RunService:IsStudio() then
		local hook = Instance.new("BindableFunction")
		hook.Name = "Dev_Stats"
		hook.OnInvoke = function(action: string, player: Player, amount: number): boolean
			return if action == "add" then PlayerStats.AddBucks(player, amount) else PlayerStats.SpendBucks(player, amount)
		end
		hook.Parent = ServerStorage
	end

	-- Client asks: "pick <kind> by hand: on/off". Rate limited, kind must be a known leaf kind.
	Net.Handle("SetPickByHand", {
		rate = Config.RateLimits.SetPickByHand,
		args = { T.key(Config.PickByHandDefaults), T.boolean },
		handler = function(player: Player, kind: string, byHand: boolean)
			local profile = PlayerData.Get(player)
			if not profile then
				return Net.fail("NotReady")
			end
			profile.Data.Settings.PickByHand[kind] = byHand
			PlayerData.MarkDirty(profile)
			player:SetAttribute(`PickByHand_{kind}`, byHand)
			return Net.ok()
		end,
	})
end

return PlayerStats
