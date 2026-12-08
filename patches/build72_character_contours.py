"""Build 72: reference-shaped gold crest, cleaned hero contour, native typography
and reduced redundant software draws. New resources only; no flattened UI."""
from pathlib import Path
import sys,hashlib,json
import numpy as np
import cv2
from PIL import Image,ImageDraw
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def smooth(a):
    a=np.clip(a,0,1);return a*a*(3-2*a)
def curve(a,b,c,d,n=24):
    return [tuple((1-t)**3*np.array(a)+3*(1-t)**2*t*np.array(b)+3*(1-t)*t*t*np.array(c)+t**3*np.array(d)) for t in np.linspace(0,1,n)]
def mask(size,points):
    w,h=size;im=Image.new('L',(w*3,h*3));d=ImageDraw.Draw(im)
    d.polygon([(round(x*3),round(y*3)) for x,y in points],fill=255)
    return np.asarray(im.resize(size,Image.Resampling.LANCZOS)).astype(np.float32)/255
def rgba(rgb,a):
    return Image.fromarray(np.clip(np.dstack([rgb,a*255]),0,255).astype(np.uint8),'RGBA')
def colors(t,stops):
    return np.stack([np.interp(t,np.linspace(0,1,len(stops)),[c[i] for c in stops]) for i in range(3)],axis=-1)
def metallic(m,bevel=14):
    dist=cv2.distanceTransform((m>.45).astype(np.uint8),cv2.DIST_L2,5)
    dy,dx=np.gradient(dist);norm=np.maximum(.01,np.hypot(dx,dy))
    light=np.clip(.48-.34*dy/norm-.17*dx/norm,0,1)
    z=np.clip(dist/bevel,0,1)
    t=np.clip(np.interp(z,[0,.10,.24,.39,.55,.77,1],[.17,.77,.99,.37,.66,.88,.43])*.84+light*.24,0,1)
    return rgba(colors(t,[(65,27,7),(135,65,12),(205,132,35),(248,191,78),(255,231,154),(255,251,222)]),m)
def jewel(dst,x,y,r):
    p=[(x,y-r),(x+r*.73,y),(x,y+r),(x-r*.73,y)]
    dst.alpha_composite(metallic(mask(dst.size,p),max(3,r*.37)))
    r*=.72;p=[(x,y-r),(x+r*.73,y),(x,y+r),(x-r*.73,y)]
    d=ImageDraw.Draw(dst)
    for i,col in enumerate([(194,255,255,255),(39,206,255,255),(8,70,178,255),(18,145,232,255)]):
        d.polygon([(x,y),p[i],p[(i+1)%4]],fill=col)
    d.line(p+[p[0]],fill=(149,241,255,255),width=1)
# New curved heading silhouette; full metal relief is independent of text.
w,h=548,153
a=curve((274,4),(249,26),(230,29),(198,25))
a+=curve((198,25),(166,23),(145,25),(111,17))
a+=curve((111,17),(126,37),(95,35),(70,42))
a+=curve((70,42),(52,49),(34,43),(18,35))
a+=curve((18,35),(32,58),(18,70),(3,76.5))
left=a+[(x,h-y) for x,y in reversed(a)]
outer=left+[(w-x,y) for x,y in reversed(left)]
m=mask((w,h),outer)
banner=metallic(m,16)
# Deep-blue inset with gently flared corners, not a straight hexagon.
p=curve((274,29),(243,18),(218,39),(184,39))
p+=curve((184,39),(145,36),(101,31),(73,51))
p+=curve((73,51),(55,58),(51,67),(35,76.5))
p=p+[(x,h-y) for x,y in reversed(p)]
p=p+[(w-x,y) for x,y in reversed(p)]
inner=mask((w,h),p)
y,x=np.mgrid[:h,:w].astype(np.float32)
d=cv2.distanceTransform((inner>.45).astype(np.uint8),cv2.DIST_L2,5)
t=np.clip(.18+.22*np.exp(-((y/h-.1)/.24)**2)+.31*np.exp(-((d-2)/2.7)**2)+.10*np.exp(-((y/h-.88)/.13)**2),0,1)
banner.alpha_composite(rgba(colors(t,[(3,17,60),(5,44,111),(13,103,190),(85,204,253)]),inner))
for sx in (-1,1):
    for sy in (-1,1):
        def q(u,v):return(274+sx*u,76.5+sy*v)
        wing=curve(q(14,49),q(35,67),q(74,63),q(116,50))+curve(q(116,50),q(75,47),q(42,42),q(14,49))
        banner.alpha_composite(metallic(mask((w,h),wing),8))
jewel(banner,274,23,18);jewel(banner,43,76,15);jewel(banner,505,76,15)
# A newly authored raised corner ornament layer on the existing independent panel.
panel=Image.open(art/'character70_panel.webp').convert('RGBA');assert panel.size==(814,631)
for x,y,sx,sy in [(27,56,1,1),(787,56,-1,1),(27,575,1,-1),(787,575,-1,-1)]:
    def q(u,v):return(x+sx*u,y+sy*v)
    wing=curve(q(1,4),q(11,-37),q(65,-26),q(115,-16))+curve(q(115,-16),q(55,-7),q(26,10),q(1,4))
    panel.alpha_composite(metallic(mask(panel.size,wing),11))
    wing=curve(q(1,4),q(-12,35),q(6,63),q(7,98))+curve(q(7,98),q(20,57),q(17,26),q(1,4))
    panel.alpha_composite(metallic(mask(panel.size,wing),10))
    jewel(panel,x+sx*10,y+sy*4,14)
