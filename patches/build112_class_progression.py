from pathlib import Path
import hashlib, shutil, sys
root=Path(sys.argv[1]);here=Path(__file__).resolve().parent/'class112'
java=root/'app/src/main/java/com/gemblade/skies';res=root/'app/src/main/res';assets=root/'app/src/main/assets'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
for name in ('ClassProgression.java','ClassProfileStore.java'):shutil.copyfile(here/name,java/name)
p=java/'CharacterCreation.java';s=p.read_text();a=s.index('        boolean effectStarted=false;');start=s.index('        try{\n',a)+len('        try{\n');end=s.index('            hideKeyboard();',start)
s=s[:start]+'''            boolean profileChanged=!value.equals(lastSaved)||!profile.contains(ClassProfileStore.KEY);
            if(!new ClassProfileStore(profile).saveCharacterName(value)){status.setTextColor(0xffffb4a4);status.setText("บันทึกไม่สำเร็จ");return;}
            if(profileChanged){
                lastSaved=value;
                android.util.Log.i("GembladeCharacter","name_saved; home_locked=true");
            }
'''+s[end:];p.write_text(s)
p=java/'MainActivity.java';s=p.read_text();a=s.index('        if(BuildConfig.DEBUG&&getIntent().getBooleanExtra("test_equipment_runtime",false)){') if 'test_equipment_runtime' in s else s.index('        beginLoading();\n    }\n    private void beginLoading(){');b=s.index('\n    }\n    private void beginLoading(){',a)
s=s[:a]+'''        if(!new ClassProfileStore(getSharedPreferences("character_profile",MODE_PRIVATE)).migrate())android.util.Log.w("GembladeClass","profile migration rejected");
        if(BuildConfig.DEBUG&&getIntent().getBooleanExtra("test_class_runtime",false)){
            getIntent().removeExtra("test_class_runtime");
            final Context app=getApplicationContext();
            new Thread(()->{
                ClassProfileStore.runDebugCheck(app);
                loaderHandler.post(()->{if(!destroyed)beginLoading();});
            },"GembladeClassQAWorker").start();
        }else beginLoading();'''+s[b:];p.write_text(s)
# Also supports validating this transition on the materialized Build111 tree locally.
for name in ('EquipmentAppearance','EquipmentCatalog','EquipmentReplacementPlan','EquipmentRuntimeCheck','EquipmentStore','StrictEquipmentRenderer','HybridModularRig','HybridRigBindings','FullOutfitRuntimeCheck','HeroArmorRenderer','HeroBootRenderer','HeroCapeRenderer','HeroGloveRenderer','HeroHeadgearRenderer','HeroMaterialRenderer','HeroWeaponRenderer','BootSetsRuntimeCheck','GripSetsRuntimeCheck','HeadgearSetsRuntimeCheck','NeutralDraftRuntimeCheck','RelaxedGloveReplacementQA','StarterDraftRuntimeCheck','StarterRemovalAudit','WeaponSetsRuntimeCheck'):
    (java/(name+'.java')).unlink(missing_ok=True)
for name in ('armor_rig','boot_rig','boot_sets108','cape_rig','equipment','glove_rig','grip_gloves106','headgear_rig','headgear_sets109','material_rig','neutral_draft96','relaxed_gloves105','starter_draft97','starter_partition95','weapon_rig','weapon_sets107'):
    p=assets/name
    if p.exists():shutil.rmtree(p)
(root/'docs/HYBRID_RIG_CONTRACT.md').unlink(missing_ok=True)
p=root/'tools/check-layout.sh';s=p.read_text();anchor='javac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/EquipmentCatalog.java'
if anchor in s:s=s[:s.index(anchor)]
p.write_text(s.rstrip()+'\n\njavac --release 17 -cp "$OUT" -d "$OUT" app/src/main/java/com/gemblade/skies/ClassProgression.java\njava -cp "$OUT" com.gemblade.skies.ClassProgression\n')
for p in java.glob('*.java'):
    s=p.read_text();assert not any(x in s for x in ('EquipmentCatalog','EquipmentStore','EquipmentRuntimeCheck','HybridModularRig','test_equipment_runtime')),p
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
shutil.copyfile(here/'CLASS_PROGRESSION.md',root/'docs/CLASS_PROGRESSION.md')
print('BUILD112 PASS: class profile installed, obsolete gameplay code and assets absent, all drawable resources unchanged')
