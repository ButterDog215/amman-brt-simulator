--!strict
--[[
	BusAudioController.luau
	Physics-driven 60 FPS multi-layer 3D spatial King Long XMQ6127AGW audio engine.
	- Binds safely to BusChassisBuilder spatial Attachments once ChassisRoot + all 7 anchors replicate
	- Reads swap-ready sound slots & quiet-cabin mixing curves from BusConfig.Audio
	- Drives FFT-calibrated idle/cruise/load loops, subtle ZF whine, hollow pothole thuds,
	  full-stop-only pneumatic brake exhaust, split front (no-beep) vs. mid (beep) doors,
	  ECAS kneel air cues, cockpit clicks/blinker relay, and dynamic Interior/Exterior EQ
]]

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local BusAudioHelpers = require(script.Parent:WaitForChild("BusAudioHelpers"))
local ChassisDriveController = require(script.Parent:WaitForChild("ChassisDriveController"))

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
	EngineCruise: Sound?,
	EngineLoad: Sound?,
	TurboSpool: Sound?,
	TransWhine: Sound?,
	Horn: Sound?,
}

local BUS_MODEL_NAME = BusConfig.ActiveVehicle.ModelName
local BusAudioController = {}

local exteriorGroup: SoundGroup? = nil
local cabinMuffleEq: EqualizerSoundEffect? = nil
local tunnelReverb: ReverbSoundEffect? = nil
local tunnelZones: { BasePart } = {}
local tunnelBlend = 0

local boundBus: Model? = nil
local boundBusId: string? = nil
local boundGeneration = 0
local anchors: AudioAnchors = {}
local loops: LoopRig = {}
local preloadedCues: { Sound } = {}
local relayTickSound: Sound? = nil
local relayTockSound: Sound? = nil
local tellTaleL: BasePart? = nil
local tellTaleR: BasePart? = nil

local isSeated = false
local cameraMode: CameraModeId = BusConfig.Camera.DefaultMode
local latestState: BusStateSnapshot? = nil

local brakeStopArmed = false
local brakedSinceArmed = false
local lastAirBrakeTime = 0
local lastClankTime = 0
local lastSwitchClickTime = 0
local lastBlinkHalfCycle: number? = nil
local prevSpeedKmh = 0
local smoothedRpm = BusConfig.Transmission.IdleRpm
local smoothedLoad = 0
local hornActive = false
local hornFadeTween: Tween? = nil
local lastKneelState = "Level"
local kneelStateConn: RBXScriptConnection? = nil
local activeKneelSound: Sound? = nil
local started = false

local isValidSoundId = BusAudioHelpers.IsValidSoundId
local lerp = BusAudioHelpers.Lerp
local computeEnginePitch = BusAudioHelpers.ComputeEnginePitch
local playOneShot = BusAudioHelpers.PlayOneShot
local fadeOutSound = BusAudioHelpers.FadeOutSound

local function destroyLoopRig()
	if hornFadeTween then
		hornFadeTween:Cancel()
		hornFadeTween = nil
	end
	hornActive = false
	for _, snd in ipairs({
		loops.CabinIdleHum,
		loops.EngineIdle,
		loops.EngineCruise,
		loops.EngineLoad,
		loops.TurboSpool,
		loops.TransWhine,
		loops.Horn,
	} :: { Sound? }) do
		if snd then
			pcall(function()
				snd:Stop()
				snd:Destroy()
			end)
		end
	end
	for _, cueSound in ipairs(preloadedCues) do
		if cueSound then
			pcall(function()
				cueSound:Stop()
				cueSound:Destroy()
			end)
		end
	end
	table.clear(preloadedCues)
	relayTickSound = nil
	relayTockSound = nil
	loops = {}
end

