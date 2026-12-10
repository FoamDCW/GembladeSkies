"""Build 138: immersive edge-to-edge Character Creation matching the supplied full-bleed reference."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
main=root/'app/src/main/java/com/gemblade/skies/MainActivity.java'
s=main.read_text(encoding='utf-8')
anchor='    private void openCharacterCreation(){\n'
method='''    /** The supplied Character Creation reference is a full-bleed portrait scene. */
    private void setCharacterImmersive(boolean immersive){
        if(android.os.Build.VERSION.SDK_INT>=30){
            final int bars=android.view.WindowInsets.Type.statusBars()|android.view.WindowInsets.Type.navigationBars();
            android.view.WindowInsetsController controller=getWindow().getInsetsController();
            if(controller!=null){
                controller.setSystemBarsBehavior(android.view.WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                if(immersive)controller.hide(bars);else controller.show(bars);
            }
        }else{
            int base=View.SYSTEM_UI_FLAG_LAYOUT_STABLE|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION;
            int flags=immersive?base|View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY:base;
            getWindow().getDecorView().setSystemUiVisibility(flags);
        }
        final View decor=getWindow().getDecorView();
        decor.post(()->{
            boolean hidden;
            if(android.os.Build.VERSION.SDK_INT>=30){
                android.view.WindowInsets insets=decor.getRootWindowInsets();
                hidden=insets!=null&&!insets.isVisible(android.view.WindowInsets.Type.statusBars())
                    &&!insets.isVisible(android.view.WindowInsets.Type.navigationBars());
            }else{
                int flags=decor.getSystemUiVisibility();
                hidden=(flags&View.SYSTEM_UI_FLAG_FULLSCREEN)!=0&&(flags&View.SYSTEM_UI_FLAG_HIDE_NAVIGATION)!=0;
            }
            android.util.Log.i("GembladeCharacterImmersive","active="+immersive+" actual_hidden="+hidden);
        });
    }
'''
assert s.count(anchor)==1
s=s.replace(anchor,method+anchor)
old='''            root.scene.setActive(false);setContentView(next);next.requestApplyInsets();next.setActive(foreground,prefs.getBoolean("motion",true));
'''
new='''            root.scene.setActive(false);setContentView(next);setCharacterImmersive(true);next.requestApplyInsets();next.setActive(foreground,prefs.getBoolean("motion",true));
'''
assert s.count(old)==1
s=s.replace(old,new)
old='''            else{CharacterCreation old=characterCreation;characterCreation=null;setContentView(root);if(old!=null)old.dispose();root.requestApplyInsets();root.scene.setActive(foreground);}
'''
new='''            else{CharacterCreation old=characterCreation;characterCreation=null;setCharacterImmersive(false);setContentView(root);if(old!=null)old.dispose();root.requestApplyInsets();root.scene.setActive(foreground);}
'''
assert s.count(old)==1
s=s.replace(old,new)
old='''        old.hideKeyboard();old.setActive(false,false);characterCreation=null;
        setContentView(root);old.dispose();root.requestApplyInsets();root.scene.setActive(foreground);
'''
new='''        old.hideKeyboard();old.setActive(false,false);characterCreation=null;
        setCharacterImmersive(false);setContentView(root);old.dispose();root.requestApplyInsets();root.scene.setActive(foreground);
'''
assert s.count(old)==1
s=s.replace(old,new)
old='''    @Override protected void onResume(){super.onResume();foreground=true;if(loading!=null)loading.setGameActive(true);'''
new='''    @Override protected void onResume(){super.onResume();foreground=true;if(characterCreation!=null)setCharacterImmersive(true);else if(root!=null)setCharacterImmersive(false);if(loading!=null)loading.setGameActive(true);'''
assert s.count(old)==1
s=s.replace(old,new)
main.write_text(s,encoding='utf-8')
test=root/'tools/emulator_check.py'
t=test.read_text(encoding='utf-8')
# Dismiss Android's one-time immersive confirmation only when its exact system-owned
# title and button are present. Preserve a screenshot/XML and then inspect the game.
ui_old="""    data=adb('exec-out','cat','/sdcard/gemblade-window.xml')
    (OUT/(name+'.xml')).write_bytes(data)
    return ET.fromstring(data)
