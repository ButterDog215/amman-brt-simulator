--!strict
--[[
	BusDrivetrainSim.luau
	Client-side Otokar Kent C 6-speed automatic (ZF EcoLife) drivetrain, turbo/torque-converter
	spool-up, shift pauses & downshift hysteresis, soft-governor, and simulated diesel RPM.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))

export type DrivetrainState = {
	AutoGear: number,
	ShiftBlendRemaining: number,
	ShiftBlendDuration: number,
	ShiftBlendMinTorque: number,
	Is1To2Shift: boolean,
	Shift1To2StartRpm: number,
	ThrottleSpool: number,
	BrakePressure: number,
	KeyboardBrakePressure: number,
	KeyboardBrakeHoldAlpha: number,
	SimulatedRpm: number,
	GearDisplay: string,
}

export type DrivetrainStepInput = {
	Dt: number,
	GearId: string,
	ThrottleInput: number,
	EffectiveThrottle: number,
	BlockedByInterlock: boolean,
	StaticHoldActive: boolean,
	IsServiceBraking: boolean,
	SpeedMps: number,
	LookVectorY: number,
	AssemblyMass: number,
	GroundedRearCount: number,
}

export type DrivetrainStepOutput = {
	RearDriveForcePerWheel: number,
	RearGovBrakeForcePerWheel: number,
	DragDecelStuds: number,
	GearDisplay: string,
	Rpm: number,
}

local function smoothstep01(t: number): number
	local c = math.clamp(t, 0, 1)
	return c * c * (3 - 2 * c)
end

local BusDrivetrainSim = {}

function BusDrivetrainSim.CreateState(): DrivetrainState
	return {
		AutoGear = 1,
		ShiftBlendRemaining = 0,
		ShiftBlendDuration = 0,
		ShiftBlendMinTorque = 1,
		Is1To2Shift = false,
		Shift1To2StartRpm = BusConfig.Transmission.IdleRpm,
		ThrottleSpool = 0,
		BrakePressure = 0,
		KeyboardBrakePressure = 0,
		KeyboardBrakeHoldAlpha = 0,
		SimulatedRpm = BusConfig.Transmission.IdleRpm,
		GearDisplay = "N",
	}
end

function BusDrivetrainSim.ResetState(state: DrivetrainState)
	state.AutoGear = 1
	state.ShiftBlendRemaining = 0
	state.ShiftBlendDuration = 0
	state.ShiftBlendMinTorque = 1
	state.Is1To2Shift = false
	state.Shift1To2StartRpm = BusConfig.Transmission.IdleRpm
	state.ThrottleSpool = 0
	state.BrakePressure = 0
	state.KeyboardBrakePressure = 0
	state.KeyboardBrakeHoldAlpha = 0
	state.SimulatedRpm = BusConfig.Transmission.IdleRpm
	state.GearDisplay = "N"
end

function BusDrivetrainSim.StepBrakePressure(
	state: DrivetrainState,
	keyboardPressed: boolean,
	analogBrake: number,
	dt: number
): number
	local airCfg = BusConfig.AirBrakes
	local initialBite = airCfg.KeyboardBrakeInitialBite
	local rampSec = math.max(airCfg.KeyboardBrakeRampSeconds, 0.05)
	local releaseSec = math.max(airCfg.KeyboardBrakeReleaseSeconds, 0.02)
	local exp = math.max(airCfg.KeyboardBrakeCurveExponent, 1.0)
	local span = math.max(1 - initialBite, 1e-4)

	if keyboardPressed then
		-- Preserve continuity if feathering mid-release
		if state.KeyboardBrakePressure > initialBite then
			local norm = math.clamp((state.KeyboardBrakePressure - initialBite) / span, 0, 1)
			state.KeyboardBrakeHoldAlpha = math.max(state.KeyboardBrakeHoldAlpha, norm ^ (1 / exp))
		end
		state.KeyboardBrakeHoldAlpha = math.min(1, state.KeyboardBrakeHoldAlpha + dt / rampSec)
		state.KeyboardBrakePressure = initialBite + span * (state.KeyboardBrakeHoldAlpha ^ exp)
	else
		state.KeyboardBrakePressure = math.max(0, state.KeyboardBrakePressure - dt / releaseSec)
		if state.KeyboardBrakePressure <= initialBite then
			state.KeyboardBrakeHoldAlpha = 0
		else
			local norm = math.clamp((state.KeyboardBrakePressure - initialBite) / span, 0, 1)
			state.KeyboardBrakeHoldAlpha = norm ^ (1 / exp)
		end
	end

	local clampedAnalog = math.clamp(analogBrake, 0, 1)
	if clampedAnalog > 0 and not keyboardPressed then
		-- Direct analog L2 control without keyboard release tail
		state.KeyboardBrakePressure = 0
		state.KeyboardBrakeHoldAlpha = 0
		state.BrakePressure = clampedAnalog
	else
		state.BrakePressure = math.max(state.KeyboardBrakePressure, clampedAnalog)
	end

	return state.BrakePressure
