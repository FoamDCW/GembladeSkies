"""Build 100: separate starter grip ownership; diagnostic artwork only."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,sys,hashlib,json
root=Path(sys.argv[1]);assets=root/'app/src/main/assets';draft=assets/'starter_draft97';W,H=482,498
items=draft/'items';paths={n:items/(n+'.webp') for n in ('cloth_weapon','cloth_gloves_grip','cloth_gloves_relaxed')}
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file() and p not in paths.values()}
old={n:np.array(Image.open(p).convert('RGBA')) for n,p in paths.items()};a={n:p.copy() for n,p in old.items()}
y,x=np.indices((H,W));w=a['cloth_weapon'];g=a['cloth_gloves_grip'];rel=a['cloth_gloves_relaxed']
def rgb(p):return p[:,:,:3].astype(np.int16).transpose(2,0,1)
def blue(p):
 r,g,b=rgb(p);return (b>r+16)&(b>g+8)&(b>35)
# Move exposed original fingertips from weapon to the gripping hand, not the metal.
r,gg,b=rgb(w);finger=(w[:,:,3]>0)&(x>=200)&(x<=231)&(y>=293)&(y<=318)&(r>gg+22)&(gg>b+7)&(r>115)
assert finger.sum()>30
# Reconstruct the hilt's concealed leather shaft in a narrow axis corridor.
# Keep the original pommel, crossguard and blade. Axis follows the approved pose.
start=np.array([203.,317.]);end=np.array([230.,282.]);vec=end-start;length=float(np.linalg.norm(vec));u=vec/length
along=(x-start[0])*u[0]+(y-start[1])*u[1];cross=(x-start[0])*(-u[1])+(y-start[1])*u[0]
shaft=(along>=1)&(along<=length-3)&(np.abs(cross)<=5.8)
# Only replace the concealed shaft and finger pixels; remove blue cape contamination.
weapon_blue=blue(w)&(w[:,:,3]>0);w[weapon_blue|finger]=0
fill=shaft&(w[:,:,3]==0)
shade=np.clip(1-np.abs(cross+1.6)/7,0,1);band=(np.cos(along*2*np.pi/6)+1)/2
for ch,(lo,hi) in enumerate(((62,141),(35,93),(25,66))):w[:,:,ch][fill]=np.rint(lo+(hi-lo)*shade[fill]*(.74+.26*band[fill])).astype(np.uint8)
w[:,:,3][fill]=255
# Clean both glove poses of trapped blue fabric; remove metal/guard fragments on grip.
r,gg,b=rgb(g);metal=(g[:,:,3]>0)&(x>=194)&(x<=213)&(y>=305)&(y<=317)&(np.abs(r-gg)<24)&(np.abs(r-b)<30)&(r>100)
clean_grip=blue(g)&(g[:,:,3]>0);clean_rel=blue(rel)&(rel[:,:,3]>0)
g[metal|clean_grip]=0;rel[clean_rel]=0
# Fingers are drawn above the handle and belong exclusively to the glove pose.
# Preserve existing grip where already opaque; copy visible fingertip art into gaps.
transfer=finger&(g[:,:,3]==0);g[transfer]=old['cloth_weapon'][transfer]
assert not np.any(blue(w)&(w[:,:,3]>0)&weapon_blue)
assert not np.any(w[finger&~fill,3]);assert np.all(g[transfer,3]>0)
changed={n:int(np.any(p!=old[n],axis=2).sum()) for n,p in a.items()}
assert all(v>0 for v in changed.values())
for n,p in a.items():Image.fromarray(p,'RGBA').save(paths[n],'WEBP',lossless=True)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
# Compare all four weapon/glove states, each composed from the neutral body.
def compose(layers,armed,gloved):
 out=Image.open(draft/'base_neutral.webp').convert('RGBA')
 out.alpha_composite(Image.open(items/'cloth_armor.webp').convert('RGBA'))
 if armed:out.alpha_composite(Image.fromarray(layers['cloth_weapon']))
 pose='grip' if armed else 'relaxed'
 out.alpha_composite(Image.fromarray(layers['cloth_gloves_'+pose]) if gloved else Image.open(draft/('hands_'+pose+'.webp')).convert('RGBA'))
 return out
sheet=Image.new('RGB',(360*4,235*2),'#59616b');d=ImageDraw.Draw(sheet);digests=set()
for row,layers in enumerate((old,a)):
 for col,(armed,gloved) in enumerate(((True,True),(True,False),(False,True),(False,False))):
  im=compose(layers,armed,gloved);digests.add((row,hashlib.sha256(im.tobytes()).hexdigest()));tile=im.crop((155,215,430,365)).resize((350,191));xp=col*360;yp=row*235;sheet.paste(tile,(xp+5,yp+30),tile);d.text((xp+5,yp+8),('Before' if row==0 else 'After')+' | '+('weapon' if armed else 'no weapon')+' / '+('gloves' if gloved else 'bare hands'),fill='white')
assert len(digests)==8
report={'release_ready':False,'changed_pixels':changed,'finger_pixels_identified':int(finger.sum()),'finger_pixels_transferred':int(transfer.sum()),'shaft_pixels_reconstructed':int(fill.sum()),'weapon_blue_pixels_removed':int(weapon_blue.sum()),'glove_metal_pixels_removed':int(metal.sum()),'protected_asset_hashes_unchanged':True,'classification':'draft ownership correction; concealed shaft approximated, hand anatomy and final art unapproved'}
if len(sys.argv)>2:
 dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True);sheet.save(dest/'hand-separation.png');(dest/'manifest.json').write_text(json.dumps(report,indent=2))
print('BUILD100 PASS',report)
