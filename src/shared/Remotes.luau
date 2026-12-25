--!strict
--[[
	Remotes.luau
	Centralized, strictly typed RemoteEvent and RemoteFunction registry.
	All network remotes must be declared and accessed exclusively through this module.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local REMOTES_FOLDER_NAME = "Remotes"

export type RemoteEventName =
	"BusActionRequest"
	| "BusDriveInput"
	| "BusGearShiftRequest"
	| "BusStateSync"
	| "RouteStateSync"
	| "PlayerSettingsUpdate"

export type RemoteFunctionName = "GetBusState" | "GetRouteState" | "GetPlayerSettings"

export type PlayerSettingsData = {
	seatY: number,
	seatZ: number,
}

export type BusStateSnapshot = {
	BusId: string,
	FrontDoorOpen: boolean,
	MiddleDoorOpen: boolean,
	HeadlightsOn: boolean,
	InteriorLightsOn: boolean,
	HazardsOn: boolean,
	LeftIndicatorOn: boolean,
	RightIndicatorOn: boolean,
	ParkingBrakeOn: boolean,
	KneelActive: boolean,
	Gear: string,
	BlinkPhase: boolean,
	Braking: boolean,
	ReverseLightsOn: boolean,
	DoorInterlockActive: boolean,
	AirPressureBar: number,
	AirPressureLow: boolean,
}

export type RemoteEventsMap = {
	BusActionRequest: RemoteEvent,
	BusDriveInput: RemoteEvent,
	BusGearShiftRequest: RemoteEvent,
	BusStateSync: RemoteEvent,
	RouteStateSync: RemoteEvent,
	PlayerSettingsUpdate: RemoteEvent,
}

export type RemoteFunctionsMap = {
	GetBusState: RemoteFunction,
	GetRouteState: RemoteFunction,
	GetPlayerSettings: RemoteFunction,
}

local EVENT_NAMES: { RemoteEventName } = {
	"BusActionRequest",
	"BusDriveInput",
	"BusGearShiftRequest",
	"BusStateSync",
	"RouteStateSync",
	"PlayerSettingsUpdate",
}

local FUNCTION_NAMES: { RemoteFunctionName } = {
	"GetBusState",
	"GetRouteState",
	"GetPlayerSettings",
}

local Remotes = {}

local eventsStore: { [string]: RemoteEvent } = {}
local functionsStore: { [string]: RemoteFunction } = {}
local initialized = false

local function getOrCreateFolder(): Folder
	local existing = ReplicatedStorage:FindFirstChild(REMOTES_FOLDER_NAME)
	if existing and existing:IsA("Folder") then
		return existing
	end
	local folder = Instance.new("Folder")
	folder.Name = REMOTES_FOLDER_NAME
	folder.Parent = ReplicatedStorage
	return folder
end

function Remotes.InitServer(): (RemoteEventsMap, RemoteFunctionsMap)
	assert(RunService:IsServer(), "Remotes.InitServer can only be called on the server")
	if initialized then
		return (eventsStore :: any) :: RemoteEventsMap, (functionsStore :: any) :: RemoteFunctionsMap
	end

	local folder = getOrCreateFolder()

	for _, eventName in ipairs(EVENT_NAMES) do
		local existing = folder:FindFirstChild(eventName)
		local remoteEvent: RemoteEvent
		if existing and existing:IsA("RemoteEvent") then
			remoteEvent = existing
		else
			remoteEvent = Instance.new("RemoteEvent")
			remoteEvent.Name = eventName
			remoteEvent.Parent = folder
		end
		eventsStore[eventName] = remoteEvent
	end

	for _, funcName in ipairs(FUNCTION_NAMES) do
		local existing = folder:FindFirstChild(funcName)
		local remoteFunction: RemoteFunction
		if existing and existing:IsA("RemoteFunction") then
			remoteFunction = existing
		else
			remoteFunction = Instance.new("RemoteFunction")
			remoteFunction.Name = funcName
			remoteFunction.Parent = folder
		end
		functionsStore[funcName] = remoteFunction
	end

	initialized = true
	return (eventsStore :: any) :: RemoteEventsMap, (functionsStore :: any) :: RemoteFunctionsMap
end

function Remotes.InitClient(timeoutSeconds: number?): (RemoteEventsMap, RemoteFunctionsMap)
	assert(RunService:IsClient(), "Remotes.InitClient can only be called on the client")
	if initialized then
		return (eventsStore :: any) :: RemoteEventsMap, (functionsStore :: any) :: RemoteFunctionsMap
	end

	local timeout = timeoutSeconds or 15
	local folder = ReplicatedStorage:WaitForChild(REMOTES_FOLDER_NAME, timeout)
	assert(folder ~= nil and folder:IsA("Folder"), "Remotes folder was not created by server in time")

	for _, eventName in ipairs(EVENT_NAMES) do
		local child = folder:WaitForChild(eventName, timeout)
		assert(child ~= nil and child:IsA("RemoteEvent"), `Missing RemoteEvent: {eventName}`)
		eventsStore[eventName] = child
	end

	for _, funcName in ipairs(FUNCTION_NAMES) do
		local child = folder:WaitForChild(funcName, timeout)
		assert(child ~= nil and child:IsA("RemoteFunction"), `Missing RemoteFunction: {funcName}`)
		functionsStore[funcName] = child
	end

	initialized = true
	return (eventsStore :: any) :: RemoteEventsMap, (functionsStore :: any) :: RemoteFunctionsMap
end

function Remotes.IsInitialized(): boolean
	return initialized
end

function Remotes.GetEvent(name: RemoteEventName): RemoteEvent
	local remote = eventsStore[name]
	assert(remote ~= nil, `Remotes not initialized or unknown RemoteEvent: {name}`)
	return remote
end

function Remotes.GetFunction(name: RemoteFunctionName): RemoteFunction
	local remote = functionsStore[name]
	assert(remote ~= nil, `Remotes not initialized or unknown RemoteFunction: {name}`)
	return remote
end

function Remotes.GetAll(): (RemoteEventsMap, RemoteFunctionsMap)
	assert(initialized, "Remotes must be initialized before calling GetAll()")
	return (eventsStore :: any) :: RemoteEventsMap, (functionsStore :: any) :: RemoteFunctionsMap
end

return Remotes
