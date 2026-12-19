"""One-off: turn the saved Infernal Army page into the generic guide template.
Run: python3 -I make_guide_template.py <old index.html> <template out>"""
import sys, re
src, out = sys.argv[1], sys.argv[2]
h = open(src, encoding="utf-8").read()

def rep(old, new, count=1):
    global h
    n = h.count(old)
    assert n == count, (n, old[:80])
    h = h.replace(old, new)

def rep_re(pat, new):
    global h
    h2, n = re.subn(pat, lambda m: new, h, count=1, flags=re.S)
    assert n == 1, pat[:80]
    h = h2

# ---- static placeholders filled by assemble.py
rep_re(r"<title>.*?</title>", "<title>{{TITLE}}</title>")
rep_re(r'<meta name="claude:search" content="[^"]*">', '<meta name="claude:search" content="{{SEARCH}}">')
rep('<span>Infernal Army</span></div>', '<span>{{NAME}}</span></div>')

# ---- hero
rep_re(r'<div class="tags">.*?</div>\n<h1>Infernal Army</h1>\n<p class="lede">.*?</p>',
       '<div class="tags" id="htags"></div>\n<h1>{{NAME}}</h1>\n<p class="lede" id="hlede"></p>')

# ---- playstyle
rep_re(r'<div class="sh"><h2>Playstyle</h2><span class="mute">.*?</span></div>\n<div class="grid3">.*?</section>',
       '<div class="sh"><h2>Playstyle</h2><span class="mute" id="playsub"></span></div>\n'
       '<div class="grid3" id="keys"></div>\n<div class="grid3" style="margin-top:14px" id="loops"></div>\n</section>')

# ---- equipment note, weights, damage
rep('<p class="mute" style="margin-top:12px;font-size:14px">Item names are the build author\'s examples. Anything with similar stats works.</p>',
    '<p class="mute" style="margin-top:12px;font-size:14px" id="eqnote"></p>')
rep_re(r'<div class="sh"><h2>Gear priorities</h2><span class="mute">[^<]*</span></div>',
       '<div class="sh"><h2>Gear priorities</h2><span class="mute" id="wsub"></span></div>')
rep_re(r'(<div class="bars" id="wbars"></div></div>\n)<p class="mute" style="margin-top:12px;font-size:14px">[^<]*</p>',
       r'\1<p class="mute" style="margin-top:12px;font-size:14px" id="wnote"></p>'.replace('\\1', '<div class="bars" id="wbars"></div></div>\n'))
rep_re(r'<div class="sh"><h2>Damage by stage</h2><span class="mute">[^<]*</span></div>',
       '<div class="sh"><h2>Damage by stage</h2><span class="mute" id="dsub"></span></div>')
rep_re(r'(<div class="bars" id="dbars"></div></div>\n)<p class="mute" style="margin-top:12px;font-size:14px">[^<]*</p>',
       '<div class="bars" id="dbars"></div></div>\n<p class="mute" style="margin-top:12px;font-size:14px" id="dnote"></p>')

# ---- patch notes
rep_re(r'<div class="sh"><h2>1.0 changes that matter</h2></div>\n<div class="notes">.*?</div>\n</section>',
       '<div class="sh"><h2 id="patchh"></h2></div>\n<div class="notes" id="notes"></div>\n</section>')

# ---- alternatives
rep_re(r'<div class="card verdict">(<svg.*?</svg>)<div>.*?</div></div>',
       r'<div class="card verdict">\1<div id="verdict"></div></div>'.replace('\\1', re.search(r'<div class="card verdict">(<svg.*?</svg>)', h, re.S).group(1)))
rep_re(r'(<tbody id="opt"></tbody></table></div>\n)<p class="mute" style="margin-top:12px;font-size:14px">[^<]*</p>',
       '<tbody id="opt"></tbody></table></div>\n<p class="mute" style="margin-top:12px;font-size:14px" id="altnote"></p>')

# ---- import
rep_re(r'<h3>All 7 stages in one build</h3>\n<p>.*?</p>', '<h3 id="allh"></h3>\n<p id="allp"></p>')
rep_re(r'<footer><b>Sources</b><ul id="src"></ul><p>.*?</p></footer>', '<footer><b>Sources</b><ul id="src"></ul><p id="foot"></p></footer>')

# ---- script: stage names, store key, default stage
rep('const NAMES=["Act 1","Campaign","Campaign","Campaign","Mapping","Level 96","Premium"];\nconst LONG=["Act 1 start","25 points","50 points","75 points","Level 90, early mapping","Level 96, endgame","Level 96, premium gear"];',
    'const NAMES=BUILD.stages.map(s=>s[0]);\nconst LONG=BUILD.stages.map(s=>s[1]);const NS=S.length,SKEY=BUILD.storeKey||("bm-"+BUILD.slug+"-stage");')
