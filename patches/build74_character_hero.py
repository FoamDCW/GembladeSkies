"""Build 74: install verified standalone character sprite and matching blink,
retarget pose landmarks and restore the Build 69/70 vsync callback."""
from pathlib import Path
import sys,hashlib,shutil,json
from PIL import Image
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
source=Path(__file__).resolve().parent/'character74'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
# Actual binary assets are checked into Git through the Blob API. No fallback
# to an old sprite, external network dependency, or flattened screen image.
specs=[
    ('character74_hero.webp',(482,498),'22b6fba72a4314fea0a445d5524fb1c5058cb06aaaec72c1013b90b3b2d0835f'),
    ('character74_blink.webp',(90,44),'d9c02f07389793f9f8ef56bac245ae8118745c19a4faf73232c2f995ca21d7b7')
]
manifest=[]
for name,size,sha in specs:
    p=source/name
    assert p.is_file(),('Required committed artwork missing',name)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==sha,('Asset hash mismatch',name)
    with Image.open(p) as im:
        assert im.size==size and im.mode=='RGBA',name
        assert im.getchannel('A').getextrema()==(0,255),name
        if name.endswith('hero.webp'):
            bbox=im.getchannel('A').point(lambda v:255 if v>128 else 0).getbbox()
            assert bbox and bbox[0]>=30 and bbox[1]<=12 and bbox[2]<=460 and 480<=bbox[3]<=498,bbox
        else:
            assert im.getchannel('A').getbbox() is not None
    dst=art/name
    assert not dst.exists()
    shutil.copyfile(p,dst)
    manifest.append({'asset':name,'size':list(size),'sha256':sha,
        'source':'new standalone generated chibi hero, normalized without anisotropic scaling' if name.endswith('hero.webp') else 'new manually aligned transparent eyelid layer'})
(root/'CHARACTER74_ASSET_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
# Art canvas is unchanged in size so measured decoded allocation is unchanged.
# Boots are now at y486 instead of y430, and the new cape is farther inward.
edit(java/'CharacterReferenceLayout.java',[
    ('float w=Math.min(535f,490f*sy/sx);','float w=Math.min(510f,435f*sy/sx);'),
    ('return new HeroPlacement(365f-w*.5f,769f-h*430f/498f,w,h);','return new HeroPlacement(351f-w*.5f,769f-h*486f/498f,w,h);')
])
edit(java/'CharacterCreation.java',[
    ('R.drawable.character72_hero,o','R.drawable.character74_hero,o'),
    ('R.drawable.character_creation_blink,o','R.drawable.character74_blink,o'),
    ('if(blink==null||blink.getWidth()!=90||blink.getHeight()!=44||!blink.hasAlpha())throw new IllegalStateException("Missing localized eyelid art");',
     'if(blink==null||blink.getWidth()!=90||blink.getHeight()!=44||!blink.hasAlpha())throw new IllegalStateException("Missing localized eyelid art");\n            if(hero==null||hero.getWidth()!=482||hero.getHeight()!=498||!hero.hasAlpha())throw new IllegalStateException("Missing new independent hero art");'),
    ('cache.drawBitmap(platform,null,new RectF(72,704,792,853),paint);','cache.drawBitmap(platform,null,new RectF(64,698,800,865),paint);'),
    ('capeWeight[k]=Math.max(0,1-Math.abs(u-.14f)/.12f)*Math.max(0,1-Math.abs(v-.61f)/.15f);',
     'capeWeight[k]=Math.max(0,1-Math.abs(u-.20f)/.13f)*Math.max(0,1-Math.abs(v-.55f)/.13f);'),
    ('c.translate(heroX+heroW*.77f,769);c.scale(heroW*.27f,12f);','c.translate(heroX+heroW*.69f,769);c.scale(heroW*.28f,12f);'),
    ('blinkTarget.set(heroX+heroW*314/482f,heroY+heroH*73/498f,\n                    heroX+heroW*404/482f,heroY+heroH*117/498f);',
     'blinkTarget.set(heroX+heroW*300/482f,heroY+heroH*95/498f,\n                    heroX+heroW*390/482f,heroY+heroH*139/498f);'),
    ('            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);\n        }\n        void setActive(boolean value){',
     '            android.util.Log.i("GembladeCharacterArt","fidelity74 standalone_hero=true hero=482x498 blink=90x44 boot_anchor=486 stage=64,698,800,865");\n            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);\n        }\n        void setActive(boolean value){')
])
# Restore the known guarded vsync callback from Build 69/70 rather than
# attempting to optimize another scheduling policy without matched evidence.
edit(java/'CharacterStartEffect.java',[
    ('    private boolean running,released;','    private boolean running,released;\n    private final Runnable redraw=()->{if(running&&!released)invalidate();};'),
    ('        removeCallbacks(finish);\n        Runnable done=completion;','        removeCallbacks(finish);removeCallbacks(redraw);\n        Runnable done=completion;'),
    ('released=true;cancel();removeCallbacks(finish);','released=true;cancel();removeCallbacks(finish);removeCallbacks(redraw);'),
    ('@Override protected void onDetachedFromWindow(){cancel();super.onDetachedFromWindow();}','@Override protected void onDetachedFromWindow(){cancel();removeCallbacks(redraw);super.onDetachedFromWindow();}'),
    ('android.util.Log.i(TAG,"scheduler73=direct_vsync_invalidation");','android.util.Log.i(TAG,"scheduler74=restored_vsync_callback");'),
    ('''            // Request the next drawing traversal directly at vsync.
            // Absolute time indexing and the independent completion timer stay.
            if(index<COUNT-1)postInvalidateOnAnimation();''','''            // Same guarded callback as Build 69/70. One pending callback.
            removeCallbacks(redraw);
            if(index<COUNT-1)postOnAnimation(redraw);''')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Existing resource changed'
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==2
print('BUILD74 PASS: verified binary hero and eyelid, retargeted geometry, restored guarded vsync callback')
