-- SetResonances: once a save is loaded, raise the Resonance (finish blow) counter to 399 so the next
-- Resonance reaches the 400 trophy target. Never lowers it. Does nothing more after the first loaded save.
-- The counter is SaveData.Player.finishblowCount (the field MogHub Logbook reads); save in game afterwards.
local TARGET = 399
local TICK_MS = 2000
local done = false

local function log(fmt, ...)
    print(string.format("[SetResonances] " .. fmt .. "\n", ...))
end

local function valid(o)
    if o == nil then return false end
    local ok, v = pcall(function() return o:IsValid() end)
    return ok and v == true
end

local function saveData()
    local mgr = FindFirstOf("CPP_MuchaSaveDataManager")
    if not valid(mgr) then return nil end
    local sd = mgr.m_pGameSaveData
    if valid(sd) and #sd.unitList > 0 then return sd end
end

local function tick()
    if done then return end
    local sd = saveData()
    if not sd then return end
    local player = sd.Player
    -- The title screen holds a placeholder save (all counters 0) before a slot is loaded; only act on a
    -- real save, i.e. one with battles won. (v1 acted on the placeholder and the real load replaced it.)
    if player.WinNum <= 0 then return end
    local before = player.finishblowCount
    done = true
    log("save loaded: battles won %d, Resonances %d", player.WinNum, before)
    if before >= TARGET then
        log("Resonances already %d (>= %d); nothing changed", before, TARGET)
        return
    end
    player.finishblowCount = TARGET
    local after = sd.Player.finishblowCount
    if after == TARGET then
        log("Resonances %d -> %d. Save the game to keep it.", before, after)
    else
        log("tried to set Resonances %d -> %d but it reads %s; nothing else changed", before, TARGET, tostring(after))
    end
end

if not LoopInGameThreadWithDelay then
    log("LoopInGameThreadWithDelay not available in this UE4SS; not running")
    return
end
LoopInGameThreadWithDelay(TICK_MS, function()
    local ok, err = pcall(tick)
    if not ok then
        done = true
        log("error, stopped: %s", tostring(err))
    end
end)
log("waiting for a loaded save")
