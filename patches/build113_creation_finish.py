"""Finish current character creation flow; no screen/art expansion."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);java=root/'app/src/main/java/com/gemblade/skies';res=root/'app/src/main/res'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=java/'ClassProfileStore.java';s=p.read_text();s=replace(s,'    public int level(){synchronized(LOCK){return readLevel();}}','''    public int level(){synchronized(LOCK){return readLevel();}}
    /** Safely recover a valid name even if old preferences have the wrong type. */
    public String nameForEditing(){synchronized(LOCK){try{
        String n=prefs.getString("name","");return CharacterName.valid(n)?CharacterName.normalized(n):"";
    }catch(ClassCastException e){return "";}}}
    /** A name alone is not proof of a complete, migrated class profile. */
    public boolean isSavedName(String value){synchronized(LOCK){try{
        return CharacterName.valid(value)&&prefs.contains(KEY)&&readLevel()>=1&&!prefs.contains(RETIRED_KEY)
            &&CharacterName.normalized(value).equals(prefs.getString("name",""));
    }catch(IllegalArgumentException|ClassCastException e){return false;}}}''')
s=replace(s,'            check(p.edit().putInt(KEY,-1).commit()&&!s.saveCharacterName("OldHero")&&!s.migrate());','''            check(s.isSavedName("OldHero")&&!s.isSavedName("OtherHero")&&s.nameForEditing().equals("OldHero"));
            check(p.edit().putInt(KEY,-1).commit()&&!s.saveCharacterName("OldHero")&&!s.migrate()&&!s.isSavedName("OldHero"));
            check(p.edit().putString(KEY,"broken").commit()&&!s.isSavedName("OldHero")&&s.nameForEditing().equals("OldHero"));
            check(p.edit().clear().putInt("name",123).commit()&&s.nameForEditing().isEmpty()&&!s.isSavedName("OldHero"));
            check(p.edit().clear().putString("name","OldHero").commit()&&!s.isSavedName("OldHero"));
            check(s.migrate()&&s.isSavedName("OldHero"));
            android.util.Log.i("GembladeClassQA","creation_profile PASS wrong_type=true incomplete=true invalid_level=true saved_identity=true");''');p.write_text(s)
p=java/'CharacterCreation.java';s=p.read_text();s=replace(s,'    private final SharedPreferences profile;','    private final SharedPreferences profile;\n    private final ClassProfileStore profileStore;\n    private final Button dice,play;')
s=replace(s,'        profile=c.getSharedPreferences("character_profile",Context.MODE_PRIVATE);','        profile=c.getSharedPreferences("character_profile",Context.MODE_PRIVATE);\n        profileStore=new ClassProfileStore(profile);')
s=replace(s,'        Button dice=new Button(c);','        dice=new Button(c);');s=replace(s,'        Button play=button("เริ่มเล่น",true,resources,interaction);','        play=button("เริ่มเล่น",true,resources,interaction);')
s=replace(s,'dice.setOnClickListener(v->{feedback.play','dice.setOnClickListener(v->{if(saving||disposed)return;feedback.play')
s=replace(s,'        lastSaved=profile.getString("name","");\n        if(CharacterName.valid(lastSaved)){name.setText(lastSaved);savedStatus();}','''        lastSaved=profileStore.nameForEditing();
        if(!lastSaved.isEmpty()){
            name.setText(lastSaved);
            if(profileStore.isSavedName(lastSaved))savedStatus();
            else showSaveFailure();
        }''')
s=replace(s,'        saving=true;\n        boolean effectStarted=false;','        setSaving(true);\n        boolean effectStarted=false;')
s=replace(s,'            if(!new ClassProfileStore(profile).saveCharacterName(value)){status.setTextColor(0xffffb4a4);status.setText("บันทึกไม่สำเร็จ");return;}','            if(!profileStore.saveCharacterName(value)){showSaveFailure();return;}')
s=replace(s,'            effectStarted=true;\n            status.setText("");','            status.setText("");');s=replace(s,'            startEffect.play(motionAllowed,this::finishStartPlaying);\n        }finally{if(!effectStarted)saving=false;}','''            startEffect.play(motionAllowed,this::finishStartPlaying);
            effectStarted=true;
        }finally{if(!effectStarted){setSaving(false);scene.endFxWindow();scene.setActive(motionAllowed);}}''')
s=replace(s,'        saving=false;\n        if(disposed)return;\n        scene.endFxWindow();savedStatus();scene.setActive(motionAllowed);','''        if(disposed){saving=false;return;}
        setSaving(false);
        scene.endFxWindow();
        if(profileStore.isSavedName(name.getText().toString()))savedStatus();else showSaveFailure();
        scene.setActive(motionAllowed);''')
s=replace(s,'    private void savedStatus(){','''    private void setSaving(boolean busy){
        if(saving==busy)return;
        saving=busy;
        name.setEnabled(!busy);dice.setEnabled(!busy);play.setEnabled(!busy);
        if(BuildConfig.DEBUG)android.util.Log.i("GembladeCreationQA","controls_locked="+busy+" name="+name.isEnabled()+" random="+dice.isEnabled()+" play="+play.isEnabled());
    }
    private void showSaveFailure(){status.setTextColor(0xffffb4a4);status.setText("บันทึกไม่สำเร็จ");}
    private void savedStatus(){''');p.write_text(s)
p=root/'tools/emulator_check.py';s=p.read_text();s=replace(s,"    tap(find_text('เริ่มเล่น','character-empty-confirm'))",'''    before_invalid=adb('logcat','-d','-s','GembladeCharacterStart:I','*:S').count(b'started motion=')
    tap(find_text('เริ่มเล่น','character-empty-confirm'))''');s=replace(s,"    tap(wait_node('character-random',lambda n:n.get('content-desc')=='สุ่ม' and n.get('clickable')=='true'))",'''    assert adb('logcat','-d','-s','GembladeCharacterStart:I','*:S').count(b'started motion=')==before_invalid,'Invalid name triggered start effect'
    assert shell('run-as',PKG,'sh','-c','"if test -f shared_prefs/character_profile.xml; then cat shared_prefs/character_profile.xml; fi"').find(b'class_level')<0,'Invalid name created a class profile'
    tap(wait_node('character-random',lambda n:n.get('content-desc')=='สุ่ม' and n.get('clickable')=='true'))''');s=replace(s,"    (OUT/'character-profile.xml').write_bytes(data);shot('05-character-creation-saved')",'''    fields={n.get('name'):n.get('value',n.text) for n in ET.fromstring(data)}
    assert fields.get('class_level')=='1' and 'equipment_v1' not in fields,'Unexpected beginner profile'
    controls=adb('logcat','-d','-s','GembladeCreationQA:I','*:S')
    assert b'controls_locked=true name=false random=false play=false' in controls and b'controls_locked=false name=true random=true play=true' in controls,'Input lock not restored'
    (OUT/'creation-controls.txt').write_bytes(controls)
    (OUT/'character-profile.xml').write_bytes(data);shot('05-character-creation-saved')''');s=replace(s,"    tap(find_text('กลับ','character-retry-back'));find_id('start_game')",'''    find_text('บันทึกตัวละครแล้ว','character-restored-status')
    restored_profile=adb('exec-out','run-as',PKG,'cat','shared_prefs/character_profile.xml')
    assert {n.get('name'):n.get('value',n.text) for n in ET.fromstring(restored_profile)}==fields,'Profile changed during relaunch'
    (OUT/'character-restored-profile.xml').write_bytes(restored_profile)
    tap(find_text('กลับ','character-retry-back'));find_id('start_game')''');p.write_text(s)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
assert not any(p.name.startswith(('Equipment','HybridRig','HeroWeaponRenderer')) for p in java.glob('*.java'))
print('BUILD113 PASS: character creation input lock and profile status; original drawable resources unchanged')
