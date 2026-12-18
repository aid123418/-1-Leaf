--!strict
-- Client entry. For now it only reports what the server sent, to check Phase 1 works.
-- The client never changes Tree Bucks; it only reads the server's attributes.

local Players = game:GetService("Players")

local player = Players.LocalPlayer

local function report()
	print(`[+1 Leaf] Tree Bucks {player:GetAttribute("TreeBucks")}, tree {player:GetAttribute("TreeId")}, plot {player:GetAttribute("PlotIndex")}`)
end

player:GetAttributeChangedSignal("PlotIndex"):Connect(report)

-- Glossy UI preview, Studio only (never in the live game)
if game:GetService("RunService"):IsStudio() then
	require(script.UITest).start()
end
