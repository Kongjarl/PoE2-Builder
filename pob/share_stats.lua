-- usage: luajit share_stats.lua <xml path>   (run from PoB's src folder, see tools/setup_pob.sh)
-- Prints the <Build ...> element Path of Building itself saves: real character level + calculated PlayerStat lines.
local path = arg[1]
dofile("HeadlessWrapper.lua")
local f = assert(io.open(path, "r")); local xml = f:read("*a"); f:close()
-- The codes are saved at level 90/96. PoB corrects the level from the passive points only after its first
-- calculation, so save and load again until the numbers belong to the corrected level.
local last
for _ = 1, 5 do
  loadBuildFromXML(xml)
  runCallback("OnFrame")
  xml = build:SaveDB("code")
  local now = xml:match("<Build .-</Build>")
  if now == last then break end
  last = now
end
io.write("@@BUILD@@" .. last .. "@@END@@\n")
