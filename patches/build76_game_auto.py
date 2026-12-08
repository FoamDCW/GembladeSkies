"""Build 76: automatic Game Loading completion, foreground-safe navigation.
Resource Loading and all previously approved artwork unchanged."""
from pathlib import Path
import sys,hashlib
root=Path(sys.argv[1]);res=root/'app/src/main/res';java=root/'app/src/main/java/com/gemblade/skies'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
edit(java/'TitleLoading.java',[
('''    void finishGameGate(Runnable close){
        if(!gameMode)throw new IllegalStateException("Not game loading");
        update(total,"เตรียมฉากเรียบร้อย");
        heading.setText("เตรียมฉากเรียบร้อย");
        status.setText("พร้อมสร้างตัวละคร");
        progress.setVisibility(GONE);retry.setText("ตกลง");retry.setVisibility(VISIBLE);
        gateReady=true;retry.setOnClickListener(v->{if(interaction!=null)interaction.click("game_confirm");close.run();});requestLayout();invalidate();
        if(BuildConfig.DEBUG)((GateCrystal)retry.getBackground()).verifyRaster();
    }''','''    void finishGameLoading(){
        if(!gameMode||failed)throw new IllegalStateException("Invalid Game Loading completion");
        update(total,"เตรียมฉากเรียบร้อย");
        retry.setVisibility(GONE);retry.setOnClickListener(null);
        progress.setVisibility(VISIBLE);
        invalidate();
    }''')])
edit(java/'MainActivity.java',[
('    private int gameGeneration;','''    private int gameGeneration;
    private int pendingGameCompletion=-1;
    private final Runnable autoGameTransition=()->advanceCompletedGame();'''),
('        final int token=++gameGeneration;','''        loaderHandler.removeCallbacks(autoGameTransition);
        pendingGameCompletion=-1;
        final int token=++gameGeneration;'''),
('''                    gameLoading.finishGameGate(this::openCharacterCreation);
                    android.util.Log.i("GembladeGameLoad","step=3 generation="+token);
                    android.util.Log.i("GembladeGameLoad","gate_ready generation="+token+" steps=3");''','''                    gameLoading.finishGameLoading();
                    pendingGameCompletion=token;
                    android.util.Log.i("GembladeGameLoad","step=3 generation="+token);
                    android.util.Log.i("GembladeGameLoad","complete_100 generation="+token+" confirmation=false");
                    if(!foreground)android.util.Log.i("GembladeGameLoad","auto_deferred_background generation="+token);
                    scheduleCompletedGame();'''),
('''    private void returnFromGameLoading(){
        if(gameLoading==null)return;''','''    // Brief display interval for the real 100% progress state, not a user gate.
    // The generation guard prevents a stale completion from reopening the page.
    private void scheduleCompletedGame(){
        loaderHandler.removeCallbacks(autoGameTransition);
        if(foreground&&pendingGameCompletion>=0&&gameCurrent(pendingGameCompletion))
            loaderHandler.postDelayed(autoGameTransition,120L);
    }
    private void advanceCompletedGame(){
        int token=pendingGameCompletion;
        if(!foreground||token<0||!gameCurrent(token))return;
        pendingGameCompletion=-1;
        android.util.Log.i("GembladeGameLoad","auto_transition generation="+token+" confirmation=false");
        openCharacterCreation();
    }
    private void returnFromGameLoading(){
        if(gameLoading==null)return;
        pendingGameCompletion=-1;loaderHandler.removeCallbacks(autoGameTransition);'''),
('if(gameLoading!=null)gameLoading.setGameActive(true);if(characterCreation!=null)', 'if(gameLoading!=null){gameLoading.setGameActive(true);scheduleCompletedGame();}if(characterCreation!=null)'),
('foreground=false;if(loading!=null)', 'foreground=false;loaderHandler.removeCallbacks(autoGameTransition);if(loading!=null)'),
('onDestroy(){destroyed=true;generation++;','onDestroy(){destroyed=true;pendingGameCompletion=-1;generation++;')
])
# Main emulator test now observes navigation without any confirmation input.
p=root/'tools/emulator_check.py';s=p.read_text(encoding='utf-8')
a=s.index("    confirm=find_text('ตกลง','start-gate')")
b=s.index("    find_text('สร้างตัวละคร','character-heading')",a)
s=s[:a]+'''    # No user click between the real 66% capture acknowledgement and next page.
    find_text('สร้างตัวละคร','character-auto-open')
    tree=ui('04-auto-transition')
    assert not any(n.get('text')=='ตกลง' for n in tree.iter('node')), 'Unexpected confirmation button'
    shot('04-auto-transition')
'''+s[b:]
s=s.replace("assert b'gate_ready' in game_log and b'returned_to_title' in game_log",'''assert b'returned_to_title' in game_log
    completed=re.findall(rb'complete_100 generation=(\\d+) confirmation=false',game_log)
    transitions=re.findall(rb'auto_transition generation=(\\d+) confirmation=false',game_log)
    assert len(completed)==1 and transitions==completed, 'Automatic navigation must occur exactly once after real completion'
    assert game_log.index(b'complete_100')<game_log.index(b'auto_transition')
    (OUT/'GAME_LOADING_AUTO_RESULT.txt').write_text('PASS: genuine 100% completion, exactly one automatic Character Creation transition; no confirmation tap.\\n',encoding='utf-8')''')
s=s.replace("b'game_confirm',","")
s=s.replace("    tap(find_text('ตกลง','game-retry-confirm'))\n","")
s=s.replace("    assert not re.search(rb'enabled=false dispatched=true',haptic_log)","    assert not re.search(rb'enabled=false dispatched=true',haptic_log)\n    assert b'control=game_confirm ' not in haptic_log,'Removed confirmation must not dispatch Haptic'")
assert "find_text('ตกลง','start-gate')" not in s and "find_text('ตกลง','game-retry-confirm')" not in s
compile(s,str(p),'exec');p.write_text(s,encoding='utf-8')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items())
print('BUILD76 PASS: automatic foreground-safe completion, updated main emulator test, all existing artwork unchanged')
