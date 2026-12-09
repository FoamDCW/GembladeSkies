"""Install V2 logical architecture without touching old approved UI or art."""
from pathlib import Path
import sys,shutil
root=Path(sys.argv[1]);here=Path(__file__).resolve().parent/'equipment110'
java=root/'app/src/main/java/com/gemblade/skies'
shutil.copyfile(here/'HybridModularRig.java',java/'HybridModularRig.java')
shutil.copyfile(here/'HYBRID_RIG_CONTRACT.md',root/'docs/HYBRID_RIG_CONTRACT.md')
p=root/'tools/check-layout.sh';s=p.read_text(encoding='utf-8')
anchor='java -cp "$OUT" com.gemblade.skies.EquipmentReplacementPlan'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'\n\njavac --release 17 -cp "$OUT" -d "$OUT" app/src/main/java/com/gemblade/skies/HybridModularRig.java\njava -Xmx512m -cp "$OUT" com.gemblade.skies.HybridModularRig')
p.write_text(s,encoding='utf-8')
