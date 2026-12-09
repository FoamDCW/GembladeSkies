"""Refit independent art toward approved portrait layout; animate intact Beginner sprite."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np, hashlib, json, sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
load=lambda n:Image.open(art/n).convert('RGBA')
def save(n,im):im.save(art/('character115_'+n+'.webp'),'WEBP',lossless=True,method=4)
def edit(p,pairs):
 s=p.read_text()
 for a,b in pairs:
  assert s.count(a)==1,(p.name,a,s.count(a));s=s.replace(a,b)
 p.write_text(s)
def brighten(im):
 a=np.array(im);rgb=a[:,:,:3].astype(float);gold=np.clip((rgb[:,:,0]-rgb[:,:,2]-28)/130,0,1)
 blue=np.clip((rgb[:,:,2]-rgb[:,:,0]-20)/120,0,1)
 rgb=rgb*(1-.16*gold[:,:,None])+np.array([255,234,163])*.16*gold[:,:,None]
 rgb=rgb*(1-.08*blue[:,:,None])+np.array([27,127,230])*.08*blue[:,:,None]
 a[:,:,:3]=np.round(rgb).astype(np.uint8);return Image.fromarray(a,'RGBA')
def ornaments(im,positions):
 w,h=im.size;s=3;layer=Image.new('RGBA',(w*s,h*s));d=ImageDraw.Draw(layer)
 def poly(pts,c):d.polygon([(round(x*s),round(y*s)) for x,y in pts],fill=c)
 for x,y,r in positions:
  for k,col in [(1.24,'#62380b'),(1.09,'#ffe8a1'),(.83,'#154d91')]:
   poly([(x-r*k,y),(x,y-r*k),(x+r*k,y),(x,y+r*k)],col)
  k=r*.75
  for pts,col in [([(x-k,y),(x,y-k),(x,y)],'#e0ffff'), ([(x,y-k),(x+k,y),(x,y)],'#48cfff'), ([(x+k,y),(x,y+k),(x,y)],'#1263bc'), ([(x,y+k),(x-k,y),(x,y)],'#239ce8')]:poly(pts,col)
  poly([(x-1,y),(x,y-2),(x+1,y),(x,y+2)],'#ffffff')
 layer=layer.resize(im.size,Image.Resampling.LANCZOS);a=np.array(layer);a[:,:,3]=np.minimum(a[:,:,3],np.array(im)[:,:,3]);out=im.copy();out.alpha_composite(Image.fromarray(a,'RGBA'));return out
def navy(im,factor):
 a=np.array(im);rgb=a[:,:,:3].astype(float);mask=np.clip((rgb[:,:,2]-rgb[:,:,0]-35)/100,0,1)
 rgb=rgb*(1-mask[:,:,None]*(1-factor));a[:,:,:3]=np.round(rgb).astype(np.uint8);return Image.fromarray(a,'RGBA')
back=ornaments(navy(brighten(load('character114_back.webp')),.72),[(17,57,10),(295,57,10)])
play=ornaments(brighten(load('character114_play.webp')),[(34,67,10),(355,67,10)])
banner=ornaments(brighten(load('character78_banner.webp')),[(274,18,12)])
panel0=navy(brighten(load('character75_panel.webp')),.77);panel=Image.new('RGBA',(814,560))
for src,dst in [((0,0,814,110),(0,0,814,110)),((0,110,814,521),(0,110,814,450)),((0,521,814,631),(0,450,814,560))]:panel.paste(panel0.crop(src).resize((dst[2]-dst[0],dst[3]-dst[1]),Image.Resampling.LANCZOS),(dst[0],dst[1]))
env0=load('character73_environment.webp');assert env0.size==(864,1536)
env=Image.new('RGBA',env0.size);env.paste(env0.crop((0,0,864,732)).resize((864,668),Image.Resampling.LANCZOS),(0,0));env.paste(env0.crop((0,732,864,1536)).resize((864,868),Image.Resampling.LANCZOS),(0,668))
heading=Image.new('RGBA',(600,65));d=ImageDraw.Draw(heading)
for x1,x2 in [(10,110),(490,590)]:
 d.line((x1,32,x2,32),fill=(178,120,35,210),width=2)
 d.line((x1+15,31,x2-15,31),fill=(255,232,156,220),width=1)
 for x in [(x1+x2)//2]:
  d.polygon([(x-11,32),(x,21),(x+11,32),(x,43)],fill='#e9b958')
  d.polygon([(x-7,32),(x,25),(x+7,32),(x,39)],fill='#40cbff')
  d.polygon([(x-7,32),(x,25),(x,32)],fill='#d7ffff')
for n,im in [('back',back),('play',play),('banner',banner),('panel',panel),('environment',env),('heading',heading)]:save(n,im)
rim=Image.new('RGBA',(389,172));rim.alpha_composite(play,(0,26));a=np.array(rim);rgb=a[:,:,:3].astype(float)
metal=np.clip((rgb[:,:,0]-rgb[:,:,2]-40)/110,0,1)*np.clip((rgb[:,:,1]-60)/120,0,1)
for n,w,h in [('compact',240,106),('balanced',320,142),('atlas',389,172)]:
 prior=load('character114_start_'+n+'.webp');idle=prior.crop((0,0,w,h));atlas=Image.new('RGBA',(w*8,h*4));iv=np.array(idle);mask=iv[:,:,3]>0
 for k in range(32):
  cell=idle.copy()
  if 0<k<31:
   glow=np.zeros_like(a);glow[:,:,:3]=[255,232,155];glow[:,:,3]=np.round(a[:,:,3]*metal*np.sin(np.pi*k/31)**2*.58).astype(np.uint8)
   cell=Image.fromarray(glow,'RGBA').resize((w,h),Image.Resampling.LANCZOS);b=np.array(cell);b[mask]=iv[mask];cell=Image.fromarray(b,'RGBA')
  atlas.paste(cell,(k%8*w,k//8*h))
 assert atlas.crop((0,0,w,h)).tobytes()==idle.tobytes() and atlas.crop((7*w,3*h,8*w,4*h)).tobytes()==idle.tobytes()
 assert atlas.crop((7*w,h,8*w,2*h)).tobytes()!=idle.tobytes();save('start_'+n,atlas)
p=java/'CharacterReferenceLayout.java'
edit(p,[('new Box(80,304,640,839)','new Box(80,304,640,814)'),('new Box(25,839,839,1470)','new Box(25,814,839,1374)'),('new Box(132,898,732,981)','new Box(132,868,732,933)'),('new Box(95,993,650,1092)','new Box(82,940,655,1024)'),('new Box(655,987,774,1098)','new Box(663,934,782,1030)'),('new Box(95,1116,774,1259)','new Box(87,1047,780,1163)'),('new Box(118,1140,212,1228)','new Box(112,1061,204,1149)'),('new Box(222,1129,744,1171)','new Box(215,1055,754,1091)'),('new Box(255,1172,744,1209)','new Box(245,1092,754,1125)'),('new Box(255,1209,744,1244)','new Box(245,1125,754,1157)'),('new Box(95,1260,774,1284)','new Box(95,1164,774,1187)'),('new Box(84,1291,396,1406)','new Box(80,1194,392,1309)'),('new Box(399,1285,788,1431)','new Box(404,1188,793,1334)'),('new Box(399,1259,788,1431)','new Box(404,1162,793,1334)'),('float w=Math.min(540f,458f*sy/sx);','float w=Math.min(540f,424f*sy/sx);'),('769f-h*488f/498f','735f-h*488f/498f')])
p=java/'CharacterCreation.java'
edit(p,[('R.drawable.character78_banner','R.drawable.character115_banner'),('R.drawable.character75_panel','R.drawable.character115_panel'),('TextView heading=label("ตั้งชื่อตัวละคร",48,true);board.place(heading,HEADING,62,0);','TextView heading=label("ตั้งชื่อตัวละคร",48,true);heading.setBackground(c.getDrawable(R.drawable.character115_heading));board.place(heading,HEADING,50,0);'),('R.drawable.character114_play:R.drawable.character114_back','R.drawable.character115_play:R.drawable.character115_back'),('new Box(671,998,758,1085)','new Box(679,938,766,1025)'),('private Bitmap hero,cloud,plate,reflection;','private Bitmap hero,cloud,plate,reflection,blink;'),('arc=new RectF(120,728,744,813)','arc=new RectF(120,694,744,779)'),('new RadialGradient(430,778,300','new RadialGradient(430,744,300'),('private boolean loggedFx;','private boolean loggedFx,blinkClosed;'),('R.drawable.character73_environment,o','R.drawable.character115_environment,o'),('            Bitmap platform=BitmapFactory.decodeResource','            blink=BitmapFactory.decodeResource(getResources(),R.drawable.character81_beginner_blink,o);\n            if(blink==null||blink.getWidth()!=90||blink.getHeight()!=44||!blink.hasAlpha())throw new IllegalStateException("Invalid eye art");\n            Bitmap platform=BitmapFactory.decodeResource'),('new RectF(62,705,802,852)','new RectF(62,671,802,818)'),('crest.setBounds(272,782,592,858)','crest.setBounds(272,748,592,824)'),('fidelity114 beginner_cloth=true direct_bitmap=true hero=482x498 mesh=false blink_overlay=false external_fx=true','fidelity115 beginner_cloth=true direct_bitmap=true hero=482x498 mesh=false timed_blink=true anchored_idle=true external_fx=true'),('bytes(plate)+bytes(reflection)','bytes(plate)+bytes(reflection)+bytes(blink)'),('plate=null;reflection=null;','plate=null;reflection=null;blink=null;'),('c.scale(1,.25f,430,778);c.drawCircle(430,778,300,paint)','c.scale(1,.25f,430,744);c.drawCircle(430,744,300,paint)'),('target.set(heroX,769,heroX+heroW,782);','target.set(heroX,735,heroX+heroW,748);'),('c.translate(heroX+heroW*313f/482f,769)','c.translate(heroX+heroW*313f/482f,735)'),('''            // Draw the exact full Beginner bitmap once. All ambient effects are outside the sprite.
            target.set(heroX,heroY,heroX+heroW,heroY+heroH);c.drawBitmap(hero,null,target,paint);''','''            // Exact original full sprite, with a restrained foot-anchored idle transform.
            float breath=active?(float)(1+.004*Math.sin(phase/680.0)):1f;
            c.save();c.scale(1,breath,heroX+heroW*313f/482f,735);
            target.set(heroX,heroY,heroX+heroW,heroY+heroH);c.drawBitmap(hero,null,target,paint);
            boolean closed=active&&phase%4800>=3500&&phase%4800<3640;
            if(closed){
                target.set(heroX+heroW*278/482f,heroY+heroH*100/498f,heroX+heroW*368/482f,heroY+heroH*144/498f);
                c.drawBitmap(blink,null,target,paint);
            }
            c.restore();
            if(closed!=blinkClosed){blinkClosed=closed;if(BuildConfig.DEBUG)android.util.Log.i("GembladeCharacterBlink","closed="+closed+" phase_ms="+phase);}
            if(active){
                paint.setColor(0xffdefbff);paint.setStrokeWidth(1.6f);
                for(int i=0;i<9;i++){
                    float a=(float)(phase*.00055+i*6.283185/9),x=430+285*(float)Math.cos(a),y=744+43*(float)Math.sin(a);
                    float r=2+3*(float)(.5+.5*Math.sin(phase/420.0+i));
                    paint.setAlpha((int)(90+110*(.5+.5*Math.sin(phase/530.0+i))));
                    c.drawLine(x-r,y,x+r,y,paint);c.drawLine(x,y-r,x,y+r,paint);
                }
                paint.setAlpha(255);
            }'''),('direct_hero_fx active=true stage_runes=true cloud=true reflection=true','direct_hero_fx active=true stage_runes=true cloud=true reflection=true anchored_idle=true')])
edit(java/'CharacterStartEffect.java',[('character114_start_compact','character115_start_compact'),('character114_start_balanced','character115_start_balanced'),('character114_start_atlas','character115_start_atlas')])
edit(root/'tools/emulator_check.py',[('fidelity114 beginner_cloth=true direct_bitmap=true hero=482x498 mesh=false blink_overlay=false external_fx=true','fidelity115 beginner_cloth=true direct_bitmap=true hero=482x498 mesh=false timed_blink=true anchored_idle=true external_fx=true')])
p=root/'tools/emulator_check.py';edit(p,[("    (OUT/'CHARACTER_ART_RESULT.txt').write_text(","""    # Verify the timed blink returns to the intact open-eye sprite.
    for _ in range(60):
        blink_log=adb('logcat','-d','-s','GembladeCharacterBlink:I','*:S')
        if re.search(rb'closed=true[^\\n]*\\n[\\s\\S]*closed=false',blink_log):break
        time.sleep(.2)
    else:raise AssertionError('Beginner blink did not close and reopen')
    (OUT/'character-idle-blink.txt').write_bytes(blink_log)
    shot('05-character-creation-idle')
    (OUT/'CHARACTER_ART_RESULT.txt').write_text(""")])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
hero=load('character81_beginner_hero.webp');assert hero.size==(482,498)
preview=env.copy();preview.alpha_composite(load('character82_stage.webp').resize((740,147),Image.Resampling.LANCZOS),(62,671));hw=424;hh=round(hw*498/482);preview.alpha_composite(hero.resize((hw,hh),Image.Resampling.LANCZOS),(round(432-hw*313/482),round(735-hh*488/498)));preview.alpha_composite(panel,(25,814));preview.alpha_composite(heading,(132,868));preview.alpha_composite(banner.resize((548,137),Image.Resampling.LANCZOS),(158,166));preview.alpha_composite(back,(80,1194));preview.alpha_composite(play,(404,1188));preview.save(out/'layout-assets.png')
(out/'manifest.json').write_text(json.dumps({'reference':'user approved portrait mockup','original_hero_sha256':old[art/'character81_beginner_hero.webp'],'original_resources_unchanged':True,'panel_bounds':[25,814,839,1374],'boot_anchor':735,'new_assets':9,'runtime_verified':False,'limitations':'existing scene refit and frame accents, not full redrawn reference; native controls omitted in asset preview'},indent=2))
print('BUILD115 PASS: reference geometry and separate revised assets; original hero preserved')
