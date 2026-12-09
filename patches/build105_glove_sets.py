"""Fit independent relaxed glove candidates for seven existing sets; diagnostic only."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np, hashlib, json, sys, shutil, itertools
root=Path(sys.argv[1]);assets=root/'app/src/main/assets';starter=assets/'starter_draft97';out=assets/'relaxed_gloves105';out.mkdir(exist_ok=False)
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file()}
sets=('cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon');W,H=482,498
boxes={'cloth':((195,249,240,317),(371,262,420,320)), 'leather':((195,247,240,317),(371,260,420,320)), 'iron':((194,244,241,317),(370,257,421,320)), 'mithril':((193,242,242,317),(369,255,422,320)), 'dragon':((192,239,243,317),(368,252,423,320)), 'crystal_knight':((193,243,242,317),(369,256,422,320)), 'red_dragon':((192,239,243,317),(368,252,423,320))}
records={};layers={None:Image.open(starter/'hands_relaxed.webp').convert('RGBA')}
for s in sets:
    src=assets/'equipment'/(s+'_gloves.webp'); icon=Image.open(src).convert('RGBA');assert icon.size==(192,192)
    a=np.array(icon);assert not a[:,92:100,3].any(),s+' source hands not separated'
    im=Image.new('RGBA',(W,H))
    for sb,tb in zip(((0,0,96,192),(96,0,192,192)),boxes[s]):
        part=icon.crop(sb);bounds=part.getbbox();assert bounds
        l,t,r,b=tb;part=part.crop(bounds).resize((r-l,b-t),Image.Resampling.LANCZOS);im.alpha_composite(part,(l,t))
    dest=out/(s+'_gloves_relaxed.webp');im.save(dest,'WEBP',lossless=True);re=Image.open(dest).convert('RGBA');p=np.array(im);q=np.array(re);mask=p[:,:,3]>0
    assert np.array_equal(p[mask],q[mask]) and mask.sum()>1500
    layers[s]=re;records[s]={'source':str(src.relative_to(assets)),'source_sha256':protected[src],'target_boxes':boxes[s],'visible_pixels':int(mask.sum())}
assert layers['cloth'].tobytes()==Image.open(starter/'items/cloth_gloves_relaxed.webp').convert('RGBA').tobytes(),'cloth fitting drift'
base=Image.open(starter/'base_neutral.webp').convert('RGBA');armor=Image.open(starter/'items/cloth_armor.webp').convert('RGBA');frames={};count=0
for armored in (False,True):
    background=base.copy()
    if armored:background.alpha_composite(armor)
    for s,layer in layers.items():
        result=background.copy();result.alpha_composite(layer);frames[armored,s]=np.array(result)
    assert len({hashlib.sha256(frames[armored,s].tobytes()).hexdigest() for s in layers})==8
    for a,b in itertools.product(layers,repeat=2):
        delta=np.any(frames[armored,a]!=frames[armored,b],axis=2);allowed=(np.array(layers[a])[:,:,3]>0)|(np.array(layers[b])[:,:,3]>0)
        assert not (delta&~allowed).any();assert bool(delta.any())==(a!=b);count+=1
assert count==128 and all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
report={'release_ready':False,'relaxed_candidates':7,'ordered_comparisons':count,'source_hashes_preserved':True,'items':records,'limitations':'unarmed only; hand pose and cuff alignment unapproved; no gripping pose, no complete mixed outfit or production readiness'}
dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True);sheet=Image.new('RGB',(1200,800),'#59616b');d=ImageDraw.Draw(sheet)
for i,s in enumerate(layers):
    xx=i%4*300; yy=i//4*400; d.text((xx+10,yy+7),s or 'Bare hands',fill='white')
    for row,armored in enumerate((False,True)):
        im=Image.fromarray(frames[armored,s],'RGBA').crop((185,225,433,329)).resize((286,120));sheet.paste(im,(xx+7,yy+42+row*173),im);d.text((xx+10,yy+26+row*173),'No armor' if not armored else 'Beginner armor',fill='white')
sheet.save(dest/'glove-sets.png');(dest/'manifest.json').write_text(json.dumps(report,indent=2));print('BUILD105 PASS',report)
if '--local' not in sys.argv:
    java=root/'app/src/main/java/com/gemblade/skies';shutil.copyfile(Path(__file__).resolve().parent/'equipment105/RelaxedGloveReplacementQA.java',java/'RelaxedGloveReplacementQA.java')
    p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            StarterRemovalAudit.run(c);';assert s.count(anchor)==1;p.write_text(s.replace(anchor,anchor+'\n            RelaxedGloveReplacementQA.run(c);'),encoding='utf-8')
