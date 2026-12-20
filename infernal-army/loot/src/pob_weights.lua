-- Generic item values for any build: loads one PoB build, then for every gear slot measures what
-- each possible item mod line (top tier, from PoB's ModItem data) and each other base of the same
-- item type is worth, by putting it on the equipped item and recalculating.
-- Usage (from PoB's src dir): luajit pob_weights.lua build.xml out.json
local path, outPath = arg[1], arg[2]
dofile("HeadlessWrapper.lua")
local f = assert(io.open(path, "r")); local xml = f:read("*a"); f:close()
loadBuildFromXML(xml)

local function q(s) return '"' .. tostring(s):gsub('\\', '\\\\'):gsub('"', '\\"') .. '"' end
local function num(v) if v ~= v or v == math.huge or v == -math.huge then return "0" end return string.format("%.6g", v) end

local function snap()
  local o = build.calcsTab.mainOutput
  return { dps = o.FullDPS or 0, life = o.Life or 0, es = o.EnergyShield or 0, ehp = o.TotalEHP or 0,
    spirit = o.SpiritUnreserved or 0, mana = o.Mana or 0, ms = o.EffectiveMovementSpeedMod or 0 }
end
local function recalc() build.buildFlag = true; build.calcsTab:BuildOutput() end
recalc()
local B = snap()

-- delta vector, per unit when u is given: [dps fraction, life, es, ehp fraction, spirit, mana]
local function delta(s, u)
  u = u or 1
  local d = { (s.dps - B.dps) / math.max(B.dps, 1) / u, (s.life - B.life) / u, (s.es - B.es) / u,
    (s.ehp - B.ehp) / math.max(B.ehp, 1) / u, (s.spirit - B.spirit) / u, (s.mana - B.mana) / u }
  local nz = false
  for i, v in ipairs(d) do if (i == 1 or i == 4) and math.abs(v) > 1e-6 then nz = true elseif math.abs(v) > 1e-4 then nz = true end end
  return d, nz
end
local function vec(d) local t = {} for i, v in ipairs(d) do t[i] = num(v) end return "[" .. table.concat(t, ",") .. "]" end

local function template(line)
  return (line:gsub("%(%-?[%d%.]+%-%-?[%d%.]+%)", "#"):gsub("%-?%d+%.?%d*", "#"))
end
local function midLine(line)
  return (line:gsub("%((%-?[%d%.]+)%-(%-?[%d%.]+)%)", function(a, b)
    a, b = tonumber(a), tonumber(b); local m = (a + b) / 2
    if math.floor(a) == a and math.floor(b) == b then return tostring(math.floor(m + 0.5)) end
    return string.format("%.1f", m)
  end))
end
local function unitOf(line) -- average of the numbers in a filled-in line
  local s, n = 0, 0
  for x in line:gmatch("%d+%.?%d*") do s = s + tonumber(x); n = n + 1 end
  return n > 0 and s / n or 1
end

-- first matching weightKey decides, like the game
local function eligible(mod, tags)
  if not mod.weightKey then return false end
  for i, k in ipairs(mod.weightKey) do
    if tags[k] then return (mod.weightVal[i] or 0) > 0 end
  end
  return false
end

local SLOTS = { "Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2", "Belt" }
local out = {}
for _, slotName in ipairs(SLOTS) do
  local slot = build.itemsTab.slots[slotName]
  local id = slot and slot.selItemId
  local it = id and id > 0 and build.itemsTab.items[id]
  if it and not slot.inactive and it.base then
    local tags = it.base.tags or {}
    local function bareOf(baseName, base)
      local r = { "Rarity: NORMAL", baseName }
      local imp = {}
      if base.implicit then for il in (base.implicit .. "\n"):gmatch("([^\n]*)\n") do if il ~= "" then imp[#imp + 1] = midLine(il) end end end
      r[#r + 1] = "Implicits: " .. #imp
      for _, il in ipairs(imp) do r[#r + 1] = il end
      return table.concat(r, "\n")
    end
    local raw = bareOf(it.baseName, it.base)
    local function try(r)
      local ok, s = pcall(function()
        local n = new("Item"):Item(r); n.id = it.id; n:BuildModList()
        build.itemsTab.items[it.id] = n; recalc()
        return snap()
      end)
      build.itemsTab.items[it.id] = it
      if not ok then if not ERR then ERR = 1; io.stderr:write("ERR " .. tostring(s) .. "\n") end recalc(); return nil end
      return s
    end
    -- mod templates: keep the highest tier's mid value per line template
    local best = {}
    for _, src in ipairs({ "Item", "Corruption" }) do
      for _, mod in pairs(data.itemMods[src]) do
        if (mod.type == "Prefix" or mod.type == "Suffix" or src == "Corruption") and eligible(mod, tags) then
          for _, line in ipairs(mod) do
            local t = template(line)
            local filled = midLine(line)
            local u = unitOf(filled)
            if not best[t] or u > best[t].u then best[t] = { line = filled, u = u } end
          end
        end
      end
    end
    local bareS = try(raw)
    if not bareS then io.stderr:write("ERR bare " .. slotName .. "\n") end
    local dBare = delta(bareS)
    local function rel(s, u) -- change from the bare item, as a share of the build's numbers, per unit
      u = u or 1
      local d = { (s.dps - bareS.dps) / math.max(B.dps, 1) / u, (s.life - bareS.life) / u, (s.es - bareS.es) / u,
        (s.ehp - bareS.ehp) / math.max(B.ehp, 1) / u, (s.spirit - bareS.spirit) / u, (s.mana - bareS.mana) / u }
      local nz = false
      for i, v in ipairs(d) do if (i == 1 or i == 4) and math.abs(v) > 1e-6 then nz = true elseif math.abs(v) > 1e-4 then nz = true end end
      return d, nz
    end
    local tpl = {}
    local count = 0
    for t, b in pairs(best) do
      local s = try(raw .. "\n" .. b.line)
      local d, nz
      if s then d, nz = rel(s, b.u) end
      if nz then d[7] = b.u; tpl[#tpl + 1] = q(t) .. ":" .. vec(d) end
      count = count + 1
    end
    -- other bases of the same item type
    local bases = {}
    local seen = {}
    for _, base in pairs(data.itemBases) do
      local name = base.name
      if name and not seen[name] and base.type == it.base.type and name ~= it.baseName and not base.hidden then
        seen[name] = true
        local s = try(bareOf(name, base))
        if s then bases[#bases + 1] = q(name) .. ":" .. vec((rel(s))) end
      end
    end
    -- empty slot
    build.itemsTab.items[it.id] = nil; slot.selItemId = 0; recalc()
    local de = delta(snap())
    build.itemsTab.items[it.id] = it; slot.selItemId = it.id; recalc()
    local mods = {}
    for _, grp in ipairs({ it.implicitModLines, it.runeModLines, it.enchantModLines, it.explicitModLines }) do
      for _, ml in ipairs(grp or {}) do mods[#mods + 1] = q(ml.line) end
    end
    out[#out + 1] = string.format('%s:{"name":%s,"base":%s,"type":%s,"rar":%s,"mods":[%s],"empty":%s,"bare":%s,"tpl":{%s},"bases":{%s}}',
      q(slotName), q(it.title or it.name), q(it.baseName or ""), q(it.base.type or ""), q(it.rarity), table.concat(mods, ","),
      vec(de), vec(dBare), table.concat(tpl, ","), table.concat(bases, ","))
    io.stderr:write("DBG " .. tostring(it.base.type) .. "/" .. tostring(it.base.subType) .. " " .. slotName .. ": " .. count .. " templates, " .. #tpl .. " count, " .. #bases .. " bases\n")
  end
end
local o = build.calcsTab.mainOutput
local res = {}
for _, e in ipairs({ "Fire", "Cold", "Lightning", "Chaos" }) do res[#res + 1] = q(e) .. ":" .. num(o[e .. "ResistTotal"] or 0) end
local attr = {}
for _, a in ipairs({ "Str", "Dex", "Int", "ReqStr", "ReqDex", "ReqInt" }) do attr[#attr + 1] = q(a) .. ":" .. num(o[a] or 0) end
local fo = assert(io.open(outPath, "w"))
fo:write(string.format('{"dps":%s,"life":%s,"es":%s,"ehp":%s,"spiritLeft":%s,"res":{%s},"attr":{%s},"slots":{%s}}',
  num(B.dps), num(B.life), num(B.es), num(B.ehp), num(B.spirit), table.concat(res, ","), table.concat(attr, ","), table.concat(out, ",")))
fo:close()
