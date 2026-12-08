"""Build 88: provisional torso armor attachments on the approved Beginner underlayer."""
from pathlib import Path
import hashlib,json,shutil,sys
import numpy as np
from PIL import Image,ImageDraw
root=Path(sys.argv[1]);assets=root/'app/src/main/assets';res=root/'app/src/main/res';java=root/'app/src/main/java/com/gemblade/skies'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (res,assets) for p in d.rglob('*') if p.is_file()}
dest=assets/'armor_rig';dest.mkdir(exist_ok=False)
mask=Image.new('L',(482,498));draw=ImageDraw.Draw(mask)
draw.polygon([(218,155),(387,155),(387,245),(371,260),(371,300),(383,333),(249,337),(249,260),(218,246)],fill=255)
allowed=np.asarray(mask)>0
poses={'leather':(218,155,169,182),'iron':(218,155,169,182),'mithril':(218,155,169,182),'dragon':(218,155,169,182),'crystal_knight':(218,155,169,182),'red_dragon':(218,155,169,182)}
manifest={'canvas':[482,498],'source':'approved inventory torso cutouts; provisional over existing Beginner underlayer','exact_default':'cloth_armor uses unchanged base','layers':[]}
for name,(x,y,w,h) in poses.items():
    ident=name+'_armor';source=assets/'equipment'/(ident+'.webp')
    im=Image.open(source).convert('RGBA');assert im.size==(192,192)
    im=im.crop(im.getchannel('A').getbbox()).resize((w,h),Image.Resampling.LANCZOS)
    layer=Image.new('RGBA',(482,498));layer.alpha_composite(im,(x,y))
    a=np.array(layer);a[~allowed]=0
    assert a[:,:,3].any() and not a[:155,:,3].any() and not a[338:,:,3].any(),ident
    path=dest/(ident+'.webp');Image.fromarray(a,'RGBA').save(path,'WEBP',lossless=True)
    manifest['layers'].append({'id':ident,'file':path.name,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bounds':list(Image.fromarray(a[:,:,3]).getbbox())})
mask.save(dest/'allowed.png')
assert len(manifest['layers'])==6
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
if len(sys.argv)>2 and sys.argv[2]=='--local-assets-only':
    print('BUILD88 LOCAL PASS: six torso attachments and exact default; resource hashes unchanged')
    sys.exit(0)
shutil.copyfile(Path(__file__).resolve().parent/'equipment88/HeroArmorRenderer.java',java/'HeroArmorRenderer.java')
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            HeroHeadgearRenderer.runDebugCheck(c);'
assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            HeroArmorRenderer.runDebugCheck(c);'),encoding='utf-8')
print('BUILD88 PASS: six torso layers plus exact Beginner, protected-region mask, prior asset hashes unchanged')
