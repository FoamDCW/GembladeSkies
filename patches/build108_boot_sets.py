"""Independent boot fitting candidates; no base clipping or production approval."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,sys,itertools,shutil
root=Path(sys.argv[1]);assets=root/'app/src/main/assets';starter=assets/'starter_draft97';W,H=482,498
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file()}
out=assets/'boot_sets108';out.mkdir(exist_ok=False)
sets=('cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon');options=('bare',)+sets
load=lambda p:Image.open(p).convert('RGBA')
base=load(starter/'base_neutral.webp');armor=load(starter/'items/cloth_armor.webp');y,x=np.indices((H,W));need=(np.array(base)[:,:,3]>20)&(y>=391)
# Minimal bounded transforms selected from a local grid search, one per shoe.
fit={'leather':((0,0,-1,0),(0,0,0,0)),'iron':((0,0,-1,0),(0,0,0,1)),'mithril':((0,0,-1,0),(0,0,0,0)),'dragon':((4,0,0,0),(0,0,-1,0)),'crystal_knight':((0,0,-2,0),(0,0,0,3)),'red_dragon':((6,0,-4,0),(0,0,2,3))}
layers={'bare':Image.new('RGBA',(W,H))};records={};original={}
def exposed(im):return int((need&(np.array(im)[:,:,3]<250)).sum())
for s in sets:
    src=starter/'items/cloth_boots.webp' if s=='cloth' else assets/'boot_rig'/(s+'_boots.webp');im=load(src);assert im.size==(W,H);original[s]=im
    if s=='cloth':new=im.copy()
    else:
        new=Image.new('RGBA',(W,H))
        for (l,r),(dw,dh,dx,dy) in zip(((0,310),(310,482)),fit[s]):
            b=im.crop((l,0,r,H)).getbbox();assert b
            b=(b[0]+l,b[1],b[2]+l,b[3]);part=im.crop(b);w,h=part.size
            if dw or dh:part=part.resize((w+dw,h+dh),Image.Resampling.LANCZOS)
            new.alpha_composite(part,(b[0]-dw//2+dx,b[1]-dh+dy))
    a=np.array(new);assert not a[:350,:,3].any();assert exposed(new)==0,s
    p=out/(s+'_boots.webp');new.save(p,'WEBP',lossless=True);layers[s]=load(p);assert np.array_equal(np.array(layers[s])[a[:,:,3]>0],a[a[:,:,3]>0])
    records[s]={'source':str(src.relative_to(assets)),'source_sha256':protected[src],'before_exposed':exposed(im),'after_exposed':exposed(new),'transforms':fit.get(s)}
frames={};pairs=0;masks={s:np.array(v)[:,:,3]>0 for s,v in layers.items()}
for ar in (False,True):
    bg=base.copy()
    if ar:bg.alpha_composite(armor)
    for s,layer in layers.items():
        im=bg.copy();im.alpha_composite(layer);frames[ar,s]=np.array(im)
    assert len({hashlib.sha256(frames[ar,s].tobytes()).hexdigest() for s in options})==8
    for a,b in itertools.product(options,repeat=2):
        delta=np.any(frames[ar,a]!=frames[ar,b],axis=2);assert not (delta&~(masks[a]|masks[b])).any() and bool(delta.any())==(a!=b);pairs+=1
assert pairs==128 and all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True);sheet=Image.new('RGB',(8*170,650),'#59616b');d=ImageDraw.Draw(sheet)
for i,s in enumerate(options):
    xx=i*170;d.text((xx+6,5),s,fill='white')
    for j,im in enumerate([original.get(s,layers[s]),layers[s],Image.fromarray(frames[False,s]),Image.fromarray(frames[True,s])]):
        crop=im.crop((185,300,440,498)).resize((164,127));sheet.paste(crop,(xx+3,24+j*155),crop);d.text((xx+6,154+j*155),('Original layer','Fitted layer','No armor','Beginner armor')[j],fill='white')
sheet.save(dest/'boot-sets.png')
report={'release_ready':False,'candidates':7,'states':16,'ordered_pairs':pairs,'before_exposed_total':sum(v['before_exposed'] for v in records.values()),'after_exposed_total':sum(v['after_exposed'] for v in records.values()),'items':records,'limitations':'lower-leg alpha fit below y=391 only; cuff overlap and bare foot anatomy still unapproved; other armor sets not tested'}
(dest/'manifest.json').write_text(json.dumps(report,indent=2));print('BUILD108 PASS',report)
if '--local' not in sys.argv:
    java=root/'app/src/main/java/com/gemblade/skies';shutil.copyfile(Path(__file__).resolve().parent/'equipment108/BootSetsRuntimeCheck.java',java/'BootSetsRuntimeCheck.java')
    p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            WeaponSetsRuntimeCheck.run(c);';assert s.count(anchor)==1;p.write_text(s.replace(anchor,anchor+'\n            BootSetsRuntimeCheck.run(c);'),encoding='utf-8')
