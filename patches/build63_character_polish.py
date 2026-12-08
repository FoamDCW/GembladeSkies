"""Build 63: improve reference composition, independent static/dynamic layers.
All UI stays native; only dedicated Character Creation resources may change."""
from pathlib import Path
import sys,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
root=Path(sys.argv[1]); res=root/'app/src/main/res'; art=res/'drawable-nodpi'
java=root/'app/src/main/java/com/gemblade/skies'
allowed={art/'character_creation_environment.webp',art/'character_creation_platform.webp'}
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
# A hand-positioned, feathered donor from the clean environment replaces
# the large central cliff behind the hero. No reference screenshot is sampled.
original=Image.open(art/'sky_environment.webp').convert('RGB').resize((864,1536),Image.Resampling.LANCZOS)
env=Image.open(art/'character_creation_environment.webp').convert('RGB')
donor=original.crop((260,810,420,1180)).resize((370,290),Image.Resampling.LANCZOS)
mask=Image.new('L',(370,290)); d=ImageDraw.Draw(mask)
d.rounded_rectangle((20,16,350,288),radius=45,fill=255)
mask=mask.filter(ImageFilter.GaussianBlur(18));env.paste(donor,(348,455),mask)
# Perspective floor tile reflections, low contrast behind the native panel.
# Preserve real painted flowers and lower foreground with feathered transitions.
Y,X=np.mgrid[0:801,0:864].astype(np.float32)
t=Y/800; v=(np.sin((X-432)*.018/(.32+t*1.5))*.5+.5)*.5
edge=np.exp(-((X-432)/220)**2)
glow=np.exp(-((Y-65)/150)**2)*(.4+.6*edge)
lines=np.exp(-(np.sin((X-432)/(24+100*t))/.045)**2)*.65
cross=np.exp(-(np.sin(19*np.log1p(Y/150))/.09)**2)*.55
warm=np.exp(-((Y-76)/76)**2)*(np.exp(-((X-130)/40)**2)+np.exp(-((X-735)/40)**2))
rgb=np.stack([12+20*t+20*glow+8*v+24*(lines+cross)+35*warm,
              29+38*t+57*glow+17*v+31*(lines+cross)+24*warm,
              66+68*t+90*glow+23*v+40*(lines+cross)+8*warm],axis=-1)
floor=Image.fromarray(np.clip(rgb,0,255).astype(np.uint8),'RGB')
fade=Image.new('L',floor.size);d=ImageDraw.Draw(fade)
for y in range(801):
    f=min(1,y/40,(800-y)/100)
    d.line((0,y,863,y),fill=round(255*f*f*(3-2*f)))
env.paste(floor,(0,735),fade)
save(env,'character_creation_environment.webp')
# Retain the existing detailed painted platform face; add a separately
# shaded front bevel so it reads as a raised gold stage, not a floating disc.
top=Image.open(art/'character_creation_platform.webp').convert('RGBA')
assert top.size==(864,200)
Y,X=np.mgrid[0:220,0:864].astype(np.float32)
u=(X-431.5)/424
edge_y=100+94*np.sqrt(np.maximum(0,1-u*u))
depth=Y-edge_y
coverage=np.clip((1-np.abs(u))*90,0,1)*np.clip(depth+2,0,1)*np.clip(17-depth,0,1)
metal=np.clip(.47+.31*np.cos((depth-3)*.39)+.12*np.cos((X-432)*.052),0,1)
shade=np.stack([125+128*metal,65+141*metal,13+91*metal,255*coverage],axis=-1)
stage=Image.fromarray(np.clip(shade,0,255).astype(np.uint8),'RGBA')
stage.alpha_composite(top,(0,0))
assert stage.getchannel('A').getextrema()==(0,255)
save(stage,'character_creation_platform.webp')
# Separate character-only button art, resized to the approved design boxes.
# Keep the original title resources and the stateful native PremiumStartFrame.
for src,dst,size in [('title_start_premium.webp','character_creation_play.webp',(778,292)),
                     ('title_secondary_premium.webp','character_creation_back.webp',(624,230))]:
    im=Image.open(art/src).convert('RGBA')
    box=im.getchannel('A').point(lambda x:255 if x>12 else 0).getbbox()
    im=im.crop(box).resize(size,Image.Resampling.LANCZOS)
    save(im,dst)
