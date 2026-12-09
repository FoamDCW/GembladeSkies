"""Build 94: enforce independent replacement contract; do not invent missing art."""
from pathlib import Path
import sys, shutil, hashlib
root=Path(sys.argv[1]); java=root/'app/src/main/java/com/gemblade/skies'
assets=root/'app/src/main/assets'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file()}
assert not (assets/'replacement_rig/v1/approved-v1.txt').exists(), 'New art needs explicit acceptance milestone'
for name in ('EquipmentReplacementPlan.java','StrictEquipmentRenderer.java'):
    shutil.copyfile(Path(__file__).resolve().parent/'equipment94'/name,java/name)
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8')
anchor='            HeroMaterialRenderer.runDebugCheck(c);';assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            StrictEquipmentRenderer.runDebugCheck(c);'),encoding='utf-8')
p=root/'tools/check-layout.sh'
with p.open('a',encoding='utf-8') as f:
    f.write('\n\njavac --release 17 -cp "$OUT" -d "$OUT" app/src/main/java/com/gemblade/skies/EquipmentReplacementPlan.java\njava -cp "$OUT" com.gemblade.skies.EquipmentReplacementPlan\n')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
print('BUILD94: strict replacement contract integrated; independent art approval missing; legacy overlays remain diagnostic only')
