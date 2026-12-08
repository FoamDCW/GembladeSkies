"""Build 87: provisional headgear attachments on the exact Beginner body."""
from pathlib import Path
import hashlib,json,shutil,sys
import numpy as np
from PIL import Image
root=Path(sys.argv[1]);assets=root/'app/src/main/assets';res=root/'app/src/main/res';java=root/'app/src/main/java/com/gemblade/skies'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (res,assets) for p in d.rglob('*') if p.is_file()}
dest=assets/'headgear_rig';dest.mkdir(exist_ok=False)
poses={'iron':(242,48,130),'mithril':(242,50,130),'crystal_knight':(234,35,140),'dragon':(224,30,150),'red_dragon':(232,0,135)}
manifest={'canvas':[482,498],'source':'approved inventory headgear cutouts, provisional fit on Beginner body','layers':[]}
for name,(x,y,w) in poses.items():
    ident=name+'_headgear'
    source=assets/'equipment'/(ident+'.webp')
    im=Image.open(source).convert('RGBA');assert im.size==(192,192)
    im=im.crop(im.getchannel('A').getbbox())
    h=round(im.height*w/im.width)
    assert x>=0 and y>=0 and x+w<=482 and y+h<=111,ident
    im=im.resize((w,h),Image.Resampling.LANCZOS)
    layer=Image.new('RGBA',(482,498));layer.alpha_composite(im,(x,y))
    alpha=np.asarray(layer)[:,:,3]
    assert not alpha[111:135,286:316].any() and not alpha[116:138,334:354].any(),ident
    assert not alpha[111:,:].any() and alpha.any(),ident
    path=dest/(ident+'.webp');layer.save(path,'WEBP',lossless=True)
    manifest['layers'].append({'id':ident,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bounds':[x,y,x+w,y+h]})
assert len(manifest['layers'])==5
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
shutil.copyfile(Path(__file__).resolve().parent/'equipment87/HeroHeadgearRenderer.java',java/'HeroHeadgearRenderer.java')
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8')
a='            HeroWeaponRenderer.runDebugCheck(c);'
assert s.count(a)==1
p.write_text(s.replace(a,a+'\n            HeroHeadgearRenderer.runDebugCheck(c);'),encoding='utf-8')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
print('BUILD87 PASS: five independent headgear layers, eye exclusion, old asset hashes preserved')
