// Run after validate_pob.py: compares checker estimates with the PoB swap results in /tmp/val.json
const fs=require("fs");const C=require(__dirname+"/../checker.js");
eval(fs.readFileSync(__dirname+"/../data.js","utf8").replace("const STAGES","global.STAGES"));
for(const v of JSON.parse(fs.readFileSync("/tmp/val.json"))){
  const st=STAGES[v.stage-1];const it=C.parseItem(v.clip);const ns=C.statsOfParsed(it);
  const g=st.items.find(x=>x.slot===v.slot);const r=C.compare(ns,C.statsOfGuide(g),st);
  const A=v.actual;
  const pct=(A.FullDPS/st.dps-1)*100;
  console.log(`st${v.stage} ${v.slot.padEnd(11)} DPS est ${r.dpsPct.toFixed(1).padStart(6)}% PoB ${pct.toFixed(1).padStart(6)}% | life est ${r.life.toFixed(0).padStart(4)} PoB ${(A.Life-st.life).toFixed(0).padStart(4)} | ES est ${r.es.toFixed(0).padStart(5)} PoB ${(A.EnergyShield-st.es).toFixed(0).padStart(5)} | spirit est ${(st.spiritLeft+r.spiritDelta).toFixed(0)} PoB ${A.SpiritUnreserved.toFixed(0)} ars ${r.ars} | ${r.verdict}`);
  if(r.warn.length) console.log("    ",r.warn.join(" / "));
}
