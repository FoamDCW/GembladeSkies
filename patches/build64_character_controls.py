"""Build 64: isolated premium character controls, native input and safe geometry."""
from pathlib import Path
import hashlib,sys,shutil,xml.etree.ElementTree as ET
import numpy as np
import cv2
from PIL import Image,ImageOps
root=Path(sys.argv[1]); res=root/'app/src/main/res'; art=res/'drawable-nodpi'; java=root/'app/src/main/java/com/gemblade/skies'
source=Path(__file__).resolve().parent/'character64'
drawable=res/'drawable'
allow={art/'character_creation_environment.webp',drawable/'character_creation_panel.xml'}
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file() and p not in allow}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
for p in sorted(source.glob('*.xml')):
    ET.parse(p)
    shutil.copyfile(p,drawable/p.name)
assert len(list(source.glob('*.xml')))==9
# Local continuous remap of right castle from clean source art; no screenshot.
env=Image.open(art/'character_creation_environment.webp').convert('RGB')
orig=Image.open(art/'sky_environment.webp').convert('RGB').resize((864,1536),Image.Resampling.LANCZOS)
mirror=np.array(ImageOps.mirror(orig))
X,Y=np.meshgrid(np.arange(864,dtype=np.float32),np.arange(735,dtype=np.float32))
xm=np.interp(X,[0,330,675,863],[0,245,455,863]).astype(np.float32)
ym=np.interp(Y,[0,65,290,475,734],[0,290,650,880,1190]).astype(np.float32)
raised=cv2.remap(mirror,xm,ym,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
base=np.array(env)
blend=np.clip((X-465)/150,0,1)*np.clip((575-Y)/145,0,1)
blend=blend*blend*(3-2*blend)
base[:735]=np.round(base[:735]*(1-blend[:,:,None])+raised*blend[:,:,None]).astype(np.uint8)
Image.fromarray(base,'RGB').save(art/'character_creation_environment.webp',format='WEBP',lossless=True,method=4)
edit(java/'CharacterReferenceLayout.java',[
('new Box(95,997,650,1092)','new Box(95,993,650,1092)'),
('new Box(655,991,774,1098)','new Box(655,987,774,1098)'),
('new Box(222,1172,744,1209)','new Box(255,1172,744,1209)'),
('new Box(222,1209,744,1244)','new Box(255,1209,744,1244)')
])
edit(java/'CharacterCreation.java',[
('name.setBackground(new GoldPlate(true));','name.setBackground(c.getDrawable(R.drawable.character_creation_input));'),
('dice.setBackground(new GoldPlate(true));','dice.setBackground(characterButtonFrame(R.drawable.character_creation_dice));'),
('board.place(new SymbolView(c,2),new Box(671,1002,758,1089),0,0);','board.place(artIcon(c,R.drawable.character_creation_dice_icon),new Box(671,998,758,1085),0,0);'),
('rules.setBackground(new GoldPlate(true));','rules.setBackground(c.getDrawable(R.drawable.character_creation_rules));'),
('board.place(new SymbolView(c,3),SCROLL,0,0);','board.place(artIcon(c,R.drawable.character_creation_scroll),SCROLL,0,0);'),
('board.place(rule2,RULE_TWO,26,0);','board.place(rule2,RULE_TWO,24,0);'),
('b.setBackground(new PremiumStartFrame(BitmapFactory.decodeResource(getResources(),primary?R.drawable.character_creation_play:R.drawable.character_creation_back,buttonDecodeOptions())));','b.setBackground(characterButtonFrame(primary?R.drawable.character_creation_play_frame:R.drawable.character_creation_back_frame));'),
('    private BitmapFactory.Options buttonDecodeOptions(){\n        BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;return o;\n    }','''    private static ImageView artIcon(Context c,int resource){
        ImageView icon=new ImageView(c);
        icon.setImageResource(resource);icon.setScaleType(ImageView.ScaleType.FIT_CENTER);
        icon.setClickable(false);icon.setFocusable(false);icon.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        return icon;
    }
    private Drawable characterButtonFrame(int resource){
        android.graphics.drawable.StateListDrawable states=new android.graphics.drawable.StateListDrawable();
        Drawable pressed=getContext().getDrawable(resource).mutate();
        pressed.setColorFilter(new ColorMatrixColorFilter(new float[]{.79f,0,0,0,0,0,.79f,0,0,0,0,0,.88f,0,0,0,0,0,1,0}));
        Drawable disabled=getContext().getDrawable(resource).mutate();disabled.setAlpha(135);
        states.addState(new int[]{-android.R.attr.state_enabled},disabled);
        states.addState(new int[]{android.R.attr.state_pressed},pressed);
        states.addState(new int[]{},getContext().getDrawable(resource).mutate());
        return states;
    }'''),
('''                        Symbol icon=new Symbol(item.icon());int side=Math.round((item.icon()==1?52:62)*s);
                        icon.setBounds(0,0,side,side);t.setCompoundDrawables(icon,null,null,null);
                        t.setCompoundDrawablePadding(Math.round(9*s));
                        int padding=Math.round((item.icon()==1?23:46)*s);t.setPadding(padding,0,padding,0);''','''                        Drawable icon=item.icon()==1?getContext().getDrawable(R.drawable.character_creation_quill):new Symbol(item.icon());
                        int side=Math.round((item.icon()==1?57:62)*s);
                        icon.setBounds(0,0,item.icon()==1?Math.round(74*s):side,side);
                        t.setCompoundDrawables(icon,null,null,null);
                        t.setCompoundDrawablePadding(Math.round(9*s));
                        int padding=Math.round((item.icon()==1?32:39)*s);t.setPadding(padding,0,padding,0);'''),
('cache.drawBitmap(platform,null,new RectF(35,686,829,894),paint);','cache.drawBitmap(platform,null,new RectF(65,704,799,851),paint);'),
('private final RectF cloudA=new RectF(),cloudB=new RectF(),arc=new RectF(120,727,744,825);','private final RectF cloudA=new RectF(),cloudB=new RectF(),arc=new RectF(120,728,744,813);'),
('''                cache.drawOval(119+i*44,724+i*10,745-i*44,826-i*10,paint);
                paint.setColor(0xffb9f8ff);paint.setAlpha(205);paint.setStrokeWidth(1.8f);
                cache.drawOval(119+i*44,724+i*10,745-i*44,826-i*10,paint);''','''                cache.drawOval(119+i*44,728+i*8,745-i*44,813-i*8,paint);
                paint.setColor(0xffb9f8ff);paint.setAlpha(205);paint.setStrokeWidth(1.8f);
                cache.drawOval(119+i*44,728+i*8,745-i*44,813-i*8,paint);'''),
('float x=432+280*(float)Math.cos(angle),y=775+43*(float)Math.sin(angle);','float x=432+280*(float)Math.cos(angle),y=770+34*(float)Math.sin(angle);'),
('775+46*(float)Math.sin(angle)','770+37*(float)Math.sin(angle)'),
('''        board.requestFocus();
        setOnApplyWindowInsetsListener''','''        android.util.Log.i("GembladeCharacterArt","fidelity64 dedicated_controls=9 native=true stage=65,704,799,851");
        board.requestFocus();
        setOnApplyWindowInsetsListener''')
])
# Cache the fixed gold rim as a bitmap rather than drawing four paths per frame.
edit(java/'CharacterStartEffect.java',[
('    private float buttonTop,buttonHeight,bevel,inset;','    private float buttonTop,buttonHeight,bevel,inset;\n    private Bitmap glowCache;'),
('        super.onSizeChanged(w,h,oldw,oldh);\n        buttonTop','        super.onSizeChanged(w,h,oldw,oldh);\n        if(w<=0||h<=0){glowCache=null;return;}\n        buttonTop'),
('rim.lineTo(bevel,h-inset);rim.lineTo(inset,buttonTop+buttonHeight*.5f);rim.close();\n    }','''rim.lineTo(bevel,h-inset);rim.lineTo(inset,buttonTop+buttonHeight*.5f);rim.close();
        glowCache=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);
        Canvas glow=new Canvas(glowCache);
        Paint brush=new Paint(Paint.ANTI_ALIAS_FLAG);
        brush.setStyle(Paint.Style.STROKE);brush.setStrokeJoin(Paint.Join.ROUND);
        for(int i=3;i>=1;i--){brush.setColor(0xffffa72e);brush.setAlpha(48+(3-i)*28);brush.setStrokeWidth(buttonHeight*(.025f+i*.028f));glow.drawPath(rim,brush);}
        brush.setColor(0xffffe6a3);brush.setAlpha(235);brush.setStrokeWidth(buttonHeight*.025f);glow.drawPath(rim,brush);
    }'''),
('''            // Rim geometry is cached on layout. Gold bloom stays inside the button.
            p.setStyle(Paint.Style.STROKE);p.setStrokeJoin(Paint.Join.ROUND);
            for(int i=3;i>=1;i--){
                p.setColor(0xffffa72e);p.setAlpha((int)(envelope*(48+(3-i)*28)));
                p.setStrokeWidth(buttonHeight*(.025f+i*.028f));c.drawPath(rim,p);
            }
            p.setColor(0xffffe6a3);p.setAlpha((int)(235*envelope));
            p.setStrokeWidth(buttonHeight*.025f);c.drawPath(rim,p);
            p.setStyle(Paint.Style.FILL);''','''            // Static gold bloom cached on layout. Only alpha and sword positions change.
            p.setStyle(Paint.Style.FILL);p.setAlpha((int)(255*envelope));
            if(glowCache!=null)c.drawBitmap(glowCache,0,0,p);
            p.setAlpha(255);''')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Approved resource changed'
print('BUILD64_ART PASS: nine independent vector assets, native controls, compact stage, cached gold glow')
