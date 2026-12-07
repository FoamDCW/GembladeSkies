from pathlib import Path
import sys
import cv2
import numpy as np
from PIL import Image
root=Path(sys.argv[1]); path=root/'title_cast_scene.webp'
original=np.array(Image.open(path).convert('RGB'))
assert original.shape==(1536,864,3)
# Correct truncated upper arc without touching the cast or any lower artwork.
y,x=np.mgrid[:270,:864].astype(np.float32)
# Source ellipse fitted to the observed ridge in the approved clean plate.
old=np.abs(np.sqrt(((x-430.36)/194.44)**2+((y-269.55)/285.75)**2)-1)*195
mask=((old<24)&(y<248)&(x>240)&(x<635))|((((x-297)/37)**2+((y-65)/37)**2)<1)
mask=(mask*255).astype('uint8')
plate=cv2.inpaint(original[:270],mask,7,cv2.INPAINT_TELEA).astype(np.float32)
# Reference-like arc apex 16px below top, centered on logo.
d=np.abs(np.sqrt(((x-432)/199)**2+((y-211)/195)**2)-1)*195
fade=np.clip((211-y)/52,0,1)
core=np.exp(-.5*(d/1.25)**2)*fade
halo=np.exp(-.5*(d/5.5)**2)*fade
bloom=np.exp(-.5*(d/11)**2)*fade
for alpha,col in [(bloom*.12,[39,112,255]),(halo*.53,[71,193,255]),(core*.98,[213,255,255])]:
 plate=plate*(1-alpha[...,None])+np.array(col)*alpha[...,None]
fx,fy=291,73
dx=x-fx;dy=y-fy
for alpha,col in [(np.exp(-(dx*dx+dy*dy)/180)*.77,[255,151,239]),(np.exp(-(dx*dx+dy*dy)/19)*.95,[255,255,241]),(np.exp(-((dx+dy)*.707)**2/3-((dx-dy)*.707)**2/300)*.78,[255,227,250])]:
 plate=plate*(1-alpha[...,None])+np.array(col)*alpha[...,None]
corrected=original.copy(); corrected[:270]=np.clip(plate,0,255).astype('uint8')
assert np.array_equal(corrected[270:],original[270:])
Image.fromarray(corrected).save(path,lossless=True,method=6)
assert np.array_equal(np.array(Image.open(path).convert('RGB')),corrected)
# Separate cast-free landscape from already approved art; no text or progress baked in.
H,W=1536,864
cloud=cv2.resize(corrected[183:407,120:720],(W,470),interpolation=cv2.INTER_CUBIC)
cloud2=cv2.resize(corrected[183:407,120:720][:,::-1],(W,470),interpolation=cv2.INTER_CUBIC)
scene=np.empty_like(original)
scene[:470]=cloud
scene[350:820]=cloud2
scene[700:1170]=cloud
scene[1050:1520]=cloud2
scene[1520:]=cloud2[-1]
for start,base,over in [(350,cloud,cloud2),(700,cloud2,cloud),(1050,cloud,cloud2)]:
 for j in range(120):
  a=j/119; a=a*a*(3-2*a);scene[start+j]=np.round(base[350+j]*(1-a)+over[j]*a).astype(np.uint8)
Y,X=np.mgrid[:H,:W].astype(np.float32)
sy=np.where(Y<240,Y,240+(Y-240)/1.27).astype(np.float32)
upper=cv2.remap(corrected,X,sy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
base=np.clip((415-sy)/55,0,1)
left=np.clip((99-X)/35,0,1)*np.clip((610-sy)/95,0,1)
right=np.clip((X-718)/55,0,1)*np.clip((655-sy)/90,0,1)
weight=np.maximum(base,np.maximum(left,right));weight=weight*weight*(3-2*weight)
scene=np.round(scene*(1-weight[...,None])+upper*weight[...,None]).astype(np.uint8)
env=np.array(Image.open(root/'sky_environment.webp').convert('RGB'))
def island(src_poly,source_box,target_box):
 l,t,r,b=source_box;crop=env[t:b,l:r];m=np.zeros(crop.shape[:2],np.uint8)
 cv2.fillPoly(m,[np.array([(x-l,y-t) for x,y in src_poly],np.int32)],255)
 m=cv2.GaussianBlur(m,(5,5),.9)
 x,y,w,h=target_box
 rgb=cv2.resize(crop,(w,h),interpolation=cv2.INTER_AREA);a=cv2.resize(m,(w,h)).astype(float)[...,None]/255
 scene[y:y+h,x:x+w]=np.round(scene[y:y+h,x:x+w]*(1-a)+rgb*a).astype(np.uint8)
poly=[(112,341),(130,324),(146,320),(155,308),(166,306),(176,286),(186,307),(193,305),(208,320),(234,321),(252,341),(241,354),(216,365),(200,385),(197,426),(190,455),(184,422),(180,394),(165,374),(145,362),(127,352)]
island(poly,(105,280,258,460),(263,475,119,139))
island(poly,(105,280,258,460),(639,734,155,182))
front=cv2.resize(corrected[1250:],(W,370),interpolation=cv2.INTER_CUBIC)
for j in range(1166,H):
 k=j-1166;a=np.clip(k/140,0,1);a=a*a*(3-2*a)
 scene[j]=np.round(scene[j]*(1-a)+front[k]*a).astype(np.uint8)
Image.fromarray(scene).save(root/'game_loading_sky.webp',quality=93,method=6)
assert Image.open(root/'game_loading_sky.webp').size==(864,1536)
print('LOADING_SCENES PASS: corrected upper arc; all pixels below y270 unchanged; 864x1536 separate game loading sky')
