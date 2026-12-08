"""Build 66: resolution-adaptive effect atlas and isolated visual polish.
32 frames and 780ms retained. Native inputs and previous screens untouched."""
from pathlib import Path
import sys,hashlib,xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
allowed={art/'character_creation_environment.webp',art/'character_creation_platform.webp',
         res/'drawable'/'character_creation_panel.xml',res/'drawable'/'character_creation_banner.xml',
         res/'drawable'/'character_creation_play_frame.xml'}
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file() and p not in allowed}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def save(im,name):
    im.save(art/name,format='WEBP',lossless=True,method=4)
    with Image.open(art/name) as check:
        assert check.size==im.size and check.mode==im.mode
# Preserve all 32 original poses. Resize cells individually to prevent atlas bleed.
original=Image.open(art/'character_creation_start_atlas.webp').convert('RGBA')
assert original.size==(389*8,172*4)
for w,h,label in [(240,106,'compact'),(320,142,'balanced')]:
    atlas=Image.new('RGBA',(8*w,4*h))
    for k in range(32):
        x=k%8*389;y=k//8*172
        cell=original.crop((x,y,x+389,y+172)).resize((w,h),Image.Resampling.LANCZOS)
        atlas.alpha_composite(cell,(k%8*w,k//8*h))
    assert atlas.crop((0,0,w,h)).tobytes()==atlas.crop((7*w,3*h,8*w,4*h)).tobytes()
    assert atlas.getchannel('A').getextrema()==(0,255)
    save(atlas,'character_creation_start_'+label+'.webp')
# Painted background lighting. Only side architecture and sky get the depth tint,
# retaining the actual reference-derived composition and foreground flowers.
env=Image.open(art/'character_creation_environment.webp').convert('RGB')
rgb=np.asarray(env).astype(np.float32)
Y,X=np.mgrid[0:1536,0:864].astype(np.float32)
right=np.exp(-((X-715)/130)**2-((Y-170)/160)**2)*.11
left=np.exp(-((X-112)/100)**2-((Y-535)/170)**2)*.085
rim=np.exp(-((X-432)/340)**2-((Y-792)/37)**2)*.07
rgb=rgb*(1-right[:,:,None])+np.array([245,231,184],np.float32)*right[:,:,None]
rgb=rgb*(1-left[:,:,None])+np.array([174,212,255],np.float32)*left[:,:,None]
rgb=rgb*(1-rim[:,:,None])+np.array([110,194,255],np.float32)*rim[:,:,None]
save(Image.fromarray(np.clip(rgb,0,255).astype(np.uint8),'RGB'),'character_creation_environment.webp')
# Add specular points to the raised stage; keep exact alpha silhouette.
stage=Image.open(art/'character_creation_platform.webp').convert('RGBA')
a=np.array(stage).astype(np.float32);Y,X=np.mgrid[0:220,0:864].astype(np.float32)
rho=np.sqrt(((X-431.5)/425)**2+((Y-100)/96)**2)
front=np.clip((Y-105)/55,0,1)
shine=np.exp(-((rho-.966)/.013)**2)*front*(.25+.75*np.exp(-((X-220)/105)**2)+.4*np.exp(-((X-665)/95)**2))*.32
shine*=a[:,:,3]/255
a[:,:,:3]=a[:,:,:3]*(1-shine[:,:,None])+np.array([255,239,170],np.float32)*shine[:,:,None]
assert np.array_equal(a[:,:,3].astype(np.uint8),np.asarray(stage)[:,:,3])
save(Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA'),'character_creation_platform.webp')
def stroke(d,color,width):
    return '<path android:pathData="'+d+'" android:fillColor="#00000000" android:strokeColor="'+color+'" android:strokeWidth="'+str(width)+'" android:strokeLineJoin="round" android:strokeLineCap="round"/>'
def add_paths(name,paths):
    p=res/'drawable'/name;s=p.read_text(encoding='utf-8');assert s.count('</vector>')==1
    s=s.replace('</vector>','\n'.join(paths)+'\n</vector>');ET.fromstring(s);p.write_text(s,encoding='utf-8')
add_paths('character_creation_panel.xml',[
    stroke('M65,79 Q84,61 111,61 H184 M630,61 H703 Q730,61 749,79','#A0A8E9FF',1.5),
    stroke('M36,191 V313 M778,191 V313 M36,379 V489 M778,379 V489','#FFFFDEA0',1.5),
    stroke('M53,550 Q63,573 91,576 H159 M655,576 H723 Q751,573 761,550','#FFFFE9AB',2),
    stroke('M391,26 L407,7 L423,26 M391,605 L407,624 L423,605','#FFFFF4CC',2)
])
add_paths('character_creation_banner.xml',[
    stroke('M93,57 H190 M358,57 H455 M106,98 H190 M358,98 H442','#704BD7FF',1.3),
    stroke('M260,24 L274,6 L288,24','#FFF8E2A3',1.8)
])
add_paths('character_creation_play_frame.xml',[
    stroke('M49,15 H340 M49,131 H340','#FFF5CB77',1.5),
    stroke('M73,30 L114,73 L73,116 M316,30 L275,73 L316,116','#803DCAFF',1.5),
    stroke('M144,26 L170,51 M219,95 L245,120','#9093EBFF',1.3)
])
edit(java/'CharacterCreation.java',[
('cache.drawBitmap(platform,null,new RectF(65,704,799,851),paint);','cache.drawBitmap(platform,null,new RectF(72,711,792,853),paint);'),
('''        board.requestFocus();
        setOnApplyWindowInsetsListener''','''        android.util.Log.i("GembladeCharacterArt","fidelity66 stage=72,711,792,853 adaptive_atlas=true");
        board.requestFocus();
        setOnApplyWindowInsetsListener''')
])
# Anchor boots at reference y=769, retain safe banner/panel bounds and physical aspect.
edit(java/'CharacterReferenceLayout.java',[
('return new HeroPlacement(353f-w*.5f,760f-h*430f/498f,w,h);','return new HeroPlacement(353f-w*.5f,769f-h*430f/498f,w,h);')
])
edit(java/'CharacterCreation.java',[
('c.save();c.scale(1,breath,430,760);','c.save();c.scale(1,breath,430,769);')
])
# Select atlas by measured physical button width, not density or keyboard height.
# A single bitmap remains referenced; full-resolution asset is retained for large displays.
edit(java/'CharacterStartEffect.java',[
('private static final int W=389,H=172,COUNT=32;','private static final int COUNT=32;\n    private int cellW,cellH,tier=-1;'),
('private final Bitmap atlas;','private Bitmap atlas;'),
('''        BitmapFactory.Options options=new BitmapFactory.Options();options.inScaled=false;
        atlas=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_start_atlas,options);
        if(atlas==null||atlas.getWidth()!=W*8||atlas.getHeight()!=H*4||!atlas.hasAlpha())
            throw new IllegalStateException("Invalid independent Start Playing atlas");
        android.util.Log.i(TAG,"atlas_ready cells=32 cell=389x172 native_button=true");''','''    }
    private void prepareAtlas(int width){
        int next=width<=300?0:width<=520?1:2;
        if(tier==next&&atlas!=null)return;
        int w=next==0?240:next==1?320:389,h=next==0?106:next==1?142:172;
        int resource=next==0?R.drawable.character_creation_start_compact:next==1?R.drawable.character_creation_start_balanced:R.drawable.character_creation_start_atlas;
        BitmapFactory.Options options=new BitmapFactory.Options();options.inScaled=false;
        Bitmap decoded=BitmapFactory.decodeResource(getResources(),resource,options);
        if(decoded==null||decoded.getWidth()!=w*8||decoded.getHeight()!=h*4||!decoded.hasAlpha())
            throw new IllegalStateException("Invalid adaptive Start Playing atlas");
        atlas=decoded;cellW=w;cellH=h;tier=next;
        android.util.Log.i(TAG,"atlas_ready cells=32 cell="+w+"x"+h+" native_button=true bytes="+atlas.getAllocationByteCount()+" tier="+tier+" width="+width);'''),
('super.onSizeChanged(w,h,oldw,oldh);dst.set(0,0,w,h);','super.onSizeChanged(w,h,oldw,oldh);dst.set(0,0,w,h);\n        if(w>0&&h>0)prepareAtlas(w);'),
('if(dst.isEmpty())return;','if(dst.isEmpty()||atlas==null)return;'),
('''        int x=(index%8)*W,y=(index/8)*H;
        src.set(x,y,x+W,y+H);''','''        int x=(index%8)*cellW,y=(index/8)*cellH;
        src.set(x,y,x+cellW,y+cellH);''')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Approved resource changed'
print('BUILD66_ART PASS: adaptive 32-cell atlas, retained full size tier, isolated gold and stage highlights')
