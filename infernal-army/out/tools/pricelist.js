/* Full tab price list: split a paste of many items and look each one up in the saved poe.ninja prices (prices.js).
   Works on the text only, no page elements, so node can test it (src/test_pricelist.js). */
(function (root) {
  "use strict";
  // One text with many copied items -> one text per item. Every copied item starts with "Item Class:".
  function split(text) {
    return String(text || "").replace(/\r/g, "").split(/^(?=Item Class:)/m).map((t) => t.trim())
      .filter((t) => /^Item Class:\s*\S/.test(t) && /^Rarity:\s*\S/m.test(t));
  }
  // "Stack Size: 1,234/5000" (some languages use . or a space between thousands)
  function stack(text) {
    const m = /^Stack Size:\s*([\d.,\s\u00a0\u202f]+)\//m.exec(text || "");
    return m ? Math.max(1, +m[1].replace(/\D/g, "") || 1) : 1;
  }
  // it: the checker's parsed item, text: what was copied, P: PRICES.
  // -> {kind: "price", each, qty, note} | {kind: "range", lo, hi, note} | {kind: "search", note}; divines
  function look(it, text, P) {
    const qty = stack(text);
    if (!P) return { kind: "search", qty, note: "" };
    if (/UNIQUE/i.test(it.rarity)) {
      const base = it.base.replace(/^Superior /, "");
      if (it.unidentified) {
        // only the base is known: every unique on that base is possible
        const c = [];
        for (const n in P.uniques) for (const r of P.uniques[n]) if (r[0] === base) c.push([r[1], n]);
        if (!c.length) return { kind: "search", qty, note: "Unidentified" };
        c.sort((a, b) => a[0] - b[0]);
        if (c.length === 1) return { kind: "price", each: c[0][0], qty, note: `Unidentified, should be ${c[0][1]}` };
        return { kind: "range", lo: c[0][0], hi: c[c.length - 1][0], qty, note: `Unidentified, one of ${new Set(c.map((x) => x[1])).size} uniques` };
      }
      const rows = (P.uniques[it.name] || []).filter((r) => r[0] === base);
      if (!rows.length) return { kind: "search", qty, note: "No price for this unique" };
      const same = rows.find((r) => !!r[3] === !!it.corrupted), r = same || rows[0];
      const note = [r[2] < 5 ? `only ${r[2]} listed` : "", same ? "" : it.corrupted ? "price of an uncorrupted one" : "price of a corrupted one"].filter(Boolean).join(", ");
      return { kind: "price", each: r[1], qty, note, rolls: true };
    }
    if (/MAGIC|RARE/i.test(it.rarity)) return { kind: "search", qty, note: "" };
    // currency, gems, runes, fragments and plain tablets go by name; uncut gems and flux by name + level
    const name = it.name.replace(/^Superior /, "");
    const lvl = (/^Level:\s*(\d+)/m.exec(text) || [])[1];
    const v = P.items[name] !== undefined ? P.items[name] : lvl ? P.items[`${name} (Level ${lvl})`] : undefined;
    return v === undefined ? { kind: "search", qty, note: "" } : { kind: "price", each: v, qty, note: "" };
  }
  const num = (x) => x >= 100 ? Math.round(x).toLocaleString("en") : x >= 10 ? x.toFixed(0) : x >= 1 ? x.toFixed(1).replace(/\.0$/, "") : x >= 0.1 ? x.toFixed(1).replace(/\.0$/, "") : "under 0.1";
  // divines from 1 up, exalted below
  function money(div, P) { return div >= 1 ? num(div) + " div" : num(div * P.div.ex) + " ex"; }
  const api = { split, stack, look, money };
  if (typeof module !== "undefined") module.exports = api; else root.PriceList = api;
})(this);
