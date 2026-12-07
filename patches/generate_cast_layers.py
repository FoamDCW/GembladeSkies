"""Build alpha-isolated hero/dragon moving regions from the original title artwork."""
from pathlib import Path
import sys
import cv2
import numpy as np
from PIL import Image

root=Path(sys.argv[1])
img=np.asarray(Image.open(root/'title_cast_scene.webp').convert('RGB'))
assert img.shape==(1536,864,3)
# Same fixed-boundary regions as CastMotion.PATCHES, excluding the already isolated fairy.
# Coordinates below are in the original cast image with 390 removed from Y.
# Conservative traced silhouettes avoid background between hair tips and wing membranes.
regions={
 1:((315,415,490,563),[(390,45),(416,44),(441,49),(459,60),(475,67),(488,84),(508,101),(518,118),(502,112),(512,134),(504,159),(492,181),(467,201),(367,207),(346,193),(336,175),(317,179),(340,155),(320,157),(300,147),(322,143),(340,131),(310,132),(297,118),(320,120),(341,107),(350,95),(330,96),(349,82),(353,73),(345,61),(366,69),(391,63),(409,58),(380,51)]),
 2:((75,665,310,837),[(328,235),(361,240),(351,287),(331,336),(311,360),(309,421),(284,443),(257,439),(232,435),(208,431),(193,419),(181,406),(179,398),(192,399),(202,394),(203,386),(198,379),(187,373),(174,369),(160,369),(143,373),(129,382),(115,395),(105,410),(96,432),(93,438),(88,424),(86,400),(90,377),(97,357),(111,334),(132,316),(155,307),(184,302),(209,293),(232,283),(250,267),(267,253),(288,243)]),
 3:((350,578,502,676),[(347,184),(409,177),(451,187),(478,199),(492,223),(504,254),(510,292),(488,308),(346,308),(324,265),(328,218)]),
 4:((530,610,684,758),[(539,234),(562,234),(588,239),(616,247),(641,259),(660,277),(677,294),(691,310),(712,322),(706,352),(697,373),(675,376),(666,373),(654,361),(645,358),(635,358),(621,363),(620,372),(625,353),(619,348),(612,344),(602,342),(591,344),(575,352),(581,343),(589,331),(591,320),(589,311),(580,304),(569,301),(557,299),(542,299),(552,290),(561,278),(563,264),(559,252),(552,242)]),
 5:((565,758,670,817),[(614,369),(605,370),(596,376),(589,385),(583,396),(577,408),(578,421),(585,432),(600,439),(626,444),(651,440),(673,430),(688,414),(695,390),(683,379),(671,391),(659,402),(644,410),(629,417),(615,416),(605,407),(599,398),(600,389),(606,380)]),
 6:((684,737,765,816),[(697,351),(716,349),(741,359),(764,377),(777,397),(794,420),(785,432),(751,429),(718,437),(686,435),(670,427),(670,409),(680,388)])
}

def make_layers(kind,box,poly):
    x,y,r,b=box
    pts=np.array([(xx*16,(yy+390)*16) for xx,yy in poly],np.int32)
    mask=np.zeros(img.shape[:2],np.uint8)
    cv2.fillPoly(mask,[pts],255,lineType=cv2.LINE_AA,shift=4)
    mask=cv2.erode(mask,np.ones((3,3),np.uint8),iterations=1)
    alpha=cv2.GaussianBlur(mask,(3,3),.45)[y:b,x:r].copy()
    local=img[y:b,x:r].copy()
    assert alpha.max()==255, 'Empty or unexpected mask'
    assert np.count_nonzero(alpha)>0
    repair=cv2.dilate((alpha>0).astype(np.uint8)*255,np.ones((3,3),np.uint8))
    pad=12; padded=img[y-pad:b+pad,x-pad:r+pad].copy()
    m=np.zeros(padded.shape[:2],np.uint8);m[pad:pad+b-y,pad:pad+r-x]=repair
    clean=cv2.inpaint(padded,m,4,cv2.INPAINT_TELEA)[pad:pad+b-y,pad:pad+r-x]
    assert np.array_equal(clean[repair==0],local[repair==0])
    sprite=Image.fromarray(np.dstack((local,alpha)))
    plate=Image.fromarray(np.dstack((clean,repair)))
    sprite.save(root/f'title_cast_{kind}_sprite.png')
    plate.save(root/f'title_cast_{kind}_clean.png')
    original=Image.fromarray(local)
    for dx,dy in ((0,0),(-2,-3),(2,3)):
        base=original.copy();base.paste(plate,(0,0),plate);base.paste(sprite,(dx,dy),sprite)
        changed=np.any(np.asarray(base)!=local,axis=2)
        moved=Image.new('L',sprite.size);moved.paste(Image.fromarray(alpha),(dx,dy))
        allowed=(repair>0)|(np.asarray(moved)>0)
        assert not np.any(changed&~allowed), 'Unexpected motion outside silhouette'
        if dx==dy==0:assert np.array_equal(np.asarray(base)[alpha==255],local[alpha==255])
    return alpha

if __name__=='__main__':
    for kind,(box,poly) in regions.items():make_layers(kind,box,poly)
    print('CAST_LAYER PASS: six alpha-isolated hero/dragon motion regions, stationary repair plates and three raster composite positions per region')
