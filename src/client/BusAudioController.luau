--!strict
--[[
	BusAudioController.luau
	Physics-driven 60 FPS multi-layer 3D spatial Otokar Kent C audio engine.
	- Binds to BusChassisBuilder spatial Attachments on ChassisRoot
	- Reads swap-ready sound slots & mixing curves from BusConfig.Audio
	- Safely guards empty/unloaded SoundIds so missing assets never error or spam warnings
	- Drives 7 spatial layers + dynamic Interior (DriverPOV) vs. Exterior SoundGroup EQ
]]

local Debris = game:GetService("Debris")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local ChassisDriveController = require(script.Parent:WaitForChild("ChassisDriveController"))

type AudioCueSpec = BusConfig.AudioCueSpec
type BusStateSnapshot = Remotes.BusStateSnapshot
type CameraModeId = BusConfig.CameraModeId

type AudioAnchors = {
	Engine: Attachment?,
	Cabin: Attachment?,
	Brake: Attachment?,
	KneelRight: Attachment?,
	FrontDoor: Attachment?,
	MidDoor: Attachment?,
	Cockpit: Attachment?,
}

type LoopRig = {
	CabinIdleHum: Sound?,
	EngineIdle: Sound?,
	EngineLoad: Sound?,
	TurboSpool: Sound?,
	TransWhine: Sound?,
}

local BUS_MODEL_NAME = BusConfig.ActiveVehicle.ModelName
local BusAudioController = {}

local exteriorGroup: SoundGroup? = nil
local cabinMuffleEq: EqualizerSoundEffect? = nil

local boundBus: Model? = nil
local boundBusId: string? = nil
local anchors: AudioAnchors = {}
local loops: LoopRig = {}
local tellTaleL: BasePart? = nil
local tellTaleR: BasePart? = nil

local isSeated = false
local cameraMode: CameraModeId = BusConfig.Camera.DefaultMode
local latestState: BusStateSnapshot? = nil

local peakBrakePressure = 0
local lastAirBrakeTime = 0
local lastClankTime = 0
local lastSwitchClickTime = 0
local lastBlinkLit = false
local prevSpeedKmh = 0
local lastKneelState = "Level"
local kneelStateConn: RBXScriptConnection? = nil
local activeKneelSound: Sound? = nil
local started = false

local function isValidSoundId(soundId: string?): boolean
	if typeof(soundId) ~= "string" then
		return false
	end
	return soundId ~= "" and soundId ~= "rbxassetid://0"
end

local function lerp(a: number, b: number, t: number): number
	return a + (b - a) * math.clamp(t, 0, 1)
end

local function ensureExteriorSoundGroup()
	local groupName = BusConfig.Audio.ExteriorSoundGroupName
	local existing = SoundService:FindFirstChild(groupName)
	local group: SoundGroup
	if existing and existing:IsA("SoundGroup") then
		group = existing
	else
		group = Instance.new("SoundGroup")
		group.Name = groupName
		group.Volume = 1.0
		group.Parent = SoundService
	end
	exteriorGroup = group

	local existingEq = group:FindFirstChild("CabinMuffleEQ")
	local eq: EqualizerSoundEffect
	if existingEq and existingEq:IsA("EqualizerSoundEffect") then
		eq = existingEq
	else
		eq = Instance.new("EqualizerSoundEffect")
		eq.Name = "CabinMuffleEQ"
		eq.Enabled = true
		eq.LowGain = 0
		eq.MidGain = 0
		eq.HighGain = 0
		eq.Parent = group
	end
	cabinMuffleEq = eq
end

local function destroyLoopRig()
	local soundList: { Sound? } = {
		loops.CabinIdleHum,
		loops.EngineIdle,
		loops.EngineLoad,
		loops.TurboSpool,
		loops.TransWhine,
	}
	for _, snd in ipairs(soundList) do
		if snd then
			pcall(function()
				snd:Stop()
				snd:Destroy()
			end)
		end
	end
	loops = {}
end

