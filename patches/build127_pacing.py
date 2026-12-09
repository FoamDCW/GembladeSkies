"""Apply adaptive redraw pacing to Character Creation only; preserve all artwork."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);java=root/'app/src/main/java/com/gemblade/skies';res=root/'app/src/main/res'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
p=java/'CharacterCreation.java';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
replace('        private long accumulated,start;','''        private long accumulated,start;
        private final RenderCadence cadence=new RenderCadence();
        private long lastDrawNanos,lastPowerCheckMs=-1;
        private int pacingSamples,lastLoggedDelay=-1;''')
replace('            active=value;removeCallbacks(redraw);invalidateScene();','''            active=value;removeCallbacks(redraw);
            cadence.resetSamples();lastDrawNanos=0;lastPowerCheckMs=-1;pacingSamples=0;lastLoggedDelay=-1;
            invalidateScene();''')
replace('            if(fxWindow)fxDraws++;\n            paint.setShader(null);paint.setAlpha(255);','''            if(fxWindow)fxDraws++;
            long drawStart=System.nanoTime();
            paint.setShader(null);paint.setAlpha(255);''')
replace('            if(active&&!released){removeCallbacks(redraw);postDelayed(redraw,25);}','''            if(active&&!released){
                long now=SystemClock.uptimeMillis();
                if(lastPowerCheckMs<0||now-lastPowerCheckMs>=1000){
                    android.os.PowerManager power=(android.os.PowerManager)getContext().getSystemService(Context.POWER_SERVICE);
                    cadence.setPowerLimit(power!=null&&(power.isPowerSaveMode()||(Build.VERSION.SDK_INT>=29&&power.getCurrentThermalStatus()>=android.os.PowerManager.THERMAL_STATUS_MODERATE)));
                    lastPowerCheckMs=now;
                }
                double drawMs=(System.nanoTime()-drawStart)/1e6;
                double intervalMs=lastDrawNanos==0?0:(drawStart-lastDrawNanos)/1e6;
                lastDrawNanos=drawStart;cadence.observe(drawMs,intervalMs);
                int delay=cadence.delayMillis();pacingSamples++;
                if(BuildConfig.DEBUG&&(delay!=lastLoggedDelay||pacingSamples%60==0)){
                    lastLoggedDelay=delay;
                    android.util.Log.i("GembladeCreationPacing",String.format(java.util.Locale.US,"adaptive=true target_ms=%d draw_ms=%.3f observed_interval_ms=%.3f samples=%d",delay,drawMs,intervalMs,pacingSamples));
                }
                // The governor measures CPU recording time, not display FPS.
                // Deduct elapsed work so a slow frame does not add an entire period.
                long elapsedMs=(System.nanoTime()-drawStart+999999L)/1000000L;
                removeCallbacks(redraw);postDelayed(redraw,Math.max(1L,delay-elapsedMs));
            }''')
assert 'postDelayed(redraw,25)' not in s
assert s.count('postDelayed(redraw,Math.max(1L,delay-elapsedMs))')==1
p.write_text(s)
p=root/'tools/emulator_check.py';s=p.read_text();anchor="    shot('05-character-creation-idle')";assert s.count(anchor)==1;s=s.replace(anchor,'''    pacing=adb('logcat','-d','-s','GembladeCreationPacing:I','*:S')
    samples=re.findall(rb'adaptive=true target_ms=(\\d+) draw_ms=([\\d.]+) observed_interval_ms=([\\d.]+) samples=(\\d+)',pacing)
    assert samples and all(int(row[0]) in (16,33,50,67) for row in samples),'Missing adaptive character cadence'
    (OUT/'character-pacing.txt').write_bytes(pacing)
'''+anchor);p.write_text(s)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
print('BUILD127 PASS adaptive Character Creation pacing; all resource hashes unchanged',len(old))
