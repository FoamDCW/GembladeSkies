from pathlib import Path
import sys, hashlib
root=Path(sys.argv[1])
java=root/'app/src/main/java/com/gemblade/skies'
tools=root/'tools'
assets=root/'app/src/main/res'
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in assets.rglob('*') if p.is_file()}
def edit(p, pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1, (p,a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
(java/'FeedbackPolicy.java').write_text('''package com.gemblade.skies;
final class FeedbackPolicy {
    private long last=-1;
    private int bucket=-1;
    void reset(){last=-1;bucket=-1;}
    boolean slider(int value,long now){
        int next=Math.max(0,Math.min(100,value))/10;
        if(next==bucket)return false;
        if(last>=0&&now-last<100)return false;
        bucket=next;last=now;return true;
    }
    public static void main(String[] args){
        FeedbackPolicy p=new FeedbackPolicy();
        if(!p.slider(20,0)||p.slider(29,200)||p.slider(40,50)||!p.slider(40,100)||p.slider(50,199)||!p.slider(50,200))throw new AssertionError("slider throttle");
        p.reset();if(!p.slider(50,201))throw new AssertionError("new gesture");
        System.out.println("FEEDBACK_POLICY PASS: changed decile, >=100ms, reset");
    }
}
''',encoding='utf-8')
(java/'InteractionFeedback.java').write_text('''package com.gemblade.skies;
import android.app.Activity;
import android.os.SystemClock;
import android.view.*;
import android.widget.*;
import java.util.function.BooleanSupplier;

/** One haptic dispatch path; no forced system-setting override. */
final class InteractionFeedback {
    private final Activity host;
    private final BooleanSupplier haptic,motion;
    InteractionFeedback(Activity host,BooleanSupplier haptic,BooleanSupplier motion){this.host=host;this.haptic=haptic;this.motion=motion;}
    void pulse(String id,boolean enabled,int kind){
        boolean delivered=false;
        if(enabled)delivered=host.getWindow().getDecorView().performHapticFeedback(kind);
        if(BuildConfig.DEBUG)android.util.Log.i("GembladeHaptic","control="+id+" enabled="+enabled+" dispatched="+delivered);
    }
    void click(String id){pulse(id,haptic.getAsBoolean(),HapticFeedbackConstants.VIRTUAL_KEY);}
    void bindButton(View v){
        v.setHapticFeedbackEnabled(false);
        v.setStateListAnimator(null);
        v.setOnTouchListener((view,event)->{
            int a=event.getActionMasked();
            if(a==MotionEvent.ACTION_DOWN&&view.isEnabled()&&motion.getAsBoolean()){
                view.animate().cancel();view.animate().scaleX(.97f).scaleY(.97f).setDuration(70).start();
            }else if(a==MotionEvent.ACTION_UP||a==MotionEvent.ACTION_CANCEL||
                (a==MotionEvent.ACTION_MOVE&&(event.getX()<0||event.getY()<0||event.getX()>view.getWidth()||event.getY()>view.getHeight()))){
                view.animate().cancel();
                if(motion.getAsBoolean())view.animate().scaleX(1f).scaleY(1f).setDuration(90).start();
                else {view.setScaleX(1f);view.setScaleY(1f);}
            }
            return false;
        });
        v.addOnAttachStateChangeListener(new View.OnAttachStateChangeListener(){
            public void onViewAttachedToWindow(View view){}
            public void onViewDetachedFromWindow(View view){view.animate().cancel();view.setScaleX(1f);view.setScaleY(1f);}
        });
    }
    void checkbox(CheckBox v,String id,BooleanSupplier enabled){
        v.setHapticFeedbackEnabled(false);
        v.setOnClickListener(w->pulse(id,enabled.getAsBoolean(),HapticFeedbackConstants.VIRTUAL_KEY));
    }
    void slider(SeekBar v,TextView caption,String label,String id,BooleanSupplier enabled){
        v.setHapticFeedbackEnabled(false);
        FeedbackPolicy policy=new FeedbackPolicy();
        v.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            public void onProgressChanged(SeekBar bar,int progress,boolean user){
                caption.setText(label+" "+progress+"%");
                if(user&&policy.slider(progress,SystemClock.uptimeMillis()))pulse(id,enabled.getAsBoolean(),HapticFeedbackConstants.CLOCK_TICK);
            }
            public void onStartTrackingTouch(SeekBar bar){policy.reset();}
            public void onStopTrackingTouch(SeekBar bar){policy.reset();}
        });
    }
}
''',encoding='utf-8')
p=java/'MainActivity.java'
edit(p,[
('    private TitleAudio audio;', '    private TitleAudio audio;\n    private InteractionFeedback interaction;\n    private Boolean dialogHaptic;'),
('        beginLoading();\n    }','        interaction=new InteractionFeedback(this,()->prefs.getBoolean("haptic",true),()->prefs.getBoolean("motion",true));\n        beginLoading();\n    }'),
('loading=new TitleLoading(this);setContentView(loading);loading.requestApplyInsets();','loading=new TitleLoading(this);loading.bindFeedback(interaction,"resource");\n        loading.configureGameFx(null,prefs.getBoolean("motion",true),foreground);setContentView(loading);loading.requestApplyInsets();\n        if(BuildConfig.DEBUG&&getIntent().getBooleanExtra("test_initial_retry",false)){getIntent().removeExtra("test_initial_retry");loading.fail(this::beginLoading);return;}'),
('(scene,logo,frame)->loaderHandler.post(()->{if(current(token))loading.artwork(scene,logo,frame);})','(scene,logo,frame,cloud)->loaderHandler.post(()->{if(current(token)){loading.artwork(scene,logo,frame);if(cloud!=null)loading.configureGameFx(cloud,prefs.getBoolean("motion",true),foreground);}})'),
('        root.start.setOnClickListener(v->{feedback(v,true);requestStart();});\n        root.settings.setOnClickListener(v->{feedback(v,false);settings();});\n        root.info.setOnClickListener(v->{feedback(v,false);info();});','        for(View button:new View[]{root.start,root.settings,root.info})interaction.bindButton(button);\n        root.start.setOnClickListener(v->{feedback("start",true);requestStart();});\n        root.settings.setOnClickListener(v->{feedback("settings",false);settings();});\n        root.info.setOnClickListener(v->{feedback("info",false);info();});'),
('    private void feedback(View v,boolean special){\n        if(prefs.getBoolean("haptic",true))v.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);\n        audio.play(special);\n    }','    private void feedback(String id,boolean special){interaction.click(id);if(audio!=null)audio.play(special);}\n    private boolean dialogHapticEnabled(){return dialogHaptic!=null?dialogHaptic:prefs.getBoolean("haptic",true);}'),
('b.setHapticFeedbackEnabled(true);return b;','interaction.bindButton(b);return b;'),
('s.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onProgressChanged(SeekBar bar,int progress,boolean user){caption.setText(label+" "+progress+"%");}public void onStartTrackingTouch(SeekBar bar){}public void onStopTrackingTouch(SeekBar bar){}});','interaction.slider(s,caption,label,label.equals("ระดับเสียงเพลง")?"music_slider":"sound_slider",this::dialogHapticEnabled);'),
('        Dialog d=modal(box);\n        cancel.setOnClickListener(v->{feedback(v,false);d.dismiss();});','        dialogHaptic=haptic.isChecked();\n        interaction.checkbox(music,"music_check",this::dialogHapticEnabled);\n        interaction.checkbox(sound,"sound_check",this::dialogHapticEnabled);\n        interaction.checkbox(motion,"motion_check",this::dialogHapticEnabled);\n        haptic.setHapticFeedbackEnabled(false);\n        haptic.setOnClickListener(v->{dialogHaptic=haptic.isChecked();interaction.pulse("haptic_check",dialogHapticEnabled(),HapticFeedbackConstants.VIRTUAL_KEY);});\n        Dialog d=modal(box);d.setOnDismissListener(x->dialogHaptic=null);\n        cancel.setOnClickListener(v->{interaction.pulse("cancel",dialogHapticEnabled(),HapticFeedbackConstants.VIRTUAL_KEY);if(audio!=null)audio.play(false);d.dismiss();});'),
('apply();v.setHapticFeedbackEnabled(true);feedback(v,true);d.dismiss();','apply();feedback("save",true);d.dismiss();'),
('v.setHapticFeedbackEnabled(true);feedback(v,false);d.dismiss();','feedback("info_close",false);d.dismiss();'),
('gameLoading=new TitleLoading(this,true);','gameLoading=new TitleLoading(this,true);gameLoading.bindFeedback(interaction,"game");'),
('        gameLoading.update(0,"กำลังเตรียมฉากเข้าสู่เกม");','        gameLoading.update(0,"กำลังเตรียมฉากเข้าสู่เกม");\n        if(BuildConfig.DEBUG&&getIntent().getBooleanExtra("test_game_retry",false)){getIntent().removeExtra("test_game_retry");gameLoading.fail(this::beginGameLoading);return;}'),
('foreground=true;if(gameLoading!=null)','foreground=true;if(loading!=null)loading.setGameActive(true);if(gameLoading!=null)'),
('foreground=false;if(gameLoading!=null)','foreground=false;if(loading!=null)loading.setGameActive(false);if(gameLoading!=null)'),
('prepared=null;titleAssets=null;loading=null;','prepared=null;titleAssets=null;if(loading!=null)loading.setGameActive(false);loading=null;')
])
edit(java/'TitleResources.java',[
('interface Preview {void ready(Bitmap scene,Bitmap logo,Bitmap frame);}','interface Preview {void ready(Bitmap scene,Bitmap logo,Bitmap frame,Bitmap cloud);}'),
('if(done==3)preview.ready(out.image(R.drawable.title_cast_scene),out.image(R.drawable.title_logo),out.image(R.drawable.title_start_premium));','if(done==3||done==5)preview.ready(out.image(R.drawable.title_cast_scene),out.image(R.drawable.title_logo),out.image(R.drawable.title_start_premium),done==5?out.image(R.drawable.cloud_fx):null);')
])
edit(java/'GameLoadingAtmosphere.java',[
('        c.save();c.clipRect(l,top,r,bottom);\n        p.setColor(Color.WHITE);p.setShader(null);','        if(cloud==null)return;\n        c.save();c.clipRect(l,top,r,bottom);\n        p.setColor(Color.WHITE);p.setShader(null);')
])
edit(java/'TitleLoading.java',[
('    private GameLoadingAtmosphere gameFx;','    private GameLoadingAtmosphere gameFx;\n    private InteractionFeedback interaction;\n    private String feedbackPrefix;\n    private final RenderCadence fxCadence=new RenderCadence();\n    private long lastPowerCheck,fxDrawNs;\n    private String fxTag(){return gameMode?"GembladeGameFx":"GembladeResourceFx";}\n    void bindFeedback(InteractionFeedback f,String prefix){interaction=f;feedbackPrefix=prefix;f.bindButton(retry);}'),
('        if(!gameMode)return;\n        gameFx=new GameLoadingAtmosphere(cloud);','        gameFx=new GameLoadingAtmosphere(cloud);'),
('void setGameActive(boolean active){if(!gameMode)return;gameActive=active;refreshGameFx();}','void setGameActive(boolean active){gameActive=active;refreshGameFx();}'),
('return gameMode&&gameMotion&&gameActive&&gameFx!=null&&scene!=null&&\n            isAttachedToWindow()&&getWindowVisibility()==VISIBLE;','return gameMotion&&gameActive&&gameFx!=null&&scene!=null&&\n            isAttachedToWindow()&&isShown()&&hasWindowFocus()&&getWindowVisibility()==VISIBLE;'),
('fxScheduled=true;postDelayed(fxTick,33L);','fxScheduled=true;postDelayed(fxTick,fxCadence.delayMillis());'),
('        if(!gameMode)return;\n        if(canAnimateGame()){','        if(canAnimateGame()){'),
('if(!fxScheduled){fxLastTick=android.os.SystemClock.uptimeMillis();scheduleGameFx();}','if(!fxScheduled){fxLastTick=android.os.SystemClock.uptimeMillis();fxDrawNs=0;fxCadence.resetSamples();android.util.Log.i(fxTag(),"resumed phase_ms="+fxPhaseMs);scheduleGameFx();}'),
('android.util.Log.i("GembladeGameFx","stopped frames="+fxFrames+" phase_ms="+fxPhaseMs);','android.util.Log.i(fxTag(),"stopped frames="+fxFrames+" phase_ms="+fxPhaseMs);'),
('fxLastTick=0;\n    }','fxLastTick=0;fxDrawNs=0;fxCadence.resetSamples();\n    }'),
('if(gameMode)stopGameFx();super.onDetachedFromWindow();','stopGameFx();super.onDetachedFromWindow();'),
('    private void drawGameScene(Canvas c){','    @Override public void onWindowFocusChanged(boolean focused){super.onWindowFocusChanged(focused);refreshGameFx();}\n    private void drawGameScene(Canvas c){\n        long begin=android.os.SystemClock.elapsedRealtimeNanos();'),
('                if(fxFrames<=2)android.util.Log.i("GembladeGameFx","frame="+fxFrames+" phase_ms="+fxPhaseMs);','                if(fxFrames<=2)android.util.Log.i(fxTag(),"frame="+fxFrames+" phase_ms="+fxPhaseMs);\n                if(lastPowerCheck==0||begin-lastPowerCheck>=5000000000L){\n                    android.os.PowerManager power=(android.os.PowerManager)getContext().getSystemService(Context.POWER_SERVICE);\n                    fxCadence.setPowerLimit(power!=null&&(power.isPowerSaveMode()||(Build.VERSION.SDK_INT>=29&&power.getCurrentThermalStatus()>=android.os.PowerManager.THERMAL_STATUS_MODERATE)));lastPowerCheck=begin;\n                }\n                fxCadence.observe((android.os.SystemClock.elapsedRealtimeNanos()-begin)/1e6,fxDrawNs==0?0:(begin-fxDrawNs)/1e6);fxDrawNs=begin;\n                if(fxFrames%30==0)android.util.Log.i(fxTag(),"cadence_ms="+fxCadence.delayMillis()+" frames="+fxFrames);'),
('if(scene!=null&&fit.scale()>0&&gameMode){drawGameScene(c);}\n        else if(scene!=null&&fit.scale()>0){\n            bands.draw(c,scene,null,fit,getWidth(),getHeight(),p);\n        }','if(scene!=null&&fit.scale()>0){drawGameScene(c);}'),
('retry.setOnClickListener(v->again.run());','retry.setOnClickListener(v->{if(interaction!=null)interaction.click(feedbackPrefix+"_retry");again.run();});'),
('retry.setOnClickListener(v->close.run());','retry.setOnClickListener(v->{if(interaction!=null)interaction.click("game_confirm");close.run();});')
])
edit(tools/'check-layout.sh',[
('java -cp "$OUT" com.gemblade.skies.MeshBudget','java -cp "$OUT" com.gemblade.skies.MeshBudget\njavac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/FeedbackPolicy.java\njava -cp "$OUT" com.gemblade.skies.FeedbackPolicy')
])
# Existing real runtime checks remain. Add a separate last-stage smoke test without
# contaminating the existing ordered loader and screenshot-handshake assertions.
edit(tools/'emulator_check.py',[
("    (OUT/'RESULT.txt').write_text('PASS: install, launch, UI controls, saved motion setting, information dialog, approval gate and 3 viewport captures. Visual acceptance still requires human review.\\n',encoding='utf8')",'''    haptic_log=adb('logcat','-d','-s','GembladeHaptic:I','*:S')
    for key in (b'start',b'settings',b'info',b'info_close',b'cancel',b'save',b'game_confirm',b'music_check',b'sound_check',b'motion_check',b'haptic_check',b'music_slider',b'sound_slider'):
        assert b'control='+key+b' enabled=' in haptic_log, 'Haptic control missing '+str(key)
    assert b'control=haptic_check enabled=false dispatched=false' in haptic_log
    assert b'control=haptic_check enabled=true' in haptic_log
    assert b'control=music_slider enabled=false dispatched=false' in haptic_log
    assert b'control=sound_slider enabled=false dispatched=false' in haptic_log
    assert not re.search(rb'enabled=false dispatched=true',haptic_log)
    initial_fx=adb('logcat','-d','-s','GembladeResourceFx:I','*:S')
    (OUT/'resource-fx-log.txt').write_bytes(initial_fx)
    assert b'frame=1 phase_ms=' in initial_fx and b'stopped frames=' in initial_fx, 'Initial atmosphere missing or not stopped'
    assert re.search(rb'cadence_ms=(16|33|50|67) frames=',fx), 'Game cadence samples missing'
    # Force only the debug retry UI, then take the genuine load path.
    shell('am','force-stop',PKG)
    shell('am','start','-W','-n',PKG+'/.MainActivity','--ez','test_initial_retry','true','--ez','test_game_retry','true')
    tap(find_text('ลองใหม่','resource-retry'))
    find_id('start_game')
    tap(find_id('start_game'))
    tap(find_text('ลองใหม่','game-retry'))
    tap(find_text('ตกลง','game-retry-confirm'))
    find_id('start_game')
    haptic_log=adb('logcat','-d','-s','GembladeHaptic:I','*:S')
    (OUT/'haptic-log.txt').write_bytes(haptic_log)
    assert b'control=resource_retry enabled=true' in haptic_log
    assert b'control=game_retry enabled=true' in haptic_log
    assert not re.search(rb'enabled=false dispatched=true',haptic_log)
    (OUT/'HAPTIC_RESULT.txt').write_text('PASS: all 15 control IDs dispatched through central policy; disabled controls do not dispatch; debug retry UI and real reload tested. Motor vibration not certified.\\n',encoding='utf-8')
    (OUT/'LOADING_CADENCE_RESULT.txt').write_text('PASS: resource motion draws and stops; game motion reports adaptive cadence and stops on return. Background/resume and physical display FPS require separate verification.\\n',encoding='utf-8')
    (OUT/'RESULT.txt').write_text('PASS: install, launch, UI controls, saved motion setting, information dialog, approval gate and 3 viewport captures. Visual acceptance still requires human review.\\n',encoding='utf8')''')
])
after={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in assets.rglob('*') if p.is_file()}
assert before==after, 'Approved artwork/resources changed'
print('BUILD56_PATCH PASS: resource bytes unchanged; interaction and loading code patched')