local function createLoopSound(
	name: string,
	cue: AudioCueSpec,
	parent: Attachment?,
	group: SoundGroup?
): Sound?
	if not parent or not isValidSoundId(cue.SoundId) then
		return nil
	end

	local existing = parent:FindFirstChild(name)
	if existing and existing:IsA("Sound") then
		existing:Destroy()
	end

	local sound = Instance.new("Sound")
	sound.Name = name
	sound.SoundId = cue.SoundId
	sound.Looped = true
	sound.Volume = 0
	sound.PlaybackSpeed = cue.PitchMin
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = cue.RollOffMinDistance
	sound.RollOffMaxDistance = cue.RollOffMaxDistance
	if group then
		sound.SoundGroup = group
	end
	sound.Parent = parent

	pcall(function()
		sound:Play()
	end)
	return sound
end

local function playOneShot(
	cue: AudioCueSpec,
	parent: Attachment?,
	volumeScale: number,
	pitchOverride: number?,
	group: SoundGroup?
): Sound?
	if not parent or not isValidSoundId(cue.SoundId) then
		return nil
	end
	local vol = cue.BaseVolume * math.clamp(volumeScale, 0, 1.5)
	if vol <= 0.002 then
		return nil
	end

	local pitch = if pitchOverride ~= nil
		then pitchOverride
		else lerp(cue.PitchMin, cue.PitchMax, math.random())

	local sound = Instance.new("Sound")
	sound.Name = "BusAudioOneShot"
	sound.SoundId = cue.SoundId
	sound.Looped = false
	sound.Volume = vol
	sound.PlaybackSpeed = math.max(0.25, pitch)
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = cue.RollOffMinDistance
	sound.RollOffMaxDistance = cue.RollOffMaxDistance
	if group then
		sound.SoundGroup = group
	end
	sound.Parent = parent

	local ok = pcall(function()
		sound:Play()
	end)
	if not ok then
		sound:Destroy()
		return nil
	end

	sound.Ended:Connect(function()
		if sound.Parent then
			sound:Destroy()
		end
	end)
	Debris:AddItem(sound, 6.0)
	return sound
end

local function fadeOutSound(sound: Sound?)
	if not sound or not sound.Parent then
		return
	end
	local tween = TweenService:Create(sound, TweenInfo.new(0.15, Enum.EasingStyle.Linear), { Volume = 0 })
	tween.Completed:Connect(function()
		if sound.Parent then
			pcall(function()
				sound:Stop()
				sound:Destroy()
			end)
		end
	end)
	tween:Play()
end

local function handleKneelStateTransition(nextState: unknown)
	if typeof(nextState) ~= "string" or nextState == lastKneelState then
		return
	end
	lastKneelState = nextState

	local cues = BusConfig.Audio.Cues
	local cue = if isValidSoundId(cues.KneelAirDump.SoundId)
		then cues.KneelAirDump
		elseif isValidSoundId(cues.AirBrakeExhaust.SoundId) then cues.AirBrakeExhaust
		else cues.ParkingBrakeHiss
	local anchor = anchors.KneelRight or anchors.Brake

	if nextState == "Kneeling" then
		-- Pitched-down, slightly lengthened pneumatic air-exhaust hiss at right-side chassis
		fadeOutSound(activeKneelSound)
		activeKneelSound = playOneShot(cue, anchor, 0.95, 0.78, exteriorGroup)
	elseif nextState == "Raising" then
		-- Softer, shorter pneumatic valve/fill hiss as air bags re-inflate
		fadeOutSound(activeKneelSound)
		activeKneelSound = playOneShot(cue, anchor, 0.55, 1.12, exteriorGroup)
	end
end

local function getCockpitScale(): number
	if isSeated and cameraMode == "DriverPOV" then
		return 1.0
	end
	return BusConfig.Audio.Mix.CockpitExteriorScale
end

