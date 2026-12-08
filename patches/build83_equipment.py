"""Build 83: committed inventory icons, catalog, and persisted Beginner equipment."""
from pathlib import Path
import hashlib,shutil,json,sys
from PIL import Image
root=Path(sys.argv[1]);base=Path(__file__).resolve().parent/'equipment83'
java=root/'app/src/main/java/com/gemblade/skies'
res=root/'app/src/main/res'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
expected={"cloth_armor":"41a236e45706482b817b58f6dfd6241c8f437e67","cloth_boots":"a4773dca6b99c4ad97e7441be994dc729b96698d","cloth_cape":"2c26eb0ee6c1598d4f2e058c3c36931336a5bb51","cloth_gloves":"c41ce3bc9877a1a31a76560fda9fb581cc548bb5","cloth_weapon":"8da28cc914268ba960176159ff1bdf53f2eada57","crystal_knight_armor":"a2f653e2e097b2b09131c076e11635212152e446","crystal_knight_boots":"bf8722d7fe224dc6688310bd06c8b2869ab3abe4","crystal_knight_cape":"36762e798e671956e7b29cdcc51f74b5cf06f40b","crystal_knight_gloves":"866d4cae467e06ff23a6211b2e6fa5c365ab84ed","crystal_knight_headgear":"d87c775a9be03726238a252e7bcb96df8db990ea","crystal_knight_weapon":"216a28217f2fd799f9f820bbd4ecca97850622e9","dragon_armor":"37707f5ccf12bc347d20ccbf0f23dbe0e8e9738d","dragon_boots":"4c3309e3e6733e0472fc1c85fb5b18913a6187c5","dragon_cape":"d8c35c53ab6575921a860de9d40ed00a6780798a","dragon_gloves":"5d3fc97fc103ff26db8fbace1b0ef42d118827e4","dragon_headgear":"e878c135e885087fe9ce4b01a0017aff92e7c91a","dragon_weapon":"887c90d4bc06fa60c5297480f836a74186f2ca78","iron_armor":"896394d30570be7dd2872b338791eca74d15019a","iron_boots":"05fa0941c066eff2419b17a1fe1a2a9b16f908d4","iron_cape":"e18412dccd0c72d61f542f2372c48296204da6f0","iron_gloves":"6a598b84a30efd38802eba4ccf13138886507d6d","iron_headgear":"b35d8189513cf4155db933f7ab12423c65749d83","iron_weapon":"a0da8aeaace98d50ccc77ea0b469c25992c72936","leather_armor":"49ac22440c585a259dafb04e644a2821d6d1a526","leather_boots":"2d11bfab2e86b9aaa695805a5f0ff7fe118cb136","leather_cape":"b2343e375a946b65d02cf6dcd57263ab8c944c98","leather_gloves":"e09f9f339caaa6093c716f1170c54588eb4a7e5b","leather_weapon":"7e255d646c28ab021ece9603e682aeb6d7fb6194","mithril_armor":"1d69e112417086b15d8311706b6322fe22caba9a","mithril_boots":"54d4a5d5a403546c65cbaf04584efe1e4873b8e6","mithril_cape":"b37cba1d384058bc257bfcfa130e167289b7f93f","mithril_gloves":"2d676ce87770b27434c6b339f8e3ba894f713243","mithril_headgear":"3ec728e6a7a99911e3f80425bd17ec2846723178","mithril_weapon":"cf2a1e60d4442bc9aa29697c98b50079298b742f","red_dragon_armor":"e597b84125de5944d56a73eae5ca92e8354c1564","red_dragon_boots":"f71dd2c811d60d9f4c3ee5a58aff496e90c2c642","red_dragon_cape":"4e6718ccc2cada24db10f15e8a46bcb23a0d6cc7","red_dragon_gloves":"48361b742a12ab03b253b3ca202a6e41328ef9b8","red_dragon_headgear":"22c5182245a122e445569cf5555e928cf076dde6","red_dragon_weapon":"ca374697fbaf346821e57f443db32303737db2c0","red_dragon_hero":"a165d45353784f618ff8e955889984b9cca92fb5"}
sets={'cloth':('Beginner',1),'leather':('Common',2),'iron':('Rare',3),'mithril':('Epic',4),'dragon':('Legendary',5),'crystal_knight':('Special',0),'red_dragon':('Special',0)}
dest=root/'app/src/main/assets/equipment';assert not dest.exists();dest.mkdir(parents=True)
items=[];preview=None
for ident,sha in expected.items():
    p=base/(ident+'.webp');data=p.read_bytes()
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha,ident
    with Image.open(p) as im:
        assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),ident
        if ident!='red_dragon_hero':assert im.size==(192,192),ident
    shutil.copyfile(p,dest/p.name)
    if ident=='red_dragon_hero':
        preview={'file':p.name,'source':'latest user Red Dragon hero with revised sword; black matte removed','sha256':hashlib.sha256(data).hexdigest()}
        continue
    set_id,slot=ident.rsplit('_',1)
    assert set_id in sets and slot in {'weapon','armor','headgear','cape','gloves','boots'}
    rarity,tier=sets[set_id]
    items.append({'id':ident,'set':set_id,'slot':slot,'rarity':rarity,'tier':tier or None,'icon':p.name,'sha256':hashlib.sha256(data).hexdigest()})
assert len(items)==40 and preview
assert sum(x['set']=='cloth' for x in items)==5
assert not any(x['set'] in ('cloth','leather') and x['slot']=='headgear' for x in items)
(dest/'catalog.json').write_text(json.dumps({'version':1,'items':items,'red_dragon_preview':preview,'starter_set':'cloth','accessory_items':[],'art_type':'inventory cutouts, not rig layers'},indent=2),encoding='utf-8')
for name in ('EquipmentCatalog.java','EquipmentStore.java'):
    p=java/name;assert not p.exists();shutil.copyfile(base/name,p)
p=java/'CharacterCreation.java';s=p.read_text(encoding='utf-8')
a='''            if(!value.equals(lastSaved)){
                if(!profile.edit().putString("name",value).commit()){status.setTextColor(0xffffb4a4);status.setText("บันทึกไม่สำเร็จ");return;}
                lastSaved=value;
                android.util.Log.i("GembladeCharacter","name_saved; home_locked=true");
            }'''
b='''            if(!value.equals(lastSaved)||!profile.contains(EquipmentStore.KEY)){
                if(!new EquipmentStore(profile).saveCharacterName(value)){status.setTextColor(0xffffb4a4);status.setText("บันทึกไม่สำเร็จ");return;}
                lastSaved=value;
                android.util.Log.i("GembladeCharacter","name_saved; home_locked=true");
            }'''
assert s.count(a)==1;s=s.replace(a,b)
p.write_text(s,encoding='utf-8')
p=root/'tools/check-layout.sh'
with p.open('a',encoding='utf-8') as f:
    f.write('\njavac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/EquipmentCatalog.java\njava -cp "$OUT" com.gemblade.skies.EquipmentCatalog\n')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
print('BUILD83 PASS: 40 equipment icons, latest Red Dragon preview, exact Git hashes; catalog and persistence integrated')
