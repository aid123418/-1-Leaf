-- Sets up freshly imported +1 Leaf models: colours, see-through textures, anchoring and spacing.
-- An FBX can't carry these settings, so run this once after every import. Safe to run again.
-- How: import the files from assets/models/, then paste this whole file into Studio's Command Bar.

local SPOT = Vector3.new(0, 0, 900) -- the showroom, outside the map. Its front faces -Z.

local WOOD, LEAVES, PINK = Color3.fromHex("B5733C"), Color3.fromHex("58A84B"), Color3.fromHex("FF8FC7")
local GREEN, WHITE = Color3.fromHex("7ED957"), Color3.new(1, 1, 1)
local SHOP_GREEN = Color3.fromHex("4FBF3A") -- Tree shop colour; the game recolours stalls and hat bands per shop
local OVERLAY, CUTOUT = Enum.AlphaMode.Overlay, Enum.AlphaMode.Transparency

-- First match wins: name pattern, MeshPart.Color, AlphaMode, DoubleSided
local RULES: { { any } } = {
	{ "^Scatter_Blossom_Leaves", PINK, OVERLAY, false },
	{ "^Scatter_.*_Leaves", LEAVES, OVERLAY, false },
	{ "^Scatter_.*_Wood", WOOD, OVERLAY, false },
	{ "^Filler_", LEAVES, OVERLAY, false },
	{ "^Cards_", WHITE, CUTOUT, true },
	{ "^Tree_", WOOD, OVERLAY, false },
	{ "^Leaf_", GREEN, OVERLAY, true }, -- the game recolours leaves by type
	{ "_Cap", PINK, OVERLAY, false }, -- the game recolours caps per plot
	{ "^Plot_", WHITE, OVERLAY, false },
	{ "^Fence_", WHITE, OVERLAY, false },
	{ "^Stall_Feet", SHOP_GREEN, OVERLAY, false },
	{ "^Stall_Awning_Stripes", SHOP_GREEN, OVERLAY, false },
	{ "^Farmer_Hat_Band", SHOP_GREEN, OVERLAY, false },
	{ "^Path_", WHITE, OVERLAY, false },
	{ "^Plaza_", WHITE, OVERLAY, false },
	{ "^Fountain_", WHITE, OVERLAY, false },
	{ "^Stall_", WHITE, OVERLAY, false },
	{ "^Farmer_", WHITE, OVERLAY, false },
}

-- Rows from front to back: distance back, gap between models, names
local ROWS: { { any } } = {
	{ 0, 2, { "Leaf_Oval", "Leaf_Chestnut", "Leaf_WhiteOak", "Leaf_RedOak", "Leaf_Jack",
		"Leaf_Oval_Sprig", "Leaf_Chestnut_Sprig", "Leaf_WhiteOak_Sprig", "Leaf_RedOak_Sprig", "Leaf_Jack_Sprig" } },
	{ 22, 6, { "Tree_Sapling", "Tree_Sprigling", "Tree_Youngwood", "Tree_Oakheart", "Tree_GrandElder" } },
	{ 48, 8, { "Scatter_Round", "Scatter_Twin", "Scatter_Wide", "Scatter_Tall", "Scatter_Blossom" } },
	{ 90, 0, { "Plot_Base" } },
	{ 90, 0, { "Plot_Fence" } },
	{ 90, 0, { "Plot_Sign" } },
	{ 140, 4, { "Farmer_Hat", "Farmer_Overalls", "Farmer_Boot",
		"Farmer_Item_Tree", "Farmer_Item_Upgrade", "Farmer_Item_Fertilizer", "Farmer_Item_Robux" } },
	{ 160, 0, { "Stall_Shared" } },
	{ 160, 0, { "Stall_Tree" } }, -- each Stall_<Shop> sits on Stall_Shared at the same CFrame
	{ 190, 6, { "Stall_Upgrade", "Stall_Fertilizer", "Stall_Robux" } },
	-- The plaza pieces share the map centre as origin: one path spoke and ring piece around the fountain
	{ 300, 0, { "Plaza_Floor" } },
	{ 300, 0, { "Plaza_Edge" } },
	{ 300, 0, { "Path_Ring" } },
	{ 300, 0, { "Path_Plot" } },
	{ 300, 0, { "Plaza_Fountain" } },
}

local folder = workspace:FindFirstChild("ImportedModels") or Instance.new("Folder")
folder.Name = "ImportedModels"
folder.Parent = workspace

local function find(name: string): Model?
	-- A fresh import in Workspace replaces the copy that was set up before
	local fresh = workspace:FindFirstChild(name)
	local old = folder:FindFirstChild(name)
	if fresh and old then
		old:Destroy()
	end
	return (fresh or old) :: Model?
end

local function setUp(part: MeshPart)
	for _, rule in RULES do
		if part.Name:find(rule[1]) then
			part.Color, part.DoubleSided = rule[2], rule[4]
			part.Material = Enum.Material.SmoothPlastic
			part.Anchored = true
			if part.Name:find("^Tree_") or part.Name:find("^Filler_") then
				part.CanCollide = true -- players bump into the trunk and canopy
			elseif part.Name:find("^Cards_") or part.Name:find("^Farmer_") then
				-- thin leaf cards would snag players; farmer clothes ride on the NPC body
				part.CanCollide = false
			end
			local look = part:FindFirstChildOfClass("SurfaceAppearance")
			if not look and part.TextureID ~= "" then
				-- A TextureID ignores the see-through areas. A SurfaceAppearance lets the colour show.
				look = Instance.new("SurfaceAppearance")
				look.ColorMap = part.TextureID
				look.Parent = part
			end
			if look then
				look.AlphaMode = rule[3]
				if part.Name == "Plot_Base_Grass" then
					look.NormalMap = "" -- Studio wouldn't draw the grass with it; the studs are painted on anyway
				end
			end
			return
		end
	end
	error("No colour rule for " .. part:GetFullName())
end

local done, missing = 0, {}
for _, row in ROWS do
	local models, width = {}, -row[2]
	for _, name in row[3] do
		local model = find(name)
		if model then
			-- must match STUDIO_SCALE in scripts/blender/export_models.py
			if name == "Tree_Sapling" then
				model:ScaleTo(1.5)
			elseif name == "Tree_Sprigling" then
				model:ScaleTo(1.15)
			end
			table.insert(models, model)
			width += model:GetExtentsSize().X + row[2]
		else
			table.insert(missing, name)
		end
	end
	local x = width / 2
	for _, model in models do
		for _, part in model:GetDescendants() do
			if part:IsA("MeshPart") then
				setUp(part)
			end
		end
		local size = model:GetExtentsSize().X
		-- The sign is off-centre on the plot, so the plot pieces share one origin instead
		local at = if row[2] == 0 then 0 else x - size / 2
		model:PivotTo(CFrame.new(SPOT + Vector3.new(at, 0, row[1])))
		model.Parent = folder
		x -= size + row[2]
		done += 1
	end
end

local floor = folder:FindFirstChild("ShowroomFloor") or Instance.new("Part")
floor.Name = "ShowroomFloor"
floor.Size = Vector3.new(130, 1, 360)
floor.Position = SPOT + Vector3.new(0, -0.5, 168)
floor.Color = GREEN
floor.Material = Enum.Material.SmoothPlastic
floor.Anchored = true
floor.Parent = folder

game:GetService("ChangeHistoryService"):SetWaypoint("Set up imported models")
print(`Set up {done} models in Workspace.ImportedModels. Missing: {if #missing > 0 then table.concat(missing, ", ") else "none"}`)