local function playSwitchClick()
	local now = os.clock()
	if now - lastSwitchClickTime < BusConfig.Audio.Mix.SwitchClickCooldownSec then
		return
	end
	lastSwitchClickTime = now
	playOneShot(BusConfig.Audio.Cues.SwitchClick, anchors.Cockpit, getCockpitScale(), nil, nil)
end

local function bindToBus(bus: Model?)
	if bus == boundBus and bus ~= nil then
		return
	end
	if kneelStateConn then
		kneelStateConn:Disconnect()
		kneelStateConn = nil
	end
	fadeOutSound(activeKneelSound)
	activeKneelSound = nil
	destroyLoopRig()
	boundBus = bus
	boundBusId = nil
	anchors = {}
	tellTaleL = nil
	tellTaleR = nil
	lastBlinkLit = false
	lastKneelState = "Level"

	if not bus then
		return
	end
	boundBusId = bus:GetAttribute("BusId") :: string?

	local root = bus.PrimaryPart or bus:FindFirstChild("ChassisRoot")
	if not root or not root:IsA("BasePart") then
		return
	end

	local function findAtt(name: string): Attachment?
		local inst = root:FindFirstChild(name)
		return if inst and inst:IsA("Attachment") then inst else nil
	end

	anchors = {
		Engine = findAtt("EngineAudioAnchor"),
		Cabin = findAtt("CabinAudioAnchor"),
		Brake = findAtt("BrakeAudioAnchor"),
		KneelRight = findAtt("KneelAudioAnchor"),
		FrontDoor = findAtt("FrontDoorAudioAnchor"),
		MidDoor = findAtt("MidDoorAudioAnchor"),
		Cockpit = findAtt("CockpitAudioAnchor"),
	}

	local initialKneelState = bus:GetAttribute("KneelState")
	if typeof(initialKneelState) == "string" then
		lastKneelState = initialKneelState
	end
	kneelStateConn = bus:GetAttributeChangedSignal("KneelState"):Connect(function()
		handleKneelStateTransition(bus:GetAttribute("KneelState"))
	end)

	local cockpitMount = bus:FindFirstChild("CockpitMount")
	if cockpitMount then
		local l = cockpitMount:FindFirstChild("DashTellTaleL")
		local r = cockpitMount:FindFirstChild("DashTellTaleR")
		tellTaleL = if l and l:IsA("BasePart") then l else nil
		tellTaleR = if r and r:IsA("BasePart") then r else nil
	end

	local cues = BusConfig.Audio.Cues
	loops = {
		CabinIdleHum = createLoopSound("Loop_CabinIdleHum", cues.CabinIdleHum, anchors.Cabin, nil),
		EngineIdle = createLoopSound("Loop_EngineIdle", cues.EngineIdle, anchors.Engine, exteriorGroup),
		EngineLoad = createLoopSound("Loop_EngineLoad", cues.EngineLoad, anchors.Engine, exteriorGroup),
		TurboSpool = createLoopSound("Loop_TurboSpool", cues.TurboSpool, anchors.Engine, exteriorGroup),
		TransWhine = createLoopSound("Loop_TransWhine", cues.TransWhine, anchors.Engine, exteriorGroup),
	}
end

