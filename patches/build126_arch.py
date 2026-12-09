"""Restore the opaque inner left column from its original source painting."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np,hashlib,json,sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
prior=art/'character125_environment.webp';source=art/'character71_environment.webp'
im=Image.open(prior).convert('RGB');assert im.size==(864,1536)
side=Image.open(source).convert('RGB');assert side.size==(864,1536)
side=side.crop((0,0,864,732)).resize((864,668),Image.Resampling.LANCZOS)
a=np.array(im);b=np.array(side);m=Image.new('L',(864,668));d=ImageDraw.Draw(m)
poly=[(91,365),(125,369),(140,382),(151,400),(151,437),(144,454),(145,552),(152,564),(150,577),(136,586),(106,586),(88,570),(94,550),(94,456),(88,434),(84,403)]
d.polygon(poly,fill=255);mask=np.array(m.filter(ImageFilter.GaussianBlur(4)));weight=mask.astype(float)/255
new=a.copy();new[:668]=np.round(a[:668]*(1-weight[:,:,None])+b*weight[:,:,None]).astype(np.uint8)
changed=np.any(new!=a,axis=2);assert changed.any() and not changed[:350].any() and not changed[605:].any() and not changed[:,:70].any() and not changed[:,167:].any()
assert np.array_equal(new[:668][mask==0],a[:668][mask==0]) and np.array_equal(new[:668][mask==255],b[mask==255])
image=Image.fromarray(new,'RGB');dest=art/'character126_environment.webp';assert not dest.exists();image.save(dest,'WEBP',lossless=True,method=4)
assert np.array_equal(np.array(Image.open(dest).convert('RGB')),new)
def edit(p,a,b):
    s=p.read_text();assert s.count(a)==1,(p.name,a);p.write_text(s.replace(a,b))
p=java/'CharacterCreation.java';edit(p,'R.drawable.character125_environment,o','R.drawable.character126_environment,o')
anchor='            android.util.Log.i("GembladeCharacterArt","fidelity125 narrow_castle_seam=true no_mirrored_detail=true lower_scene_unchanged=true");'
edit(p,anchor,anchor+'\n            android.util.Log.i("GembladeCharacterArt","fidelity126 left_column_restore=true bounded_source_mask=true");')
p=root/'tools/emulator_check.py';anchor='    # Verify the timed blink returns to the intact open-eye sprite.'
edit(p,anchor,"    assert b'fidelity126 left_column_restore=true bounded_source_mask=true' in creation_art,'Missing left column restoration'\n"+anchor)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
sheet=Image.new('RGB',(460,374),'#122b55');d=ImageDraw.Draw(sheet)
for i,scene in enumerate((im,image)):
    d.text((i*230+8,5),('Build125','Build126')[i],fill='white');sheet.paste(scene.crop((0,320,230,668)),(i*230,26))
sheet.save(out/'left-column-review.png')
(out/'manifest.json').write_text(json.dumps({'source_sha256':old[source],'prior_sha256':old[prior],'hero_sha256':old[art/'character81_beginner_hero.webp'],'changed_pixels':int(changed.sum()),'full_source_pixels':int((mask==255).sum()),'repair_polygon':poly,'unchanged_outside_bounds':True,'original_resources_unchanged':True,'runtime_verified':False,'limitations':'restored pillar core from earlier painted scene; source outer edges still contain ghosting, not final visual certification'},indent=2))
print('BUILD126 PASS changed_pixels',int(changed.sum()),'full_source_pixels',int((mask==255).sum()))