edit(java/'CharacterReferenceLayout.java',[
('new Box(256,12,608,158)','new Box(282,8,582,158)'),
('new Box(150,331,566,830)','new Box(80,320,640,839)'),
('    static final Box PLAY=new Box(399,1285,788,1431);','''    static final Box PLAY=new Box(399,1285,788,1431);
    static final Box PLAY_EFFECT=new Box(399,1259,788,1431);
    record HeroPlacement(float x,float y,float w,float h){}
    static HeroPlacement heroPlacement(int width,int height){
        float sx=scale(width),sy=height/(float)HEIGHT;
        float w=Math.min(550f,490f*sy/sx);
        float h=w*498f/482f*sx/sy;
        return new HeroPlacement(359f-w*.5f,769f-h*430f/498f,w,h);
    }'''),
('RULE_TITLE,RULE_ONE,RULE_TWO,STATUS,BACK,PLAY})','RULE_TITLE,RULE_ONE,RULE_TWO,STATUS,BACK,PLAY,PLAY_EFFECT})'),
('''            for(Box[] pair:new Box[][]''','''            HeroPlacement hero=heroPlacement(w,h);
            float physicalAspect=(hero.w()*scale(w))/(hero.h()*h/HEIGHT);
            if(Math.abs(physicalAspect-482f/498f)>.0001f||hero.x()<0||hero.x()+hero.w()>WIDTH||hero.y()<BANNER.b()||hero.y()+hero.h()>PANEL.t()+1)
                throw new AssertionError("hero aspect or safe stage "+hero);
            assertions++;
            for(Box[] pair:new Box[][]''')
])
edit(java/'CharacterCreation.java',[
('board.addView(scene);','board.addView(scene.backdrop);board.addView(scene);'),
('    private Button button(String title,boolean primary,TitleResources resources,InteractionFeedback interaction){','''    private BitmapFactory.Options buttonDecodeOptions(){
        BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;return o;
    }
    private Button button(String title,boolean primary,TitleResources resources,InteractionFeedback interaction){'''),
('board.place(banner,BANNER,53,0);','board.place(banner,BANNER,58,0);'),
('board.place(heading,HEADING,48,0);','board.place(heading,HEADING,51,0);'),
('board.place(name,INPUT,32,1);','board.place(name,INPUT,35,1);'),
('board.place(ruleTitle,RULE_TITLE,27,0);','board.place(ruleTitle,RULE_TITLE,30,0);'),
('board.place(rule1,RULE_ONE,23,0);','board.place(rule1,RULE_ONE,26,0);'),
('board.place(rule2,RULE_TWO,23,0);','board.place(rule2,RULE_TWO,26,0);'),
('board.place(backButton,BACK,43,4);board.place(play,PLAY,43,0);','board.place(backButton,BACK,47,4);board.place(play,PLAY,49,0);'),
('board.place(startEffect,PLAY,0,0);','board.place(startEffect,PLAY_EFFECT,0,0);'),
('resources.image(primary?R.drawable.title_start_premium:R.drawable.title_secondary_premium)','BitmapFactory.decodeResource(getResources(),primary?R.drawable.character_creation_play:R.drawable.character_creation_back,buttonDecodeOptions())'),
('''            getChildAt(0).measure(MeasureSpec.makeMeasureSpec(w,MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(h,MeasureSpec.EXACTLY));''','''            for(int i=0;i<2;i++)getChildAt(i).measure(MeasureSpec.makeMeasureSpec(w,MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(h,MeasureSpec.EXACTLY));'''),
('''            int w=r-l,h=b-t;getChildAt(0).layout(0,0,w,h);''','''            int w=r-l,h=b-t;for(int i=0;i<2;i++)getChildAt(i).layout(0,0,w,h);'''),
('''        private final Bitmap hero,cloud,plate,blink;
        private final float[] mesh=new float[(12+1)*(16+1)*2];''','''        private final Bitmap hero,cloud,plate,blink;
        final ImageView backdrop;
        private HeroPlacement placement;
        private final float[] mesh=new float[(12+1)*(16+1)*2];
        private final float[] baseMesh=new float[mesh.length],capeWeight=new float[mesh.length/2];
        private final RectF cloudA=new RectF(),cloudB=new RectF(),arc=new RectF(120,727,744,825);
        private final RadialGradient runeGlow=new RadialGradient(430,778,300,
            new int[]{0x004acbff,0x4151d6ff,0x004acbff},new float[]{0,.75f,1},Shader.TileMode.CLAMP);
        private long lastClosed=-1;'''),
('cache.drawBitmap(platform,null,new RectF(35,686,829,875),paint);','cache.drawBitmap(platform,null,new RectF(35,686,829,894),paint);'),
('''            drawFit(cache,logo,LOGO);
            sky.recycle();platform.recycle();''','''            cache.drawBitmap(logo,null,new RectF(LOGO.l(),LOGO.t(),LOGO.r(),LOGO.b()),paint);
            sky.recycle();platform.recycle();
            backdrop=new ImageView(c);backdrop.setScaleType(ImageView.ScaleType.FIT_XY);
            backdrop.setImageBitmap(plate);backdrop.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
            backdrop.setClickable(false);backdrop.setFocusable(false);'''),
('''        @Override protected void onDetachedFromWindow(){setActive(false);super.onDetachedFromWindow();}
        @Override protected void onDraw(Canvas c){''','''        @Override protected void onDetachedFromWindow(){setActive(false);super.onDetachedFromWindow();}
        @Override protected void onSizeChanged(int w,int h,int oldw,int oldh){
            super.onSizeChanged(w,h,oldw,oldh);
            if(w<=0||h<=0)return;
            placement=heroPlacement(w,h);
            for(int j=0;j<=16;j++)for(int i=0;i<=12;i++){
                float u=i/12f,v=j/16f;
                int k=j*13+i;
                baseMesh[k*2]=placement.x()+u*placement.w();
                baseMesh[k*2+1]=placement.y()+v*placement.h();
                capeWeight[k]=Math.max(0,1-Math.abs(u-.14f)/.12f)*Math.max(0,1-Math.abs(v-.61f)/.15f);
            }
            android.util.Log.i("GembladeCharacterArt","fidelity63 width="+w+" height="+h+" hero_top="+placement.y()+" hero_bottom="+(placement.y()+placement.h())+" static_layer=separate");
        }
        @Override protected void onDraw(Canvas c){'''),
('''            if(sx<=0||sy<=0)return;
            paint.setShader(null);paint.setAlpha(255);
            c.save();c.scale(sx,sy);
            c.drawBitmap(plate,0,0,paint);''','''            if(sx<=0||sy<=0||placement==null)return;
            paint.setShader(null);paint.setAlpha(255);
            c.save();c.scale(sx,sy);'''),
('''            c.drawBitmap(cloud,null,new RectF(80+drift,385,380+drift,452),paint);
            c.drawBitmap(cloud,null,new RectF(480-drift,590,820-drift,664),paint);''','''            cloudA.set(80+drift,385,380+drift,452);cloudB.set(480-drift,590,820-drift,664);
            c.drawBitmap(cloud,null,cloudA,paint);c.drawBitmap(cloud,null,cloudB,paint);'''),
('''            long phase=accumulated+(active?SystemClock.uptimeMillis()-start:0);''','''            long phase=motionPhase;'''),
('''            paint.setShader(new RadialGradient(430,778,300,new int[]{0x004acbff,(int)(35+30*pulse)<<24|0x0051d6ff,0x004acbff},new float[]{0,.75f,1},Shader.TileMode.CLAMP));
            c.save();c.scale(1,.25f,430,778);c.drawCircle(430,778,300,paint);c.restore();paint.setShader(null);''','''            paint.setShader(runeGlow);paint.setAlpha(Math.round(137+118*pulse));
            c.save();c.scale(1,.25f,430,778);c.drawCircle(430,778,300,paint);c.restore();paint.setShader(null);paint.setAlpha(255);'''),
('c.drawArc(new RectF(120,727,744,825),phase%9000*360f/9000f,75,false,paint);','c.drawArc(arc,phase%9000*360f/9000f,75,false,paint);'),
('''            float unit=Math.min(sx,sy);
            float heroW=452f*unit/sx;
            float heroH=heroW*hero.getHeight()/hero.getWidth()*sx/sy;
            float heroX=359f-heroW*.5f,heroY=769f-heroH*(430f/498f);
            c.save();c.scale(1,breath,430,769);
            for(int j=0;j<=16;j++)for(int i=0;i<=12;i++){
                float u=i/12f,v=j/16f;
                float x=heroX+u*heroW,yy=heroY+v*heroH;
                // Restrict flutter to the left cape, away from face, sword grip and boots.
                float weight=Math.max(0,1-Math.abs(u-.14f)/.12f)*Math.max(0,1-Math.abs(v-.61f)/.15f);
                int k=(j*13+i)*2;
                mesh[k]=x;mesh[k+1]=yy+weight*3f*(float)Math.sin(phase/520.0+u*5);
            }
            if(active)c.drawBitmapMesh(hero,12,16,mesh,0,null,0,paint);''','''            float heroW=placement.w(),heroH=placement.h(),heroX=placement.x(),heroY=placement.y();
            c.save();c.scale(1,breath,430,769);
            if(active){
                System.arraycopy(baseMesh,0,mesh,0,mesh.length);
                for(int k=0;k<capeWeight.length;k++)if(capeWeight[k]>0)
                    mesh[k*2+1]+=capeWeight[k]*3f*(float)Math.sin(phase/520.0+(k%13)/12f*5);
                c.drawBitmapMesh(hero,12,16,mesh,0,null,0,paint);
            }'''),
('''            if(active&&within>=2950&&within<3120){
                float close=within<2995?(within-2950)/45f:within<3075?1f:(3120-within)/45f;''','''            if(active&&within>=2950&&within<3160){
                float close=within<3000?(within-2950)/50f:within<3110?1f:(3160-within)/50f;
                close=close*close*(3-2*close);'''),
('''                if(cycle!=lastBlink){lastBlink=cycle;android.util.Log.i("GembladeCharacterBlink","rendered cycle="+cycle);}''','''                if(cycle!=lastBlink){lastBlink=cycle;android.util.Log.i("GembladeCharacterBlink","rendered cycle="+cycle);}
                if(close>=.95f&&cycle!=lastClosed){lastClosed=cycle;android.util.Log.i("GembladeCharacterBlink","closed cycle="+cycle);}'''),
('if(active)postInvalidateOnAnimation();','if(active)postInvalidateDelayed(25);')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Previously approved resource changed'
print('BUILD63_ART PASS: separate static scene; cached mesh and shader; hero bounds and localized blink; raised stage, floor and character-only buttons')
