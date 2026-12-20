local path = arg[1]
dofile("HeadlessWrapper.lua")
local f = assert(io.open(path, "r")); local xml = f:read("*a"); f:close()
loadBuildFromXML(xml)
local o = build.calcsTab.mainOutput
local keys={"FullDPS","Life","EnergyShield","Mana","Spirit","SpiritUnreserved","FireResistTotal","ColdResistTotal","LightningResistTotal","ChaosResistTotal","Str","Int","Dex","ReqStr","ReqInt","ReqDex","TotalEHP"}
local p={} for _,k in ipairs(keys) do local v=o[k] if type(v)=="number" and v==v then p[#p+1]=string.format('"%s":%.4f',k,v) end end
io.write("@@JSON@@{"..table.concat(p,",").."}\n")
