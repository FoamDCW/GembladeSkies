"""First Character Creation milestone: native name entry and persistent profile.

Name-only screen per user request. Reuse the exact live TitleRoot/TitleScene,
including original logo, characters, background, rendering and motion. Only the
menu overlay is replaced; no character customization or new artwork.
"""
from pathlib import Path
import sys, hashlib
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

(java/'CharacterName.java').write_text('''package com.gemblade.skies;

import java.text.Normalizer;

final class CharacterName {
    private CharacterName(){}
    static String normalized(String value){return Normalizer.normalize(value==null?"":value,Normalizer.Form.NFC);}
    static boolean valid(String input){
        String value=normalized(input);
        int count=value.codePointCount(0,value.length());
        if(count<2||count>12)return false;
        boolean thaiBase=false;
        for(int i=0;i<value.length();){
            int cp=value.codePointAt(i);i+=Character.charCount(cp);
            if(cp>='A'&&cp<='Z'||cp>='a'&&cp<='z'||cp>='0'&&cp<='9'){
                thaiBase=false;continue;
            }
            // Explicit Thai alphabet, vowels and digits. No punctuation,
            // whitespace, bidi controls, emoji or orphan combining marks.
            if(cp>=0x0e01&&cp<=0x0e2e||cp==0x0e30||cp==0x0e32||cp==0x0e33||cp>=0x0e40&&cp<=0x0e45){
                thaiBase=true;continue;
            }
            if(cp>=0x0e50&&cp<=0x0e59){thaiBase=false;continue;}
            if(cp==0x0e31||cp>=0x0e34&&cp<=0x0e3a||cp>=0x0e47&&cp<=0x0e4e){
                if(!thaiBase)return false;
                continue;
            }
            return false;
        }
        return true;
    }
    static String randomDifferent(String previous,java.util.Random random){
        String[] roots={"Aether","Skyward","Lumen","Arden","Nova","Gale","Azure","Rune"};
        String next;
        do{next=roots[random.nextInt(roots.length)]+(10+random.nextInt(90));}while(next.equals(previous));
        return next;
    }
    public static void main(String[] args){
        String[] valid={"Foam","SkyTest58","AB","ABCDEFGHIJKL","123","นักรบ","ฟ้า","อัศวิน","ไทย12","๑๒","Abฟ้า"};
        String[] invalid={"","A","ABCDEFGHIJKLM","A B"," Foam","Foam ","A_","A-","A!","A😀","A\\nB","A\\u200bB","\\u202eAB","\\u0e48ก","A\\u0e48","กๆ","กฯ","漢字"};
        for(String n:valid)if(!valid(n))throw new AssertionError("valid name rejected "+n);
        for(String n:invalid)if(valid(n))throw new AssertionError("invalid name accepted "+n);
        java.util.Random rng=new java.util.Random(58);String last="";
        for(int i=0;i<500;i++){
            String n=randomDifferent(last,rng);if(!valid(n)||n.equals(last))throw new AssertionError("random name");last=n;
        }
        System.out.println("CHARACTER_NAME PASS: "+(valid.length+invalid.length)+" validation cases and 500 random selections");
    }
}
''',encoding='utf-8')
(java/'CharacterCreation.java').write_text('''package com.gemblade.skies;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.text.*;
import android.view.*;
import android.view.inputmethod.InputMethodManager;
import android.widget.*;

final class CharacterCreation extends FrameLayout {
    interface Feedback {void play(String id,boolean primary);}
    private final SharedPreferences profile;
    private final EditText name;
    private final TextView status;
    private final java.util.Random random=new java.util.Random();
    private final ScrollView scroll;
    private final LinearLayout content;
    private int insetL,insetT,insetR,insetB;

    CharacterCreation(Context c,TitleResources resources,
                      InteractionFeedback interaction,Feedback feedback,Runnable back){
        super(c);
        profile=c.getSharedPreferences("character_profile",Context.MODE_PRIVATE);
        // This transparent overlay is installed over the existing TitleRoot.scene.
        // It does not draw any scene, logo, character, or full-screen dim layer.
        scroll=new ScrollView(c);scroll.setFillViewport(true);scroll.setClipToPadding(true);
        content=new LinearLayout(c);content.setOrientation(LinearLayout.VERTICAL);content.setGravity(Gravity.BOTTOM|Gravity.CENTER_HORIZONTAL);
        content.setFocusableInTouchMode(true);scroll.addView(content,new ScrollView.LayoutParams(-1,-2));addView(scroll,new LayoutParams(-1,-1));

        LinearLayout panel=new LinearLayout(c);panel.setOrientation(LinearLayout.VERTICAL);panel.setGravity(Gravity.CENTER_HORIZONTAL);
        panel.setPadding(dp(10),dp(5),dp(10),dp(5));
        panel.setBackground(frame(0xef0a2148,0xe80a376a,14));
        content.addView(panel,new LinearLayout.LayoutParams(-1,-2));
        TextView title=label("สร้างตัวละคร",23,true);panel.addView(title,new LinearLayout.LayoutParams(-1,dp(31)));
        TextView prompt=label("ตั้งชื่อตัวละครของคุณ",15,false);panel.addView(prompt,new LinearLayout.LayoutParams(-1,dp(24)));
        LinearLayout entry=new LinearLayout(c);entry.setGravity(Gravity.CENTER_VERTICAL);
        panel.addView(entry,new LinearLayout.LayoutParams(-1,dp(48)));
        name=new EditText(c);name.setSingleLine(true);name.setTextSize(17);name.setTextColor(0xfff2f7ff);
        name.setHintTextColor(0xffb7c9e3);name.setHint("กรอกชื่อตัวละคร");name.setContentDescription("กรอกชื่อตัวละคร");
        name.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        name.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_DONE);
        name.setPadding(dp(10),0,dp(10),0);name.setBackground(frame(0xff07142e,0xff12294d,8));
        name.setHapticFeedbackEnabled(false);name.setOnClickListener(v->feedback.play("character_name",false));
        entry.addView(name,new LinearLayout.LayoutParams(0,dp(48),1));
        Button randomButton=button("สุ่ม",false,resources,interaction);
        LinearLayout.LayoutParams rp=new LinearLayout.LayoutParams(dp(76),dp(48));rp.leftMargin=dp(5);
        entry.addView(randomButton,rp);
        TextView rules=label("2–12 ตัวอักษร (ไทย / อังกฤษ / ตัวเลข)\\nห้ามใช้ช่องว่างและสัญลักษณ์พิเศษ",13,false);
        rules.setGravity(Gravity.CENTER);rules.setPadding(0,dp(4),0,dp(3));panel.addView(rules,new LinearLayout.LayoutParams(-1,-2));
        status=label("",14,false);status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        panel.addView(status,new LinearLayout.LayoutParams(-1,-2));status.setMinHeight(dp(22));
        String saved=profile.getString("name","");
        if(CharacterName.valid(saved)){name.setText(saved);status.setText("บันทึกตัวละครแล้ว");status.setTextColor(0xff9ff4bb);}
        name.addTextChangedListener(new TextWatcher(){
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void onTextChanged(CharSequence s,int start,int before,int count){status.setText("");}
            public void afterTextChanged(Editable e){}
        });
        randomButton.setOnClickListener(v->{feedback.play("character_random",false);name.setText(CharacterName.randomDifferent(name.getText().toString(),random));name.setSelection(name.length());});
        Button confirm=button("ยืนยัน",true,resources,interaction);
        LinearLayout actions=new LinearLayout(c);actions.setGravity(Gravity.CENTER_VERTICAL);panel.addView(actions,new LinearLayout.LayoutParams(-1,dp(58)));
        confirm.setOnClickListener(v->{feedback.play("character_confirm",true);saveName();});
        name.setOnEditorActionListener((v,action,event)->{
            if(action==android.view.inputmethod.EditorInfo.IME_ACTION_DONE){feedback.play("character_confirm",true);saveName();return true;}
            return false;
        });
        Button backButton=button("กลับ",false,resources,interaction);
        actions.addView(backButton,new LinearLayout.LayoutParams(0,dp(48),1));
        LinearLayout.LayoutParams cp=new LinearLayout.LayoutParams(0,dp(58),2);cp.leftMargin=dp(4);actions.addView(confirm,cp);
        backButton.setOnClickListener(v->{feedback.play("character_back",false);hideKeyboard();back.run();});
        content.requestFocus();
        setOnApplyWindowInsetsListener((v,in)->{
            if(Build.VERSION.SDK_INT>=30){
                android.graphics.Insets a=in.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
                android.graphics.Insets ime=in.getInsets(WindowInsets.Type.ime());
                insetL=a.left;insetT=a.top;insetR=a.right;insetB=Math.max(a.bottom,ime.bottom);
            }else{
                insetL=in.getSystemWindowInsetLeft();insetT=in.getSystemWindowInsetTop();insetR=in.getSystemWindowInsetRight();insetB=in.getSystemWindowInsetBottom();
            }
            scroll.setPadding(insetL+dp(12),insetT+dp(6),insetR+dp(12),insetB+dp(6));return in;
        });
    }
    private void saveName(){
        String value=CharacterName.normalized(name.getText().toString());
        if(!CharacterName.valid(value)){status.setTextColor(0xffffb4a4);status.setText("ชื่อไม่ถูกต้อง");return;}
        if(!profile.edit().putString("name",value).commit()){status.setTextColor(0xffffb4a4);status.setText("บันทึกไม่สำเร็จ");return;}
        hideKeyboard();name.clearFocus();content.requestFocus();
        status.setTextColor(0xff9ff4bb);status.setText("บันทึกตัวละครแล้ว");
        android.util.Log.i("GembladeCharacter","name_saved; home_locked=true");
    }
    void hideKeyboard(){InputMethodManager imm=(InputMethodManager)getContext().getSystemService(Context.INPUT_METHOD_SERVICE);if(imm!=null)imm.hideSoftInputFromWindow(name.getWindowToken(),0);}
    private int dp(float v){return Math.round(v*getResources().getDisplayMetrics().density);}
    private TextView label(String value,int size,boolean bold){
        TextView t=new TextView(getContext());t.setText(value);t.setTextSize(size);t.setGravity(Gravity.CENTER);
        t.setTextColor(bold?0xffffdf87:0xffedf6ff);t.setTypeface(Typeface.DEFAULT,bold?Typeface.BOLD:Typeface.NORMAL);return t;
    }
    private GradientDrawable frame(int top,int bottom,int radius){
        GradientDrawable d=new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,new int[]{top,bottom});
        d.setCornerRadius(dp(radius));d.setStroke(dp(1.5f),0xffe7b85d);return d;
    }
    private Button button(String title,boolean primary,TitleResources resources,InteractionFeedback interaction){
        Button b=new Button(getContext());b.setAllCaps(false);b.setText(title);b.setGravity(Gravity.CENTER);
        b.setTextSize(primary?20:15);b.setTextColor(0xffffe4a0);b.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
        b.setBackgroundTintList(null);b.setBackground(new PremiumStartFrame(resources.image(primary?R.drawable.title_start_premium:R.drawable.title_secondary_premium)));
        b.setMinWidth(0);b.setMinHeight(0);b.setMinimumWidth(0);b.setMinimumHeight(0);b.setPadding(0,0,0,0);
        b.setSoundEffectsEnabled(false);interaction.bindButton(b);return b;
    }
}
''',encoding='utf-8')
edit(java/'MainActivity.java',[
('    private TitleLoading gameLoading;','    private TitleLoading gameLoading;\n    private CharacterCreation characterCreation;'),
('        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);','        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);\n        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);'),
('                    gameLoading.finishGameGate(this::returnFromGameLoading);','                    gameLoading.finishGameGate(this::openCharacterCreation);'),
('    @Override public void onBackPressed(){if(gameLoading!=null)returnFromGameLoading();else super.onBackPressed();}', '''    private void openCharacterCreation(){
        if(gameLoading==null||destroyed)return;
        try{
            CharacterCreation next=new CharacterCreation(this,titleAssets,interaction,this::feedback,this::returnFromCharacterCreation);
            gameGeneration++;if(gameWorker!=null)gameWorker.interrupt();gameWorker=null;
            gameLoading.setGameActive(false);gameLoading=null;characterCreation=next;
            root.showCharacterCreation(next);setContentView(root);root.requestApplyInsets();root.scene.setActive(foreground);
            android.util.Log.i("GembladeCharacter","opened shared_title_scene=true");
        }catch(RuntimeException|OutOfMemoryError e){
            android.util.Log.e("GembladeCharacter","open failed",e);
            if(gameLoading!=null)gameLoading.fail(this::beginGameLoading);
            else{root.clearCharacterCreation();characterCreation=null;setContentView(root);root.requestApplyInsets();root.scene.setActive(foreground);}
        }
    }
    private void returnFromCharacterCreation(){
        if(characterCreation==null)return;
        characterCreation.hideKeyboard();root.clearCharacterCreation();characterCreation=null;
        root.requestApplyInsets();root.scene.setActive(foreground);
        android.util.Log.i("GembladeGameLoad","returned_to_title");
    }
    @Override public void onBackPressed(){if(characterCreation!=null)returnFromCharacterCreation();else if(gameLoading!=null)returnFromGameLoading();else super.onBackPressed();}'''),
('รุ่นพัฒนาหน้าเริ่มเกม — ยังไม่เปิดระบบต่อสู้หรือหน้าถัดไป','รุ่นพัฒนาหน้าสร้างตัวละคร — ยังไม่เปิดหน้าหลักหรือระบบต่อสู้'),
('gameLoading=null;if(audio!=null){audio.release();audio=null;}root=null;','gameLoading=null;characterCreation=null;if(audio!=null){audio.release();audio=null;}root=null;')
])
edit(java/'TitleRoot.java',[
('    final TextView version;','    final TextView version;\n    private CharacterCreation characterCreation;'),
('    @Override protected void onMeasure(int ws,int hs)', '''    void showCharacterCreation(CharacterCreation view){
        if(characterCreation!=null)clearCharacterCreation();
        characterCreation=view;
        start.setVisibility(View.GONE);settings.setVisibility(View.GONE);info.setVisibility(View.GONE);
        addView(view);requestLayout();view.requestApplyInsets();
    }
    void clearCharacterCreation(){
        if(characterCreation!=null){removeView(characterCreation);characterCreation=null;}
        start.setVisibility(View.VISIBLE);settings.setVisibility(View.VISIBLE);info.setVisibility(View.VISIBLE);requestLayout();
    }
    @Override protected void onMeasure(int ws,int hs)'''),
('        settings.setSecondaryWidth(sharedWidth);info.setSecondaryWidth(sharedWidth);','        settings.setSecondaryWidth(sharedWidth);info.setSecondaryWidth(sharedWidth);\n        if(characterCreation!=null)characterCreation.measure(MeasureSpec.makeMeasureSpec(w,MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(h,MeasureSpec.EXACTLY));'),
('place(version,TitleLayout.VERSION);}','place(version,TitleLayout.VERSION);if(characterCreation!=null)characterCreation.layout(0,0,right-left,bottom-top);}')
])
edit(java/'TitleLoading.java',[('หน้าถัดไปยังไม่เปิดใช้งาน','พร้อมสร้างตัวละคร')])
with (root/'tools/check-layout.sh').open('a',encoding='utf-8') as f:
    f.write('\njavac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/CharacterName.java\njava -cp "$OUT" com.gemblade.skies.CharacterName\n')
