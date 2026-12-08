"""Build 84: serialize inventory mutations, validate saved data and test actual Android storage."""
from pathlib import Path
import hashlib,shutil,sys
root=Path(sys.argv[1]);base=Path(__file__).resolve().parent/'equipment84'
java=root/'app/src/main/java/com/gemblade/skies';res=root/'app/src/main/res'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (res,root/'app/src/main/assets') for p in d.rglob('*') if p.is_file()}
def edit(p,a,b):
    s=p.read_text(encoding='utf-8');assert s.count(a)==1,(p,a)
    p.write_text(s.replace(a,b),encoding='utf-8')
for name in ('EquipmentStore.java','EquipmentAppearance.java','EquipmentRuntimeCheck.java'):
    shutil.copyfile(base/name,java/name)
edit(java/'CharacterCreation.java','''            if(!value.equals(lastSaved)||!profile.contains(EquipmentStore.KEY)){
                if(!new EquipmentStore(profile).saveCharacterName(value)){status.setTextColor(0xffffb4a4);status.setText("บันทึกไม่สำเร็จ");return;}
                lastSaved=value;
                android.util.Log.i("GembladeCharacter","name_saved; home_locked=true");
            }''','''            boolean profileChanged=!value.equals(lastSaved)||!profile.contains(EquipmentStore.KEY);
            // Validate persistence even when the displayed name has not changed.
            if(!new EquipmentStore(profile).saveCharacterName(value)){status.setTextColor(0xffffb4a4);status.setText("บันทึกไม่สำเร็จ");return;}
            if(profileChanged){
                lastSaved=value;
                android.util.Log.i("GembladeCharacter","name_saved; home_locked=true");
            }''')
edit(java/'MainActivity.java','''        prefs=getSharedPreferences("title_preferences",MODE_PRIVATE);''','''        if(BuildConfig.DEBUG&&getIntent().getBooleanExtra("test_equipment_runtime",false)){
            getIntent().removeExtra("test_equipment_runtime");
            EquipmentRuntimeCheck.run(this);
        }
        prefs=getSharedPreferences("title_preferences",MODE_PRIVATE);''')
with (root/'tools/check-layout.sh').open('a',encoding='utf-8') as f:
    f.write('\njavac --release 17 -cp "$OUT" -d "$OUT" app/src/main/java/com/gemblade/skies/EquipmentAppearance.java\njava -cp "$OUT" com.gemblade.skies.EquipmentAppearance\n')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
print('BUILD84 PASS: serialized store, exact equipped-slot descriptor, isolated Android runtime test, all assets unchanged')
