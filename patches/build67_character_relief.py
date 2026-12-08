"""Build 67: stronger independent FX bloom, curved metal relief and scene contact light."""
from pathlib import Path
import sys,hashlib,xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
atlas_names=['character_creation_start_atlas.webp','character_creation_start_compact.webp','character_creation_start_balanced.webp']
allowed={art/n for n in atlas_names+['character_creation_environment.webp','character_creation_platform.webp']}
allowed.update(res/'drawable'/n for n in ['character_creation_panel.xml','character_creation_banner.xml','character_creation_play_frame.xml'])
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
# Brighten ONLY the independently authored gold rim in the animated cells.
# Preserve the native label, sword silhouettes and byte-identical idle pose pixels.
W,H=389,172
original=Image.open(art/atlas_names[0]).convert('RGBA')
assert original.size==(8*W,4*H)
enhanced=Image.new('RGBA',original.size)
for k in range(32):
    x=k%8*W;y=k//8*H
    cell=original.crop((x,y,x+W,y+H))
    if 0<k<31:
        a=np.array(cell).astype(np.float32)
        yy,xx=np.mgrid[:H,:W]
        # Exclude the centre crest; preserve original sword pixels when compositing.
        sword_region=(abs(xx-W/2)<52)&(yy<80)
        gold=(a[:,:,0]>190)&(a[:,:,1]>80)&(a[:,:,2]<210)&(~sword_region)
        mask=Image.fromarray(np.round(a[:,:,3]*gold).astype(np.uint8),'L')
        outer=mask.filter(ImageFilter.GaussianBlur(5)).point(lambda v:min(255,round(v*1.5)))
        bloom=Image.new('RGBA',(W,H),(255,166,23,0));bloom.putalpha(outer)
        inner=mask.filter(ImageFilter.GaussianBlur(1.8)).point(lambda v:min(255,round(v*.68)))
        core=Image.new('RGBA',(W,H),(255,227,139,0));core.putalpha(inner)
        bloom.alpha_composite(core);bloom.alpha_composite(cell)
        # Exact protected crest pixels; retain the existing motion.
        patch=Image.fromarray(sword_region.astype(np.uint8)*255,'L')
        bloom.paste(cell,(0,0),patch);cell=bloom
    enhanced.paste(cell,(x,y))
