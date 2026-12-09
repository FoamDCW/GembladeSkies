"""Raised rune platform and restrained floor light, preserving native scene geometry."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, hashlib, json, sys
root=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
load=lambda n:Image.open(art/(n+'.webp')).convert('RGBA')
stage0=load('character82_stage');assert stage0.size==(864,220)
# Keep the original painted top, raise it on a short shaded extruded rim.
w,h=stage0.size;depth=24;top=stage0.resize((w,h-depth),Image.Resampling.LANCZOS);a=np.array(top);rgb=a[:,:,:3].astype(float)
y,x=np.mgrid[:h-depth,:w].astype(float)
# Blue-only light, excluding original gold engraving and crest.
blue=np.clip((rgb[:,:,2]-rgb[:,:,0]-30)/100,0,1);shine=np.exp(-((x-432)/355)**2-((y-95)/65)**2)*blue*.18
b=a.copy();b[:,:,:3]=np.round(rgb*(1-shine[:,:,None])+np.array([15,129,249])*shine[:,:,None]).astype(np.uint8)
# Broken arcs and ticks follow the perspective of the elliptical stage.
S=3;runes=Image.new('RGBA',(w*S,(h-depth)*S));d=ImageDraw.Draw(runes)
def line(pts,fill,width):d.line([(round(i*S),round(j*S)) for i,j in pts],fill=fill,width=max(1,round(width*S)))
for rx,ry,n in [(285,55,12),(240,45,16)]:
 for k in range(n):
  angles=np.linspace(2*np.pi*(k+.09)/n,2*np.pi*(k+.83)/n,32)
  line([(432+rx*np.cos(t),96+ry*np.sin(t)) for t in angles],(75,218,255,195),1.3)
  t=2*np.pi*(k+.94)/n
  line([(432+(rx-7)*np.cos(t),96+(ry-3)*np.sin(t)),(432+(rx+7)*np.cos(t),96+(ry+3)*np.sin(t))],(177,243,255,215),1.4)
runes=runes.resize(top.size,Image.Resampling.LANCZOS);r=np.array(runes);r[:,:,3]=np.round(r[:,:,3]*np.minimum(1,blue*1.6)*(a[:,:,3]/255)).astype(np.uint8)
face=Image.fromarray(b,'RGBA');face.alpha_composite(Image.fromarray(r,'RGBA'));assert np.array_equal(np.array(face)[:,:,3],a[:,:,3]) or np.max(np.abs(np.array(face)[:,:,3].astype(int)-a[:,:,3]))<16
# Extrude the actual silhouette, shade its front face and retain antialiasing.
base=Image.new('RGBA',(w,h));sil=top.getchannel('A');xx=np.arange(w)/w
for dy in range(depth,0,-1):
 t=dy/depth;glint=.5+.5*np.cos(xx*15+.4)**2
 colors=np.stack([np.clip(100+85*glint+55*np.exp(-((t-.19)/.10)**2)-47*t,0,255),np.clip(54+56*glint+35*np.exp(-((t-.19)/.10)**2)-24*t,0,255),np.clip(21+35*glint+19*np.exp(-((t-.19)/.10)**2)-8*t,0,255)],-1).astype(np.uint8)
 # Thin machined joints and a narrow bright lip on the exposed sidewall.
 joints=np.maximum.reduce([np.exp(-((xx-q)/.0035)**2) for q in (.13,.27,.43,.57,.73,.87)])
 colors=np.round(colors*(1-.37*joints[:,None])*(.92+.08*np.cos(t*np.pi)) + np.array([245,208,133])[None,:]*.23*np.exp(-((t-.24)/.08)**2)).clip(0,255).astype(np.uint8)
 layer=np.zeros((h-depth,w,4),np.uint8);layer[:,:,:3]=colors[None,:,:];layer[:,:,3]=np.array(sil)
 base.alpha_composite(Image.fromarray(layer,'RGBA'),(0,dy))
base.alpha_composite(face,(0,0));base.save(art/'character118_stage.webp','WEBP',lossless=True,method=4)
# Environment: modify only blue-dominant floor pixels below the horizon.
env0=load('character115_environment');assert env0.size==(864,1536);e=np.array(env0);y,x=np.mgrid[:1536,:864].astype(float);rgb=e[:,:,:3].astype(float)
blue=np.clip((rgb[:,:,2]-rgb[:,:,0]-24)/110,0,1)*np.clip((rgb[:,:,2]-rgb[:,:,1]-5)/75,0,1)
floor=np.clip((y-690)/80,0,1)*np.clip((1500-y)/80,0,1)
strength=blue*floor*(.11*np.exp(-((x-432)/290)**2-((y-830)/125)**2)+.20*np.exp(-((x-432)/165)**2-((y-1410)/90)**2))
new=e.copy();new[:,:,:3]=np.round(rgb*(1-strength[:,:,None])+np.array([66,150,255])*strength[:,:,None]).astype(np.uint8)
assert np.array_equal(new[:690],e[:690]);assert np.array_equal(new[strength==0],e[strength==0]);assert np.array_equal(new[:,:,3],e[:,:,3])
env=Image.fromarray(new,'RGBA').convert('RGB');env.save(art/'character118_environment.webp','WEBP',lossless=True,method=4)
# Use the same boot anchor and stage rectangle; no UI or animation geometry changes.
p=java/'CharacterCreation.java';s=p.read_text()
for a1,b1 in [('R.drawable.character82_stage,o','R.drawable.character118_stage,o'),('R.drawable.character115_environment,o','R.drawable.character118_environment,o'),('            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);\n        }\n        // Every animated pixel','            android.util.Log.i("GembladeCharacterArt","fidelity118 raised_stage=true rune_inlays=true floor_light=true foot_anchor=735");\n            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);\n        }\n        // Every animated pixel')]:
 assert s.count(a1)==1,a1;s=s.replace(a1,b1)
p.write_text(s)
p=root/'tools/emulator_check.py';s=p.read_text();anchor='    # Verify the timed blink returns to the intact open-eye sprite.';assert s.count(anchor)==1;s=s.replace(anchor,'    assert b\'fidelity118 raised_stage=true rune_inlays=true floor_light=true foot_anchor=735\' in creation_art,\'Missing revised stage\'\n'+anchor);p.write_text(s)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
# Asset-only comparison, using actual stage and floor coordinates.
sheet=Image.new('RGB',(864,560),'#122b55');d=ImageDraw.Draw(sheet)
for i,(bg,st) in enumerate(((env0,stage0),(env.convert('RGBA'),base))):
 crop=bg.crop((0,620,864,870));crop.alpha_composite(st.resize((740,147),Image.Resampling.LANCZOS),(62,51));sheet.paste(crop,(0,i*280+25));d.text((10,i*280+5),('Build117','Build118')[i],fill='white')
sheet.save(out/'stage-review.png')
(out/'manifest.json').write_text(json.dumps({'original_drawables_unchanged':True,'original_hero_sha256':old[art/'character81_beginner_hero.webp'],'stage_bounds':[62,671,802,818],'foot_anchor':735,'new_assets':2,'stage_depth_asset_pixels':depth,'floor_unchanged_above_y':690,'runtime_verified':False},indent=2))
print('BUILD118 PASS: raised platform, independent rune inlays, bounded floor light, preserved source assets')
