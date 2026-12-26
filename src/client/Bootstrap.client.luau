--!strict
--[[
	Bootstrap.client.luau
	Sole client auto-run entry point for Amman BRT Simulator.
	Resolves centralized Remotes and wires BusInputRouter, CameraController,
	ChassisDriveController, CockpitInteract, MirrorOverlay, and TelemetryHud cleanly.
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
local ChassisDriveController = require(script.Parent:WaitForChild("ChassisDriveController"))
local CockpitInteract = require(script.Parent:WaitForChild("CockpitInteract"))
local MirrorOverlay = require(script.Parent:WaitForChild("MirrorOverlay"))
local SeatAdjustHud = require(script.Parent:WaitForChild("SeatAdjustHud"))
local TelemetryHud = require(script.Parent:WaitForChild("TelemetryHud"))
local BusAudioController = require(script.Parent:WaitForChild("BusAudioController"))

local events, functions = Remotes.InitClient(15)

assert(events.BusActionRequest ~= nil, "BusActionRequest remote missing")
assert(events.BusDriveInput ~= nil, "BusDriveInput remote missing")
assert(functions.GetBusState ~= nil, "GetBusState remote missing")
assert(GameConfig.STUDS_PER_METER > 0, "GameConfig scale invalid")
assert(#RouteConfig.Route99.Stops == 10, "Route 99 stop count mismatch")
assert(UiTheme.Colors.BrtCrimson ~= nil, "UiTheme missing BrtCrimson")

local activeVehicle = BusConfig.Vehicles[BusConfig.ActiveVehicleId]
assert(activeVehicle ~= nil, "BusConfig active vehicle preset missing")
assert(BusConfig.ActiveVehicle == activeVehicle, "BusConfig active vehicle mismatch")
assert(BusConfig.ModelId == activeVehicle.ModelId, "BusConfig model mismatch")

-- Wire unified input router <-> camera, chassis drive, cockpit interaction, mirrors & telemetry
BusInputRouter.SetFreeCamCheck(CameraController.IsFreeCam)
BusInputRouter.RegisterClientHandler("CycleCamera", CameraController.CycleMode)
BusInputRouter.RegisterClientHandler("ToggleFreeCam", CameraController.ToggleFreeCam)
BusInputRouter.RegisterClientHandler("CycleMirrors", MirrorOverlay.CycleMode)
BusInputRouter.RegisterClientHandler("ToggleTooltips", CockpitInteract.ToggleTooltips)
BusInputRouter.RegisterClientHandler("CenterSteering", ChassisDriveController.RequestCenterSteering)
BusInputRouter.RegisterClientHandler("ToggleSeatAdjust", SeatAdjustHud.Toggle)
BusInputRouter.RegisterHoldHandler("Horn", BusAudioController.SetHornActive)
BusInputRouter.RegisterClientHandler("ToggleKneel", function()
	local telem = ChassisDriveController.GetTelemetry()
	if not telem.KneelActive and telem.SpeedKmh > BusConfig.Kneel.MaxActivateSpeedKmh then
		CockpitInteract.ShowBriefNotice("Stop to kneel", 1.8)
		return
	end
	BusInputRouter.SendServerAction("ToggleKneel")
end)

SeatAdjustHud.OnOpenStateChanged(function(open: boolean)
	ChassisDriveController.SetArrowKeysSuppressed(open)
end)

BusInputRouter.OnSeatedChanged(function(seated: boolean, bus: Model?, seat: BasePart?)
	CameraController.OnSeatedChanged(seated, bus, seat)
	ChassisDriveController.OnSeatedChanged(seated, bus)
	CockpitInteract.OnSeatedChanged(seated)
	MirrorOverlay.OnSeatedChanged(seated, bus)
	SeatAdjustHud.OnSeatedChanged(seated)
	TelemetryHud.OnSeatedChanged(seated)
	BusAudioController.OnSeatedChanged(seated, bus)
end)

CameraController.OnModeChanged(function(mode: BusConfig.CameraModeId)
	BusInputRouter.SetCameraMode(mode)
	CockpitInteract.SetCameraMode(mode)
	MirrorOverlay.SetCameraMode(mode)
	SeatAdjustHud.SetCameraMode(mode)
	BusAudioController.SetCameraMode(mode)
end)

MirrorOverlay.OnModeChanged(function(mode: BusConfig.MirrorModeId)
	CockpitInteract.SetMirrorMode(mode)
end)

-- Start client subsystems
CameraController.Start()
ChassisDriveController.Start()
MirrorOverlay.Start()
CockpitInteract.Start()
SeatAdjustHud.Start()
TelemetryHud.Start()
BusAudioController.Start()
BusInputRouter.Start()

print(`[AmmanBRT] Client bootstrap ready ({BusConfig.Branding.Strings.ServiceNameEn} | Route {RouteConfig.Route99.RouteNumber})`)
