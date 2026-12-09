"""Centralize scene motion gating for keyboard, save and lifecycle."""
from pathlib import Path
import hashlib,shutil,sys
root=Path(sys.argv[1]);java=root/'app/src/main/java/com/gemblade/skies';res=root/'app/src/main/res'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
shutil.copyfile(Path(__file__).resolve().parent/'CharacterScenePolicy.java',java/'CharacterScenePolicy.java')
def edit(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p.name,a,s.count(a));p.write_text(s.replace(a,b))
p=java/'CharacterCreation.java'
edit(p,'    private boolean saving, motionAllowed, disposed;','    private boolean saving, motionAllowed, disposed;\n    private int loggedMotionGate=-1;')
edit(p,'            board.keyboard=keyboard;\n            scroll.setPadding','            board.keyboard=keyboard;syncSceneMotion();\n            scroll.setPadding')
edit(p,'        scene.setActive(motionAllowed);\n        if(!motionAllowed)startEffect.cancel();','        syncSceneMotion();\n        if(!motionAllowed)startEffect.cancel();')
edit(p,'    // Permanent retirement only.','''    private void syncSceneMotion(){
        boolean animate=CharacterScenePolicy.animate(motionAllowed,board.keyboard,saving,disposed);
        scene.setActive(animate);
        int gate=(motionAllowed?1:0)|(board.keyboard?2:0)|(saving?4:0)|(disposed?8:0);
        if(BuildConfig.DEBUG&&gate!=loggedMotionGate){
            loggedMotionGate=gate;
            android.util.Log.i("GembladeCreationMotion","allowed="+motionAllowed+" keyboard="+board.keyboard+" saving="+saving+" disposed="+disposed+" animate="+animate);
        }
    }
    // Permanent retirement only.''')
edit(p,'        disposed=true;motionAllowed=false;','        disposed=true;motionAllowed=false;syncSceneMotion();')
edit(p,'            if(motionAllowed){scene.setActive(false);scene.beginFxWindow();}','            if(motionAllowed)scene.beginFxWindow();')
edit(p,'        }finally{if(!effectStarted){setSaving(false);scene.endFxWindow();scene.setActive(motionAllowed);}}','        }finally{if(!effectStarted){scene.endFxWindow();setSaving(false);}}')
edit(p,'        setSaving(false);\n        scene.endFxWindow();','        scene.endFxWindow();\n        setSaving(false);')
edit(p,'        scene.setActive(motionAllowed);\n        // Home remains','        // Home remains')
edit(p,'        saving=busy;\n        name.setEnabled','        saving=busy;syncSceneMotion();\n        name.setEnabled')
# Only the policy owns the scene activation at page level.
assert p.read_text().count('scene.setActive(')==1
p=root/'tools/check-layout.sh';anchor='java -cp "$OUT" com.gemblade.skies.CharacterBlinkClock'
edit(p,anchor,anchor+'\n\njavac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/CharacterScenePolicy.java\njava -cp "$OUT" com.gemblade.skies.CharacterScenePolicy')
p=root/'tools/emulator_check.py'
edit(p,"    tap(field);shell('input','text','AB');hide_name_keyboard()",'''    # Require a real IME and verify the scene clock stops while typing.
    shell('settings','put','secure','show_ime_with_hard_keyboard','1')
    def wait_creation_gate(expected):
        for _ in range(40):
            raw=adb('logcat','-d','-s','GembladeCreationMotion:I','*:S')
            lines=[line for line in raw.splitlines() if b'allowed=' in line]
            if lines and expected in lines[-1]:return raw
            time.sleep(.25)
        raise AssertionError('Missing character motion gate: '+str(expected))
    tap(field)
    wait_creation_gate(b'allowed=true keyboard=true saving=false disposed=false animate=false')
    paused=adb('logcat','-d','-s','GembladeCharacterFx:I','*:S')
    shell('input','text','AB');time.sleep(1.2)
    assert adb('logcat','-d','-s','GembladeCharacterFx:I','*:S')==paused,'Scene phase advanced while keyboard visible'
    shot('05-character-creation-keyboard')
    shell('input','keyevent','KEYCODE_BACK')
    gates=wait_creation_gate(b'allowed=true keyboard=false saving=false disposed=false animate=true')
    (OUT/'character-keyboard-motion.txt').write_bytes(gates)
    for _ in range(40):
        if adb('logcat','-d','-s','GembladeCharacterFx:I','*:S')!=paused:break
        time.sleep(.25)
    else:raise AssertionError('Scene did not resume after keyboard closed')''')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in old.items())
print('BUILD130 PASS scene input/lifecycle gate; resources unchanged',len(old))
