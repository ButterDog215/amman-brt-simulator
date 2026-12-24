--!strict
--[[
	Bootstrap.client.luau
	Sole client auto-run entry point for Amman BRT Simulator.
	Resolves centralized Remotes and validates core shared/client modules on startup.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = require(Shared:WaitForChild("Remotes"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local RouteConfig = require(Shared:WaitForChild("RouteConfig"))
local UiTheme = require(script.Parent:WaitForChild("UiTheme"))

local events, functions = Remotes.InitClient(15)

assert(events.BusActionRequest ~= nil, "BusActionRequest remote missing")
assert(functions.GetBusState ~= nil, "GetBusState remote missing")
assert(GameConfig.STUDS_PER_METER > 0, "GameConfig scale invalid")
assert(#RouteConfig.Route99.Stops == 10, "Route 99 stop count mismatch")
assert(UiTheme.Colors.BrtCrimson ~= nil, "UiTheme missing BrtCrimson")
assert(BusConfig.ModelId == "OtokarKentC_12m", "BusConfig model mismatch")

print(`[AmmanBRT] Client bootstrap ready ({BusConfig.Branding.Strings.ServiceNameEn} | Route {RouteConfig.Route99.RouteNumber})`)
