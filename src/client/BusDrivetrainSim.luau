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
	ShiftPauseRemaining: number,
	ThrottleSpool: number,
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

local BusDrivetrainSim = {}

function BusDrivetrainSim.CreateState(): DrivetrainState
	return {
		AutoGear = 1,
		ShiftPauseRemaining = 0,
		ThrottleSpool = 0,
		SimulatedRpm = BusConfig.Transmission.IdleRpm,
		GearDisplay = "N",
	}
end

function BusDrivetrainSim.ResetState(state: DrivetrainState)
	state.AutoGear = 1
	state.ShiftPauseRemaining = 0
	state.ThrottleSpool = 0
	state.SimulatedRpm = BusConfig.Transmission.IdleRpm
	state.GearDisplay = "N"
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

	-- 6-speed automatic gearbox with 0.28s shift pauses and 3.5 km/h downshift hysteresis
	if state.ShiftPauseRemaining > 0 then
		state.ShiftPauseRemaining = math.max(0, state.ShiftPauseRemaining - dt)
	end

	local fwdKmh = math.max(0, input.SpeedMps * 3.6)
	local revKmh = math.max(0, -input.SpeedMps * 3.6)

	if gearSpec.Direction == 1 then
		local maxAutoGear = math.max(gearSpec.MaxAutoGear, 1)
		state.AutoGear = math.clamp(state.AutoGear, 1, maxAutoGear)
		if state.ShiftPauseRemaining <= 0 then
			local curSpec = autoGears[state.AutoGear]
			if state.AutoGear < maxAutoGear and fwdKmh >= curSpec.UpshiftKmh then
				state.AutoGear += 1
				state.ShiftPauseRemaining = transCfg.ShiftPauseSeconds
			elseif state.AutoGear > 1 and fwdKmh <= curSpec.DownshiftKmh then
				state.AutoGear -= 1
				state.ShiftPauseRemaining = transCfg.ShiftPauseSeconds
			end
		end
		state.GearDisplay = if input.GearId == "D" then `D{state.AutoGear}` else input.GearId
	else
		state.AutoGear = 1
		state.ShiftPauseRemaining = 0
		state.GearDisplay = input.GearId
	end

	-- Simulated diesel RPM (650 idle -> ~2,100 shift point, dropping naturally on upshifts)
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
			targetRpm = curSpec.MinRpm
				+ gFrac * (curSpec.ShiftRpm - curSpec.MinRpm)
				+ 320 * state.ThrottleSpool * (1 - math.min(gFrac, 1))
		else
			local bandSpan = math.max(curSpec.UpshiftKmh - curSpec.DownshiftKmh, 1)
			local gFrac = math.clamp((fwdKmh - curSpec.DownshiftKmh) / bandSpan, 0, 1.15)
			targetRpm = curSpec.MinRpm + gFrac * (curSpec.ShiftRpm - curSpec.MinRpm)
		end
		if state.ShiftPauseRemaining > 0 then
			targetRpm *= 0.88
		end
	end
	targetRpm = math.clamp(targetRpm, transCfg.IdleRpm, transCfg.RedlineRpm)
	state.SimulatedRpm += (targetRpm - state.SimulatedRpm) * (1 - math.exp(-10 * dt))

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

		if input.EffectiveThrottle > 0.01 and state.ShiftPauseRemaining <= 0 then
			local targetAccelMps2 = 0
			if dir == 1 then
				local curSpec = autoGears[state.AutoGear]
				local baseAccel: number
				if state.AutoGear == 1 then
					local launchT = math.clamp(signedKmh / math.max(chassisCfg.SoftLaunchMaxKmh, 1), 0, 1)
					baseAccel = curSpec.LaunchAccelMps2 + (curSpec.PeakAccelMps2 - curSpec.LaunchAccelMps2) * launchT
					if input.LookVectorY > 0.02 then
						local gradeT = math.clamp((input.LookVectorY - 0.02) / 0.045, 0, 1)
						baseAccel += chassisCfg.HillStartReserveMps2 * gradeT * (1 - launchT * 0.5)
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
				targetAccelMps2 = baseAccel * state.ThrottleSpool * govFactor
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
