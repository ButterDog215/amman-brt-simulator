--!strict
--[[
	BusSteeringSim.luau
	Client-side Otokar Kent C speed-dependent steering state machine:
	  - Realistic multi-turn city-bus wheel rate (~1.35s center-to-lock at low speed,
	    progressively slower at highway speeds for smooth lane tweaks)
	  - Stay-turned realism at rest (holds wheel angle when |speed| < 1.2 km/h)
	  - Natural rolling caster self-centering proportional to vehicle speed
	  - Optional quick-center convenience (Backspace, never automatic)
	  - Speed-sensitive Ackermann front wheel angles, dynamic caster lean,
	    and multi-turn 3D cockpit steering wheel rotation.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))

export type SteeringState = {
	SteerPos: number, -- Normalized [-1 (full left), +1 (full right)]
	EffectiveLockScale: number, -- Smoothed speed-sensitive max-lock multiplier in (0, 1]
	CenteringActive: boolean,
	SteerFLRad: number,
	SteerFRRad: number,
	CasterLeanRad: number,
	SteeringWheelRad: number,
}

export type SteeringStepInput = {
	Dt: number,
	SteerInput: number, -- Keyboard: -1 (left), 0 (none), +1 (right)
	AnalogSteerTarget: number?, -- Gamepad Thumbstick1 curved X in [-1, +1]
	ForwardSpeedKmh: number, -- Signed forward speed (+ forward, - reverse)
}

local BusSteeringSim = {}

function BusSteeringSim.CreateState(): SteeringState
	return {
		SteerPos = 0,
		EffectiveLockScale = 1,
		CenteringActive = false,
		SteerFLRad = 0,
		SteerFRRad = 0,
		CasterLeanRad = 0,
		SteeringWheelRad = 0,
	}
end

function BusSteeringSim.ResetState(state: SteeringState)
	state.SteerPos = 0
	state.EffectiveLockScale = 1
	state.CenteringActive = false
	state.SteerFLRad = 0
	state.SteerFRRad = 0
	state.CasterLeanRad = 0
	state.SteeringWheelRad = 0
end

function BusSteeringSim.RequestCenter(state: SteeringState)
	if math.abs(state.SteerPos) > 0.001 then
		state.CenteringActive = true
	else
		state.SteerPos = 0
		state.CenteringActive = false
	end
end

function BusSteeringSim.ComputeSpeedLockScale(absSpeedKmh: number): number
	local curve = BusConfig.Steering.SpeedLockCurve
	local count = #curve
	if count == 0 then
		return 1.0
	end
	if absSpeedKmh <= curve[1].SpeedKmh then
		return curve[1].Scale
	end
	for i = 1, count - 1 do
		local p0, p1 = curve[i], curve[i + 1]
		if absSpeedKmh <= p1.SpeedKmh then
			local span = math.max(p1.SpeedKmh - p0.SpeedKmh, 1e-4)
			local t = math.clamp((absSpeedKmh - p0.SpeedKmh) / span, 0, 1)
			local smoothT = t * t * (3 - 2 * t)
			return p0.Scale + (p1.Scale - p0.Scale) * smoothT
		end
	end
	return curve[count].Scale
end

function BusSteeringSim.ComputeAckermannAnglesRad(
	steerPos: number,
	absSpeedKmh: number,
	lockScaleOverride: number?
): (number, number)
	local steerCfg = BusConfig.Steering
	local dims = BusConfig.Dimensions

	local maxScale = if lockScaleOverride ~= nil
		then math.clamp(lockScaleOverride, 0.05, 1.0)
		else BusSteeringSim.ComputeSpeedLockScale(absSpeedKmh)

	local mag = math.abs(steerPos) * maxScale
	if mag < 0.001 then
		return 0, 0
	end

	local innerRad = math.rad(mag * steerCfg.MaxInnerSteerAngleDeg)
	local frontTrackM = dims.FrontTrackWidthMeters or dims.TrackWidthMeters
	local outerRad = math.min(
		math.atan(dims.WheelbaseMeters / (dims.WheelbaseMeters / math.tan(innerRad) + frontTrackM)),
		math.rad(steerCfg.MaxOuterSteerAngleDeg)
	)

	-- +Y rotation: positive turns LEFT (-X), negative turns RIGHT (+X)
	if steerPos > 0 then
		return -outerRad, -innerRad
	else
		return innerRad, outerRad
	end
end

