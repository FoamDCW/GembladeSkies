"""Use the exact Beginner sprite; clean button bevels and align effect to the frame."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
load=lambda n:Image.open(art/n).convert('RGBA')
hero=load('character81_beginner_hero.webp');assert hero.size==(482,498)
assert old[art/'character81_beginner_hero.webp']=='8b7dcaf27af3c350c85c52cf7f6a9c799015cf1f271e77b36ffeb1ebd4350d82'
def repair(im):
    a=np.array(im);h,w=a.shape[:2];b=a.copy();cx=w//2;cy=h//2
    # Restore interrupted lower bevel from neighboring columns, including alpha.
    for x in range(cx-3,cx+4):
        f=(x-(cx-4))/8
        b[h-15:,x]=np.round(a[h-15:,cx-4]*(1-f)+a[h-15:,cx+4]*f).astype(np.uint8)
    # Remove short bright horizontal strokes at side points, without changing silhouette.
    for y in range(cy-2,cy+3):
        f=(y-(cy-3))/6
        for lo,hi in ((0,30),(w-30,w)):
            ok=(a[y,lo:hi,3]>200)&(a[cy-3,lo:hi,3]>200)&(a[cy+3,lo:hi,3]>200)
            rgb=np.round(a[cy-3,lo:hi,:3]*(1-f)+a[cy+3,lo:hi,:3]*f).astype(np.uint8)
            b[y,lo:hi,:3][ok]=rgb[ok]
    return Image.fromarray(b,'RGBA')
back0=load('character78_back.webp');play0=load('character78_play.webp');back=repair(back0);play=Image.new('RGBA',play0.size)
play.alpha_composite(repair(play0).resize((357,134),Image.Resampling.LANCZOS),(16,0))
assert back.size==(312,115) and play.size==(389,146)
panel=load('character75_panel.webp');pa=np.array(panel);rgb=pa[:,:,:3].astype(int);gold=(rgb[:,:,0]-rgb[:,:,2]>40)&(rgb[:,:,0]>100)&(pa[:,:,3]>100)
region=gold[1285-839:1431-839,399-25:788-25]
def overlap(im):return int((region&(np.array(im)[:,:,3]>100)).sum())
assert overlap(play0)==302 and overlap(play)==0
for name,im in [('character114_back.webp',back),('character114_play.webp',play)]:im.save(art/name,'WEBP',lossless=True,method=4)
# Keep the crossed-sword idle art byte-exact in visible pixels. Pulse only the
# gold pixels of the newly fitted frame; no independent, offset outline.
full=Image.new('RGBA',(389,172));full.alpha_composite(play,(0,26));a=np.array(full);rgb=a[:,:,:3].astype(float)
metal=np.clip((rgb[:,:,0]-rgb[:,:,2]-40)/100,0,1)*np.clip((rgb[:,:,1]-70)/100,0,1)
for name,w,h in [('compact',240,106),('balanced',320,142),('atlas',389,172)]:
    original=load('character78_start_'+name+'.webp');idle=original.crop((0,0,w,h));last=original.crop((7*w,3*h,8*w,4*h))
    iv,lv=np.array(idle),np.array(last);visible=(iv[:,:,3]>0)|(lv[:,:,3]>0);assert np.array_equal(iv[visible],lv[visible])
    atlas=Image.new('RGBA',(8*w,4*h));m=np.array(idle)[:,:,3]>0
    for k in range(32):
        cell=idle.copy()
        if 0<k<31:
            f=np.sin(np.pi*k/31)**2
            glow=np.zeros_like(a);glow[:,:,:3]=[255,226,142];glow[:,:,3]=np.round(a[:,:,3]*metal*f*.55).astype(np.uint8)
            cell=Image.fromarray(glow,'RGBA').resize((w,h),Image.Resampling.LANCZOS);cell.alpha_composite(idle)
            # Preserve the complete original idle icon (including translucent edge).
            c=np.array(cell);c[m]=np.array(idle)[m];cell=Image.fromarray(c,'RGBA')
        atlas.paste(cell,(k%8*w,k//8*h))
    assert atlas.crop((0,0,w,h)).tobytes()==idle.tobytes()
    assert atlas.crop((7*w,3*h,8*w,4*h)).tobytes()==idle.tobytes()
    assert atlas.crop((3*w,h,4*w,2*h)).tobytes()!=idle.tobytes()
    atlas.save(art/('character114_start_'+name+'.webp'),'WEBP',lossless=True,method=4)
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=java/'CharacterCreation.java';s=p.read_text()
s=replace(s,'R.drawable.character78_play:R.drawable.character78_back','R.drawable.character114_play:R.drawable.character114_back')
s=replace(s,'private Bitmap hero,cloud,plate,blink,reflection;','private Bitmap hero,cloud,plate,reflection;')
s=replace(s,'        private final float[] mesh=new float[(12+1)*(16+1)*2];\n        private final float[] baseMesh=new float[mesh.length],capeWeight=new float[mesh.length/2];\n','')
s=replace(s,'        private long lastClosed=-1;\n','')
s=replace(s,'        private final RectF blinkTarget=new RectF();\n        private long lastBlink=-1;','        private boolean loggedFx;\n        private long lastFxSecond=-1;')
s=replace(s,'            blink=BitmapFactory.decodeResource(getResources(),R.drawable.character81_beginner_blink,o);\n            if(blink==null||blink.getWidth()!=90||blink.getHeight()!=44||!blink.hasAlpha())throw new IllegalStateException("Missing localized eyelid art");\n','')
s=replace(s,'fidelity81 beginner_cloth=true tier=1 user_art=true hero=482x498 blink=90x44 boot_anchor=488 cape=left','fidelity114 beginner_cloth=true direct_bitmap=true hero=482x498 mesh=false blink_overlay=false external_fx=true')
s=replace(s,'bytes(plate)+bytes(blink)+bytes(reflection)','bytes(plate)+bytes(reflection)')
s=replace(s,'plate=null;blink=null;reflection=null;','plate=null;reflection=null;')
a0=s.index('            for(int j=0;j<=16;j++)');a1=s.index('            android.util.Log.i("GembladeCharacterArt","fidelity63',a0);s=s[:a0]+s[a1:]
s=replace(s,'            float breath=1f+(active?.006f*(float)Math.sin(phase/900.0):0f);\n','')
a0=s.index('            c.save();c.scale(1,breath,430,769);');a1=s.index('            c.restore();\n            c.restore();',a0)
s=s[:a0]+'''            // Draw the exact full Beginner bitmap once. All ambient effects are outside the sprite.
            target.set(heroX,heroY,heroX+heroW,heroY+heroH);c.drawBitmap(hero,null,target,paint);
            if(active&&!loggedFx){loggedFx=true;android.util.Log.i("GembladeCharacterArt","direct_hero_fx active=true stage_runes=true cloud=true reflection=true");}
            if(BuildConfig.DEBUG&&active&&phase/1000!=lastFxSecond){lastFxSecond=phase/1000;android.util.Log.i("GembladeCharacterFx","frame phase_ms="+phase);}
'''+s[a1+len('            c.restore();\n'):]
s=replace(s,'t.setPadding(0,Math.round(4*s),0,0);','t.setPadding(0,0,0,Math.round(8*s));')
assert 'drawBitmapMesh(hero' not in s and 'drawBitmap(blink' not in s
p.write_text(s)
p=java/'CharacterStartEffect.java';s=p.read_text();s=replace(s,'R.drawable.character78_start_compact:next==1?R.drawable.character78_start_balanced:R.drawable.character78_start_atlas','R.drawable.character114_start_compact:next==1?R.drawable.character114_start_balanced:R.drawable.character114_start_atlas');s=replace(s,'fidelity78 gold_bloom=true sword_pixels_preserved=true','fidelity114 fitted_rim=true sword_pixels_preserved=true');p.write_text(s)
p=root/'tools/emulator_check.py';s=p.read_text();s=replace(s,"    (OUT/'CHARACTER_ART_RESULT.txt').write_text(","    assert b'fidelity114 beginner_cloth=true direct_bitmap=true hero=482x498 mesh=false blink_overlay=false external_fx=true' in creation_art,'Direct Beginner rendering not initialized'\n    (OUT/'CHARACTER_ART_RESULT.txt').write_text(");p.write_text(s)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
# Asset-only comparison, not an Android screenshot.
sheet=Image.new('RGB',(864,480),'#102453');d=ImageDraw.Draw(sheet)
for i,(bl,pl) in enumerate(((back0,play0),(back,play))):
    base=panel.copy();base.alpha_composite(bl,(84-25,1291-839));base.alpha_composite(pl,(399-25,1285-839));crop=base.crop((0,426,814,631));sheet.paste(crop,(25,22+i*230),crop);d.text((25,5+i*230),('Build 113 original frames','Build 114 fitted frames')[i],fill='white')
sheet.save(out/'frame-review.png')
(out/'manifest.json').write_text(json.dumps({'hero_sha256':old[art/'character81_beginner_hero.webp'],'original_drawables_unchanged':True,'play_panel_gold_overlap_before':overlap(play0),'play_panel_gold_overlap_after':overlap(play),'touch_bounds_unchanged':True,'new_play_art_size':[357,134],'new_assets':5,'runtime_verified':False},indent=2))
print('BUILD114 PASS: direct Beginner art, no mesh/eyelid overlay, gold overlap 302 -> 0, aligned effect and original assets protected')
