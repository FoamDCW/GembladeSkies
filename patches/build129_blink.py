"""Retain original Beginner art and make blink survive missed redraw ticks."""
from pathlib import Path
import hashlib,shutil,sys
root=Path(sys.argv[1]);java=root/'app/src/main/java/com/gemblade/skies';res=root/'app/src/main/res'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
shutil.copyfile(Path(__file__).resolve().parent/'CharacterBlinkClock.java',java/'CharacterBlinkClock.java')
def edit(p,a,b):
    s=p.read_text();assert s.count(a)==1,(p.name,a,s.count(a));p.write_text(s.replace(a,b))
p=java/'CharacterCreation.java'
edit(p,'        private boolean loggedFx,blinkClosed;', '        private boolean loggedFx,blinkClosed;\n        private final CharacterBlinkClock blinkClock=new CharacterBlinkClock();')
edit(p,'active=value;cancelFrame();frameClock.reset();frameCallbacks=0;', 'active=value;cancelFrame();frameClock.reset();blinkClock.reset();frameCallbacks=0;')
edit(p,'boolean closed=active&&phase%4800>=3500&&phase%4800<3640;', 'boolean closed=blinkClock.sample(active,phase);')
edit(p,'            if(active&&!loggedFx)', '            if(BuildConfig.DEBUG&&blinkClock.completedDuration()>=0)android.util.Log.i("GembladeCharacterBlink","completed duration_ms="+blinkClock.completedDuration()+" timing=sampled");\n            if(active&&!loggedFx)')
p=root/'tools/check-layout.sh';anchor='java -cp "$OUT" com.gemblade.skies.CharacterFrameClock'
edit(p,anchor,anchor+'\n\njavac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/CharacterBlinkClock.java\njava -cp "$OUT" com.gemblade.skies.CharacterBlinkClock')
p=root/'tools/emulator_check.py'
edit(p,"        if re.search(rb'closed=true[^\\n]*\\n[\\s\\S]*closed=false',blink_log):break", "        if re.search(rb'closed=true[^\\n]*\\n[\\s\\S]*closed=false',blink_log) and re.search(rb'completed duration_ms=\\d+ timing=sampled',blink_log):break")
edit(p,"    (OUT/'character-idle-blink.txt').write_bytes(blink_log)","    durations=[int(n) for n in re.findall(rb'completed duration_ms=(\\d+) timing=sampled',blink_log)]\n    assert durations and all(n>=140 for n in durations),'Blink closed interval too short'\n    (OUT/'character-idle-blink.txt').write_bytes(blink_log)")
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in old.items())
print('BUILD129 PASS sampled blink installed; resources unchanged',len(old))