# Remove only identified cyan fringe near the right contour, not blue cape,
# eye, gems or sword. Retain all interior pixels and original dimensions.
hero=Image.open(art/'character71_hero.webp').convert('RGBA');assert hero.size==(482,498)
a=np.array(hero);old=a.copy()
rgb=a[:,:,:3];hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)
Y,X=np.mgrid[:498,:482]
dist=cv2.distanceTransform((a[:,:,3]>90).astype(np.uint8),cv2.DIST_L2,5)
region=((X>=407)&(Y>=117)&(Y<=187))|((X>=420)&(Y>=192)&(Y<=243))|((X>=445)&(Y>=345)&(Y<=401))
cyan=(hsv[:,:,0]>=83)&(hsv[:,:,0]<=112)&(hsv[:,:,1]>=18)&(rgb[:,:,2].astype(int)>rgb[:,:,0].astype(int)+8)
fringe=region&cyan&(dist<10)&(a[:,:,3]>0)
a[:,:,3][fringe]=np.round(a[:,:,3][fringe]*smooth(dist[fringe]/10)).astype(np.uint8)
a[a[:,:,3]==0,:3]=0
assert np.array_equal(a[73:117,314:404],old[73:117,314:404])
assert np.count_nonzero(a[:,:,3]!=old[:,:,3])<3000
hero=Image.fromarray(a,'RGBA')
outputs={'character72_banner.webp':banner,'character72_panel.webp':panel,'character72_hero.webp':hero}
manifest=[]
for name,im in outputs.items():
    p=art/name;assert not p.exists();assert im.getchannel('A').getextrema()==(0,255)
    im.save(p,format='WEBP',lossless=True,method=4)
    with Image.open(p) as check:assert check.size==im.size and check.mode=='RGBA'
    manifest.append({'asset':name,'size':list(im.size),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source':'independent authored relief or existing hero contour refinement'})
(root/'CHARACTER72_ASSET_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
edit(java/'CharacterReferenceLayout.java',[
('float w=Math.min(530f,480f*sy/sx);','float w=Math.min(535f,490f*sy/sx);'),
('return new HeroPlacement(353f-w*.5f,769f-h*430f/498f,w,h);','return new HeroPlacement(365f-w*.5f,769f-h*430f/498f,w,h);')
])
edit(java/'CharacterCreation.java',[
('R.drawable.character70_banner','R.drawable.character72_banner'),
('R.drawable.character70_panel','R.drawable.character72_panel'),
('R.drawable.character71_hero,o','R.drawable.character72_hero,o'),
('board.place(banner,BANNER,58,0);','board.place(banner,BANNER,65,0);'),
('board.place(heading,HEADING,51,0);','board.place(heading,HEADING,60,0);'),
('board.place(backButton,BACK,47,4);board.place(play,PLAY,49,0);','board.place(backButton,BACK,52,4);board.place(play,PLAY,58,0);'),
('if(motionAllowed)scene.setActive(false);','if(motionAllowed){scene.setActive(false);scene.beginFxWindow();}'),
('savedStatus();scene.setActive(motionAllowed);','scene.endFxWindow();savedStatus();scene.setActive(motionAllowed);'),
('private int loggedW=-1,loggedH=-1;','private int loggedW=-1,loggedH=-1,styleW=-1,styleH=-1;'),
('setMeasuredDimension(w,h);float s=Math.min(scale(w),h/(float)HEIGHT);','setMeasuredDimension(w,h);float s=Math.min(scale(w),h/(float)HEIGHT);\n            boolean stylesChanged=w!=styleW||h!=styleH;styleW=w;styleH=h;'),
('if(v instanceof TextView t){','if(stylesChanged&&v instanceof TextView t){'),
('if(item.box()==RULE_ONE||item.box()==RULE_TWO){','if(item.box()==RULE_ONE||item.box()==RULE_TWO||item.box()==BANNER||item.box()==HEADING||item.box()==PLAY){'),
('private boolean active;\n        private long accumulated,start;','private boolean active,fxWindow;\n        private int fxDraws,fxRejected;\n        private final Rect clip=new Rect();\n        private long accumulated,start;'),
('        private static long bytes(Bitmap b){','''        void beginFxWindow(){fxWindow=true;fxDraws=0;fxRejected=0;}
        void endFxWindow(){
            if(!fxWindow)return;fxWindow=false;
            android.util.Log.i("GembladeCharacterArt","fx_scene_work draws="+fxDraws+" rejected="+fxRejected);
        }
        private static long bytes(Bitmap b){'''),
('setActive(false);released=true;removeCallbacks(redraw);','setActive(false);endFxWindow();released=true;removeCallbacks(redraw);'),
('if(released||sx<=0||sy<=0||placement==null)return;\n            paint.setShader(null);','''if(released||sx<=0||sy<=0||placement==null)return;
            // During button-only invalidation, the dynamic scene above the panel
            // does not intersect the dirty clip. Avoid all cloud/hero/rune draws.
            if(!active&&c.getClipBounds(clip)&&clip.top>=Math.ceil(860*sy)){
                if(fxWindow)fxRejected++;
                return;
            }
            if(fxWindow)fxDraws++;
            paint.setShader(null);'''),
('        board.requestFocus();\n        setOnApplyWindowInsetsListener','        android.util.Log.i("GembladeCharacterArt","fidelity72 curved_banner=true contour_refined=true style_cache=true clipped_scene=true");\n        board.requestFocus();\n        setOnApplyWindowInsetsListener')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Existing resource changed'
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==3
print('BUILD72 PASS: independent curved banner, corner relief, hero contour, cached style and dirty clip guard')
