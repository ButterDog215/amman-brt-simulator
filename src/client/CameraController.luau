--!strict
--[[
	CameraController.luau
	3-Mode Camera System for Amman BRT Simulator when seated in the bus driver seat:
	  1. DriverPOV      — Free cursor for 3D cockpit clicking, hold RMB to freelook (clamped), smooth scroll FOV zoom
	  2. ExteriorOrbit  — Hold RMB to orbit bus, smooth scroll distance zoom, gentle auto-chase return when moving
	  3. FreeCam        — WASD + Q/E + Shift fly camera with RMB look and smooth scroll FOV zoom
	C cycles DriverPOV -> ExteriorOrbit -> FreeCam; V jumps directly to/from FreeCam.
	Restores default Roblox player camera cleanly on exiting the driver seat.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local BusConfig = require(Shared:WaitForChild("BusConfig"))

type CameraModeId = BusConfig.CameraModeId

export type ModeChangedCallback = (mode: CameraModeId, isSeated: boolean) -> ()

local RENDER_STEP_NAME = "AmmanBRT_CameraController"
local LOOK_SENSITIVITY_RAD_PER_PX = 0.0042

local CameraController = {}

local localPlayer = Players.LocalPlayer
local modeCallbacks: { ModeChangedCallback } = {}

local isSeated = false
local activeBus: Model? = nil
local activeSeat: BasePart? = nil

local currentMode: CameraModeId = BusConfig.Camera.DefaultMode
local preFreeCamMode: CameraModeId = "DriverPOV"

local rmbHeld = false

-- DriverPOV state
local povYawRad = 0
local povPitchRad = math.rad(-8)
local povTargetFov = BusConfig.Camera.Modes.DriverPOV.DefaultFov
local povCurrentFov = povTargetFov
local seatOffsetY = BusConfig.Camera.SeatAdjust.DefaultYStuds
local seatOffsetZ = BusConfig.Camera.SeatAdjust.DefaultZStuds

-- ExteriorOrbit state
local orbitYawRad = 0
local orbitPitchRad = math.rad(16)
local orbitTargetDist = BusConfig.Camera.Modes.ExteriorOrbit.DefaultDistanceStuds
local orbitCurrentDist = orbitTargetDist
local lastOrbitInputTime = 0

-- FreeCam state
local freeCamPos = Vector3.zero
local freeCamYawRad = 0
local freeCamPitchRad = 0
local freeCamTargetFov = BusConfig.Camera.Modes.FreeCam.DefaultFov
local freeCamCurrentFov = freeCamTargetFov

local started = false

local function notifyModeChanged()
	for _, cb in ipairs(modeCallbacks) do
		task.spawn(cb, currentMode, isSeated)
	end
end

local function normalizeAngleRad(angle: number): number
	while angle > math.pi do
		angle -= math.pi * 2
	end
	while angle < -math.pi do
		angle += math.pi * 2
	end
	return angle
end

local function getBusRootPart(): BasePart?
	if activeBus then
		if activeBus.PrimaryPart then
			return activeBus.PrimaryPart
		end
		local root = activeBus:FindFirstChild("ChassisRoot")
		if root and root:IsA("BasePart") then
			return root
		end
	end
	return activeSeat
end

local function initFreeCamFromCurrentCamera()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local cf = camera.CFrame
	freeCamPos = cf.Position
	local look = cf.LookVector
	freeCamYawRad = math.atan2(-look.X, -look.Z)
	freeCamPitchRad = math.asin(math.clamp(look.Y, -0.99, 0.99))
	freeCamTargetFov = BusConfig.Camera.Modes.FreeCam.DefaultFov
	freeCamCurrentFov = camera.FieldOfView
end

local function setMode(nextMode: CameraModeId)
	if nextMode == "FreeCam" and currentMode ~= "FreeCam" then
		preFreeCamMode = currentMode
		initFreeCamFromCurrentCamera()
	end

	currentMode = nextMode
	if not rmbHeld then
		UserInputService.MouseBehavior = Enum.MouseBehavior.Default
	end
	notifyModeChanged()
end

function CameraController.GetMode(): CameraModeId
	return currentMode
end

function CameraController.IsFreeCam(): boolean
	return isSeated and currentMode == "FreeCam"
end

function CameraController.IsRightClickLooking(): boolean
	return rmbHeld
end

function CameraController.SetSeatOffset(seatY: number, seatZ: number)
	local bounds = BusConfig.Camera.SeatAdjust
	seatOffsetY = math.clamp(seatY, bounds.MinYStuds, bounds.MaxYStuds)
	seatOffsetZ = math.clamp(seatZ, bounds.MinZStuds, bounds.MaxZStuds)
end

function CameraController.GetSeatOffset(): (number, number)
	return seatOffsetY, seatOffsetZ
end

function CameraController.CycleMode()
	if not isSeated then
		return
	end
	local order = BusConfig.Camera.ModeOrder
	local currentIdx = 1
	for i, modeId in ipairs(order) do
		if modeId == currentMode then
			currentIdx = i
			break
		end
	end
	local nextIdx = (currentIdx % #order) + 1
	setMode(order[nextIdx])
end

function CameraController.ToggleFreeCam()
	if not isSeated then
		return
	end
	if currentMode == "FreeCam" then
		setMode(preFreeCamMode)
	else
		setMode("FreeCam")
	end
end

function CameraController.OnModeChanged(callback: ModeChangedCallback)
	table.insert(modeCallbacks, callback)
end

local function restoreDefaultRobloxCamera()
	rmbHeld = false
	UserInputService.MouseBehavior = Enum.MouseBehavior.Default

	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end

	camera.CameraType = Enum.CameraType.Custom
	camera.FieldOfView = 70

	local character = localPlayer.Character
	if character then
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		if humanoid then
			camera.CameraSubject = humanoid
		end
	end
end

function CameraController.OnSeatedChanged(seated: boolean, bus: Model?, seat: BasePart?)
	isSeated = seated
	activeBus = bus
	activeSeat = seat

	if seated then
		local povCfg = BusConfig.Camera.Modes.DriverPOV
		local orbitCfg = BusConfig.Camera.Modes.ExteriorOrbit
		povYawRad = 0
		povPitchRad = math.rad(-8)
		povTargetFov = povCfg.DefaultFov
		povCurrentFov = povCfg.DefaultFov

		orbitYawRad = 0
		orbitPitchRad = math.rad(16)
		orbitTargetDist = orbitCfg.DefaultDistanceStuds
		orbitCurrentDist = orbitCfg.DefaultDistanceStuds

		preFreeCamMode = "DriverPOV"
		currentMode = BusConfig.Camera.DefaultMode
		rmbHeld = false
		UserInputService.MouseBehavior = Enum.MouseBehavior.Default
		notifyModeChanged()
	else
		currentMode = BusConfig.Camera.DefaultMode
		restoreDefaultRobloxCamera()
		notifyModeChanged()
	end
end

local function updateDriverPOV(camera: Camera, dt: number)
	local seat = activeSeat
	if not seat then
		return
	end
	local cfg = BusConfig.Camera.Modes.DriverPOV
	local alpha = 1 - math.exp(-BusConfig.Camera.ZoomSmoothness * dt)
	povCurrentFov = povCurrentFov + (povTargetFov - povCurrentFov) * alpha

	local eyeOffset = cfg.EyeOffsetFromSeat + Vector3.new(0, seatOffsetY, -seatOffsetZ)
	local eyeCF = seat.CFrame * CFrame.new(eyeOffset)
	camera.CFrame = eyeCF * CFrame.Angles(0, povYawRad, 0) * CFrame.Angles(povPitchRad, 0, 0)
	camera.FieldOfView = povCurrentFov
end

local function updateExteriorOrbit(camera: Camera, dt: number)
	local root = getBusRootPart()
	if not root then
		return
	end
	local cfg = BusConfig.Camera.Modes.ExteriorOrbit
	local alpha = 1 - math.exp(-BusConfig.Camera.ZoomSmoothness * dt)
	orbitCurrentDist = orbitCurrentDist + (orbitTargetDist - orbitCurrentDist) * alpha

	-- Gentle auto-chase return behind the bus whenever the bus is moving (M1-ready)
	local speed = root.AssemblyLinearVelocity.Magnitude
	if not rmbHeld and speed >= cfg.AutoChaseMinSpeedStuds then
		if (os.clock() - lastOrbitInputTime) >= cfg.AutoChaseDelaySec then
			local chaseAlpha = 1 - math.exp(-cfg.AutoChaseReturnSpeed * dt)
			orbitYawRad = normalizeAngleRad(orbitYawRad) * (1 - chaseAlpha)
		end
	end

	-- Base heading behind the bus (bus forward = root.CFrame.LookVector)
	local busPos = root.Position + Vector3.new(0, GameConfig.MetersToStuds(1.65), 0)
	local flatLook = Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z)
	local baseYaw = if flatLook.Magnitude > 0.01 then math.atan2(-flatLook.X, -flatLook.Z) else 0

	local finalYaw = baseYaw + orbitYawRad
	local orbitRot = CFrame.Angles(0, finalYaw, 0) * CFrame.Angles(-orbitPitchRad, 0, 0)
	local camPos = busPos + orbitRot:VectorToWorldSpace(Vector3.new(0, 0, orbitCurrentDist))

	camera.CFrame = CFrame.lookAt(camPos, busPos)
	camera.FieldOfView = cfg.DefaultFov
end

local function updateFreeCam(camera: Camera, dt: number)
	local cfg = BusConfig.Camera.Modes.FreeCam
	local alpha = 1 - math.exp(-BusConfig.Camera.ZoomSmoothness * dt)
	freeCamCurrentFov = freeCamCurrentFov + (freeCamTargetFov - freeCamCurrentFov) * alpha

	local rot = CFrame.Angles(0, freeCamYawRad, 0) * CFrame.Angles(freeCamPitchRad, 0, 0)
	local moveDir = Vector3.zero

	if not UserInputService:GetFocusedTextBox() then
		if UserInputService:IsKeyDown(Enum.KeyCode.W) then
			moveDir += rot.LookVector
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.S) then
			moveDir -= rot.LookVector
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.D) then
			moveDir += rot.RightVector
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.A) then
			moveDir -= rot.RightVector
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.E) then
			moveDir += Vector3.yAxis
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.Q) then
			moveDir -= Vector3.yAxis
		end
	end

	if moveDir.Magnitude > 0.001 then
		local speed = cfg.MoveSpeedStudsPerSec
		if UserInputService:IsKeyDown(Enum.KeyCode.LeftShift) or UserInputService:IsKeyDown(Enum.KeyCode.RightShift) then
			speed *= cfg.FastMoveMultiplier
		elseif UserInputService:IsKeyDown(Enum.KeyCode.LeftControl) then
			speed *= cfg.SlowMoveMultiplier
		end
		freeCamPos += moveDir.Unit * (speed * dt)
	end

	camera.CFrame = CFrame.new(freeCamPos) * rot
	camera.FieldOfView = freeCamCurrentFov
