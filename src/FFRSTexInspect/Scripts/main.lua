-- Prints sampling-related properties of FFRS sprite textures to UE4SS.log.
local Paths = {
    "/Game/Chara/Field_Unit/pc0010/pc0010_tex.pc0010_tex",
    "/Game/Chara/Field_Unit/pc0010/pc0010_normal.pc0010_normal",
    "/Game/Chara/Field_Unit/pc0010/pc0010_mreo.pc0010_mreo",
    "/Game/Chara/Field_Unit/pc0010/pc0010_00/pc0010_00_tex.pc0010_00_tex",
    "/Game/Chara/Field_Unit/pc0010/pc0010.pc0010",
}

local function try(f)
    local ok, v = pcall(f)
    if ok then return tostring(v) end
    return "?"
end

local function describe(obj)
    if not obj or not obj:IsValid() then return "not loaded" end
    local cls = try(function() return obj:GetClass():GetFName():ToString() end)
    if cls ~= "Texture2D" then
        return "class=" .. cls
    end
    return string.format(
        "class=%s Filter=%s LODGroup=%s Compression=%s SRGB=%s LODBias=%s NeverStream=%s Size=%sx%s",
        cls,
        try(function() return obj.Filter end),
        try(function() return obj.LODGroup end),
        try(function() return obj.CompressionSettings end),
        try(function() return obj.SRGB end),
        try(function() return obj.LODBias end),
        try(function() return obj.NeverStream end),
        try(function() return obj:Blueprint_GetSizeX() end),
        try(function() return obj:Blueprint_GetSizeY() end))
end

local function dump()
    print("[FFRSTexInspect] ---- dump ----\n")
    for _, p in ipairs(Paths) do
        local obj = StaticFindObject(p)
        if not obj or not obj:IsValid() then
            obj = LoadAsset(p)
        end
        print(string.format("[FFRSTexInspect] %s : %s\n", p, describe(obj)))
    end
    -- Every loaded character texture, to see whether settings vary
    local seen = 0
    for _, t in ipairs(FindAllOf("Texture2D") or {}) do
        local name = t:GetFullName()
        if name:find("/Chara/") or name:find("SpriteStudio") then
            seen = seen + 1
            if seen <= 60 then
                print(string.format("[FFRSTexInspect] loaded %s : %s\n", name, describe(t)))
            end
        end
    end
    print(string.format("[FFRSTexInspect] chara textures loaded: %d\n", seen))
end

RegisterKeyBind(Key.F7, function() ExecuteInGameThread(dump) end)

-- Also dump once automatically after startup
ExecuteWithDelay(25000, function() ExecuteInGameThread(dump) end)
