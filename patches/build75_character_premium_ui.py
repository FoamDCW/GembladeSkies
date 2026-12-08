"""Build 75: committed standalone panel/crystal artwork and reference geometry."""
from pathlib import Path
import sys,hashlib,shutil,json
from PIL import Image
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
source=Path(__file__).resolve().parent/'character75'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
specs=[('character75_panel.webp',(814,631),'862fab33309f43fc7d4692f93734d4357bc0fe992e812e34b07a7534d7ac1d32','standalone generated gold panel, refitted top/bottom ornament bands'),('character75_play.webp',(389,146),'ddc284e651915158d33de54f0897b17ac5f72717fbf820bae87daefe78410475','new independent procedural crystal and metal raster')]
manifest=[]
for name,size,sha,origin in specs:
    p=source/name;assert p.is_file(),name
    assert hashlib.sha256(p.read_bytes()).hexdigest()==sha,('Asset hash mismatch',name)
    with Image.open(p) as im:
        assert im.size==size and im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),name
    dst=art/name;assert not dst.exists();shutil.copyfile(p,dst)
    manifest.append({'asset':name,'size':list(size),'sha256':sha,'source':origin})
(root/'CHARACTER75_ASSET_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
edit(java/'CharacterReferenceLayout.java',[
('new Box(132,887,732,978)','new Box(132,898,732,981)'),
('float w=Math.min(510f,435f*sy/sx);','float w=Math.min(540f,445f*sy/sx);')])
edit(java/'CharacterCreation.java',[
('R.drawable.character72_panel','R.drawable.character75_panel'),
('R.drawable.character73_play:R.drawable.character70_back','R.drawable.character75_play:R.drawable.character70_back'),
('board.place(banner,BANNER,65,0);','board.place(banner,BANNER,67,0);'),
('board.place(heading,HEADING,60,0);','board.place(heading,HEADING,62,0);'),
('board.place(name,INPUT,38,1);','board.place(name,INPUT,41,1);'),
('board.place(ruleTitle,RULE_TITLE,30,0);','board.place(ruleTitle,RULE_TITLE,32,0);'),
('board.place(rule1,RULE_ONE,28,0);','board.place(rule1,RULE_ONE,29,0);'),
('board.place(rule2,RULE_TWO,27,0);','board.place(rule2,RULE_TWO,29,0);'),
('board.place(backButton,BACK,52,4);board.place(play,PLAY,58,0);','board.place(backButton,BACK,54,4);board.place(play,PLAY,62,0);'),
('if(item.box()==RULE_ONE||item.box()==RULE_TWO||item.box()==BANNER||item.box()==HEADING||item.box()==PLAY){','if(item.box()==RULE_TITLE||item.box()==RULE_ONE||item.box()==RULE_TWO||item.box()==BANNER||item.box()==HEADING||item.box()==PLAY){'),
('cache.drawBitmap(platform,null,new RectF(64,698,800,865),paint);','cache.drawBitmap(platform,null,new RectF(72,705,792,852),paint);'),
('fidelity74 standalone_hero=true hero=482x498 blink=90x44 boot_anchor=486 stage=64,698,800,865','fidelity74 standalone_hero=true hero=482x498 blink=90x44 boot_anchor=486 stage=72,705,792,852'),
('        board.requestFocus();\n        setOnApplyWindowInsetsListener','''        if(!(panel.getBackground() instanceof android.graphics.drawable.BitmapDrawable)
            || !(play.getBackground() instanceof android.graphics.drawable.StateListDrawable))
            throw new IllegalStateException("Build 75 independent native control artwork missing");
        android.util.Log.i("GembladeCharacterArt","fidelity75 panel=814x631 crystal=389x146 native=true enlarged_hero=true stage=72,705,792,852");
        board.requestFocus();
        setOnApplyWindowInsetsListener''')])
# Preserve the verified Build 74 lifecycle and scheduler, without another timing experiment.
fx=(java/'CharacterStartEffect.java').read_text(encoding='utf-8')
for anchor in ('COUNT=32','DURATION_MS=780L','postOnAnimation(redraw)','atlas=null;completion=null;tier=-1;'):
    assert anchor in fx,anchor
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Existing resource changed'
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==2
print('BUILD75 PASS: two hash-verified committed assets, safe native typography and enlarged hero; existing art and scheduler protected')
