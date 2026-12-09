"""Build 92: static overlap preflight and full-outfit Android evidence.
No change to approved artwork or normal production startup."""
from pathlib import Path
from PIL import Image
import numpy as np, shutil, sys, hashlib
root=Path(sys.argv[1]); p=root/'app/src/main/assets'; java=root/'app/src/main/java/com/gemblade/skies'
protected={f:hashlib.sha256(f.read_bytes()).hexdigest() for d in (p,root/'app/src/main/res') for f in d.rglob('*') if f.is_file()}
mask=Image.open(p/'boot_rig/clear.png')
assert mask.mode=='RGBA'
clear=np.asarray(mask.getchannel('A'))>0
allowed=np.asarray(Image.open(p/'boot_rig/allowed.png').convert('L'))>0
assert clear.any() and not (clear&~allowed).any()
count=0
for folder,suffix in [('weapon_rig','_weapon.webp'),('cape_rig','_cape.webp'),('headgear_rig','_headgear.webp'),('armor_rig','_armor.webp'),('glove_rig','_gloves.webp')]:
    for f in sorted((p/folder).glob('*'+suffix)):
        if f.name in ('cloth_exact_no_cape.webp','body_no_cape.webp'):continue
        im=Image.open(f).convert('RGBA'); assert im.size==(482,498)
        for angle in ((-2,-1,0,1,2) if folder=='cape_rig' else (0,)):
            a=np.asarray(im.rotate(angle,center=(293,153),resample=Image.Resampling.BILINEAR) if angle else im)[:,:,3]>0
            assert not (clear&a).any(),(f,angle);count+=1
assert not (clear&(np.asarray(Image.open(p/'weapon_rig/grip.webp').convert('RGBA'))[:,:,3]>0)).any()
assert count+1==54
print('BUILD92 STATIC PASS: 54 sampled boot clear/independent layer intersection checks')
shutil.copyfile(Path(__file__).resolve().parent/'equipment92/FullOutfitRuntimeCheck.java',java/'FullOutfitRuntimeCheck.java')
def replace(path,old,new):
    s=path.read_text(encoding='utf-8');assert s.count(old)==1, str(path)
    path.write_text(s.replace(old,new),encoding='utf-8')
replace(java/'EquipmentRuntimeCheck.java','            HeroBootRenderer.runDebugCheck(c);','            HeroBootRenderer.runDebugCheck(c);\n            FullOutfitRuntimeCheck.run(c);')
# Only the isolated debug path is moved off the main thread. Preserve the
# sequential gate: no resource loading starts until all QA passes.
replace(java/'MainActivity.java','''        if(BuildConfig.DEBUG&&getIntent().getBooleanExtra("test_equipment_runtime",false)){
            getIntent().removeExtra("test_equipment_runtime");
            EquipmentRuntimeCheck.run(this);
        }
        prefs=getSharedPreferences("title_preferences",MODE_PRIVATE);
        interaction=new InteractionFeedback(this,()->prefs.getBoolean("haptic",true),()->prefs.getBoolean("motion",true),()->foreground);
        beginLoading();''','''        prefs=getSharedPreferences("title_preferences",MODE_PRIVATE);
        interaction=new InteractionFeedback(this,()->prefs.getBoolean("haptic",true),()->prefs.getBoolean("motion",true),()->foreground);
        if(BuildConfig.DEBUG&&getIntent().getBooleanExtra("test_equipment_runtime",false)){
            getIntent().removeExtra("test_equipment_runtime");
            final Context app=getApplicationContext();
            new Thread(()->{
                try{
                    EquipmentRuntimeCheck.run(app);
                    loaderHandler.post(()->{if(!destroyed)beginLoading();});
                }catch(RuntimeException|AssertionError e){
                    android.util.Log.e("GembladeOutfitQA","FAIL equipment debug check",e);
                    throw e;
                }
            },"GembladeEquipmentQAWorker").start();
        }else beginLoading();''')
assert all(hashlib.sha256(f.read_bytes()).hexdigest()==v for f,v in protected.items())
print('BUILD92 PASS: full outfit QA integrated; existing artwork unchanged')
