-- usage: luajit pob_driver.lua <xml path>   (run from ~/pob2/src)
local path = arg[1]
dofile("HeadlessWrapper.lua")
local f = assert(io.open(path, "r")); local xml = f:read("*a"); f:close()
loadBuildFromXML(xml)
local o = build.calcsTab.mainOutput
local keys = {"FullDPS","SkillDPS","TotalDPS","Life","EnergyShield","Mana","Spirit","SpiritUnreserved",
  "FireResist","ColdResist","LightningResist","ChaosResist","Armour","Evasion","TotalEHP"}
local parts = {}
for _,k in ipairs(keys) do
  local v = o[k]; if type(v) == "number" and v == v and v ~= math.huge then parts[#parts+1] = string.format('"%s":%.4f', k, v) end
end
io.write("@@JSON@@{" .. table.concat(parts, ",") .. "}\n")
