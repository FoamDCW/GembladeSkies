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
# Use the exact user-uploaded WebP bytes. No reconstruction, resize or recompression.
import hashlib
import shutil
target=root/'game_loading_sky.webp'
source=Path(sys.argv[2]) if len(sys.argv)>2 else target
expected='938dc9ecea87a351839b74d28b2211c631180674a16fd6c2e6df4f6534a06b7e'
assert hashlib.sha256(source.read_bytes()).hexdigest()==expected,'User scene source digest mismatch'
with Image.open(source) as im:
 assert im.format=='WEBP' and im.size==(702,1536),'Unexpected game loading image format/dimensions'
if source.resolve()!=target.resolve():shutil.copyfile(source,target)
assert hashlib.sha256(target.read_bytes()).hexdigest()==expected
print('LOADING_SCENES PASS: title arc unchanged below y270; original user Game Loading image exact SHA256, 702x1536')
