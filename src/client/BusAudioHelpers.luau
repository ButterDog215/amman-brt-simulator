--!strict
--[[
	BusAudioHelpers.luau
	Pure DSP/math helpers, SoundGroup/EQ setup, and 3D Sound instance lifecycle
	utilities shared by BusAudioController.
]]

local Debris = game:GetService("Debris")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BusConfig = require(Shared:WaitForChild("BusConfig"))

type AudioCueSpec = BusConfig.AudioCueSpec

local BusAudioHelpers = {}

function BusAudioHelpers.IsValidSoundId(soundId: string?): boolean
	if typeof(soundId) ~= "string" then
		return false
	end
	return soundId ~= "" and soundId ~= "rbxassetid://0"
end

function BusAudioHelpers.Lerp(a: number, b: number, t: number): number
	return a + (b - a) * math.clamp(t, 0, 1)
end

-- Asymmetric DJ-style exponential envelope: crisp attack on throttle, smooth coast-down on release
function BusAudioHelpers.SmoothEnvelope(
	current: number,
	target: number,
	attackRate: number,
	releaseRate: number,
	dt: number
): number
	local rate = if target > current then attackRate else releaseRate
	local alpha = 1 - math.exp(-math.max(rate, 0.01) * dt)
	return current + (target - current) * alpha
end

function BusAudioHelpers.EqualPowerFadeIn(t: number): number
	return math.sin(math.clamp(t, 0, 1) * (math.pi * 0.5))
end

function BusAudioHelpers.EqualPowerFadeOut(t: number): number
	return math.cos(math.clamp(t, 0, 1) * (math.pi * 0.5))
end

function BusAudioHelpers.EqualPowerBell(value: number, center: number, halfWidth: number): number
	local dist = math.clamp(math.abs(value - center) / math.max(halfWidth, 1e-3), 0, 1)
	return math.cos(dist * (math.pi * 0.5))
end

function BusAudioHelpers.ComputeEnginePitch(cue: AudioCueSpec, rpm: number, rpmNorm: number): number
	if cue.BaseRpm ~= nil and cue.BaseRpm > 0 then
		return math.clamp(rpm / cue.BaseRpm, cue.PitchMin, cue.PitchMax)
	end
	return BusAudioHelpers.Lerp(cue.PitchMin, cue.PitchMax, rpmNorm)
end

function BusAudioHelpers.IsPointInPartBounds(point: Vector3, zone: BasePart): boolean
	local localPos = zone.CFrame:PointToObjectSpace(point)
	local half = zone.Size * 0.5
	return math.abs(localPos.X) <= half.X and math.abs(localPos.Y) <= half.Y and math.abs(localPos.Z) <= half.Z
end

function BusAudioHelpers.EnsureExteriorSoundGroup(): (SoundGroup, EqualizerSoundEffect, ReverbSoundEffect)
	local groupName = BusConfig.Audio.ExteriorSoundGroupName
	local existing = SoundService:FindFirstChild(groupName)
	local group: SoundGroup
	if existing and existing:IsA("SoundGroup") then
		group = existing
	else
		group = Instance.new("SoundGroup")
		group.Name = groupName
		group.Volume = 1.0
		group.Parent = SoundService
	end

	local existingEq = group:FindFirstChild("CabinMuffleEQ")
	local eq: EqualizerSoundEffect
	if existingEq and existingEq:IsA("EqualizerSoundEffect") then
		eq = existingEq
	else
		eq = Instance.new("EqualizerSoundEffect")
		eq.Name = "CabinMuffleEQ"
		eq.Enabled = true
		eq.LowGain = 0
		eq.MidGain = 0
		eq.HighGain = 0
		eq.Parent = group
	end

	local tunnelCfg = BusConfig.Audio.Mix.Tunnel
	local existingRev = group:FindFirstChild("TunnelReverb")
	local reverb: ReverbSoundEffect
	if existingRev and existingRev:IsA("ReverbSoundEffect") then
		reverb = existingRev
	else
		reverb = Instance.new("ReverbSoundEffect")
		reverb.Name = "TunnelReverb"
		reverb.Enabled = true
		reverb.DryLevel = 0
		reverb.WetLevel = tunnelCfg.DryWetLevel
		reverb.DecayTime = tunnelCfg.DecayTime
		reverb.Density = tunnelCfg.Density
		reverb.Diffusion = tunnelCfg.Diffusion
		reverb.Parent = group
	end
	return group, eq, reverb
