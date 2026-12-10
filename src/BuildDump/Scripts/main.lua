-- BuildDump: once a real save is loaded, write the party-related save data (units, party, inventory, Visions,
-- artifacts, player counters) to a JSON file for offline build analysis. Read-only: never writes to the game.
-- Field list comes from schema.lua (generated from the game's .usmap by tools/usmap_schema.py).
local OUT = os.getenv("USERPROFILE") .. [[\Documents\FF Resonance Retranslation\work\ffrs\build_dump.json]]
local TICK_MS = 2000
local schema = require("schema")
local done = false

local function log(fmt, ...)
    print(string.format("[BuildDump] " .. fmt .. "\n", ...))
end

local function valid(o)
    if o == nil then return false end
    local ok, v = pcall(function() return o:IsValid() end)
    return ok and v == true
end

-- a value UE4SS hands back, unwrapped (same approach as MogHub's kit.ue.plain)
local function plain(v)
    if type(v) ~= "userdata" then return v end
    local ok, x = pcall(function() return v:get() end)
    if ok and x ~= nil then v = x end
    if type(v) == "userdata" then
        local okS, s = pcall(function() return v:ToString() end)
        if okS and s ~= nil then return s end
    end
    return v
end

local read
local function readStruct(s, name)
    local out = {}
    for _, f in ipairs(schema.structs[name] or {}) do
        local fname, ftype = f[1], f[2]
        local ok, val = pcall(function() return read(s[fname], ftype) end)
        out[fname] = ok and val or ("<error: " .. tostring(val) .. ">")
    end
    return out
end

read = function(v, t)
    if type(t) == "string" then return plain(v) end
    local kind = t[1]
    if kind == "struct" then return readStruct(v, t[2]) end
    if kind == "array" or kind == "set" then
        local out, inner = {}, t[2]
        if type(inner) == "table" and inner[1] == "struct" then
            for i = 1, #v do out[#out + 1] = readStruct(v[i], inner[2]) end   -- structs in place
        else
            v:ForEach(function(_, e) out[#out + 1] = read(e:get(), inner) end)
        end
        return out
    end
    if kind == "map" then
        local out = {}
        v:ForEach(function(k, e) out[#out + 1] = { key = read(k:get(), t[2]), value = read(e:get(), t[3]) } end)
        return out
    end
    return plain(v)
end

-- minimal JSON writer
local function esc(s)
    return (s:gsub('[%c"\\]', function(c)
        local m = { ['"'] = '\\"', ['\\'] = '\\\\', ['\n'] = '\\n', ['\r'] = '\\r', ['\t'] = '\\t' }
        return m[c] or string.format("\\u%04x", c:byte())
    end))
end
local function isList(t)
    if next(t) == nil then return true end
    local n = 0
    for k in pairs(t) do
        if type(k) ~= "number" then return false end
        n = n + 1
    end
    return n == #t
end
local function json(v)
    local tv = type(v)
    if tv == "nil" then return "null" end
    if tv == "boolean" then return tostring(v) end
    if tv == "number" then
        if v ~= v or v == math.huge or v == -math.huge then return "null" end
        return (math.type and math.type(v) == "integer") and string.format("%d", v) or string.format("%.17g", v)
    end
    if tv == "string" then return '"' .. esc(v) .. '"' end
    if tv == "table" then
        local parts = {}
        if isList(v) then
            for _, e in ipairs(v) do parts[#parts + 1] = json(e) end
            return "[" .. table.concat(parts, ",") .. "]"
        end
        local keys = {}
        for k in pairs(v) do keys[#keys + 1] = tostring(k) end
        table.sort(keys)
        for _, k in ipairs(keys) do parts[#parts + 1] = '"' .. esc(k) .. '":' .. json(v[k]) end
        return "{" .. table.concat(parts, ",") .. "}"
    end
    return '"' .. esc(tostring(v)) .. '"'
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
    if sd.Player.WinNum <= 0 then return end   -- title-screen placeholder save; wait for a real load
    done = true
    local out = {}
    for _, f in ipairs(schema.root) do
        local ok, val = pcall(function() return read(sd[f[1]], f[2]) end)
        out[f[1]] = ok and val or ("<error: " .. tostring(val) .. ">")
    end
    local fh, err = io.open(OUT, "w")
    if not fh then
        log("could not write %s: %s", OUT, tostring(err))
        return
    end
    fh:write(json(out))
    fh:close()
    log("wrote %s (%d units, %d inventory entries)", OUT, #(out.unitParameterList or {}), #(out.inventory or {}))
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
