-- Dump trade stat ids (explicit/implicit/rune/desecrated) and the mod line templates PoB knows, as JSON.
dofile("HeadlessWrapper.lua")
local function q(s) return '"' .. tostring(s):gsub('\\', '\\\\'):gsub('"', '\\"'):gsub("\n", "\\n") .. '"' end
local stats = LoadModule("Data/TradeSiteStats")
local out = {}
for _, grp in ipairs(stats) do
  for _, e in ipairs(grp.entries or {}) do
    if e.type == "explicit" or e.type == "implicit" or e.type == "rune" or e.type == "desecrated" or e.type == "pseudo" then
      out[#out + 1] = "[" .. q(e.id) .. "," .. q(e.text) .. "]"
    end
  end
end
local lines = {}
for _, src in ipairs({ "Item", "Jewel", "Corruption", "Runes", "Desecrated" }) do
  for _, mod in pairs(data.itemMods[src]) do
    for _, l in ipairs(mod) do lines[#lines + 1] = q(l) end
  end
end
io.write("@@JSON@@{\"stats\":[" .. table.concat(out, ",") .. "],\"lines\":[" .. table.concat(lines, ",") .. "]}\n")
