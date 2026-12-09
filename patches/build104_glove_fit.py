"""Build 104: fit approved isolated Beginner gloves to the relaxed pose; draft only."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np, hashlib, json, sys
from itertools import product
root=Path(sys.argv[1]); assets=root/'app/src/main/assets'; draft=assets/'starter_draft97'; W,H=482,498
source=assets/'equipment/cloth_gloves.webp'; path=draft/'items/cloth_gloves_relaxed.webp'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file() and p!=path}
icon=Image.open(source).convert('RGBA'); assert icon.size==(192,192)
old=Image.open(path).convert('RGBA'); assert old.size==(W,H)
new=Image.new('RGBA',(W,H)); boxes=[]
# Fit the complete source gloves at the starter wrist locations. Do not add
# the old grip or dyed bare hand; each relaxed glove is an independent sprite.
for side,source_box,target in [('right_hand',(0,0,96,192),(195,249,240,317)),('left_hand',(96,0,192,192),(371,262,420,320))]:
    sprite=icon.crop(source_box); bounds=sprite.getbbox(); assert bounds is not None
    sprite=sprite.crop(bounds); l,t,r,b=target
    sprite=sprite.resize((r-l,b-t),Image.Resampling.LANCZOS);new.alpha_composite(sprite,(l,t))
    boxes.append({'hand':side,'source_bounds':list(bounds),'target_bounds':list(target)})
a=np.array(new); prior=np.array(old); assert a.shape==(H,W,4)
y,x=np.indices((H,W)); allowed=((x>=195)&(x<240)&(y>=249)&(y<317))|((x>=371)&(x<420)&(y>=262)&(y<320))
assert not a[~allowed,3].any(); assert (a[:,:,3]>0).sum()>1500
visible_change=int((np.any(a!=prior,axis=2)&((a[:,:,3]>0)|(prior[:,:,3]>0))).sum());assert visible_change>500
new.save(path,'WEBP',lossless=True); re=np.array(Image.open(path).convert('RGBA'));assert np.array_equal(re[a[:,:,3]>0],a[a[:,:,3]>0])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
# Compose all subsets before/after. Only the eight unarmed gloved states
# should change. Keep the grip artwork and the two bare hand poses unchanged.
def load(s):return Image.open(draft/s).convert('RGBA')
def render(selected,glove):
    out=Image.new('RGBA',(W,H))
    if 'cape' in selected:out.alpha_composite(load('items/cloth_cape.webp'))
    out.alpha_composite(load('base_neutral.webp'))
    for n in ('armor','boots','weapon'):
        if n in selected:out.alpha_composite(load('items/cloth_'+n+'.webp'))
    if 'cape' in selected:out.alpha_composite(load('items/cloth_cape_front.webp'))
    pose='grip' if 'weapon' in selected else 'relaxed'
    out.alpha_composite(glove if 'gloves' in selected and pose=='relaxed' else load('items/cloth_gloves_grip.webp' if 'gloves' in selected else 'hands_'+pose+'.webp'))
    return out
affected=0
for flags in product((False,True),repeat=5):
    s={k for k,f in zip(('cape','armor','boots','weapon','gloves'),flags) if f}
    before,after=np.array(render(s,old)),np.array(render(s,new))
    changed=np.any(before!=after,axis=2)
    assert bool(changed.any())==('gloves' in s and 'weapon' not in s)
    assert not (changed&~allowed).any()
    affected+=int(changed.any())
assert affected==8
sheet=Image.new('RGB',(1200,575),'#59616b');d=ImageDraw.Draw(sheet)
for i,(label,im) in enumerate([('Prior relaxed glove',old),('Approved icon fitted',new),('Before - unarmed, armored',render({'armor','gloves'},old)),('After - unarmed, armored',render({'armor','gloves'},new)),('Before - unarmed, no armor',render({'gloves'},old)),('After - unarmed, no armor',render({'gloves'},new))]):
    tile=im.crop((185,230,430,330)).resize((390,159));xp=i%3*400;yp=i//3*280;sheet.paste(tile,(xp+5,yp+32),tile);d.text((xp+8,yp+8),label,fill='white')
report={'release_ready':False,'visible_changed_pixels':visible_change,'source':str(source.relative_to(assets)),'source_sha256':protected[source],'target_boxes':boxes,'alpha_pixels':int((a[:,:,3]>0).sum()),'affected_states':affected,'unchanged_states':32-affected,'other_assets_unchanged':True,'classification':'approved inventory glove artwork fitted as independent relaxed-pose candidate; wrist seam and anatomy still require visual acceptance'}
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);sheet.save(out/'glove-fitting.png');(out/'manifest.json').write_text(json.dumps(report,indent=2));print('BUILD104 PASS',report)
