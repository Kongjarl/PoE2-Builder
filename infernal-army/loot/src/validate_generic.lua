-- Real PoB swaps for validate_generic.py: arg[1] build xml, arg[2] jobs file (slot \t raw with \n escaped per line)
local path, jobsPath = arg[1], arg[2]
dofile("HeadlessWrapper.lua")
local f = assert(io.open(path, "r")); local xml = f:read("*a"); f:close()
loadBuildFromXML(xml)
local function recalc() build.buildFlag = true; build.calcsTab:BuildOutput() end
recalc()
local o = build.calcsTab.mainOutput
local B = { dps = o.FullDPS, ehp = o.TotalEHP }
for line in io.lines(jobsPath) do
  local slotName, raw = line:match("^([^\t]+)\t(.*)$")
  raw = raw:gsub("\\n", "\n")
  local slot = build.itemsTab.slots[slotName]
  local it = build.itemsTab.items[slot.selItemId]
  local n = new("Item"):Item(raw); n.id = it.id; n:BuildModList()
  build.itemsTab.items[it.id] = n; recalc()
  local s = build.calcsTab.mainOutput
  io.write(string.format("@@R@@%s\t%.4f\t%.4f\n", slotName, (s.FullDPS / B.dps - 1) * 100, (s.TotalEHP / B.ehp - 1) * 100))
  build.itemsTab.items[it.id] = it; recalc()
end
