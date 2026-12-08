"""Build 85: provisional weapon-only layered rendering for the approved Beginner body."""
from pathlib import Path
import hashlib,json,sys,shutil
import cv2,numpy as np
from PIL import Image,ImageDraw
root=Path(sys.argv[1]);res=root/'app/src/main/res';assets=root/'app/src/main/assets'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (res,assets) for p in d.rglob('*') if p.is_file()}
dest=assets/'weapon_rig';dest.mkdir(exist_ok=False)
source=res/'drawable-nodpi/character81_beginner_hero.webp';hero=Image.open(source).convert('RGBA');assert hero.size==(482,498)
a=np.array(hero);h,w=a.shape[:2]
def polygon(points):
    mask=Image.new('L',(w,h));ImageDraw.Draw(mask).polygon(points,fill=255);return np.array(mask)
# Manually traced visible weapon region and foreground hand.
weapon=polygon([(74,481),(77,468),(97,437),(169,332),(168,315),(170,305),(180,301),(195,306),(206,310),(226,285),(230,276),(237,274),(244,280),(244,287),(234,298),(220,318),(217,330),(217,340),(209,346),(202,340),(199,340),(150,400),(100,461),(80,479)])
hand=polygon([(208,269),(222,272),(231,279),(226,286),(225,294),(229,299),(230,306),(226,313),(218,317),(210,315),(203,310),(195,303),(195,294),(200,281)])
remove=(cv2.dilate(weapon,np.ones((5,5),np.uint8))>0)&(hand==0)
Y,X=np.mgrid[:h,:w];edge=np.interp(X,[110,140,155,175,190,205,225,245],[333,347,352,359,365,367,362,350]);inside=(Y<=edge)
remove|=(Y>=367)&(X<210)
restore=remove&inside&~((Y>=367)&(X<210))
base=a.copy()
# Restrict hidden-cape interpolation to blue cloth samples.
rr,gg,bb=np.moveaxis(a[:,:,:3].astype(np.int16),-1,0)
samples=(a[:,:,3]>240)&(bb>rr+23)&(bb>gg+10)&~remove&(hand==0)
assert samples.any()
_,labels=cv2.distanceTransformWithLabels((~samples).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
lookup=np.zeros((int(labels.max())+1,3),np.uint8);lookup[labels[samples]]=a[samples,:3]
rgb=lookup[labels];rgb=cv2.GaussianBlur(rgb,(7,7),1.7)
base[remove]=0;base[restore,:3]=rgb[restore];base[restore,3]=255
assert np.array_equal(base[:260],a[:260])
assert not base[367:,:210,3].any()
body=Image.fromarray(base,'RGBA');body.save(dest/'body.webp','WEBP',lossless=True)
fg=a.copy();fg[hand==0]=0;Image.fromarray(fg,'RGBA').save(dest/'grip.webp','WEBP',lossless=True)
landmarks={'leather':((143,29),(22,185)),'iron':((145,29),(22,185)),'mithril':((145,29),(22,185)),'dragon':((146,29),(22,185)),'crystal_knight':((144,29),(21,185)),'red_dragon':((145,29),(19,185))}
for name,(grip,tip) in landmarks.items():
    im=Image.open(assets/'equipment'/(name+'_weapon.webp')).convert('RGBA');assert im.size==(192,192)
    g=np.array(grip,dtype=float);v=np.array(tip,dtype=float)-g;target=np.array([218.,296.]);t=np.array([75.,479.])-target
    z=complex(*t)/complex(*v);mat=np.array([[z.real,-z.imag],[z.imag,z.real]])
    offset=target-mat@g;m=np.column_stack((mat,offset))
    assert np.allclose(mat@g+offset,target) and np.allclose(mat@np.array(tip)+offset,[75,479])
    raw=np.array(im).astype(np.float32)/255;raw[:,:,:3]*=raw[:,:,3:4]
    warped=cv2.warpAffine(raw,m,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
    warped[:,:,:3]/=np.maximum(warped[:,:,3:4],1e-6)
    layer=Image.fromarray(np.uint8(np.clip(warped*255+.5,0,255)),'RGBA');layer.save(dest/(name+'_weapon.webp'),'WEBP',lossless=True)
    assert layer.getchannel('A').getbbox() is not None
    assert not np.array(layer)[:250,:,3].any()
# Copy exact original encoded sprite, not an approximation.
shutil.copyfile(source,dest/'cloth_exact.webp')
manifest={'canvas':[482,498],'anchor':[218,296],'tip':[75,479],'layers':['body','weapon','grip'],'source':'approved Beginner and Build 83 inventory cutouts; cape reconstruction provisional','files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.glob('*.webp')}}
assert len(manifest['files'])==9
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
for p in dest.glob('*.webp'):
    with Image.open(p) as im:assert im.size==(482,498) and im.mode=='RGBA'
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
java=root/'app/src/main/java/com/gemblade/skies'
shutil.copyfile(Path(__file__).resolve().parent/'equipment85/HeroWeaponRenderer.java',java/'HeroWeaponRenderer.java')
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8')
anchor='            check(icons==40,"icon count");'
assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            HeroWeaponRenderer.runDebugCheck(c);'),encoding='utf-8')
print('BUILD85 PASS: 9 aligned weapon rig assets, exact default, old resources unchanged')