end

function BusAudioHelpers.CreateLoopSound(
	name: string,
	cue: AudioCueSpec,
	parent: Attachment?,
	group: SoundGroup?
): Sound?
	if not parent or not BusAudioHelpers.IsValidSoundId(cue.SoundId) then
		return nil
	end

	local existing = parent:FindFirstChild(name)
	if existing and existing:IsA("Sound") then
		existing:Destroy()
	end

	local sound = Instance.new("Sound")
	sound.Name = name
	sound.SoundId = cue.SoundId
	sound.Looped = true
	sound.Volume = 0
	sound.PlaybackSpeed = cue.PitchMin
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = cue.RollOffMinDistance
	sound.RollOffMaxDistance = cue.RollOffMaxDistance
	if cue.LoopRegionMin ~= nil and cue.LoopRegionMax ~= nil and cue.LoopRegionMax > cue.LoopRegionMin then
		sound.PlaybackRegionsEnabled = true
		sound.LoopRegion = NumberRange.new(cue.LoopRegionMin, cue.LoopRegionMax)
		sound.TimePosition = cue.LoopRegionMin
	end
	if group then
		sound.SoundGroup = group
	end
	sound.Parent = parent

	pcall(function()
		sound:Play()
	end)
	return sound
end

function BusAudioHelpers.CreatePreloadedCue(
	name: string,
	cue: AudioCueSpec,
	parent: Attachment?,
	group: SoundGroup?,
	registry: { Sound }
): Sound?
	if not parent or not BusAudioHelpers.IsValidSoundId(cue.SoundId) then
		return nil
	end

	local existing = parent:FindFirstChild(name)
	if existing and existing:IsA("Sound") then
		existing:Destroy()
	end

	local sound = Instance.new("Sound")
	sound.Name = name
	sound.SoundId = cue.SoundId
	sound.Looped = false
	sound.Volume = cue.BaseVolume
	sound.PlaybackSpeed = cue.PitchMin
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = cue.RollOffMinDistance
	sound.RollOffMaxDistance = cue.RollOffMaxDistance
	if cue.PlaybackRegionMin ~= nil and cue.PlaybackRegionMax ~= nil and cue.PlaybackRegionMax > cue.PlaybackRegionMin then
		sound.PlaybackRegionsEnabled = true
		sound.PlaybackRegion = NumberRange.new(cue.PlaybackRegionMin, cue.PlaybackRegionMax)
	end
	if group then
		sound.SoundGroup = group
	end
	sound.Parent = parent
	table.insert(registry, sound)
	return sound
end