local function getAirHissScale(): number
	if isSeated and cameraMode == "DriverPOV" then
		return BusConfig.Audio.Mix.InteriorAirMuffleScale
	end
	return 1.0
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
	local airScale = getAirHissScale()

	if nextState == "Kneeling" then
		fadeOutSound(activeKneelSound)
		activeKneelSound = playOneShot(cue, anchor, 0.95 * airScale, 0.78, exteriorGroup)
	elseif nextState == "Raising" then
		fadeOutSound(activeKneelSound)
		activeKneelSound = playOneShot(cue, anchor, 0.55 * airScale, 1.12, exteriorGroup)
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

	if not bus then
		boundGeneration += 1
		if kneelStateConn then
			kneelStateConn:Disconnect()
			kneelStateConn = nil
		end
		fadeOutSound(activeKneelSound)
		activeKneelSound = nil
		destroyLoopRig()
		boundBus = nil
		boundBusId = nil
		anchors = {}
		tellTaleL = nil
		tellTaleR = nil
		lastBlinkHalfCycle = nil
		lastKneelState = "Level"
		return
	end

	-- Replication guard: do NOT lock boundBus until ChassisRoot and all 7 spatial anchors exist
	local root = bus.PrimaryPart or bus:FindFirstChild("ChassisRoot")
	if not root or not root:IsA("BasePart") then
		return
	end

	local function findAtt(name: string): Attachment?
		local inst = root:FindFirstChild(name)
		return if inst and inst:IsA("Attachment") then inst else nil
	end

	local engineAtt = findAtt("EngineAudioAnchor")
	local cabinAtt = findAtt("CabinAudioAnchor")
	local brakeAtt = findAtt("BrakeAudioAnchor")
	local kneelAtt = findAtt("KneelAudioAnchor")
	local frontDoorAtt = findAtt("FrontDoorAudioAnchor")
	local midDoorAtt = findAtt("MidDoorAudioAnchor")
	local cockpitAtt = findAtt("CockpitAudioAnchor")

	local anchorCount = 0
	for _, att in ipairs({ engineAtt, cabinAtt, brakeAtt, kneelAtt, frontDoorAtt, midDoorAtt, cockpitAtt } :: { Attachment? }) do
		if att then
			anchorCount += 1
		end
	end
	if not engineAtt or not cabinAtt or anchorCount < 7 then
		return
	end

	if kneelStateConn then
		kneelStateConn:Disconnect()
		kneelStateConn = nil
	end
	fadeOutSound(activeKneelSound)
	activeKneelSound = nil
	destroyLoopRig()

	boundGeneration += 1
	local myGen = boundGeneration
	boundBus = bus
	boundBusId = bus:GetAttribute("BusId") :: string?
	tellTaleL = nil
	tellTaleR = nil
	lastBlinkHalfCycle = nil
	lastKneelState = "Level"

	anchors = {
		Engine = engineAtt,
		Cabin = cabinAtt,
		Brake = brakeAtt,
		KneelRight = kneelAtt,
		FrontDoor = frontDoorAtt,
		MidDoor = midDoorAtt,
		Cockpit = cockpitAtt,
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
	local createLoop = BusAudioHelpers.CreateLoopSound
	local preloadCue = BusAudioHelpers.CreatePreloadedCue

	loops = {
		CabinIdleHum = createLoop("Loop_CabinIdleHum", cues.CabinIdleHum, anchors.Cabin, nil),
		EngineIdle = createLoop("Loop_EngineIdle", cues.EngineIdle, anchors.Engine, exteriorGroup),
		EngineCruise = createLoop("Loop_EngineCruise", cues.EngineCruise, anchors.Engine, exteriorGroup),
		EngineLoad = createLoop("Loop_EngineLoad", cues.EngineLoad, anchors.Engine, exteriorGroup),
		TurboSpool = createLoop("Loop_TurboSpool", cues.TurboSpool, anchors.Engine, exteriorGroup),
		TransWhine = createLoop("Loop_TransWhine", cues.TransWhine, anchors.Engine, exteriorGroup),
		Horn = nil,
	}

	if anchors.Cockpit and isValidSoundId(cues.Horn.SoundId) then
		local hornSound = createLoop("Loop_Horn", cues.Horn, anchors.Cockpit, exteriorGroup)
		if hornSound then
			pcall(function()
				hornSound:Stop()
			end)
			hornSound.Volume = 0
			loops.Horn = hornSound
		end
	end

	preloadCue("Cue_PotholeThud", cues.PotholeThud, anchors.Brake, nil, preloadedCues)
	preloadCue("Cue_AirBrakeExhaust", cues.AirBrakeExhaust, anchors.Brake, exteriorGroup, preloadedCues)
	preloadCue("Cue_KneelAirDump", cues.KneelAirDump, anchors.KneelRight, exteriorGroup, preloadedCues)
	preloadCue("Cue_FrontDoorOpen", cues.FrontDoorOpen, anchors.FrontDoor, exteriorGroup, preloadedCues)
	preloadCue("Cue_FrontDoorClose", cues.FrontDoorClose, anchors.FrontDoor, exteriorGroup, preloadedCues)
	preloadCue("Cue_MidDoorOpen", cues.DoorOpen, anchors.MidDoor, exteriorGroup, preloadedCues)
	preloadCue("Cue_MidDoorClose", cues.DoorClose, anchors.MidDoor, exteriorGroup, preloadedCues)
	preloadCue("Cue_ValidatorBeep", cues.ValidatorBeep, anchors.FrontDoor, nil, preloadedCues)
	preloadCue("Cue_StopChime", cues.StopChime, anchors.Cabin, nil, preloadedCues)
	preloadCue("Cue_SwitchClick", cues.SwitchClick, anchors.Cockpit, nil, preloadedCues)
	preloadCue("Cue_EngineStart", cues.EngineStart, anchors.Engine, exteriorGroup, preloadedCues)
	preloadCue("Cue_EngineStop", cues.EngineStop, anchors.Engine, exteriorGroup, preloadedCues)
	relayTickSound = preloadCue("Relay_BlinkerTick", cues.BlinkerTick, anchors.Cockpit, nil, preloadedCues)
	relayTockSound = preloadCue("Relay_BlinkerTock", cues.BlinkerTock, anchors.Cockpit, nil, preloadedCues)

	local boundCount = #preloadedCues
	for _, snd in ipairs({
		loops.CabinIdleHum,
		loops.EngineIdle,
		loops.EngineCruise,
		loops.EngineLoad,
		loops.TurboSpool,
		loops.TransWhine,
		loops.Horn,
	} :: { Sound? }) do
		if snd then
			boundCount += 1
		end
	end

	print(`[BusAudio] Bound {boundCount} sounds on {bus.Name} (Anchors: {anchorCount})`)

	task.delay(2.0, function()
		if boundGeneration ~= myGen or boundBus ~= bus then
			return
		end
		local unloaded: { string } = {}
		for _, item in ipairs({
			{ Name = "EngineIdle", Sound = loops.EngineIdle },
			{ Name = "EngineCruise", Sound = loops.EngineCruise },
			{ Name = "EngineLoad", Sound = loops.EngineLoad },
			{ Name = "TransWhine", Sound = loops.TransWhine },
		}) do
			local snd = item.Sound
			if snd and not snd.IsLoaded then
				table.insert(unloaded, `{item.Name}={snd.SoundId}`)
			end
		end
		if #unloaded > 0 then
			warn(`[BusAudio] Unloaded engine SoundIds after 2s (check Roblox audio permissions): {table.concat(unloaded, ", ")}`)
		end
	end)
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

	-- Front entrance door: soft pneumatic hiss + latch synced to 1.80s open / 2.25s close (ZERO warning beep)
	local doorFade = BusConfig.Audio.Mix.DoorTailFadeSec
	if nextSnap.FrontDoorOpen ~= prev.FrontDoorOpen then
		local frontCue = if nextSnap.FrontDoorOpen then cues.FrontDoorOpen else cues.FrontDoorClose
		if isValidSoundId(frontCue.SoundId) then
			playOneShot(frontCue, anchors.FrontDoor, 1.0, nil, exteriorGroup, doorFade)
		else
			playOneShot(cues.DoorPneumatic, anchors.FrontDoor, 1.0, nil, exteriorGroup, doorFade)
		end
		playSwitchClick()
	end

	-- Middle exit door: synced to 2.35s open / 3.30s close (including 0.50s warning beep lead)
	if nextSnap.MiddleDoorOpen ~= prev.MiddleDoorOpen then
		if nextSnap.MiddleDoorOpen then
			if isValidSoundId(cues.DoorOpen.SoundId) then
				playOneShot(cues.DoorOpen, anchors.MidDoor, 1.0, nil, exteriorGroup, doorFade)
			else
				playOneShot(cues.DoorPneumatic, anchors.MidDoor, 1.0, nil, exteriorGroup, doorFade)
			end
		else
			if isValidSoundId(cues.DoorClose.SoundId) then
				playOneShot(cues.DoorClose, anchors.MidDoor, 1.0, nil, exteriorGroup, doorFade)
			else
				playOneShot(cues.DoorPneumatic, anchors.MidDoor, 1.0, nil, exteriorGroup, doorFade)
				playOneShot(cues.DoorWarningBeep, anchors.MidDoor, 1.0, 1.0, exteriorGroup)
			end
		end
		playSwitchClick()
	end

	-- Parking Brake valve hiss (muffled slightly inside DriverPOV, full clarity outside)
	if nextSnap.ParkingBrakeOn ~= prev.ParkingBrakeOn then
		local pitch = if nextSnap.ParkingBrakeOn then cues.ParkingBrakeHiss.PitchMax else cues.ParkingBrakeHiss.PitchMin
		playOneShot(cues.ParkingBrakeHiss, anchors.Brake, getAirHissScale(), pitch, exteriorGroup)
		playSwitchClick()
	end

	if nextSnap.KneelActive ~= prev.KneelActive then
		playSwitchClick()
	end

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

local function isInTunnelZone(): boolean
	if #tunnelZones == 0 then
		return false
	end
	local busPos: Vector3? = if boundBus and boundBus.PrimaryPart then boundBus.PrimaryPart.Position else nil
	local cam = Workspace.CurrentCamera
	local camPos: Vector3? = if cam then cam.CFrame.Position else nil
	for _, zone in ipairs(tunnelZones) do
		if zone.Parent then
			if busPos and BusAudioHelpers.IsPointInPartBounds(busPos, zone) then
				return true
			end
			if camPos and BusAudioHelpers.IsPointInPartBounds(camPos, zone) then
				return true
			end
		end
	end
	return false
end

local function stepAcoustics(dt: number)
	local group = exteriorGroup
	local eq = cabinMuffleEq
	if not group or not eq then
		return
	end

	local mix = BusConfig.Audio.Mix
	local acoustics = mix.Acoustics
	local tunnelCfg = mix.Tunnel
	local inCabinPov = isSeated and cameraMode == "DriverPOV"
	local anyDoorOpen = latestState ~= nil and (latestState.FrontDoorOpen or latestState.MiddleDoorOpen)

	local target = if inCabinPov
		then (if anyDoorOpen then acoustics.InteriorDoorOpen else acoustics.InteriorClosed)
		else acoustics.Exterior

	local targetTunnel = if isInTunnelZone() then 1 else 0
	local tunnelStep = dt / math.max(tunnelCfg.BlendTimeSec, 0.05)
	if targetTunnel > tunnelBlend then
		tunnelBlend = math.min(1, tunnelBlend + tunnelStep)
	else
		tunnelBlend = math.max(0, tunnelBlend - tunnelStep)
	end

	local alpha = 1 - math.exp(-mix.AcousticsSmoothRate * dt)
	local targetLow = target.LowGain + tunnelCfg.EqLowBoost * tunnelBlend
	local targetMid = target.MidGain + tunnelCfg.EqMidBoost * tunnelBlend
	eq.LowGain = lerp(eq.LowGain, targetLow, alpha)
	eq.MidGain = lerp(eq.MidGain, targetMid, alpha)
	eq.HighGain = lerp(eq.HighGain, target.HighGain, alpha)
	group.Volume = lerp(group.Volume, target.GroupVolume, alpha)

	if tunnelReverb then
		local wetInside = if inCabinPov
			then (if anyDoorOpen then tunnelCfg.WetInteriorDoorOpen else tunnelCfg.WetInteriorClosed)
			else tunnelCfg.WetExterior
		tunnelReverb.WetLevel = lerp(tunnelCfg.DryWetLevel, wetInside, tunnelBlend)
	end
end

local function stopRelaySounds()
	if relayTickSound and relayTickSound.IsPlaying then
		pcall(function()
			relayTickSound:Stop()
		end)
	end
	if relayTockSound and relayTockSound.IsPlaying then
		pcall(function()
			relayTockSound:Stop()
		end)
	end
end

local function stepBlinkerRelay()
	local state = latestState
	local active = state ~= nil and (state.HazardsOn or state.LeftIndicatorOn or state.RightIndicatorOn)
	if not active then
		if lastBlinkHalfCycle ~= nil then
			lastBlinkHalfCycle = nil
			stopRelaySounds()
		end
		return
	end

	local halfCycle = math.floor(Workspace:GetServerTimeNow() * BusConfig.Cockpit.IndicatorBlinkHz * 2)
	if halfCycle == lastBlinkHalfCycle then
		return
	end
	lastBlinkHalfCycle = halfCycle

	stopRelaySounds()
	local isEvenOn = (halfCycle % 2) == 0
	local cues = BusConfig.Audio.Cues
	local scale = getCockpitScale()
	local snd = if isEvenOn then relayTickSound else (relayTockSound or relayTickSound)
	local cue = if isEvenOn then cues.BlinkerTick else cues.BlinkerTock
	if snd and snd.Parent then
		snd.Volume = cue.BaseVolume * scale
		snd.PlaybackSpeed = lerp(cue.PitchMin, cue.PitchMax, math.random())
		pcall(function()
			snd:Play()
		end)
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
	local targetRpm = if telem.IsSeated then telem.Rpm else transCfg.IdleRpm
	local targetLoad = if telem.IsSeated then telem.ThrottleLoad else 0
	local speedKmh = if telem.IsSeated then telem.SpeedKmh else 0
	local brakePressure = if telem.IsSeated then telem.BrakePressure else 0
	local shiftPulse = if telem.IsSeated then telem.ShiftPulse else 0
	local bumpImpulse = if telem.IsSeated then telem.BumpImpulse else 0

	-- Asymmetric DJ-style smoothing: crisp throttle attack, velvety coast-down release to idle
	smoothedLoad = BusAudioHelpers.SmoothEnvelope(smoothedLoad, targetLoad, mix.ThrottleAttackRate, mix.ThrottleReleaseRate, dt)
	smoothedRpm = BusAudioHelpers.SmoothEnvelope(smoothedRpm, targetRpm, mix.RpmAttackRate, mix.RpmReleaseRate, dt)

	local rpmNorm = math.clamp((smoothedRpm - transCfg.IdleRpm) / math.max(transCfg.ShiftRpm - transCfg.IdleRpm, 1), 0, 1.15)
	local shiftDip = 1 - mix.ShiftDipDepth * shiftPulse
	local inCabinPov = isSeated and cameraMode == "DriverPOV"

	-- 1. Low Cabin Idle Vibration Hum (whisper-quiet at 650-850 RPM inside insulated DriverPOV)
	if loops.CabinIdleHum then
		local rpmDuck = BusAudioHelpers.EqualPowerFadeOut(
			(smoothedRpm - mix.CabinHumPeakRpm) / math.max(mix.CabinHumFadeEndRpm - mix.CabinHumPeakRpm, 1)
		)
		local speedDuck = 1 - math.clamp(speedKmh / math.max(mix.CabinHumFadeSpeedKmh, 1), 0, 1)
		local cabinScale = if inCabinPov then 1.0 else mix.CabinHumExteriorScale
		loops.CabinIdleHum.Volume = cues.CabinIdleHum.BaseVolume * (rpmDuck * 0.72 + speedDuck * 0.28) * speedDuck * cabinScale
		loops.CabinIdleHum.PlaybackSpeed = computeEnginePitch(cues.CabinIdleHum, smoothedRpm, rpmNorm)
	end

	-- 2. Rear Diesel Engine Equal-Power DJ Crossfade (Idle 750-1250, Cruise 950-1700, Load ~ smoothedLoad^1.4)
	local loadDrive = math.pow(math.clamp(smoothedLoad, 0, 1), mix.ThrottleLoadExponent)
	local idleFadeT = (smoothedRpm - mix.IdleFadeStartRpm) / math.max(mix.IdleFadeEndRpm - mix.IdleFadeStartRpm, 1)
	local loadRpmT = (smoothedRpm - mix.EngineCrossfadeStartRpm) / math.max(mix.EngineCrossfadeEndRpm - mix.EngineCrossfadeStartRpm, 1)

	if loops.EngineIdle then
		local idleCabScale = if inCabinPov then mix.InteriorIdleEngineScale else 1.0
		local idleEq = BusAudioHelpers.EqualPowerFadeOut(idleFadeT) * BusAudioHelpers.EqualPowerFadeOut(loadDrive * 0.52)
		loops.EngineIdle.Volume = cues.EngineIdle.BaseVolume * math.max(0.08 * (1 - loadDrive), idleEq) * shiftDip * idleCabScale
		loops.EngineIdle.PlaybackSpeed = computeEnginePitch(cues.EngineIdle, smoothedRpm, rpmNorm)
	end
	if loops.EngineCruise then
		local cruiseBell = BusAudioHelpers.EqualPowerBell(smoothedRpm, mix.EngineCruisePeakRpm, mix.EngineCruiseBandRpm)
		local speedPresence = math.clamp(speedKmh / math.max(mix.CruiseSpeedFillFullKmh, 1), 0, 1)
		local cruiseEnv = math.max(cruiseBell, speedPresence * 0.78)
		local cruiseCabScale = if inCabinPov then mix.InteriorCruiseEngineScale else 1.0
		-- Keep >=74% overrun floor when coasting at speed with 0% throttle (zero volume hole)
		local overrunFloor = mix.CruiseOverrunFloor
		local cruiseLoadPresence = overrunFloor + (1 - overrunFloor) * BusAudioHelpers.EqualPowerFadeIn(smoothedLoad)
		local cruiseVol = cruiseEnv * cruiseLoadPresence * BusAudioHelpers.EqualPowerFadeOut(loadDrive * 0.42) * shiftDip * cruiseCabScale
		loops.EngineCruise.Volume = cues.EngineCruise.BaseVolume * cruiseVol
		loops.EngineCruise.PlaybackSpeed = computeEnginePitch(cues.EngineCruise, smoothedRpm, rpmNorm)
	end
	if loops.EngineLoad then
		local loadCabScale = if inCabinPov then mix.InteriorLoadEngineScale else 1.0
		local loadRpmGain = 0.10 + 0.90 * BusAudioHelpers.EqualPowerFadeIn(loadRpmT)
		local loadThrottleGain = 0.08 + 0.92 * BusAudioHelpers.EqualPowerFadeIn(loadDrive)
		loops.EngineLoad.Volume = cues.EngineLoad.BaseVolume * loadRpmGain * loadThrottleGain * shiftDip * loadCabScale
		loops.EngineLoad.PlaybackSpeed = computeEnginePitch(cues.EngineLoad, smoothedRpm, rpmNorm)
	end
	if loops.TurboSpool then
		local spoolIntensity = math.clamp(loadDrive * (0.35 + 0.65 * rpmNorm), 0, 1) * (1 - 0.55 * shiftPulse)
		loops.TurboSpool.Volume = cues.TurboSpool.BaseVolume * spoolIntensity
		loops.TurboSpool.PlaybackSpeed = lerp(cues.TurboSpool.PitchMin, cues.TurboSpool.PitchMax, smoothedLoad * 0.6 + rpmNorm * 0.4)
	end

	-- 3. Speed-Driven ZF Transmission / Coasting Driveline Hum (15-80 km/h, >=68% coast floor)
	if loops.TransWhine then
		local startKmh = mix.TransWhineStartKmh
		local speedNorm = math.clamp((speedKmh - startKmh) / math.max(BusConfig.Chassis.GovernorKmh - startKmh, 1), 0, 1)
		local whineDrive = mix.TransWhineCoastFloor
			+ mix.TransWhineThrottleBoost * smoothedLoad
			+ mix.TransWhineBrakeBoost * brakePressure
		loops.TransWhine.Volume = cues.TransWhine.BaseVolume * speedNorm * math.min(whineDrive, 1.15) * (1 - 0.45 * shiftPulse)
		loops.TransWhine.PlaybackSpeed = lerp(cues.TransWhine.PitchMin, cues.TransWhine.PitchMax, speedNorm)
	end
	prevSpeedKmh = speedKmh

	-- 4. Suspension-Triggered Hollow Body Thud (triggers cleanly even at low idle crawl >= 2 km/h)
	local now = os.clock()
	if
		speedKmh >= mix.BumpMinSpeedKmh
		and bumpImpulse >= mix.BumpClankThreshold
		and (now - lastClankTime) >= mix.BumpClankCooldownSec
	then
		lastClankTime = now
		local impactAlpha = math.clamp(
			(bumpImpulse - mix.BumpClankThreshold) / math.max(mix.BumpClankMaxImpulse - mix.BumpClankThreshold, 1),
			0.24,
			1.0
		)
		local bumpCue = if isValidSoundId(cues.PotholeThud.SoundId) then cues.PotholeThud else cues.CabinClank
		local bumpPitch = lerp(bumpCue.PitchMin, bumpCue.PitchMax, math.random())
		local cabinScale = if inCabinPov then 1.0 else 0.55
		playOneShot(bumpCue, anchors.Brake or anchors.Cabin, impactAlpha * cabinScale, bumpPitch, nil)
	end

	-- 5. Full-Stop-Only Pneumatic Air-Brake Exhaust (arms > 6 km/h, fires once at <= 1.2 km/h after service braking)
	if speedKmh > mix.AirBrakeStopArmSpeedKmh then
		brakeStopArmed = true
	end
	if brakeStopArmed and brakePressure >= mix.AirBrakeStopMinBrakePressure then
		brakedSinceArmed = true
	end
	if
		brakeStopArmed
		and brakedSinceArmed
		and speedKmh <= mix.AirBrakeStopTriggerSpeedKmh
		and (now - lastAirBrakeTime) >= mix.AirBrakeStopCooldownSec
	then
		lastAirBrakeTime = now
		brakeStopArmed = false
		brakedSinceArmed = false
		BusAudioHelpers.PlayEnvelopeOneShot(
			cues.AirBrakeExhaust,
			anchors.Brake,
			getAirHissScale(),
			nil,
			exteriorGroup,
			mix.AirBrakeAttackSec,
			mix.AirBrakeHoldSec,
			mix.AirBrakeReleaseSec
		)
	end
end

function BusAudioController.SetHornActive(active: boolean)
	if hornActive == active then
		return
	end
	hornActive = active
	local hornSound = loops.Horn
	if not hornSound or not hornSound.Parent then
		return
	end
	if hornFadeTween then
		hornFadeTween:Cancel()
		hornFadeTween = nil
	end
	if active then
		local hornCue = BusConfig.Audio.Cues.Horn
		hornSound.Volume = hornCue.BaseVolume
		if not hornSound.IsPlaying then
			if hornCue.LoopRegionMin ~= nil then
				hornSound.TimePosition = hornCue.LoopRegionMin
			end
			pcall(function()
				hornSound:Play()
			end)
		end
	else
		hornFadeTween = fadeOutSound(hornSound, BusConfig.Audio.Mix.HornReleaseFadeSec, true)
	end
end

function BusAudioController.OnSeatedChanged(seated: boolean, bus: Model?)
	isSeated = seated
	if bus then
		bindToBus(bus)
	end
	if not seated then
		brakeStopArmed = false
		brakedSinceArmed = false
		BusAudioController.SetHornActive(false)
	end
end

function BusAudioController.SetCameraMode(mode: CameraModeId)
	cameraMode = mode
end

function BusAudioController.PlayCabinCue(cueName: "ValidatorBeep" | "StopChime")
	local cue = BusConfig.Audio.Cues[cueName]
	if cue then
		local anchor = if cueName == "ValidatorBeep" then (anchors.FrontDoor or anchors.Cabin) else anchors.Cabin
		playOneShot(cue, anchor, 1.0, nil, nil)
	end
end

function BusAudioController.Start()
	if started then
		return
	end
	started = true

	exteriorGroup, cabinMuffleEq, tunnelReverb = BusAudioHelpers.EnsureExteriorSoundGroup()

	local function registerAcousticZone(inst: Instance)
		if inst:IsA("BasePart") and inst:GetAttribute("AcousticPreset") == "Tunnel" then
			if not table.find(tunnelZones, inst) then
				table.insert(tunnelZones, inst)
			end
		end
	end
	for _, inst in ipairs(CollectionService:GetTagged("AcousticZone")) do
		registerAcousticZone(inst)
	end
	CollectionService:GetInstanceAddedSignal("AcousticZone"):Connect(registerAcousticZone)
	CollectionService:GetInstanceRemovedSignal("AcousticZone"):Connect(function(inst: Instance)
		local idx = table.find(tunnelZones, inst :: BasePart)
		if idx then
			table.remove(tunnelZones, idx)
		end
	end)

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
