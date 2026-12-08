"""Build 80: use the exact user-supplied starter costume artwork, not a redesign."""
from pathlib import Path
import hashlib,json,shutil,sys
from PIL import Image
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
source=Path(__file__).resolve().parent/'character80'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
specs=[
    ('character80_starter_hero.webp',(482,498),'e4fa1e421afe320c088b0fc89586939084b9bfe85829e1a27d2336632964e49e'),
    ('character80_starter_blink.webp',(90,44),'88d8a27efefed0ef607720aac974e16efb585d9148456e9d0fe4e92899fd58b2')
]
manifest=[]
for name,size,sha in specs:
    p=source/name
    assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==sha,name
    with Image.open(p) as im:
        assert im.size==size and im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),name
        if name.endswith('hero.webp'):
            assert im.getchannel('A').point(lambda v:255 if v>128 else 0).getbbox()==(54,7,426,490)
    dst=art/name;assert not dst.exists();shutil.copyfile(p,dst)
    manifest.append({'asset':name,'size':list(size),'sha256':sha})
(root/'CHARACTER80_ASSET_MANIFEST.json').write_text(json.dumps({
    'assets':manifest,'source_image_sha256':'b8e7001a7c515eb0a585824b734e6cd2ab420224aaed80702673b27710172331',
    'source_image':'1000037294.png, user approved','appearance':'starter_reference_v2',
    'processing':'uniform crop/resize and negligible-alpha cleanup; separate manually aligned eyelid overlay',
    'equipment':['blue_cloth_brown_leather_armor_metal_trim','blue_cape_gold_trim','iron_sword_blue_crystal','brown_trousers','leather_gloves','leather_boots_metal_trim','leather_belt_and_pouch','leather_headband_blue_crystal'],
    'equipment_aura':False,'rendering':'fixed composite sprite, not a live inventory or independently swappable gear'
},indent=2),encoding='utf-8')
edit(java/'CharacterReferenceLayout.java',[
    ('float w=Math.min(540f,460f*sy/sx);','float w=Math.min(540f,458f*sy/sx);'),
    ('return new HeroPlacement(432f-w*.5f,769f-h*485f/498f,w,h);','return new HeroPlacement(432f-w*320f/482f,769f-h*489f/498f,w,h);')
])
edit(java/'CharacterCreation.java',[
    ('R.drawable.character79_starter_hero,o','R.drawable.character80_starter_hero,o'),
    ('R.drawable.character79_starter_blink,o','R.drawable.character80_starter_blink,o'),
    ('capeWeight[k]=Math.max(0,1-Math.abs(u-.85f)/.13f)*Math.max(0,1-Math.abs(v-.64f)/.14f);','capeWeight[k]=Math.max(0,1-Math.abs(u-.22f)/.11f)*Math.max(0,1-Math.abs(v-.55f)/.10f);'),
    ('c.translate(heroX+heroW*.50f,769);c.scale(heroW*.25f,12f);','c.translate(heroX+heroW*320f/482f,769);c.scale(heroW*.25f,12f);'),
    ('blinkTarget.set(heroX+heroW*200/482f,heroY+heroH*91/498f,\n                    heroX+heroW*290/482f,heroY+heroH*135/498f);',
     'blinkTarget.set(heroX+heroW*290/482f,heroY+heroH*99/498f,\n                    heroX+heroW*380/482f,heroY+heroH*143/498f);'),
    ('fidelity79 starter_set=true standalone_hero=true hero=482x498 blink=90x44 boot_anchor=485 cape=right',
     'fidelity80 starter_reference=true user_art=true hero=482x498 blink=90x44 boot_anchor=489 cape=left')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Existing asset changed'
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==2
print('BUILD80 PASS: exact supplied starter artwork normalized uniformly; verified binary hashes and original resources')
