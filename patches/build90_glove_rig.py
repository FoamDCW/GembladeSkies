"""Build 90: provisional glove cuff overlays preserving original gripping fingers."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np,hashlib,json,sys,shutil
root=Path(sys.argv[1]);assets=root/'app/src/main/assets';res=root/'app/src/main/res';java=root/'app/src/main/java/com/gemblade/skies'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (res,assets) for p in d.rglob('*') if p.is_file()}
dest=assets/'glove_rig';dest.mkdir(exist_ok=False)
W,H=482,498
# Independent bracer regions; preserve actual gripping fingers.
mask=Image.new('L',(W,H));d=ImageDraw.Draw(mask)
d.polygon([(205,247),(221,248),(238,256),(238,265),(228,275),(218,276),(202,269),(199,267)],fill=255)
d.polygon([(371,268),(380,262),(393,261),(402,263),(405,276),(408,281),(408,286),(387,293),(378,289),(369,282)],fill=255)
allowed=np.asarray(mask)>0
manifest={'canvas':[W,H],'source':'approved inventory glove cutouts; provisional cuff-only overlays; original fingers retained','grip_anchor':[218,296],'layers':[]}
for name in ('leather','iron','mithril','dragon','crystal_knight','red_dragon'):
    ident=name+'_gloves';source=assets/'equipment'/(ident+'.webp');im=Image.open(source).convert('RGBA');assert im.size==(192,192)
    layer=Image.new('RGBA',(W,H))
    for half,box in [(0,(198,246,42,31)),(96,(368,259,42,36))]:
        part=im.crop((half,0,half+96,192));part=part.crop(part.getchannel('A').getbbox())
        # Inventory fingers are not posed to grip the sword. Keep original fingers.
        part=part.crop((0,0,part.width,round(part.height*(.43 if name=='leather' else .58))))
        x,y,w,h=box;part=part.resize((w,h),Image.Resampling.LANCZOS);layer.alpha_composite(part,(x,y))
    a=np.array(layer);a[~allowed]=0
    assert (a[:,:,3]>128).sum()>300 and not a[~allowed,3].any()
    assert not a[277:,:250,3].any()
    path=dest/(ident+'.webp');Image.fromarray(a,'RGBA').save(path,'WEBP',lossless=True)
    manifest['layers'].append({'id':ident,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
mask.save(dest/'allowed.png')
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
assert len(manifest['layers'])==6 and all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
if len(sys.argv)>2 and sys.argv[2]=='--local-assets-only':
    print('BUILD90 LOCAL PASS: six bracer layers; original gripping fingers preserved; old asset hashes unchanged')
    sys.exit(0)
shutil.copyfile(Path(__file__).resolve().parent/'equipment90/HeroGloveRenderer.java',java/'HeroGloveRenderer.java')
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            HeroCapeRenderer.runDebugCheck(c);'
assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            HeroGloveRenderer.runDebugCheck(c);'),encoding='utf-8')
print('BUILD90 PASS: seven glove variants (cuff overlays), grip mask, original assets unchanged')
