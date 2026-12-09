"""Independent starter fitting draft. Never installs approved replacement artwork."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np, sys, json, hashlib, shutil, itertools
from collections import deque
root=Path(sys.argv[1]); a=root/'app/src/main/assets'; res=root/'app/src/main/res'; W,H=482,498
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (a,res) for p in d.rglob('*') if p.is_file()}
out=a/'starter_draft97';out.mkdir(exist_ok=False);(out/'items').mkdir()
for n in ('base_neutral','hands_grip','hands_relaxed'):shutil.copyfile(a/'neutral_draft96'/(n+'.webp'),out/(n+'.webp'))
def clean(im,minimum=60):
    p=np.array(im); mask=p[:,:,3]>0; seen=np.zeros_like(mask); keep=np.zeros_like(mask)
    for y,x in zip(*np.nonzero(mask)):
        if seen[y,x]:continue
        queue=deque([(y,x)]);seen[y,x]=True; comp=[]
        while queue:
            yy,xx=queue.popleft();comp.append((yy,xx))
            for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
                ny,nx=yy+dy,xx+dx
                if 0<=ny<H and 0<=nx<W and mask[ny,nx] and not seen[ny,nx]:seen[ny,nx]=True;queue.append((ny,nx))
        if len(comp)>=minimum:
            cy,cx=zip(*comp);keep[cy,cx]=True
    p[~keep]=0;return Image.fromarray(p),int(mask.sum()-keep.sum())
images={};removed={}
for n in ('cape','armor','boots','weapon','gloves'):
    im=Image.open(a/'starter_partition95'/(n+'.png')).convert('RGBA'); im,removed[n]=clean(im)
    key='cloth_'+n+('_grip' if n=='gloves' else '');images[key]=im
# Split cape into back cloth and front scarf without duplicating visible pixels.
# Both pieces belong to the SAME selected cape item.
cape=np.array(images['cloth_cape']);front=np.zeros_like(cape); yy,xx=np.indices((H,W)); m=(yy>=140)&(yy<=201)&(xx>=248);front[m]=cape[m];cape[m]=0
images['cloth_cape']=Image.fromarray(cape);images['cloth_cape_front']=Image.fromarray(front)
# Relaxed glove is a separate rough pose: retain upper cuffs, use neutral relaxed hand geometry
# with a leather material palette. Do not reuse the closed gripping hand for relaxed mode.
p=np.array(Image.open(out/'hands_relaxed.webp').convert('RGBA'));rgb=p[:,:,:3].astype(np.int32);lum=(54*rgb[:,:,0]+183*rgb[:,:,1]+19*rgb[:,:,2])//256
p[:,:,:3]=np.stack([lum*65//100,lum*43//100,lum*32//100],axis=-1).astype(np.uint8)
cuff=np.array(images['cloth_gloves_grip']);cuff[284:,:,:]=0
relax=Image.fromarray(p);relax.alpha_composite(Image.fromarray(cuff));images['cloth_gloves_relaxed']=relax
for key,im in images.items():
    assert im.size==(W,H) and im.getbbox();im.save(out/'items'/(key+'.webp'),'WEBP',lossless=True)
base=Image.open(out/'base_neutral.webp').convert('RGBA');slots=('cape','armor','boots','weapon','gloves')
def render(selected):
    result=Image.new('RGBA',(W,H))
    if 'cape' in selected:result.alpha_composite(images['cloth_cape'])
    result.alpha_composite(base)
    for n in ('armor','boots','weapon'):
        if n in selected:result.alpha_composite(images['cloth_'+n])
    if 'cape' in selected:result.alpha_composite(images['cloth_cape_front'])
    pose='grip' if 'weapon' in selected else 'relaxed'
    result.alpha_composite(images['cloth_gloves_'+pose] if 'gloves' in selected else Image.open(out/('hands_'+pose+'.webp')).convert('RGBA'))
    return result
allslots=set(slots); digests=set()
for flags in itertools.product((False,True),repeat=5):
    selected={s for s,f in zip(slots,flags) if f};r=render(selected);digests.add(hashlib.sha256(r.tobytes()).hexdigest());assert r.getbbox()
assert len(digests)==32
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
(out/'manifest.json').write_text(json.dumps({'release_ready':False,'draft_paths':10,'subset_tests':32,'removed_small_component_pixels':removed,'limitations':'visible starter cutouts only; concealed clothing, occluded cape holes, fit, materials and hand artwork incomplete; not approved'},indent=2))
print('BUILD97 LOCAL PASS: 32 distinct subsets; original assets unchanged;',removed)
if len(sys.argv)>2:
    sheet=Image.new('RGB',(W*4,535*2),'#59616b');d=ImageDraw.Draw(sheet)
    cases=[('Original',Image.open(a/'weapon_rig/cloth_exact.webp').convert('RGBA')),('Draft full',render(allslots))]+[('Remove '+n,render(allslots-{n})) for n in slots]+[('All removed',render(set()))]
    for i,(label,im) in enumerate(cases):
        x=i%4*W;y=i//4*535;sheet.paste(im,(x,y+25),im);d.text((x+10,y+5),label,fill='white')
    sheet.resize((1446,803)).save(sys.argv[2])
if '--local' not in sys.argv:
    java=root/'app/src/main/java/com/gemblade/skies';shutil.copyfile(Path(__file__).resolve().parent/'equipment97/StarterDraftRuntimeCheck.java',java/'StarterDraftRuntimeCheck.java')
    p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            NeutralDraftRuntimeCheck.run(c);';assert s.count(anchor)==1
    p.write_text(s.replace(anchor,anchor+'\n            StarterDraftRuntimeCheck.run(c);'),encoding='utf-8')
