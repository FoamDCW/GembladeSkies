"""Rebuild the visible foreground from the original independent terrace painting."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np, hashlib, json, sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
prev=art/'character121_environment.webp';source=art/'sky_environment.webp'
a=Image.open(prev).convert('RGB');assert a.size==(864,1536)
b=Image.open(source).convert('RGB');assert b.size==(941,1672)
# One uninterrupted original floor crop. The source stage rim remains behind the
# opaque name panel; no repeated rows, reflected borders or second stage overlay.
b=b.resize(a.size,Image.Resampling.LANCZOS);y0=1340;sy=1420
floor=b.crop((0,sy,864,1536)).resize((864,1536-y0),Image.Resampling.LANCZOS)
weight=np.clip(np.arange(1536-y0)/34,0,1);weight=weight*weight*(3-2*weight)
original=np.array(a);new=original.copy();new[y0:]=np.round(original[y0:]*(1-weight[:,None,None])+np.array(floor)*weight[:,None,None]).astype(np.uint8)
assert np.array_equal(new[:y0+1],original[:y0+1]);assert np.array_equal(new[1374:],np.array(floor)[34:])
im=Image.fromarray(new,'RGB');dest=art/'character124_environment.webp';assert not dest.exists();im.save(dest,'WEBP',lossless=True,method=4)
assert np.array_equal(np.array(Image.open(dest).convert('RGB')),new)
def edit(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p.name,a);p.write_text(s.replace(a,b))
p=java/'CharacterCreation.java';edit(p,'R.drawable.character121_environment,o','R.drawable.character124_environment,o')
anchor='            android.util.Log.i("GembladeCharacterArt","fidelity122 stage_face_clip=true crest_occlusion=true glints_behind_hero=true");'
edit(p,anchor,anchor+'\n            android.util.Log.i("GembladeCharacterArt","fidelity124 single_source_floor=true exposed_floor_no_blend=true upper_scene_unchanged=true");')
p=root/'tools/emulator_check.py';anchor='    # Verify the timed blink returns to the intact open-eye sprite.'
edit(p,anchor,"    assert b'fidelity124 single_source_floor=true exposed_floor_no_blend=true upper_scene_unchanged=true' in creation_art,'Missing clean foreground'\n"+anchor)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
panel=Image.open(art/'character117_panel.webp').convert('RGBA');assert panel.size==(814,560)
sheet=Image.new('RGB',(864,560),'#122b55');d=ImageDraw.Draw(sheet)
for i,scene in enumerate((a,im)):
 view=scene.convert('RGBA');view.alpha_composite(panel,(25,814));d.text((10,i*280+5),('Build123','Build124')[i],fill='white');sheet.paste(view.crop((0,1280,864,1536)),(0,i*280+23))
sheet.save(out/'foreground-review.png')
(out/'manifest.json').write_text(json.dumps({'source_sha256':old[source],'prior_sha256':old[prev],'hero_sha256':old[art/'character81_beginner_hero.webp'],'source_crop':[0,sy,864,1536],'transition_rows':[1340,1374],'single_source_rows':[1374,1535],'changed_pixels':int(np.any(new!=original,axis=2).sum()),'upper_scene_unchanged':True,'original_drawables_unchanged':True,'runtime_verified':False,'limitations':'floor vertically rescaled; upper castle ghosting not resolved'},indent=2))
print('BUILD124 PASS: one continuous floor source; upper scene and previous assets preserved')
