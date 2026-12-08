"""Dedicated reference-layout name-only screen. Existing art is provisional.
Never crop the user's UI reference or change any previous screen's resources.
"""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
java=root/'app/src/main/java/com/gemblade/skies'
assets=root/'app/src/main/res'
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in assets.rglob('*') if p.is_file()}
def edit(path,pairs):
    s=path.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(path),a,s.count(a))
        s=s.replace(a,b)
    path.write_text(s,encoding='utf-8')

edit(java/'CharacterName.java',[
('if(count<2||count>12)return false;','if(count<3||count>16)return false;'),
('            if(cp>=0x0e50&&cp<=0x0e59){thaiBase=false;continue;}\n',''),
('String[] valid={"Foam","SkyTest58","AB","ABCDEFGHIJKL","123","นักรบ","ฟ้า","อัศวิน","ไทย12","๑๒","Abฟ้า"};','String[] valid={"Foam","SkyTest58","ABC","ABCDEFGHIJKL","ABCDEFGHIJKLMNOP","123","นักรบ","ฟ้า","อัศวิน","ไทย12","Abฟ้า"};'),
('String[] invalid={"","A","ABCDEFGHIJKLM",','String[] invalid={"","A","AB","01","ABCDEFGHIJKLMNOPQ","๑๒๓",')
])

(java/'CharacterReferenceLayout.java').write_text('''package com.gemblade.skies;

/** Coordinates from the approved 864 x 1536 design. Independent native controls. */
final class CharacterReferenceLayout {
    static final int WIDTH=864, HEIGHT=1536;
    record Box(int l,int t,int r,int b){
        int width(){return r-l;} int height(){return b-t;}
        boolean intersects(Box q){return l<q.r&&q.l<r&&t<q.b&&q.t<b;}
    }
    static final Box LOGO=new Box(280,6,584,158);
    static final Box BANNER=new Box(158,166,706,319);
    static final Box HERO=new Box(192,320,566,796);
    static final Box PANEL=new Box(25,839,839,1470);
    static final Box HEADING=new Box(132,890,732,978);
    static final Box INPUT=new Box(95,997,650,1092);
    static final Box DICE=new Box(655,991,774,1098);
    static final Box RULES=new Box(95,1116,774,1259);
    static final Box SCROLL=new Box(118,1140,212,1228);
    static final Box RULE_TITLE=new Box(222,1129,744,1171);
    static final Box RULE_ONE=new Box(222,1172,744,1209);
    static final Box RULE_TWO=new Box(222,1209,744,1244);
    static final Box STATUS=new Box(95,1260,774,1284);
    static final Box BACK=new Box(84,1291,396,1406);
    static final Box PLAY=new Box(399,1285,788,1431);
    static float scale(int w){return w/(float)WIDTH;}
    static int naturalHeight(int w){return Math.round(HEIGHT*scale(w));}
    static Box map(Box b,int w,int h){
        float s=scale(w);int y=Math.max(0,(h-naturalHeight(w))/2);
        return new Box(Math.round(b.l*s),y+Math.round(b.t*s),Math.round(b.r*s),y+Math.round(b.b*s));
    }
    static void assertInside(Box b,int w,int h){if(b.l<0||b.t<0||b.r>w||b.b>h||b.width()<=0||b.height()<=0)throw new AssertionError("layout "+b);}
    public static void main(String[] args){
        int assertions=0;
        for(int[] viewport:new int[][]{{864,1536},{1080,2340},{1080,2400},{320,540},{480,720}}){
            int w=viewport[0],h=Math.max(viewport[1],naturalHeight(w));
            for(Box b:new Box[]{LOGO,BANNER,HERO,PANEL,HEADING,INPUT,DICE,RULES,SCROLL,RULE_TITLE,RULE_ONE,RULE_TWO,STATUS,BACK,PLAY}){assertInside(map(b,w,h),w,h);assertions++;}
            for(Box[] pair:new Box[][]{{INPUT,DICE},{BACK,PLAY},{INPUT,RULES},{RULES,BACK},{STATUS,PLAY},{STATUS,BACK},{BANNER,HERO},{HERO,PANEL}}){
                if(map(pair[0],w,h).intersects(map(pair[1],w,h)))throw new AssertionError("overlap");
                assertions++;
            }
        }
        System.out.println("CHARACTER_REFERENCE_LAYOUT PASS: "+assertions+" bounds and overlap checks");
    }
}
''',encoding='utf-8')

