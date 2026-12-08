"""Build 57: haptic compatibility only. Run after Build 56 patch."""
from pathlib import Path
import hashlib, sys, xml.etree.ElementTree as ET

root=Path(sys.argv[1])
java=root/'app/src/main/java/com/gemblade/skies'
assets=root/'app/src/main/res'
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in assets.rglob('*') if p.is_file()}
def replace(path,a,b):
    s=path.read_text(encoding='utf-8')
    assert s.count(a)==1,(str(path),a,s.count(a))
    path.write_text(s.replace(a,b),encoding='utf-8')

# Keep the decision logic pure Java and exercise the actual route selection.
(java/'HapticRouting.java').write_text('''package com.gemblade.skies;
import java.util.function.BooleanSupplier;

final class HapticRouting {
    enum Route {
        APP_OFF, NOT_FOREGROUND, SYSTEM_OFF, NATIVE, SYSTEM_UNKNOWN, FALLBACK, FALLBACK_UNAVAILABLE;
        boolean dispatched(){return this==NATIVE||this==FALLBACK;}
    }
    static Route dispatch(boolean enabled,boolean foreground,int system,BooleanSupplier nativeRequest,BooleanSupplier fallbackRequest){
        if(!enabled)return Route.APP_OFF;
        if(!foreground)return Route.NOT_FOREGROUND;
        if(system==0)return Route.SYSTEM_OFF;
        if(nativeRequest.getAsBoolean())return Route.NATIVE;
        // Unknown Android setting: native API may respect the system policy;
        // direct vibration must not guess that the user has enabled touch.
        if(system!=1)return Route.SYSTEM_UNKNOWN;
        return fallbackRequest.getAsBoolean()?Route.FALLBACK:Route.FALLBACK_UNAVAILABLE;
    }
    private static void check(boolean app,boolean foreground,int system,boolean nativeOk,boolean fallbackOk,Route expected,int nativeCalls,int fallbackCalls){
        int[] calls={0,0};
        Route actual=dispatch(app,foreground,system,()->{calls[0]++;return nativeOk;},()->{calls[1]++;return fallbackOk;});
        if(actual!=expected||calls[0]!=nativeCalls||calls[1]!=fallbackCalls)
            throw new AssertionError("Haptic route="+actual+" expected="+expected+" calls="+calls[0]+"/"+calls[1]);
        if(actual.dispatched()!=(expected==Route.NATIVE||expected==Route.FALLBACK))throw new AssertionError("dispatch flag");
    }
    public static void main(String[] args){
        int n=0;
        for(boolean app:new boolean[]{false,true})for(boolean foreground:new boolean[]{false,true})
        for(int system:new int[]{-1,0,1})for(boolean nativeOk:new boolean[]{false,true})for(boolean fallbackOk:new boolean[]{false,true}){
            Route expected;int nc=0,fc=0;
            if(!app)expected=Route.APP_OFF;
            else if(!foreground)expected=Route.NOT_FOREGROUND;
            else if(system==0)expected=Route.SYSTEM_OFF;
            else {nc=1;if(nativeOk)expected=Route.NATIVE;
                else if(system!=1)expected=Route.SYSTEM_UNKNOWN;
                else {fc=1;expected=fallbackOk?Route.FALLBACK:Route.FALLBACK_UNAVAILABLE;}}
            check(app,foreground,system,nativeOk,fallbackOk,expected,nc,fc);n++;
        }
        System.out.println("HAPTIC_ROUTING PASS: "+n+" route combinations; no duplicate native/fallback, app/system/lifecycle gates");
    }
}
''',encoding='utf-8')
(java/'HapticHardware.java').write_text('''package com.gemblade.skies;
import android.content.Context;
import android.content.pm.PackageManager;
import android.media.AudioAttributes;
import android.os.Build;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.os.VibratorManager;
import android.os.VibrationAttributes;
import android.provider.Settings;
import android.util.Log;
import android.view.HapticFeedbackConstants;

final class HapticHardware {
    private final Context context;
    private String reason="not_attempted";
    HapticHardware(Context context){this.context=context.getApplicationContext();}
    @SuppressWarnings("deprecation")
    int systemSetting(){
        try{
            int value=Settings.System.getInt(context.getContentResolver(),Settings.System.HAPTIC_FEEDBACK_ENABLED,-1);
            return value==0?0:value==1?1:-1;
        }catch(RuntimeException e){return -1;}
    }
    @SuppressWarnings("deprecation")
    private Vibrator vibrator(){
        if(Build.VERSION.SDK_INT>=31){
            VibratorManager manager=context.getSystemService(VibratorManager.class);
            if(manager!=null)return manager.getDefaultVibrator();
        }
        return context.getSystemService(Vibrator.class);
    }
    String reason(){return reason;}
    void reset(){reason="not_attempted";}
    @SuppressWarnings("deprecation")
    boolean fallback(int kind){
        // Recheck the actual OS preference immediately before direct vibration.
        if(systemSetting()!=1){reason="system_not_enabled";return false;}
        if(context.checkSelfPermission(android.Manifest.permission.VIBRATE)!=PackageManager.PERMISSION_GRANTED){
            reason="permission_denied";return false;
        }
        try{
            Vibrator motor=vibrator();
            if(motor==null||!motor.hasVibrator()){reason="no_vibrator";return false;}
            boolean tick=kind==HapticFeedbackConstants.CLOCK_TICK;
            // Prefer OEM-tuned click/tick effects. Android provides a default
            // implementation if predefined effects are not optimized.
            VibrationEffect effect;
            if(Build.VERSION.SDK_INT>=29)
                effect=VibrationEffect.createPredefined(tick?VibrationEffect.EFFECT_TICK:VibrationEffect.EFFECT_CLICK);
            else
                effect=VibrationEffect.createOneShot(tick?20L:32L,VibrationEffect.DEFAULT_AMPLITUDE);
            if(Build.VERSION.SDK_INT>=33)
                motor.vibrate(effect,new VibrationAttributes.Builder().setUsage(VibrationAttributes.USAGE_TOUCH).build());
            else
                motor.vibrate(effect,new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANCE_SONIFICATION).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build());
            reason="requested";return true;
        }catch(RuntimeException e){
            reason=e.getClass().getSimpleName();
            if(BuildConfig.DEBUG)Log.w("GembladeHaptic","Vibrator fallback unavailable: "+reason);
            return false;
        }
    }
}
''',encoding='utf-8')
p=java/'InteractionFeedback.java'
replace(p,'''    private final BooleanSupplier haptic,motion;
    InteractionFeedback(Activity host,BooleanSupplier haptic,BooleanSupplier motion){this.host=host;this.haptic=haptic;this.motion=motion;}
    void pulse(String id,boolean enabled,int kind){
        boolean delivered=false;
        if(enabled)delivered=host.getWindow().getDecorView().performHapticFeedback(kind);
        if(BuildConfig.DEBUG)android.util.Log.i("GembladeHaptic","control="+id+" enabled="+enabled+" dispatched="+delivered);
    }''','''    private final BooleanSupplier haptic,motion,foreground;
    private final HapticHardware hardware;
    InteractionFeedback(Activity host,BooleanSupplier haptic,BooleanSupplier motion,BooleanSupplier foreground){
        this.host=host;this.haptic=haptic;this.motion=motion;this.foreground=foreground;this.hardware=new HapticHardware(host);
    }
    void pulse(String id,boolean enabled,int kind){
        int system=hardware.systemSetting();
        boolean active=foreground.getAsBoolean()&&!host.isFinishing()&&!host.isDestroyed();
        boolean forceFallback=BuildConfig.DEBUG&&host.getIntent().getBooleanExtra("test_haptic_native_unavailable",false);
        hardware.reset();
        HapticRouting.Route route=HapticRouting.dispatch(enabled,active,system,()->{
            if(forceFallback)return false;
            try{return host.getWindow().getDecorView().performHapticFeedback(kind);}
            catch(RuntimeException e){if(BuildConfig.DEBUG)android.util.Log.w("GembladeHaptic","Native request unavailable",e);return false;}
        },()->hardware.fallback(kind));
        if(BuildConfig.DEBUG)android.util.Log.i("GembladeHaptic","control="+id+" enabled="+enabled+" dispatched="+route.dispatched()+" route="+route+" system="+system+" sdk="+android.os.Build.VERSION.SDK_INT+" forced="+forceFallback+" fallback_reason="+hardware.reason());
    }''')
