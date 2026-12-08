"""Build 65: material highlights, proportional hero placement and pre-rendered FX.
Only Character Creation files/resources may change. Existing native UI stays live.
"""
from pathlib import Path
import sys,hashlib,math,xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
root=Path(sys.argv[1]); res=root/'app/src/main/res'; art=res/'drawable-nodpi'; java=root/'app/src/main/java/com/gemblade/skies'
allowed={art/'character_creation_platform.webp',art/'character_creation_environment.webp',
         res/'drawable'/'character_creation_panel.xml',res/'drawable'/'character_creation_play_frame.xml',
         res/'drawable'/'character_creation_back_frame.xml',res/'drawable'/'character_creation_banner.xml'}
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file() and p not in allowed}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def save(im,name):
    im.save(art/name,format='WEBP',lossless=True,method=4)
    with Image.open(art/name) as out:
        assert out.size==im.size and out.mode==im.mode

# Keep existing painted stage, add restrained gold material and blue bounce lighting.
stage=Image.open(art/'character_creation_platform.webp').convert('RGBA')
assert stage.size==(864,220)
a=np.array(stage).astype(np.float32)
Y,X=np.mgrid[0:220,0:864].astype(np.float32)
rho=np.sqrt(((X-431.5)/425)**2+((Y-100)/96)**2)
band=np.exp(-((rho-.965)/.024)**2)
spec=(.42+.58*np.exp(-((X-190)/105)**2)+.36*np.exp(-((X-680)/90)**2))
gold=band*spec*.40*(a[:,:,3]/255)
a[:,:,:3]=a[:,:,:3]*(1-gold[:,:,None])+np.array([255,211,117],np.float32)*gold[:,:,None]
# Blue reflections remain confined to the existing alpha silhouette.
blue=np.exp(-((rho-.79)/.038)**2)*.16
a[:,:,:3]=a[:,:,:3]*(1-blue[:,:,None])+np.array([32,177,255],np.float32)*blue[:,:,None]
assert np.array_equal(np.array(stage)[:,:,3],a[:,:,3].astype(np.uint8))
save(Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA'),'character_creation_platform.webp')
# Soft, independent illumination on the background, no UI pixels used.
env=Image.open(art/'character_creation_environment.webp').convert('RGB')
rgb=np.asarray(env).astype(np.float32);Y,X=np.mgrid[0:1536,0:864].astype(np.float32)
sun=np.exp(-((X-672)/180)**2-((Y-235)/220)**2)*.10
reflection=np.exp(-((X-432)/300)**2-((Y-808)/75)**2)*.16
rgb=rgb*(1-sun[:,:,None])+np.array([215,240,255],np.float32)*sun[:,:,None]
rgb=rgb*(1-reflection[:,:,None])+np.array([55,157,238],np.float32)*reflection[:,:,None]
save(Image.fromarray(np.clip(rgb,0,255).astype(np.uint8),'RGB'),'character_creation_environment.webp')

# Add fine contrasting bevel lines to independent vector resources.
def add_paths(name,paths):
    p=res/'drawable'/name
    s=p.read_text(encoding='utf-8')
    assert s.count('</vector>')==1
    s=s.replace('</vector>',paths+'\n</vector>')
    ET.fromstring(s);p.write_text(s,encoding='utf-8')
def stroke(d,color,width):
    return '<path android:pathData="'+d+'" android:fillColor="#00000000" android:strokeColor="'+color+'" android:strokeWidth="'+str(width)+'" android:strokeLineCap="round" android:strokeLineJoin="round"/>'
add_paths('character_creation_panel.xml','\n'.join([
    stroke('M21,110 V503 Q21,551 9,564 M793,110 V503 Q793,551 805,564','#FF6B300B',6),
    stroke('M24,110 V503 Q24,550 15,561 M790,110 V503 Q790,550 799,561','#FFFFE3A0',2),
    stroke('M59,48 Q82,36 113,36 H338 Q377,36 407,9 Q437,36 476,36 H701 Q732,36 755,48','#FF995014',5),
    stroke('M59,45 Q82,33 113,33 H338 Q377,33 407,6 Q437,33 476,33 H701 Q732,33 755,45','#FFFFF0B5',2),
    stroke('M50,538 Q54,579 86,583 H331 Q377,583 407,610 Q437,583 483,583 H728 Q760,579 764,538','#FF8F460C',5),
    stroke('M50,538 Q54,579 86,583 H331 Q377,583 407,610 Q437,583 483,583 H728 Q760,579 764,538','#FFFFDA7A',1.6),
    stroke('M61,152 V502 M753,152 V502','#704AABEC',1.4),
    stroke('M115,40 H173 M641,40 H699 M105,585 H161 M653,585 H709','#FFFFF9D8',2.8)
]))
add_paths('character_creation_banner.xml','\n'.join([
    stroke('M63,48 Q90,37 133,39 L201,40 M347,40 L415,39 Q458,37 485,48','#FF6D330B',4),
    stroke('M66,45 Q93,34 133,36 L201,37 M347,37 L415,36 Q455,34 482,45','#FFFFF0BC',1.8)
]))
for name,w,h,c in [('character_creation_play_frame.xml',389,146,45),('character_creation_back_frame.xml',312,115,54)]:
    add_paths(name,'\n'.join([
        stroke(f'M{c+9},7 H{w-c-9} M{c+9},{h-7} H{w-c-9}','#FF7E3C0B',3),
        stroke(f'M{c+14},5 H{w-c-14} M{c+14},{h-5} H{w-c-14}','#FFFFF2BB',1.6),
        stroke(f'M{c+8},19 H{w-c-8}','#A0DBF8FF',1.3)
    ]))

# Build a transparent 32-frame, 8x4 atlas. Each frame contains only the
# gold rim/particles and independent crossed-sword crest, never the native text.
W,H,N,S=389,172,32,2
atlas=Image.new('RGBA',(W*8,H*4))
def xy(points): return [(round(x*S),round(y*S)) for x,y in points]
def sword():
    im=Image.new('RGBA',(100*S,100*S))
    d=ImageDraw.Draw(im)
    blade=[(50,4),(59,18),(57,60),(43,60),(41,18)]
    d.polygon(xy(blade),fill=(221,240,255,255),outline=(104,55,20,255),width=3*S)
    d.polygon(xy([(50,5),(50,59),(44,59),(42,19)]),fill=(139,187,223,255))
    d.line(xy([(51,8),(53,57)]),fill=(255,255,255,255),width=2*S)
    d.rounded_rectangle((37*S,61*S,63*S,69*S),radius=2*S,fill=(232,180,79,255),outline=(117,68,31,255),width=S)
    d.rounded_rectangle((46*S,68*S,54*S,91*S),radius=2*S,fill=(122,72,35,255))
    for y in (72,77,82,87):d.line(xy([(46,y),(54,y+2)]),fill=(237,188,94,255),width=S)
    d.ellipse((45*S,87*S,55*S,97*S),fill=(255,226,160,255),outline=(130,76,23,255),width=S)
    return im
blade=sword()
rim=xy([(45,31),(344,31),(381,99),(344,167),(45,167),(8,99),(45,31)])
for k in range(N):
    t=k/(N-1); strength=math.sin(math.pi*t) if 0<k<N-1 else 0
    spread=strength*22*math.cos(t*math.pi*1.35)
    frame=Image.new('RGBA',(W*S,H*S))
    if strength>0:
        bloom=Image.new('RGBA',frame.size);d=ImageDraw.Draw(bloom)
        d.line(rim,fill=(255,158,22,round(170*strength)),width=12*S,joint='curve')
        frame.alpha_composite(bloom.filter(ImageFilter.GaussianBlur(4*S)))
        d=ImageDraw.Draw(frame)
        d.line(rim,fill=(255,221,128,round(225*strength)),width=3*S,joint='curve')
        for i in range(6):
            u=(t*1.15+i/6)%1;x=45+299*u;y=31 if i%2==0 else 167
            a=round(220*strength);radius=2.5+1.8*strength
            d.line(xy([(x-radius*2,y),(x+radius*2,y)]),fill=(255,242,177,a),width=S)
            d.line(xy([(x,y-radius*2),(x,y+radius*2)]),fill=(255,242,177,a),width=S)
    for side in (-1,1):
        rotated=blade.rotate(-side*(42+spread),resample=Image.Resampling.BICUBIC,expand=False)
        size=round(77*S)
        rotated=rotated.resize((size,size),Image.Resampling.LANCZOS)
        frame.alpha_composite(rotated,(round((W/2-38.5+side*strength*3)*S),0))
    cell=frame.resize((W,H),Image.Resampling.LANCZOS)
    atlas.alpha_composite(cell,((k%8)*W,(k//8)*H))
assert atlas.size==(3112,688)
assert atlas.getchannel('A').getextrema()==(0,255)
assert atlas.crop((0,0,W,H)).tobytes()==atlas.crop((7*W,3*H,8*W,4*H)).tobytes()
save(atlas,'character_creation_start_atlas.webp')

edit(java/'CharacterReferenceLayout.java',[
('float w=Math.min(550f,490f*sy/sx);','float w=Math.min(530f,480f*sy/sx);'),
('return new HeroPlacement(359f-w*.5f,769f-h*430f/498f,w,h);','return new HeroPlacement(353f-w*.5f,760f-h*430f/498f,w,h);')
])
edit(java/'CharacterCreation.java',[
('board.place(name,INPUT,35,1);','board.place(name,INPUT,38,1);'),
('board.place(rule1,RULE_ONE,26,0);','board.place(rule1,RULE_ONE,28,0);'),
('board.place(rule2,RULE_TWO,24,0);','board.place(rule2,RULE_TWO,27,0);'),
('''                    if(item.text()>0)t.setTextSize(android.util.TypedValue.COMPLEX_UNIT_PX,item.text()*s);''','''                    if(item.text()>0){
                        float textPx=item.text()*s;
                        t.setTextSize(android.util.TypedValue.COMPLEX_UNIT_PX,textPx);
                        if(item.box()==RULE_ONE||item.box()==RULE_TWO){
                            float measured=t.getPaint().measureText(t.getText().toString());
                            if(measured>box.width()-4*s)t.setTextSize(android.util.TypedValue.COMPLEX_UNIT_PX,textPx*(box.width()-4*s)/measured);
                        }
                    }'''),
('''            effectStarted=true;
            // Reserve''','''            effectStarted=true;
            status.setText("");
            // Reserve'''),
('c.save();c.scale(1,breath,430,769);','c.save();c.scale(1,breath,430,760);'),
('''        board.requestFocus();
        setOnApplyWindowInsetsListener''','''        android.util.Log.i("GembladeCharacterArt","fidelity65 material_bevels=true text_fit=true");
        board.requestFocus();
        setOnApplyWindowInsetsListener''')
])
# Replace only this dedicated overlay, after all earlier compatibility patches.
(java/'CharacterStartEffect.java').write_text('''package com.gemblade.skies;

import android.content.Context;
import android.graphics.*;
import android.os.SystemClock;
import android.view.View;

/** One transparent atlas draw per frame; the real native Button owns all input. */
final class CharacterStartEffect extends View {
    static final long DURATION_MS=780L;
    private static final String TAG="GembladeCharacterStart";
    private static final int W=389,H=172,COUNT=32;
    private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final Bitmap atlas;
    private final Rect src=new Rect(),dst=new Rect();
    private boolean running;
    private int frames,distinct,lastIndex;
    private long started,lastFrame,firstFrameDelay,maxFrameGap;
    private Runnable completion;
    private final Runnable finish=()->complete(false);

    CharacterStartEffect(Context context){
        super(context);
        setClickable(false);setFocusable(false);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        BitmapFactory.Options options=new BitmapFactory.Options();options.inScaled=false;
        atlas=BitmapFactory.decodeResource(getResources(),R.drawable.character_creation_start_atlas,options);
        if(atlas==null||atlas.getWidth()!=W*8||atlas.getHeight()!=H*4||!atlas.hasAlpha())
            throw new IllegalStateException("Invalid independent Start Playing atlas");
        android.util.Log.i(TAG,"atlas_ready cells=32 cell=389x172 native_button=true");
    }
    void play(boolean motion,Runnable done){
        if(running)return;
        frames=0;distinct=0;lastIndex=-1;lastFrame=0;firstFrameDelay=0;maxFrameGap=0;
        started=SystemClock.uptimeMillis();completion=done;
        android.util.Log.i(TAG,"started motion="+motion);
        if(!motion){complete(false);return;}
        running=true;invalidate();postDelayed(finish,DURATION_MS);
    }
    void cancel(){if(running)complete(true);}
    private void complete(boolean cancelled){
        removeCallbacks(finish);
        Runnable done=completion;completion=null;running=false;
        invalidate();
        if(done==null)return;
        android.util.Log.i(TAG,"completed cancelled="+cancelled+" frames="+frames+" elapsed_ms="+(SystemClock.uptimeMillis()-started));
        android.util.Log.i(TAG,"timing first_frame_ms="+firstFrameDelay+" max_gap_ms="+maxFrameGap+" frames="+frames);
        android.util.Log.i(TAG,"atlas_result distinct="+distinct+" cells=32");
        done.run();
    }
    @Override protected void onDetachedFromWindow(){cancel();super.onDetachedFromWindow();}
    @Override protected void onSizeChanged(int w,int h,int oldw,int oldh){
        super.onSizeChanged(w,h,oldw,oldh);dst.set(0,0,w,h);
    }
    @Override protected void onDraw(Canvas canvas){
        super.onDraw(canvas);
        if(dst.isEmpty())return;
        int index=0;
        if(running){
            long now=SystemClock.uptimeMillis();
            if(frames==0)firstFrameDelay=now-started;
            else maxFrameGap=Math.max(maxFrameGap,now-lastFrame);
            lastFrame=now;frames++;
            index=(int)Math.min(COUNT-1,Math.max(0,(now-started)*(COUNT-1)/DURATION_MS));
            if(index!=lastIndex){distinct++;lastIndex=index;}
        }
        int x=(index%8)*W,y=(index/8)*H;
        src.set(x,y,x+W,y+H);
        canvas.drawBitmap(atlas,src,dst,paint);
        if(running)postInvalidateOnAnimation();
    }
}
''',encoding='utf-8')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Approved resource changed'
print('BUILD65_ART PASS: isolated material highlights and 32-cell transparent effect atlas; prior resources intact')
