"""Build 99: refine the independent Beginner armor draft, not approved art."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,sys
root=Path(sys.argv[1]); assets=root/'app/src/main/assets'; draft=assets/'starter_draft97'; W,H=482,498
path=draft/'items/cloth_armor.webp'; original=Image.open(path).convert('RGBA'); old=np.array(original); a=old.copy()
ref=np.array(Image.open(assets/'weapon_rig/cloth_exact.webp').convert('RGBA')); assert old.shape==ref.shape==(H,W,4)
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file() and p!=path}
def polygon(points):
    m=Image.new('L',(W,H));ImageDraw.Draw(m).polygon(points,fill=255);return np.array(m)>0
# Blue cloth on left is hanging cape, not tunic. Keep the side seam and bag.
y,x=np.indices((H,W)); r,g,b=old[:,:,:3].astype(np.int16).transpose(2,0,1)
trim=(y>=240)&(y<=326)&(x<np.interp(y,[240,245,252,260,267,280,295,305,316,326],[264,269,270,264,258,254,254,251,246,244]))
blue=(b>r+12)&(b>g+3)
foreign=(old[:,:,3]>0)&((trim&blue)|((y>=384))|((x>=372)&(y>=376)&(b>g+3))|((x>=365)&(y>=244)&(y<280)))
a[foreign]=0
# Restore visible original trousers that the initial ownership trace omitted.
# Limit to dark brown cloth in the central seam; never restore blue cape.
r,g,b=ref[:,:,:3].astype(np.int16).transpose(2,0,1)
trouser=polygon([(295,306),(320,306),(331,322),(327,338),(322,354),(310,355),(303,342),(297,331)])
restore=trouser&(a[:,:,3]==0)&(ref[:,:,3]>0)&(r>=g+3)&(r>=b+8)&(g>=b-3)
a[restore]=ref[restore]
# The original scarf hides the neckline. Draw only missing pixels in the
# independent shirt/vest region. Use existing garment colors as boundary seeds.
neck=polygon([(263,173),(276,166),(285,170),(294,179),(306,184),(320,181),(333,170),(343,173),(350,182),(355,199),(349,204),(279,204),(263,194)])
missing=neck&(a[:,:,3]==0)
# Keep each material separate: cream center, blue vest, brown shoulder.
cream=polygon([(294,172),(304,180),(319,177),(331,167),(337,205),(302,205)])
shoulder=polygon([(260,169),(278,166),(289,174),(284,191),(272,200),(258,194)])|polygon([(335,168),(344,170),(355,185),(359,202),(348,204)])
labels=np.zeros((H,W),dtype=np.uint8);labels[cream]=1;labels[shoulder]=2
rr,gg,bb=a[:,:,:3].astype(np.int16).transpose(2,0,1)
known=(a[:,:,3]>220)&polygon([(235,163),(360,163),(360,221),(235,221)])
labels[known&((rr>bb+24)&(gg>bb+9)&(rr>125))]=1
labels[known&((rr>gg+13)&(rr>bb+12)&(rr<=180))]=2
labels[known&((bb>rr+8)&(bb>gg+3))]=0
v=a[158:222,250:362,:3].astype(np.float32);m=missing[158:222,250:362];k=known[158:222,250:362];lab=labels[158:222,250:362]
for i,pal in enumerate(([45,65,132],[196,163,133],[121,77,55])):v[m&(lab==i)]=pal
active=m|k
for _ in range(240):
    val=np.pad(v,((1,1),(1,1),(0,0)),mode='edge');act=np.pad(active,1);ll=np.pad(lab,1,constant_values=255)
    neighbors=[(val[:-2,1:-1],act[:-2,1:-1],ll[:-2,1:-1]),(val[2:,1:-1],act[2:,1:-1],ll[2:,1:-1]),(val[1:-1,:-2],act[1:-1,:-2],ll[1:-1,:-2]),(val[1:-1,2:],act[1:-1,2:],ll[1:-1,2:])]
    masks=[valid&(l==lab) for _,valid,l in neighbors];counts=sum(q.astype(np.int16) for q in masks);sums=sum(p*q[...,None] for (p,_,_),q in zip(neighbors,masks))
    vv=sums/np.maximum(counts[...,None],1);v[m&(counts>0)]=vv[m&(counts>0)]
block=a[158:222,250:362];block[m,:3]=np.clip(np.rint(v[m]),0,255).astype(np.uint8);block[m,3]=255
changed=foreign|restore|missing
assert foreign.sum()>100 and missing.sum()>100 and restore.sum()>0
assert np.array_equal(a[~changed],old[~changed]);assert not a[foreign&~(restore|missing),3].any();assert a[missing,3].min()==255
new=Image.fromarray(a,'RGBA');new.save(path,'WEBP',lossless=True)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in protected.items())
def compose(armor,cape):
    out=Image.new('RGBA',(W,H))
    if cape:out.alpha_composite(Image.open(draft/'items/cloth_cape.webp').convert('RGBA'))
    out.alpha_composite(Image.open(draft/'base_neutral.webp').convert('RGBA'))
    if armor is not None:out.alpha_composite(armor)
    out.alpha_composite(Image.open(draft/'items/cloth_boots.webp').convert('RGBA'))
    if cape:out.alpha_composite(Image.open(draft/'items/cloth_cape_front.webp').convert('RGBA'))
    out.alpha_composite(Image.open(draft/'items/cloth_gloves_relaxed.webp').convert('RGBA'))
    return out
sheet=Image.new('RGB',(W*3,535*2),'#59616b');d=ImageDraw.Draw(sheet)
for i,(label,im) in enumerate([('Original armor draft',original),('Refined armor draft',new),('Before - cape removed',compose(original,False)),('After - cape removed',compose(new,False)),('Armor removed - cape retained',compose(None,True)),('After - cape retained',compose(new,True))]):
    xp=i%3*W;yp=i//3*535;sheet.paste(im,(xp,yp+25),im);d.text((xp+10,yp+6),label,fill='white')
report={'release_ready':False,'changed_asset':str(path.relative_to(assets)),'removed_foreign_pixels':int(foreign.sum()),'restored_original_pixels':int(restore.sum()),'reconstructed_neckline_pixels':int(missing.sum()),'protected_pixels_unchanged':True,'classification':'draft concealed neckline reconstruction and conservative cape trim; edge and fit remain unapproved'}
if len(sys.argv)>2:
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);sheet.resize((1205,892)).save(out/'armor-completion.png');(out/'manifest.json').write_text(json.dumps(report,indent=2))
print('BUILD99 PASS',report)
