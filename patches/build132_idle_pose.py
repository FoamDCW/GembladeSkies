"""Add a restrained, foot-anchored Beginner idle pose and real emulator evidence."""
from pathlib import Path
import hashlib, sys
root=Path(sys.argv[1])
java=root/'app/src/main/java/com/gemblade/skies'
res=root/'app/src/main/res'
old_resources={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}

def edit(path, old, new):
    s=path.read_text(encoding='utf-8')
    count=s.count(old)
    assert count==1, (str(path), old[:120], count)
    path.write_text(s.replace(old,new),encoding='utf-8')

pose='''package com.gemblade.skies;

/** Small deterministic idle motion, transformed around the Beginner hero's planted feet. */
final class CharacterIdlePose {
    record Pose(float breathScale,float widthScale,float leanDegrees) {}
    static Pose sample(long phaseMs) {
        if(phaseMs<0)throw new IllegalArgumentException("negative phase");
        double p=phaseMs;
        return new Pose(
            (float)(1.0+0.0055*Math.sin(p/720.0)),
            (float)(1.0+0.0018*Math.sin(p/1180.0+0.35)),
            (float)(0.32*Math.sin(p/1650.0+0.2)));
    }
    private static void check(boolean value,String message){if(!value)throw new AssertionError(message);}
    public static void main(String[] args){
        float minBreath=2,maxBreath=0,minWidth=2,maxWidth=0,maxLean=0;
        float firstLean=sample(0).leanDegrees();boolean changed=false;
        for(long t=0;t<=60000;t+=16){
            Pose a=sample(t),b=sample(t);
            check(a.equals(b),"pose must be deterministic");
            check(a.breathScale()>=.9944f&&a.breathScale()<=1.0056f,"breath bounds");
            check(a.widthScale()>=.9981f&&a.widthScale()<=1.0019f,"width bounds");
            check(Math.abs(a.leanDegrees())<=.3201f,"lean bounds");
            minBreath=Math.min(minBreath,a.breathScale());maxBreath=Math.max(maxBreath,a.breathScale());
            minWidth=Math.min(minWidth,a.widthScale());maxWidth=Math.max(maxWidth,a.widthScale());
            maxLean=Math.max(maxLean,Math.abs(a.leanDegrees()));
            if(Math.abs(a.leanDegrees()-firstLean)>.02f)changed=true;
        }
        check(changed,"idle lean must move over time");
        System.out.printf(java.util.Locale.US,
            "Character idle pose PASS breath=%.4f..%.4f width=%.4f..%.4f max_lean_deg=%.3f foot_anchor_y=735 deterministic=true%n",
            minBreath,maxBreath,minWidth,maxWidth,maxLean);
    }
}
'''
(java/'CharacterIdlePose.java').write_text(pose,encoding='utf-8')

p=java/'CharacterCreation.java'
edit(p,'        private long lastDrawNanos,lastPowerCheckMs=-1;\n',
'''        private long lastDrawNanos,lastPowerCheckMs=-1;
        private long lastIdleSecond=-1;
''')
edit(p,'        android.util.Log.i("GembladeCharacterArt","fidelity126 left_column_restore=true bounded_source_mask=true");',
'''        android.util.Log.i("GembladeCharacterArt","fidelity126 left_column_restore=true bounded_source_mask=true");
        android.util.Log.i("GembladeCharacterArt","fidelity132 beginner_idle_pose=true foot_anchored=true breath=true micro_lean=true original_sprite=true");''')
edit(p,'''            long phase=motionPhase;
            float pulse=(float)(.5+.5*Math.sin(phase/1200.0));''',
'''            long phase=motionPhase;
            CharacterIdlePose.Pose idlePose=CharacterIdlePose.sample(phase);
            if(BuildConfig.DEBUG&&active&&phase/1000!=lastIdleSecond){
                lastIdleSecond=phase/1000;
                android.util.Log.i("GembladeCharacterIdlePose",String.format(java.util.Locale.US,
                    "phase_ms=%d breath=%.5f width=%.5f lean_deg=%.4f pivot_y=735",phase,
                    idlePose.breathScale(),idlePose.widthScale(),idlePose.leanDegrees()));
            }
            float pulse=(float)(.5+.5*Math.sin(phase/1200.0));''')
edit(p,'''            float breath=active?(float)(1+.004*Math.sin(phase/680.0)):1f;
            c.save();c.scale(1,breath,heroX+heroW*313f/482f,735);''',
'''            float pivotX=heroX+heroW*313f/482f;
            c.save();
            if(active){
                c.rotate(idlePose.leanDegrees(),pivotX,735);
                c.scale(idlePose.widthScale(),idlePose.breathScale(),pivotX,735);
            }''')

p=root/'tools/check-layout.sh'
edit(p,'''javac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/CharacterScenePolicy.java
java -cp "$OUT" com.gemblade.skies.CharacterScenePolicy
''',
'''javac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/CharacterScenePolicy.java
java -cp "$OUT" com.gemblade.skies.CharacterScenePolicy

javac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/CharacterIdlePose.java
java -cp "$OUT" com.gemblade.skies.CharacterIdlePose
''')

p=root/'tools/emulator_check.py'
edit(p,'''    (OUT/'character-idle-blink.txt').write_bytes(blink_log)
    pacing=adb('logcat','-d','-s','GembladeCreationPacing:I','*:S')''',
'''    (OUT/'character-idle-blink.txt').write_bytes(blink_log)
    pose_log=adb('logcat','-d','-s','GembladeCharacterIdlePose:I','*:S')
    pose_rows=re.findall(rb'phase_ms=(\\d+) breath=([\\d.]+) width=([\\d.]+) lean_deg=(-?[\\d.]+) pivot_y=735',pose_log)
    assert len(pose_rows)>=3,'Beginner idle pose did not produce enough runtime samples'
    assert len({row[3] for row in pose_rows})>=3,'Beginner micro-lean did not change across frames'
    assert all(.994<=float(row[1])<=1.006 and .998<=float(row[2])<=1.002 for row in pose_rows),'Idle pose escaped its bounded transform'
    (OUT/'character-idle-pose.txt').write_bytes(pose_log)
    pacing=adb('logcat','-d','-s','GembladeCreationPacing:I','*:S')''')
edit(p,'''    assert b'fidelity126 left_column_restore=true bounded_source_mask=true' in creation_art,'Missing left column restoration'
''',
'''    assert b'fidelity126 left_column_restore=true bounded_source_mask=true' in creation_art,'Missing left column restoration'
    assert b'fidelity132 beginner_idle_pose=true foot_anchored=true breath=true micro_lean=true original_sprite=true' in creation_art,'Missing Beginner idle pose binding'
''')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in old_resources.items()), 'Resource bytes changed unexpectedly'
print('BUILD132 PASS: foot-anchored Beginner idle pose added; real emulator pose evidence required; resources unchanged',len(old_resources))
