"""Build 78: safe hero enlargement, curved gold heading, crystal specular and stronger FX."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
from PIL import Image,ImageFilter
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def smooth(a):
    a=np.clip(a,0,1);return a*a*(3-2*a)
def relight(im,mode):
    a=np.array(im.convert('RGBA'));old=a.copy();rgb=a[:,:,:3].astype(np.float32)
    h,w=a.shape[:2];y,x=np.mgrid[:h,:w].astype(np.float32)
    blue=smooth((rgb[:,:,2]-rgb[:,:,0]-25)/100)
    gold=smooth((rgb[:,:,0]-rgb[:,:,2]-35)/90)
    # Broad reflected light and narrow local highlights: retain painted facets
    # and the transparent edge rather than drawing another outline on top.
    if mode=='banner':
        warm=gold*(.17+.17*np.exp(-((y/h-.20)/.15)**2))*(.55+.45*np.cos(x/w*np.pi*3)**2)
        cold=blue*.15*np.exp(-((y/h-.82)/.18)**2)
    else:
        warm=gold*(.13+.19*np.exp(-((x/w-.15)/.12)**2)+.16*np.exp(-((x/w-.85)/.12)**2))
        cold=blue*(.09+.20*np.exp(-((y/h-.80)/.17)**2)+.13*np.exp(-((x/w-.27)/.16)**2-((y/h-.21)/.23)**2))
    rgb=rgb*(1-warm[:,:,None])+np.array([255,244,200],np.float32)*warm[:,:,None]
    rgb=rgb*(1-cold[:,:,None])+np.array([58,202,255],np.float32)*cold[:,:,None]
    a[:,:,:3]=np.round(np.clip(rgb,0,255)).astype(np.uint8);a[a[:,:,3]==0,:3]=0
    assert np.array_equal(a[:,:,3],old[:,:,3])
    return Image.fromarray(a,'RGBA')
banner=relight(Image.open(art/'character72_banner.webp'),'banner')
play=relight(Image.open(art/'character75_play.webp'),'play')
back=relight(Image.open(art/'character77_back.webp'),'back')
# Keep frame zero and final frame exactly unchanged at every resolution.
# Amplify the independently authored moving golden rim outside the protected
# sword region. Preserve silhouettes, timing and cell allocation.
outputs={'character78_banner.webp':banner,'character78_play.webp':play,'character78_back.webp':back}
for name,w,h in [('compact',240,106),('balanced',320,142),('atlas',389,172)]:
    original=Image.open(art/('character_creation_start_'+name+'.webp')).convert('RGBA')
    assert original.size==(8*w,4*h)
    result=original.copy()
    yy,xx=np.mgrid[:h,:w].astype(np.float32)
    protected=(np.abs(xx/w-.5)<.15)&(yy/h<.50)
    for k in range(1,31):
        x=k%8*w;y=k//8*h
        cell=original.crop((x,y,x+w,y+h));a=np.asarray(cell).astype(np.float32)
        gold=smooth((a[:,:,0]-a[:,:,2]-32)/90)*smooth((a[:,:,1]-55)/100)
        gold*=~protected
        phase=np.sin(np.pi*k/31)**2
        m=Image.fromarray(np.round(a[:,:,3]*gold*phase).astype(np.uint8),'L')
        outer=m.filter(ImageFilter.GaussianBlur(max(1,w/100))).point(lambda v:min(255,round(v*1.5)))
        bloom=Image.new('RGBA',(w,h),(255,173,38,0));bloom.putalpha(outer)
        bloom.alpha_composite(cell)
        # Brighten only existing gold, with exact sword pixels restored.
        b=np.array(bloom)
        gain=gold*phase*.22
        b[:,:,:3]=np.round(b[:,:,:3]*(1-gain[:,:,None])+np.array([255,236,155])*gain[:,:,None]).astype(np.uint8)
        b[protected]=np.asarray(cell)[protected]
        b[b[:,:,3]==0,:3]=0
        result.paste(Image.fromarray(b,'RGBA'),(x,y))
    assert result.crop((0,0,w,h)).tobytes()==original.crop((0,0,w,h)).tobytes()
    assert result.crop((7*w,3*h,8*w,4*h)).tobytes()==original.crop((7*w,3*h,8*w,4*h)).tobytes()
    assert result.tobytes()!=original.tobytes()
    outputs['character78_start_'+name+'.webp']=result
manifest=[]
for name,im in outputs.items():
    p=art/name;assert not p.exists();assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255)
    im.save(p,format='WEBP',lossless=True,method=4)
    with Image.open(p) as check:assert check.size==im.size and check.mode==im.mode
    manifest.append({'asset':name,'size':list(im.size),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source':'independent derivative materials; no screenshot'})
(root/'CHARACTER78_ASSET_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
edit(java/'CharacterReferenceLayout.java',[
('new Box(158,166,706,319)','new Box(158,166,706,303)'),
('new Box(80,320,640,839)','new Box(80,304,640,839)'),
('float w=Math.min(540f,445f*sy/sx);','float w=Math.min(540f,460f*sy/sx);')
])
edit(java/'CharacterCreation.java',[
('R.drawable.character77_banner','R.drawable.character78_banner'),
('R.drawable.character75_play:R.drawable.character77_back','R.drawable.character78_play:R.drawable.character78_back'),
('        board.requestFocus();\n        setOnApplyWindowInsetsListener','''        android.util.Log.i("GembladeCharacterArt","fidelity78 curved_gold=true hero_height_limit=460 crystal_specular=true");
        board.requestFocus();
        setOnApplyWindowInsetsListener''')
])
edit(java/'CharacterStartEffect.java',[
('R.drawable.character_creation_start_compact:next==1?R.drawable.character_creation_start_balanced:R.drawable.character_creation_start_atlas','R.drawable.character78_start_compact:next==1?R.drawable.character78_start_balanced:R.drawable.character78_start_atlas'),
('        android.util.Log.i(TAG,"scheduler74=restored_vsync_callback");','        android.util.Log.i(TAG,"scheduler74=restored_vsync_callback");\n        android.util.Log.i(TAG,"fidelity78 gold_bloom=true sword_pixels_preserved=true");')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items())
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==6
print('BUILD78 PASS: six independent variants, preserved idle/swords and old resource hashes')
