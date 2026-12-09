"""Reconstruct the exposed foreground using the existing independent painted floor."""
from pathlib import Path
import numpy as np, hashlib, json, sys
from PIL import Image, ImageDraw
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
source=art/'character118_environment.webp';original=Image.open(source).convert('RGB');assert original.size==(864,1536)
a=np.array(original);h,w=a.shape[:2];y,x=np.mgrid[:h,:w].astype(float)
# Use the sharp original floor below the residual blurred/ghosted band. Remap
# rows monotonically so tile joints remain connected, with no repeated tiles.
# Keep the bottom 45 rows and all upper scene pixels exact.
rows=np.arange(h,dtype=float);warp=np.interp(rows,[0,1340,1368,1490,1535],[0,1340,1432,1490,1535]);lo=np.floor(warp).astype(int);hi=np.minimum(lo+1,h-1);f=warp-lo
# Widen the source floor toward the top of the repair so corner flowers are
# never vertically dragged into the new band. Return to identity at the base.
row_scale=np.interp(rows,[0,1340,1368,1460,1490,1535],[1,1,.68,.85,1,1]);sx=432+(x-432)*row_scale[:,None];xl=np.floor(sx).astype(int);xh=np.minimum(xl+1,w-1);fx=sx-xl
sample_lo=a[lo[:,None],xl]*(1-fx[:,:,None])+a[lo[:,None],xh]*fx[:,:,None]
sample_hi=a[hi[:,None],xl]*(1-fx[:,:,None])+a[hi[:,None],xh]*fx[:,:,None]
sample=sample_lo*(1-f[:,None,None])+sample_hi*f[:,None,None]
def smooth(v):
 v=np.clip(v,0,1);return v*v*(3-2*v)
# Fade in behind the opaque panel. Protect the original foreground flowers
# and outermost columns; avoid transplanting any logo, UI or character pixels.
weight=smooth((y-1340)/28)*smooth((x-48)/105)*smooth((816-x)/105)
weight*=1-smooth((y-1480)/10)
# Source flowers are already painted in the corners. Retain chromatically
# distinct petals and foliage in place with a soft selection, not a new layer.
r,g,b=a.astype(float).transpose(2,0,1)
edge=smooth((230-np.minimum(x,w-1-x))/90)*smooth((y-1390)/65)
flower=np.maximum(smooth((g-b-8)/35),smooth((r-g-15)/55)*smooth((b-g-5)/45))
weight*=1-edge*flower
weight*=smooth((x-100)/125)*smooth((764-x)/125)
new=np.round(a*(1-weight[:,:,None])+sample*weight[:,:,None]).clip(0,255).astype(np.uint8)
assert np.array_equal(new[:1340],a[:1340]) and np.array_equal(new[1490:],a[1490:]) and np.array_equal(new[weight==0],a[weight==0]);assert np.all(np.diff(warp)>0)
image=Image.fromarray(new,'RGB');image.save(art/'character119_environment.webp','WEBP',lossless=True,method=4)
assert np.array_equal(np.array(Image.open(art/'character119_environment.webp').convert('RGB')),new)
p=java/'CharacterCreation.java';s=p.read_text();anchor='R.drawable.character118_environment,o';assert s.count(anchor)==1;s=s.replace(anchor,'R.drawable.character119_environment,o');anchor='            android.util.Log.i("GembladeCharacterArt","fidelity118 raised_stage=true rune_inlays=true floor_light=true foot_anchor=735");';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'\n            android.util.Log.i("GembladeCharacterArt","fidelity119 foreground_tiles=true upper_scene_unchanged=true static_cache=true");');p.write_text(s)
p=root/'tools/emulator_check.py';s=p.read_text();anchor='    # Verify the timed blink returns to the intact open-eye sprite.';assert s.count(anchor)==1;s=s.replace(anchor,"    assert b'fidelity119 foreground_tiles=true upper_scene_unchanged=true static_cache=true' in creation_art,'Missing refined foreground'\n"+anchor);p.write_text(s)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
# The comparison is an asset crop, not a new runtime capture.
sheet=Image.new('RGB',(864,430),'#142b50');d=ImageDraw.Draw(sheet)
for i,im in enumerate((original,image)):
 d.text((10,i*215+5),('Build118','Build119')[i],fill='white');sheet.paste(im.crop((0,1346,864,1536)),(0,i*215+23))
sheet.save(out/'foreground-review.png')
(out/'manifest.json').write_text(json.dumps({'source_sha256':old[source],'original_drawables_unchanged':True,'hero_sha256':old[art/'character81_beginner_hero.webp'],'changed_pixels':int(np.any(new!=a,axis=2).sum()),'unchanged_rows':'0..1339 and 1490..1535','runtime_verified':False,'limitations':'bounded floor reconstruction only; not a new sky/castle scene'},indent=2))
print('BUILD119 PASS: bounded foreground reconstruction; existing resources preserved')
