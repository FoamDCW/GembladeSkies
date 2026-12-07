"""Precompose two safe static repair plates at native cast resolution (no viewport cache)."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
root=Path(sys.argv[1])
original=Image.open(root/'title_cast_scene.webp').convert('RGBA').crop((0,410,864,935))
band=original.copy()
mask=np.zeros((525,864),bool)
for name,x,y in [('title_fairy_clean.png',65,465),('title_cast_4_clean.png',530,610)]:
    layer=Image.open(root/name).convert('RGBA')
    alpha=np.asarray(layer)[:,:,3]
    band.alpha_composite(layer,(x,y-410))
    mask[y-410:y-410+layer.height,x:x+layer.width]|=alpha>0
changed=np.any(np.asarray(original)!=np.asarray(band),axis=2)
assert changed.any() and not np.any(changed&~mask)
assert np.all(np.asarray(band)[:,:,3]==255)
out=root/'title_cast_native_band.png'
band.convert('RGB').save(out)
decoded=np.asarray(Image.open(out).convert('RGBA'))
assert np.array_equal(decoded,np.asarray(band))
assert decoded.shape==(525,864,4) and decoded.nbytes==1814400
print('NATIVE_BAND PASS: 864x525, 1814400 decoded bytes, lossless roundtrip, unchanged pixels outside stationary plates; changed pixels',int(changed.sum()))
