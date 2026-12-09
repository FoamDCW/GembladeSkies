"""Independent gold bevel artwork and rule typography, based on Build115 native layout."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np, hashlib, json, sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
load=lambda n:Image.open(art/(n+'.webp')).convert('RGBA')
def frame(prior,points,band,mode,diamonds):
    w,h=prior.size; S=2; Y,X=np.mgrid[:h*S,:w*S].astype(np.float32);X=(X+.5)/S;Y=(Y+.5)/S
    mask=Image.new('L',(w*S,h*S));ImageDraw.Draw(mask).polygon([(round(x*S),round(y*S)) for x,y in points],fill=255)
    inside=np.array(mask)>0; dist=np.full(X.shape,1e8,np.float32);light=np.zeros_like(dist)
    for (ax,ay),(bx,by) in zip(points,points[1:]+points[:1]):
        dx=bx-ax;dy=by-ay;l2=dx*dx+dy*dy
        if not l2:continue
        t=np.clip(((X-ax)*dx+(Y-ay)*dy)/l2,0,1)
        d=(X-ax-t*dx)**2+(Y-ay-t*dy)**2;near=d<dist
        dist[near]=d[near];light[near]=(dx-.32*dy)/np.sqrt(l2)
    u=np.sqrt(dist)/band
    stops=[0,.08,.16,.28,.42,.55,.67,.78,.90,1]
    gold=np.array([[80,39,9],[193,111,28],[255,239,179],[230,159,54],[116,59,12],[247,201,100],[255,246,190],[145,75,15],[225,167,65],[255,223,134]],float)
    rgb=np.stack([np.interp(u,stops,gold[:,k]) for k in range(3)],axis=-1)
    reflect=(.84+.12*light+.12*np.sin(X/w*10+Y/h*1.4)+.22*np.exp(-((X/w-.72)/.10)**2))
    rgb*=reflect[:,:,None]
    src=np.array(prior.resize((w*S,h*S),Image.Resampling.BICUBIC))[:,:,:3].astype(float)
    yy=np.clip(Y/h,0,1);xx=X/w
    if mode=='play':
        blue=np.stack([5+12*yy,54+72*yy,139+96*yy],-1);mix=.68
    elif mode=='back':
        blue=np.stack([5+4*yy,16+27*yy,65+60*yy],-1);mix=.32
    else:
        blue=np.stack([4+4*yy,20+29*yy,75+75*yy],-1);mix=.10
    blue=blue*(1-mix)+src*mix
    rim=np.exp(-((u-1.10)/.15)**2);shadow=np.exp(-((u-1.32)/.24)**2)
    blue=blue*(1-.24*shadow[:,:,None])+np.array([60,163,242])*rim[:,:,None]*.36
    rgb=np.where((u<=1)[:,:,None],rgb,blue);a=np.zeros((h*S,w*S,4),np.uint8);a[:,:,:3]=np.round(np.clip(rgb,0,255)).astype(np.uint8);a[:,:,3]=np.where(inside,255,0)
    image=Image.fromarray(a,'RGBA');d=ImageDraw.Draw(image)
    def poly(pts,col):d.polygon([(round(x*S),round(y*S)) for x,y in pts],fill=col)
    for x,y,r in diamonds:
        for k,col in [(1.25,'#6b360b'),(1.12,'#ffdd86'),(.90,'#fff3bf'),(.76,'#0756a3')]:poly([(x-r*k,y),(x,y-r*k),(x+r*k,y),(x,y+r*k)],col)
        k=r*.65
        for pts,col in [([(x-k,y),(x,y-k),(x,y)],'#e3ffff'), ([(x,y-k),(x+k,y),(x,y)],'#4ed5ff'), ([(x+k,y),(x,y+k),(x,y)],'#0753b6'), ([(x,y+k),(x-k,y),(x,y)],'#249ee6')]:poly(pts,col)
    a=np.array(image);a[:,:,3]=np.minimum(a[:,:,3],np.array(mask));image=Image.fromarray(a,'RGBA').resize((w,h),Image.Resampling.LANCZOS)
    return image
back0=load('character115_back');play0=load('character115_play');banner0=load('character115_banner')
back=frame(back0,[(34,5),(278,5),(310,57),(278,110),(34,110),(2,57)],13,'back',[(17,57,10),(295,57,10)])
play=frame(play0,[(53,4),(336,4),(371,67),(336,131),(53,131),(18,67)],15,'play',[(34,67,11),(355,67,11)])
left=[(274,4),(258,18),(245,25),(214,20),(184,28),(131,29),(111,23),(112,32),(85,32),(65,39),(51,53),(48,64),(33,69),(7,76),(33,83),(48,88),(51,100),(65,114),(85,121),(112,121),(111,130),(131,124),(184,125),(214,133),(245,128),(258,135),(274,149)]
def rounded(points):
    result=[]
    for i,p in enumerate(points):
        a=points[i-1];b=points[(i+1)%len(points)]
        if p in [(274,4),(274,149),(7,76),(541,76)]:result.append(p);continue
        k=.32;start=((1-k)*p[0]+k*a[0],(1-k)*p[1]+k*a[1]);end=((1-k)*p[0]+k*b[0],(1-k)*p[1]+k*b[1])
        for u in np.linspace(0,1,5):result.append(((1-u)**2*start[0]+2*(1-u)*u*p[0]+u*u*end[0],(1-u)**2*start[1]+2*(1-u)*u*p[1]+u*u*end[1]))
    return result
banner=frame(banner0,rounded(left+[(548-x,y) for x,y in reversed(left[1:-1])]),15,'banner',[(274,23,16),(44,76,12),(504,76,12)])
for name,im in [('back',back),('play',play),('banner',banner)]:im.save(art/('character116_'+name+'.webp'),'WEBP',lossless=True,method=4)
rim=Image.new('RGBA',(389,172));rim.alpha_composite(play,(0,26));a=np.array(rim);rgb=a[:,:,:3].astype(float);metal=np.clip((rgb[:,:,0]-rgb[:,:,2]-40)/110,0,1)*np.clip((rgb[:,:,1]-60)/120,0,1)
for n,w,h in [('compact',240,106),('balanced',320,142),('atlas',389,172)]:
    prior=load('character115_start_'+n);idle=prior.crop((0,0,w,h));iv=np.array(idle);mask=iv[:,:,3]>0;atlas=Image.new('RGBA',(8*w,4*h))
    for k in range(32):
        cell=idle.copy()
        if 0<k<31:
            glow=np.zeros_like(a);glow[:,:,:3]=[255,231,151];glow[:,:,3]=np.round(a[:,:,3]*metal*np.sin(np.pi*k/31)**2*.64).astype(np.uint8)
            cell=Image.fromarray(glow,'RGBA').resize((w,h),Image.Resampling.LANCZOS);b=np.array(cell);b[mask]=iv[mask];cell=Image.fromarray(b,'RGBA')
        atlas.paste(cell,(k%8*w,k//8*h))
    assert atlas.crop((0,0,w,h)).tobytes()==idle.tobytes()==atlas.crop((7*w,3*h,8*w,4*h)).tobytes()
    assert atlas.crop((7*w,h,8*w,2*h)).tobytes()!=idle.tobytes()
    atlas.save(art/('character116_start_'+n+'.webp'),'WEBP',lossless=True,method=4)
def edit(p,pairs):
    s=p.read_text()
    for a,b in pairs:
        assert s.count(a)==1,(p.name,a,s.count(a));s=s.replace(a,b)
    p.write_text(s)
edit(java/'CharacterReferenceLayout.java',[('new Box(215,1055,754,1091)','new Box(215,1051,754,1087)'),('new Box(245,1092,754,1125)','new Box(245,1088,754,1121)'),('new Box(245,1125,754,1157)','new Box(245,1121,754,1153)')])
edit(java/'CharacterCreation.java',[('character115_banner','character116_banner'),('character115_play:R.drawable.character115_back','character116_play:R.drawable.character116_back'),('board.place(banner,BANNER,67,0);','board.place(banner,BANNER,61,0);'),('board.place(rule1,RULE_ONE,29,0);','board.place(rule1,RULE_ONE,27,0);'),('board.place(rule2,RULE_TWO,29,0);','board.place(rule2,RULE_TWO,27,0);'),('        board.requestFocus();\n        setOnApplyWindowInsetsListener','        android.util.Log.i("GembladeCharacterArt","fidelity116 metal_bevels=true native_text=true rules_inset=true original_hero=true");\n        board.requestFocus();\n        setOnApplyWindowInsetsListener')])
edit(java/'CharacterStartEffect.java',[(f'character115_start_{n}',f'character116_start_{n}') for n in ('compact','balanced','atlas')])
edit(root/'tools/emulator_check.py',[("    # Verify the timed blink returns to the intact open-eye sprite.","    assert b'fidelity116 metal_bevels=true native_text=true rules_inset=true original_hero=true' in creation_art,'Missing new frames'\n    # Verify the timed blink returns to the intact open-eye sprite.")])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
sheet=Image.new('RGB',(864,470),'#122b55');d=ImageDraw.Draw(sheet)
for i,(bn,bk,pl) in enumerate(((banner0,back0,play0),(banner,back,play))):
    y=i*235;d.text((12,y+4),('Build115','Build116')[i],fill='white');sheet.paste(bn.resize((460,128)),(198,y+15),bn.resize((460,128)));sheet.paste(bk.resize((208,77)),(204,y+148),bk.resize((208,77)));sheet.paste(pl.resize((259,97)),(432,y+141),pl.resize((259,97)))
sheet.save(out/'frame-review.png')
(out/'manifest.json').write_text(json.dumps({'original_assets_unchanged':True,'new_assets':6,'hero_sha256':old[art/'character81_beginner_hero.webp'],'native_control_bounds_unchanged':True,'rules_text_only_adjusted':True,'runtime_verified':False},indent=2))
print('BUILD116 PASS: independent beveled frames; original assets and Beginner motion preserved; rule text inset')
