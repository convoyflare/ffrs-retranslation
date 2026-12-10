-- Logs anti-aliasing cvars whenever they change (to map menu choices to engine values).
local Watched = { "r.AntiAliasingMethod", "sg.AntiAliasingQuality", "r.ScreenPercentage" }
local Last = {}
local Ksl = nil

local function log(fmt, ...)
    print(string.format("[FFRSCvarWatch] " .. fmt .. "\n", ...))
end

LoopAsync(1000, function()
    ExecuteInGameThread(function()
        if not Ksl or not Ksl:IsValid() then
            Ksl = StaticFindObject("/Script/Engine.Default__KismetSystemLibrary")
            if not Ksl or not Ksl:IsValid() then return end
        end
        for _, name in ipairs(Watched) do
            local v = Ksl:GetConsoleVariableFloatValue(name)
            if Last[name] ~= v then
                log("%s = %s", name, tostring(v))
                Last[name] = v
            end
        end
    end)
    return false
end)

log("loaded")
