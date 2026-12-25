--!strict
--[[
	GameConfig.luau
	Global world scale, avatar scaling, collision groups, and map/dev flags for Amman BRT Simulator.
]]

export type AvatarConfig = {
	BodyHeightScale: number,
	BodyWidthScaleMin: number,
	BodyWidthScaleMax: number,
	BodyDepthScaleMin: number,
	BodyDepthScaleMax: number,
	HeadScaleMin: number,
	HeadScaleMax: number,
	ProportionScaleMax: number,
	TargetEyeHeightMeters: number,
}

export type CollisionGroupsConfig = {
	Players: string,
	Passengers: string,
	BusInterior: string,
	BusChassis: string,
	BusChassisCollider: string,
	BusWheels: string,
}

export type WorldConfig = {
	UseFlatTestPad: boolean,
	SweilehOriginOffset: Vector3,
	ProvingGroundOrigin: Vector3,
}

local METERS_PER_STUD = 0.28
local STUDS_PER_METER = 1 / METERS_PER_STUD

local GameConfig = {
	METERS_PER_STUD = METERS_PER_STUD,
	STUDS_PER_METER = STUDS_PER_METER,

	-- Dev flag: true loads the Kent C Proving Ground centered near (0, 0, 0).
	-- Set false when loading the full Route 99 Amman map chunks.
	UseFlatTestPad = true,

	-- World origin offset for Sweileh Terminal so full Route 99 centers near (0, 0, 0).
	SweilehOriginOffset = Vector3.new(-3500, 180, -3500),

	World = table.freeze({
		UseFlatTestPad = true,
		SweilehOriginOffset = Vector3.new(-3500, 180, -3500),
		ProvingGroundOrigin = Vector3.new(0, 0, 0),
	}) :: WorldConfig,

	-- Adult eye-level avatar scaling with clamped width/depth to prevent bus window clipping.
	Avatar = table.freeze({
		BodyHeightScale = 1.08,
		BodyWidthScaleMin = 0.85,
		BodyWidthScaleMax = 1.0,
		BodyDepthScaleMin = 0.85,
		BodyDepthScaleMax = 1.0,
		HeadScaleMin = 0.9,
		HeadScaleMax = 1.0,
		ProportionScaleMax = 0.5,
		TargetEyeHeightMeters = 1.65,
	}) :: AvatarConfig,

	-- Collision groups preventing players/passengers from body-blocking and physics wheels from snagging chassis
	CollisionGroups = table.freeze({
		Players = "Players",
		Passengers = "Passengers",
		BusInterior = "BusInterior",
		BusChassis = "BusChassis",
		BusChassisCollider = "BusChassisCollider",
		BusWheels = "BusWheels",
	}) :: CollisionGroupsConfig,
}

function GameConfig.MetersToStuds(meters: number): number
	return meters * STUDS_PER_METER
end

function GameConfig.StudsToMeters(studs: number): number
	return studs * METERS_PER_STUD
end

function GameConfig.KmhToStudsPerSec(kmh: number): number
	local metersPerSec = kmh / 3.6
	return metersPerSec * STUDS_PER_METER
end

function GameConfig.StudsPerSecToKmh(studsPerSec: number): number
	local metersPerSec = studsPerSec * METERS_PER_STUD
	return metersPerSec * 3.6
end

return table.freeze(GameConfig)