assert enhanced.crop((0,0,W,H)).tobytes()==original.crop((0,0,W,H)).tobytes()
assert enhanced.crop((7*W,3*H,8*W,4*H)).tobytes()==original.crop((7*W,3*H,8*W,4*H)).tobytes()
assert enhanced.tobytes()!=original.tobytes()
save(enhanced,atlas_names[0])
for w,h,name in [(240,106,atlas_names[1]),(320,142,atlas_names[2])]:
    atlas=Image.new('RGBA',(8*w,4*h))
    for k in range(32):
        x=k%8*W;y=k//8*H
        cell=enhanced.crop((x,y,x+W,y+H)).resize((w,h),Image.Resampling.LANCZOS)
        atlas.paste(cell,(k%8*w,k//8*h))
    assert atlas.crop((0,0,w,h)).tobytes()==atlas.crop((7*w,3*h,8*w,4*h)).tobytes()
    assert atlas.getchannel('A').getextrema()==(0,255)
    save(atlas,name)
# Perspective reflections below the stage, independent of native panels.
env=Image.open(art/'character_creation_environment.webp').convert('RGB')
a=np.asarray(env).astype(np.float32)
Y,X=np.mgrid[:1536,:864].astype(np.float32)
focus=np.clip((Y-735)/50,0,1)*np.clip((1490-Y)/180,0,1)
lights=[(95,805,25,90,[105,190,247],.19),(768,805,25,90,[105,190,247],.19),
        (175,846,34,46,[255,212,122],.20),(685,846,34,46,[255,212,122],.20),
        (432,819,235,38,[47,147,247],.15),(432,1480,185,38,[84,163,240],.09)]
for cx,cy,sx,sy,col,amount in lights:
    m=np.exp(-((X-cx)/sx)**2-((Y-cy)/sy)**2)*focus*amount
    a=a*(1-m[:,:,None])+np.asarray(col,dtype=np.float32)*m[:,:,None]
save(Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGB'),'character_creation_environment.webp')
# Preserve stage silhouette; darken its lower edge and reinforce gold thickness.
stage=Image.open(art/'character_creation_platform.webp').convert('RGBA')
a=np.asarray(stage).astype(np.float32);Y,X=np.mgrid[:220,:864].astype(np.float32)
r=np.sqrt(((X-431.5)/425)**2+((Y-100)/96)**2)
front=np.clip((Y-120)/70,0,1)
shadow=np.exp(-((r-1.015)/.027)**2)*front*.22
a[:,:,:3]*=1-shadow[:,:,None]
spec=np.exp(-((r-.95)/.009)**2)*front*.23
a[:,:,:3]=a[:,:,:3]*(1-spec[:,:,None])+np.asarray([255,234,156],dtype=np.float32)*spec[:,:,None]
assert np.array_equal(a[:,:,3].astype(np.uint8),np.asarray(stage)[:,:,3])
save(Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA'),'character_creation_platform.webp')
# Sculpted metallic relief in the flat gold corner and crest regions.
def path(d,fill,stroke=None,width=1):
    return '<path android:pathData="'+d+'" android:fillColor="'+fill+'"'+(' android:strokeColor="'+stroke+'" android:strokeWidth="'+str(width)+'" android:strokeLineJoin="round" android:strokeLineCap="round"' if stroke else '')+'/>'
def gradient(d,x,y,x2,y2,colors):
    stops=''.join('<item android:offset="'+str(i/(len(colors)-1))+'" android:color="'+v+'"/>' for i,v in enumerate(colors))
    return '<path android:pathData="'+d+'"><aapt:attr name="android:fillColor"><gradient android:startX="'+str(x)+'" android:startY="'+str(y)+'" android:endX="'+str(x2)+'" android:endY="'+str(y2)+'" android:type="linear">'+stops+'</gradient></aapt:attr></path>'
def add(name,paths):
    p=res/'drawable'/name;s=p.read_text(encoding='utf-8');assert s.count('</vector>')==1
    s=s.replace('</vector>','\n'.join(paths)+'\n</vector>');ET.fromstring(s);p.write_text(s,encoding='utf-8')
metal=['#FFFFF5CA','#FFB06A1B','#FF71330A','#FFFFD67A','#FFFAE9AE']
p=[]
# Draw curved relief inside the existing perimeter, never across the input/text.
for y,sy in [(31,1),(600,-1)]:
    for x,sx in [(63,1),(751,-1)]:
        d=f'M{x-10*sx},{y-10*sy} Q{x+28*sx},{y+7*sy} {x+94*sx},{y+4*sy} Q{x+33*sx},{y+21*sy} {x+11*sx},{y+15*sy} Q{x-7*sx},{y+9*sy} {x-10*sx},{y-10*sy} Z'
        p.append(gradient(d,x-10*sx,y-10*sy,x+16*sx,y+20*sy,metal))
        p.append(path(f'M{x-7*sx},{y-8*sy} Q{x+28*sx},{y+11*sy} {x+81*sx},{y+5*sy}','#00000000','#FFFFF1C1',1.8))
for y,sy in [(38,1),(597,-1)]:
    for sx in [-1,1]:
        d=f'M{407+19*sx},{y} Q{407+49*sx},{y-17*sy} {407+115*sx},{y-5*sy} Q{407+49*sx},{y+6*sy} {407+30*sx},{y+11*sy} Z'
        p.append(gradient(d,407+30*sx,y-12*sy,407+55*sx,y+12*sy,metal))
        p.append(path(f'M{407+23*sx},{y} Q{407+62*sx},{y-9*sy} {407+108*sx},{y-5*sy}','#00000000','#FFFFF0B1',1.6))
add('character_creation_panel.xml',p)
add('character_creation_banner.xml',[
    path('M80,46 Q121,30 196,40 M352,40 Q427,30 468,46','#00000000','#FFFFE8A3',2.6),
    path('M81,49 Q121,35 196,43 M352,43 Q427,35 467,49','#00000000','#FF77400C',2),
    path('M103,108 Q141,115 199,110 M349,110 Q407,115 445,108','#00000000','#FFFFDE92',1.7)])
add('character_creation_play_frame.xml',[
    path('M47,12 H342 M47,134 H342','#00000000','#FFFFF5C8',2),
    path('M58,23 L82,46 L58,73 L82,100 L58,123 M331,23 L307,46 L331,73 L307,100 L331,123','#00000000','#8049DFFF',1.4),
    path('M135,20 L174,53 L194,20 M194,126 L215,94 L254,126','#00000000','#7095EAFF',1.1)])
# Ground the character with a soft contact shadow in the dynamic layer before
# drawing the hero. Placement follows the existing physical aspect calculation.
edit(java/'CharacterCreation.java',[
('private long lastClosed=-1;','''private long lastClosed=-1;
        private final RadialGradient footShadow=new RadialGradient(0,0,1f,new int[]{0x99031732,0x44031732,0x00031732},new float[]{0,.5f,1},Shader.TileMode.CLAMP);'''),
('''            c.save();c.scale(1,breath,430,769);''','''            // Soft contact shadow on the rune plane beneath the actual boots.
            c.save();c.translate(heroX+heroW*.77f,769);c.scale(heroW*.27f,12f);
            paint.setShader(footShadow);paint.setAlpha(255);c.drawCircle(0,0,1,paint);
            paint.setShader(null);c.restore();
            c.save();c.scale(1,breath,430,769);'''),
('''        board.requestFocus();
        setOnApplyWindowInsetsListener''','''        android.util.Log.i("GembladeCharacterArt","fidelity67 relief=true contact_shadow=true enhanced_gold=true");
        board.requestFocus();
        setOnApplyWindowInsetsListener''')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Approved resource changed'
print('BUILD67_ART PASS: stronger gold atlas with original idle, isolated relief and contact light; previous resources protected')
