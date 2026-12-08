"""Build 77: consistent gold material for heading and Back; safe geometry."""
from pathlib import Path
import sys,hashlib,json
import numpy as np
from PIL import Image
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
# Reuse independently authored Build 75 metal, not a screen crop. Preserve
# the detailed cap ornaments and fit the middle blue field to the heading.
panel=Image.open(art/'character75_panel.webp').convert('RGBA');assert panel.size==(814,631)
banner=Image.new('RGBA',(548,153))
for src,dst in [((0,0,814,112),(0,0,548,35)),((0,112,814,519),(0,35,548,118)),((0,519,814,631),(0,118,548,153))]:
    banner.paste(panel.crop(src).resize((dst[2]-dst[0],dst[3]-dst[1]),Image.Resampling.LANCZOS),(dst[0],dst[1]))
# Match Back to the approved play button metal, but keep a darker quieter
# secondary surface. Only blue-dominant interior pixels are recolored.
play=Image.open(art/'character75_play.webp').convert('RGBA');assert play.size==(389,146)
a=np.array(play);rgb=a[:,:,:3].astype(np.float32)
Y,X=np.mgrid[:146,:389].astype(np.float32)
blue=np.clip((rgb[:,:,2]-rgb[:,:,0]-12)/60,0,1)
inside=np.clip((X-30)/18,0,1)*np.clip((359-X)/18,0,1)*np.clip((Y-13)/12,0,1)*np.clip((133-Y)/12,0,1)
m=blue*inside*.89
shade=np.stack([rgb[:,:,0]*.52+4,rgb[:,:,1]*.42+12,rgb[:,:,2]*.62+12],axis=-1)
a[:,:,:3]=np.round(np.clip(rgb*(1-m[:,:,None])+shade*m[:,:,None],0,255)).astype(np.uint8)
back=Image.fromarray(a,'RGBA').resize((312,115),Image.Resampling.LANCZOS)
outputs={'character77_banner.webp':banner,'character77_back.webp':back}
manifest=[]
for name,im in outputs.items():
    p=art/name;assert not p.exists();assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255)
    im.save(p,format='WEBP',lossless=True,method=4)
    manifest.append({'asset':name,'size':list(im.size),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source':'derived from standalone Build 75 artwork; no screenshot'})
(root/'CHARACTER77_ASSET_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
# Existing hero is height-limited by the approved heading/boot anchor; don't
# stretch it to fill the wider silhouette of a different reference pose.
# Widen the stage slightly and use a consistent material on secondary UI.
edit(java/'CharacterCreation.java',[
('R.drawable.character72_banner','R.drawable.character77_banner'),
('R.drawable.character75_play:R.drawable.character70_back','R.drawable.character75_play:R.drawable.character77_back'),
('cache.drawBitmap(platform,null,new RectF(72,705,792,852),paint);','cache.drawBitmap(platform,null,new RectF(62,705,802,852),paint);'),
('        board.requestFocus();\n        setOnApplyWindowInsetsListener','''        android.util.Log.i("GembladeCharacterArt","fidelity77 heading_material=true secondary_material=true stage=62,705,802,852 logo_original=true");
        board.requestFocus();
        setOnApplyWindowInsetsListener''')])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items())
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==2
print('BUILD77 PASS: separate heading and secondary button variants; original logo and resource hashes preserved')