rep("let stage=5;try{const v=localStorage.getItem('ia-stage');if(v!==null&&+v>=0&&+v<7)stage=+v}catch(e){}",
    "let stage=Math.min(NS-1,BUILD.defaultStage??NS-1);try{const v=localStorage.getItem(SKEY);if(v!==null&&+v>=0&&+v<NS)stage=+v}catch(e){}")
rep("try{localStorage.setItem('ia-stage',i)}catch(e){}", "try{localStorage.setItem(SKEY,i)}catch(e){}")
rep("if(e.key=='ArrowRight'&&stage<6)", "if(e.key=='ArrowRight'&&stage<NS-1)")
# hero stats: button count from data
rep('<div class="stat"><b>1</b><span>Button</span></div>', '<div class="stat"><b>${esc(BUILD.buttons)}</b><span>${BUILD.buttons==1?\'Button\':\'Buttons\'}</span></div>')
# tree focus box + start marker
rep("const BUILD=[4600,500,15400,12900];", "const BOX=BUILD.treeBox;")
rep("fit(BUILD)", "fit(BOX)", 2)
rep("const cx=12807*k+V.x,cy=12392*k+V.y", "const cx=BUILD.start[0]*k+V.x,cy=BUILD.start[1]*k+V.y")
rep("ctx.fillText('Witch start',cx,cy+4)", "ctx.fillText(BUILD.start[2],cx,cy+4)")
rep("esc(SD[i]||'Put a minion Sapphire here.')", "esc(SD[i]||BUILD.jewelHint||'Socket a jewel here.')")
# sprites: explicit per-item key wins
rep("function sprKey(a,sl,it){", "function sprKey(a,sl,it){if(it.spr)return it.spr;")
# bar scales from data
rep("v/17368*100", "v/WMAX*100")
rep("$('wbars').innerHTML=W.map(", "const WMAX=Math.max(1,...W.map(w=>w[1]));$('wbars').innerHTML=W.map(")
rep("function dmg(){const mx=Math.log10(382301);", "function dmg(){const mx=Math.log10(Math.max(10,...S.map(s=>Math.max(s.dps,s.o))));")

# ---- static text renderer, runs before the first setStage
STATIC = r"""
/* ---------- build text (from BUILD in data.js) ---------- */
(function(){const B=BUILD,txt=(id,t)=>{const e=$(id);if(e)e.textContent=t??''};
 $('htags').innerHTML=B.tags.map((t,i)=>`<span class="tag${i==0?' hot':''}">${esc(t)}</span>`).join('');
 txt('hlede',B.lede);txt('playsub',B.playSub);
 $('keys').innerHTML=B.keys.map(([c,t,d])=>`<div class="card pad key"><div class="cap${c=='Q'||c.length==1&&/[A-Z0-9]/.test(c)?'':' off'}">${esc(c)}</div><div><h3>${esc(t)}</h3><p class="mute" style="margin:0;font-size:14.5px">${esc(d)}</p></div></div>`).join('');
 $('loops').innerHTML=B.loops.map(([t,l])=>`<div class="card pad loop"><h3>${esc(t)}</h3><ol>${l.map(x=>`<li>${esc(x)}</li>`).join('')}</ol></div>`).join('');
 txt('eqnote',B.eqNote);txt('wsub',B.wSub);txt('wnote',B.wNote);txt('dsub',B.dSub);txt('dnote',B.dNote);
 txt('patchh',B.patchTitle||'Patch changes that matter');
 $('notes').innerHTML=(B.patch||[]).map(([t,d])=>`<div class="card note"><b>${esc(t)}</b><p>${esc(d)}</p></div>`).join('');
 $('verdict').innerHTML=B.verdict?`<b>${esc(B.verdict[0])}</b><p style="margin:4px 0 0">${esc(B.verdict[1])}</p>`:'';
 txt('altnote',B.altNote);txt('allh',`All ${NS} stages in one build`);$('allp').innerHTML=B.allP;txt('foot',B.foot);
 const hide=(sec,on)=>{if(!on){$(sec).remove();const a=document.querySelector(`.toc a[href="#${sec}"]`);if(a)a.remove()}};
 hide('patch',(B.patch||[]).length);hide('alts',(typeof O!='undefined'&&O.length));hide('weights',W.length);
})();
"""
rep("/* ---------- shared tooltip ---------- */", STATIC + "\n/* ---------- shared tooltip ---------- */")
open(out, "w", encoding="utf-8").write(h)
print("ok", len(h))
