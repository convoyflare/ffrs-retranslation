-- F8 switches FFRS between its original render settings and the sharper ones from Engine.ini, live.
--
-- Sprite sharpness in FFRS doesn't depend on texture filtering: M_Ss_Component_PBR samples the sprite sheets with
-- point filtering regardless of the texture's Filter (tested by swapping in bilinear twins). The blur comes from
-- rendering below native resolution (sg.ResolutionQuality=0 is automatic) plus temporal upscaling and post effects.
local Fixed = {
    "sg.ResolutionQuality 100",
    "r.ScreenPercentage 100",
    "r.VolumetricFog 0",
    "r.MotionBlurQuality 0",
    "r.SceneColorFringeQuality 0",
    "r.DepthOfFieldQuality 0",
}
-- The game's own values: automatic resolution and the Epic post-process defaults
local Original = {
    "sg.ResolutionQuality 0",
    "r.ScreenPercentage 0",
    "r.VolumetricFog 1",
    "r.MotionBlurQuality 4",
    "r.SceneColorFringeQuality 1",
    "r.DepthOfFieldQuality 2",
}

local Ksl = nil

local function log(fmt, ...)
    print(string.format("[FFRSSpriteToggle] " .. fmt .. "\n", ...))
end

local function run(cmds)
    local pc = FindFirstOf("PlayerController")
    if not pc or not pc:IsValid() then return false end
    if not Ksl or not Ksl:IsValid() then
        Ksl = StaticFindObject("/Script/Engine.Default__KismetSystemLibrary")
    end
    for _, cmd in ipairs(cmds) do
        Ksl:ExecuteConsoleCommand(pc, cmd, nil)
    end
    return true
end

local function report()
    local function v(name) return Ksl:GetConsoleVariableFloatValue(name) end
    log("now: ScreenPercentage=%s VolumetricFog=%s MotionBlur=%s Fringe=%s DOF=%s",
        v("r.ScreenPercentage"), v("r.VolumetricFog"), v("r.MotionBlurQuality"),
        v("r.SceneColorFringeQuality"), v("r.DepthOfFieldQuality"))
end

-- Read the live state each time, so a hot reload can't get the toggle out of step with the game
local function isFixed()
    return Ksl:GetConsoleVariableIntValue("r.VolumetricFog") == 0
end

local function toggle()
    if not Ksl or not Ksl:IsValid() then
        Ksl = StaticFindObject("/Script/Engine.Default__KismetSystemLibrary")
    end
    local toFixed = not isFixed()
    if run(toFixed and Fixed or Original) then
        log("%s settings", toFixed and "FIXED (sharp)" or "ORIGINAL")
        report()
    end
end

RegisterKeyBind(Key.F8, function() ExecuteInGameThread(toggle) end)

log("loaded. F8 toggles original/fixed render settings.")
