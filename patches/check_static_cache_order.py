"""Prove that the only reordered repair plates cannot obscure preceding moving layers.
Uses actual exported alpha masks, conservative 14px movement and 2px filter margins."""
from pathlib import Path
import sys
import cv2
import numpy as np
from PIL import Image
root=Path(sys.argv[1])
boxes=[(65,465,315,680),(315,415,490,563),(75,665,310,837),(350,578,502,676),(530,610,684,758),(565,758,670,817),(684,737,765,816)]
previous=np.zeros((1536,864),np.uint8)
for kind,(x,y,r,b) in enumerate(boxes):
    def mask(typ):
        name=f'title_fairy_{typ}.png' if kind==0 else f'title_cast_{kind}_{typ}.png'
        a=np.asarray(Image.open(root/name).convert('RGBA'))[:,:,3]
        assert a.shape==(b-y,r-x)
        full=np.zeros_like(previous)
        full[y:b,x:r]=a>0
        return full
    plate=cv2.dilate(mask('clean'),np.ones((5,5),np.uint8))
    if kind in (0,4):
        assert not np.any(plate&previous), f'Unsafe cached plate ordering: {kind}'
    previous|=plate
    previous|=cv2.dilate(mask('sprite'),np.ones((29,29),np.uint8))
print('STATIC_CACHE_ORDER PASS: fairy and dragon-wing plates safely precede earlier sprites; remaining plates preserve original order')
