"""Build 103: bounded neutral draft surface refinement, not approved artwork."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,sys,hashlib,json
root=Path(sys.argv[1]); assets=root/'app/src/main/assets'; draft=assets/'starter_draft97'
names=('base_neutral','hands_grip','hands_relaxed');paths={n:draft/(n+'.webp') for n in names}
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file() and p not in paths.values()}
old={n:np.array(Image.open(p).convert('RGBA')) for n,p in paths.items()};new={n:a.copy() for n,a in old.items()}
y,x=np.indices((498,482));assert all(a.shape==(498,482,4) for a in old.values())
def spot(cx,cy,sx,sy):return np.exp(-.5*(((x-cx)/sx)**2+((y-cy)/sy)**2))
def groove(points,width=1.0):
    v=np.zeros_like(x,dtype=float)
    for (ax,ay),(bx,by) in zip(points,points[1:]):
        dx=bx-ax;dy=by-ay;t=np.clip(((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy),0,1)
        v=np.maximum(v,np.exp(-.5*((x-ax-t*dx)**2+(y-ay-t*dy)**2)/width**2)*np.sin(np.pi*(.1+.8*t)))
    return v
counts={}
for n,a in new.items():
    rgb=old[n][:,:,:3].astype(float);r,g,b=rgb.transpose(2,0,1);alpha=a[:,:,3]
    skin=(alpha>0)&(r>g+12)&(r>b+18)&(y>=171 if n=='base_neutral' else y>=265)
    light=np.zeros_like(r);shade=np.zeros_like(r)
    # Shade the cylindrical surfaces using their actual row spans, with continuous wrist/ankle light.
    regions=[(195,277,171,278),(330,410,171,285),(195,310,365,480),(310,440,365,480)] if n=='base_neutral' else [(190,240,265,325),(375,425,265,325)]
    for lo,hi,top,bot in regions:
        for yy in range(top,bot):
            ids=np.flatnonzero(skin[yy,lo:hi])+lo
            if not len(ids):continue
            left,right=ids[0],ids[-1];u=(ids-left)/max(1,right-left)
            light[yy,ids]=.75*np.exp(-((u-.34)/.32)**2);shade[yy,ids]=.55*(np.abs(u-.48)/.52)**2
    if n=='base_neutral':
        light+=.38*spot(245,428,12,27)+.40*spot(356,427,10,25)+.35*spot(247,470,12,6)+.38*spot(377,463,19,6)
        shade+=.18*spot(250,448,10,4)+.16*spot(350,444,9,5)
        # Small illustrative toe creases; remain inside the existing alpha silhouette.
        for pts in [[(230,473),(233,477)],[(238,472),(241,477)],[(246,470),(249,474)],[(381,464),(384,469)],[(389,465),(392,470)],[(397,467),(400,471)]]:shade+=.20*groove(pts,.65)
    # Warm reflected light; avoid the formerly flat dark brown hand/foot endpoints.
    lum=(.2126*r+.7152*g+.0722*b);tone=np.clip(.38+.52*(lum-65)/155+.19*light-.19*shade,0,1)
    low=np.array([112.,60.,47.]);high=np.array([253.,205.,163.]);paint=low+(high-low)*tone[...,None]
    result=rgb*.25+paint*.75;a[:,:,:3][skin]=np.clip(np.rint(result[skin]),0,255).astype(np.uint8)
    cloth=np.zeros_like(skin)
    if n=='base_neutral':
        cloth=(alpha>0)&(y>=171)&(y<376)&(b>r+5)&(g>=r-2)&~skin
        folds=groove([(267,200),(272,231),(269,257)],2.1)+groove([(330,219),(338,247),(345,272)],2.5)+groove([(262,322),(268,340),(267,359)],2)+groove([(345,315),(352,335),(357,351)],2)
        highlights=.9*spot(286,194,18,25)+.5*spot(273,329,16,19)+.4*spot(345,325,14,18)
        texture=.9*np.sin(x*2.1)*np.sin(y*2.4)
        diff=12*highlights-11*folds+texture
        a[:,:,:3][cloth]=np.clip(np.rint(rgb[cloth]+diff[cloth,None]),0,255).astype(np.uint8)
    changed=np.any(a!=old[n],axis=2);assert changed.any() and not (changed&~(skin|cloth)).any()
    assert np.array_equal(a[:,:,3],alpha) and np.array_equal(a[:,:,3],old[n][:,:,3])
    assert np.array_equal(a[:171],old[n][:171]);counts[n]=int(changed.sum())
    Image.fromarray(a,'RGBA').save(paths[n],'WEBP',lossless=True)
    re=np.array(Image.open(paths[n]).convert('RGBA'));assert np.array_equal(re[alpha>0],a[alpha>0])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in protected.items())
def render(data,pose):
    im=Image.fromarray(data['base_neutral'],'RGBA');im.alpha_composite(Image.fromarray(data['hands_'+pose],'RGBA'));return im
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);sheet=Image.new('RGB',(482*4,535),'#59616b');d=ImageDraw.Draw(sheet)
for i,(label,data,pose) in enumerate([('Before relaxed',old,'relaxed'),('After relaxed',new,'relaxed'),('Before grip',old,'grip'),('After grip',new,'grip')]):
    im=render(data,pose);sheet.paste(im,(i*482,25),im);d.text((i*482+10,7),label,fill='white')
sheet.resize((1446,401)).save(out/'neutral-surface.png')
report={'release_ready':False,'changed_pixels':counts,'alpha_unchanged':True,'head_unchanged':True,'other_assets_unchanged':True,'classification':'procedural shading and illustrative creases only; anatomical detail and premium visual acceptance still pending'}
(out/'manifest.json').write_text(json.dumps(report,indent=2));print('BUILD103 PASS',report)
