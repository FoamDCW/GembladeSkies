"""Build 73: remove nonlinear sky warping, illuminate independent materials,
and request FX redraw directly at vsync. Existing resources remain unchanged."""
from pathlib import Path
import sys,hashlib,json
import numpy as np
import cv2
from PIL import Image
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def smooth(a):
    a=np.clip(a,0,1);return a*a*(3-2*a)
def mix(a,b,m):return a*(1-m[:,:,None])+b*m[:,:,None]
def remap(a,x,y):return cv2.remap(a,x.astype(np.float32),y.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)
# Replace the distorted central sky with a single uniform-scale translation
# of the original UI-free loading painting. Keep the independent outer arches,
# terrace and foreground; no reference screenshot is used.
loading=np.asarray(Image.open(art/'game_loading_sky.webp').convert('RGB').resize((864,1536),Image.Resampling.LANCZOS))
env=np.asarray(Image.open(art/'character71_environment.webp').convert('RGB')).copy()
assert env.shape==(1536,864,3)
Y,X=np.mgrid[:735,:864].astype(np.float32)
base=remap(loading,(X+70)/.94,(Y+12)/.94)
side=env[:735].astype(np.float32)
m=np.maximum(smooth((178-X)/80),smooth((X-686)/80))
base=mix(base,side,m)
base[-35:]=mix(base[-35:],side[-35:],smooth(np.arange(35,dtype=np.float32)[:,None]/34)*np.ones((1,864),np.float32))
env[:735]=np.clip(base,0,255).astype(np.uint8)
environment=Image.fromarray(env,'RGB')
# Enhance actual painted rune inlays, preserving gold/alpha/geometry.
stage=Image.open(art/'character71_stage.webp').convert('RGBA')
assert stage.size==(864,220)
a=np.array(stage);rgb=a[:,:,:3].astype(np.float32)
Y,X=np.mgrid[:220,:864].astype(np.float32)
r=np.sqrt(((X-431.5)/431)**2+((Y-104)/103)**2)
blue=np.clip((rgb[:,:,2]-rgb[:,:,0]-18)/100,0,1)
mask=blue*smooth((.87-r)/.18)*.21
rgb=mix(rgb,np.broadcast_to([77,193,255],rgb.shape),mask)
a[:,:,:3]=np.round(np.clip(rgb,0,255)).astype(np.uint8)
assert np.array_equal(a[:,:,3],np.asarray(stage)[:,:,3])
stage=Image.fromarray(a,'RGBA')
# Independent crystal button art: brighten blue facets, not native labels,
# gold rim, transparent silhouette, or the existing animated sword atlas.
button=Image.open(art/'character70_play.webp').convert('RGBA')
assert button.size==(389,146)
a=np.array(button);rgb=a[:,:,:3].astype(np.float32)
Y,X=np.mgrid[:146,:389].astype(np.float32)
blue=smooth((rgb[:,:,2]-rgb[:,:,0]-20)/95)
bloom=np.exp(-((Y-104)/45)**2)*np.exp(-((X-194)/150)**2)
mask=blue*(.10+.18*bloom)*(a[:,:,3]/255)
rgb=mix(rgb,np.broadcast_to([22,180,255],rgb.shape),mask)
a[:,:,:3]=np.round(np.clip(rgb,0,255)).astype(np.uint8)
assert np.array_equal(a[:,:,3],np.asarray(button)[:,:,3])
button=Image.fromarray(a,'RGBA')
outputs={'character73_environment.webp':environment,'character73_stage.webp':stage,'character73_play.webp':button}
manifest=[]
for name,im in outputs.items():
    p=art/name;assert not p.exists();im.save(p,format='WEBP',lossless=True,method=4)
    with Image.open(p) as check:assert check.size==im.size and check.mode==im.mode
    manifest.append({'asset':name,'size':list(im.size),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source':'isolated derivative artwork, no reference screenshot'})
(root/'CHARACTER73_ASSET_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
edit(java/'CharacterCreation.java',[
('R.drawable.character71_environment,o','R.drawable.character73_environment,o'),
('R.drawable.character71_stage,o','R.drawable.character73_stage,o'),
('R.drawable.character70_play:R.drawable.character70_back','R.drawable.character73_play:R.drawable.character70_back'),
('        board.requestFocus();\n        setOnApplyWindowInsetsListener','        android.util.Log.i("GembladeCharacterArt","fidelity73 uniform_sky=true luminous_stage=true crystal_light=true");\n        board.requestFocus();\n        setOnApplyWindowInsetsListener')
])
# Avoid the extra postOnAnimation(runnable)->invalidate() hop. The View
# framework coalesces direct frame-aligned invalidations. A queued invalidation
# is harmless after cancellation: onDraw never reschedules if stopped/released.
edit(java/'CharacterStartEffect.java',[
('    private final Runnable redraw=()->{if(running&&!released)invalidate();};\n',''),
('        removeCallbacks(finish);removeCallbacks(redraw);','        removeCallbacks(finish);'),
('released=true;cancel();removeCallbacks(finish);removeCallbacks(redraw);','released=true;cancel();removeCallbacks(finish);'),
('@Override protected void onDetachedFromWindow(){cancel();removeCallbacks(redraw);super.onDetachedFromWindow();}','@Override protected void onDetachedFromWindow(){cancel();super.onDetachedFromWindow();}'),
('        android.util.Log.i(TAG,"scheduler=vsync_guarded duration_ms="+DURATION_MS);','        android.util.Log.i(TAG,"scheduler=vsync_guarded duration_ms="+DURATION_MS);\n        android.util.Log.i(TAG,"scheduler73=direct_vsync_invalidation");'),
('''            // One pending callback, synchronized to the display cadence.
            // The original time-indexed atlas remains authoritative: never
            // slow the animation to show all cells or accumulate missed work.
            removeCallbacks(redraw);
            if(index<COUNT-1)postOnAnimation(redraw);''','''            // Request the next drawing traversal directly at vsync.
            // Absolute time indexing and the independent completion timer stay.
            if(index<COUNT-1)postInvalidateOnAnimation();''')
])
fx=(java/'CharacterStartEffect.java').read_text(encoding='utf-8')
for s in ('if(released||dst.isEmpty()||atlas==null)return;','if(running&&!released){','atlas=null;completion=null;tier=-1;','postDelayed(finish,DURATION_MS);'):
    assert s in fx,s
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items())
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==3
print('BUILD73 PASS: uniform-scale sky, brighter independent stage/button art, direct vsync invalidation')
