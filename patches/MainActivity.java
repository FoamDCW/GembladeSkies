package com.gemblade.skies;
import android.app.*;
import android.content.*;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.*;
import android.widget.*;

public final class MainActivity extends Activity {
    private TitleRoot root;
    private SharedPreferences prefs;
    private TitleAudio audio;
    @Override public void onCreate(Bundle state){super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if(android.os.Build.VERSION.SDK_INT>=30)getWindow().setDecorFitsSystemWindows(false);
        else getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        prefs=getSharedPreferences("title_preferences",MODE_PRIVATE);
        root=new TitleRoot(this);setContentView(root);root.requestApplyInsets();
        audio=new TitleAudio(this);apply();
        root.start.setOnClickListener(v->{feedback(v,true);requestStart();});
        root.settings.setOnClickListener(v->{feedback(v,false);settings();});
        root.info.setOnClickListener(v->{feedback(v,false);info();});
    }
    private void apply(){root.scene.setMotion(prefs.getBoolean("motion",true));audio.apply(prefs.getBoolean("music",true),prefs.getBoolean("sound",true),prefs.getInt("music_volume",55),prefs.getInt("sound_volume",65));}
    private void feedback(View v,boolean special){
        if(prefs.getBoolean("haptic",true))v.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
        audio.play(special);
    }
    private int dp(float v){return Math.round(v*getResources().getDisplayMetrics().density);}
    private GradientDrawable panel(){GradientDrawable d=new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,new int[]{0xff194b91,0xff081d4c,0xff12396f});d.setCornerRadius(dp(17));d.setStroke(dp(2),0xffe7b64f);return d;}
    private LinearLayout content(String title){
        LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(dp(18),dp(16),dp(18),dp(14));box.setBackground(panel());
        TextView heading=text(title,22,true);heading.setGravity(Gravity.CENTER);box.addView(heading,new LinearLayout.LayoutParams(-1,-2));
        View rule=new View(this);rule.setBackgroundColor(0xffbb8c37);LinearLayout.LayoutParams line=new LinearLayout.LayoutParams(-1,dp(1));line.setMargins(0,dp(10),0,dp(12));box.addView(rule,line);return box;
    }
    private TextView text(String value,int sp,boolean bold){TextView v=new TextView(this);v.setText(value);v.setTextSize(sp);v.setTextColor(bold?0xffffdc85:0xffe8f3ff);v.setTypeface(Typeface.DEFAULT,bold?Typeface.BOLD:Typeface.NORMAL);return v;}
    private Dialog modal(LinearLayout box){
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(false);scroll.addView(box);
        Dialog d=new Dialog(this);d.requestWindowFeature(Window.FEATURE_NO_TITLE);d.setContentView(scroll);
        Window w=d.getWindow();if(w!=null){w.setBackgroundDrawableResource(android.R.color.transparent);w.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND);w.setDimAmount(.62f);}
        d.show();if(w!=null){int width=Math.min(dp(440),Math.round(getResources().getDisplayMetrics().widthPixels*.92f));w.setLayout(width,-2);}
        return d;
    }
    private Button action(String label){Button b=new Button(this);b.setText(label);b.setTextColor(0xffffe6a0);b.setTypeface(Typeface.DEFAULT,Typeface.BOLD);b.setAllCaps(false);b.setMinHeight(dp(48));b.setBackgroundTintList(null);b.setBackground(new CrystalFrame(false,true));b.setSoundEffectsEnabled(false);b.setHapticFeedbackEnabled(false);return b;}
    private CheckBox check(LinearLayout box,String label,boolean value){CheckBox c=new CheckBox(this);c.setText(label);c.setTextSize(16);c.setTextColor(0xfff3f7ff);c.setButtonTintList(ColorStateList.valueOf(0xffffcb64));c.setChecked(value);c.setMinHeight(dp(44));c.setSoundEffectsEnabled(false);box.addView(c,new LinearLayout.LayoutParams(-1,-2));return c;}
    private SeekBar slider(LinearLayout box,String label,int value){
        TextView caption=text(label+" "+value+"%",14,false);box.addView(caption);
        SeekBar s=new SeekBar(this);s.setMax(100);s.setProgress(value);s.setContentDescription(label);s.setProgressTintList(ColorStateList.valueOf(0xffffc862));s.setThumbTintList(ColorStateList.valueOf(0xffffdc85));
        box.addView(s,new LinearLayout.LayoutParams(-1,dp(42)));
        s.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onProgressChanged(SeekBar bar,int progress,boolean user){caption.setText(label+" "+progress+"%");}public void onStartTrackingTouch(SeekBar bar){}public void onStopTrackingTouch(SeekBar bar){}});
        return s;
    }
    private LinearLayout row(LinearLayout box){LinearLayout r=new LinearLayout(this);r.setOrientation(LinearLayout.HORIZONTAL);box.addView(r,new LinearLayout.LayoutParams(-1,-2));return r;}
    private void settings(){
        LinearLayout box=content("ตั้งค่า");
        CheckBox music=check(box,"เพลงพื้นหลัง",prefs.getBoolean("music",true));
        SeekBar bgm=slider(box,"ระดับเสียงเพลง",prefs.getInt("music_volume",55));
        CheckBox sound=check(box,"เสียงปุ่ม",prefs.getBoolean("sound",true));
        SeekBar sfx=slider(box,"ระดับเสียงเอฟเฟกต์",prefs.getInt("sound_volume",65));
        CheckBox motion=check(box,"เอฟเฟกต์เคลื่อนไหว",prefs.getBoolean("motion",true));
        CheckBox haptic=check(box,"การสั่นตอบสนอง",prefs.getBoolean("haptic",true));
        LinearLayout r=row(box);Button cancel=action("ยกเลิก"),save=action("บันทึก");r.addView(cancel,new LinearLayout.LayoutParams(0,dp(54),1));r.addView(save,new LinearLayout.LayoutParams(0,dp(54),1));
        Dialog d=modal(box);
        cancel.setOnClickListener(v->{feedback(v,false);d.dismiss();});
        save.setOnClickListener(v->{if(prefs.edit().putBoolean("music",music.isChecked()).putBoolean("sound",sound.isChecked()).putBoolean("motion",motion.isChecked()).putBoolean("haptic",haptic.isChecked()).putInt("music_volume",bgm.getProgress()).putInt("sound_volume",sfx.getProgress()).commit()){apply();v.setHapticFeedbackEnabled(true);feedback(v,true);d.dismiss();}else Toast.makeText(this,"บันทึกการตั้งค่าไม่สำเร็จ",Toast.LENGTH_LONG).show();});
    }
    private void message(String title,String body,String close){LinearLayout box=content(title);TextView t=text(body,16,false);t.setPadding(0,dp(4),0,dp(14));box.addView(t,new LinearLayout.LayoutParams(-1,-2));Button button=action(close);box.addView(button,new LinearLayout.LayoutParams(-1,dp(54)));Dialog d=modal(box);button.setOnClickListener(v->{v.setHapticFeedbackEnabled(true);feedback(v,false);d.dismiss();});}
    private void requestStart(){message("เริ่มเกม","รุ่นตรวจรับหน้าเริ่มเกม: ยังไม่เปิดหน้าสร้างตัวละคร จนกว่าจะผ่านการตรวจรับครบ","ตกลง");}
    private void info(){message("ข้อมูลเกม","Gemblade Skies\nเวอร์ชัน "+BuildConfig.VERSION_NAME+"\n2.5D Portrait Fantasy RPG\nรุ่นพัฒนาหน้าเริ่มเกม — ยังไม่เปิดระบบต่อสู้หรือหน้าถัดไป","ปิด");}
    @Override protected void onResume(){super.onResume();if(root!=null)root.scene.setActive(true);if(audio!=null)audio.resume();}
    @Override protected void onPause(){if(root!=null)root.scene.setActive(false);if(audio!=null)audio.pause();super.onPause();}
    @Override protected void onDestroy(){if(audio!=null){audio.release();audio=null;}super.onDestroy();}
}
