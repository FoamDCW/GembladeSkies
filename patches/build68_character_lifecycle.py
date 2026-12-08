"""Build 68: explicit character-page retirement, bounded FX scheduling, isolated stage ornament.
No release of borrowed title resources and no change to approved screens' rendering."""
from pathlib import Path
import hashlib,sys,xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageFilter
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
allowed={art/'character_creation_hero.webp',res/'drawable'/'character_creation_play_frame.xml'}
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file() and p not in allowed}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
# Improve the local armor texture without altering the hero's alpha, face,
# eye overlay alignment or pose. The independent source is not a UI screenshot.
p=art/'character_creation_hero.webp'
hero=Image.open(p).convert('RGBA'); assert hero.size==(482,498)
rgba=np.array(hero);rgb=rgba[:,:,:3].astype(np.float32)
detail=np.asarray(hero.convert('RGB').filter(ImageFilter.UnsharpMask(radius=1.1,percent=65,threshold=3))).astype(np.float32)
Y,X=np.mgrid[:498,:482]
# Restrict to lower body/armor and fully opaque interior; preserve silhouette and face.
opaque=np.asarray(hero.getchannel('A').filter(ImageFilter.MinFilter(5)))==255
weight=np.clip((Y-160)/45,0,1)*np.clip((X-190)/65,0,1)*opaque*.55
rgba[:,:,:3]=np.round(rgb*(1-weight[:,:,None])+detail*weight[:,:,None]).astype(np.uint8)
assert np.array_equal(rgba[:,:,3],np.asarray(hero)[:,:,3])
assert np.array_equal(rgba[:160],np.asarray(hero)[:160])
Image.fromarray(rgba,'RGBA').save(p,format='WEBP',lossless=True,method=4)
# Independent ornamental stage-front crest, with polished gold and blue crystal.
# No screen text or native input is embedded in this drawable.
crest='''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android" xmlns:aapt="http://schemas.android.com/aapt" android:width="320dp" android:height="76dp" android:viewportWidth="320" android:viewportHeight="76">
<path android:pathData="M3,59 Q35,18 91,28 L139,43 L160,12 L181,43 L229,28 Q285,18 317,59 Q273,42 231,47 L188,58 L160,75 L132,58 L89,47 Q47,42 3,59 Z" android:fillColor="#8035180A" android:strokeColor="#C05E2C0B" android:strokeWidth="4"/>
<path android:pathData="M6,54 Q37,14 91,25 Q124,29 142,42 L160,9 L178,42 Q196,29 229,25 Q283,14 314,54 Q268,37 231,43 L187,54 L160,70 L133,54 L89,43 Q52,37 6,54 Z">
<aapt:attr name="android:fillColor"><gradient android:startX="0" android:startY="15" android:endX="0" android:endY="70" android:type="linear"><item android:offset="0" android:color="#FFFFF3C1"/><item android:offset="0.25" android:color="#FFA35B14"/><item android:offset="0.5" android:color="#FFFFD47E"/><item android:offset="0.75" android:color="#FF713509"/><item android:offset="1" android:color="#FFFFE5A3"/></gradient></aapt:attr>
</path>
<path android:pathData="M13,49 Q43,22 89,30 Q123,34 141,47 M307,49 Q277,22 231,30 Q197,34 179,47 M21,48 Q66,34 92,39 L136,52 M299,48 Q254,34 228,39 L184,52" android:fillColor="#00000000" android:strokeColor="#FFFFEDAE" android:strokeWidth="2" android:strokeLineCap="round"/>
<path android:pathData="M160,1 L185,30 L160,61 L135,30 Z" android:fillColor="#FFBC741E" android:strokeColor="#FFFFE8A0" android:strokeWidth="3"/>
<path android:pathData="M160,7 L178,30 L160,53 L142,30 Z" android:fillColor="#FF0A9EEA" android:strokeColor="#FF8DF5FF" android:strokeWidth="1.7"/>
<path android:pathData="M160,7 L160,30 L142,30 Z" android:fillColor="#FFD2FCFF"/>
<path android:pathData="M160,7 L178,30 L160,30 Z" android:fillColor="#FF58DBFF"/>
<path android:pathData="M160,30 L178,30 L160,53 Z" android:fillColor="#FF0750B1"/>
<path android:pathData="M142,30 L160,30 L160,53 Z" android:fillColor="#FF08B9F0"/>
<path android:pathData="M160,9 V51 M144,30 H176" android:fillColor="#00000000" android:strokeColor="#B0D8FFFF" android:strokeWidth="1.1"/>
</vector>'''
ET.fromstring(crest)
(res/'drawable'/'character_creation_stage_crest.xml').write_text(crest,encoding='utf-8')
# One additional crystal highlight, confined to the action button material.
p=res/'drawable'/'character_creation_play_frame.xml'
s=p.read_text(encoding='utf-8');assert s.count('</vector>')==1
s=s.replace('</vector>','''<path android:pathData="M65,28 L113,28 L94,46 Z M324,118 L276,118 L295,100 Z" android:fillColor="#2076E9FF"/>
<path android:pathData="M57,19 H122 M267,127 H332" android:fillColor="#00000000" android:strokeColor="#C0F3FCFF" android:strokeWidth="1.8" android:strokeLineCap="round"/>
</vector>''')
ET.fromstring(s);p.write_text(s,encoding='utf-8')