function BusSteeringSim.Step(state: SteeringState, input: SteeringStepInput): SteeringState
	local chassisCfg = BusConfig.Chassis
	local steerCfg = BusConfig.Steering
	local dt = input.Dt
	local steerInput = input.SteerInput
	local analogTarget = input.AnalogSteerTarget or 0
	local absSpeedKmh = math.abs(input.ForwardSpeedKmh)

	-- Gentle speed-scaling on turn-in above 25 km/h while keeping counter-steer responsive
	local baseRate = 1 / math.max(chassisCfg.SteerLowSpeedFullLockSec, 0.2)
	local turnInSpan = math.max(steerCfg.TurnInSpeedMaxKmh - steerCfg.TurnInSpeedStartKmh, 1)
	local turnInFrac = math.clamp((absSpeedKmh - steerCfg.TurnInSpeedStartKmh) / turnInSpan, 0, 1)
	local turnInRate = baseRate * (1 - (1 - steerCfg.TurnInHighSpeedScale) * turnInFrac)
	local counterSteerRate = baseRate * steerCfg.CounterSteerRateMultiplier

	if math.abs(steerInput) > 0.01 then
		state.CenteringActive = false
		local dir = math.sign(steerInput)
		local isCounterSteer = math.abs(state.SteerPos) > 0.01 and (dir * state.SteerPos < 0)
		local activeRate = if isCounterSteer then counterSteerRate else turnInRate
		state.SteerPos = math.clamp(state.SteerPos + dir * activeRate * dt, -1, 1)
	elseif math.abs(analogTarget) > 0.005 then
		-- Analog thumbstick moves SteerPos smoothly toward target angle within speed-sensitive rate limits
		state.CenteringActive = false
		local target = math.clamp(analogTarget, -1, 1)
		local diff = target - state.SteerPos
		local isCounterSteer = math.abs(target) < math.abs(state.SteerPos) or (target * state.SteerPos < 0)
		local activeRate = if isCounterSteer then counterSteerRate else turnInRate
		local maxStep = activeRate * dt
		if math.abs(diff) <= maxStep then
			state.SteerPos = target
		else
			state.SteerPos = math.clamp(state.SteerPos + math.sign(diff) * maxStep, -1, 1)
		end
	elseif state.CenteringActive then
		-- Smooth manual quick-center (triggered only by CenterSteering keybind)
		local step = chassisCfg.SteerQuickCenterRate * dt
		if math.abs(state.SteerPos) <= step then
			state.SteerPos = 0
			state.CenteringActive = false
		else
			state.SteerPos -= math.sign(state.SteerPos) * step
		end
	elseif absSpeedKmh >= chassisCfg.SteerCasterMinSpeedKmh and math.abs(state.SteerPos) > 1e-4 then
		-- Natural rolling caster self-centering proportional to vehicle speed (gentle in reverse)
		local casterSpan = math.max(chassisCfg.SteerCasterRefSpeedKmh - chassisCfg.SteerCasterMinSpeedKmh, 1)
		local speedFrac = math.clamp((absSpeedKmh - chassisCfg.SteerCasterMinSpeedKmh) / casterSpan, 0, 1)
		local dirScale = if input.ForwardSpeedKmh < 0 then chassisCfg.SteerReverseCasterScale else 1.0
		local softApproach = math.clamp(math.abs(state.SteerPos) / 0.14, 0.35, 1.0)
		local casterRate = chassisCfg.SteerCasterMaxRate * speedFrac * dirScale * softApproach
		local delta = math.min(math.abs(state.SteerPos), casterRate * dt)
		state.SteerPos -= math.sign(state.SteerPos) * delta
		if math.abs(state.SteerPos) < 0.001 then
			state.SteerPos = 0
		end
	end
	-- When |speed| < SteerCasterMinSpeedKmh and no input: hold SteerPos exactly where left (stay-turned at rest)

	-- Smoothly unwind/relax speed-sensitive max lock so accelerating while holding A/D never snaps
	local targetLockScale = BusSteeringSim.ComputeSpeedLockScale(absSpeedKmh)
	local unwindAlpha = 1 - math.exp(-steerCfg.LockUnwindRate * dt)
	state.EffectiveLockScale = state.EffectiveLockScale + (targetLockScale - state.EffectiveLockScale) * unwindAlpha

	local steerFL, steerFR = BusSteeringSim.ComputeAckermannAnglesRad(state.SteerPos, absSpeedKmh, state.EffectiveLockScale)
	state.SteerFLRad = steerFL
	state.SteerFRRad = steerFR

	-- Dynamic caster/kingpin lean & cockpit steering wheel scale with actual speed-safe front lock
	local effectiveSteer = state.SteerPos * state.EffectiveLockScale
	state.CasterLeanRad = -effectiveSteer * math.rad(chassisCfg.MaxDynamicCasterLeanDeg)
	state.SteeringWheelRad = -effectiveSteer * math.rad(chassisCfg.SteeringWheelMaxDeg)

	return state
end

return BusSteeringSim
