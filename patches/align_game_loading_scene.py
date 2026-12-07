from pathlib import Path
import sys
import cv2
import numpy as np
from PIL import Image

root=Path(sys.argv[1])
orig=np.array(Image.open(root/'title_cast_scene.webp').convert('RGB'))
clean=np.array(Image.open(root/'game_loading_sky.webp').convert('RGB'))
assert orig.shape==(1536,864,3) and clean.shape==(1536,702,3)
clean=cv2.resize(clean,(864,1536),interpolation=cv2.INTER_CUBIC)
y,x=np.mgrid[:1536,:864].astype(np.float32)
# Fit exposed bridge/waterfall heights and grass ledge to the title scene.
ys=np.interp(y,[0,410,450,520,580,650,710,780,825,860,925,1536],[0,453,497,573,638,701,755,795,812,837,903,1536]).astype(np.float32)
source=cv2.remap(clean,x,ys,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
mask=np.zeros(orig.shape[:2],np.uint8)
# Manually bounded cast silhouettes, including glow, weapons and contact shadows.
polys=[[(68,530),(95,512),(140,506),(150,474),(186,459),(223,471),(262,495),(276,528),(306,545),(312,575),(284,605),(242,622),(218,651),(186,676),(136,690),(117,658),(126,615),(93,584),(68,554)],
[(292,499),(311,470),(341,447),(370,433),(413,427),(452,430),(488,449),(504,477),(515,511),(510,558),(524,596),(548,628),(565,699),(556,733),(526,750),(530,790),(549,824),(575,852),(568,869),(477,872),(451,847),(438,804),(405,801),(383,855),(349,871),(305,874),(302,842),(294,811),(257,815),(219,805),(186,817),(156,838),(125,846),(93,851),(77,819),(78,783),(106,744),(137,716),(159,678),(200,652),(251,624),(306,602),(323,581),(303,555)],
[(153,927),(166,885),(196,825),(222,792),(267,760),(292,733),(338,716),(356,746),(324,786),(280,819),(240,867),(197,909),(169,934)],
[(526,615),(563,609),(608,620),(642,642),(675,649),(690,626),(715,624),(732,643),(754,627),(779,645),(793,662),(812,689),(817,722),(800,753),(791,781),(805,815),(791,833),(757,837),(717,843),(664,845),(621,845),(570,844),(551,821),(553,795),(579,770),(550,749),(530,717),(545,689),(560,664),(542,641)]]
for pts in polys:cv2.fillPoly(mask,[np.array(pts,np.int32)],255)
mask=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(61,61)))
alpha=cv2.GaussianBlur(mask.astype(np.float32)/255,(0,0),14)
alpha=np.clip(alpha*1.25,0,1);alpha[alpha<.002]=0
out=np.rint(orig*(1-alpha[...,None])+source*alpha[...,None]).astype(np.uint8)
assert np.array_equal(out[alpha==0],orig[alpha==0])
assert np.array_equal(out[:350],orig[:350]) and np.array_equal(out[1010:],orig[1010:])
changed=int(np.any(out!=orig,axis=2).sum())
assert 0<changed<orig.shape[0]*orig.shape[1]*.35
# Only the packaged game-loading derivative changes; original reference stays in repository.
path=root/'game_loading_sky.webp'
Image.fromarray(out).save(path,lossless=True,method=6)
assert np.array_equal(np.array(Image.open(path).convert('RGB')),out)
print('SHARED_SCENE PASS: 864x1536 lossless; unchanged outside cast removal region; changed',changed,'of',orig.shape[0]*orig.shape[1],'pixels')