(java/'CharacterCreation.java').write_text('''package com.gemblade.skies;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.*;
import android.graphics.drawable.Drawable;
import android.os.Build;
import android.os.SystemClock;
import android.text.*;
import android.view.*;
import android.view.inputmethod.InputMethodManager;
import android.widget.*;
import static com.gemblade.skies.CharacterReferenceLayout.*;

final class CharacterCreation extends FrameLayout {
    interface Feedback {void play(String id,boolean primary);}
    private final SharedPreferences profile;
    private final EditText name;
    private final TextView status;
    private final Board board;
    private final SceneArt scene;
    private final java.util.Random random=new java.util.Random();
    private boolean saving;
    private String lastSaved;
    CharacterCreation(Context c,TitleResources resources,InteractionFeedback interaction,Feedback feedback,Runnable back){
        super(c);
        profile=c.getSharedPreferences("character_profile",Context.MODE_PRIVATE);
        setBackgroundColor(0xff09254f);
        ScrollView scroll=new ScrollView(c);
        scroll.setFillViewport(true);scroll.setClipToPadding(true);scroll.setVerticalScrollBarEnabled(false);
        board=new Board(c);board.setFocusableInTouchMode(true);
        scene=new SceneArt(c,resources.image(R.drawable.title_logo));
        board.addView(scene);
        scroll.addView(board,new ScrollView.LayoutParams(-1,-2));
        addView(scroll,new LayoutParams(-1,-1));
        TextView banner=label("สร้างตัวละคร",53,true);banner.setBackground(new PremiumStartFrame(resources.image(R.drawable.title_secondary_premium)));
        board.place(banner,BANNER,53,0);
        View panel=new View(c);panel.setBackground(new GoldPlate(false));board.place(panel,PANEL,0,0);
        TextView heading=label("ตั้งชื่อตัวละคร",48,true);board.place(heading,HEADING,48,0);
        name=new EditText(c);name.setSingleLine(true);name.setTextColor(0xfff7faff);
        name.setHintTextColor(0xffb9c7dc);name.setHint("กรอกชื่อตัวละคร...");name.setContentDescription("กรอกชื่อตัวละคร");
        name.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        name.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_DONE);
        name.setGravity(Gravity.CENTER_VERTICAL);name.setBackground(new GoldPlate(true));
        name.setHapticFeedbackEnabled(false);name.setOnClickListener(v->feedback.play("character_name",false));
        board.place(name,INPUT,32,1);
        Button dice=new Button(c);dice.setText("");dice.setAllCaps(false);dice.setContentDescription("สุ่ม");
        dice.setBackgroundTintList(null);dice.setBackground(new GoldPlate(true));dice.setMinWidth(0);dice.setMinimumWidth(0);dice.setMinHeight(0);dice.setMinimumHeight(0);
        dice.setPadding(0,0,0,0);dice.setSoundEffectsEnabled(false);interaction.bindButton(dice);
        board.place(dice,DICE,0,0);board.place(new SymbolView(c,2),new Box(671,1002,758,1089),0,0);
        dice.setOnClickListener(v->{feedback.play("character_random",false);name.setText(CharacterName.randomDifferent(name.getText().toString(),random));name.setSelection(name.length());});
        View rules=new View(c);rules.setBackground(new GoldPlate(true));board.place(rules,RULES,0,0);
        board.place(new SymbolView(c,3),SCROLL,0,0);
        TextView ruleTitle=label("กฎการตั้งชื่อ",27,true);ruleTitle.setGravity(Gravity.LEFT|Gravity.CENTER_VERTICAL);board.place(ruleTitle,RULE_TITLE,27,0);
        TextView rule1=label("ความยาว 3 – 16 ตัวอักษร",23,false);rule1.setGravity(Gravity.LEFT|Gravity.CENTER_VERTICAL);board.place(rule1,RULE_ONE,23,0);
        TextView rule2=label("ภาษาไทย อังกฤษ และตัวเลข (0–9)",23,false);rule2.setGravity(Gravity.LEFT|Gravity.CENTER_VERTICAL);board.place(rule2,RULE_TWO,23,0);
        status=label("",23,false);status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);board.place(status,STATUS,23,0);
        Button backButton=button("กลับ",false,resources,interaction);
        Button play=button("เริ่มเล่น",true,resources,interaction);
        board.place(backButton,BACK,43,4);board.place(play,PLAY,49,5);
        backButton.setOnClickListener(v->{feedback.play("character_back",false);hideKeyboard();back.run();});
        play.setOnClickListener(v->{feedback.play("character_confirm",true);saveName();});
        name.setOnEditorActionListener((v,action,event)->{if(action==android.view.inputmethod.EditorInfo.IME_ACTION_DONE){feedback.play("character_confirm",true);saveName();return true;}return false;});
        lastSaved=profile.getString("name","");
        if(CharacterName.valid(lastSaved)){name.setText(lastSaved);savedStatus();}
        name.addTextChangedListener(new TextWatcher(){
            public void beforeTextChanged(CharSequence s,int a,int n,int after){}
            public void onTextChanged(CharSequence s,int a,int before,int count){status.setText("");}
            public void afterTextChanged(Editable e){}
        });
        board.requestFocus();
        setOnApplyWindowInsetsListener((v,in)->{
            int l,t,r,b;
            if(Build.VERSION.SDK_INT>=30){
                Insets bars=in.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
                Insets ime=in.getInsets(WindowInsets.Type.ime());
                l=bars.left;t=bars.top;r=bars.right;b=Math.max(bars.bottom,ime.bottom);
            }else{l=in.getSystemWindowInsetLeft();t=in.getSystemWindowInsetTop();r=in.getSystemWindowInsetRight();b=in.getSystemWindowInsetBottom();}
            scroll.setPadding(l,t,r,b);
            return in;
        });
    }
    void setActive(boolean active,boolean motion){scene.setActive(active&&motion);}
    private void saveName(){
        if(saving)return;
        String value=CharacterName.normalized(name.getText().toString());
        if(!CharacterName.valid(value)){status.setTextColor(0xffffb4a4);status.setText("ชื่อไม่ถูกต้อง");return;}
        saving=true;
        try{
            if(!value.equals(lastSaved)){
                if(!profile.edit().putString("name",value).commit()){status.setTextColor(0xffffb4a4);status.setText("บันทึกไม่สำเร็จ");return;}
                lastSaved=value;
                android.util.Log.i("GembladeCharacter","name_saved; home_locked=true");
            }
            hideKeyboard();name.clearFocus();board.requestFocus();savedStatus();
        }finally{saving=false;}
    }
    private void savedStatus(){status.setTextColor(0xff9ff4bb);status.setText("บันทึกตัวละครแล้ว");}
    void hideKeyboard(){InputMethodManager imm=(InputMethodManager)getContext().getSystemService(Context.INPUT_METHOD_SERVICE);if(imm!=null)imm.hideSoftInputFromWindow(name.getWindowToken(),0);}
    private TextView label(String value,int size,boolean bold){
        TextView t=new TextView(getContext());t.setText(value);t.setGravity(Gravity.CENTER);t.setIncludeFontPadding(false);
        t.setTextColor(bold?0xffffe4a0:0xffedf6ff);t.setTypeface(Typeface.DEFAULT,bold?Typeface.BOLD:Typeface.NORMAL);
        if(bold)t.setShadowLayer(2,1,2,0xff402004);
        return t;
    }
    private Button button(String title,boolean primary,TitleResources resources,InteractionFeedback interaction){
        Button b=new Button(getContext());b.setAllCaps(false);b.setText(title);b.setGravity(Gravity.CENTER);
        b.setTextColor(0xffffe4a0);b.setTypeface(Typeface.DEFAULT,Typeface.BOLD);b.setIncludeFontPadding(false);
        b.setBackgroundTintList(null);b.setBackground(new PremiumStartFrame(resources.image(primary?R.drawable.title_start_premium:R.drawable.title_secondary_premium)));
        b.setMinWidth(0);b.setMinHeight(0);b.setMinimumWidth(0);b.setMinimumHeight(0);b.setPadding(0,0,0,0);
        b.setSoundEffectsEnabled(false);interaction.bindButton(b);return b;
    }
    private static final class Board extends FrameLayout {
        record Child(View v,Box box,int text,int icon){}
        private final java.util.ArrayList<Child> items=new java.util.ArrayList<>();
        Board(Context c){super(c);setClipChildren(true);}
        void place(View v,Box box,int text,int icon){items.add(new Child(v,box,text,icon));addView(v);}
        @Override protected void onMeasure(int ws,int hs){
            int w=MeasureSpec.getSize(ws),h=Math.max(naturalHeight(w),MeasureSpec.getSize(hs));
            setMeasuredDimension(w,h);float s=scale(w);
            getChildAt(0).measure(MeasureSpec.makeMeasureSpec(w,MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(h,MeasureSpec.EXACTLY));
            for(Child item:items){
                View v=item.v();Box box=map(item.box(),w,h);
                if(v instanceof TextView t){
                    if(item.text()>0)t.setTextSize(android.util.TypedValue.COMPLEX_UNIT_PX,item.text()*s);
                    if(item.icon()>0){
                        Symbol icon=new Symbol(item.icon());int side=Math.round((item.icon()==1?52:62)*s);
                        icon.setBounds(0,0,side,side);t.setCompoundDrawables(icon,null,null,null);
                        t.setCompoundDrawablePadding(Math.round(9*s));
                        int padding=Math.round((item.icon()==1?23:46)*s);t.setPadding(padding,0,padding,0);
                    }
                }
                v.measure(MeasureSpec.makeMeasureSpec(box.width(),MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(box.height(),MeasureSpec.EXACTLY));
            }
        }
        @Override protected void onLayout(boolean changed,int l,int t,int r,int b){
            int w=r-l,h=b-t;getChildAt(0).layout(0,0,w,h);
            for(Child item:items){Box q=map(item.box(),w,h);item.v().layout(q.l(),q.t(),q.r(),q.b());}
        }
    }
    private static final class SceneArt extends View {
        private final Bitmap sky,hero,logo;
        private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
        private final RectF target=new RectF();
        private boolean active;
        private long accumulated,start;
        SceneArt(Context c,Bitmap logo){
            super(c);this.logo=logo;
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;
            sky=BitmapFactory.decodeResource(getResources(),R.drawable.sky_environment,o);
            hero=BitmapFactory.decodeResource(getResources(),R.drawable.hero_title,o);
            if(sky==null||hero==null)throw new IllegalStateException("Missing independent provisional character scene resources");
            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        }
        void setActive(boolean value){
            if(active==value)return;long now=SystemClock.uptimeMillis();
            if(active)accumulated+=now-start;else start=now;
            active=value;invalidate();
        }
        @Override protected void onDetachedFromWindow(){setActive(false);super.onDetachedFromWindow();}
        @Override protected void onDraw(Canvas c){
            super.onDraw(c);
            float s=scale(getWidth()),y=Math.max(0,(getHeight()-naturalHeight(getWidth()))/2f);
            if(s<=0)return;
            paint.setShader(null);paint.setAlpha(255);
            c.drawBitmap(sky,null,new RectF(0,0,getWidth(),getHeight()),paint);
            c.save();c.translate(0,y);c.scale(s,s);
            c.drawBitmap(sky,null,new RectF(0,0,WIDTH,HEIGHT),paint);
            // Place the separately authored environment's platform near the
            // reference hero's feet. Fade the join; no UI screenshot is used.
            int sourceTop=Math.round(sky.getHeight()*.76f);
            Rect src=new Rect(0,sourceTop,sky.getWidth(),sky.getHeight());
            RectF stage=new RectF(0,646,WIDTH,1014);
            int layer=c.saveLayer(stage,null);
            c.drawBitmap(sky,src,stage,paint);
            paint.setShader(new LinearGradient(0,646,0,1014,new int[]{0x00ffffff,0xffffffff,0xffffffff,0x00ffffff},new float[]{0,.23f,.68f,1},Shader.TileMode.CLAMP));
            paint.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.DST_IN));c.drawRect(stage,paint);
            paint.setXfermode(null);paint.setShader(null);c.restoreToCount(layer);
            long phase=accumulated+(active?SystemClock.uptimeMillis()-start:0);
            float pulse=(float)(.5+.5*Math.sin(phase/1200.0));
            paint.setShader(new RadialGradient(430,778,300,new int[]{0x004acbff,(int)(35+30*pulse)<<24|0x0051d6ff,0x004acbff},new float[]{0,.75f,1},Shader.TileMode.CLAMP));
            c.save();c.scale(1,.25f,430,778);c.drawCircle(430,778,300,paint);c.restore();paint.setShader(null);
            float breath=1f+(active?.006f*(float)Math.sin(phase/900.0):0f);
            c.save();c.scale(1,breath,430,788);drawFit(c,hero,HERO);c.restore();
            drawFit(c,logo,LOGO);
            c.restore();
            if(active)postInvalidateDelayed(50);
        }
        private void drawFit(Canvas c,Bitmap bitmap,Box box){
            float s=Math.min(box.width()/(float)bitmap.getWidth(),box.height()/(float)bitmap.getHeight());
            float w=bitmap.getWidth()*s,h=bitmap.getHeight()*s,x=(box.l()+box.r()-w)/2f,y=box.b()-h;
            target.set(x,y,x+w,y+h);c.drawBitmap(bitmap,null,target,paint);
        }
    }
    /** Independently drawn scalable blue/gold panels, not baked text. */
    private static final class GoldPlate extends Drawable {
        private final boolean compact;private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        GoldPlate(boolean compact){this.compact=compact;}
        @Override public void draw(Canvas c){
            Rect b=getBounds();if(b.isEmpty())return;c.save();c.translate(b.left,b.top);
            float w=b.width(),h=b.height(),unit=Math.min(w,h),edge=unit*(compact?.04f:.023f);
            RectF r=new RectF(edge,edge,w-edge,h-edge);float radius=unit*(compact?.20f:.065f);
            p.setStyle(Paint.Style.FILL);
            p.setShader(new LinearGradient(0,0,0,h,new int[]{0xfffce8a1,0xff9f5510,0xfffbe29a,0xffb66d17,0xffffe4a6},null,Shader.TileMode.CLAMP));
            c.drawRoundRect(r,radius,radius,p);
            r.inset(edge,edge);p.setShader(new LinearGradient(0,0,0,h,new int[]{0xff103b79,0xff061b43,0xff164481},null,Shader.TileMode.CLAMP));
            c.drawRoundRect(r,radius,radius,p);p.setShader(null);
            p.setStyle(Paint.Style.STROKE);p.setColor(0xfff2cf79);p.setStrokeWidth(Math.max(1,edge*.24f));c.drawRoundRect(r,radius,radius,p);
            p.setStyle(Paint.Style.FILL);
            if(!compact){float d=edge*1.4f;for(float x:new float[]{w/2})for(float y:new float[]{d,h-d}){Path diamond=new Path();diamond.moveTo(x,y-d);diamond.lineTo(x+d,y);diamond.lineTo(x,y+d);diamond.lineTo(x-d,y);diamond.close();p.setColor(0xffe8b85b);c.drawPath(diamond,p);c.save();c.scale(.65f,.65f,x,y);p.setColor(0xff4ed9ff);c.drawPath(diamond,p);c.restore();}}
            c.restore();
        }
        @Override public void setAlpha(int alpha){p.setAlpha(alpha);invalidateSelf();}
        @Override public void setColorFilter(ColorFilter f){p.setColorFilter(f);invalidateSelf();}
        @Override public int getOpacity(){return PixelFormat.TRANSLUCENT;}
    }
    private static final class SymbolView extends View {
        private final Symbol symbol;
        SymbolView(Context c,int kind){super(c);symbol=new Symbol(kind);setClickable(false);setFocusable(false);setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);}
        @Override protected void onDraw(Canvas c){symbol.setBounds(0,0,getWidth(),getHeight());symbol.draw(c);}
    }
    private static final class Symbol extends Drawable {
        private final int kind;private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        Symbol(int kind){this.kind=kind;}
        @Override public void draw(Canvas c){
            Rect b=getBounds();float s=Math.min(b.width(),b.height())/100f;c.save();c.translate(b.exactCenterX()-50*s,b.exactCenterY()-50*s);c.scale(s,s);
            p.setStyle(Paint.Style.FILL);p.setColor(0xffffdfa0);
            if(kind==1){Path q=new Path();q.moveTo(18,82);q.cubicTo(25,33,60,7,87,8);q.cubicTo(82,42,58,73,28,73);q.close();c.drawPath(q,p);p.setColor(0xff916736);p.setStrokeWidth(4);c.drawLine(14,90,68,31,p);}
            else if(kind==2){Path top=new Path();top.moveTo(9,26);top.lineTo(50,4);top.lineTo(91,26);top.lineTo(50,49);top.close();p.setColor(0xfffff1c2);c.drawPath(top,p);Path left=new Path();left.moveTo(9,26);left.lineTo(50,49);left.lineTo(50,94);left.lineTo(9,70);left.close();p.setColor(0xffffd083);c.drawPath(left,p);Path right=new Path();right.moveTo(50,49);right.lineTo(91,26);right.lineTo(91,70);right.lineTo(50,94);right.close();p.setColor(0xffc99a53);c.drawPath(right,p);p.setColor(0xff114178);for(float[] pt:new float[][]{{30,25},{50,14},{70,25},{50,37},{22,49},{38,71},{63,57},{79,72},{79,41}})c.drawCircle(pt[0],pt[1],5,p);}
            else if(kind==3){p.setColor(0xffffdea0);c.drawRoundRect(22,13,78,84,7,7,p);p.setColor(0xffd2984c);c.drawRoundRect(14,9,86,23,6,6,p);c.drawRoundRect(14,80,86,94,6,6,p);p.setStrokeWidth(4);p.setColor(0xff96652d);for(int y=35;y<=70;y+=11)c.drawLine(32,y,68,y,p);}
            else if(kind==4){Path a=new Path();a.moveTo(12,43);a.lineTo(46,13);a.lineTo(46,33);a.cubicTo(78,34,93,49,88,78);a.cubicTo(80,61,68,54,46,55);a.lineTo(46,73);a.close();c.drawPath(a,p);}
            else {for(int rotation:new int[]{-42,42}){c.save();c.rotate(rotation,50,50);p.setColor(0xffd5efff);Path blade=new Path();blade.moveTo(50,4);blade.lineTo(60,19);blade.lineTo(58,62);blade.lineTo(42,62);blade.lineTo(40,19);blade.close();c.drawPath(blade,p);p.setColor(0xffeab75d);c.drawRoundRect(31,60,69,70,4,4,p);c.drawRoundRect(45,68,55,92,3,3,p);c.restore();}}
            c.restore();
        }
        @Override public void setAlpha(int a){p.setAlpha(a);}
        @Override public void setColorFilter(ColorFilter f){p.setColorFilter(f);}
        @Override public int getOpacity(){return PixelFormat.TRANSLUCENT;}
    }
}
''',encoding='utf-8')
edit(java/'MainActivity.java',[
('root.showCharacterCreation(next);setContentView(root);root.requestApplyInsets();root.scene.setActive(foreground);','root.scene.setActive(false);setContentView(next);next.requestApplyInsets();next.setActive(foreground,prefs.getBoolean("motion",true));'),
('opened shared_title_scene=true','opened dedicated_reference_scene=true provisional_art=true'),
('else{root.clearCharacterCreation();characterCreation=null;setContentView(root);root.requestApplyInsets();root.scene.setActive(foreground);}','else{if(characterCreation!=null)characterCreation.setActive(false,false);characterCreation=null;setContentView(root);root.requestApplyInsets();root.scene.setActive(foreground);}'),
('characterCreation.hideKeyboard();root.clearCharacterCreation();characterCreation=null;\n        root.requestApplyInsets();root.scene.setActive(foreground);','characterCreation.hideKeyboard();characterCreation.setActive(false,false);characterCreation=null;\n        setContentView(root);root.requestApplyInsets();root.scene.setActive(foreground);'),
('if(root!=null){root.scene.setActive(gameLoading==null);if(audio!=null)audio.resume();}','if(characterCreation!=null)characterCreation.setActive(true,prefs.getBoolean("motion",true));if(root!=null){root.scene.setActive(gameLoading==null&&characterCreation==null);if(audio!=null)audio.resume();}'),
('if(root!=null)root.scene.setActive(false);if(audio!=null)audio.pause();','if(characterCreation!=null)characterCreation.setActive(false,false);if(root!=null)root.scene.setActive(false);if(audio!=null)audio.pause();'),
('gameLoading=null;characterCreation=null;if(audio!=null)','gameLoading=null;if(characterCreation!=null)characterCreation.setActive(false,false);characterCreation=null;if(audio!=null)')
])
# Remove the superseded title overlay wiring entirely, leaving old TitleRoot rendering intact.
p=java/'TitleRoot.java'
s=p.read_text(encoding='utf-8')
start=s.index('    void showCharacterCreation(');end=s.index('    @Override protected void onMeasure',start)
s=s[:start]+s[end:]
s=s.replace('    private CharacterCreation characterCreation;\n','')
s=s.replace('        if(characterCreation!=null)characterCreation.measure(MeasureSpec.makeMeasureSpec(w,MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(h,MeasureSpec.EXACTLY));\n','')
s=s.replace('if(characterCreation!=null)characterCreation.layout(0,0,right-left,bottom-top);','')
assert 'characterCreation' not in s
p.write_text(s,encoding='utf-8')

