"""Build 62: dedicated character art, correct physical aspect, localized blinking.
No screenshot crops and no edits to title/loading assets.
"""
from pathlib import Path
import sys,hashlib,math
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageOps
root=Path(sys.argv[1])
res=root/'app/src/main/res'
art=res/'drawable-nodpi'
java=root/'app/src/main/java/com/gemblade/skies'
allowed={art/name for name in ('character_creation_hero.webp','character_creation_environment.webp','character_creation_platform.webp')}
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file() and p not in allowed}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def save(im,name):
    p=art/name
    im.save(p,format='WEBP',lossless=True,method=4)
    with Image.open(p) as check:
        assert check.size==im.size and check.mode==im.mode
# Clean only confirmed blue-sky / grass fringe pixels at the silhouette.
hero=Image.open(art/'character_creation_hero.webp').convert('RGBA')
assert hero.size==(482,498),hero.size
a=np.array(hero)
rgb=a[:,:,:3].copy()
hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)
yy,xx=np.indices((498,482))
distance=cv2.distanceTransform((a[:,:,3]>100).astype(np.uint8),cv2.DIST_L2,5)
sky=(hsv[:,:,0]>=93)&(hsv[:,:,0]<=112)&(hsv[:,:,1]>65)&(hsv[:,:,2]>135)&(rgb[:,:,2]>rgb[:,:,0].astype(int)+40)
hair_edge=(yy<155)&((xx<320)|(xx>408)|(yy<35))
grass=(hsv[:,:,0]>=30)&(hsv[:,:,0]<=90)&(hsv[:,:,1]>80)&(yy>415)&(xx>225)&(distance<8)
remove=(sky&hair_edge&(distance<17))|grass
old=a[:,:,3].copy()
a[:,:,3][remove]=0
assert 0<int(np.count_nonzero(old!=a[:,:,3]))<9000
assert np.array_equal(old[73:117,314:404],a[73:117,314:404,3])
save(Image.fromarray(a,'RGBA'),'character_creation_hero.webp')
# Separate, tiny closed-eyelid overlay. Use sampled adjacent skin tones
# rather than inpainting the dark iris; eyebrows and headpiece stay intact.
patch=Image.new('RGBA',(90*3,44*3))
for pts,lash,upper,lower in [
    ([(320,83),(326,77),(337,78),(350,82),(357,89),(354,99),(345,103),(334,102),(325,98),(319,90)],
     [(322,91),(328,94),(335,96),(342,96),(349,94),(354,90)],(205,126,114),(255,201,183)),
    ([(379,99),(383,93),(391,93),(399,98),(401,105),(396,113),(388,115),(381,109)],
     [(382,105),(387,108),(391,109),(396,106),(399,102)],(200,137,126),(255,240,217))]:
    xy=[((x-314)*3,(y-73)*3) for x,y in pts]
    m=Image.new('L',patch.size)
    ImageDraw.Draw(m).polygon(xy,fill=255)
    top=min(y for x,y in xy);bottom=max(y for x,y in xy)
    lid=Image.new('RGBA',patch.size)
    d=ImageDraw.Draw(lid)
    for y in range(top,bottom+1):
        t=(y-top)/max(1,bottom-top)
        col=tuple(round(v+(q-v)*t) for v,q in zip(upper,lower))+(255,)
        d.line((0,y,patch.width,y),fill=col)
    lid.putalpha(m.filter(ImageFilter.GaussianBlur(1.2)))
    patch.alpha_composite(lid)
    ImageDraw.Draw(patch).line([((x-314)*3,(y-73)*3) for x,y in lash],fill=(88,40,39,255),width=5,joint='curve')
blink=patch.resize((90,44),Image.Resampling.LANCZOS)
assert blink.getchannel('A').getextrema()==(0,255)
save(blink,'character_creation_blink.webp')
# Place castle toward the upper right and keep the moon rounder.
original=Image.open(art/'sky_environment.webp').convert('RGB').resize((864,1536),Image.Resampling.LANCZOS)
mirror=ImageOps.mirror(original)
def remap(im,xs,ys):
    x,y=np.meshgrid(np.asarray(xs,dtype=np.float32),np.asarray(ys,dtype=np.float32))
    return np.asarray(cv2.remap(np.asarray(im),x,y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)).astype(np.float32)
x=np.arange(864)
y=np.arange(735)
ymap=np.interp(y,[0,180,380,734],[0,315,650,1190])
xmap=np.interp(x,[0,330,675,863],[0,245,455,863])
upper=remap(mirror,xmap,ymap)
# Original left arch / clouds replace mirrored cliff on the left.
# A broad feather increases only toward the lower scene, preserving the moon.
donor=remap(original,np.minimum(x*.94,490),ymap)
Y,X=np.meshgrid(y,x,indexing='ij')
t=np.clip((Y-335)/205,0,1);t=t*t*(3-2*t)
extent=125+340*t
mix=np.clip((extent-X)/100,0,1);mix=mix*mix*(3-2*mix)
upper=np.clip(upper*(1-mix[:,:,None])+donor*mix[:,:,None],0,255).astype(np.uint8)
env=Image.open(art/'character_creation_environment.webp').convert('RGB')
env.paste(Image.fromarray(upper,'RGB'),(0,0))
# Crossfade scene/floor join behind the separate platform.
env_np=np.array(env)
for row in range(713,735):
    t=(row-713)/22
    env_np[row]=np.round(env_np[row]*(1-t)+env_np[735]*t).astype(np.uint8)
