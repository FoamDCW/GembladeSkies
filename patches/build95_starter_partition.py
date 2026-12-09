"""Build 95: visible starter pixel extraction, NOT a complete detachable rig."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np, hashlib,json,sys,itertools
root=Path(sys.argv[1]); assets=root/'app/src/main/assets'
protected={f:hashlib.sha256(f.read_bytes()).hexdigest() for d in (assets,root/'app/src/main/res') for f in d.rglob('*') if f.is_file()}
src=assets/'weapon_rig/cloth_exact.webp'; im=Image.open(src).convert('RGBA'); a=np.asarray(im); W,H=im.size; assert (W,H)==(482,498)
# Trace visible ownership, not concealed geometry. Priority: later regions win.
regions={
'cape': [[(0,150),(241,150),(273,154),(254,176),(235,195),(225,222),(218,244),(205,253),(198,294),(208,313),(225,329),(258,318),(248,349),(244,375),(0,375)],[(235,174),(248,156),(265,151),(284,150),(298,157),(316,166),(324,168),(334,157),(345,160),(356,173),(358,195),(335,201),(306,197),(283,188),(276,176),(252,173)],[(308,324),(325,323),(325,348),(322,364),(307,363)]],
'body_visible': [[(0,0),(482,0),(482,148),(351,148),(347,155),(334,165),(324,170),(305,162),(284,153),(267,151),(240,152),(0,152)],[(225,233),(233,232),(245,239),(249,246),(235,263),(217,252),(218,244)],[(360,250),(368,245),(379,246),(391,263),(386,275),(376,274),(367,266)]],
'boots': [[(239,374),(252,375),(267,381),(286,382),(289,396),(288,411),(270,416),(266,437),(261,449),(266,489),(204,497),(210,450),(221,429),(233,413),(225,404)],[(330,376),(344,376),(359,381),(375,375),(384,397),(388,406),(382,412),(384,429),(398,446),(421,458),(428,497),(330,497),(333,461),(339,440),(334,418),(322,408)]],
'weapon': [[(71,484),(76,466),(94,434),(130,385),(177,318),(169,313),(170,308),(178,302),(185,303),(194,309),(200,312),(216,296),(224,277),(232,275),(241,280),(244,291),(235,299),(226,307),(215,320),(218,331),(218,341),(210,347),(200,338),(166,387),(124,441),(101,464),(80,481)]],
'gloves': [[(207,250),(218,249),(230,255),(237,264),(231,276),(226,285),(224,296),(220,303),(215,310),(208,316),(201,315),(196,309),(194,302),(197,289),(199,277),(202,267),(203,258)],[(376,268),(388,262),(399,262),(405,272),(405,282),(412,291),(417,303),(413,313),(405,321),(395,321),(386,314),(384,306),(385,298),(380,291),(375,286),(371,279)]]
}
owner=np.zeros((H,W),dtype=np.uint8); names=['armor']+list(regions)
for name,polys in regions.items():
    m=Image.new('1',(W,H));d=ImageDraw.Draw(m)
    for p in polys:d.polygon(p,fill=1)
    owner[np.asarray(m,dtype=bool)]=names.index(name)
# Separate exterior blade below the cape, and hanging blue silhouette from torso.
yy,xx=np.indices((H,W));owner[(yy>=370)&(xx<200)]=names.index('weapon')
r,g,b=a[:,:,:3].astype(np.int16).transpose(2,0,1)
blue=(b>r+15)&(b>g+8)
owner[(owner==0)&blue&(xx<242)&(yy>=152)&(yy<370)]=names.index('cape')
visible=a[:,:,3]>0; owner[~visible]=255
out=assets/'starter_partition95';out.mkdir(exist_ok=False)
recon=np.zeros_like(a);counts={};layers={}
for i,name in enumerate(names):
    mask=owner==i;pix=np.zeros_like(a);pix[mask]=a[mask];assert mask.sum()>100
    f=out/(name+'.png');Image.fromarray(pix).save(f);recon[mask]=pix[mask];counts[name]=int(mask.sum());layers[name]=pix
assert np.array_equal(recon[visible],a[visible]);assert sum(counts.values())==visible.sum()
assert np.array_equal(recon[:,:,3],a[:,:,3]);Image.fromarray(owner,'L').save(out/'ownership.png')
# Test all 32 subsets of five existing starter items, by actually compositing
# only selected ownership layers. No hidden clothing is put back by this test.
slots=[n for n in names if n!='body_visible'];tested=0
for enabled in itertools.product((False,True),repeat=len(slots)):
    selected={'body_visible'}|{n for n,on in zip(slots,enabled) if on}
    result=Image.new('RGBA',(W,H))
    for n in names:
        if n in selected: result.alpha_composite(Image.fromarray(layers[n]))
    pixels=np.asarray(result);keep=np.isin(owner,[names.index(n) for n in selected])
    assert np.array_equal(pixels[keep],a[keep])
    assert not pixels[~keep,3].any()
    tested+=1
assert tested==32
assert all(hashlib.sha256(f.read_bytes()).hexdigest()==v for f,v in protected.items())
(out/'manifest.json').write_text(json.dumps({'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'canvas':[W,H],'visible_pixel_counts':counts,'subset_tests':tested,'classification':'hand-traced visible-pixel ownership; not complete replacement artwork; covered anatomy and hidden cloth remain missing; boundary art requires refinement','release_ready':False},indent=2))
print('BUILD95 STARTER PARTITION PASS',counts,'pixels',int(visible.sum()),'subsets',tested)
if len(sys.argv)>2:
    sheet=Image.new('RGB',(482*4,540*2),'#626a74');d=ImageDraw.Draw(sheet)
    for n,(name,pix) in enumerate([('Original',a)]+list(layers.items())+[('Visible body only (incomplete)',layers['body_visible'])]):
        x=(n%4)*482;y=(n//4)*540;tile=Image.fromarray(pix);sheet.paste(tile,(x,y+25),tile);d.text((x+10,y+7),name,fill='white')
    sheet.resize((1446,810)).save(sys.argv[2])
