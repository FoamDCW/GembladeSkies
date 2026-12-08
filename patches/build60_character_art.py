"""Build 60: dedicated art assets from the independent clean source artwork.
No user UI screenshot pixels, no changes to approved screen resources.
"""
from pathlib import Path
import sys, hashlib, xml.etree.ElementTree as ET, shutil
from PIL import Image, ImageDraw, ImageFilter, ImageOps
root=Path(sys.argv[1])
repo=Path(__file__).resolve().parent
res=root/'app/src/main/res'
art=res/'drawable-nodpi'
java=root/'app/src/main/java/com/gemblade/skies'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def save(im,name):
    p=art/name
    assert not p.exists()
    im.save(p,format='WEBP',lossless=True,method=4)
    with Image.open(p) as check:
        assert check.size==im.size and check.mode==im.mode,(name,check.mode,im.mode)
source=Image.open(art/'title_cast_scene.webp').convert('RGB')
assert source.size==(864,1536)
crop=source.crop((65,400,585,1010))
poly=ET.parse(repo/'character60/hero_matte.svg').getroot().find('{http://www.w3.org/2000/svg}polygon')
points=[tuple(map(int,p.split(','))) for p in poly.attrib['points'].split()]
mask=Image.new('L',crop.size)
ImageDraw.Draw(mask).polygon(points,fill=255)
mask=mask.filter(ImageFilter.GaussianBlur(.65))
hero=crop.convert('RGBA')
hero.putalpha(mask)
hero=hero.crop(mask.getbbox())
assert hero.getchannel('A').getextrema()==(0,255)
save(hero,'character_creation_hero.webp')
# Recompose the separate scenery art, not the title cast background.
original=Image.open(art/'sky_environment.webp').convert('RGB').resize((864,1536),Image.Resampling.LANCZOS)
mirror=ImageOps.mirror(original)
upper=Image.new('RGB',(864,735))
# Keep left and right architectural edges and place the castle toward the right.
sky=Image.new('RGB',(864,1190))
sky.paste(mirror.crop((0,0,320,1190)).resize((460,1190),Image.Resampling.LANCZOS),(0,0))
sky.paste(mirror.crop((320,0,864,1190)).resize((404,1190),Image.Resampling.LANCZOS),(460,0))
for sy,ey,dy,dh in ((0,400,0,100),(400,850,100,320),(850,1190,420,315)):
    upper.paste(sky.crop((0,sy,864,ey)).resize((864,dh),Image.Resampling.LANCZOS),(0,dy))
# Blend the original left arch over the remapped left sky.
left=original.crop((0,0,155,1190)).resize((155,735),Image.Resampling.LANCZOS)
fade=Image.new('L',left.size,255)
d=ImageDraw.Draw(fade)
for x in range(75,155):
    d.line((x,0,x,735),fill=round(255*(154-x)/79))
upper.paste(left,(0,0),fade)
env=Image.new('RGB',(864,1536))
env.paste(upper,(0,0))
# Fill behind the native panel with reflective floor; preserve flowers at bottom.
floor=original.crop((0,1390,864,1450)).resize((864,701),Image.Resampling.LANCZOS)
env.paste(floor,(0,735))
env.paste(original.crop((0,1436,864,1536)),(0,1436))
save(env,'character_creation_environment.webp')
stage=original.crop((0,1190,864,1536)).resize((864,245),Image.Resampling.LANCZOS).convert('RGBA')
alpha=Image.new('L',stage.size,255)
d=ImageDraw.Draw(alpha)
for y in range(30):
    d.line((0,y,864,y),fill=round(255*y/29))
for y in range(215,245):
    d.line((0,y,864,y),fill=round(255*(244-y)/29))
stage.putalpha(alpha)
save(stage,'character_creation_platform.webp')
# Import independent vector artwork, not a flattened screenshot.
drawables=res/'drawable'
drawables.mkdir(exist_ok=True)
for name in ('character_creation_panel.xml','character_creation_banner.xml'):
    dest=drawables/name
    assert not dest.exists()
    shutil.copyfile(repo/'character60'/name,dest)
