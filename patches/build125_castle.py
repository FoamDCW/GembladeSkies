"""Replace broad upper-right sky overlap with a narrow detail seam from independent source paintings."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,cv2,hashlib,json,sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
prior=art/'character124_environment.webp';sky=art/'game_loading_sky.webp';arch=art/'character71_environment.webp'
load=lambda p:Image.open(p).convert('RGB')
im=load(prior);original=np.array(im);src=np.array(load(sky));side=np.array(load(arch).crop((0,0,864,732)).resize((864,668),Image.Resampling.LANCZOS)).astype(float)
assert im.size==(864,1536) and src.shape==(1536,864,3)
Y,X=np.mgrid[:732,:864].astype(np.float32)
# Keep original central sky registration, but never mirror a castle tower at the right border.
base=cv2.resize(cv2.remap(src,(X+70)/.94,(Y+12)/.94,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),(864,668),interpolation=cv2.INTER_AREA).astype(float)
h=348;xs=np.arange(690,743);difference=np.mean(abs(base-side),axis=2)
def gradient(v):return np.mean(abs(np.diff(v,axis=1,prepend=v[:,:1])),axis=2)+np.mean(abs(np.diff(v,axis=0,prepend=v[:1])),axis=2)
cost=cv2.GaussianBlur(difference,(5,5),0)+1.3*(gradient(base)+gradient(side))
prev=cost[0,xs]+abs(xs-708)*1.5;links=[]
for y in range(1,h):
    scores=np.full((7,len(xs)),1e12)
    for i,k in enumerate(range(-3,4)):
        if k<0:scores[i,:k]=prev[-k:]+abs(k)*4
        elif k>0:scores[i,k:]=prev[:-k]+abs(k)*4
        else:scores[i]=prev
    j=np.argmin(scores,axis=0);prev=scores[j,np.arange(len(xs))]+cost[y,xs]+abs(xs-np.interp(y,[0,60,120,280,347],[707,731,735,735,725]))*.6;links.append(j-3)
j=int(np.argmin(prev));path=[xs[j]]
for link in reversed(links):
    j-=int(link[j]);assert 0<=j<len(xs);path.append(xs[j])
path=cv2.GaussianBlur(np.array(path[::-1],dtype=float)[:,None],(1,11),0)[:,0]
y,x=np.mgrid[:h,:864]
def smooth(z):
    z=np.clip(z,0,1);return z*z*(3-2*z)
# High-frequency architecture comes from a single painting outside an 8px seam.
# A wider low-frequency color transition softens the sky seam without broad double edges.
mix=smooth((x-path[:,None]+4)/8);mix=np.where(x>=742,1,mix)
wide=smooth((x-path[:,None]+18)/36);al=cv2.GaussianBlur(base,(0,0),8);bl=cv2.GaussianBlur(side,(0,0),8)
blend=(base[:h]-al[:h])*(1-mix[:,:,None])+(side[:h]-bl[:h])*mix[:,:,None]+al[:h]*(1-wide[:,:,None])+bl[:h]*wide[:,:,None]
weight=smooth((x-680)/10)*(1-smooth((x-803)/12))*(1-smooth((y-310)/38))
new=original.copy();new[:h]=np.round(original[:h]*(1-weight[:,:,None])+np.clip(blend,0,255)*weight[:,:,None]).astype(np.uint8)
changed=np.any(new!=original,axis=2);assert changed.any() and not changed[h:].any() and not changed[:,:681].any() and not changed[:,815:].any()
assert np.all(mix[:,742:]==1) and np.all((path>=690)&(path<=742))
image=Image.fromarray(new,'RGB');dest=art/'character125_environment.webp';image.save(dest,'WEBP',lossless=True,method=4);assert np.array_equal(np.array(load(dest)),new)
def edit(p,a,b):
    s=p.read_text();assert s.count(a)==1,(p.name,a);p.write_text(s.replace(a,b))
p=java/'CharacterCreation.java';edit(p,'R.drawable.character124_environment,o','R.drawable.character125_environment,o')
anchor='            android.util.Log.i("GembladeCharacterArt","fidelity124 single_source_floor=true exposed_floor_no_blend=true upper_scene_unchanged=true");'
edit(p,anchor,anchor+'\n            android.util.Log.i("GembladeCharacterArt","fidelity125 narrow_castle_seam=true no_mirrored_detail=true lower_scene_unchanged=true");')
p=root/'tools/emulator_check.py';anchor='    # Verify the timed blink returns to the intact open-eye sprite.'
edit(p,anchor,"    assert b'fidelity125 narrow_castle_seam=true no_mirrored_detail=true lower_scene_unchanged=true' in creation_art,'Missing castle seam correction'\n"+anchor)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
sheet=Image.new('RGB',(568,446),'#122b55');d=ImageDraw.Draw(sheet)
for i,scene in enumerate((im,image)):
    d.text((i*284+8,5),('Build124','Build125')[i],fill='white');sheet.paste(scene.crop((580,0,864,420)),(i*284,26))
sheet.save(out/'castle-seam-review.png')
(out/'manifest.json').write_text(json.dumps({'source_sha256':{p.name:old[p] for p in (prior,sky,arch)},'changed_pixels':int(changed.sum()),'unchanged_rows':'348..1535','seam_x_range':[float(path.min()),float(path.max())],'detail_seam_width_px':8,'original_resources_unchanged':True,'runtime_verified':False,'limitations':'partial upper-right compositing repair; visible seam and secondary tower truncation may remain; not a newly painted reference scene'},indent=2))
print('BUILD125 PASS changed_pixels',int(changed.sum()))
