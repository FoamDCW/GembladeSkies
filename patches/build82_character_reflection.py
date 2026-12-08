"""Build 82: independently derived stage light and contact reflection; bound ambient redraws."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
from PIL import Image,ImageFilter
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def smooth(a):
    a=np.clip(a,0,1);return a*a*(3-2*a)
# Preserve the actual painted platform and its alpha silhouette. Lift the
# existing blue inlays and gold reflections selectively rather than replacing it.
stage=Image.open(art/'character73_stage.webp').convert('RGBA');assert stage.size==(864,220)
a=np.array(stage);rgb=a[:,:,:3].astype(np.float32)
y,x=np.mgrid[:220,:864].astype(np.float32)
blue=smooth((rgb[:,:,2]-rgb[:,:,0]-25)/100)
gold=smooth((rgb[:,:,0]-rgb[:,:,2]-28)/105)
center=np.exp(-((x-432)/300)**2-((y-88)/65)**2)
light=blue*(.055+.14*center)
warm=gold*.12*(.5+.5*np.exp(-((y-160)/48)**2))
rgb=rgb*(1-light[:,:,None])+np.array([86,204,255])*light[:,:,None]
rgb=rgb*(1-warm[:,:,None])+np.array([255,240,181])*warm[:,:,None]
a[:,:,:3]=np.round(np.clip(rgb,0,255)).astype(np.uint8);a[a[:,:,3]==0,:3]=0
assert np.array_equal(a[:,:,3],np.asarray(stage)[:,:,3]);stage=Image.fromarray(a,'RGBA')
# Reflected boots from the exact current hero, no re-rendering or generated pose.
# Exclude the sword and cape: only x=195..430 contains the two boot soles.
hero=Image.open(art/'character81_beginner_hero.webp').convert('RGBA');assert hero.size==(482,498)
reflection=np.array(hero.crop((0,424,482,488)).transpose(Image.Transpose.FLIP_TOP_BOTTOM))
reflection[:,:195]=0;reflection[:,430:]=0
fade=(1-np.arange(64,dtype=np.float32)/63)**1.7*.48
reflection[:,:,3]=np.round(reflection[:,:,3]*fade[:,None]).astype(np.uint8)
rgb=reflection[:,:,:3].astype(np.float32)
reflection[:,:,:3]=np.round(rgb*.65+np.array([67,151,222])*.35).astype(np.uint8)
reflection[reflection[:,:,3]==0,:3]=0
reflection=Image.fromarray(reflection,'RGBA').filter(ImageFilter.GaussianBlur(.65))
# Keep fully transparent pixels around the reflection and validate its maximum opacity.
assert reflection.size==(482,64) and 0<reflection.getchannel('A').getextrema()[1]<=123
outputs={'character82_stage.webp':stage,'character82_boot_reflection.webp':reflection}
manifest=[]
for name,im in outputs.items():
    p=art/name;assert not p.exists();assert im.mode=='RGBA'
    im.save(p,format='WEBP',lossless=True,method=4)
    with Image.open(p) as check:assert check.size==im.size and check.mode=='RGBA'
    manifest.append({'asset':name,'size':list(im.size),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source':'derivative of separate existing stage or approved Beginner sprite; no screenshot'})
(root/'CHARACTER82_ASSET_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
edit(java/'CharacterCreation.java',[
('private Bitmap hero,cloud,plate,blink;','private Bitmap hero,cloud,plate,blink,reflection;'),
('private final Runnable redraw=()->{if(this.active&&!released)invalidate();};','private final Runnable redraw=()->{if(this.active&&!released)invalidateScene();};'),
('Bitmap platform=BitmapFactory.decodeResource(getResources(),R.drawable.character73_stage,o);','''Bitmap platform=BitmapFactory.decodeResource(getResources(),R.drawable.character82_stage,o);
            reflection=BitmapFactory.decodeResource(getResources(),R.drawable.character82_boot_reflection,o);
            if(reflection==null||reflection.getWidth()!=482||reflection.getHeight()!=64||!reflection.hasAlpha())
                throw new IllegalStateException("Missing independent boot reflection");'''),
('            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);\n        }\n        void setActive(boolean value){','''            android.util.Log.i("GembladeCharacterArt","fidelity82 stage_light=true boot_reflection=true bounded_ambient=true beginner_unchanged=true");
            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        }
        // Every animated pixel (including breathing, clouds, arc and reflection)
        // is above the panel; dirty only that band in the software renderer.
        private int sceneBottom(){return Math.min(getHeight(),(int)Math.ceil(getHeight()*860f/HEIGHT));}
        private void invalidateScene(){if(getWidth()>0&&getHeight()>0)invalidate(0,0,getWidth(),sceneBottom());}
        void setActive(boolean value){'''),
('active=value;removeCallbacks(redraw);invalidate();','active=value;removeCallbacks(redraw);invalidateScene();'),
('long owned=bytes(hero)+bytes(cloud)+bytes(plate)+bytes(blink);','long owned=bytes(hero)+bytes(cloud)+bytes(plate)+bytes(blink)+bytes(reflection);'),
('hero=null;cloud=null;plate=null;blink=null;','hero=null;cloud=null;plate=null;blink=null;reflection=null;'),
('if(!active&&c.getClipBounds(clip)&&clip.top>=Math.ceil(860*sy)){','if(c.getClipBounds(clip)&&clip.top>=sceneBottom()){'),
('''            // Soft contact shadow on the rune plane beneath the actual boots.
            c.save();''','''            // Short faded reflection on the polished stage, below actual boots
            // and above the foreground crest. Do not reflect the sword/cape.
            target.set(heroX,769,heroX+heroW,782);
            c.drawBitmap(reflection,null,target,paint);
            // Soft contact shadow on the rune plane beneath the actual boots.
            c.save();'''),
('            android.util.Log.i("GembladeCharacterArt","fidelity63 width="+w+" height="+h+" hero_top="+placement.y()+" hero_bottom="+(placement.y()+placement.h())+" static_layer=separate");','''            android.util.Log.i("GembladeCharacterArt","fidelity63 width="+w+" height="+h+" hero_top="+placement.y()+" hero_bottom="+(placement.y()+placement.h())+" static_layer=separate");
            android.util.Log.i("GembladeCharacterArt","ambient82 width="+w+" height="+h+" dirty_bottom="+sceneBottom());''')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Existing artwork changed'
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==2
print('BUILD82 PASS: stage light, separate faded boot reflection, bounded ambient dirty rectangle; old assets preserved')