"""
ui_new="""    data=adb('exec-out','cat','/sdcard/gemblade-window.xml')
    (OUT/(name+'.xml')).write_bytes(data)
    root=ET.fromstring(data)
    nodes=[n.attrib for n in root.iter('node')]
    title=next((n for n in nodes if n.get('package')=='android' and n.get('resource-id')=='android:id/immersive_cling_title' and n.get('text')=='Viewing full screen'),None)
    ok=next((n for n in nodes if n.get('package')=='android' and n.get('resource-id')=='android:id/ok' and n.get('text')=='Got it' and n.get('clickable')=='true'),None)
    if title and ok:
        (OUT/'immersive-cling-system.xml').write_bytes(data)
        shot('immersive-cling-system')
        l,top,r,b=map(int,re.findall(r'\\d+',ok['bounds']))
        shell('input','tap',str((l+r)//2),str((top+b)//2))
        time.sleep(.6)
        shell('rm','-f','/sdcard/gemblade-window.xml')
        shell('uiautomator','dump','/sdcard/gemblade-window.xml')
        data=adb('exec-out','cat','/sdcard/gemblade-window.xml')
        (OUT/(name+'-after-immersive-cling.xml')).write_bytes(data)
        root=ET.fromstring(data)
    return root
"""
assert t.count(ui_old)==1, 'emulator ui() anchor mismatch'
t=t.replace(ui_old,ui_new)
test.write_text(t,encoding='utf-8')
qa_path=root.parent.parent/'qa/build56_supplemental.py'
q=qa_path.read_text(encoding='utf-8')
q_old="""    data=adb('exec-out','cat','/sdcard/gemblade-qa.xml')
    save(tag+'.xml',data)
    nodes=[n.attrib for n in ET.fromstring(data).iter('node')]
"""
q_new="""    data=adb('exec-out','cat','/sdcard/gemblade-qa.xml')
    save(tag+'.xml',data)
    nodes=[n.attrib for n in ET.fromstring(data).iter('node')]
    title=next((n for n in nodes if n.get('package')=='android' and n.get('resource-id')=='android:id/immersive_cling_title' and n.get('text')=='Viewing full screen'),None)
    ok=next((n for n in nodes if n.get('package')=='android' and n.get('resource-id')=='android:id/ok' and n.get('text')=='Got it' and n.get('clickable')=='true'),None)
    if title and ok:
        save('immersive-cling-system.xml',data)
        shot('immersive-cling-system')
        l,top,r,b=map(int,re.findall(r'\\d+',ok['bounds']))
        shell('input','tap',str((l+r)//2),str((top+b)//2))
        time.sleep(.6)
        shell('rm','-f','/sdcard/gemblade-qa.xml')
        shell('uiautomator','dump','/sdcard/gemblade-qa.xml')
        data=adb('exec-out','cat','/sdcard/gemblade-qa.xml')
        save(tag+'-after-immersive-cling.xml',data)
        nodes=[n.attrib for n in ET.fromstring(data).iter('node')]
"""
assert q.count(q_old)==1, 'QA ui() anchor mismatch'
q=q.replace(q_old,q_new)
qa_path.write_text(q,encoding='utf-8')
old="    find_text('สร้างตัวละคร','character-heading')\n    shot('05-character-creation-empty')"
new="""    find_text('สร้างตัวละคร','character-heading')
    immersive=adb('logcat','-d','-s','GembladeCharacterImmersive:I','*:S')
    assert b'active=true actual_hidden=true' in immersive,'Character Creation system bars were not hidden'
    (OUT/'character-immersive-log.txt').write_bytes(immersive)
    shot('05-character-creation-empty')"""
assert t.count(old)==1
t=t.replace(old,new)
old="    tap(find_text('กลับ','character-back'))\n    find_id('start_game');shot('05-title-return')"
new="""    tap(find_text('กลับ','character-back'))
    find_id('start_game')
    immersive=adb('logcat','-d','-s','GembladeCharacterImmersive:I','*:S')
    assert b'active=false actual_hidden=false' in immersive,'System bars were not restored on title'
    (OUT/'character-immersive-restore-log.txt').write_bytes(immersive)
    shot('05-title-return')"""
assert t.count(old)==1
t=t.replace(old,new)
test.write_text(t,encoding='utf-8')
# Keep the test source syntactically valid and verify all edit anchors are unique.
compile(t,str(test),'exec')
print('BUILD138 PASS: immersive full-screen Character Creation and title system-bar restoration patches applied')