function BusAudioHelpers.PlayOneShot(
	cue: AudioCueSpec,
	parent: Attachment?,
	volumeScale: number,
	pitchOverride: number?,
	group: SoundGroup?,
	tailFadeSec: number?
): Sound?
	if not parent or not BusAudioHelpers.IsValidSoundId(cue.SoundId) then
		return nil
	end
	local vol = cue.BaseVolume * math.clamp(volumeScale, 0, 1.5)
	if vol <= 0.002 then
		return nil
	end

	local pitch = if pitchOverride ~= nil
		then pitchOverride
		else BusAudioHelpers.Lerp(cue.PitchMin, cue.PitchMax, math.random())

	local sound = Instance.new("Sound")
	sound.Name = "BusAudioOneShot"
	sound.SoundId = cue.SoundId
	sound.Looped = false
	sound.Volume = vol
	sound.PlaybackSpeed = math.max(0.25, pitch)
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = cue.RollOffMinDistance
	sound.RollOffMaxDistance = cue.RollOffMaxDistance
	if cue.PlaybackRegionMin ~= nil and cue.PlaybackRegionMax ~= nil and cue.PlaybackRegionMax > cue.PlaybackRegionMin then
		sound.PlaybackRegionsEnabled = true
		sound.PlaybackRegion = NumberRange.new(cue.PlaybackRegionMin, cue.PlaybackRegionMax)
	end
	if group then
		sound.SoundGroup = group
	end
	sound.Parent = parent

	local ok = pcall(function()
		sound:Play()
	end)
	if not ok then
		sound:Destroy()
		return nil
	end

	if tailFadeSec ~= nil and tailFadeSec > 0 and cue.PlaybackRegionMin ~= nil and cue.PlaybackRegionMax ~= nil then
		local regionDur = (cue.PlaybackRegionMax - cue.PlaybackRegionMin) / math.max(sound.PlaybackSpeed, 0.25)
		local delaySec = math.max(0, regionDur - tailFadeSec)
		task.delay(delaySec, function()
			if sound.Parent and sound.IsPlaying then
				BusAudioHelpers.FadeOutSound(sound, tailFadeSec, false)
			end
		end)
	end

	sound.Ended:Connect(function()
		if sound.Parent then
			sound:Destroy()
		end
	end)
	Debris:AddItem(sound, 6.0)
	return sound
end

function BusAudioHelpers.FadeOutSound(sound: Sound?, durationSec: number?, keepAlive: boolean?): Tween?
	if not sound or not sound.Parent then
		return nil
	end
	local tween = TweenService:Create(
		sound,
		TweenInfo.new(durationSec or 0.15, Enum.EasingStyle.Linear),
		{ Volume = 0 }
	)
	tween.Completed:Connect(function(playbackState: Enum.PlaybackState)
		if playbackState ~= Enum.PlaybackState.Completed then
			return
		end
		if sound.Parent then
			pcall(function()
				sound:Stop()
				if not keepAlive then
					sound:Destroy()
				end
			end)
		end
	end)
	tween:Play()
	return tween
end

-- Soft attack-hold-release one-shot (used for gentle pneumatic air-brake stop vent with zero pop)
function BusAudioHelpers.PlayEnvelopeOneShot(
	cue: AudioCueSpec,
	parent: Attachment?,
	volumeScale: number,
	pitchOverride: number?,
	group: SoundGroup?,
	attackSec: number,
	holdSec: number,
	releaseSec: number
): Sound?
	if not parent or not BusAudioHelpers.IsValidSoundId(cue.SoundId) then
		return nil
	end
	local targetVol = cue.BaseVolume * math.clamp(volumeScale, 0, 1.5)
	if targetVol <= 0.002 then
		return nil
	end

	local pitch = if pitchOverride ~= nil
		then pitchOverride
		else BusAudioHelpers.Lerp(cue.PitchMin, cue.PitchMax, math.random())

	local sound = Instance.new("Sound")
	sound.Name = "BusAudioEnvelopeShot"
	sound.SoundId = cue.SoundId
	sound.Looped = false
	sound.Volume = 0
	sound.PlaybackSpeed = math.max(0.25, pitch)
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = cue.RollOffMinDistance
	sound.RollOffMaxDistance = cue.RollOffMaxDistance
	if cue.PlaybackRegionMin ~= nil and cue.PlaybackRegionMax ~= nil and cue.PlaybackRegionMax > cue.PlaybackRegionMin then
		sound.PlaybackRegionsEnabled = true
		sound.PlaybackRegion = NumberRange.new(cue.PlaybackRegionMin, cue.PlaybackRegionMax)
	end
	if group then
		sound.SoundGroup = group
	end
	sound.Parent = parent

	local ok = pcall(function()
		sound:Play()
	end)
	if not ok then
		sound:Destroy()
		return nil
	end

	TweenService:Create(sound, TweenInfo.new(attackSec, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Volume = targetVol,
	}):Play()

	task.delay(attackSec + holdSec, function()
		if sound.Parent then
			BusAudioHelpers.FadeOutSound(sound, releaseSec, false)
		end
	end)
	Debris:AddItem(sound, attackSec + holdSec + releaseSec + 0.5)
	return sound
end

return BusAudioHelpers
