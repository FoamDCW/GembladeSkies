"""Separate the fairy from the approved original artwork; no screenshot extraction."""
import cv2,numpy as np
from pathlib import Path
from PIL import Image
import sys
root=Path(sys.argv[1])
img=np.asarray(Image.open(root/'title_cast_scene.webp').convert('RGB'))
assert img.shape==(1536,864,3)
# Silhouette coordinates traced on a 3x magnification of original art at (45,445).
poly=[(104,304),(140,283),(180,271),(214,267),(250,272),(295,289),(298,268),(285,245),(292,219),(304,203),(313,229),(329,229),(352,210),(334,175),(343,163),(382,161),(388,131),(404,89),(422,113),(432,132),(456,115),(480,114),(484,130),(472,151),(513,141),(550,144),(535,120),(509,104),(473,96),(438,102),(425,111),(416,102),(433,91),(474,86),(514,92),(546,105),(566,122),(580,145),(608,155),(636,178),(654,196),(671,196),(691,186),(682,202),(668,211),(684,229),(696,246),(713,255),(717,265),(699,267),(686,258),(696,292),(695,316),(681,337),(668,350),(676,366),(691,358),(721,353),(752,355),(788,371),(771,387),(757,408),(735,440),(709,460),(675,475),(662,479),(682,488),(694,497),(690,506),(680,511),(667,520),(647,507),(625,493),(609,499),(623,522),(630,550),(632,581),(616,574),(590,554),(572,548),(563,566),(546,582),(523,580),(510,572),(492,589),(460,609),(428,632),(405,647),(397,666),(384,673),(374,666),(370,653),(377,632),(391,614),(405,589),(416,566),(399,564),(387,581),(370,591),(362,584),(361,569),(372,550),(386,534),(367,533),(350,523),(328,523),(305,517),(266,518),(230,514),(203,516),(216,496),(237,474),(262,456),(285,444),(270,435),(245,426),(216,407),(192,385),(174,364),(154,341),(130,319)]
mask=np.zeros(img.shape[:2],np.uint8)
pts=np.array([(round((x/3+45)*16),round((y/3+445)*16)) for x,y in poly],np.int32)
cv2.fillPoly(mask,[pts],255,lineType=cv2.LINE_AA,shift=4)
alpha=cv2.GaussianBlur(mask,(3,3),.55)
repair=cv2.dilate((alpha>0).astype(np.uint8)*255,np.ones((3,3),np.uint8),iterations=1)
x,y,r,b=65,465,315,680
local=img[y:b,x:r].copy()
a=alpha[y:b,x:r]
m=repair[y:b,x:r]
assert np.count_nonzero(a)==np.count_nonzero(alpha), 'Silhouette exceeds fairy bounds'
assert not (m[0].any() or m[-1].any() or m[:,0].any() or m[:,-1].any()), 'Repair touches patch border'
clean=cv2.inpaint(local,m,4,cv2.INPAINT_TELEA)
assert np.array_equal(clean[m==0],local[m==0]), 'Background modified outside repair mask'
sprite=Image.fromarray(np.dstack((local,a)))
plate=Image.fromarray(clean)
sprite.save(root/'title_fairy_sprite.png')
plate.save(root/'title_fairy_clean.png')
# Verify actual raster compositing at two opposite bob positions; all pixels outside
# the static repair and the shifted sprite coverage must match the original art.
for dy in (-4,0,4):
    base=Image.fromarray(img.copy())
    base.paste(plate,(x,y));base.paste(sprite,(x,y+dy),sprite)
    changed=np.any(np.asarray(base)!=img,axis=2)
    allowed=np.zeros_like(mask,dtype=bool)
    allowed[y:b,x:r]=m>0
    allowed[y+dy:b+dy,x:r]|=a>0
    assert not np.any(changed&~allowed), 'Unexpected background motion'
print('FAIRY_LAYER PASS: stationary clean plate, alpha silhouette and three composite positions')
