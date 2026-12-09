"""Refine castle contrast and align waterfall motion to the actual painted water."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, hashlib, json, sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
source=art/'character119_environment.webp';im=Image.open(source).convert('RGB');assert im.size==(864,1536)
a=np.array(im);rgb=a.astype(float)
# Hand-traced from the existing painted environment, not from the mockup.
castle=[(461,334),(490,283),(537,327),(571,273),(602,162),(625,58),(657,88),(676,190),(686,276),(715,301),(719,383),(676,425),(603,441),(517,409),(469,373)]
islands=[[(220,411),(235,389),(318,384),(364,414),(360,449),(314,482),(275,470),(245,444)],[(507,409),(551,388),(593,376),(639,397),(686,420),(720,473),(708,529),(659,556),(604,539),(568,508),(531,461)]]
water=[(610,423),(639,418),(654,425),(645,470),(642,519),(645,556),(635,592),(625,610),(612,605),(603,567),(601,518),(602,472)]
def weight(polys,r):
 m=Image.new('L',im.size);d=ImageDraw.Draw(m)
 for p in polys:d.polygon(p,fill=255)
 return np.array(m.filter(ImageFilter.GaussianBlur(r))).astype(float)/255
mask=weight([castle]+islands,4);wm=weight([water],3)
# Keep the sky, floor, pillars and foreground untouched, and avoid amplifying halo edges.
sharp=np.array(im.filter(ImageFilter.UnsharpMask(radius=1.4,percent=95,threshold=3))).astype(float)
new=rgb+(sharp-rgb)*(.65*mask[:,:,None])
blue=np.clip((rgb[:,:,2]-rgb[:,:,0]-25)/110,0,1);gold=np.clip((rgb[:,:,0]-rgb[:,:,2]-18)/110,0,1)
strength=gold*mask*.10;new=new*(1-strength[:,:,None])+np.array([255,229,164])*strength[:,:,None]
strength=blue*wm*.19;new=new*(1-strength[:,:,None])+np.array([90,224,255])*strength[:,:,None]
new=np.round(new).clip(0,255).astype(np.uint8)
assert np.array_equal(new[(mask==0)&(wm==0)],a[(mask==0)&(wm==0)]) and np.array_equal(new[640:],a[640:])
image=Image.fromarray(new,'RGB');image.save(art/'character120_environment.webp','WEBP',lossless=True,method=4)
assert np.array_equal(np.array(Image.open(art/'character120_environment.webp')),new)
p=java/'CharacterCreation.java';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
replace('R.drawable.character119_environment,o','R.drawable.character120_environment,o')
replace('        private final RectF target=new RectF();\n        private boolean loggedFx,blinkClosed;', '        private final RectF target=new RectF();\n        private final android.graphics.Path waterfallClip=new android.graphics.Path();\n        private boolean loggedFx,blinkClosed;')
coords=''.join(('waterfallClip.moveTo' if i==0 else 'waterfallClip.lineTo')+f'({x},{y});' for i,(x,y) in enumerate(water))+'waterfallClip.close();'
replace('            android.util.Log.i("GembladeCharacterArt","fidelity119 foreground_tiles=true upper_scene_unchanged=true static_cache=true");','            android.util.Log.i("GembladeCharacterArt","fidelity119 foreground_tiles=true upper_scene_unchanged=true static_cache=true");\n            '+coords+'\n            android.util.Log.i("GembladeCharacterArt","fidelity120 waterfall_clip=true castle_detail=true floor_unchanged=true");')
replace('''            if(active){
                paint.setColor(0xffa7eaff);paint.setStrokeWidth(1.4f);
                for(int i=0;i<14;i++){
                    float x=625+(i%5)*9f;
                    float yy=260+(motionPhase/18f+i*27)%125;
                    paint.setAlpha(42+i%3*18);c.drawLine(x,yy,x,yy+15,paint);
                }
                paint.setAlpha(255);
            }''','''            if(active){
                // Painted waterfall starts near y423, not on the castle towers.
                c.save();c.clipPath(waterfallClip);
                paint.setColor(0xffb6edff);paint.setStrokeWidth(1.5f);paint.setStrokeCap(Paint.Cap.ROUND);
                for(int i=0;i<12;i++){
                    float x=606+(i%6)*7f;
                    float progress=(motionPhase/13f+i*31)%190;
                    float yy=423+progress;
                    float fade=Math.min(1,Math.min(progress/18f,(190-progress)/30f));
                    paint.setAlpha(Math.round((48+i%3*18)*fade));c.drawLine(x,yy,x,yy+12+i%3*5,paint);
                }
                paint.setStrokeCap(Paint.Cap.BUTT);paint.setAlpha(255);c.restore();
            }''')
p.write_text(s)
p=root/'tools/emulator_check.py';s=p.read_text();anchor='    # Verify the timed blink returns to the intact open-eye sprite.';assert s.count(anchor)==1;s=s.replace(anchor,"    assert b'fidelity120 waterfall_clip=true castle_detail=true floor_unchanged=true' in creation_art,'Missing aligned waterfall'\n"+anchor);p.write_text(s)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
sheet=Image.new('RGB',(720,645),'#122b55');d=ImageDraw.Draw(sheet)
for i,scene in enumerate((im,image)):
 d.text((i*360+8,5),('Build119','Build120')[i],fill='white');sheet.paste(scene.crop((440,20,800,640)),(i*360,25))
sheet.save(out/'castle-review.png')
clip=im.crop((440,20,800,640)).copy();d=ImageDraw.Draw(clip);d.line([(x-440,y-20) for x,y in water+[water[0]]],fill='#ffdc65',width=2);clip.save(out/'waterfall-clip.png')
(out/'manifest.json').write_text(json.dumps({'source_sha256':old[source],'hero_sha256':old[art/'character81_beginner_hero.webp'],'changed_pixels':int(np.any(new!=a,axis=2).sum()),'unchanged_rows':'640..1535','waterfall_clip':water,'old_motion_y':[260,385],'new_motion_y':[423,613],'original_drawables_unchanged':True,'runtime_verified':False},indent=2))
print('BUILD120 PASS: bounded castle and island detail, waterfall motion clipped to painted water; changed pixels',int(np.any(new!=a,axis=2).sum()))
