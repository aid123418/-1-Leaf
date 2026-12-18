--!strict
-- Uploaded UI images (assets/figcraft/ui/export/roblox). Paste each new asset id here after uploading.
-- slice: 9-slice centre in image pixels (images are 2x, icons 4x), so pieces stretch without blurry corners.
-- Keep every edge of the slice above 0: a slice touching the image edge draws only half the image.

export type Asset = { id: string, slice: Rect? }

local function a(id: number, slice: Rect?): Asset
	return { id = "rbxassetid://" .. id, slice = slice }
end

local BUTTON = Rect.new(34, 34, 298, 64)
local CARD = Rect.new(38, 38, 214, 282)
local HEADER = Rect.new(34, 34, 378, 98)

local UIAssets: { [string]: Asset } = {
	-- buttons (332 x 108)
	["btn-tree"] = a(117704756605682, BUTTON),
	["btn-upgrade"] = a(130222205286007, BUTTON),
	["btn-fertilizer"] = a(116594330092859, BUTTON),
	["btn-robux"] = a(139032273222394, BUTTON),
	["btn-reward"] = a(106573913679462, BUTTON),
	["btn-neutral"] = a(87622254722646, BUTTON),
	["btn-locked"] = a(123635494188069, BUTTON),
	["btn-owned"] = a(125283824009794, BUTTON),
	-- panels
	["panel-cream"] = a(136737282710463, Rect.new(34, 34, 298, 72)),
	["pill-cream"] = a(128928349378763, Rect.new(46, 40, 182, 52)),
	["icon-tile"] = a(107782120167142, Rect.new(38, 38, 102, 90)),
	["bar-track"] = a(86801997198612, Rect.new(20, 18, 272, 22)),
	["bar-fill"] = a(101240840077341, Rect.new(20, 18, 272, 22)),
	["badge-count"] = a(139672902285845),
	["card"] = a(104223885685854, CARD),
	["card-open-tree"] = a(70821408035045, CARD),
	["card-open-upgrade"] = a(107760356808010, CARD),
	["card-open-fertilizer"] = a(134826637546226, CARD),
	["card-open-robux"] = a(120231026450720, CARD),
	["header-tree"] = a(140398673776228, HEADER),
	["header-upgrade"] = a(83060444767807, HEADER),
	["header-fertilizer"] = a(76645693977394, HEADER),
	["header-robux"] = a(73910170634695, HEADER),
	["window-frame"] = a(108110191239389, Rect.new(60, 60, 472, 300)),
	-- icons (288 x 288, badge-info 160 x 160)
	["icon-coin"] = a(99707337811667),
	["icon-leaf"] = a(92150408584657),
	["icon-shops"] = a(88187425488826),
	["icon-basket"] = a(137465974615129),
	["icon-leafbook"] = a(98729312915728),
	["icon-settings"] = a(133234183084195),
	["btn-close"] = a(109948480243649),
	["badge-info"] = a(90713224529971),
}

return UIAssets