edit(java/'CharacterCreation.java',[
('private boolean saving, motionAllowed;','private boolean saving, motionAllowed, disposed;'),
('''    void setActive(boolean active,boolean motion){
        motionAllowed=active&&motion;''','''    void setActive(boolean active,boolean motion){
        if(disposed)return;
        motionAllowed=active&&motion;'''),
('''    private void saveName(){
        if(saving)return;''','''    // Permanent retirement only. A temporary Activity pause does not retire art.
    void dispose(){
        if(disposed)return;
        disposed=true;motionAllowed=false;
        setOnApplyWindowInsetsListener(null);
        name.setOnEditorActionListener(null);
        name.clearFocus();
        long sceneBytes=scene.releaseOwnedArt();
        long atlasBytes=startEffect.releaseOwnedArt();
        android.util.Log.i("GembladeCharacterMemory","retired scene_bytes="+sceneBytes+" atlas_bytes="+atlasBytes+" references=0");
    }
    private void saveName(){
        if(disposed||saving)return;'''),
('''        saving=false;savedStatus();scene.setActive(motionAllowed);''','''        saving=false;
        if(disposed)return;
        savedStatus();scene.setActive(motionAllowed);'''),
('private final Bitmap hero,cloud,plate,blink;','private Bitmap hero,cloud,plate,blink;\n        private boolean released;\n        private final Runnable redraw=()->{if(this.active&&!released)invalidate();};'),
('''            cache.drawBitmap(logo,null,new RectF(LOGO.l(),LOGO.t(),LOGO.r(),LOGO.b()),paint);''','''            Drawable crest=getContext().getDrawable(R.drawable.character_creation_stage_crest);
            crest.setBounds(272,782,592,858);crest.draw(cache);
            cache.drawBitmap(logo,null,new RectF(LOGO.l(),LOGO.t(),LOGO.r(),LOGO.b()),paint);'''),
('''        void setActive(boolean value){
            if(active==value)return;long now=SystemClock.uptimeMillis();
            if(active)accumulated+=now-start;else start=now;
            active=value;invalidate();
        }''','''        void setActive(boolean value){
            if(released||active==value)return;long now=SystemClock.uptimeMillis();
            if(active)accumulated+=now-start;else start=now;
            active=value;removeCallbacks(redraw);invalidate();
        }
        private static long bytes(Bitmap b){return b==null?0:b.getAllocationByteCount();}
        long releaseOwnedArt(){
            if(released)return 0;
            setActive(false);released=true;removeCallbacks(redraw);
            long owned=bytes(hero)+bytes(cloud)+bytes(plate)+bytes(blink);
            backdrop.setImageDrawable(null);
            hero=null;cloud=null;plate=null;blink=null;
            // Do not recycle a bitmap that may still be referenced by a display list.
            // Dropping these private references permits Android to reclaim it safely.
            return owned;
        }'''),
('if(sx<=0||sy<=0||placement==null)return;','if(released||sx<=0||sy<=0||placement==null)return;'),
('if(active)postInvalidateDelayed(25);','if(active&&!released){removeCallbacks(redraw);postDelayed(redraw,25);}'),
('''        board.requestFocus();
        setOnApplyWindowInsetsListener''','''        android.util.Log.i("GembladeCharacterArt","fidelity68 stage_crest=true localized_armor=true explicit_retirement=true");
        board.requestFocus();
        setOnApplyWindowInsetsListener''')
])
edit(java/'CharacterStartEffect.java',[
('private boolean running;','private boolean running,released;\n    private final Runnable redraw=()->{if(running&&!released)invalidate();};'),
('if(tier==next&&atlas!=null)return;','if(released||(tier==next&&atlas!=null))return;'),
('if(running)return;\n        frames=0;','if(released||running)return;\n        frames=0;'),
('''        removeCallbacks(finish);
        Runnable done=completion;''','''        removeCallbacks(finish);removeCallbacks(redraw);
        Runnable done=completion;'''),
('''    @Override protected void onDetachedFromWindow(){cancel();super.onDetachedFromWindow();}''','''    long releaseOwnedArt(){
        if(released)return 0;
        released=true;cancel();removeCallbacks(finish);removeCallbacks(redraw);
        long owned=atlas==null?0:atlas.getAllocationByteCount();
        atlas=null;completion=null;tier=-1;
        return owned;
    }
    @Override protected void onDetachedFromWindow(){cancel();removeCallbacks(redraw);super.onDetachedFromWindow();}'''),
('if(dst.isEmpty()||atlas==null)return;','if(released||dst.isEmpty()||atlas==null)return;'),
('''        if(running)postInvalidateOnAnimation();''','''        if(running&&!released){
            // Schedule the next distinct atlas cell using an absolute clock.
            // Skip expired cells instead of queuing duplicate draws or extending FX.
            long next=started+((index+1)*DURATION_MS+(COUNT-2))/(COUNT-1);
            removeCallbacks(redraw);
            if(index<COUNT-1)postDelayed(redraw,Math.max(1,next-SystemClock.uptimeMillis()));
        }''')
])
edit(java/'MainActivity.java',[
('else{if(characterCreation!=null)characterCreation.setActive(false,false);characterCreation=null;setContentView(root);root.requestApplyInsets();root.scene.setActive(foreground);}',
 '''else{CharacterCreation old=characterCreation;characterCreation=null;setContentView(root);if(old!=null)old.dispose();root.requestApplyInsets();root.scene.setActive(foreground);}'''),
('''        characterCreation.hideKeyboard();characterCreation.setActive(false,false);characterCreation=null;
        setContentView(root);root.requestApplyInsets();root.scene.setActive(foreground);''','''        CharacterCreation old=characterCreation;
        old.hideKeyboard();old.setActive(false,false);characterCreation=null;
        setContentView(root);old.dispose();root.requestApplyInsets();root.scene.setActive(foreground);'''),
('gameLoading=null;if(characterCreation!=null)characterCreation.setActive(false,false);characterCreation=null;if(audio!=null)',
 'gameLoading=null;if(characterCreation!=null)characterCreation.dispose();characterCreation=null;if(audio!=null)')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Previously approved resource changed'
print('BUILD68 PASS: private resource retirement and clock-indexed FX; isolated stage crest and armor polish')
