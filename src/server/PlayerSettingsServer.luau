--!strict
--[[
	PlayerSettingsServer.luau
	Server authority & DataStore persistence for per-player driver settings (DriverPOV seatY/seatZ).
	Wraps all DataStoreService calls in safe pcalls and silently falls back to session-only memory
	in local Studio sessions without API access so zero warnings or errors occur.
]]

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

type PlayerSettingsData = Remotes.PlayerSettingsData

local DATASTORE_NAME = "AmmanBRT_PlayerSettings_v1"
local SAVE_DEBOUNCE_SEC = 2.5

local PlayerSettingsServer = {}

local settingsStore: DataStore? = nil
local dataStoreAvailable = false
local sessionCache: { [number]: PlayerSettingsData } = {}
local loadedUsers: { [number]: boolean } = {}
local dirtyUsers: { [number]: boolean } = {}
local saveTokens: { [number]: number } = {}
local started = false

local function clampNumber(value: unknown, minVal: number, maxVal: number, fallback: number): number
	if typeof(value) ~= "number" or value ~= value or value == math.huge or value == -math.huge then
		return fallback
	end
	return math.clamp(value, minVal, maxVal)
end

local function sanitizeSettings(raw: unknown): PlayerSettingsData
	local bounds = BusConfig.Camera.SeatAdjust
	if typeof(raw) ~= "table" then
		return {
			seatY = bounds.DefaultYStuds,
			seatZ = bounds.DefaultZStuds,
		}
	end
	local tbl = raw :: { [string]: unknown }
	return {
		seatY = clampNumber(tbl.seatY, bounds.MinYStuds, bounds.MaxYStuds, bounds.DefaultYStuds),
		seatZ = clampNumber(tbl.seatZ, bounds.MinZStuds, bounds.MaxZStuds, bounds.DefaultZStuds),
	}
end

local function initDataStore()
	local ok, store = pcall(function()
		return DataStoreService:GetDataStore(DATASTORE_NAME)
	end)
	if ok and store then
		settingsStore = store
		dataStoreAvailable = true
	else
		settingsStore = nil
		dataStoreAvailable = false
	end
end

local function loadPlayerSettings(userId: number): PlayerSettingsData
	if loadedUsers[userId] and sessionCache[userId] then
		return sessionCache[userId]
	end

	local data = sanitizeSettings(nil)
	if dataStoreAvailable and settingsStore then
		local store = settingsStore
		local ok, saved = pcall(function()
			return store:GetAsync(`player_{userId}`)
		end)
		if ok then
			data = sanitizeSettings(saved)
		else
			-- Silently fall back to session-only memory (e.g., Studio without API services)
			dataStoreAvailable = false
		end
	end

	sessionCache[userId] = data
	loadedUsers[userId] = true
	return data
end

local function flushPlayerSettings(userId: number)
	if not dirtyUsers[userId] then
		return
	end
	local data = sessionCache[userId]
	dirtyUsers[userId] = nil
	if not data or not dataStoreAvailable or not settingsStore then
		return
	end

	local store = settingsStore
	local ok = pcall(function()
		store:SetAsync(`player_{userId}`, {
			seatY = data.seatY,
			seatZ = data.seatZ,
		})
	end)
	if not ok then
		dataStoreAvailable = false
	end
end

local function scheduleDebouncedSave(userId: number)
	dirtyUsers[userId] = true
	local nextToken = (saveTokens[userId] or 0) + 1
	saveTokens[userId] = nextToken
	task.delay(SAVE_DEBOUNCE_SEC, function()
		if saveTokens[userId] == nextToken then
			flushPlayerSettings(userId)
		end
	end)
end

function PlayerSettingsServer.Start()
	if started then
		return
	end
	started = true

	initDataStore()

	local getSettingsFn = Remotes.GetFunction("GetPlayerSettings")
	getSettingsFn.OnServerInvoke = function(player: Player): PlayerSettingsData
		local data = loadPlayerSettings(player.UserId)
		return {
			seatY = data.seatY,
			seatZ = data.seatZ,
		}
	end

	local updateSettingsEv = Remotes.GetEvent("PlayerSettingsUpdate")
	updateSettingsEv.OnServerEvent:Connect(function(player: Player, payload: unknown)
		local clean = sanitizeSettings(payload)
		sessionCache[player.UserId] = clean
		loadedUsers[player.UserId] = true
		scheduleDebouncedSave(player.UserId)
	end)

	Players.PlayerAdded:Connect(function(player: Player)
		task.spawn(loadPlayerSettings, player.UserId)
	end)

	for _, player in ipairs(Players:GetPlayers()) do
		task.spawn(loadPlayerSettings, player.UserId)
	end

	Players.PlayerRemoving:Connect(function(player: Player)
		local userId = player.UserId
		flushPlayerSettings(userId)
		sessionCache[userId] = nil
		loadedUsers[userId] = nil
		saveTokens[userId] = nil
	end)

	game:BindToClose(function()
		for userId in pairs(dirtyUsers) do
			flushPlayerSettings(userId)
		end
	end)
end

return PlayerSettingsServer
