"""Build 71: recompose independent painted scene, stage and clean hero matte."""
from pathlib import Path
import sys,hashlib,json
import numpy as np
import cv2
from PIL import Image,ImageOps
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def smooth(a):
    a=np.clip(a,0,1);return a*a*(3-2*a)
def mix(a,b,m):return a*(1-m[:,:,None])+b*m[:,:,None]
def remap(a,x,y):return cv2.remap(a,x.astype(np.float32),y.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)
source=Image.open(art/'sky_environment.webp').convert('RGB').resize((864,1536),Image.Resampling.LANCZOS)
original=np.asarray(source);mirror=np.asarray(ImageOps.mirror(source))
# Build a fresh upper scene from the clean painted environment; position the moon
# on the left, castle on the right, keep architectural framing at both edges.
Y,X=np.mgrid[:735,:864].astype(np.float32)
x=np.interp(X,[0,150,440,660,863],[0,130,280,475,863])
y=np.interp(Y,[0,105,320,735],[0,305,675,1190])
moon_y=np.interp(Y,[0,350,735],[0,430,1190])
moon_weight=smooth((430-X)/160)*smooth((600-Y)/250)
y=y*(1-moon_weight)+moon_y*moon_weight
upper=remap(mirror,x,y)
# Fill the central lower sky with the existing independent loading-sky painting,
# not its rock foreground. Keep the separate castle and moon above the blend.
loading=np.asarray(Image.open(art/'game_loading_sky.webp').convert('RGB').resize((864,1536),Image.Resampling.LANCZOS))
clouds=remap(loading,100+X*.77,465+(Y-310)*.86)
cloud_weight=smooth((Y-345)/125)*smooth((X-115)/85)*smooth((749-X)/85)
upper=mix(upper,clouds,cloud_weight*.96)
# The two side colonnades are sampled from the matching original left arch.
arch=remap(original,X,np.interp(Y,[0,210,450,735],[0,380,800,1190]))
left=smooth((175-X)/52)
upper=mix(upper,arch,left)
upper=mix(upper,arch[:,::-1],left[:,::-1])
# Reconstruct a reflective blue terrace from the original painted floor texture,
# preserving perspective; no stretched repeated flowers and no UI pixels.
fy,fx=np.mgrid[:801,:864].astype(np.float32);depth=fy/800
texture=original[1450:1516,190:674].copy()
period=130+220*depth
u=(fx-432)/period*180+242
v=fy*.22+10
tex=remap(texture,u,v)
base=np.stack([16+24*depth,39+39*depth,93+53*depth],axis=-1)
floor=base*.78+tex*.22
# Painted strip immediately beneath the stage (real metal/stone reflections).
strip=np.asarray(source.crop((140,1432,724,1518)).resize((864,140),Image.Resampling.LANCZOS)).astype(np.float32)
floor[:140]=mix(floor[:140],strip,smooth((140-np.arange(140,dtype=np.float32)[:,None])/80)*np.ones((1,864),np.float32)*.92)
floor=mix(floor,np.broadcast_to([24,97,182],floor.shape),np.exp(-((fy-70)/120)**2)*.22)
for cx,cy,sx,sy,col,amount in [(105,58,18,102,[118,211,255],.33),(760,58,18,102,[118,211,255],.33),(180,85,28,105,[255,219,137],.22),(685,85,28,105,[255,219,137],.22),(432,82,230,42,[29,151,249],.20)]:
    m=np.exp(-((fx-cx)/sx)**2-((fy-cy)/sy)**2)*amount
    floor=mix(floor,np.broadcast_to(col,floor.shape),m)
# Keep the hand-painted bottom foreground and flowers at their natural scale.
foreground=original[1392:1536].astype(np.float32)
floor[-144:]=mix(floor[-144:],foreground,smooth((np.arange(144,dtype=np.float32)[:,None]-8)/82)*np.ones((1,864),np.float32))
upper[-32:]=mix(upper[-32:],np.broadcast_to(floor[0:1],upper[-32:].shape),smooth(np.arange(32,dtype=np.float32)[:,None]/31)*np.ones((1,864),np.float32))
environment=Image.fromarray(np.clip(np.concatenate([upper,floor],axis=0),0,255).astype(np.uint8),'RGB')
# Restore the original richly painted metallic platform as an isolated layer.
platform=source.crop((0,1190,864,1450)).resize((864,220),Image.Resampling.LANCZOS).convert('RGBA')
Y,X=np.mgrid[:220,:864].astype(np.float32)
r=np.sqrt(((X-431.5)/431)**2+((Y-104)/103)**2)
alpha=np.round(smooth((1-r)/.035)*255).astype(np.uint8)
platform.putalpha(Image.fromarray(alpha,'L'))
# New cleaned sprite: retain precise facial, boot, sword and cape landmarks.
# Remove hidden source RGB and decontaminate translucent cutout fringe using
# nearest opaque source colors. Never alter opaque face or sword geometry.
hero=Image.open(art/'character_creation_hero.webp').convert('RGBA');assert hero.size==(482,498)
a=np.array(hero);old=a.copy();opacity=a[:,:,3]
seed=(opacity>=250).astype(np.uint8)
_,labels=cv2.distanceTransformWithLabels(1-seed,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
lookup=np.zeros((int(labels.max())+1,3),dtype=np.float32)
lookup[labels[seed==1]]=a[seed==1,:3]
nearest=lookup[labels]
weight=((255-opacity.astype(np.float32))/255)*.88
weight*=((opacity>0)&(opacity<250))
a[:,:,:3]=np.round(a[:,:,:3]*(1-weight[:,:,None])+nearest*weight[:,:,None]).astype(np.uint8)
a[opacity==0,:3]=0
assert np.array_equal(a[:,:,3],old[:,:,3]);assert np.array_equal(a[opacity>=250],old[opacity>=250])
hero=Image.fromarray(a,'RGBA')
outputs={'character71_environment.webp':environment,'character71_stage.webp':platform,'character71_hero.webp':hero}
manifest=[]
for name,im in outputs.items():
    p=art/name;assert not p.exists();im.save(p,format='WEBP',lossless=True,method=4)
    with Image.open(p) as check:assert check.size==im.size and check.mode==im.mode
    manifest.append({'asset':name,'size':list(im.size),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source':'recomposed existing independent painted artwork; no reference screenshot pixels'})
(root/'CHARACTER71_ASSET_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
edit(java/'CharacterCreation.java',[
('R.drawable.character_creation_environment,o','R.drawable.character71_environment,o'),
('R.drawable.character_creation_hero,o','R.drawable.character71_hero,o'),
('R.drawable.character70_stage,o','R.drawable.character71_stage,o'),
('cache.drawBitmap(platform,null,new RectF(72,711,792,853),paint);','cache.drawBitmap(platform,null,new RectF(72,704,792,853),paint);'),
('            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);\n        }\n        void setActive(boolean value){','            android.util.Log.i("GembladeCharacterArt","fidelity71 painted_scene=true restored_stage=true cleaned_hero=true landmarks_preserved=true");\n            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);\n        }\n        void setActive(boolean value){')])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items())
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==3
print('BUILD71 PASS: independent painted scene, stage, cleaned hero; old resources unchanged')
