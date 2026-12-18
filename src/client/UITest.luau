--!strict
-- Studio-only preview of the glossy UI pieces: a HUD plus one shop window.
-- Display only: Tree Bucks is read from the server's attribute; no button changes game state.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local UIAssets = require(ReplicatedStorage.Shared.UIAssets)

local DARK = Color3.fromHex("3B2F4A")
local FONT = Font.fromEnum(Enum.Font.FredokaOne)
local QUICK = TweenInfo.new(0.1, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

local UITest = {}

local missing: { string } = {}

local function image(name: string, props: { [string]: any }): ImageLabel
	local asset = UIAssets[name]
	local img = Instance.new("ImageLabel")
	img.Name = name
	img.BackgroundTransparency = 1
	img.Image = asset.id
	if asset.id == "rbxassetid://0" then
		table.insert(missing, name)
	end
	if asset.slice then
		img.ScaleType = Enum.ScaleType.Slice
		img.SliceCenter = asset.slice
		img.SliceScale = 0.5 -- images are drawn at 2x
	end
	for k, v in props do
		(img :: any)[k] = v
	end
	return img
end

local function label(text: string, size: number, props: { [string]: any }?): TextLabel
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.FontFace = FONT
	t.Text = text
	t.TextSize = size
	t.TextColor3 = Color3.new(1, 1, 1)
	t.Size = UDim2.fromScale(1, 1)
	local stroke = Instance.new("UIStroke")
	stroke.Color = DARK
	stroke.Thickness = math.max(1.5, size / 10)
	stroke.Parent = t
	for k, v in props or {} do
		(t :: any)[k] = v
	end
	return t
end

-- Dark text with no outline, for cream backgrounds.
local function darkLabel(text: string, size: number, props: { [string]: any }?): TextLabel
	local t = label(text, size, props)
	t.TextColor3 = DARK
	local stroke = t:FindFirstChildOfClass("UIStroke")
	if stroke then
		stroke:Destroy()
	end
	return t
end

-- Hover grows, press squashes (UI Animation note: 1.08 / 0.9, 0.1 s Quad Out).
local function pressable(button: GuiButton, onClick: () -> ())
	local scale = Instance.new("UIScale")
	scale.Parent = button
	local hovering = false
	local function to(s: number)
		TweenService:Create(scale, QUICK, { Scale = s }):Play()
	end
	button.MouseEnter:Connect(function()
		hovering = true
		to(1.08)
	end)
	button.MouseLeave:Connect(function()
		hovering = false
		to(1)
	end)
	button.MouseButton1Down:Connect(function()
		to(0.9)
	end)
	button.MouseButton1Up:Connect(function()
		to(if hovering then 1.08 else 1)
	end)
	button.Activated:Connect(onClick)
end

-- A glossy button: 9-slice image, text slightly above centre (the lip takes the bottom).
local function glossButton(piece: string, text: string, size: UDim2, onClick: () -> ()): (ImageButton, TextLabel)
	local asset = UIAssets[piece]
	local b = Instance.new("ImageButton")
	b.Name = piece
	b.BackgroundTransparency = 1
	b.Image = asset.id
	b.ScaleType = Enum.ScaleType.Slice
	b.SliceCenter = asset.slice :: Rect
	b.SliceScale = 0.5
	b.Size = size
	b.AnchorPoint = Vector2.new(0.5, 0.5)
	if asset.id == "rbxassetid://0" then
		table.insert(missing, piece)
	end
	local t = label(text, 24, { Size = UDim2.new(1, -16, 0.8, 0), Position = UDim2.fromOffset(8, 0) })
	t.Parent = b
	pressable(b, onClick)
	return b, t
end

-- Gleam: a copy of the text with a narrow see-through band swept across it (UIGradient multiplies, so use Transparency).
local function gleam(text: TextLabel)
	local copy = text:Clone()
	copy:ClearAllChildren()
	copy.TextColor3 = Color3.fromHex("FFF6E0")
	copy.ZIndex = text.ZIndex + 1
	local g = Instance.new("UIGradient")
	g.Rotation = 20
	g.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.45, 1),
		NumberSequenceKeypoint.new(0.5, 0.1),
		NumberSequenceKeypoint.new(0.55, 1),
		NumberSequenceKeypoint.new(1, 1),
	})
	g.Parent = copy
	copy.Parent = text.Parent
	task.spawn(function()
		while copy.Parent do
			g.Offset = Vector2.new(-1, 0)
			local tw = TweenService:Create(g, TweenInfo.new(1.8, Enum.EasingStyle.Sine), { Offset = Vector2.new(1, 0) })
			tw:Play()
			tw.Completed:Wait()
			task.wait(2)
		end
	end)
