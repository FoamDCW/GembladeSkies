"""Build 81: use the exact user-supplied Tier 01 Cloth Set (Beginner).
Only Character Creation appearance changes; no inventory or Home implementation."""
from pathlib import Path
import hashlib,json,shutil,sys
from PIL import Image
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
source=Path(__file__).resolve().parent/'character81'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
specs=[
 ('character81_beginner_hero.webp',(482,498),'8b7dcaf27af3c350c85c52cf7f6a9c799015cf1f271e77b36ffeb1ebd4350d82'),
 ('character81_beginner_blink.webp',(90,44),'6132616d3fe33f7dc4b07c37ce09f733e8e08451888d52ec4460d19a798d1985')
]
manifest=[]
for name,size,sha in specs:
    p=source/name
    assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==sha,name
    with Image.open(p) as im:
        assert im.size==size and im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),name
        if name.endswith('hero.webp'):
            assert im.getchannel('A').point(lambda v:255 if v>128 else 0).getbbox()==(61,8,420,489)
    dst=art/name;assert not dst.exists();shutil.copyfile(p,dst)
    manifest.append({'asset':name,'size':list(size),'sha256':sha})
(root/'CHARACTER81_ASSET_MANIFEST.json').write_text(json.dumps({
 'assets':manifest,'source_image':'1000037300.png, user approved Tier 01 Cloth Set',
 'source_image_sha256':'6110f987ebd43c7738bf271b2c6a0a6245911b3d8002cf4bbb109242f1a07ff2',
 'tier':1,'set_id':'cloth','rarity':'Beginner','appearance':'beginner_cloth',
 'processing':'crop transparent margin, clear negligible alpha, uniformly resize; aligned manual blink overlay',
 'equipment':['plain_iron_sword','blue_cloth_tunic','brown_leather_shoulder','plain_blue_cape','brown_trousers','brown_leather_gloves','brown_leather_boots','belt_and_pouch'],
 'head_ornament':None,'gems':[],'equipment_aura':False,
 'rendering':'fixed composite character sprite; no equipment inventory implemented'
},indent=2),encoding='utf-8')
edit(java/'CharacterReferenceLayout.java',[
 ('return new HeroPlacement(432f-w*320f/482f,769f-h*489f/498f,w,h);',
  'return new HeroPlacement(432f-w*313f/482f,769f-h*488f/498f,w,h);')
])
edit(java/'CharacterCreation.java',[
 ('R.drawable.character80_starter_hero,o','R.drawable.character81_beginner_hero,o'),
 ('R.drawable.character80_starter_blink,o','R.drawable.character81_beginner_blink,o'),
 ('capeWeight[k]=Math.max(0,1-Math.abs(u-.22f)/.11f)*Math.max(0,1-Math.abs(v-.55f)/.10f);',
  'capeWeight[k]=Math.max(0,1-Math.abs(u-.22f)/.10f)*Math.max(0,1-Math.abs(v-.54f)/.09f);'),
 ('c.translate(heroX+heroW*320f/482f,769);c.scale(heroW*.25f,12f);',
  'c.translate(heroX+heroW*313f/482f,769);c.scale(heroW*.25f,12f);'),
 ('blinkTarget.set(heroX+heroW*290/482f,heroY+heroH*99/498f,\n                    heroX+heroW*380/482f,heroY+heroH*143/498f);',
  'blinkTarget.set(heroX+heroW*278/482f,heroY+heroH*100/498f,\n                    heroX+heroW*368/482f,heroY+heroH*144/498f);'),
 ('fidelity80 starter_reference=true user_art=true hero=482x498 blink=90x44 boot_anchor=489 cape=left',
  'fidelity81 beginner_cloth=true tier=1 user_art=true hero=482x498 blink=90x44 boot_anchor=488 cape=left')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Existing resource changed'
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==2
print('BUILD81 PASS: verified user-supplied Beginner Cloth Set, original resources protected')
