--!strict
--[[
	Bootstrap.server.luau
	Sole server auto-run entry point for Amman BRT Simulator.
	Initializes centralized Remotes, registers PhysicsService collision groups,
	builds the Kent C Proving Ground (when enabled), and applies adult avatar scaling.
]]

local PhysicsService = game:GetService("PhysicsService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = require(Shared:WaitForChild("Remotes"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local TestPadBuilder = require(Shared:WaitForChild("TestPadBuilder"))
local GrayboxBusBuilder = require(script.Parent:WaitForChild("GrayboxBusBuilder"))
local BusStateController = require(script.Parent:WaitForChild("BusStateController"))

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

	-- Players and NPC passengers do not body-block each other in the cabin aisle
	PhysicsService:CollisionGroupSetCollidable(groups.Players, groups.Players, false)
	PhysicsService:CollisionGroupSetCollidable(groups.Players, groups.Passengers, false)
	PhysicsService:CollisionGroupSetCollidable(groups.Passengers, groups.Passengers, false)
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

-- 1. Initialize centralized remotes
Remotes.InitServer()

-- 2. Register collision groups
setupCollisionGroups()

-- 3. Build Kent C Proving Ground and 1:1 stationary graybox test bus when flat test pad is enabled
if GameConfig.UseFlatTestPad then
	TestPadBuilder.Build()
	local grayboxBus = GrayboxBusBuilder.Build("KentC_Test_01")
	BusStateController.Start()
	BusStateController.RegisterBus(grayboxBus)
end

-- 4. Hook player avatar scaling & collision groups
Players.PlayerAdded:Connect(onPlayerAdded)
for _, player in ipairs(Players:GetPlayers()) do
	onPlayerAdded(player)
end
