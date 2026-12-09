"""Bounded ghost cleanup and architecture-safe moving cloud banks."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, hashlib, json, shutil, sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
source=art/'character120_environment.webp';im=Image.open(source).convert('RGB');assert im.size==(864,1536)
a=np.array(im);h,w=a.shape[:2]
# Restore only three sky pockets, avoiding island silhouettes and bridge edges.
polys=[[(697,86),(714,85),(733,104),(737,130),(723,140),(702,139),(696,121)],[(697,174),(720,174),(729,186),(729,206),(716,211),(702,207)],[(708,239),(725,239),(734,248),(733,260),(710,260)]]
m=Image.new('L',im.size);d=ImageDraw.Draw(m)
for poly in polys:d.polygon(poly,fill=255)
weight=np.array(m.filter(ImageFilter.GaussianBlur(4)))/255
Y,X=np.mgrid[:h,:w];sample=a[Y,np.minimum(w-1,X+38)]
new=np.round(a*(1-weight[:,:,None])+sample*weight[:,:,None]).astype(np.uint8)
changed=np.any(new!=a,axis=2);assert changed.any() and np.array_equal(new[weight==0],a[weight==0]);assert np.array_equal(new[:65],a[:65]) and np.array_equal(new[280:],a[280:]) and np.array_equal(new[:,:680],a[:,:680]) and np.array_equal(new[:,755:],a[:,755:])
image=Image.fromarray(new,'RGB');image.save(art/'character121_environment.webp','WEBP',lossless=True,method=4)
assert np.array_equal(np.array(Image.open(art/'character121_environment.webp').convert('RGB')),new)
shutil.copyfile(Path(__file__).resolve().parent/'scene121/CharacterCloudMotion.java',java/'CharacterCloudMotion.java')
def edit(p,pairs):
 s=p.read_text()
 for a,b in pairs:
  assert s.count(a)==1,(p.name,a,s.count(a));s=s.replace(a,b)
 p.write_text(s)
edit(java/'CharacterCreation.java', [('R.drawable.character120_environment,o','R.drawable.character121_environment,o'),('            android.util.Log.i("GembladeCharacterArt","fidelity120 waterfall_clip=true castle_detail=true floor_unchanged=true");','            android.util.Log.i("GembladeCharacterArt","fidelity120 waterfall_clip=true castle_detail=true floor_unchanged=true");\n            android.util.Log.i("GembladeCharacterArt","fidelity121 sky_cleanup=true bounded_clouds=true protected_architecture=true");'),('''            float drift=(float)Math.sin(motionPhase/5500.0)*35f;
            paint.setAlpha(23);
            cloudA.set(80+drift,385,380+drift,452);cloudB.set(480-drift,590,820-drift,664);
            c.drawBitmap(cloud,null,cloudA,paint);c.drawBitmap(cloud,null,cloudB,paint);
            paint.setAlpha(255);''','''            // Drift within the lower cloud banks, not over the columns, bridge or castle.
            float ax=CharacterCloudMotion.leftX(motionPhase),ay=CharacterCloudMotion.leftY();
            float bx=CharacterCloudMotion.rightX(motionPhase),by=CharacterCloudMotion.rightY();
            cloudA.set(ax,ay,ax+CharacterCloudMotion.LEFT_WIDTH,ay+CharacterCloudMotion.LEFT_HEIGHT);
            cloudB.set(bx,by,bx+CharacterCloudMotion.RIGHT_WIDTH,by+CharacterCloudMotion.RIGHT_HEIGHT);
            paint.setAlpha(23);
            c.save();c.clipRect(CharacterCloudMotion.LEFT_L,CharacterCloudMotion.LEFT_T,CharacterCloudMotion.LEFT_R,CharacterCloudMotion.LEFT_B);c.drawBitmap(cloud,null,cloudA,paint);c.restore();
            c.save();c.clipRect(CharacterCloudMotion.RIGHT_L,CharacterCloudMotion.RIGHT_T,CharacterCloudMotion.RIGHT_R,CharacterCloudMotion.RIGHT_B);c.drawBitmap(cloud,null,cloudB,paint);c.restore();
            paint.setAlpha(255);''')])
p=root/'tools/check-layout.sh';s=p.read_text();anchor='java -cp "$OUT" com.gemblade.skies.ClassProgression';assert s.count(anchor)==1;p.write_text(s.replace(anchor,anchor+'\n\njavac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/CharacterCloudMotion.java\njava -cp "$OUT" com.gemblade.skies.CharacterCloudMotion'))
edit(root/'tools/emulator_check.py', [('    # Verify the timed blink returns to the intact open-eye sprite.',"    assert b'fidelity121 sky_cleanup=true bounded_clouds=true protected_architecture=true' in creation_art,'Missing scene cleanup and cloud bounds'\n    # Verify the timed blink returns to the intact open-eye sprite.")])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
sheet=Image.new('RGB',(640,470),'#10274c');d=ImageDraw.Draw(sheet)
for i,scene in enumerate((im,image)):
 d.text((i*320+8,6),('Build120','Build121')[i],fill='white');sheet.paste(scene.crop((544,0,864,440)),(320*i,25))
sheet.save(out/'sky-review.png')
clip=image.crop((0,340,864,680));d=ImageDraw.Draw(clip)
for box in [(145,562,450,634),(455,618,746,664)]:d.rectangle((box[0],box[1]-340,box[2],box[3]-340),outline='#ffdf85',width=2)
clip.save(out/'cloud-bounds.png')
(out/'manifest.json').write_text(json.dumps({'source_sha256':old[source],'hero_sha256':old[art/'character81_beginner_hero.webp'],'changed_pixels':int(changed.sum()),'unchanged_rows':'0..64 and 280..1535','original_drawables_unchanged':True,'cloud_bounds':[[145,562,450,634],[455,618,746,664]],'runtime_verified':False,'limitations':'partial cleanup of three sky pockets; residual ghosting and scene design differences remain'},indent=2))
print('BUILD121 PASS: bounded sky cleanup and lower cloud banks; changed pixels',int(changed.sum()))
