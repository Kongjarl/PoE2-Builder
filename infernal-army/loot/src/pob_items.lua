local path = arg[1]
dofile("HeadlessWrapper.lua")
local f = assert(io.open(path, "r")); local xml = f:read("*a"); f:close()
loadBuildFromXML(xml)
local function q(s) return '"'..tostring(s):gsub('\\','\\\\'):gsub('"','\\"')..'"' end
local out={}
for name,slot in pairs(build.itemsTab.slots) do
  local id = slot.selItemId
  local it = id and id>0 and build.itemsTab.items[id]
  if it and not slot.inactive then
    local mods={}
    for _,grp in ipairs({it.implicitModLines,it.runeModLines,it.enchantModLines,it.explicitModLines}) do
      for _,ml in ipairs(grp) do mods[#mods+1]=q(ml.line) end end
    local ad=it.armourData or {}
    out[#out+1]=string.format('{"slot":%s,"rar":%s,"name":%s,"base":%s,"type":%s,"es":%d,"ar":%d,"ev":%d,"spirit":%d,"mods":[%s]}',
      q(name),q(it.rarity),q(it.title or it.name),q(it.baseName or ""),q(it.type or ""),ad.EnergyShield or 0,ad.Armour or 0,ad.Evasion or 0,it.spiritValue or 0,table.concat(mods,","))
  end
end
io.write("@@JSON@@["..table.concat(out,",").."]\n")
