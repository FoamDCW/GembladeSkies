"""Diagnostic grip fitting for seven existing glove sets; not final artwork."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np, hashlib, json, sys, itertools, shutil
root=Path(sys.argv[1]);assets=root/'app/src/main/assets';starter=assets/'starter_draft97';out=assets/'grip_gloves106';out.mkdir(exist_ok=False)
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file()}
sets=('cloth','leather','iron','mithril','dragon','crystal_knight','red_dragon');W,H=482,498
load=lambda p:Image.open(p).convert('RGBA')
weapon=load(starter/'items/cloth_weapon.webp');base=load(starter/'base_neutral.webp');armor=load(starter/'items/cloth_armor.webp')
relaxed={None:load(starter/'hands_relaxed.webp')};grip={None:load(starter/'hands_grip.webp')};records={}
for s in sets:
    src=assets/'relaxed_gloves105'/(s+'_gloves_relaxed.webp');r=load(src);relaxed[s]=r
    if s=='cloth':
        fitted=load(starter/'items/cloth_gloves_grip.webp')
    else:
        hand=r.crop((180,230,255,325)); mesh=[]
        anchors=[(0,0,0),(51,51,0),(60,62,3),(70,75,5),(79,88,5),(95,95,0)]
        for (a,b,dx),(c,d,ex) in zip(anchors,anchors[1:]):
            mesh.append(((0,a,75,c),(-dx,b,-ex,d,75-ex,d,75-dx,b)))
        hand=hand.transform(hand.size,Image.Transform.MESH,mesh,Image.Resampling.BILINEAR)
        fitted=r.copy();fitted.paste((0,0,0,0),(180,230,255,325));fitted.alpha_composite(hand,(180,230))
        assert np.array_equal(np.array(fitted)[:,300:],np.array(r)[:,300:]),s+' off hand changed'
    p=np.array(fitted);assert p.shape==(H,W,4) and (p[:,:,3]>0).sum()>1500
    yy,xx=np.indices((H,W));handle=(yy>=287)&(yy<=306)&(abs(xx-(203+(317-yy)*27/35))<=4)&(np.array(weapon)[:,:,3]>100)
    covered=int((handle&(p[:,:,3]>=128)).sum());total=int(handle.sum());assert total>20 and covered/total>.6,(s,covered,total)
    assert not np.array_equal(p,np.array(r)),s+' pose identical'
    dest=out/(s+'_gloves_grip.webp');fitted.save(dest,'WEBP',lossless=True);grip[s]=load(dest);assert np.array_equal(np.array(grip[s])[p[:,:,3]>0],p[p[:,:,3]>0])
    records[s]={'source':str(src.relative_to(assets)),'source_sha256':protected[src],'handle_sample_covered':covered,'handle_sample_total':total,'offhand_preserved':s!='cloth'}
frames={};comparisons=0
for armed in (False,True):
    layers=grip if armed else relaxed
    for s,g in layers.items():
        im=base.copy();im.alpha_composite(armor)
        if armed:im.alpha_composite(weapon)
        im.alpha_composite(g);frames[armed,s]=np.array(im)
    assert len({hashlib.sha256(frames[armed,s].tobytes()).hexdigest() for s in layers})==8
    for a,b in itertools.product(layers,repeat=2):
        diff=np.any(frames[armed,a]!=frames[armed,b],axis=2);mask=(np.array(layers[a])[:,:,3]>0)|(np.array(layers[b])[:,:,3]>0)
        assert not (diff&~mask).any() and bool(diff.any())==(a!=b);comparisons+=1
assert comparisons==128
for s in relaxed:
    diff=np.any(frames[False,s]!=frames[True,s],axis=2);mask=(np.array(relaxed[s])[:,:,3]>0)|(np.array(grip[s])[:,:,3]>0)|(np.array(weapon)[:,:,3]>0)
    assert diff.any() and not (diff&~mask).any()
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
report={'release_ready':False,'grip_candidates':7,'states':16,'glove_pairs':comparisons,'weapon_pose_pairs':8,'items':records,'limitations':'2D source-art warp, not articulated fingers; only starter sword tested; grip anatomy and all weapon combinations require visual QA'}
dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True);sheet=Image.new('RGB',(1200,820),'#59616b');d=ImageDraw.Draw(sheet)
for i,s in enumerate(relaxed):
    x=i%4*300;y=i//4*410;d.text((x+8,y+7),s or 'Bare hands',fill='white')
    for row,armed in enumerate((False,True)):
        im=Image.fromarray(frames[armed,s],'RGBA').crop((155,225,435,340)).resize((290,119));sheet.paste(im,(x+5,y+45+row*175),im);d.text((x+8,y+26+row*175),'Starter sword' if armed else 'Relaxed',fill='white')
sheet.save(dest/'grip-sets.png');(dest/'manifest.json').write_text(json.dumps(report,indent=2));print('BUILD106 PASS',report)
java=root/'app/src/main/java/com/gemblade/skies'
shutil.copyfile(Path(__file__).resolve().parent/'equipment106/GripSetsRuntimeCheck.java',java/'GripSetsRuntimeCheck.java')
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            RelaxedGloveReplacementQA.run(c);';assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            GripSetsRuntimeCheck.run(c);'),encoding='utf-8')