end

local SHOPS = {
	{ key = "tree", title = "Tree shop", price = "Buy 500" },
	{ key = "upgrade", title = "Upgrade shop", price = "400" },
	{ key = "fertilizer", title = "Fertilizer shop", price = "Use" },
	{ key = "robux", title = "Robux shop", price = "R$ 49" },
}

function UITest.start()
	local player = Players.LocalPlayer
	local gui = Instance.new("ScreenGui")
	gui.Name = "UITest"
	gui.ResetOnSpawn = false
	gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	-- Tree Bucks pill, top left
	local pill = image("pill-cream", { Size = UDim2.fromOffset(190, 46), Position = UDim2.fromOffset(46, 12) })
	pill.Parent = gui
	image("icon-coin", { Size = UDim2.fromOffset(60, 60), Position = UDim2.fromOffset(-34, -10) }).Parent = pill
	local bucks = darkLabel("0", 26, { Position = UDim2.fromOffset(18, -2), Size = UDim2.new(1, -24, 0.85, 0) })
	bucks.Parent = pill
	local function showBucks()
		bucks.Text = tostring(player:GetAttribute("TreeBucks") or 0)
	end
	player:GetAttributeChangedSignal("TreeBucks"):Connect(showBucks)
	showBucks()

	-- Shop window (built once, shown and hidden)
	local window = image("window-frame", {
		Size = UDim2.fromOffset(460, 330),
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Visible = false,
	})
	window.Parent = gui
	local header = image("header-upgrade", { Size = UDim2.new(1, -16, 0, 62), Position = UDim2.fromOffset(8, 8) })
	header.Parent = window
	local title = label("Upgrade shop", 30, {
		Size = UDim2.new(1, -90, 0.85, 0),
		Position = UDim2.fromOffset(18, 0),
		TextXAlignment = Enum.TextXAlignment.Left,
	})
	title.Parent = header

	local close = Instance.new("ImageButton")
	close.Name = "Close"
	close.BackgroundTransparency = 1
	close.Image = UIAssets["btn-close"].id
	close.Size = UDim2.fromOffset(52, 52)
	close.AnchorPoint = Vector2.new(0.5, 0.5)
	close.Position = UDim2.new(1, -10, 0, 10)
	close.Parent = window
	pressable(close, function()
		window.Visible = false
	end)

	local cards: { ImageLabel } = {}
	local buyButtons: { ImageButton } = {}
	local shopIndex = 2
	for i = 1, 3 do
		local card = image(if i == 2 then "card-open-upgrade" else "card", {
			Size = UDim2.fromOffset(124, 168),
			Position = UDim2.fromOffset(20 + (i - 1) * 140, 86),
		})
		card.Parent = window
		cards[i] = card
		local tile = image("icon-tile", { Size = UDim2.fromOffset(60, 60), Position = UDim2.new(0.5, -30, 0, 12) })
		tile.Parent = card
		image(if i == 1 then "icon-coin" else "icon-leaf", {
			Size = UDim2.fromOffset(46, 46),
			Position = UDim2.fromOffset(7, 5),
		}).Parent = tile
		local name = darkLabel(({ "Better Prices", "Big Branches", "Lucky Soil" })[i], 16, {
			Size = UDim2.new(1, -12, 0, 22),
			Position = UDim2.fromOffset(6, 78),
		})
		name.Parent = card
		local buy = glossButton("btn-upgrade", "400", UDim2.fromOffset(104, 44), function() end)
		buy.Position = UDim2.new(0.5, 0, 1, -32)
		buy.Parent = card
		buyButtons[i] = buy
	end
	image("badge-info", { Size = UDim2.fromOffset(26, 26), Position = UDim2.new(1, -30, 0, 6) }).Parent = cards[1]

	-- Cycles the four shop colours so every header, card and button piece can be checked.
	local nextShop = glossButton("btn-neutral", "Next shop", UDim2.fromOffset(150, 46), function() end)
	nextShop.Position = UDim2.new(0.5, 0, 1, -40)
	nextShop.Parent = window
	nextShop.Activated:Connect(function()
		shopIndex = shopIndex % #SHOPS + 1
		local s = SHOPS[shopIndex]
		header.Image = UIAssets["header-" .. s.key].id
		title.Text = s.title
		cards[2].Image = UIAssets["card-open-" .. s.key].id
		for _, b in buyButtons do
			b.Image = UIAssets["btn-" .. s.key].id
			local text = b:FindFirstChildOfClass("TextLabel")
			if text then
				text.Text = s.price
			end
		end
	end)

	-- Left-side menu tiles
	local menu = {
		{ "icon-shops", "Shops" },
		{ "icon-basket", "Basket" },
		{ "icon-leafbook", "Leaf Book" },
		{ "icon-settings", "Settings" },
	}
	for i, m in menu do
		local tile = Instance.new("ImageButton")
		tile.Name = m[2]
		tile.BackgroundTransparency = 1
		tile.Image = UIAssets["icon-tile"].id
		tile.ScaleType = Enum.ScaleType.Slice
		tile.SliceCenter = UIAssets["icon-tile"].slice :: Rect
		tile.SliceScale = 0.5
		tile.Size = UDim2.fromOffset(64, 64)
		tile.Position = UDim2.fromOffset(14, 80 + (i - 1) * 100) -- left edge: the top right belongs to Roblox's player list
		tile.Parent = gui
		image(m[1], { Size = UDim2.fromOffset(48, 48), Position = UDim2.fromOffset(8, 5) }).Parent = tile
		label(m[2], 15, { Size = UDim2.new(1, 20, 0, 18), Position = UDim2.new(0, -10, 1, 2) }).Parent = tile
		if m[2] == "Basket" then
			local badge = image("badge-count", { Size = UDim2.fromOffset(36, 32), Position = UDim2.new(1, -22, 0, -10) })
			badge.Parent = tile
			label("38", 16, { Size = UDim2.new(1, 0, 0.85, 0) }).Parent = badge
		end
		pressable(tile, function()
			if m[2] == "Shops" then
				window.Visible = not window.Visible
			end
		end)
	end

	-- Leaf bar, bottom centre
	local track = image("bar-track", {
		Size = UDim2.fromOffset(260, 20),
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -96),
	})
	track.Parent = gui
	image("bar-fill", { Size = UDim2.fromScale(0.6, 1) }).Parent = track
	label("30 / 50 leaves", 16, { Position = UDim2.fromOffset(0, -22), Size = UDim2.new(1, 0, 0, 20) }).Parent = track

	-- Main action: the one glossy button with a gleam
	local prune, pruneText = glossButton("btn-tree", "Prune 30 leaves", UDim2.fromOffset(280, 66), function() end)
	prune.Position = UDim2.new(0.5, 0, 1, -50)
	prune.Parent = gui
	pruneText.TextSize = 28
	gleam(pruneText)

	gui.Parent = player:WaitForChild("PlayerGui")
	if #missing > 0 then
		warn(`[UITest] {#missing} images have no asset id yet (src/shared/UIAssets.luau): {table.concat(missing, ", ")}`)
	end
end

return UITest