# Preserve all existing tests while updating authorized UI expectations.
p=root/'tools/emulator_check.py'
edit(p,[
("opened shared_title_scene=true","opened dedicated_reference_scene=true"),
("'Shared TitleScene not confirmed'","'Dedicated CharacterCreation scene not confirmed'"),
("tap(find_text('ยืนยัน','character-empty-confirm'))","tap(find_text('เริ่มเล่น','character-empty-confirm'))"),
("tap(find_text('ยืนยัน','character-confirm'))","tap(find_text('เริ่มเล่น','character-confirm'))"),
("tap(find_text('สุ่ม','character-random'))","tap(wait_node('character-random',lambda n:n.get('content-desc')=='สุ่ม' and n.get('clickable')=='true'))"),
("r'[A-Za-z0-9]{2,12}'","r'[A-Za-z0-9]{3,16}'"),
("Same live TitleScene reused; name-only overlay.","Dedicated reference layout; independent provisional environment and hero resources. Final artwork acceptance pending."),
("        tree=ui('00-initial-loading')\n        nodes=[n.attrib for n in tree.iter('node')]",'''        tree=ui('00-initial-loading')
        # Launcher ANR recovery is allowed only for the already identified
        # system Launcher dialog, never a game error; preserve loader assertions.
        if recover_launcher_dialog(tree):
            tree=ui('00-initial-loading-recovered')
            shot('00-initial-loading')
        nodes=[n.attrib for n in tree.iter('node')]''')
])
# Actual boundary checks using native text entry, not merely Java unit tests.
edit(p,[
("    tap(wait_node('character-random',lambda n:n.get('content-desc')=='สุ่ม' and n.get('clickable')=='true'))",'''    def hide_name_keyboard():
        ime=shell('dumpsys','input_method')
        if b'mInputShown=true' in ime or b'mShowRequested=true' in ime:
            shell('input','keyevent','KEYCODE_BACK');time.sleep(.4)
    field=wait_node('character-input-boundary',lambda n:n.get('class')=='android.widget.EditText' and n.get('content-desc')=='กรอกชื่อตัวละคร')
    tap(field);shell('input','text','AB');hide_name_keyboard()
    tap(find_text('เริ่มเล่น','character-short-confirm'));find_text('ชื่อไม่ถูกต้อง','character-short-invalid')
    field=wait_node('character-input-long',lambda n:n.get('class')=='android.widget.EditText' and n.get('content-desc')=='กรอกชื่อตัวละคร')
    tap(field);shell('input','keyevent','KEYCODE_MOVE_END');shell('input','keyevent','KEYCODE_DEL','KEYCODE_DEL');shell('input','text','ABCDEFGHIJKLMNOPQ');hide_name_keyboard()
    tap(find_text('เริ่มเล่น','character-long-confirm'));find_text('ชื่อไม่ถูกต้อง','character-long-invalid')
    tap(wait_node('character-random',lambda n:n.get('content-desc')=='สุ่ม' and n.get('clickable')=='true'))''')
])
with (root/'tools/check-layout.sh').open('a',encoding='utf-8') as f:
    f.write('\njavac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/CharacterReferenceLayout.java\njava -cp "$OUT" com.gemblade.skies.CharacterReferenceLayout\n')
after={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in assets.rglob('*') if p.is_file()}
assert before==after,'Existing resource changed'
print('BUILD59_REFERENCE_LAYOUT PASS: dedicated native name-only screen; 3-16 validation; existing assets intact; final hero/environment art pending')
