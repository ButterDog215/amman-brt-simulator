--!strict
--[[
	Bootstrap.server.luau
	Sole server auto-run entry point for Amman BRT Simulator.
	Initializes centralized Remotes, registers PhysicsService collision groups,
	builds the Kent C Proving Ground (when enabled), spawns the unanchored drivable
	1:1 Otokar Kent C chassis + graybox body, starts BusStateController & BusPhysicsServer,
	and applies adult avatar scaling.
]]

local PhysicsService = game:GetService("PhysicsService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = require(Shared:WaitForChild("Remotes"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local TestPadBuilder = require(Shared:WaitForChild("TestPadBuilder"))

local BusChassisBuilder = require(script.Parent:WaitForChild("BusChassisBuilder"))
local GrayboxBusBuilder = require(script.Parent:WaitForChild("GrayboxBusBuilder"))
local BusStateController = require(script.Parent:WaitForChild("BusStateController"))
local BusPhysicsServer = require(script.Parent:WaitForChild("BusPhysicsServer"))
local PlayerSettingsServer = require(script.Parent:WaitForChild("PlayerSettingsServer"))

local function ensureCollisionGroup(groupName: string)
	if not PhysicsService:IsCollisionGroupRegistered(groupName) then
		PhysicsService:RegisterCollisionGroup(groupName)
	end
end

local function setupCollisionGroups()
	local groups = GameConfig.CollisionGroups
	ensureCollisionGroup(groups.Players)
	ensureCollisionGroup(groups.Passengers)
	ensureCollisionGroup(groups.BusInterior)
	ensureCollisionGroup(groups.BusChassis)
	ensureCollisionGroup(groups.BusChassisCollider)
	ensureCollisionGroup(groups.BusWheels)

	-- Players and NPC passengers do not body-block each other in the cabin aisle
	PhysicsService:CollisionGroupSetCollidable(groups.Players, groups.Players, false)
	PhysicsService:CollisionGroupSetCollidable(groups.Players, groups.Passengers, false)
	PhysicsService:CollisionGroupSetCollidable(groups.Passengers, groups.Passengers, false)

	-- Walkable interior floor/seat/door surfaces collide with players/passengers, never with road geometry
	PhysicsService:CollisionGroupSetCollidable(groups.BusInterior, "Default", false)

	-- Invisible physics colliders (UnderbodyCollider, bevels, UpperBodyCollider, ChassisRoot, ballasts)
	-- collide with Default world geometry (roads/ramps/bridges) but NEVER block players or passengers
	PhysicsService:CollisionGroupSetCollidable(groups.BusChassisCollider, "Default", true)
	PhysicsService:CollisionGroupSetCollidable(groups.BusChassisCollider, groups.Players, false)
	PhysicsService:CollisionGroupSetCollidable(groups.BusChassisCollider, groups.Passengers, false)
	PhysicsService:CollisionGroupSetCollidable(groups.BusChassisCollider, groups.BusInterior, false)
	PhysicsService:CollisionGroupSetCollidable(groups.BusChassisCollider, groups.BusChassis, false)
	PhysicsService:CollisionGroupSetCollidable(groups.BusChassisCollider, groups.BusWheels, false)

	-- Dedicated visual wheel collision rules: never collide with chassis, interior, or players.
	PhysicsService:CollisionGroupSetCollidable(groups.BusWheels, groups.BusChassis, false)
	PhysicsService:CollisionGroupSetCollidable(groups.BusWheels, groups.BusInterior, false)
	PhysicsService:CollisionGroupSetCollidable(groups.BusWheels, groups.BusWheels, false)
	PhysicsService:CollisionGroupSetCollidable(groups.BusWheels, groups.Players, false)
	PhysicsService:CollisionGroupSetCollidable(groups.BusWheels, groups.Passengers, false)
end

local function setCharacterCollisionGroup(character: Model, groupName: string)
	for _, descendant in ipairs(character:GetDescendants()) do
		if descendant:IsA("BasePart") then
			descendant.CollisionGroup = groupName
		end
	end

	character.DescendantAdded:Connect(function(descendant: Instance)
		if descendant:IsA("BasePart") then
			descendant.CollisionGroup = groupName
		end
	end)
end

local function applyAdultAvatarScaling(character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10)
	if not humanoid or not humanoid:IsA("Humanoid") then
		return
	end

	local avatarCfg = GameConfig.Avatar
	local ok, description = pcall(function()
		return humanoid:GetAppliedDescription()
	end)

	if ok and description then
		description.HeightScale = avatarCfg.BodyHeightScale
		description.WidthScale = math.clamp(description.WidthScale, avatarCfg.BodyWidthScaleMin, avatarCfg.BodyWidthScaleMax)
		description.DepthScale = math.clamp(description.DepthScale, avatarCfg.BodyDepthScaleMin, avatarCfg.BodyDepthScaleMax)
		description.HeadScale = math.clamp(description.HeadScale, avatarCfg.HeadScaleMin, avatarCfg.HeadScaleMax)
		description.ProportionScale = math.min(description.ProportionScale, avatarCfg.ProportionScaleMax)

		pcall(function()
			humanoid:ApplyDescription(description)
		end)
	end
end

local function onPlayerAdded(player: Player)
	local function onCharacterAdded(character: Model)
		setCharacterCollisionGroup(character, GameConfig.CollisionGroups.Players)
		task.defer(applyAdultAvatarScaling, character)
	end

	player.CharacterAdded:Connect(onCharacterAdded)
	if player.Character then
		onCharacterAdded(player.Character)
	end
end

-- 1. Validate active vehicle preset & initialize centralized remotes
local activeVehicle = BusConfig.Vehicles[BusConfig.ActiveVehicleId]
assert(activeVehicle ~= nil, "BusConfig active vehicle preset missing")
assert(BusConfig.ActiveVehicle == activeVehicle, "BusConfig active vehicle mismatch")
assert(BusConfig.ModelId == activeVehicle.ModelId, "BusConfig model mismatch")

Remotes.InitServer()
PlayerSettingsServer.Start()

-- 2. Register collision groups
setupCollisionGroups()

-- 3. Build Proving Ground and unanchored drivable 1:1 active vehicle chassis + graybox body
if GameConfig.UseFlatTestPad then
	TestPadBuilder.Build()
	local chassis = BusChassisBuilder.Build(activeVehicle.DefaultBusId)
	local visualHandle = GrayboxBusBuilder.AttachToChassis(chassis)
	BusStateController.Start()
	BusStateController.RegisterBus(visualHandle)
	BusPhysicsServer.Start()
	BusPhysicsServer.RegisterBus(chassis, visualHandle)
end

-- 4. Hook player avatar scaling & collision groups
Players.PlayerAdded:Connect(onPlayerAdded)
for _, player in ipairs(Players:GetPlayers()) do
	onPlayerAdded(player)
end
