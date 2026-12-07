"""Apply the Build 56 character-creation candidate to the Build 55 source tree."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
java=root/'app/src/main/java/com/gemblade/skies'
def change(path, pairs):
    p=root/path
    s=p.read_text(encoding='utf-8')
    for old,new in pairs:
        assert s.count(old)==1, f'Unexpected character creation anchor {path}: {old}'
        s=s.replace(old,new,1)
    if p.suffix=='.py': compile(s,str(p),'exec')
    p.write_text(s,encoding='utf-8')

(java/'CharacterCreation.java').write_text(r'''package com.gemblade.skies;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.ColorStateList;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.text.InputFilter;
import android.text.InputType;
import android.view.*;
import android.view.inputmethod.InputMethodManager;
import android.widget.*;
import java.util.Random;

/** Native, local character profile editor. Preview is original vector prototype art, not final 3D assets. */
final class CharacterCreation extends FrameLayout {
    private static final int GOLD=0xffffdc85, BLUE=0xff102d59;
    private static final int[] HAIR={0xffc9d9ef,0xff3c2d50,0xffd3a651,0xffa95649,0xff6ebbea,0xff7152a0};
    private static final String[] COLORS={"เงิน","ดำ","ทอง","แดง","ฟ้า","ม่วง"};
    private static final String[] STYLES={"สั้น","ปัดข้าง","ยาว"};
    private final SharedPreferences profile;
    private final EditText name;
    private final TextView status;
    private final Avatar avatar;
    private final Button[] genderButtons=new Button[2], styleButtons=new Button[3], colorButtons=new Button[6];
    private int gender,style,color;
    private final Runnable exit;
    private final View.OnClickListener feedback;
    CharacterCreation(Context context,Bitmap sky,Runnable exit,View.OnClickListener feedback){
        super(context);this.exit=exit;this.feedback=feedback;
        profile=context.getSharedPreferences("character_profile_v1",Context.MODE_PRIVATE);
        gender=bounded(profile.getInt("gender",0),2);style=bounded(profile.getInt("style",0),3);color=bounded(profile.getInt("color",0),HAIR.length);
        setBackgroundColor(0xff091c3b);
        ImageView backdrop=new ImageView(context);backdrop.setImageBitmap(sky);backdrop.setScaleType(ImageView.ScaleType.CENTER_CROP);
        backdrop.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);addView(backdrop,new LayoutParams(-1,-1));
        View shade=new View(context);shade.setBackgroundColor(0x88071739);addView(shade,new LayoutParams(-1,-1));
        ScrollView scroll=new ScrollView(context);scroll.setFillViewport(true);scroll.setClipToPadding(false);addView(scroll,new LayoutParams(-1,-1));
        LinearLayout box=new LinearLayout(context);box.setOrientation(LinearLayout.VERTICAL);box.setGravity(Gravity.CENTER_HORIZONTAL);
        box.setPadding(dp(12),dp(8),dp(12),dp(12));box.setFocusableInTouchMode(true);scroll.addView(box,new ScrollView.LayoutParams(-1,-2));
        setOnApplyWindowInsetsListener((v,insets)->{scroll.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());return insets;});
        LinearLayout header=row(box);
        Button back=button("กลับ",false);back.setId(R.id.character_back);header.addView(back,new LinearLayout.LayoutParams(dp(78),dp(48)));back.setOnClickListener(v->{feedback.onClick(v);exit.run();});
        TextView title=label("สร้างตัวละคร",24,true);header.addView(title,new LinearLayout.LayoutParams(0,dp(48),1));
        View spacer=new View(context);header.addView(spacer,new LinearLayout.LayoutParams(dp(78),dp(48)));
        LinearLayout stage=new LinearLayout(context);stage.setOrientation(LinearLayout.HORIZONTAL);stage.setGravity(Gravity.CENTER_VERTICAL);
        stage.setPadding(dp(5),dp(4),dp(5),dp(4));stage.setBackground(panel(0x99204d83,0xbb071934));
        box.addView(stage,new LinearLayout.LayoutParams(-1,dp(236)));
        LinearLayout portraits=new LinearLayout(context);portraits.setOrientation(LinearLayout.VERTICAL);portraits.setGravity(Gravity.CENTER);
        stage.addView(portraits,new LinearLayout.LayoutParams(dp(65),-1));
        for(int i=0;i<3;i++){final int choice=i;Button b=button(STYLES[i],false);b.setId(new int[]{R.id.character_style0,R.id.character_style1,R.id.character_style2}[i]);styleButtons[i]=b;portraits.addView(b,new LinearLayout.LayoutParams(-1,dp(52)));b.setOnClickListener(v->{feedback.onClick(v);style=choice;refresh();});}
        avatar=new Avatar(context);avatar.setId(R.id.character_preview);stage.addView(avatar,new LinearLayout.LayoutParams(0,-1,1));
        LinearLayout arrows=new LinearLayout(context);arrows.setOrientation(LinearLayout.VERTICAL);arrows.setGravity(Gravity.CENTER);
        stage.addView(arrows,new LinearLayout.LayoutParams(dp(48),-1));
        Button prev=button("‹",false),next=button("›",false);
        prev.setContentDescription("ทรงผมก่อนหน้า");next.setContentDescription("ทรงผมถัดไป");
        arrows.addView(prev,new LinearLayout.LayoutParams(-1,dp(48)));arrows.addView(next,new LinearLayout.LayoutParams(-1,dp(48)));
        prev.setOnClickListener(v->{feedback.onClick(v);style=(style+2)%3;refresh();});next.setOnClickListener(v->{feedback.onClick(v);style=(style+1)%3;refresh();});
        LinearLayout controls=new LinearLayout(context);controls.setOrientation(LinearLayout.VERTICAL);controls.setPadding(dp(10),dp(6),dp(10),dp(6));controls.setBackground(panel(0xee184677,0xf7081d43));
        LinearLayout.LayoutParams cp=new LinearLayout.LayoutParams(-1,-2);cp.topMargin=dp(8);box.addView(controls,cp);
        controls.addView(label("ชื่อฮีโร่",16,true));
        LinearLayout naming=row(controls);
        name=new EditText(context);name.setId(R.id.character_name);name.setSingleLine(true);name.setTextColor(0xfff1f8ff);name.setHintTextColor(0xffa9c5e6);name.setHint("ตั้งชื่อ 2–12 ตัวอักษร");
        name.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);name.setFilters(new InputFilter[]{new InputFilter.LengthFilter(24)});
        name.setText(profile.getString("name",""));name.setTextSize(16);name.setPadding(dp(10),0,dp(6),0);name.setBackground(panel(0xff0c2348,0xff091b39));
        naming.addView(name,new LinearLayout.LayoutParams(0,dp(48),1));
        Button random=button("สุ่ม",false);random.setId(R.id.character_random);random.setContentDescription("สุ่มชื่อฮีโร่");naming.addView(random,new LinearLayout.LayoutParams(dp(76),dp(48)));
        random.setOnClickListener(v->{feedback.onClick(v);String[] names={"Aster","Nova","Orion","Luna","Aria","Sol","Atlas","Lyra"};String pick=names[new Random().nextInt(names.length)];if(pick.equals(name.getText().toString()))pick=names[(java.util.Arrays.asList(names).indexOf(pick)+1)%names.length];name.setText(pick);name.setSelection(name.length());hideKeyboard();});
        TextView hint=label("2–12 ตัวอักษร • ตัวอักษรและตัวเลขเท่านั้น",11,false);controls.addView(hint);
        controls.addView(label("เพศ",16,true));LinearLayout genders=row(controls);
        for(int i=0;i<2;i++){final int choice=i;Button b=button(i==0?"ชาย":"หญิง",false);b.setId(i==0?R.id.character_male:R.id.character_female);genderButtons[i]=b;genders.addView(b,new LinearLayout.LayoutParams(0,dp(44),1));b.setOnClickListener(v->{feedback.onClick(v);gender=choice;refresh();});}
        controls.addView(label("สีผม",16,true));LinearLayout palette=row(controls);
        for(int i=0;i<HAIR.length;i++){final int choice=i;Button b=new Button(context);b.setAllCaps(false);b.setMinWidth(0);b.setMinimumWidth(0);b.setMinHeight(0);b.setMinimumHeight(0);b.setPadding(0,0,0,0);b.setTextColor(0xffffffff);b.setTextSize(13);b.setContentDescription("สีผม "+COLORS[i]);b.setSoundEffectsEnabled(false);
            b.setId(new int[]{R.id.character_color0,R.id.character_color1,R.id.character_color2,R.id.character_color3,R.id.character_color4,R.id.character_color5}[i]);colorButtons[i]=b;
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,dp(40),1);p.setMargins(dp(2),0,dp(2),0);palette.addView(b,p);b.setOnClickListener(v->{feedback.onClick(v);color=choice;refresh();});}
        status=label("",13,false);status.setId(R.id.character_status);status.setMinHeight(dp(28));controls.addView(status);
        Button create=button("สร้างตัวละคร",true);create.setId(R.id.character_create);box.addView(create,new LinearLayout.LayoutParams(-1,dp(64)));
        create.setOnClickListener(v->{feedback.onClick(v);save();});
        refresh();box.requestFocus();
        android.util.Log.i("GembladeCharacter","opened");
    }
    private int bounded(int n,int max){return n>=0&&n<max?n:0;}
    private int dp(float n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private LinearLayout row(LinearLayout parent){LinearLayout l=new LinearLayout(getContext());l.setOrientation(LinearLayout.HORIZONTAL);l.setGravity(Gravity.CENTER_VERTICAL);parent.addView(l,new LinearLayout.LayoutParams(-1,-2));return l;}
    private TextView label(String s,int sp,boolean gold){TextView t=new TextView(getContext());t.setText(s);t.setTextSize(sp);t.setTextColor(gold?GOLD:0xffdceeff);t.setGravity(Gravity.CENTER);if(gold)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);return t;}
    private GradientDrawable panel(int top,int bottom){GradientDrawable d=new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,new int[]{top,bottom});d.setCornerRadius(dp(10));d.setStroke(dp(1.5f),0xffd7b766);return d;}
    private Button button(String s,boolean primary){Button b=new Button(getContext());b.setText(s);b.setAllCaps(false);b.setTextSize(primary?21:14);b.setTextColor(GOLD);b.setTypeface(Typeface.DEFAULT,Typeface.BOLD);b.setPadding(dp(3),0,dp(3),0);b.setMinWidth(0);b.setMinimumWidth(0);b.setMinHeight(0);b.setMinimumHeight(0);b.setBackgroundTintList(null);b.setBackground(new CrystalFrame(primary,false));b.setSoundEffectsEnabled(false);return b;}
    private void refresh(){for(int i=0;i<2;i++)genderButtons[i].setSelected(i==gender);for(int i=0;i<3;i++)styleButtons[i].setSelected(i==style);
        for(int i=0;i<HAIR.length;i++){Button b=colorButtons[i];GradientDrawable d=new GradientDrawable();d.setColor(HAIR[i]);d.setCornerRadius(dp(6));d.setStroke(dp(i==color?3:1),i==color?GOLD:0xff6689ae);b.setBackgroundTintList(null);b.setBackground(d);b.setSelected(i==color);b.setText(i==color?"✓":"");b.setTextColor(i==0||i==2||i==4?0xff152b4a:0xffffffff);}
        avatar.setContentDescription("ตัวอย่างฮีโร่ "+(gender==0?"ชาย":"หญิง")+" ผม"+STYLES[style]+" สี"+COLORS[color]);avatar.invalidate();}
    private void hideKeyboard(){InputMethodManager manager=(InputMethodManager)getContext().getSystemService(Context.INPUT_METHOD_SERVICE);if(manager!=null)manager.hideSoftInputFromWindow(name.getWindowToken(),0);name.clearFocus();}
    static boolean validName(String s){int count=s.codePointCount(0,s.length());if(count<2||count>12)return false;boolean base=false;for(int i=0;i<s.length();){int c=s.codePointAt(i);i+=Character.charCount(c);int type=Character.getType(c);if(Character.isLetterOrDigit(c))base=true;else if(type!=Character.NON_SPACING_MARK&&type!=Character.COMBINING_SPACING_MARK)return false;else if(!base)return false;}return base;}
    private void save(){String value=name.getText().toString();if(!validName(value)){status.setText("ชื่อไม่ถูกต้อง กรุณาใช้ 2–12 ตัวอักษรหรือตัวเลข");status.setTextColor(0xffffb39f);return;}
        hideKeyboard();if(profile.edit().putInt("schema",1).putString("name",value).putInt("gender",gender).putInt("style",style).putInt("color",color).commit()){status.setText("บันทึกตัวละครแล้ว • รอเปิดหน้าถัดไป");status.setTextColor(0xffaaffd6);android.util.Log.i("GembladeCharacter","saved schema=1");}else{status.setText("บันทึกไม่สำเร็จ กรุณาลองใหม่");status.setTextColor(0xffffb39f);}}
    private final class Avatar extends View {
        private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        Avatar(Context c){super(c);setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_YES);}
        private void oval(Canvas c,float l,float t,float r,float b,int fill){p.setShader(null);p.setStyle(Paint.Style.FILL);p.setColor(fill);c.drawOval(l,t,r,b,p);}
        private void polygon(Canvas c,int color,float... xy){Path path=new Path();path.moveTo(xy[0],xy[1]);for(int i=2;i<xy.length;i+=2)path.lineTo(xy[i],xy[i+1]);path.close();p.setStyle(Paint.Style.FILL);p.setShader(null);p.setColor(color);c.drawPath(path,p);}
        @Override protected void onDraw(Canvas c){super.onDraw(c);float scale=Math.min(getWidth()/200f,getHeight()/260f);if(scale<=0)return;c.save();c.translate((getWidth()-200*scale)/2,(getHeight()-260*scale)/2);c.scale(scale,scale);
            oval(c,26,226,174,250,0x7025c9ff);oval(c,43,230,157,246,0x9043a9dc);
            int hair=HAIR[color],skin=gender==0?0xfff2bf95:0xfff7c9ac;
            if(style==2)oval(c,42,28,158,163,hair);
            polygon(c,0xff7c243e,70,116,133,116,157,218,46,218);
            polygon(c,0xff182d55,72,173,96,173,94,233,61,233);polygon(c,0xff182d55,104,173,128,173,139,233,106,233);
            polygon(c,0xffd6a84b,62,211,95,211,94,236,53,236);polygon(c,0xffd6a84b,105,211,138,211,147,236,106,236);
            polygon(c,0xff314e86,65,122,135,122,129,181,71,181);
            polygon(c,0xffe8bb62,66,126,100,144,135,126,128,156,100,175,73,156);
            polygon(c,0xff13386b,73,132,100,151,127,132,121,153,100,165,79,153);
            oval(c,40,118,80,153,0xffefc36d);oval(c,120,118,160,153,0xffefc36d);
            oval(c,45,139,68,185,0xff264778);oval(c,132,139,155,185,0xff264778);
            oval(c,44,174,69,194,skin);oval(c,131,174,156,194,skin);
            polygon(c,0xffd6aa50,51,174,60,174,61,192,51,192);polygon(c,0xffe3faff,53,190,67,188,59,244,45,256);polygon(c,0xff4ad8ff,59,190,62,190,53,244,45,256);
            oval(c,44,41,156,125,skin);oval(c,37,75,53,97,skin);oval(c,147,75,163,97,skin);
            oval(c,42,24,158,78,hair);
            if(style==0){polygon(c,hair,44,61,45,38,67,25,62,8,83,19,105,8,125,22,151,17,157,43,153,70,132,56,113,75,96,50,75,73,66,49);}
            else if(style==1){polygon(c,hair,44,63,42,39,66,20,100,16,139,23,161,49,149,69,127,46,104,79,92,57,70,73,61,49);}
            else {polygon(c,hair,44,67,42,43,61,22,98,14,136,24,155,45,157,100,145,117,143,63,120,48,101,61,80,49,58,66,56,119,43,106);}
            oval(c,63,78,87,99,0xfff7fbff);oval(c,113,78,137,99,0xfff7fbff);
            oval(c,72,78,86,98,0xff244f86);oval(c,114,78,128,98,0xff244f86);
            oval(c,76,80,82,86,0xffffffff);oval(c,118,80,124,86,0xffffffff);
            oval(c,67,101,83,109,0x55ed7b7b);oval(c,117,101,133,109,0x55ed7b7b);
            oval(c,92,108,108,112,0xff9b524b);oval(c,94,143,106,158,0xff65e4ff);
            c.restore();}
    }
}
''',encoding='utf-8')
change('app/src/main/res/values/ids.xml', [('</resources>', ''.join('    <item type="id" name="character_'+x+'"/>\n' for x in ['back','preview','name','random','male','female','style0','style1','style2','color0','color1','color2','color3','color4','color5','status','create'])+'</resources>')])
change('app/src/main/java/com/gemblade/skies/MainActivity.java', [
('    private TitleRoot root;','    private TitleRoot root;\n    private CharacterCreation character;'),
('        // Stage two is deliberately gated until actual character-creation content exists.','        // The approved loading gate now opens the character creation candidate.'),
('gameLoading.finishGameGate(this::returnFromGameLoading);','gameLoading.finishGameGate(()->openCharacter(sky));'),
('    @Override public void onBackPressed(){if(gameLoading!=null)returnFromGameLoading();else super.onBackPressed();}', '''    private void openCharacter(android.graphics.Bitmap sky){
        if(gameLoading==null||destroyed)return;
        try{character=new CharacterCreation(this,sky,this::returnFromCharacter,v->feedback(v,false));}
        catch(RuntimeException|OutOfMemoryError e){android.util.Log.e("GembladeCharacter","open_failed",e);gameLoading.fail(this::beginGameLoading);return;}
        gameGeneration++;gameWorker=null;gameLoading.setGameActive(false);gameLoading=null;
        root.scene.setActive(false);setContentView(character);character.requestApplyInsets();
    }
    private void returnFromCharacter(){
        if(character==null)return;
        character=null;setContentView(root);root.requestApplyInsets();root.scene.setActive(foreground);
        android.util.Log.i("GembladeGameLoad","returned_to_title");
    }
    @Override public void onBackPressed(){if(character!=null)returnFromCharacter();else if(gameLoading!=null)returnFromGameLoading();else super.onBackPressed();}'''),
('รุ่นพัฒนาหน้าเริ่มเกม — ยังไม่เปิดระบบต่อสู้หรือหน้าถัดไป','รุ่นพัฒนาหน้าสร้างตัวละคร — ยังไม่เปิดระบบต่อสู้'),
('root.scene.setActive(gameLoading==null);','root.scene.setActive(gameLoading==null&&character==null);'),
('gameLoading=null;if(audio!=null)','gameLoading=null;character=null;if(audio!=null)')
])
change('app/src/main/java/com/gemblade/skies/TitleLoading.java',[('หน้าถัดไปยังไม่เปิดใช้งาน','พร้อมสร้างตัวละคร')])
change('tools/emulator_check.py',[
("if n.get('text')=='หน้าถัดไปยังไม่เปิดใช้งาน'","if n.get('text')=='พร้อมสร้างตัวละคร'"),
("    find_id('start_game');shot('05-title-return')",'''    find_id('character_name');shot('05-character-creation')
    tap(find_id('character_create'))
    assert 'ชื่อไม่ถูกต้อง' in find_id('character_status').get('text','')
    tap(find_id('character_random'))
    name=find_id('character_name').get('text','')
    assert 2<=len(name)<=12 and name.isalnum()
    tap(find_id('character_female'));tap(find_id('character_style2'));tap(find_id('character_color3'))
    preview=find_id('character_preview').get('content-desc','')
    assert 'หญิง' in preview and 'ยาว' in preview and 'แดง' in preview
    shot('05-character-customized')
    tap(find_id('character_create'))
    assert 'บันทึกตัวละครแล้ว' in find_id('character_status').get('text','')
    raw=adb('exec-out','run-as',PKG,'cat','shared_prefs/character_profile_v1.xml')
    (OUT/'character-profile.xml').write_bytes(raw)
    values={n.get('name'):n.get('value',n.text) for n in ET.fromstring(raw)}
    assert values['name']==name and values['gender']=='1' and values['style']=='2' and values['color']=='3' and values['schema']=='1'
    shot('05-character-saved')
    tap(find_id('character_back'));find_id('start_game');shot('05-title-return')
    (OUT/'CHARACTER_CREATION_RESULT.txt').write_text('PASS: native character screen, invalid name rejected, randomized valid name, live option preview, saved local profile and back navigation. Final art and gameplay remain gated.\\n',encoding='utf-8')'''),
("actual return tested by game loading flow.","actual character navigation and return tested by game loading flow."),
("prepared local scene gate, return to title. No character/game content claimed.","prepared local scene gate, character creation and return to title. Gameplay remains gated."),
("Post-start game loading remains gated until real game content exists.","Post-start game loading opens character creation; gameplay remains gated."),
("information dialog, approval gate and 3 viewport captures.","information dialog, character creation and 3 viewport captures.")
])
print('CHARACTER_CREATION_PATCH PASS: source anchors verified')
