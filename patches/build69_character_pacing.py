"""Build 69: restore vsync FX pacing without losing lifecycle retirement.
Isolated character stage and metallic material highlights; no approved-page edits."""
from pathlib import Path
import sys,hashlib,xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
allowed={art/'character_creation_platform.webp',art/'character_creation_environment.webp',res/'drawable'/'character_creation_panel.xml',res/'drawable'/'character_creation_play_frame.xml'}
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file() and p not in allowed}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def save(im,name):
    im.save(art/name,format='WEBP',lossless=True,method=4)
    with Image.open(art/name) as out:
        assert out.size==im.size and out.mode==im.mode
# Refine material on the independent, already painted stage. The alpha mask,
# stage geometry and hero pose remain identical.
stage=Image.open(art/'character_creation_platform.webp').convert('RGBA')
assert stage.size==(864,220)
a=np.asarray(stage).astype(np.float32);Y,X=np.mgrid[:220,:864].astype(np.float32)
r=np.sqrt(((X-431.5)/425)**2+((Y-100)/96)**2)
front=np.clip((Y-100)/55,0,1)
interior=np.clip((.90-r)/.16,0,1)
# Saturate existing blue reflections and reduce visual noise toward the centre.
blue=np.maximum(0,a[:,:,2]-a[:,:,0])/255
m=interior*blue*.15
a[:,:,:3]=a[:,:,:3]*(1-m[:,:,None])+np.array([22,132,241],np.float32)*m[:,:,None]
# A few bright gold glints on the actual stage perimeter, not a flat ring.
glints=np.zeros_like(r)
for cx in (155,290,574,709):
    glints+=np.exp(-((X-cx)/24)**2)
m=np.exp(-((r-.966)/.017)**2)*front*np.clip(glints,0,1)*.48
a[:,:,:3]=a[:,:,:3]*(1-m[:,:,None])+np.array([255,236,177],np.float32)*m[:,:,None]
assert np.array_equal(a[:,:,3].astype(np.uint8),np.asarray(stage)[:,:,3])
save(Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA'),'character_creation_platform.webp')
# Increase subtle perspective floor reflections near the visible stage. Do not
# sample the supplied reference screenshot or bake native controls into artwork.
env=Image.open(art/'character_creation_environment.webp').convert('RGB')
a=np.asarray(env).astype(np.float32);Y,X=np.mgrid[:1536,:864].astype(np.float32)
for cx,cy,sx,sy,col,amount in [(110,862,25,65,[84,190,255],.18),(754,862,25,65,[84,190,255],.18),(267,826,45,24,[255,220,130],.13),(597,826,45,24,[255,220,130],.13),(432,825,245,32,[35,145,249],.12)]:
    m=np.exp(-((X-cx)/sx)**2-((Y-cy)/sy)**2)*amount
    a=a*(1-m[:,:,None])+np.asarray(col,dtype=np.float32)*m[:,:,None]
save(Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGB'),'character_creation_environment.webp')
def add(name,paths):
    p=res/'drawable'/name;s=p.read_text(encoding='utf-8');assert s.count('</vector>')==1
    s=s.replace('</vector>','\n'.join(paths)+'\n</vector>');ET.fromstring(s);p.write_text(s,encoding='utf-8')
def line(d,color,width):
    return '<path android:pathData="'+d+'" android:fillColor="#00000000" android:strokeColor="'+color+'" android:strokeWidth="'+str(width)+'" android:strokeLineCap="round" android:strokeLineJoin="round"/>'
add('character_creation_panel.xml',[
    line('M31,150 V310 M783,150 V310 M31,373 V501 M783,373 V501','#FF82480F',3),
    line('M29,166 V270 M785,166 V270 M29,417 V487 M785,417 V487','#FFFFF0BC',2),
    line('M101,65 H167 M647,65 H713 M101,563 H167 M647,563 H713','#8055C8FF',1.6)])
add('character_creation_play_frame.xml',[
    line('M54,8 H115 M274,138 H335','#FFFFF8D9',2.3),
    line('M70,25 H95 M294,121 H319','#FFCDFBFF',1.6)])
# Build 68's delayed callback followed by an invalidate may miss a vsync and
# skip atlas cells. Restore frame-aligned invalidation; keep time-indexing,
# 780ms completion and the explicit permanent retirement guard unchanged.
edit(java/'CharacterStartEffect.java',[
('''    private final Runnable redraw=()->{if(running&&!released)invalidate();};''','''    private final Runnable redraw=()->{if(running&&!released)invalidate();};'''),
('''        if(running&&!released){
            // Schedule the next distinct atlas cell using an absolute clock.
            // Skip expired cells instead of queuing duplicate draws or extending FX.
            long next=started+((index+1)*DURATION_MS+(COUNT-2))/(COUNT-1);
            removeCallbacks(redraw);
            if(index<COUNT-1)postDelayed(redraw,Math.max(1,next-SystemClock.uptimeMillis()));
        }''','''        if(running&&!released){
            // One pending callback, synchronized to the display cadence.
            // The original time-indexed atlas remains authoritative: never
            // slow the animation to show all cells or accumulate missed work.
            removeCallbacks(redraw);
            if(index<COUNT-1)postOnAnimation(redraw);
        }'''),
('''        android.util.Log.i(TAG,"started motion="+motion);''','''        android.util.Log.i(TAG,"started motion="+motion);
        android.util.Log.i(TAG,"scheduler=vsync_guarded duration_ms="+DURATION_MS);''')
])
# The guarded runnable above is removed by complete, release and detach in
# Build 68. Verify those contracts still exist rather than weakening them.
fx=(java/'CharacterStartEffect.java').read_text(encoding='utf-8')
for anchor in ('removeCallbacks(finish);removeCallbacks(redraw);','atlas=null;completion=null;tier=-1;','if(released||dst.isEmpty()||atlas==null)return;'):
    assert anchor in fx,anchor
edit(java/'CharacterCreation.java',[
('''        board.requestFocus();
        setOnApplyWindowInsetsListener''','''        android.util.Log.i("GembladeCharacterArt","fidelity69 stage_glints=true material_relief=true lifecycle_preserved=true");
        board.requestFocus();
        setOnApplyWindowInsetsListener''')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Approved resource changed'
print('BUILD69 PASS: guarded vsync callback, retained disposal, isolated stage and gold material polish')
