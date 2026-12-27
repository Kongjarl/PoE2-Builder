"""Prepare your own character's PoB code for the tools ("My character").
Run: python3 -I prepare_mine.py CODE_FILE OUT_XML LEVEL  (then: python3 -I make_data.py --mine OUT_XML GUIDE_STAGE_INDEX LEVEL)
An imported character has no quest reward nodes, no bound Spectre and no counted groups. This adds the guide's
quest rewards (LEVEL 65+: the whole campaign, below that Acts 1 to 4; never a Kalguuran boon, which is a choice), binds the grenade Vaal Guard, and tries every Vaal Guard / Arsonist split
that fits the Spirit, keeping the one with the most damage. Keep real codes out of the repo.
"""
import base64,re,sys,zlib,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from make_data import run
c=open(sys.argv[1]).read().strip() if __name__=='__main__' else ''
x=zlib.decompress(base64.urlsafe_b64decode(c+'='*(-len(c)%4))).decode() if c else ''
st4=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','pob','stage04.xml')).read()
vg=re.search(r'<Gem [^>]*nameSpec="Spectre: Vaal Guard"[^>]*/>',st4).group(0)
def bind(m):  # keep the character's own Spectre gem level and quality
    own=dict(re.findall(r'(\w+)="([^"]*)"',m.group(0)))
    return re.sub(r' (level|quality)="[^"]*"',lambda k:' %s="%s"'%(k.group(1),own.get(k.group(1),'0')),vg)
x=re.sub(r'<Gem [^>]*nameSpec="Summon Spectre"[^>]*/>',bind,x)
x=re.sub(r'(<Build [^>]*>)',r'\1<Spectre id="Metadata/Monsters/VaalMonsters/Living/VaalGuardMortarLiving" />',x,count=1)
QN=['9654','14354','17386','34570','46213','49123','49308']  # same quest rewards as the guide's stage 04 (Acts 1-4)
if __name__=='__main__' and int(sys.argv[3])>=65: QN+=['55625','48343']  # interludes, as in the guide's stage 05
x=re.sub(r'(<Spec [^>]*nodes=")([^"]*)"', lambda m: m.group(1)+m.group(2)+','+','.join(QN)+'"', x, count=1)
def grp(x,first,count,incl=True,enabled=None):
    def f(m):
        g=m.group(0)
        if not re.search(r'<Gem [^>]*nameSpec="%s"'%re.escape(first),g.split('</Skill>')[0][:4000]): return g
        h=re.match(r'<Skill [^>]*>',g).group(0); h2=re.sub(r'includeInFullDPS="[^"]*"','includeInFullDPS="%s"'%('true' if incl else 'false'),h)
        h2=re.sub(r' groupCount="\d+"','',h2); h2=re.sub(r' label="[^"]*"','',h2)
        lbl={"Spectre: Vaal Guard":"Vaal Guards","Skeletal Arsonist":"Arsonists","Raging Spirits":"Raging Spirits"}.get(first,first)
        h2=re.sub(r'(includeInFullDPS="[^"]*")',r'\1 groupCount="%d" label="%d %s | from your PoB"'%(count,count,lbl),h2,count=1)
        if enabled is not None: h2=re.sub(r' enabled="[^"]*"',' enabled="%s"'%enabled,h2,count=1)
        return g.replace(h,h2,1)
    return re.sub(r'<Skill [^>]*>.*?</Skill>',f,x,flags=re.S)
def build(v,a,ew=False):  # no Arsonists = group off, because PoB counts an empty group as a minion type for Muster
    y=grp(x,"Spectre: Vaal Guard",v); y=grp(y,"Skeletal Arsonist",a,enabled="true" if a else "false"); y=grp(y,"Raging Spirits",3)
    y=grp(y,"Elemental Weakness",1,False,"true" if ew else "false")
    return y
if __name__=="__main__":
    base=run(build(1,1)); print({k:round(base[k]) for k in ("FullDPS","Life","EnergyShield","Mana","Spirit","SpiritUnreserved","TotalEHP")}, {k:base[k] for k in base if 'Resist' in k or k in('Str','Int','Dex')})
    best=None
    for v in range(1,22):
        for a in range(0,6):
            r=run(build(v,a))
            if r["SpiritUnreserved"]<0: break
            print(v,a,round(r["FullDPS"]),round(r["SpiritUnreserved"]),flush=True)
            if not best or r["FullDPS"]>best[2]: best=(v,a,r["FullDPS"])
    print("best",best)
    open(sys.argv[2],'w').write(build(best[0],best[1]))