local function handleStateSnapshot(nextSnap: BusStateSnapshot)
	if boundBusId ~= nil and nextSnap.BusId ~= boundBusId then
		return
	end

	local prev = latestState
	latestState = nextSnap
	if not prev then
		return
	end

	local cues = BusConfig.Audio.Cues

	-- Pneumatic Doors (Front & Middle)
	if nextSnap.FrontDoorOpen ~= prev.FrontDoorOpen then
		playOneShot(cues.DoorPneumatic, anchors.FrontDoor, 1.0, nil, exteriorGroup)
		if not nextSnap.FrontDoorOpen then
			playOneShot(cues.DoorWarningBeep, anchors.FrontDoor, 1.0, 1.0, exteriorGroup)
		end
		playSwitchClick()
	end
	if nextSnap.MiddleDoorOpen ~= prev.MiddleDoorOpen then
		playOneShot(cues.DoorPneumatic, anchors.MidDoor, 1.0, nil, exteriorGroup)
		if not nextSnap.MiddleDoorOpen then
			playOneShot(cues.DoorWarningBeep, anchors.MidDoor, 1.0, 1.0, exteriorGroup)
		end
		playSwitchClick()
	end

	-- Parking Brake valve hiss
	if nextSnap.ParkingBrakeOn ~= prev.ParkingBrakeOn then
		local pitch = if nextSnap.ParkingBrakeOn then cues.ParkingBrakeHiss.PitchMax else cues.ParkingBrakeHiss.PitchMin
		playOneShot(cues.ParkingBrakeHiss, anchors.Brake, 1.0, pitch, exteriorGroup)
		playSwitchClick()
	end

	-- Kneel cockpit switch click (pneumatic air-exhaust / fill hiss is driven by KneelState transitions)
	if nextSnap.KneelActive ~= prev.KneelActive then
		playSwitchClick()
	end

	-- Remaining cockpit toggle switches & gear keypad clicks
	if
		nextSnap.HeadlightsOn ~= prev.HeadlightsOn
		or nextSnap.InteriorLightsOn ~= prev.InteriorLightsOn
		or nextSnap.HazardsOn ~= prev.HazardsOn
		or nextSnap.LeftIndicatorOn ~= prev.LeftIndicatorOn
		or nextSnap.RightIndicatorOn ~= prev.RightIndicatorOn
		or nextSnap.Gear ~= prev.Gear
	then
		playSwitchClick()
	end
end

local function stepAcoustics(dt: number)
	local group = exteriorGroup
	local eq = cabinMuffleEq
	if not group or not eq then
		return
	end

	local mix = BusConfig.Audio.Mix
	local acoustics = mix.Acoustics
	local inCabinPov = isSeated and cameraMode == "DriverPOV"
	local frontDoorOpen = latestState ~= nil and latestState.FrontDoorOpen

	local target = if inCabinPov
		then (if frontDoorOpen then acoustics.InteriorDoorOpen else acoustics.InteriorClosed)
		else acoustics.Exterior

	local alpha = 1 - math.exp(-mix.AcousticsSmoothRate * dt)
	eq.LowGain = lerp(eq.LowGain, target.LowGain, alpha)
	eq.MidGain = lerp(eq.MidGain, target.MidGain, alpha)
	eq.HighGain = lerp(eq.HighGain, target.HighGain, alpha)
	group.Volume = lerp(group.Volume, target.GroupVolume, alpha)
end

local function stepBlinkerRelay()
	local state = latestState
	local active = state ~= nil and (state.HazardsOn or state.LeftIndicatorOn or state.RightIndicatorOn)
	if not active then
		lastBlinkLit = false
		return
	end

	local lLit = tellTaleL ~= nil and tellTaleL.Color.G > 0.65
	local rLit = tellTaleR ~= nil and tellTaleR.Color.G > 0.65
	local isLit = lLit or rLit

	if isLit ~= lastBlinkLit then
		lastBlinkLit = isLit
		local cues = BusConfig.Audio.Cues
		local scale = getCockpitScale()
		if isLit then
			playOneShot(cues.BlinkerTick, anchors.Cockpit, scale, nil, nil)
		else
			if isValidSoundId(cues.BlinkerTock.SoundId) then
				playOneShot(cues.BlinkerTock, anchors.Cockpit, scale, nil, nil)
			else
				-- Fallback to BlinkerTick at slightly lower pitch if BlinkerTock slot is empty
				playOneShot(cues.BlinkerTick, anchors.Cockpit, scale * 0.85, 0.90, nil)
			end
		end
	end
end