end

function BusDrivetrainSim.Step(state: DrivetrainState, input: DrivetrainStepInput): DrivetrainStepOutput
	local chassisCfg = BusConfig.Chassis
	local transCfg = BusConfig.Transmission
	local metersPerStud = GameConfig.METERS_PER_STUD
	local dt = input.Dt

	local gearSpec = (transCfg.Gears :: { [string]: BusConfig.GearSpec })[input.GearId] or transCfg.Gears.N
	local autoGears = transCfg.AutoGears

	-- Smooth turbo / torque-converter spool-up (~1.1s to full boost) and crisp release (~0.2s)
	if input.EffectiveThrottle > 0.01 then
		state.ThrottleSpool += (input.EffectiveThrottle - state.ThrottleSpool)
			* (1 - math.exp(-dt / chassisCfg.ThrottleSpoolTauSec))
	else
		state.ThrottleSpool = math.max(0, state.ThrottleSpool - dt / chassisCfg.ThrottleReleaseSec)
	end

	-- 6-speed automatic ZF EcoLife gearbox with smooth powershift torque blending & 3.5 km/h hysteresis
	if state.ShiftBlendRemaining > 0 then
		state.ShiftBlendRemaining = math.max(0, state.ShiftBlendRemaining - dt)
		if state.ShiftBlendRemaining <= 0 then
			state.Is1To2Shift = false
		end
	end

	local fwdKmh = math.max(0, input.SpeedMps * 3.6)
	local revKmh = math.max(0, -input.SpeedMps * 3.6)

	if gearSpec.Direction == 1 then
		local maxAutoGear = math.max(gearSpec.MaxAutoGear, 1)
		state.AutoGear = math.clamp(state.AutoGear, 1, maxAutoGear)
		if state.ShiftBlendRemaining <= 0 then
			local curSpec = autoGears[state.AutoGear]
			if state.AutoGear < maxAutoGear and fwdKmh >= curSpec.UpshiftKmh then
				local fromGear = state.AutoGear
				state.AutoGear += 1
				if fromGear == 1 then
					state.Is1To2Shift = true
					state.Shift1To2StartRpm = state.SimulatedRpm
					state.ShiftBlendDuration = transCfg.Shift1To2Duration
					state.ShiftBlendMinTorque = transCfg.Shift1To2TorqueFloor
				else
					state.Is1To2Shift = false
					state.ShiftBlendDuration = transCfg.ShiftBlendHighSeconds
					state.ShiftBlendMinTorque = transCfg.ShiftBlendHighMinTorque
				end
				state.ShiftBlendRemaining = state.ShiftBlendDuration
			elseif state.AutoGear > 1 and fwdKmh <= curSpec.DownshiftKmh then
				state.AutoGear -= 1
				state.Is1To2Shift = false
				state.ShiftBlendDuration = transCfg.ShiftBlendDownshiftSeconds
				state.ShiftBlendMinTorque = transCfg.ShiftBlendDownshiftMinTorque
				state.ShiftBlendRemaining = state.ShiftBlendDuration
			end
		end
		state.GearDisplay = if input.GearId == "D" then `D{state.AutoGear}` else input.GearId
	else
		state.AutoGear = 1
		state.ShiftBlendRemaining = 0
		state.ShiftBlendDuration = 0
		state.ShiftBlendMinTorque = 1
		state.Is1To2Shift = false
		state.GearDisplay = input.GearId
	end

	-- Torque blend during gear shifts (never a harsh 0% torque cut)
	local shiftTorqueScale = 1.0
	local shiftProgress = 0
	if state.ShiftBlendRemaining > 0 and state.ShiftBlendDuration > 1e-4 then
		shiftProgress = math.clamp(1 - (state.ShiftBlendRemaining / state.ShiftBlendDuration), 0, 1)
		if state.Is1To2Shift then
			-- Smooth 3-stage S-curve hydraulic clutch-sync for 1 -> 2:
			-- ease torque down to floor as 1st releases -> brief sync plateau -> progressive 2nd-gear lock-up
			local dip: number
			if shiftProgress < 0.28 then
				dip = smoothstep01(shiftProgress / 0.28)
			elseif shiftProgress < 0.52 then
				dip = 1.0
			else
				dip = 1.0 - smoothstep01((shiftProgress - 0.52) / 0.48)
			end
			shiftTorqueScale = 1 - (1 - state.ShiftBlendMinTorque) * dip
		else
			local dip = 0.5 * (1 - math.cos(2 * math.pi * shiftProgress))
			shiftTorqueScale = 1 - (1 - state.ShiftBlendMinTorque) * dip
		end
	end

	-- Simulated diesel RPM (650 idle -> ~2,100 shift point, with 1st-gear converter slip & 1->2 sync sweep)
	local targetRpm = transCfg.IdleRpm
	if gearSpec.Direction == 0 or input.BlockedByInterlock then
		if input.GearId == "N" and input.ThrottleInput > 0.01 then
			targetRpm = transCfg.IdleRpm + 650 * state.ThrottleSpool
		end
	elseif gearSpec.Direction == -1 then
		local revFrac = math.clamp(revKmh / math.max(chassisCfg.ReverseMaxKmh, 1), 0, 1.1)
		targetRpm = transCfg.IdleRpm
			+ revFrac * (1700 - transCfg.IdleRpm)
			+ 220 * state.ThrottleSpool * (1 - math.min(revFrac, 1))
	else
		local curSpec = autoGears[state.AutoGear]
		if state.AutoGear == 1 then
			local gFrac = math.clamp(fwdKmh / math.max(curSpec.UpshiftKmh, 1), 0, 1.15)
			local lockupTaper = 1 - 0.70 * smoothstep01((gFrac - 0.35) / 0.65)
			local converterSlip = transCfg.ConverterSlipMaxRpm * state.ThrottleSpool * lockupTaper
			targetRpm = curSpec.MinRpm
				+ gFrac * (curSpec.ShiftRpm - curSpec.MinRpm)
				+ converterSlip
		else
			local bandSpan = math.max(curSpec.UpshiftKmh - curSpec.DownshiftKmh, 1)
			local gFrac = math.clamp((fwdKmh - curSpec.DownshiftKmh) / bandSpan, 0, 1.15)
			targetRpm = curSpec.MinRpm + gFrac * (curSpec.ShiftRpm - curSpec.MinRpm)
		end
	end
	targetRpm = math.clamp(targetRpm, transCfg.IdleRpm, transCfg.RedlineRpm)

	if state.Is1To2Shift and state.ShiftBlendRemaining > 0 and state.ShiftBlendDuration > 1e-4 then
		local syncTargetRpm = state.Shift1To2StartRpm
			+ (targetRpm - state.Shift1To2StartRpm) * smoothstep01(shiftProgress)
		local syncRate = math.max(transCfg.Shift1To2RpmSyncRate, 0.5)
		state.SimulatedRpm += (syncTargetRpm - state.SimulatedRpm) * (1 - math.exp(-syncRate * dt))
	else
		state.SimulatedRpm += (targetRpm - state.SimulatedRpm) * (1 - math.exp(-10 * dt))
	end

	-- Compute total longitudinal drive force from real-world target accel (m/s^2 -> studs/s^2)
	-- and divide evenly across grounded rear wheels (never doubled, never inflated by Gravity)
	local rearDriveForcePerWheel = 0
	local rearGovBrakeForcePerWheel = 0
	if
		not input.StaticHoldActive
		and not input.IsServiceBraking
		and input.GroundedRearCount > 0
		and gearSpec.Direction ~= 0
	then
		local dir = gearSpec.Direction
		local signedKmh = if dir == 1 then fwdKmh else revKmh
		local maxKmh = gearSpec.MaxSpeedKmh

		if input.EffectiveThrottle > 0.01 then
			local targetAccelMps2 = 0
			if dir == 1 then
				local curSpec = autoGears[state.AutoGear]
				local baseAccel: number
				if state.AutoGear == 1 then
					local launchT = math.clamp(signedKmh / math.max(chassisCfg.SoftLaunchMaxKmh, 1), 0, 1)
					baseAccel = curSpec.LaunchAccelMps2 + (curSpec.PeakAccelMps2 - curSpec.LaunchAccelMps2) * launchT
					if input.LookVectorY > 0.02 then
						-- Low-gear torque-converter hill-climb reserve supporting >= 30% factory gradeability
						local maxGrade = (chassisCfg.MinGradeabilityPercent or 30.0) / 100
						local maxSinTheta = maxGrade / math.sqrt(1 + maxGrade * maxGrade)
						local gradeSin = math.min(input.LookVectorY, maxSinTheta)
						local gradeGravityMps2 = chassisCfg.RealWorldGravityMps2 * gradeSin
						local gradeT = math.clamp((input.LookVectorY - 0.02) / 0.045, 0, 1)
						baseAccel += math.max(
							chassisCfg.HillStartReserveMps2 * gradeT * (1 - launchT * 0.5),
							gradeGravityMps2 * 0.85 * (1 - launchT * 0.35)
						)
					end
				else
					local bandT = math.clamp(
						(signedKmh - curSpec.MinKmh) / math.max(curSpec.UpshiftKmh - curSpec.MinKmh, 1),
						0,
						1
					)
					baseAccel = curSpec.PeakAccelMps2
						- (curSpec.PeakAccelMps2 - curSpec.LaunchAccelMps2) * math.abs(bandT - 0.45) * 0.6
				end
				local softStart = if input.GearId == "D"
					then chassisCfg.GovernorSoftStartKmh
					else math.max(maxKmh - 1.5, 1)
				local govFactor = if signedKmh >= maxKmh
					then 0
					elseif signedKmh > softStart then math.clamp(
						(maxKmh - signedKmh) / math.max(maxKmh - softStart, 0.5),
						0,
						1
					)
					else 1
				targetAccelMps2 = baseAccel * state.ThrottleSpool * govFactor * shiftTorqueScale
			else
				local launchT = math.clamp(signedKmh / 6.0, 0, 1)
				local baseAccel = chassisCfg.ReverseLaunchAccelMps2
					+ (chassisCfg.ReversePeakAccelMps2 - chassisCfg.ReverseLaunchAccelMps2) * launchT
				local softStart = math.max(maxKmh - 1.5, 1)
				local govFactor = if signedKmh >= maxKmh
					then 0
					elseif signedKmh > softStart then math.clamp(
						(maxKmh - signedKmh) / math.max(maxKmh - softStart, 0.5),
						0,
						1
					)
					else 1
				targetAccelMps2 = baseAccel * state.ThrottleSpool * govFactor
			end

			local targetAccelStuds = targetAccelMps2 / metersPerStud
			rearDriveForcePerWheel = (input.AssemblyMass * targetAccelStuds * dir) / input.GroundedRearCount
		end

		-- Strict soft-governor at 75 km/h (and smooth downhill engine braking in manual 1/2/3)
		if signedKmh > maxKmh then
			local overKmh = signedKmh - maxKmh
			local brakeMps2 = if (input.GearId == "1" or input.GearId == "2" or input.GearId == "3")
				then math.min(chassisCfg.EngineBrakeDecelMps2, overKmh * 0.45)
				else math.min(1.5, overKmh * 0.55)
			rearGovBrakeForcePerWheel = -(input.AssemblyMass * (brakeMps2 / metersPerStud) * dir)
				/ input.GroundedRearCount
		end
	end

	local dragDecelStuds = (
		chassisCfg.RollingDragDecelMps2
		+ chassisCfg.AeroDragCoeffPerM * (input.SpeedMps * input.SpeedMps)
	) / metersPerStud

	return {
		RearDriveForcePerWheel = rearDriveForcePerWheel,
		RearGovBrakeForcePerWheel = rearGovBrakeForcePerWheel,
		DragDecelStuds = dragDecelStuds,
		GearDisplay = state.GearDisplay,
		Rpm = state.SimulatedRpm,
	}
end

return BusDrivetrainSim
