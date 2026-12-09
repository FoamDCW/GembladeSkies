"""Independent sword candidates on the neutral draft, not final art."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np, hashlib, json, sys, itertools, shutil
root=Path(sys.argv[1]);assets=root/'app/src/main/assets';starter=assets/'starter_draft97'; W,H=482,498
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file()}
out=assets/'weapon_sets107';out.mkdir(exist_ok=False)
sets=('cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon'); options=('bare',)+sets
load=lambda p:Image.open(p).convert('RGBA')
base=load(starter/'base_neutral.webp');base.alpha_composite(load(starter/'items/cloth_armor.webp'))
weapons={'bare':Image.new('RGBA',(W,H))}; hands={}; records={}
y,x=np.indices((H,W)); corridor=(y>=287)&(y<=306)&(abs(x-(203+(317-y)*27/35))<=4)
for s in sets:
    src=starter/'items/cloth_weapon.webp' if s=='cloth' else assets/'weapon_rig'/(s+'_weapon.webp')
    im=load(src);a=np.array(im);assert im.size==(W,H) and im.getbbox()
    assert not a[:250,:,3].any() and not a[:,255:,3].any()
    assert (corridor&(a[:,:,3]>100)).sum()>20
    dest=out/(s+'_weapon.webp');shutil.copyfile(src,dest);weapons[s]=load(dest)
    records[s]={'source':str(src.relative_to(assets)),'sha256':protected[src],'bounds':im.getbbox(),'handle_samples':int((corridor&(a[:,:,3]>100)).sum())}
for s in options:
    for armed in (False,True):
        pose='grip' if armed else 'relaxed';p=starter/('hands_'+pose+'.webp') if s=='bare' else assets/('grip_gloves106' if armed else 'relaxed_gloves105')/(s+'_gloves_'+pose+'.webp')
        hands[s,armed]=load(p)
wm={s:np.array(im)[:,:,3]>0 for s,im in weapons.items()};hm={k:np.array(im)[:,:,3]>0 for k,im in hands.items()}
frames={}; contacts=[]
for g,w in itertools.product(options,repeat=2):
    armed=w!='bare';im=base.copy();im.alpha_composite(weapons[w]);im.alpha_composite(hands[g,armed]);frames[g,w]=np.array(im)
    if armed:
        region=corridor&(np.array(weapons[w])[:,:,3]>100);covered=int((region&(np.array(hands[g,True])[:,:,3]>=128)).sum());total=int(region.sum());contacts.append({'glove':g,'weapon':w,'covered':covered,'samples':total,'fraction':round(covered/total,4)})
assert len({hashlib.sha256(a.tobytes()).hexdigest() for a in frames.values()})==64
pairs=0
for g in options:
    for a,b in itertools.product(options,repeat=2):
        allowed=wm[a]|wm[b]
        if (a=='bare')!=(b=='bare'):allowed=allowed|hm[g,True]|hm[g,False]
        delta=np.any(frames[g,a]!=frames[g,b],axis=2);assert not (delta&~allowed).any() and bool(delta.any())==(a!=b);pairs+=1
assert pairs==512 and all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
sheet=Image.new('RGB',(8*152+96,8*126+28),'#59616b');d=ImageDraw.Draw(sheet)
for i,g in enumerate(options):
    d.text((5,28+i*126+50),g,fill='white')
    for j,w in enumerate(options):
        if i==0:d.text((96+j*152+5,7),w,fill='white')
        tile=Image.fromarray(frames[g,w],'RGBA').crop((65,235,253,489)).resize((89,120));sheet.paste(tile,(96+j*152+30,28+i*126),tile)
sheet.save(dest/'weapon-glove-matrix.png')
report={'release_ready':False,'weapon_candidates':7,'states':64,'ordered_weapon_comparisons':pairs,'contact_samples':contacts,'items':records,'limitations':'static two-dimensional sword and glove fitting; contact sample is diagnostic, not proof of grip or final anatomy; no other slots certified'}
(dest/'manifest.json').write_text(json.dumps(report,indent=2));print('BUILD107 PASS',pairs,'contact min/max',min(c['fraction'] for c in contacts),max(c['fraction'] for c in contacts),'below 0.6',sum(c['fraction']<.6 for c in contacts))
if '--local' not in sys.argv:
    java=root/'app/src/main/java/com/gemblade/skies';shutil.copyfile(Path(__file__).resolve().parent/'equipment107/WeaponSetsRuntimeCheck.java',java/'WeaponSetsRuntimeCheck.java')
    p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            GripSetsRuntimeCheck.run(c);';assert s.count(anchor)==1;p.write_text(s.replace(anchor,anchor+'\n            WeaponSetsRuntimeCheck.run(c);'),encoding='utf-8')
