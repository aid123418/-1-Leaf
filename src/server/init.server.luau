--!strict
-- The only server Script. Starts every server module in order.
-- Order matters: config check -> data setup -> services (register data + remotes) -> start loading players.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local PlayerData = require(script.PlayerData)
local PlayerStats = require(script.PlayerStats)
local Plots = require(script.Plots)

local problems = Config.Check()
if #problems > 0 then
	error("[Config] Fix these in src/shared/Config.luau:\n - " .. table.concat(problems, "\n - "))
end

PlayerData.Configure({
	storeName = Config.Data.StoreName,
	keyPrefix = Config.Data.KeyPrefix,
	schemaVersion = Config.Data.SchemaVersion,
	migrations = {},
})

PlayerStats.Init()
Plots.Init()

PlayerData.Start()
print("[+1 Leaf] server started")
