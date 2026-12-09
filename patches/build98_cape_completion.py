"""Build 98: reconstruct missing Beginner cape material in diagnostic rig only."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np, hashlib, json, sys
root=Path(sys.argv[1]);assets=root/'app/src/main/assets'; draft=assets/'starter_draft97'; W,H=482,498
src=draft/'items/cloth_cape.webp'; original=Image.open(src).convert('RGBA'); a=np.array(original); assert original.size==(W,H)
# Protect all original game assets; only change the unapproved Build 97 cape.
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file() and p!=src}
# Trace the concealed trailing hem, behind the sword/arm/torso. Do not bridge
# the legitimate open notch at the left edge of the draped fabric.
mask=Image.new('L',(W*4,H*4)); d=ImageDraw.Draw(mask)
outline=[(150,337),(166,349),(182,354),(200,360),(217,365),(232,370),(251,369),(266,360),(281,343),(294,320),(295,286),(281,249),(261,222),(249,200),(233,196),(216,221),(204,239),(191,263),(182,282),(166,304),(154,320)]
d.polygon([(x*4,y*4) for x,y in outline],fill=255)
fill_alpha=np.asarray(mask.resize((W,H),Image.Resampling.LANCZOS)).copy();fill_alpha[fill_alpha<4]=0
# Remove traced foreign pixels along the old arm/pants boundary (not fabric).
y,x=np.indices((H,W)); r,g,b=a[:,:,:3].astype(np.int16).transpose(2,0,1)
foreign=(a[:,:,3]>0)&(((x>=195)&(y>=200)&(y<=375)&(r>b+8)&(r>g+3))|((x>=300)&(y>=300)))
a[foreign]=0
# Harmonically extend existing blue folds into the concealed region. Fixed
# original fabric colors are boundary samples; solve only newly drawn pixels.
missing=(fill_alpha>0)&(a[:,:,3]==0)
assert missing.sum()>1500 and not missing[:190].any() and not missing[:, :140].any()
known=(a[:,:,3]>220)&(b>r+12)&(b>g+3)&~foreign
# crop computation to the traced portion with a boundary margin
ys,xs=np.nonzero(missing); y0,y1=max(0,ys.min()-10),min(H,ys.max()+11);x0,x1=max(0,xs.min()-10),min(W,xs.max()+11)
s=(slice(y0,y1),slice(x0,x1)); m=missing[s]; k=known[s]; v=a[s][:,:,:3].astype(np.float32); v[~k]=[40,58,133]
# Diffusion with no-flux boundaries outside the fabric avoids dark halos.
active=m|k
for _ in range(700):
    val=np.pad(v,((1,1),(1,1),(0,0)),mode='edge'); act=np.pad(active,1,mode='constant')
    neighbors=[(val[:-2,1:-1],act[:-2,1:-1]),(val[2:,1:-1],act[2:,1:-1]),(val[1:-1,:-2],act[1:-1,:-2]),(val[1:-1,2:],act[1:-1,2:])]
    sums=sum(p*q[...,None] for p,q in neighbors); counts=sum(q.astype(np.int16) for _,q in neighbors)
    new=sums/np.maximum(counts[...,None],1); v[m & (counts>0)]=new[m & (counts>0)]
new=a.copy();new[s][m,:3]=np.clip(np.rint(v[m]),0,255).astype(np.uint8);new[:,:,3][missing]=fill_alpha[missing]
assert np.array_equal(new[~(missing|foreign)],np.asarray(original)[~(missing|foreign)])
assert not np.any(new[:,:,3][missing]==0)
assert not np.any(new[:,:,3][(x<140)&(np.asarray(original)[:,:,3]==0)])
completed=Image.fromarray(new,'RGBA');completed.save(src,'WEBP',lossless=True)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in protected.items())
# Compare independent cape and actual starter draft with sword/glove absent.
def compose(cape,armed):
    im=Image.new('RGBA',(W,H));im.alpha_composite(cape)
    im.alpha_composite(Image.open(draft/'base_neutral.webp').convert('RGBA'))
    for n in ('armor','boots')+ (('weapon',) if armed else ()):
        im.alpha_composite(Image.open(draft/'items'/('cloth_'+n+'.webp')).convert('RGBA'))
    im.alpha_composite(Image.open(draft/'items/cloth_cape_front.webp').convert('RGBA'))
    im.alpha_composite(Image.open(draft/('hands_grip.webp' if armed else 'hands_relaxed.webp')).convert('RGBA'))
    return im
sheet=Image.new('RGB',(W*3,535*2),'#59616b');d=ImageDraw.Draw(sheet)
for i,(label,im) in enumerate([('Old isolated cape',original),('Completed cape draft',completed),('Added region (diagnostic)',Image.fromarray(np.dstack([np.full((H,W),245,np.uint8),np.full((H,W),185,np.uint8),np.zeros((H,W),np.uint8),missing.astype(np.uint8)*255]))),('Before - unarmed',compose(original,False)),('After - unarmed',compose(completed,False)),('After - armed',compose(completed,True))]):
    x0=i%3*W;y0=i//3*535;sheet.paste(im,(x0,y0+25),im);d.text((x0+10,y0+6),label,fill='white')
report={'release_ready':False,'changed_asset':str(src.relative_to(assets)),'filled_pixels':int(missing.sum()),'removed_foreign_pixels':int(foreign.sum()),'preserved_existing_pixels':True,'classification':'hand-traced concealed fabric approximation; not approved artwork; no other slot changes'}
if len(sys.argv)>2:
    dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True);sheet.resize((1205,892)).save(dest/'cape-completion.png');(dest/'manifest.json').write_text(json.dumps(report,indent=2))
print('BUILD98 PASS',report)
