"""Independent headgear fitting candidates, diagnostic only."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,sys,itertools,shutil
root=Path(sys.argv[1]);assets=root/'app/src/main/assets';starter=assets/'starter_draft97';W,H=482,498
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file()}
out=assets/'headgear_sets109';out.mkdir(exist_ok=False)
sets=('iron','mithril','dragon','crystal_knight','red_dragon');options=('bare',)+sets
load=lambda p:Image.open(p).convert('RGBA')
base=load(starter/'base_neutral.webp');armor=load(starter/'items/cloth_armor.webp');hands=load(starter/'hands_relaxed.webp');layers={'bare':Image.new('RGBA',(W,H))};records={}
for s in sets:
    src=assets/'headgear_rig'/(s+'_headgear.webp');prior=load(src);assert prior.size==(W,H)
    icon=assets/'equipment'/(s+'_headgear.webp');original=load(icon);assert original.size==(192,192)
    im=prior.copy()
    if s=='red_dragon':
        piece=original.crop(original.getbbox());piece=piece.resize((135,109),Image.Resampling.LANCZOS)
        im=Image.new('RGBA',(W,H));im.alpha_composite(piece,(232,4))
    a=np.array(im);assert not a[:4,:,3].any() and not a[114:,:,3].any() and not a[:,:220,3].any() and not a[:,380:,3].any()
    dest=out/(s+'_headgear.webp');im.save(dest,'WEBP',lossless=True);layers[s]=load(dest);assert np.array_equal(np.array(layers[s])[a[:,:,3]>0],a[a[:,:,3]>0])
    records[s]={'source':str((icon if s=='red_dragon' else src).relative_to(assets)),'source_sha256':protected[icon if s=='red_dragon' else src],'before_bounds':prior.getbbox(),'after_bounds':im.getbbox(),'before_top_edge_pixels':int((np.array(prior)[0,:,3]>0).sum()),'after_top_edge_pixels':int((a[0,:,3]>0).sum())}
frames={};pairs=0;masks={s:np.array(v)[:,:,3]>0 for s,v in layers.items()}
for ar in (False,True):
    bg=base.copy()
    if ar:bg.alpha_composite(armor)
    for s,layer in layers.items():
        im=bg.copy();im.alpha_composite(layer);im.alpha_composite(hands);frames[ar,s]=np.array(im)
    assert len({hashlib.sha256(frames[ar,s].tobytes()).hexdigest() for s in options})==6
    for a,b in itertools.product(options,repeat=2):
        delta=np.any(frames[ar,a]!=frames[ar,b],axis=2);assert not (delta&~(masks[a]|masks[b])).any() and bool(delta.any())==(a!=b);assert not delta[114:].any();pairs+=1
assert pairs==72 and all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True);sheet=Image.new('RGB',(6*240,470),'#59616b');d=ImageDraw.Draw(sheet)
for i,s in enumerate(options):
    xx=i*240;d.text((xx+8,6),s,fill='white')
    for j,im in enumerate([layers[s],Image.fromarray(frames[True,s])]):
        crop=im.crop((175,0,415,200));sheet.paste(crop,(xx,27+j*220),crop);d.text((xx+8,230+j*220),('Independent layer','On neutral head + armor')[j],fill='white')
sheet.save(dest/'headgear-sets.png')
report={'release_ready':False,'candidates':5,'states':12,'ordered_pairs':pairs,'items':records,'original_hashes_unchanged':True,'limitations':'static front ornaments; hair occlusion and headgear perspective not visually certified; other armor sets not tested'}
(dest/'manifest.json').write_text(json.dumps(report,indent=2));print('BUILD109 PASS',json.dumps(report))
if '--local' not in sys.argv:
    java=root/'app/src/main/java/com/gemblade/skies';shutil.copyfile(Path(__file__).resolve().parent/'equipment109/HeadgearSetsRuntimeCheck.java',java/'HeadgearSetsRuntimeCheck.java')
    p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            BootSetsRuntimeCheck.run(c);';assert s.count(anchor)==1;p.write_text(s.replace(anchor,anchor+'\n            HeadgearSetsRuntimeCheck.run(c);'),encoding='utf-8')
