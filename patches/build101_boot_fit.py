"""Build 101 diagnostic only: transfer upper cuff contamination and fit neutral lower legs."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,sys
root=Path(sys.argv[1]); assets=root/'app/src/main/assets'; draft=assets/'starter_draft97'; W,H=482,498
paths={n:draft/p for n,p in {'base':'base_neutral.webp','armor':'items/cloth_armor.webp','boots':'items/cloth_boots.webp'}.items()}
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file() and p not in paths.values()}
old={n:np.array(Image.open(p).convert('RGBA')) for n,p in paths.items()}; a={n:v.copy() for n,v in old.items()}; y,x=np.indices((H,W))
# Trace only the cloth fringe above the gold boot rim; keep the leather rim itself.
left=np.interp(x,[220,235,242,255,265,280,295],[373,376,377,381,383,385,385]);right=np.interp(x,[315,330,340,352,363,375,389],[380,380,382,384,383,380,376])
fringe=(a['boots'][:,:,3]>0)&(y<np.where(x<300,left,right))
transfer=fringe&(a['armor'][:,:,3]==0)
a['armor'][transfer]=a['boots'][transfer];a['boots'][fringe]=0
# Refit neutral geometry once, independent of equipped state.
base=a['base']; original=old['base']
# Hand-traced smooth anatomy spans rather than clipping the leg against each
# row of the boot texture (which would create jagged, unnatural bare feet).
curves=[(195,310,490,[(365,245,298),(375,244,293),(390,242,281),(405,242,271),(420,240,265),(435,236,261),(450,230,257),(460,225,257),(470,221,257),(475,222,254),(479,232,247)]),(310,440,484,[(365,323,374),(375,325,373),(390,331,369),(405,338,365),(420,344,363),(435,347,368),(445,346,376),(455,344,388),(465,344,400),(470,348,406),(473,356,406)])]
for lo,hi,source_end,points in curves:
    top=365;bottom=points[-1][0];base[top:,lo:hi]=0
    for yy in range(top,bottom+1):
        sy=round(np.interp(yy,[top,bottom],[top,source_end]));row=original[sy,lo:hi];nz=np.flatnonzero(row[:,3]>0)
        if not len(nz):continue
        sl,sr=int(nz[0])+lo,int(nz[-1])+lo
        blend=float(np.clip((yy-top)/9,0,1))
        tl=round(sl+(np.interp(yy,[p[0] for p in points],[p[1] for p in points])-sl)*blend)
        tr=round(sr+(np.interp(yy,[p[0] for p in points],[p[2] for p in points])-sr)*blend)
        if tr<tl:continue
        strip=Image.fromarray(original[sy:sy+1,sl:sr+1],'RGBA').resize((tr-tl+1,1),Image.Resampling.BILINEAR)
        base[yy,tl:tr+1]=np.array(strip)[0]
# All unaffected original pixels and unrelated assets remain identical.
assert fringe.sum()>0 and transfer.sum()>0 and not a['boots'][fringe,3].any()
assert np.array_equal(base[:365],original[:365]);assert np.array_equal(a['armor'][~transfer],old['armor'][~transfer]);assert np.array_equal(a['boots'][~fringe],old['boots'][~fringe])
def exposed(b,boot):return int(((b[:,:,3]>20)&(boot[:,:,3]<250)&(y>=391)).sum())
before=exposed(old['base'],old['boots']);after=exposed(base,a['boots']);assert before>0 and after==0
for n,p in paths.items():Image.fromarray(a[n],'RGBA').save(p,'WEBP',lossless=True)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
def render(layers,armor,boots):
    im=Image.fromarray(layers['base'],'RGBA')
    if armor:im.alpha_composite(Image.fromarray(layers['armor'],'RGBA'))
    if boots:im.alpha_composite(Image.fromarray(layers['boots'],'RGBA'))
    return im
sheet=Image.new('RGB',(1200,560),'#59616b');d=ImageDraw.Draw(sheet)
for i,layers in enumerate((old,a)):
    for j,(ar,bo) in enumerate(((True,True),(False,True),(True,False),(False,False))):
        im=render(layers,ar,bo).crop((190,300,440,498)).resize((300,238));xp=j*300;yp=i*280;sheet.paste(im,(xp,yp+24),im);d.text((xp+5,yp+5),('Before' if i==0 else 'After')+' | armor '+('on' if ar else 'off')+' / boots '+('on' if bo else 'off'),fill='white')
report={'release_ready':False,'fringe_pixels_removed':int(fringe.sum()),'trouser_pixels_transferred':int(transfer.sum()),'exposed_lower_leg_pixels_before':before,'exposed_lower_leg_pixels_after':after,'protected_hashes_unchanged':True,'classification':'static neutral geometry fit and traced trouser ownership; foot anatomy, toes, cuff interior, all-set fit and visual approval pending'}
if len(sys.argv)>2:
    dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True);sheet.save(dest/'boot-fit.png');(dest/'manifest.json').write_text(json.dumps(report,indent=2))
print('BUILD101 PASS',report)