end

function CameraController.Start()
	if started then
		return
	end
	started = true

	UserInputService.InputBegan:Connect(function(input: InputObject, gameProcessed: boolean)
		if not isSeated then
			return
		end
		if input.UserInputType == Enum.UserInputType.MouseButton2 and not gameProcessed then
			rmbHeld = true
			UserInputService.MouseBehavior = Enum.MouseBehavior.LockCurrentPosition
		end
	end)

	UserInputService.InputEnded:Connect(function(input: InputObject)
		if input.UserInputType == Enum.UserInputType.MouseButton2 then
			rmbHeld = false
			if isSeated then
				UserInputService.MouseBehavior = Enum.MouseBehavior.Default
			end
		end
	end)

	UserInputService.InputChanged:Connect(function(input: InputObject, gameProcessed: boolean)
		if not isSeated then
			return
		end

		if input.UserInputType == Enum.UserInputType.MouseMovement and rmbHeld then
			local dx = input.Delta.X
			local dy = input.Delta.Y

			if currentMode == "DriverPOV" then
				local cfg = BusConfig.Camera.Modes.DriverPOV
				local maxYaw = math.rad(cfg.MaxYawDeg)
				povYawRad = math.clamp(povYawRad - dx * LOOK_SENSITIVITY_RAD_PER_PX, -maxYaw, maxYaw)
				povPitchRad = math.clamp(
					povPitchRad - dy * LOOK_SENSITIVITY_RAD_PER_PX,
					math.rad(cfg.MinPitchDeg),
					math.rad(cfg.MaxPitchDeg)
				)
			elseif currentMode == "ExteriorOrbit" then
				local cfg = BusConfig.Camera.Modes.ExteriorOrbit
				orbitYawRad = normalizeAngleRad(orbitYawRad - dx * LOOK_SENSITIVITY_RAD_PER_PX)
				orbitPitchRad = math.clamp(
					orbitPitchRad + dy * LOOK_SENSITIVITY_RAD_PER_PX,
					math.rad(cfg.MinPitchDeg),
					math.rad(cfg.MaxPitchDeg)
				)
				lastOrbitInputTime = os.clock()
			elseif currentMode == "FreeCam" then
				freeCamYawRad = normalizeAngleRad(freeCamYawRad - dx * LOOK_SENSITIVITY_RAD_PER_PX)
				freeCamPitchRad = math.clamp(
					freeCamPitchRad - dy * LOOK_SENSITIVITY_RAD_PER_PX,
					math.rad(-85),
					math.rad(85)
				)
			end
		elseif input.UserInputType == Enum.UserInputType.MouseWheel and not gameProcessed then
			local scroll = input.Position.Z
			if currentMode == "DriverPOV" then
				local cfg = BusConfig.Camera.Modes.DriverPOV
				povTargetFov = math.clamp(povTargetFov - scroll * cfg.ScrollFovStep, cfg.MinFov, cfg.MaxFov)
			elseif currentMode == "ExteriorOrbit" then
				local cfg = BusConfig.Camera.Modes.ExteriorOrbit
				orbitTargetDist = math.clamp(
					orbitTargetDist - scroll * cfg.ScrollDistanceStepStuds,
					cfg.MinDistanceStuds,
					cfg.MaxDistanceStuds
				)
			elseif currentMode == "FreeCam" then
				local cfg = BusConfig.Camera.Modes.FreeCam
				freeCamTargetFov = math.clamp(freeCamTargetFov - scroll * cfg.ScrollFovStep, cfg.MinFov, cfg.MaxFov)
			end
		end
	end)

	RunService:BindToRenderStep(RENDER_STEP_NAME, Enum.RenderPriority.Camera.Value + 1, function(dt: number)
		if not isSeated then
			return
		end
		local camera = Workspace.CurrentCamera
		if not camera then
			return
		end
		camera.CameraType = Enum.CameraType.Scriptable

		if currentMode == "DriverPOV" then
			updateDriverPOV(camera, dt)
		elseif currentMode == "ExteriorOrbit" then
			updateExteriorOrbit(camera, dt)
		elseif currentMode == "FreeCam" then
			updateFreeCam(camera, dt)
		end
	end)
end

return CameraController
