import numpy as np
from PIL import Image, ImageDraw
import base64, io, json, sys
H=lambda s: tuple(int(s[i:i+2],16) for i in (1,3,5))
# material ramps: hi, lit, base, dark
M={
 'bone':['#fffaf0','#efe4c8','#cdbd96','#8a7a58'],
 'gold':['#fff0b0','#f0c858','#c08a2c','#6e4614'],
 'wood':['#a07048','#7a5030','#5a3820','#341e0e'],
 'lea':['#d09060','#a86e40','#7a4a26','#4a2a12'],
 'iron':['#8a929c','#5e666e','#3e444a','#22262a'],
 'steel':['#ffffff','#d8dee4','#a0aab4','#5e6872'],
 'red':['#ffa0a8','#e8485a','#b01e34','#5e0a18'],
 'blue':['#c8e4ff','#5a9cf0','#2a5cc0','#122a66'],
 'navy':['#6a86c0','#3a5490','#24386a','#121c3a'],
 'purp':['#b88ae8','#8a58c8','#5e3098','#2e1652'],
 'crim':['#e86070','#b82c40','#86162a','#440812'],
 'grey':['#8a8278','#6a625a','#4a443e','#2a2622'],
 'dark':['#3a2a22','#2a1e18','#1c1410','#0e0a08'],
 'fire':['#fff4b0','#ffd060','#ff8a2a','#c8400c'],
 'yel':['#fff8c0','#ffe070','#e0b030','#8a6010'],
 'green':['#d0ffd8','#6ae09a','#2aa060','#0e5a30'],
 'cyan':['#d8ffff','#7ae0f0','#30a0c0','#10506a'],
 'white':['#ffffff','#f0f4f8','#c8d4e0','#7a8a9a'],
 'lifel':['#ff8a96','#e8304a','#b01028','#5a0010'],
 'manal':['#9ad0ff','#3a8af0','#1a50c0','#0a2266'],
 'glass':['#e8f0f4','#8a9aa4','#4a5860','#2a343a'],
}
MAT=list(M); IDX={m:i+1 for i,m in enumerate(MAT)}
OUT=H('#120a06')
K=2
BAYER=(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])+.5)/16
from PIL import ImageFilter
class S:
  def __init__(s,w,h): s.w,s.h=w*K,h*K; s.im=Image.new('L',(s.w,s.h),0); s.d=ImageDraw.Draw(s.im); s.fixed={}
  def _p(s,pts): return [(x*K+(K-1)/2,y*K+(K-1)/2) for x,y in pts]
  def poly(s,pts,m): s.d.polygon(s._p(pts),fill=IDX[m])
  def rect(s,x0,y0,x1,y1,m): s.d.rectangle([x0*K,y0*K,x1*K+K-1,y1*K+K-1],fill=IDX[m])
  def ell(s,x0,y0,x1,y1,m): s.d.ellipse([x0*K,y0*K,x1*K+K-1,y1*K+K-1],fill=IDX[m])
  def line(s,pts,m,w=1): s.d.line(s._p(pts),fill=IDX[m],width=w*K)
  def getpixel(s,x,y): return s.im.getpixel((x*K,y*K))
  def px(s,x,y,m,tone=None):
    for dx in range(K):
      for dy in range(K):
        s.im.putpixel((x*K+dx,y*K+dy),IDX[m])
        if tone is not None: s.fixed[(x*K+dx,y*K+dy)]=(m,tone)
  def clear(s,x,y):
    for dx in range(K):
      for dy in range(K): s.im.putpixel((x*K+dx,y*K+dy),0)
  def render(s):
    a=np.array(s.im); h,w=a.shape; out=np.zeros((h,w,4),np.uint8)
    yy=np.arange(h)[:,None]/h
    B=np.tile(BAYER,(h//4+1,w//4+1))[:h,:w]
    for v in np.unique(a):
      if v==0: continue
      m=MAT[v-1]; mask=(a==v)
      bm=np.array(Image.fromarray((mask*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.3*K)),float)/255
      gy,gx=np.gradient(bm)
      b=.36+3.0*(gx+gy)-(yy-.5)*.3
      f=np.clip((1-b)*3,0,3)
      t=np.clip(np.floor(f+(B-.5)*.7+.5),0,3).astype(int)
      ramp=np.array([H(c) for c in M[m]])
      out[mask,:3]=ramp[t[mask]]; out[mask,3]=255
    for (x,y),(m,t) in s.fixed.items():
      if a[y,x]: out[y,x,:3]=H(M[m][t])
    filled=a>0; pad=np.pad(filled,1)
    nb=pad[:-2,1:-1]|pad[2:,1:-1]|pad[1:-1,:-2]|pad[1:-1,2:]
    edge=nb&~filled; out[edge,:3]=OUT; out[edge,3]=255
    return Image.fromarray(out,'RGBA')
def sceptre():
  s=S(32,64)
  s.line([(10,24),(6,16),(5,6)],'bone',2); s.line([(22,24),(26,16),(27,6)],'bone',2)
  s.rect(15,22,17,57,'wood')
  s.rect(14,38,18,48,'lea')
  for y in (40,43,46): s.line([(14,y),(18,y-1)],'wood')
  s.rect(13,36,19,37,'gold'); s.rect(13,49,19,50,'gold')
  s.poly([(16,53),(19,57),(16,61),(13,57)],'gold'); s.px(16,57,'red',1)
  s.poly([(10,21),(22,21),(19,26),(13,26)],'gold')
  s.ell(9,3,23,18,'bone'); s.rect(11,15,21,21,'bone')
  for x,y in ((12,9),(13,9),(12,10),(13,10),(12,11),(18,9),(19,9),(18,10),(19,10),(18,11)): s.px(x,y,'dark',3)
  s.px(13,10,'fire',1); s.px(18,10,'fire',1); s.px(15,13,'dark',3); s.px(16,13,'dark',3)
  for x in (12,14,16,18,20): s.px(x,19,'dark',2)
  s.ell(3,22,7,26,'bone'); s.ell(25,22,29,26,'bone'); s.px(5,21,'gold',2); s.px(27,21,'gold',2)
  return s
def shield(field,emb,crown=True):
  s=S(32,64)
  s.poly([(3,12),(28,12),(28,32),(16,57),(3,32)],'gold')
  s.poly([(5,14),(26,14),(26,32),(16,54),(5,32)],field)
  s.line([(16,14),(16,52)],'gold'); s.line([(5,30),(26,30)],'gold')
  if emb=='prism':
    s.poly([(16,22),(22,30),(16,40),(10,30)],'white')
    for x in range(10,23):
      for y in range(22,41):
        if abs(x-16)/6+abs(y-30)/(8 if y<30 else 10)<=1:
          m='red' if x<14 and y<30 else 'yel' if y<30 else 'green' if x<16 else 'cyan'
          s.px(x,y,m,1 if (x+y)%3 else 0)
  elif emb=='flame':
    s.ell(11,25,21,35,'iron'); s.poly([(16,26),(19,31),(18,34),(14,34),(13,31)],'fire')
  if crown:
    s.poly([(9,12),(11,6),(13,10),(16,4),(19,10),(21,6),(23,12)],'gold'); s.px(16,6,'red',1)
  for x,y in ((6,15),(25,15),(6,31),(25,31),(11,44),(20,44)): s.px(x,y,'gold',0)
  return s
def crown():
  s=S(32,32)
  s.ell(6,10,26,26,'crim')
  s.poly([(3,22),(3,8),(9,15),(12,5),(16,13),(20,5),(23,15),(29,8),(29,22)],'gold')
  s.rect(3,20,29,26,'gold')
  for x,m in ((8,'red'),(16,'blue'),(24,'red')):
    s.rect(x-1,22,x+1,24,m)
  for x,y in ((3,7),(12,4),(20,4),(29,7)): s.px(x,y,'white',0)
  return s
def circlet(gem):
  s=S(32,32)
  s.line([(3,24),(6,18),(11,14),(16,13),(21,14),(26,18),(29,24)],'gold',2)
  s.poly([(16,4),(20,10),(16,17),(12,10)],'gold'); s.ell(14,8,18,12,gem)
  s.px(9,19,'gold',0); s.px(23,19,'gold',0)
  return s
def hood():
  s=S(32,32)
  s.poly([(16,2),(24,6),(28,16),(28,30),(22,30),(21,18),(16,14),(11,18),(10,30),(4,30),(4,16),(8,6)],'grey')
  s.poly([(11,18),(16,14),(21,18),(21,30),(11,30)],'dark')
  s.px(14,21,'fire',1); s.px(18,21,'fire',1)
  return s
def robe(outer,panel):
  s=S(32,48)
  s.poly([(11,4),(6,7),(1,16),(3,30),(8,29),(5,46),(27,46),(24,29),(29,30),(31,16),(26,7),(21,4),(16,10)],outer)
  s.poly([(13,7),(16,10),(19,7),(21,46),(11,46)],panel)
  s.line([(13,7),(11,46)],'gold'); s.line([(19,7),(21,46)],'gold'); s.line([(5,46),(27,46)],'gold')
  s.poly([(6,7),(1,15),(8,14),(12,5)],'gold'); s.poly([(26,7),(31,15),(24,14),(20,5)],'gold')
  s.rect(7,24,25,26,'lea'); s.rect(15,23,17,27,'gold'); s.px(16,25,'red',1)
  s.line([(3,30),(8,29)],'gold'); s.line([(24,29),(29,30)],'gold')
  for y in (32,39): s.poly([(16,y),(18,y+2),(16,y+4),(14,y+2)],'gold')
  return s
def gloves(cuff):
  s=S(32,32)
  s.poly([(9,31),(9,20),(4,15),(5,13),(10,16),(10,5),(13,5),(13,14),(14,3),(17,3),(17,14),(18,4),(21,4),(21,15),(22,7),(25,7),(25,20),(23,24),(23,31)],'lea')
  for x,y0 in ((13,6),(17,5),(21,8)):
    for y in range(y0,16): s.px(x,y,'dark',1)
  if cuff: s.rect(8,22,24,31,'steel'); s.line([(8,25),(24,25)],'gold'); s.line([(8,28),(24,28)],'gold'); s.px(16,26,'blue',1); s.px(16,27,'blue',2)
  else: s.rect(8,24,24,31,'crim'); s.line([(8,24),(24,24)],'gold'); s.px(16,28,'yel',1)
  return s
def boots(bone):
  s=S(32,32); m='bone' if bone else 'lea'
  s.poly([(9,2),(19,2),(19,16),(26,20),(29,23),(29,28),(8,28),(8,18),(9,16)],m)
  s.rect(7,28,30,30,'dark')
  lc='lea' if bone else 'yel'
  for i in range(-12,24,6):
    for t in range(0,30):
      x,y=9+i+t,3+t
      if 0<=x<32 and y<28 and s.getpixel(x,y)==IDX[m]: s.px(x,y,lc,2 if bone else 3)
      x2=19-i-t
      if 0<=x2<32 and y<28 and s.getpixel(x2,y)==IDX[m]: s.px(x2,y,lc,2 if bone else 3)
  s.rect(8,1,20,3,'gold')
  return s
def belt():
  s=S(32,16)
  s.rect(1,5,30,10,'lea'); s.rect(12,3,19,12,'gold'); s.rect(14,5,17,10,'lea'); s.line([(16,5),(16,10)],'steel')
  for x in (4,7,24,27): s.px(x,7,'gold',0)
  return s
def amulet(gem):
  s=S(16,16)
  for t in range(0,7): s.px(2+t//1 if t<4 else 2+t,1+t,'gold',1); s.px(13-t if t<4 else 13-t,1+t,'gold',1)
  s.poly([(8,6),(12,10),(8,15),(4,10)],'gold'); s.ell(6,8,10,12,gem)
  return s
def ring(gem):
  s=S(16,16)
  s.ell(2,5,13,15,'gold'); s.ell(5,8,10,12,'gold'); 
  im=s.im
  for x in range(16*K):
    for y in range(16*K):
      X=(x+.5)/K-.5;Y=(y+.5)/K-.5
      if (X-7.5)**2/9+(Y-10)**2/5.5<1: im.putpixel((x,y),0)
  s.poly([(5,5),(7.5,1),(10,5),(7.5,7)],gem)
  return s
def flask(liq):
  s=S(16,32)
  s.rect(6,1,9,4,'wood'); s.rect(6,5,9,9,'glass'); s.rect(5,8,10,9,'gold')
  s.ell(1,10,14,30,'glass'); s.ell(2,16,13,29,liq); s.rect(2,16,13,19,'glass'); s.ell(1,10,14,30,'glass') if False else None
  im=s.im
  for x in range(16*K):
    for y in range(10*K,31*K):
      X=(x+.5)/K-.5;Y=(y+.5)/K-.5
      if ((X-7.5)/6.5)**2+((Y-20)/10)**2<1 and Y>=18: im.putpixel((x,y),IDX[liq])
  s.px(4,13,'white',0); s.px(4,14,'white',1)
  return s
def charm(kind):
  s=S(16,16)
  s.ell(2,3,13,14,'iron'); s.ell(1,2,14,15,'gold'); s.ell(3,4,12,13,'iron')
  if kind=='thaw': s.poly([(7.5,5),(10,9),(9,12),(6,12),(5,9)],'fire')
  elif kind=='staunch': s.poly([(7.5,5),(10,10),(7.5,12),(5,10)],'red')
  else: s.poly([(9,4),(5,9),(8,9),(6,13),(10,8),(7,8)],'yel')
  s.px(7,0,'gold',1); s.px(8,0,'gold',1)
  return s
def jewel(gem):
  s=S(16,16)
  s.poly([(7.5,1),(14,5),(14,11),(7.5,15),(1,11),(1,5)],gem)
  s.poly([(7.5,5),(11,7),(11,10),(7.5,12),(4,10),(4,7)],gem)
  for x,y in ((7,5),(8,5),(5,7),(10,7)): s.px(x,y,gem,0)
  return s
GEMM={'ruby':'red','sapph':'blue','topaz':'yel','diam':'white'}
SPR={
 'sceptre':sceptre(),'shield_prism':shield('navy','prism'),'shield_flame':shield('crim','flame'),'shield_plain':shield('grey','',False),
 'crown':crown(),'circlet_sapph':circlet('blue'),'circlet_topaz':circlet('yel'),'hood':hood(),
 'robe_violet':robe('purp','crim'),'robe_crimson':robe('crim','purp'),'robe_ash':robe('grey','crim'),
 'gloves':gloves(False),'cuffs':gloves(True),'boots':boots(False),'ullr':boots(True),'belt':belt(),
 **{f'amulet_{g}':amulet(m) for g,m in GEMM.items()},**{f'ring_{g}':ring(m) for g,m in GEMM.items()},
 'flask_life':flask('lifel'),'flask_mana':flask('manal'),'charm_thaw':charm('thaw'),'charm_staunch':charm('staunch'),'charm_ground':charm('ground'),
 **{f'jewel_{g}':jewel(m) for g,m in GEMM.items()},
}
out={}
for k,s in SPR.items():
  im=s.render(); b=io.BytesIO(); im.save(b,'PNG',optimize=True); out[k]=[s.w,s.h,'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()]
json.dump(out,open('/home/claude/pix/sprites.json','w'))
# preview sheet
sc=3;W=sum(s.w for s in SPR.values())*sc+len(SPR)*10;sheet=Image.new('RGBA',(1400,1400),(20,16,14,255));x=y=10;rowh=0
for k,s in SPR.items():
  im=s.render().resize((s.w*sc,s.h*sc),Image.NEAREST)
  if x+im.width>1390: x=10;y+=rowh+10;rowh=0
  sheet.alpha_composite(im,(x,y)); x+=im.width+10; rowh=max(rowh,im.height)
sheet.save('/home/claude/pix/sheet.png'); print(len(out),'sprites', sum(len(v[2]) for v in out.values()),'bytes')
