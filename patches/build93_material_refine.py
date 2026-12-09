"""Build 93: mask the residual Beginner textile/leather; preserve original geometry."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, sys, hashlib, shutil, json
root=Path(sys.argv[1]); assets=root/'app/src/main/assets'; java=root/'app/src/main/java/com/gemblade/skies'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for p in d.rglob('*') if p.is_file()}
dest=assets/'material_rig';dest.mkdir(exist_ok=False)
ref=np.asarray(Image.open(assets/'weapon_rig/cloth_exact.webp').convert('RGBA')).astype(np.int16)
W,H=482,498
assert ref.shape==(H,W,4)
polys=[[(255,322),(274,316),(298,325),(311,324),(309,342),(298,366),(298,377),(281,382),(250,374),(241,367),(241,352),(251,339)],[(323,305),(343,305),(352,324),(376,324),(380,339),(388,350),(383,365),(374,376),(328,379),(321,368),(324,347),(320,328)],[(205,274),(216,276),(221,286),(217,296),(215,305),(210,310),(202,307),(195,299),(197,290)],[(387,282),(400,280),(409,286),(417,298),(410,310),(399,319),(389,313),(385,302)]]
regions=[]
for name,ps in [('textile',polys[:2]),('leather',polys[2:])]:
    mask=Image.new('L',(W,H));d=ImageDraw.Draw(mask)
    for p in ps:d.polygon(p,fill=255)
    m=np.asarray(mask.filter(ImageFilter.GaussianBlur(.8))).copy()
    r,g,b,a=ref.transpose(2,0,1);eligible=(a>=240)&(r>=g+3)&(g>=b-2)&(r-b>=7)&(r<185)
    m[~eligible]=0;regions.append(m)
    Image.fromarray(m).convert('RGB').save(dest/(name+'.png'))
assert [(m>0).sum() for m in regions]==[6571,1655]
assert not ((regions[0]>0)&(regions[1]>0)).any()
(dest/'manifest.json').write_text(json.dumps({'source':'approved Beginner original; mask only residual material pixels matching the reference','canvas':[W,H],'textile_pixels':6571,'leather_pixels':1655,'palette':'art-directed material hues based on existing set colors; not new equipment designs'},indent=2),encoding='utf-8')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
if len(sys.argv)>2 and sys.argv[2]=='--local-assets-only':
    print('BUILD93 LOCAL PASS masks=2 source unchanged');sys.exit(0)
shutil.copyfile(Path(__file__).resolve().parent/'equipment93/HeroMaterialRenderer.java',java/'HeroMaterialRenderer.java')
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8');anchor='            FullOutfitRuntimeCheck.run(c);';assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            HeroMaterialRenderer.runDebugCheck(c);'),encoding='utf-8')
print('BUILD93 PASS: two protected material masks; original assets unchanged')
