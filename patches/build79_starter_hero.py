"""Build 79: Character Creation displays the approved starter outfit.
Keep advanced hero art intact. New standalone hero and localized blink are committed binary files."""
from pathlib import Path
import sys,hashlib,shutil,json
from PIL import Image
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
source=Path(__file__).resolve().parent/'character79'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
specs=[
    ('character79_starter_hero.webp',(482,498),'8f7965ba1ef232f7df8fc66ad8937d1620aec44fef3b530286790d0f583ced96'),
    ('character79_starter_blink.webp',(90,44),'90dc608f05a46d826db7942080726bf72af70a38a85b3d8fcf7b42bd8e947727')
]
manifest=[]
for name,size,sha in specs:
    p=source/name
    assert p.is_file(),name
    assert hashlib.sha256(p.read_bytes()).hexdigest()==sha,name
    with Image.open(p) as im:
        assert im.size==size and im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),name
        if name.endswith('hero.webp'):
            assert im.getchannel('A').point(lambda v:255 if v>128 else 0).getbbox()==(39,4,444,485)
    dst=art/name;assert not dst.exists();shutil.copyfile(p,dst)
    manifest.append({'asset':name,'size':list(size),'sha256':sha})
(root/'CHARACTER79_ASSET_MANIFEST.json').write_text(json.dumps({'assets':manifest,'appearance':'starter','equipment':['iron_sword','blue_cloth_brown_leather_armor','plain_blue_cape','dark_cloth_trousers','leather_gloves','brown_leather_boots','leather_belt'],'head_ornament':None,'accessories':[],'gems':[],'equipment_aura':False,'rendering':'standalone character sprite and localized eyelid, not a live equipment inventory or rig'},indent=2),encoding='utf-8')
# New silhouette is centered, not the old left-cape/right-body composition.
# Preserve uniform physical scale, canvas dimensions, and actual boot anchor.
edit(java/'CharacterReferenceLayout.java',[
('return new HeroPlacement(351f-w*.5f,769f-h*486f/498f,w,h);','return new HeroPlacement(432f-w*.5f,769f-h*485f/498f,w,h);')
])
edit(java/'CharacterCreation.java',[
('R.drawable.character74_hero,o','R.drawable.character79_starter_hero,o'),
('R.drawable.character74_blink,o','R.drawable.character79_starter_blink,o'),
('capeWeight[k]=Math.max(0,1-Math.abs(u-.20f)/.13f)*Math.max(0,1-Math.abs(v-.55f)/.13f);','capeWeight[k]=Math.max(0,1-Math.abs(u-.85f)/.13f)*Math.max(0,1-Math.abs(v-.64f)/.14f);'),
('c.translate(heroX+heroW*.69f,769);c.scale(heroW*.28f,12f);','c.translate(heroX+heroW*.50f,769);c.scale(heroW*.25f,12f);'),
('blinkTarget.set(heroX+heroW*300/482f,heroY+heroH*95/498f,\n                    heroX+heroW*390/482f,heroY+heroH*139/498f);',
 'blinkTarget.set(heroX+heroW*200/482f,heroY+heroH*91/498f,\n                    heroX+heroW*290/482f,heroY+heroH*135/498f);'),
('fidelity74 standalone_hero=true hero=482x498 blink=90x44 boot_anchor=486 stage=72,705,792,852',
 'fidelity79 starter_set=true standalone_hero=true hero=482x498 blink=90x44 boot_anchor=485 cape=right')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Existing art changed'
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==2
print('BUILD79 PASS: verified starter sprite and eyelid, retargeted geometry, existing resources preserved')