replace(java/'MainActivity.java','new InteractionFeedback(this,()->prefs.getBoolean("haptic",true),()->prefs.getBoolean("motion",true))','new InteractionFeedback(this,()->prefs.getBoolean("haptic",true),()->prefs.getBoolean("motion",true),()->foreground)')
manifest=root/'app/src/main/AndroidManifest.xml'
assert not any(n.attrib.get('{http://schemas.android.com/apk/res/android}name')=='android.permission.VIBRATE' for n in ET.parse(manifest).getroot().findall('uses-permission'))
replace(manifest,'    <application ','    <uses-permission android:name="android.permission.VIBRATE"/>\n    <application ')
check=root/'tools/check-layout.sh'
with check.open('a',encoding='utf-8') as f:
    f.write('\njavac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/HapticRouting.java\njava -cp "$OUT" com.gemblade.skies.HapticRouting\n')

# Add actual Android compatibility exercise after all Build 56 regression checks.
# Debug extra simulates rejection of the native request only, not the vibrator.
p=root/'tools/emulator_check.py'
anchor="    (OUT/'HAPTIC_RESULT.txt').write_text("
s=p.read_text(encoding='utf-8')
assert s.count(anchor)==1
# Explicitly enable touch feedback in this disposable CI emulator before regression.
startup="    adb('install','-r',sys.argv[1]);shell('pm','clear',PKG);launch(capture=True)"
assert s.count(startup)==1
s=s.replace(startup,"    adb('install','-r',sys.argv[1]);shell('pm','clear',PKG);shell('settings','put','system','haptic_feedback_enabled','1');launch(capture=True)")
s=s.replace(anchor,'''    # Test actual fallback path with Android touch feedback explicitly enabled.
    # Do not simulate the hardware result, and retain logs if emulator lacks a motor.
    previous_system=shell('settings','get','system','haptic_feedback_enabled').decode().strip()
    try:
        shell('settings','put','system','haptic_feedback_enabled','1')
        shell('am','force-stop',PKG)
        shell('am','start','-W','-n',PKG+'/.MainActivity','--ez','test_haptic_native_unavailable','true')
        find_id('start_game')
        tap(find_id('settings'))
        forced=adb('logcat','-d','-s','GembladeHaptic:I','*:S')
        assert re.search(rb'control=settings enabled=true dispatched=(?:true route=FALLBACK|false route=FALLBACK_UNAVAILABLE) system=1 sdk=\\d+ forced=true fallback_reason=(?:requested|no_vibrator)',forced), 'Fallback route did not request vibration or identify absent hardware'
        # App OFF must suppress fallback, even though native is forced unavailable.
        tap(find_text('การสั่นตอบสนอง','compat-app-off'))
        tap(find_text('เพลงพื้นหลัง','compat-disabled-music'))
        forced=adb('logcat','-d','-s','GembladeHaptic:I','*:S')
        assert re.search(rb'control=music_check enabled=false dispatched=false route=APP_OFF system=1 .*forced=true fallback_reason=not_attempted',forced),'App disabled fallback not blocked'
        tap(find_text('การสั่นตอบสนอง','compat-app-on'))
        tap(find_text('ยกเลิก','compat-cancel'))
        # Android OFF must suppress both native and fallback.
        shell('settings','put','system','haptic_feedback_enabled','0')
        tap(find_id('game_info'))
        forced=adb('logcat','-d','-s','GembladeHaptic:I','*:S')
        assert re.search(rb'control=info enabled=true dispatched=false route=SYSTEM_OFF system=0 .*forced=true fallback_reason=not_attempted',forced),'Android disabled fallback not blocked'
        tap(find_text('ปิด','compat-info-close'))
        (OUT/'haptic-compat-log.txt').write_bytes(adb('logcat','-d','-s','GembladeHaptic:I','*:S'))
        (OUT/'HAPTIC_COMPAT_RESULT.txt').write_text('PASS: forced native rejection tested against actual Vibrator service (request sent or no vibrator reported); app OFF and system OFF suppress fallback; physical vibration not certified.\\n',encoding='utf-8')
    finally:
        if previous_system=='null':shell('settings','delete','system','haptic_feedback_enabled')
        else:shell('settings','put','system','haptic_feedback_enabled',previous_system)
    (OUT/'HAPTIC_RESULT.txt').write_text(''')
p.write_text(s,encoding='utf-8')
after={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in assets.rglob('*') if p.is_file()}
assert before==after,'Approved artwork/resources changed'
print('BUILD57_HAPTIC_PATCH PASS: resources unchanged; vibration permission, guarded hardware fallback and tests integrated')
