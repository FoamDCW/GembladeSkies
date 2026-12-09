"""Avoid redundant character inset relayout and verify save motion transitions."""
from pathlib import Path
import hashlib, sys
root=Path(sys.argv[1]); java=root/'app/src/main/java/com/gemblade/skies'; res=root/'app/src/main/res'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,a,b):
    s=p.read_text(); assert s.count(a)==1,(p.name,a,s.count(a)); p.write_text(s.replace(a,b))
p=java/'CharacterCreation.java'
edit(p,'''            board.keyboard=keyboard;syncSceneMotion();
            scroll.setPadding(l,t,r,b);board.requestLayout();
            if(!keyboard)scroll.post(()->scroll.scrollTo(0,0));''','''            boolean keyboardChanged=board.keyboard!=keyboard;
            boolean paddingChanged=scroll.getPaddingLeft()!=l||scroll.getPaddingTop()!=t
                ||scroll.getPaddingRight()!=r||scroll.getPaddingBottom()!=b;
            if(keyboardChanged){board.keyboard=keyboard;syncSceneMotion();}
            if(paddingChanged)scroll.setPadding(l,t,r,b);
            if(keyboardChanged||paddingChanged)board.requestLayout();
            // Only restore the idle scroll position on actual keyboard close.
            // A queued close callback must not reset scroll after a quick reopen.
            if(keyboardChanged&&!keyboard)scroll.post(()->{
                if(!disposed&&!board.keyboard)scroll.scrollTo(0,0);
            });''')
p=root/'tools/emulator_check.py'
edit(p,"    tap(find_text('เริ่มเล่น','character-confirm'))\n    find_text('บันทึกตัวละครแล้ว','character-saved')",'''    prior_gates=adb('logcat','-d','-s','GembladeCreationMotion:I','*:S').splitlines()
    tap(find_text('เริ่มเล่น','character-confirm'))
    find_text('บันทึกตัวละครแล้ว','character-saved')
    save_gates=wait_creation_gate(b'allowed=true keyboard=false saving=false disposed=false animate=true')
    lines=save_gates.splitlines()
    assert lines[:len(prior_gates)]==prior_gates,'Motion log changed before save evidence'
    new_gates=[line for line in lines[len(prior_gates):] if b'allowed=' in line]
    assert len(new_gates)>=2,'Save must emit both stop and resume gates'
    assert b'allowed=true keyboard=false saving=true disposed=false animate=false' in new_gates[0],new_gates
    assert b'allowed=true keyboard=false saving=false disposed=false animate=true' in new_gates[-1],new_gates
    assert all(b'animate=false' in line for line in new_gates[:-1]),'Scene resumed prematurely during save'
    (OUT/'character-save-motion.txt').write_bytes(b'\\n'.join(new_gates)+b'\\n')''')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in old.items())
print('BUILD131 PASS inset transition guards; ordered save QA added; resources unchanged',len(old))
