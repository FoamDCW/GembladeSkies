"""Build 91: provisional independent boots from approved equipment cutouts."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np, hashlib, json, sys, shutil
root=Path(sys.argv[1]); assets=root/'app/src/main/assets'; res=root/'app/src/main/res'; java=root/'app/src/main/java/com/gemblade/skies'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (res,assets) for p in d.rglob('*') if p.is_file()}
dest=assets/'boot_rig'; dest.mkdir(exist_ok=False)
W,H=482,498
# Remove original shoes only below traced cuff seams. Never erase sword/cape/upper body.
clear=Image.new('L',(W,H)); d=ImageDraw.Draw(clear)
d.polygon([(208,389),(236,374),(257,374),(276,382),(296,384),(302,497),(202,497)],fill=255)
d.polygon([(314,384),(332,376),(365,376),(390,378),(432,497),(310,497)],fill=255)
cut=Image.new('RGBA',(W,H),(255,255,255,0)); cut.putalpha(clear); cut.save(dest/'clear.png')
allowed=Image.new('L',(W,H)); d=ImageDraw.Draw(allowed);d.rectangle((202,360,302,497),fill=255);d.rectangle((310,360,432,497),fill=255)
allowed.save(dest/'allowed.png'); ok=np.asarray(allowed)>0
assert not np.asarray(clear)[~ok].any()
manifest={'canvas':[W,H],'source':'existing approved inventory cutouts; provisional fitted boot replacements','sole_baselines':[488,482],'layers':[]}
for name in ('leather','iron','mithril','dragon','crystal_knight','red_dragon'):
    ident=name+'_boots'; source=assets/'equipment'/(ident+'.webp'); im=Image.open(source).convert('RGBA'); assert im.size==(192,192)
    arr=np.asarray(im); split=min(range(82,91),key=lambda x:((arr[:,x,3]>0).sum(),abs(x-86)))
    layer=Image.new('RGBA',(W,H))
    # Left is nearly frontal and tilted inwards at the knee; right is a side view.
    for index,(start,end,x,y,w,h,shear) in enumerate(((0,split,214,366,65,122,22),(split,192,323,366,96,116,-3))):
        part=im.crop((start,0,end,192)); alpha=part.getchannel('A'); bounds=alpha.point(lambda p:255 if p>12 else 0).getbbox(); assert bounds
        part=part.crop(bounds).resize((w,h),Image.Resampling.LANCZOS)
        # Shift top relative to sole; transform takes output-to-input coordinates.
        pad=abs(shear); offset=max(0,-shear)
        part=part.transform((w+pad,h),Image.Transform.AFFINE,(1,shear/(h-1),-shear-offset,0,1,0),Image.Resampling.BICUBIC)
        layer.alpha_composite(part,(x-offset,y))
    a=np.asarray(layer); assert not a[~ok,3].any(); assert (a[:,:,3]>128).sum()>4000
    path=dest/(ident+'.webp'); layer.save(path,'WEBP',lossless=True)
    manifest['layers'].append({'id':ident,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
assert len(manifest['layers'])==6 and all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
if len(sys.argv)>2 and sys.argv[2]=='--local-assets-only':
    print('BUILD91 LOCAL PASS: six fitted layers; original assets unchanged');sys.exit(0)
shutil.copyfile(Path(__file__).resolve().parent/'equipment91/HeroBootRenderer.java',java/'HeroBootRenderer.java')
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            HeroGloveRenderer.runDebugCheck(c);';assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            HeroBootRenderer.runDebugCheck(c);'),encoding='utf-8')
print('BUILD91 PASS: seven boot variants; source assets unchanged')
