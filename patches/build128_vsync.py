"""Align Character Creation redraw requests to display ticks, independent of onDraw."""
from pathlib import Path
import hashlib,shutil,sys
root=Path(sys.argv[1]);java=root/'app/src/main/java/com/gemblade/skies';res=root/'app/src/main/res'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
shutil.copyfile(Path(__file__).resolve().parent/'CharacterFrameClock.java',java/'CharacterFrameClock.java')
p=java/'CharacterCreation.java';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
replace('        private final Runnable redraw=()->{if(this.active&&!released)invalidateScene();};','''        private final CharacterFrameClock frameClock=new CharacterFrameClock();
        private final Choreographer choreographer=Choreographer.getInstance();
        private boolean framePending;
        private long frameCallbacks;
        private final Choreographer.FrameCallback frameTick=this::onFrameTick;
        private void requestFrame(){
            if(active&&!released&&!framePending){framePending=true;choreographer.postFrameCallback(frameTick);}
        }
        private void cancelFrame(){
            choreographer.removeFrameCallback(frameTick);framePending=false;
        }
        private void onFrameTick(long frameTimeNanos){
            framePending=false;
            if(!active||released)return;
            frameCallbacks++;
            if(frameClock.accept(frameTimeNanos,cadence.delayMillis()))invalidateScene();
            // Keep ticking even if a dirty-region draw was skipped; no catch-up queue.
            requestFrame();
        }''')
replace('            active=value;removeCallbacks(redraw);','            active=value;cancelFrame();frameClock.reset();frameCallbacks=0;')
replace('            cadence.resetSamples();lastDrawNanos=0;lastPowerCheckMs=-1;pacingSamples=0;lastLoggedDelay=-1;\n            invalidateScene();','            cadence.resetSamples();lastDrawNanos=0;lastPowerCheckMs=-1;pacingSamples=0;lastLoggedDelay=-1;\n            invalidateScene();requestFrame();')
replace('setActive(false);endFxWindow();released=true;removeCallbacks(redraw);','setActive(false);endFxWindow();released=true;cancelFrame();')
replace('"adaptive=true target_ms=%d draw_ms=%.3f observed_interval_ms=%.3f samples=%d",delay,drawMs,intervalMs,pacingSamples','"adaptive=true target_ms=%d draw_ms=%.3f observed_interval_ms=%.3f samples=%d scheduler=vsync callbacks=%d",delay,drawMs,intervalMs,pacingSamples,frameCallbacks')
replace('''                // The governor measures CPU recording time, not display FPS.
                // Deduct elapsed work so a slow frame does not add an entire period.
                long elapsedMs=(System.nanoTime()-drawStart+999999L)/1000000L;
                removeCallbacks(redraw);postDelayed(redraw,Math.max(1L,delay-elapsedMs));''','''                // The independent frame callback requests the next eligible redraw.
                // CPU recording time is not display FPS.''')
assert 'postDelayed(redraw' not in s and s.count('choreographer.postFrameCallback(frameTick)')==1
p.write_text(s)
p=root/'tools/check-layout.sh';s=p.read_text();anchor='java -cp "$OUT" com.gemblade.skies.CharacterStageMotion';assert s.count(anchor)==1;p.write_text(s.replace(anchor,anchor+'\n\njavac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/CharacterFrameClock.java\njava -cp "$OUT" com.gemblade.skies.CharacterFrameClock'))
p=root/'tools/emulator_check.py';s=p.read_text();anchor="    (OUT/'character-pacing.txt').write_bytes(pacing)";assert s.count(anchor)==1;p.write_text(s.replace(anchor,"    assert re.search(rb'scheduler=vsync callbacks=[1-9]\\d*',pacing),'No active vsync callback evidence'\n"+anchor))
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in old.items())
print('BUILD128 PASS vsync clock installed; resources unchanged',len(old))
