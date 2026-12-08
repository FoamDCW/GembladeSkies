"""Build 61: safe viewport, seamless isolated composition and gold UI refinement."""
from pathlib import Path
import sys, hashlib, math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps, ImageFilter
root=Path(sys.argv[1])
res=root/'app/src/main/res'
art=res/'drawable-nodpi'
java=root/'app/src/main/java/com/gemblade/skies'
allowed={art/'character_creation_environment.webp',art/'character_creation_platform.webp'}
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file() and p not in allowed}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def remap(im,xs,ys):
    xx,yy=np.meshgrid(np.asarray(xs,dtype=np.float32),np.asarray(ys,dtype=np.float32))
    return Image.fromarray(cv2.remap(np.asarray(im),xx,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
original=Image.open(art/'sky_environment.webp').convert('RGB').resize((864,1536),Image.Resampling.LANCZOS)
mirror=ImageOps.mirror(original)
# Continuous coordinate transform, no pasted horizontal bands.
xmap=np.interp(np.arange(864),[0,460,863],[0,319,863])
ymap=np.interp(np.arange(735),[0,100,420,734],[0,400,850,1190])
upper=remap(mirror,xmap,ymap)
left=remap(original,np.arange(155),ymap)
fade=Image.new('L',left.size,255)
d=ImageDraw.Draw(fade)
for x in range(75,155):
    u=(154-x)/79
    d.line((x,0,x,734),fill=round(255*u*u*(3-2*u)))
upper.paste(left,(0,0),fade)
# Lower panel margins use a restrained reflective blue gradient rather than
# stretching flowers and architecture vertically. Actual lower foreground is blended in.
Y,X=np.mgrid[0:801,0:864].astype(np.float32)
u=Y/800
edge=(np.exp(-((X-25)/75)**2)+np.exp(-((X-839)/75)**2))*.5
glow=.45+.55*np.sin(u*np.pi)
base=np.stack([12+12*glow+24*edge,35+22*glow+54*edge,83+37*glow+65*edge],axis=-1)
floor=Image.fromarray(np.clip(base,0,255).astype(np.uint8),'RGB')
env=Image.new('RGB',(864,1536));env.paste(upper,(0,0));env.paste(floor,(0,735))
blend=Image.new('L',(864,124));d=ImageDraw.Draw(blend)
for y in range(124):
    f=min(1,y/55);d.line((0,y,863,y),fill=round(255*f*f*(3-2*f)))
env.paste(mirror.crop((0,1412,864,1536)),(0,1412),blend)
stage=mirror.crop((0,1125,864,1445)).resize((864,225),Image.Resampling.LANCZOS).convert('RGBA')
alpha=Image.new('L',stage.size,255);d=ImageDraw.Draw(alpha)
for y in range(36):
    f=y/35;d.line((0,y,863,y),fill=round(255*f*f*(3-2*f)))
for y in range(190,225):
    f=(224-y)/34;d.line((0,y,863,y),fill=round(255*f*f*(3-2*f)))
stage.putalpha(alpha)
env.save(art/'character_creation_environment.webp',format='WEBP',lossless=True,method=4)
stage.save(art/'character_creation_platform.webp',format='WEBP',lossless=True,method=4)
assert Image.open(art/'character_creation_environment.webp').size==(864,1536)
assert Image.open(art/'character_creation_platform.webp').getchannel('A').getextrema()==(0,255)
edit(java/'CharacterReferenceLayout.java',[
('new Box(280,6,584,158)','new Box(280,14,584,158)'),
('''        float s=scale(w);int y=Math.max(0,(h-naturalHeight(w))/2);
        return new Box(Math.round(b.l*s),y+Math.round(b.t*s),Math.round(b.r*s),y+Math.round(b.b*s));''','''        float sx=scale(w),sy=h/(float)HEIGHT;
        return new Box(Math.round(b.l*sx),Math.round(b.t*sy),Math.round(b.r*sx),Math.round(b.b*sy));'''),
('''{{864,1536},{1080,2340},{1080,2400},{320,540},{480,720}}''','''{{864,1536},{864,1390},{1080,2340},{1080,2160},{1080,2400},{1080,2200},{320,540},{480,720}}'''),
('int w=viewport[0],h=Math.max(viewport[1],naturalHeight(w));','int w=viewport[0],h=viewport[1];')
])
edit(java/'CharacterCreation.java',[
('''        ScrollView scroll=new ScrollView(c);
        scroll.setFillViewport(true);scroll.setClipToPadding(true);scroll.setVerticalScrollBarEnabled(false);
        board=new Board(c);board.setFocusableInTouchMode(true);''','''        board=new Board(c);board.setFocusableInTouchMode(true);
        ScrollView scroll=new ScrollView(c){
            @Override protected void onMeasure(int ws,int hs){
                int available=Math.max(1,MeasureSpec.getSize(hs)-getPaddingTop()-getPaddingBottom());
                board.viewportHeight=available;
                super.onMeasure(ws,hs);
            }
        };
        scroll.setFillViewport(true);scroll.setClipToPadding(true);scroll.setVerticalScrollBarEnabled(false);'''),
('''            int l,t,r,b;
            if(Build.VERSION.SDK_INT>=30){''','''            int l,t,r,b;
            boolean keyboard;
            if(Build.VERSION.SDK_INT>=30){'''),
('''                l=bars.left;t=bars.top;r=bars.right;b=Math.max(bars.bottom,ime.bottom);
            }else{l=in.getSystemWindowInsetLeft();t=in.getSystemWindowInsetTop();r=in.getSystemWindowInsetRight();b=in.getSystemWindowInsetBottom();}
            scroll.setPadding(l,t,r,b);''','''                l=bars.left;t=bars.top;r=bars.right;b=Math.max(bars.bottom,ime.bottom);
                keyboard=in.isVisible(WindowInsets.Type.ime());
            }else{l=in.getSystemWindowInsetLeft();t=in.getSystemWindowInsetTop();r=in.getSystemWindowInsetRight();b=in.getSystemWindowInsetBottom();
                keyboard=b>getResources().getDisplayMetrics().density*120;}
            board.keyboard=keyboard;
            scroll.setPadding(l,t,r,b);board.requestLayout();
            if(!keyboard)scroll.post(()->scroll.scrollTo(0,0));'''),
('board.place(play,PLAY,49,0);','board.place(play,PLAY,43,0);'),
('if(item.box()==PLAY&&v instanceof Button)t.setPadding(0,Math.round(34*s),0,0);','''if(item.box()==PLAY&&v instanceof Button){
                        t.setIncludeFontPadding(true);
                        t.setPadding(0,Math.round(4*s),0,0);
                        t.setShadowLayer(2*s,0,2*s,0xff5d2d06);
                    }'''),
('''        private final java.util.ArrayList<Child> items=new java.util.ArrayList<>();''','''        private final java.util.ArrayList<Child> items=new java.util.ArrayList<>();
        int viewportHeight;
        boolean keyboard;
        private int loggedW=-1,loggedH=-1;
        private boolean loggedKeyboard;'''),
('''            int w=MeasureSpec.getSize(ws),h=Math.max(naturalHeight(w),MeasureSpec.getSize(hs));
            setMeasuredDimension(w,h);float s=scale(w);''','''            int w=MeasureSpec.getSize(ws);
            int h=viewportHeight>0?viewportHeight:naturalHeight(w);
            if(keyboard)h=Math.max(h,naturalHeight(w));
            setMeasuredDimension(w,h);float s=Math.min(scale(w),h/(float)HEIGHT);'''),
('''            int w=r-l,h=b-t;getChildAt(0).layout(0,0,w,h);''','''            int w=r-l,h=b-t;getChildAt(0).layout(0,0,w,h);
            if(w!=loggedW||h!=loggedH||keyboard!=loggedKeyboard){
                Box logo=map(LOGO,w,h),play=map(PLAY,w,h);
                android.util.Log.i("GembladeCharacterLayout","safe width="+w+" height="+h+" viewport="+viewportHeight+" keyboard="+keyboard+" logo="+logo.t()+","+logo.b()+" play="+play.t()+","+play.b());
                loggedW=w;loggedH=h;loggedKeyboard=keyboard;
            }'''),
('private final Bitmap sky,hero,logo,platform,cloud;','private final Bitmap hero,cloud,plate;'),
('''            super(c);this.logo=logo;
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;
            sky=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_environment,o);''','''            super(c);
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;
            Bitmap sky=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_environment,o);'''),
('platform=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_platform,o);','Bitmap platform=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_platform,o);'),
('''            android.util.Log.i("GembladeCharacterArt","layers_loaded environment=864x1536 hero_alpha=true platform_alpha=true");''','''            // Compose static layers once; retain separate source assets in the APK.
            plate=Bitmap.createBitmap(WIDTH,HEIGHT,Bitmap.Config.ARGB_8888);
            Canvas cache=new Canvas(plate);
            cache.drawBitmap(sky,null,new RectF(0,0,WIDTH,HEIGHT),paint);
            cache.drawBitmap(platform,null,new RectF(0,670,WIDTH,895),paint);
            drawFit(cache,logo,LOGO);
            sky.recycle();platform.recycle();
            android.util.Log.i("GembladeCharacterArt","layers_loaded environment=864x1536 hero_alpha=true platform_alpha=true static_cache=true");'''),
('''            float s=scale(getWidth()),y=Math.max(0,(getHeight()-naturalHeight(getWidth()))/2f);
            if(s<=0)return;
            paint.setShader(null);paint.setAlpha(255);
            c.drawBitmap(sky,null,new RectF(0,0,getWidth(),getHeight()),paint);
            c.save();c.translate(0,y);c.scale(s,s);
            c.drawBitmap(sky,null,new RectF(0,0,WIDTH,HEIGHT),paint);''','''            float sx=scale(getWidth()),sy=getHeight()/(float)HEIGHT;
            if(sx<=0||sy<=0)return;
            paint.setShader(null);paint.setAlpha(255);
            c.save();c.scale(sx,sy);
            c.drawBitmap(plate,0,0,paint);'''),
('''            // Stage and character are independently composited.
            c.drawBitmap(platform,null,new RectF(0,680,WIDTH,925),paint);''','''            // Stage and logo are already in the single static cache.'''),
('''            c.drawBitmapMesh(hero,12,16,mesh,0,null,0,paint);c.restore();
            drawFit(c,logo,LOGO);''','''            if(active)c.drawBitmapMesh(hero,12,16,mesh,0,null,0,paint);
            else{target.set(HERO.l(),HERO.t(),HERO.r(),HERO.b());c.drawBitmap(hero,null,target,paint);}
            c.restore();'''),
('if(active)postInvalidateDelayed(50);','if(active)postInvalidateOnAnimation();'),
('''            effectStarted=true;
            startEffect.play(motionAllowed,this::finishStartPlaying);''','''            effectStarted=true;
            // Reserve the short animation window for button FX rather than redrawing
            // the entire moving scenery at the same time.
            if(motionAllowed)scene.setActive(false);
            startEffect.play(motionAllowed,this::finishStartPlaying);'''),
('''        saving=false;savedStatus();
        // Home''','''        saving=false;savedStatus();scene.setActive(motionAllowed);
        // Home'''),
('''            r.inset(edge,edge);p.setShader(new LinearGradient(0,0,0,h,new int[]{0xff103b79,0xff061b43,0xff164481},null,Shader.TileMode.CLAMP));
            c.drawRoundRect(r,radius,radius,p);p.setShader(null);
            p.setStyle(Paint.Style.STROKE);p.setColor(0xfff2cf79);p.setStrokeWidth(Math.max(1,edge*.24f));c.drawRoundRect(r,radius,radius,p);''','''            r.inset(edge*.34f,edge*.34f);p.setColor(0xff5d2b05);p.setShader(null);c.drawRoundRect(r,radius,radius,p);
            r.inset(edge*.38f,edge*.38f);p.setShader(new LinearGradient(0,0,0,h,new int[]{0xfffff4c9,0xffb7751e,0xfff5d88e,0xffffe7a2},null,Shader.TileMode.CLAMP));
            c.drawRoundRect(r,radius,radius,p);
            r.inset(edge*.42f,edge*.42f);p.setShader(new LinearGradient(0,0,0,h,new int[]{0xff164983,0xff061b43,0xff113c75},null,Shader.TileMode.CLAMP));
            c.drawRoundRect(r,radius,radius,p);p.setShader(null);
            p.setStyle(Paint.Style.STROKE);p.setColor(0xffffdf8c);p.setStrokeWidth(Math.max(1,edge*.25f));c.drawRoundRect(r,radius,radius,p);
            r.inset(edge*.36f,edge*.36f);p.setColor(0xff4287c5);p.setStrokeWidth(Math.max(1,edge*.17f));c.drawRoundRect(r,radius,radius,p);''')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Unrelated resource modified'
print('BUILD61_ART PASS: continuous background remap, safe viewport, static cache, protected existing assets')
