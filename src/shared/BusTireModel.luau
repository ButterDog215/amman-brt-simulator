--!strict
--[[
	BusTireModel.luau
	Shared commercial city-bus tire lateral grip cap model used by both client
	(ChassisDriveController) and server (BusPhysicsServer).
	Clamps dynamic lateral tire friction above crawl speed (>= 1.5 studs/s) to
	mu * earthNormalForce (FrontLateralMu = 0.52, RearLateralMu = 0.58) so the
	bus corners at a realistic ~0.55 G with controllable front understeer while
	preserving 0.0-drift low-speed static stiction (< 1.5 studs/s).
]]

local BusConfig = require(script.Parent:WaitForChild("BusConfig"))

local BusTireModel = {}

function BusTireModel.GetLateralMu(isFront: boolean): number
	local tiresCfg = BusConfig.Tires
	return if isFront then tiresCfg.FrontLateralMu else tiresCfg.RearLateralMu
end

function BusTireModel.ComputeMaxLateralForce(
	isFront: boolean,
	wheelNormalForce: number,
	workspaceGravity: number,
	aboveCrawlSpeed: boolean
): number
	if wheelNormalForce <= 0 then
		return 0
	end
	local chassisCfg = BusConfig.Chassis
	if not aboveCrawlSpeed then
		return chassisCfg.StaticHoldFrictionCoeff * wheelNormalForce
	end
	local mu = BusTireModel.GetLateralMu(isFront)
	local earthScale = math.min(1.0, chassisCfg.EarthGravityStudsPerSec2 / math.max(workspaceGravity, 1e-3))
	return mu * wheelNormalForce * earthScale
end

function BusTireModel.ComputeLateralForce(
	isFront: boolean,
	wheelNormalForce: number,
	cornerMass: number,
	vLat: number,
	rightAxisY: number,
	latGain: number,
	workspaceGravity: number,
	aboveCrawlSpeed: boolean,
	includeEarthSlopeHold: boolean?
): (number, number)
	local chassisCfg = BusConfig.Chassis
	local earthG = chassisCfg.EarthGravityStudsPerSec2
	local excessG = math.max(0, workspaceGravity - earthG)
	local slopeLatComp = cornerMass * excessG * rightAxisY

	local maxLat = BusTireModel.ComputeMaxLateralForce(isFront, wheelNormalForce, workspaceGravity, aboveCrawlSpeed)
	local earthSlopeTerm = if includeEarthSlopeHold then (cornerMass * math.min(workspaceGravity, earthG) * rightAxisY) else 0
	local fLatDynamic = math.clamp(earthSlopeTerm - vLat * cornerMass * latGain, -maxLat, maxLat)
	return slopeLatComp + fLatDynamic, slopeLatComp
end

return BusTireModel
