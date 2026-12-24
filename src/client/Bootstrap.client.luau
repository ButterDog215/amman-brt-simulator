--!strict
--[[
	Bootstrap.client.luau
	Sole client auto-run entry point for Amman BRT Simulator.
	Resolves centralized Remotes and wires BusInputRouter, CameraController,
	CockpitInteract, and MirrorOverlay cleanly.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = require(Shared:WaitForChild("Remotes"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local RouteConfig = require(Shared:WaitForChild("RouteConfig"))

local UiTheme = require(script.Parent:WaitForChild("UiTheme"))
local BusInputRouter = require(script.Parent:WaitForChild("BusInputRouter"))
local CameraController = require(script.Parent:WaitForChild("CameraController"))
local CockpitInteract = require(script.Parent:WaitForChild("CockpitInteract"))
local MirrorOverlay = require(script.Parent:WaitForChild("MirrorOverlay"))

local events, functions = Remotes.InitClient(15)

assert(events.BusActionRequest ~= nil, "BusActionRequest remote missing")
assert(functions.GetBusState ~= nil, "GetBusState remote missing")
assert(GameConfig.STUDS_PER_METER > 0, "GameConfig scale invalid")
assert(#RouteConfig.Route99.Stops == 10, "Route 99 stop count mismatch")
assert(UiTheme.Colors.BrtCrimson ~= nil, "UiTheme missing BrtCrimson")
assert(BusConfig.ModelId == "OtokarKentC_12m", "BusConfig model mismatch")

-- Wire unified input router <-> camera, cockpit interaction & mirror overlays
BusInputRouter.SetFreeCamCheck(CameraController.IsFreeCam)
BusInputRouter.RegisterClientHandler("CycleCamera", CameraController.CycleMode)
BusInputRouter.RegisterClientHandler("ToggleFreeCam", CameraController.ToggleFreeCam)
BusInputRouter.RegisterClientHandler("CycleMirrors", MirrorOverlay.CycleMode)
BusInputRouter.RegisterClientHandler("ToggleTooltips", CockpitInteract.ToggleTooltips)

BusInputRouter.OnSeatedChanged(function(seated: boolean, bus: Model?, seat: BasePart?)
	CameraController.OnSeatedChanged(seated, bus, seat)
	CockpitInteract.OnSeatedChanged(seated)
	MirrorOverlay.OnSeatedChanged(seated, bus)
end)

CameraController.OnModeChanged(function(mode: BusConfig.CameraModeId)
	BusInputRouter.SetCameraMode(mode)
	CockpitInteract.SetCameraMode(mode)
	MirrorOverlay.SetCameraMode(mode)
end)

MirrorOverlay.OnModeChanged(function(mode: BusConfig.MirrorModeId)
	CockpitInteract.SetMirrorMode(mode)
end)

-- Start client subsystems
CameraController.Start()
MirrorOverlay.Start()
CockpitInteract.Start()
BusInputRouter.Start()

print(`[AmmanBRT] Client bootstrap ready ({BusConfig.Branding.Strings.ServiceNameEn} | Route {RouteConfig.Route99.RouteNumber})`)