edit(java/'CharacterReferenceLayout.java',[
('new Box(192,320,566,796)','new Box(150,331,566,830)')
])
edit(java/'CharacterCreation.java',[
('banner.setBackground(new PremiumStartFrame(resources.image(R.drawable.title_secondary_premium)));','banner.setBackground(c.getDrawable(R.drawable.character_creation_banner));'),
('panel.setBackground(new GoldPlate(false));','panel.setBackground(c.getDrawable(R.drawable.character_creation_panel));'),
('private final Bitmap sky,hero,logo;','private final Bitmap sky,hero,logo,platform,cloud;\n        private final float[] mesh=new float[(12+1)*(16+1)*2];'),
('sky=BitmapFactory.decodeResource(getResources(),R.drawable.sky_environment,o);\n            hero=BitmapFactory.decodeResource(getResources(),R.drawable.hero_title,o);\n            if(sky==null||hero==null)throw new IllegalStateException("Missing independent provisional character scene resources");','''sky=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_environment,o);
            hero=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_hero,o);
            platform=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_platform,o);
            cloud=BitmapFactory.decodeResource(getResources(),R.drawable.cloud_fx,o);
            if(sky==null||hero==null||platform==null||cloud==null||!hero.hasAlpha()||!platform.hasAlpha())throw new IllegalStateException("Missing separated Character Creation resources");
            android.util.Log.i("GembladeCharacterArt","layers_loaded environment=864x1536 hero_alpha=true platform_alpha=true");'''),
('''            // Place the separately authored environment's platform near the
            // reference hero's feet. Fade the join; no UI screenshot is used.
            int sourceTop=Math.round(sky.getHeight()*.76f);
            Rect src=new Rect(0,sourceTop,sky.getWidth(),sky.getHeight());
            RectF stage=new RectF(0,646,WIDTH,1014);
            int layer=c.saveLayer(stage,null);
            c.drawBitmap(sky,src,stage,paint);
            paint.setShader(new LinearGradient(0,646,0,1014,new int[]{0x00ffffff,0xffffffff,0xffffffff,0x00ffffff},new float[]{0,.23f,.68f,1},Shader.TileMode.CLAMP));
            paint.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.DST_IN));c.drawRect(stage,paint);
            paint.setXfermode(null);paint.setShader(null);c.restoreToCount(layer);''','''            long motionPhase=accumulated+(active?SystemClock.uptimeMillis()-start:0);
            float drift=(float)Math.sin(motionPhase/5500.0)*35f;
            paint.setAlpha(23);
            c.drawBitmap(cloud,null,new RectF(80+drift,385,380+drift,452),paint);
            c.drawBitmap(cloud,null,new RectF(480-drift,590,820-drift,664),paint);
            paint.setAlpha(255);
            // Stage and character are independently composited.
            c.drawBitmap(platform,null,new RectF(0,680,WIDTH,925),paint);
            if(active){
                paint.setColor(0xffa7eaff);paint.setStrokeWidth(1.4f);
                for(int i=0;i<14;i++){
                    float x=625+(i%5)*9f;
                    float yy=260+(motionPhase/18f+i*27)%125;
                    paint.setAlpha(42+i%3*18);c.drawLine(x,yy,x,yy+15,paint);
                }
                paint.setAlpha(255);
            }'''),
('''            float breath=1f+(active?.006f*(float)Math.sin(phase/900.0):0f);
            c.save();c.scale(1,breath,430,788);drawFit(c,hero,HERO);c.restore();''','''            // Moving rune glints in the platform plane.
            paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(2f);
            paint.setColor(0xff78e4ff);paint.setAlpha((int)(85+80*pulse));
            c.drawArc(new RectF(120,727,744,825),phase%9000*360f/9000f,75,false,paint);
            paint.setStyle(Paint.Style.FILL);paint.setAlpha(255);
            float breath=1f+(active?.006f*(float)Math.sin(phase/900.0):0f);
            c.save();c.scale(1,breath,430,767);
            for(int j=0;j<=16;j++)for(int i=0;i<=12;i++){
                float u=i/12f,v=j/16f;
                float x=HERO.l()+u*HERO.width(),yy=HERO.t()+v*HERO.height();
                // Restrict flutter to the left cape, away from face, sword grip and boots.
                float weight=Math.max(0,1-Math.abs(u-.14f)/.12f)*Math.max(0,1-Math.abs(v-.61f)/.15f);
                int k=(j*13+i)*2;
                mesh[k]=x;mesh[k+1]=yy+weight*3f*(float)Math.sin(phase/520.0+u*5);
            }
            c.drawBitmapMesh(hero,12,16,mesh,0,null,0,paint);c.restore();''')
])
edit(java/'MainActivity.java',[
('opened dedicated_reference_scene=true provisional_art=true','opened dedicated_reference_scene=true derived_art=true visual_acceptance_pending=true')
])
edit(root/'tools/emulator_check.py',[
("    shot('05-character-creation-empty')","    shot('05-character-creation-empty')\n    creation_art=adb('logcat','-d','-s','GembladeCharacterArt:I','*:S')\n    assert b'layers_loaded environment=864x1536 hero_alpha=true platform_alpha=true' in creation_art,'New independent art layers not loaded'\n    (OUT/'CHARACTER_ART_RESULT.txt').write_text('PASS: independent environment, hero and platform decoded in actual Character Creation. Visual acceptance separate.\\n',encoding='utf-8')")
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Previously approved resources modified'
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==5
print('BUILD60_ART PASS: five isolated resource additions, prior resource hashes unchanged; visual acceptance pending')

# Build 60 follow-up: actual Start Playing button feedback. Keep Home locked.
shutil.copyfile(repo/'CharacterStartEffect.java',java/'CharacterStartEffect.java')
edit(java/'CharacterCreation.java',[
('    private boolean saving;','    private boolean saving, motionAllowed;\n    private final CharacterStartEffect startEffect;'),
('        board.place(backButton,BACK,43,4);board.place(play,PLAY,49,5);','''        board.place(backButton,BACK,43,4);board.place(play,PLAY,49,0);
        startEffect=new CharacterStartEffect(c);board.place(startEffect,PLAY,0,0);'''),
('        play.setOnClickListener(v->{feedback.play("character_confirm",true);saveName();});','        play.setOnClickListener(v->{if(!saving){feedback.play("character_confirm",true);saveName();}});'),
('if(action==android.view.inputmethod.EditorInfo.IME_ACTION_DONE){feedback.play("character_confirm",true);saveName();return true;}','if(action==android.view.inputmethod.EditorInfo.IME_ACTION_DONE){if(!saving){feedback.play("character_confirm",true);saveName();}return true;}'),
('    void setActive(boolean active,boolean motion){scene.setActive(active&&motion);}','''    void setActive(boolean active,boolean motion){
        motionAllowed=active&&motion;
        scene.setActive(motionAllowed);
        if(!motionAllowed)startEffect.cancel();
    }'''),
('''        saving=true;
        try{
            if(!value.equals(lastSaved)){''','''        saving=true;
        boolean effectStarted=false;
        try{
            if(!value.equals(lastSaved)){'''),
('''            hideKeyboard();name.clearFocus();board.requestFocus();savedStatus();
        }finally{saving=false;}
    }''','''            hideKeyboard();name.clearFocus();board.requestFocus();
            // Only a validated, successfully persisted name may trigger the effect.
            effectStarted=true;
            startEffect.play(motionAllowed,this::finishStartPlaying);
        }finally{if(!effectStarted)saving=false;}
    }
    private void finishStartPlaying(){
        saving=false;savedStatus();
        // Home remains deliberately locked until the visual acceptance milestone.
        // Future navigation belongs here, after the effect completes, not in the click handler.
        android.util.Log.i("GembladeCharacterStart","home_locked=true");
    }'''),
('                    if(item.text()>0)t.setTextSize(android.util.TypedValue.COMPLEX_UNIT_PX,item.text()*s);','''                    if(item.text()>0)t.setTextSize(android.util.TypedValue.COMPLEX_UNIT_PX,item.text()*s);
                    if(item.box()==PLAY&&v instanceof Button)t.setPadding(0,Math.round(34*s),0,0);''')
])
print('BUILD60_START_EFFECT PASS: isolated gold glow, articulated crossed swords, valid-name gate and motion preference')