local function stepAudioFrame(rawDt: number)
	local dt = math.min(math.max(rawDt, 1 / 240), 0.1)

	if not boundBus or not boundBus.Parent then
		local found = Workspace:FindFirstChild(BUS_MODEL_NAME)
		if found and found:IsA("Model") then
			bindToBus(found)
		end
	end

	stepAcoustics(dt)
	stepBlinkerRelay()

	if not boundBus then
		return
	end

	local cues = BusConfig.Audio.Cues
	local mix = BusConfig.Audio.Mix
	local transCfg = BusConfig.Transmission

	local telem = ChassisDriveController.GetAudioTelemetry()
	local rpm = if telem.IsSeated then telem.Rpm else transCfg.IdleRpm
	local throttleLoad = if telem.IsSeated then telem.ThrottleLoad else 0
	local speedKmh = if telem.IsSeated then telem.SpeedKmh else 0
	local brakePressure = if telem.IsSeated then telem.BrakePressure else 0
	local shiftPulse = if telem.IsSeated then telem.ShiftPulse else 0
	local bumpImpulse = if telem.IsSeated then telem.BumpImpulse else 0

	local rpmNorm = math.clamp((rpm - transCfg.IdleRpm) / math.max(transCfg.ShiftRpm - transCfg.IdleRpm, 1), 0, 1.15)
	local shiftDip = 1 - mix.ShiftDipDepth * shiftPulse
	local inCabinPov = isSeated and cameraMode == "DriverPOV"

	-- 1. Low Cabin Idle Vibration Hum (CabinAudioAnchor: strongest 650-850 RPM, ducks as revs & speed rise)
	if loops.CabinIdleHum then
		local rpmDuck = 1
			- math.clamp(
				(rpm - mix.CabinHumPeakRpm) / math.max(mix.CabinHumFadeEndRpm - mix.CabinHumPeakRpm, 1),
				0,
				1
			)
		local speedDuck = 1 - math.clamp(speedKmh / math.max(mix.CabinHumFadeSpeedKmh, 1), 0, 1)
		local cabinScale = if inCabinPov then 1.0 else mix.CabinHumExteriorScale
		loops.CabinIdleHum.Volume = cues.CabinIdleHum.BaseVolume * (rpmDuck * 0.72 + speedDuck * 0.28) * speedDuck * cabinScale
		loops.CabinIdleHum.PlaybackSpeed = lerp(cues.CabinIdleHum.PitchMin, cues.CabinIdleHum.PitchMax, rpmNorm)
	end

	-- 2. Rear Diesel Engine Idle + Load Crossfade & Turbo Spool (EngineAudioAnchor)
	local crossT = math.clamp(
		(rpm - mix.EngineCrossfadeStartRpm) / math.max(mix.EngineCrossfadeEndRpm - mix.EngineCrossfadeStartRpm, 1),
		0,
		1
	)
	local loadBlend = math.clamp(crossT * 0.75 + throttleLoad * 0.35, 0, 1)

	if loops.EngineIdle then
		loops.EngineIdle.Volume = cues.EngineIdle.BaseVolume * (1 - loadBlend * 0.65) * shiftDip
		loops.EngineIdle.PlaybackSpeed = lerp(cues.EngineIdle.PitchMin, cues.EngineIdle.PitchMax, rpmNorm)
	end
	if loops.EngineLoad then
		local loadVol = (0.18 + 0.82 * loadBlend) * (0.55 + 0.45 * throttleLoad) * shiftDip
		loops.EngineLoad.Volume = cues.EngineLoad.BaseVolume * loadVol
		loops.EngineLoad.PlaybackSpeed = lerp(cues.EngineLoad.PitchMin, cues.EngineLoad.PitchMax, rpmNorm)
	end
	if loops.TurboSpool then
		local spoolIntensity = math.clamp(throttleLoad * (0.35 + 0.65 * rpmNorm), 0, 1) * (1 - 0.55 * shiftPulse)
		loops.TurboSpool.Volume = cues.TurboSpool.BaseVolume * spoolIntensity
		loops.TurboSpool.PlaybackSpeed = lerp(cues.TurboSpool.PitchMin, cues.TurboSpool.PitchMax, throttleLoad * 0.6 + rpmNorm * 0.4)
	end

	-- 3. ZF Transmission / Decel Retarder Whine (EngineAudioAnchor)
	if loops.TransWhine then
		local speedNorm = math.clamp(speedKmh / math.max(BusConfig.Chassis.GovernorKmh, 1), 0, 1)
		local isDeceling = (prevSpeedKmh - speedKmh) > (0.4 * dt) or brakePressure > 0.08
		local decelBoost = if isDeceling then (0.45 + 0.55 * brakePressure) else (0.18 + 0.22 * throttleLoad)
		loops.TransWhine.Volume = cues.TransWhine.BaseVolume * speedNorm * decelBoost * (1 - 0.50 * shiftPulse)
		loops.TransWhine.PlaybackSpeed = lerp(cues.TransWhine.PitchMin, cues.TransWhine.PitchMax, speedNorm)
	end
	prevSpeedKmh = speedKmh

	-- 4. Suspension-Triggered Metallic Cabin Clanks (CabinAudioAnchor)
	local now = os.clock()
	if bumpImpulse >= mix.BumpClankThreshold and (now - lastClankTime) >= mix.BumpClankCooldownSec then
		lastClankTime = now
		local impactAlpha = math.clamp(
			(bumpImpulse - mix.BumpClankThreshold) / math.max(mix.BumpClankMaxImpulse - mix.BumpClankThreshold, 1),
			0.18,
			1.0
		)
		local clankPitch = lerp(cues.CabinClank.PitchMin, cues.CabinClank.PitchMax, math.random())
		local cabinScale = if inCabinPov then 1.0 else 0.35
		playOneShot(cues.CabinClank, anchors.Cabin, impactAlpha * cabinScale, clankPitch, nil)
	end

	-- 5. Pneumatic Air-Brake Exhaust on releasing firm service braking (BrakeAudioAnchor)
	if brakePressure > peakBrakePressure then
		peakBrakePressure = brakePressure
	end
	if
		peakBrakePressure >= mix.AirBrakeReleaseMinPeak
		and brakePressure <= mix.AirBrakeReleaseThreshold
		and (now - lastAirBrakeTime) >= mix.AirBrakeCooldownSec
	then
		lastAirBrakeTime = now
		local exhaustScale = math.clamp(peakBrakePressure, 0.45, 1.0)
		playOneShot(cues.AirBrakeExhaust, anchors.Brake, exhaustScale, nil, exteriorGroup)
		peakBrakePressure = 0
	elseif brakePressure <= 0.02 and peakBrakePressure < mix.AirBrakeReleaseMinPeak then
		peakBrakePressure = 0
	end
