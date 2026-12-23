# Checks the item checker against full PoB item swaps: python3 -I validate_pob.py && node validate_pob.js
import json,re,subprocess,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from make_data import SPIRIT_FIX, run
PD=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","pob")
CLS={"Amulet":"Amulets","Helmet":"Helmets","Weapon 1":"Sceptres","Boots":"Boots","Ring 1":"Rings","Body Armour":"Body Armours","Gloves":"Gloves","Belt":"Belts","Jewel":"Jewels","Weapon 2":"Crest Shields"}
CASES=[
 (6,"Amulet","Bloodstone Amulet",["+35 to maximum Life"],["+3 to Level of all Minion Skills","+30 to Spirit","+80 to maximum Life","+30% to Fire Resistance"]),
 (6,"Helmet","Saintly Crown",[],["90% increased Armour and Energy Shield","+1 to Level of all Minion Skills","+90 to maximum Life","+40% to Cold Resistance","+30% to Lightning Resistance","+20 to Intelligence"]),
 (6,"Weapon 1","Rattling Sceptre",["Grants Skill: Level 20 Skeletal Warrior Minion"],["65% increased Spirit","+4 to Level of all Minion Skills","Allies in your Presence deal 100% increased Damage","Allies in your Presence deal 25 to 40 added Attack Fire Damage","Allies in your Presence have 16% increased Attack Speed"]),
 (6,"Boots","Sandsworn Sandals",[],["30% increased Movement Speed","+80 to maximum Life","60% increased Energy Shield","+40% to Fire Resistance","+30% to Cold Resistance"]),
 (6,"Ring 1","Ruby Ring",["+25% to Fire Resistance"],["+70 to maximum Life","+40% to Cold Resistance","+30 to Strength","+25 to Intelligence","+30% to Lightning Resistance"]),
 (6,"Body Armour","Enlightened Robe",[],["+55 to Spirit","110% increased Energy Shield","+70 to maximum Energy Shield","+90 to maximum Life","+30% to Fire Resistance","+25% to Cold Resistance","+25% to Lightning Resistance"]),
 (7,"Amulet","Bloodstone Amulet",["+35 to maximum Life"],["+2 to Level of all Minion Skills","+40 to Spirit","+60 to maximum Life","+25 to Intelligence","+25% to Lightning Resistance","+45 to maximum Energy Shield","12% increased maximum Energy Shield"]),
 (3,"Amulet","Lapis Amulet",["+12 to Intelligence"],["+1 to Level of all Minion Skills","+31 to Spirit","+40 to maximum Life","+20% to Fire Resistance"]),
 (3,"Weapon 1","Rattling Sceptre",["Grants Skill: Level 10 Skeletal Warrior Minion"],["30% increased Spirit","+2 to Level of all Minion Skills","Allies in your Presence deal 40% increased Damage","Allies in your Presence deal 9 to 15 added Attack Fire Damage"]),
 (5,"Gloves","Ancient Cuffs",[],["90% increased Armour and Energy Shield","+80 to maximum Life","+40% to Chaos Resistance","+40% to Cold Resistance","+30 to Strength"]),
]
def slot_item(xml,slot):
    m=re.search(r'<Slot name="%s" itemId="(\d+)"'%re.escape(slot),xml); return m.group(1)
res=[]
for st,slot,base,imp,mods in CASES:
    xml=SPIRIT_FIX.sub("",open(f"{PD}/stage{st:02d}.xml").read())
    iid=slot_item(xml,slot)
    raw="\nRarity: RARE\nTest Item\n%s\nQuality: 20\nImplicits: %d\n%s\n"%(base,len(imp),"\n".join(imp+mods))
    new=re.sub(r'(<Item id="%s"[^>]*>).*?(</Item>)'%iid,lambda m:m.group(1)+raw+m.group(2),xml,count=1,flags=re.S)
    a=run(new); its=run(new,"pob_items.lua")
    it=[x for x in its if x["slot"]==slot][0]
    props=""
    if it["es"]: props+="Energy Shield: %d\n"%it["es"]
    if it["spirit"]: props+="Spirit: %d\n"%it["spirit"]
    clip="Item Class: %s\nRarity: Rare\nTest Item\n%s\n--------\n%s--------\nItem Level: 82\n--------\n%s\n--------\n%s\n"%(CLS[slot],base,props,"\n".join(x+" (implicit)" for x in imp),"\n".join(mods))
    res.append({"stage":st,"slot":slot,"actual":a,"clip":clip})
json.dump(res,open("/tmp/val.json","w"))