save(Image.fromarray(env_np,'RGB'),'character_creation_environment.webp')
stage=mirror.crop((0,1190,864,1450)).resize((864,200),Image.Resampling.LANCZOS).convert('RGBA')
Y,X=np.mgrid[0:200,0:864]
radius=np.sqrt(((X-431.5)/431.5)**2+((Y-99.5)/99.5)**2)
opacity=np.clip((1-radius)/.085,0,1)
opacity=opacity*opacity*(3-2*opacity)
stage.putalpha(Image.fromarray(np.round(opacity*255).astype(np.uint8)))
save(stage,'character_creation_platform.webp')
edit(java/'CharacterReferenceLayout.java',[
('new Box(280,14,584,158)','new Box(256,12,608,158)'),
('new Box(150,331,566,830)','new Box(150,331,566,830)') if False else ('new Box(132,890,732,978)','new Box(132,887,732,978)')
])
edit(java/'CharacterCreation.java',[
('private final Bitmap hero,cloud,plate;','private final Bitmap hero,cloud,plate,blink;'),
('private final RectF target=new RectF();','private final RectF target=new RectF();\n        private final RectF blinkTarget=new RectF();\n        private long lastBlink=-1;'),
('hero=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_hero,o);','hero=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_hero,o);\n            blink=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_blink,o);\n            if(blink==null||blink.getWidth()!=90||blink.getHeight()!=44||!blink.hasAlpha())throw new IllegalStateException("Missing localized eyelid art");'),
('cache.drawBitmap(platform,null,new RectF(0,670,WIDTH,895),paint);','''cache.drawBitmap(platform,null,new RectF(35,686,829,875),paint);
            // Independent luminous rune circles, positioned in platform perspective.
            paint.setStyle(Paint.Style.STROKE);
            for(int i=0;i<3;i++){
                paint.setColor(0xff4acaff);paint.setAlpha(90);paint.setStrokeWidth(5);
                cache.drawOval(119+i*44,724+i*10,745-i*44,826-i*10,paint);
                paint.setColor(0xffb9f8ff);paint.setAlpha(205);paint.setStrokeWidth(1.8f);
                cache.drawOval(119+i*44,724+i*10,745-i*44,826-i*10,paint);
            }
            for(int i=0;i<24;i++){
                double angle=i*Math.PI/12;
                float x=432+280*(float)Math.cos(angle),y=775+43*(float)Math.sin(angle);
                paint.setColor(0xff94e8ff);paint.setAlpha(150);paint.setStrokeWidth(1.8f);
                cache.drawLine(x,y,432+291*(float)Math.cos(angle),775+46*(float)Math.sin(angle),paint);
            }
            paint.setStyle(Paint.Style.FILL);paint.setAlpha(255);'''),
('''            float breath=1f+(active?.006f*(float)Math.sin(phase/900.0):0f);
            c.save();c.scale(1,breath,430,767);''','''            float breath=1f+(active?.006f*(float)Math.sin(phase/900.0):0f);
            // Uniform physical pixel scale even though the UI board fits independently.
            // The boots stay anchored on the rune plane; the sword extends below them.
            float unit=Math.min(sx,sy);
            float heroW=452f*unit/sx;
            float heroH=heroW*hero.getHeight()/hero.getWidth()*sx/sy;
            float heroX=359f-heroW*.5f,heroY=769f-heroH*(430f/498f);
            c.save();c.scale(1,breath,430,769);'''),
('float x=HERO.l()+u*HERO.width(),yy=HERO.t()+v*HERO.height();','float x=heroX+u*heroW,yy=heroY+v*heroH;'),
('''            if(active)c.drawBitmapMesh(hero,12,16,mesh,0,null,0,paint);
            else{target.set(HERO.l(),HERO.t(),HERO.r(),HERO.b());c.drawBitmap(hero,null,target,paint);}
            c.restore();''','''            if(active)c.drawBitmapMesh(hero,12,16,mesh,0,null,0,paint);
            else{target.set(heroX,heroY,heroX+heroW,heroY+heroH);c.drawBitmap(hero,null,target,paint);}
            // A short natural blink every 3.4 seconds. No redraw or eyelid overlay when Motion is off.
            long cycle=phase/3400,within=phase%3400;
            if(active&&within>=2950&&within<3120){
                float close=within<2995?(within-2950)/45f:within<3075?1f:(3120-within)/45f;
                blinkTarget.set(heroX+heroW*314/482f,heroY+heroH*73/498f,
                    heroX+heroW*404/482f,heroY+heroH*117/498f);
                paint.setAlpha(Math.round(255*close));
                c.drawBitmap(blink,null,blinkTarget,paint);paint.setAlpha(255);
                if(cycle!=lastBlink){lastBlink=cycle;android.util.Log.i("GembladeCharacterBlink","rendered cycle="+cycle);}
            }
            c.restore();'''),
('''        TextView heading=label("ตั้งชื่อตัวละคร",48,true);board.place(heading,HEADING,48,0);''','''        TextView heading=label("ตั้งชื่อตัวละคร",48,true);board.place(heading,HEADING,48,0);''') if False else
('''        TextView banner=label("สร้างตัวละคร",53,true);banner.setBackground(c.getDrawable(R.drawable.character_creation_banner));''','''        TextView banner=label("สร้างตัวละคร",53,true);banner.setBackground(c.getDrawable(R.drawable.character_creation_banner));''') if False else
('''        if(bold)t.setShadowLayer(2,1,2,0xff402004);''','''        if(bold)t.setShadowLayer(3,1,3,0xff402004);''')
])
# Verify all unrelated bytes unchanged and only one new resource.
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items())
print('BUILD62_ART PASS: localized eyelid sprite; cleaned hero edge; uniform hero scale; remapped sky and independent rune platform; approved assets intact')
