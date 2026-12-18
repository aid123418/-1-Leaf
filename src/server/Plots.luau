--!strict
-- Plot assignment: a free plot for each player once their data is loaded and their game has
-- finished loading (Player.Presence = Connected). Freed again when they leave.
-- Plots are Workspace.Plots.Plot1..Plot5 with attributes Free and PlotIndex.

local Players = game:GetService("Players")
local ServerScriptService = game:GetService("ServerScriptService")

local PlayerData = require(ServerScriptService.Server.PlayerData)

local FREE_TEXT = "Free plot!"
local SPAWN_LIFT = Vector3.new(0, 3, 0)

local Plots = {}

local plotsFolder = workspace:WaitForChild("Plots")
local owners: { [Player]: Model } = {}
local charConnections: { [Player]: RBXScriptConnection } = {}

local function setPlotLook(plot: Model, ownerName: string?)
	local text = if ownerName then `{ownerName}'s Tree` else FREE_TEXT
	local sign = plot:FindFirstChild("Plot_Sign")
	local signOwner = sign and sign:FindFirstChild("Owner", true)
	if signOwner and signOwner:IsA("TextLabel") then
		signOwner.Text = text
	end
	local anchor = plot:FindFirstChild("LabelAnchor")
	local billboardOwner = anchor and anchor:FindFirstChild("Owner", true)
	if billboardOwner and billboardOwner:IsA("TextLabel") then
		billboardOwner.Text = text
	end
	local glow = plot:FindFirstChild("FreeGlow")
	if glow then
		for _, d in glow:GetDescendants() do
			if d:IsA("ParticleEmitter") then
				d.Enabled = ownerName == nil
			end
		end
	end
end

local function findFreePlot(): Model?
	local best: Model? = nil
	for _, plot in plotsFolder:GetChildren() do
		if plot:IsA("Model") and plot:GetAttribute("Free") == true then
			local index = plot:GetAttribute("PlotIndex") :: number
			if not best or index < (best:GetAttribute("PlotIndex") :: number) then
				best = plot
			end
		end
	end
	return best
end

local function moveToPlot(player: Player, character: Model)
	local plot = owners[player]
	local spawnPart = plot and plot:FindFirstChild("OwnerSpawn")
	if not spawnPart or not spawnPart:IsA("BasePart") then
		return
	end
	if not character:WaitForChild("HumanoidRootPart", 10) then
		return
	end
	task.defer(function()
		if owners[player] == plot and character.Parent then
			character:PivotTo(spawnPart.CFrame + SPAWN_LIFT)
		end
	end)
end

local function assign(player: Player)
	-- Wait until the player's device has loaded (mobile pre-roll ads can delay this).
	while player.Parent == Players and player.Presence ~= Enum.PlayerPresence.Connected do
		task.wait(0.25)
	end
	if player.Parent ~= Players or owners[player] or not PlayerData.Get(player) then
		return
	end
	local plot = findFreePlot()
	if not plot then
		player:Kick("This garden is full (5 players). Please join another server!")
		return
	end
	plot:SetAttribute("Free", false)
	plot:SetAttribute("OwnerUserId", player.UserId)
	owners[player] = plot
	player:SetAttribute("PlotIndex", plot:GetAttribute("PlotIndex"))
	setPlotLook(plot, player.DisplayName)

	charConnections[player] = player.CharacterAdded:Connect(function(character)
		moveToPlot(player, character)
	end)
	if player.Character then
		moveToPlot(player, player.Character)
	end
end

local function free(player: Player)
	local connection = charConnections[player]
	if connection then
		connection:Disconnect()
		charConnections[player] = nil
	end
	local plot = owners[player]
	if not plot then
		return
	end
	owners[player] = nil
	plot:SetAttribute("Free", true)
	plot:SetAttribute("OwnerUserId", nil)
	setPlotLook(plot, nil)
end

-- The plot a player owns, or nil.
function Plots.GetPlot(player: Player): Model?
	return owners[player]
end

function Plots.Init()
	for _, plot in plotsFolder:GetChildren() do
		if plot:IsA("Model") then
			plot:SetAttribute("Free", true)
			plot:SetAttribute("OwnerUserId", nil)
			setPlotLook(plot, nil)
		end
	end
	PlayerData.Loaded:Connect(function(player: Player)
		task.spawn(assign, player)
	end)
	Players.PlayerRemoving:Connect(free)
end

return Plots
