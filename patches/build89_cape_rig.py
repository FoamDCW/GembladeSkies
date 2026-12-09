"""Build 89: provisional independently swappable hanging cape layers."""
from pathlib import Path
import hashlib,json,sys,shutil
import cv2,numpy as np
from PIL import Image,ImageDraw
root=Path(sys.argv[1]);assets=root/'app/src/main/assets';res=root/'app/src/main/res';java=root/'app/src/main/java/com/gemblade/skies'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (res,assets) for p in d.rglob('*') if p.is_file()}
dest=assets/'cape_rig';dest.mkdir(exist_ok=False)
W,H=482,498
mask=Image.new('L',(W,H));d=ImageDraw.Draw(mask)
d.polygon([(0,153),(261,153),(261,169),(267,179),(280,207),(293,208),(291,239),(264,250),(254,263),(251,288),(250,310),(244,330),(239,365),(0,385)],fill=255)
d.polygon([(303,323),(340,330),(331,362),(302,362)],fill=255)
region=np.asarray(mask)>0
for name in ['body','cloth_exact']:
    source=assets/'weapon_rig'/(name+'.webp');a=np.array(Image.open(source).convert('RGBA'));assert a.shape==(H,W,4)
    r,g,b=np.moveaxis(a[:,:,:3].astype(np.int16),-1,0)
    blue=(b>r+12)&(b>g+7)
    clear=region&blue&(a[:,:,3]>0)
    fringe=(cv2.dilate(clear.astype(np.uint8),np.ones((3,3),np.uint8))>0)&region&(a[:,:,3]<220)
    clear|=fringe
    yy,xx=np.mgrid[:H,:W]
    left_edge=np.interp(yy,[153,170,190,210,230,245],[255,244,232,222,211,204])
    clear|=region&(yy>=153)&(yy<=245)&(xx<left_edge-4)
    out=a.copy();out[clear]=0
    assert clear.sum()>1000 and np.array_equal(out[~region],a[~region])
    Image.fromarray(out,'RGBA').save(dest/(name+'_no_cape.webp'),'WEBP',lossless=True)
    Image.fromarray((clear*255).astype(np.uint8)).save(dest/(name+'_removed.png'))
poses={'leather':(42,153,251,210),'iron':(42,153,251,210),'mithril':(42,151,251,212),'dragon':(37,149,256,214),'crystal_knight':(39,151,254,212),'red_dragon':(36,149,257,214)}
manifest={'canvas':[W,H],'shoulder_anchor':[293,153],'source':'approved inventory cape cutouts; hanging fabric only, neck scarf retained; provisional','layers':[]}
for name,(x,y,w,h) in poses.items():
    ident=name+'_cape';source=assets/'equipment'/(ident+'.webp');im=Image.open(source).convert('RGBA');assert im.size==(192,192)
    im=im.crop(im.getchannel('A').getbbox()).resize((w,h),Image.Resampling.LANCZOS)
    layer=Image.new('RGBA',(W,H));layer.alpha_composite(im,(x,y));a=np.asarray(layer)
    assert a[:,:,3].any() and not a[:149,:,3].any() and not a[364:,:,3].any()
    path=dest/(ident+'.webp');layer.save(path,'WEBP',lossless=True)
    manifest['layers'].append({'id':ident,'bounds':[x,y,x+w,y+h],'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
if len(sys.argv)>2 and sys.argv[2]=='--local-assets-only':
    print('BUILD89 LOCAL PASS: six cape layers; preserved previous assets')
    sys.exit(0)
shutil.copyfile(Path(__file__).resolve().parent/'equipment89/HeroCapeRenderer.java',java/'HeroCapeRenderer.java')
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            HeroArmorRenderer.runDebugCheck(c);'
assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            HeroCapeRenderer.runDebugCheck(c);'),encoding='utf-8')
print('BUILD89 PASS: cape layers, exact default and cape-free underlayers, prior assets preserved')
