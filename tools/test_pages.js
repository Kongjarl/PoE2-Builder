// Clicks through the assembled Infernal Army guide on a phone and a PC size: menu, Back, plan steps, Check, search.
// Run after assemble.py: node tools/test_pages.js (needs playwright)
const {chromium}=require('playwright');const {execSync,spawn}=require('child_process');
(async()=>{const s=spawn('python3',['-m','http.server','8131','-d',require('path').join(__dirname,'..')],{stdio:'ignore'});await new Promise(r=>setTimeout(r,700));
const b=await chromium.launch();let bad=0;const ok=(n,c,x='')=>{if(!c)bad++;console.log(c?'ok  ':'FAIL',n,x)};
try{for(const [n,w,hh] of [['m',412,860],['p',1920,1000]]){const c=await b.newContext({viewport:{width:w,height:hh},hasTouch:n=='m'});const p=await c.newPage();p.setDefaultTimeout(4000);
 p.on('pageerror',e=>ok('js',0,e.message));await p.route(/^https/,r=>r.abort());
 await p.goto('http://localhost:8131/infernal-army/out/');await p.waitForTimeout(800);
 const f=()=>p.frames().find(x=>x.url().includes('/tools/')),H=()=>p.evaluate(()=>location.hash),W=()=>p.waitForTimeout(250);
 ok('start',await H()=='#now',await H());ok('stage 05',await p.evaluate(()=>document.querySelector('#stagebar [aria-pressed=true]').dataset.i)=='4');
 await f().click('[data-done]');ok('step2 next',/Spectre gem/.test(await f().textContent('.one b')));
 await f().click('[data-all]');await f().click('[data-undo]');ok('undo',/3rd and 4th/.test(await f().textContent('.one b')));
 await f().click('[data-step="2"]');await f().click('[data-slot="Weapon 1"]');await W();ok('slot opens gear',await H()=='#gear',await H());
 ok('plan card',/Step 3/.test(await f().textContent('#gearDetail')));
 await p.screenshot({path:`/tmp/ux/${n}-slot.png`});
 await f().click('[data-craft]');await W();ok('craft',await H()=='#crafting');
 await p.goBack();await W();ok('back->gear',await H()=='#gear'&&await f().isVisible('#gear'));await p.goBack();await W();ok('back->now',await H()=='#now'&&await f().isVisible('#play'));
 await p.click('#views [data-m=check]');await W();await f().click('#example');await W();ok('verdict',!!(await f().$('#result .verdict')));await p.screenshot({path:`/tmp/ux/${n}-check.png`,fullPage:true});
 const paste=t=>p.evaluate(t=>{const d=new DataTransfer();d.setData('text',t);document.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true}))},t);
 await p.click('#views [data-m=maps]');await W();
 await paste('Item Class: Waystones\nRarity: Rare\nDire Trail\nWaystone (Tier 15)\n--------\nItem Level: 79\n--------\n+40% Monster Elemental Resistances\n');await W();
 ok('waystone',await H()=='#check'&&(await f().textContent('#wsOut')).length>20&&!(await f().textContent('#result')).trim(),(await f().textContent('#wsOut')).slice(0,80));
 await paste('Item Class: Stackable Currency\nRarity: Currency\nDivine Orb\n--------\nStack Size: 3/10\n--------\nRandomises');await W();ok('currency keep',/Keep it/.test(await f().textContent('#result')),(await f().textContent('#pcOut')).slice(0,60));
 await p.screenshot({path:`/tmp/ux/${n}-div.png`,fullPage:true});
 await paste('Item Class: Stackable Currency\nRarity: Currency\nDivine Orb\n--------\nStack Size: 3/10\nItem Class: Stackable Currency\nRarity: Currency\nChaos Orb\n--------\nStack Size: 5/20');await W();ok('bulk',await f().isVisible('#blOut'));
 const S=async(q,re,hash)=>{await p.click('#findTop');await p.fill('#sq',q);await p.waitForTimeout(200);const t=await p.evaluate(()=>[...document.querySelectorAll('#sres .lrow')].slice(0,3).map(x=>x.innerText.replace(/\n/g,' | ')));await p.keyboard.press('Enter');await p.waitForTimeout(500);ok('search '+q,re.test(t[0]||'')&&await H()==hash,JSON.stringify(t)+await H())};
 await S('helmet',/Helmet/,'#gear');await S('zarokh',/./,await p.evaluate(()=>'#trials'));await S('corrupt',/Corruption/,'#corruption');await S('firestarter',/Firestarter/,'#now');await S('beidat',/./,'#build');await p.screenshot({path:`/tmp/ux/${n}-beidat.png`});await S('muster',/Muster/,'#build');await S('venom draught',/Slithering/,'#quests');await p.screenshot({path:`/tmp/ux/${n}-quest.png`});
 await p.click('#findTop');await p.fill('#sq','ring');await W();await p.screenshot({path:`/tmp/ux/${n}-search.png`});await p.keyboard.press('Escape');
 await S('sync phone',/Sync/,'#gear');ok('jump',await f().evaluate(()=>document.querySelector('#gearSetup').getBoundingClientRect().top+frameElement.getBoundingClientRect().top)<hh*.6);
 await S('voices',/Voices/,'#build');ok('jewel',/Voices/.test(await p.textContent('#tt')));
 await f().evaluate(()=>{setStep(1,true)});await S('spectre gem: level',/done/,'#now');
 await f().evaluate(()=>{const s=document.querySelector('#build');s.value=s.options[1].value;s.onchange()});ok('banner',await f().isVisible('#otherBuild'));await f().click('#otherBuild button');ok('banner off',!await f().isVisible('#otherBuild')&&/Do this/.test(await f().textContent('#nowBody')));
 await p.evaluate(()=>location.hash='gear');await W();await f().focus('#gear button');await p.keyboard.press('/');ok('slash',await p.isVisible('#search'));await p.keyboard.press('Escape');
 await p.evaluate(()=>location.hash='tools');await W();ok('alias',await H()=='#tools'||await H()=='#gear',await H());
 await p.evaluate(()=>location.hash='roadmap');await W();await p.evaluate(()=>scrollTo(0,600));await W();await p.evaluate(()=>location.hash='files');await W();ok('top',await p.evaluate(()=>scrollY)==0);await p.goBack();await W();ok('scroll restored',Math.abs(await p.evaluate(()=>scrollY)-600)<5,await p.evaluate(()=>scrollY));
 await p.reload();await p.waitForTimeout(600);ok('reload keeps page',await H()=='#roadmap');
 await c.close()}
 const p=await b.newPage();p.on('pageerror',e=>ok('js',0,e.message));await p.route(/^https/,r=>r.abort());await p.goto('http://localhost:8131/infernal-army/loot/#item='+Buffer.from('Item Class: Belts\nRarity: Rare\nX\nHeavy Belt\n--------\nItem Level: 80\n--------\n+100 to maximum Life').toString('base64url'));await p.waitForTimeout(500);ok('overlay link',await p.isVisible('#checker')&&/./.test(await p.textContent('#result')),(await p.textContent('#result')).slice(0,60));
}catch(e){console.log('CRASH',e.message.slice(0,600));bad++}
await b.close();s.kill();console.log(bad?bad+' failed':'all ok');process.exit(bad?1:0)})()