# Preserve old raster, loading, Haptic and lifecycle assertions; update only
# the now-authorized destination and explicitly exercise the new screen.
edit(root/'tools/emulator_check.py',[
("n.get('text')=='หน้าถัดไปยังไม่เปิดใช้งาน'","n.get('text')=='พร้อมสร้างตัวละคร'"),
("    find_id('start_game');shot('05-title-return')",'''    find_text('สร้างตัวละคร','character-heading')
    shot('05-character-creation-empty')
    tree=ui('character-overlay')
    assert not any(n.get('resource-id') in (PKG+':id/start_game',PKG+':id/settings',PKG+':id/game_info') for n in tree.iter('node')),'Title menu still visible under name overlay'
    assert b'opened shared_title_scene=true' in adb('logcat','-d','-s','GembladeCharacter:I','*:S'),'Shared TitleScene not confirmed'
    tap(find_text('ยืนยัน','character-empty-confirm'))
    find_text('ชื่อไม่ถูกต้อง','character-invalid')
    tap(find_text('สุ่ม','character-random'))
    edit_node=wait_node('character-field',lambda n:n.get('class')=='android.widget.EditText' and n.get('content-desc')=='กรอกชื่อตัวละคร')
    saved_character_name=edit_node.get('text','')
    assert re.fullmatch(r'[A-Za-z0-9]{2,12}',saved_character_name),saved_character_name
    tap(find_text('ยืนยัน','character-confirm'))
    find_text('บันทึกตัวละครแล้ว','character-saved')
    data=adb('exec-out','run-as',PKG,'cat','shared_prefs/character_profile.xml')
    assert any(n.get('name')=='name' and n.text==saved_character_name for n in ET.fromstring(data)), 'Profile not persisted'
    (OUT/'character-profile.xml').write_bytes(data);shot('05-character-creation-saved')
    tap(find_text('กลับ','character-back'))
    find_id('start_game');shot('05-title-return')'''),
("prepared local scene gate, return to title. No character/game content claimed.","prepared local scene, entry into character name creation and return to title. Home remains locked."),
("Post-start game loading remains gated until real game content exists.","Post-start game loading leads to name creation; Home remains locked."),
("    tap(find_text('ตกลง','game-retry-confirm'))\n    find_id('start_game')",'''    tap(find_text('ตกลง','game-retry-confirm'))
    find_text('สร้างตัวละคร','character-after-relaunch')
    restored=wait_node('character-restored-name',lambda n:n.get('class')=='android.widget.EditText' and n.get('content-desc')=='กรอกชื่อตัวละคร')
    assert restored.get('text')==saved_character_name,('Saved profile not restored after process restart',saved_character_name,restored.get('text'))
    tap(find_text('กลับ','character-retry-back'));find_id('start_game')
    character_log=adb('logcat','-d','-s','GembladeHaptic:I','*:S')
    for control in (b'character_random',b'character_confirm',b'character_back'):
        assert b'control='+control+b' enabled=true' in character_log,control
    (OUT/'CHARACTER_CREATION_RESULT.txt').write_text('PASS: Game Loading enters actual native character name screen; empty name rejected; random valid name confirmed and persisted; restored after process restart; back and Haptic routing tested. Home remains locked. Same live TitleScene reused; name-only overlay.\\n',encoding='utf-8')''')
])
after={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in assets.rglob('*') if p.is_file()}
assert before==after,'Existing resource changed'
print('BUILD58_CHARACTER_PATCH PASS: prior resources unchanged; name-only overlay on the unchanged live title scene; Home pending')
