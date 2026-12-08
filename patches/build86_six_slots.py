"""Build 86: exactly six equipment slots; safe migration of existing v1 profiles."""
from pathlib import Path
import hashlib,json,shutil,sys
root=Path(sys.argv[1]);base=Path(__file__).resolve().parent/'equipment86'
java=root/'app/src/main/java/com/gemblade/skies';res=root/'app/src/main/res';assets=root/'app/src/main/assets'
catalog=assets/'equipment/catalog.json'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (res,assets) for p in d.rglob('*') if p.is_file() and p!=catalog}
slots=['weapon','armor','headgear','cape','gloves','boots']
data=json.loads(catalog.read_text(encoding='utf-8'))
assert data.pop('accessory_items')==[]
assert len(data['items'])==40 and {i['slot'] for i in data['items']}==set(slots)
data['version']=2;data['slots']=slots
catalog.write_text(json.dumps(data,indent=2),encoding='utf-8')
for name in ('EquipmentCatalog.java','EquipmentStore.java','EquipmentRuntimeCheck.java'):
    shutil.copyfile(base/name,java/name)
assert 'ACCESSORY' not in (java/'EquipmentCatalog.java').read_text(encoding='utf-8')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
print('BUILD86 PASS: six slots, 40 unchanged items, versioned migration, no changes to approved artwork')
