"""Restore the exposed original lower blade and install persisted replacement diagnostics."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np, sys, json, shutil, hashlib
root=Path(sys.argv[1]);assets=root/'app/src/main/assets'
path=assets/'starter_draft97/items/cloth_weapon.webp'
ref=np.array(Image.open(assets/'weapon_rig/cloth_exact.webp').convert('RGBA'))
old=np.array(Image.open(path).convert('RGBA'));assert old.shape==ref.shape==(498,482,4)
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file() and p!=path}
# Below the trailing cape, left of the feet, only the original isolated blade is present.
# Restore the complete metal/edge alpha, including blue highlights removed by Build100.
y,x=np.indices(old.shape[:2]); area=(y>=370)&(x<190)
r,g,b=ref[:,:,:3].astype(np.int16).transpose(2,0,1)
assert not ((b>r+55)&(ref[:,:,3]>20)&area).any()
new=old.copy();new[area]=ref[area]
restored=int(((old[:,:,3]<20)&(new[:,:,3]>20)).sum())
assert restored>500 and np.array_equal(new[~area],old[~area])
Image.fromarray(new,'RGBA').save(path,'WEBP',lossless=True)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
sheet=Image.new('RGB',(960,530),'#59616b');d=ImageDraw.Draw(sheet)
for i,(label,data) in enumerate([('Before - cut blade',old),('After - original lower blade restored',new)]):
    tile=Image.fromarray(data,'RGBA');sheet.paste(tile,(480*i,25),tile);d.text((480*i+8,6),label,fill='white')
sheet.save(dest/'blade-restoration.png')
(dest/'manifest.json').write_text(json.dumps({'restored_visible_pixels':restored,'protected_hashes_unchanged':True,'release_ready':False,'scope':'lower blade only; hand grip, concealed upper blade and other draft visual defects pending'},indent=2))
java=root/'app/src/main/java/com/gemblade/skies'
shutil.copyfile(Path(__file__).resolve().parent/'equipment102/StarterRemovalAudit.java',java/'StarterRemovalAudit.java')
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            StarterDraftRuntimeCheck.run(c);';assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            StarterRemovalAudit.run(c);'),encoding='utf-8')
print('BUILD102 blade restored pixels',restored)