end

function BusAudioController.OnSeatedChanged(seated: boolean, bus: Model?)
	isSeated = seated
	if bus then
		bindToBus(bus)
	end
	if not seated then
		peakBrakePressure = 0
	end
end

function BusAudioController.SetCameraMode(mode: CameraModeId)
	cameraMode = mode
end

function BusAudioController.Start()
	if started then
		return
	end
	started = true

	ensureExteriorSoundGroup()

	local existingBus = Workspace:FindFirstChild(BUS_MODEL_NAME)
	if existingBus and existingBus:IsA("Model") then
		bindToBus(existingBus)
	end
	Workspace.ChildAdded:Connect(function(child: Instance)
		if child.Name == BUS_MODEL_NAME and child:IsA("Model") then
			task.defer(function()
				bindToBus(child)
			end)
		end
	end)

	Remotes.GetEvent("BusStateSync").OnClientEvent:Connect(function(snapshot: unknown)
		if typeof(snapshot) == "table" then
			handleStateSnapshot(snapshot :: BusStateSnapshot)
		end
	end)

	task.spawn(function()
		local ok, snap = pcall(function()
			return Remotes.GetFunction("GetBusState"):InvokeServer(boundBusId)
		end)
		if ok and typeof(snap) == "table" then
			latestState = snap :: BusStateSnapshot
		end
	end)

	RunService.RenderStepped:Connect(stepAudioFrame)
end

return BusAudioController
