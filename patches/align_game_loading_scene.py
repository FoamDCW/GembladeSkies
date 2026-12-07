from pathlib import Path
import sys,cv2,numpy as np
from PIL import Image
root=Path(sys.argv[1]);orig=np.array(Image.open(root/'title_cast_scene.webp').convert('RGB'));clean=np.array(Image.open(root/'game_loading_sky.webp').convert('RGB'))
assert orig.shape==(1536,864,3) and clean.shape==(1536,702,3)
clean=cv2.resize(clean,(864,1536),interpolation=cv2.INTER_CUBIC)
y,x=np.mgrid[:1536,:864].astype(np.float32)
ys=np.interp(y,[0,410,450,520,580,650,710,780,825,860,925,1536],[0,453,497,573,638,701,755,795,812,837,903,1536]).astype(np.float32)
donor=cv2.remap(clean,x,ys,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
# Local registration: align the donor grass edge to visible original ledge, without moving original pixels.
# (x, original edge y, donor edge y) measured on exposed grass near the cast.
anchors=np.array([(0,900,900),(120,870,874),(180,863,866),(260,855,858),(310,855,860),(430,850,856),(560,844,851),(615,829,840),(690,817,829),(750,813,816),(800,828,830),(863,865,865)],np.float32)
delta=np.interp(x,anchors[:,0],anchors[:,2]-anchors[:,1]).astype(np.float32)
weight=np.exp(-((y-850)/65)**2).astype(np.float32)
# The exposed bridge deck on the right of the hero is several px lower than donor.
bridge=-np.exp(-((y-585)/58)**2-((x-505)/170)**2)*9
source=cv2.remap(donor,x,(y+delta*weight+bridge).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
mask=np.zeros(orig.shape[:2],np.uint8)
# Detailed silhouette envelopes from the native 864x1536 title; wings/glow included.
polys=[[(77,541),(87,531),(111,527),(144,533),(154,515),(153,493),(171,481),(176,465),(193,474),(213,467),(235,478),(250,492),(266,512),(272,532),(270,550),(290,557),(306,562),(306,579),(291,596),(270,607),(264,614),(278,620),(276,628),(261,631),(242,621),(234,642),(210,644),(197,665),(182,680),(171,676),(165,666),(153,658),(137,671),(128,694),(135,707),(119,708),(108,686),(111,661),(128,628),(144,616),(117,603),(117,589),(99,572),(80,553)],
[(293,499),(311,490),(327,472),(346,455),(329,448),(361,449),(386,437),(419,431),(442,435),(462,448),(479,448),(492,461),(504,479),(507,501),(519,516),(508,533),(508,556),(494,578),(491,588),(510,599),(520,619),(529,646),(544,658),(555,683),(553,701),(544,712),(554,724),(553,741),(537,748),(522,742),(514,756),(526,781),(525,796),(514,801),(525,821),(541,834),(560,842),(565,854),(558,859),(479,861),(469,849),(469,822),(459,803),(445,795),(432,819),(417,823),(412,803),(394,807),(381,827),(373,851),(356,862),(316,861),(309,850),(320,831),(328,810),(323,788),(304,797),(287,794),(270,816),(249,827),(224,847),(204,831),(184,828),(183,810),(163,804),(143,798),(125,805),(109,820),(96,830),(87,829),(82,805),(87,778),(96,749),(112,725),(138,706),(169,690),(205,680),(238,664),(257,644),(282,630),(312,623),(331,610),(326,598),(346,581),(333,570),(321,561),(312,553),(305,538),(288,523),(303,515),(286,511)],
[(163,928),(167,895),(179,867),(186,843),(203,817),(211,790),(222,758),(237,729),(259,715),(277,701),(302,701),(327,714),(344,732),(340,749),(324,772),(301,790),(276,818),(249,853),(214,894),(186,924),(168,934)],
[(535,619),(554,619),(584,626),(610,637),(635,651),(660,669),(686,679),(695,674),(697,651),(690,640),(696,631),(709,636),(720,650),(738,650),(747,641),(752,634),(767,650),(781,668),(789,686),(799,700),(801,718),(793,738),(783,751),(775,765),(780,785),(797,803),(801,816),(791,824),(765,825),(754,816),(744,826),(705,828),(698,818),(688,829),(653,832),(636,837),(610,838),(585,833),(570,822),(567,803),(572,785),(584,770),(601,766),(608,781),(590,795),(587,804),(597,815),(617,806),(640,793),(657,781),(649,759),(634,747),(621,735),(606,746),(594,764),(583,759),(592,737),(606,715),(580,716),(555,719),(548,712),(565,694),(572,676),(560,650),(539,635)]]
# Additional narrow envelopes for cape tip / dragon gold filigree identified in the first preview.
polys += [[(267,792),(319,795),(325,829),(286,834),(267,818)],[(565,723),(612,722),(640,741),(669,759),(661,779),(621,773),(583,756),(565,746)]]
for pts in polys: cv2.fillPoly(mask,[np.array(pts,np.int32)],255)
# Keep all pixels inside the silhouette fully replaced; feather only OUTSIDE it.
# 9 px opaque safety margin and 13 px smooth transition, vs earlier 30px dilation + broad blur.
d=cv2.distanceTransform(255-mask,cv2.DIST_L2,5)
a=np.clip((22-d)/13,0,1);a=a*a*(3-2*a)
# Match the smooth sky behind the hero's hair with a wider fade only there.
# Keep the narrower mask for architecture, ledge and rock textures.
head=np.zeros_like(mask);cv2.ellipse(head,(405,500),(118,80),0,0,360,255,-1)
hd=cv2.distanceTransform(255-head,cv2.DIST_L2,5)
ha=np.clip((40-hd)/40,0,1);ha=ha*ha*(3-2*ha)
a=np.maximum(a,ha)
# Low-frequency donor/target color match, restricted to the seam. Avoid modifying
# the donor's clouds/stone interiors or sampling any character pixels.
known=(a==0).astype(np.float32)
residual=(orig.astype(np.float32)-source.astype(np.float32))*known[...,None]
k=cv2.GaussianBlur(known,(0,0),14)
r=cv2.GaussianBlur(residual,(0,0),14)/np.maximum(k[...,None],.001)
correction=np.clip(r,-16,16)*np.minimum(1,k[...,None]*2)*.65
source=np.clip(source.astype(np.float32)+correction,0,255)
out=np.rint(orig*(1-a[...,None])+source*a[...,None]).astype(np.uint8)
# Target only the remaining cape/glow seam and the neighbouring stone ledge.
base=out.copy()
local=np.zeros_like(mask)
for pts in [[(135,667),(148,662),(161,674),(160,690),(145,699),(132,686)],[(199,650),(224,645),(235,659),(225,673),(202,675)],[(87,698),(108,698),(119,713),(117,738),(106,764),(95,789),(83,805),(77,792),(85,763),(93,730)]]:
    cv2.fillPoly(local,[np.array(pts,np.int32)],255)
ld=cv2.distanceTransform(255-local,cv2.DIST_L2,5)
la=np.clip((9-ld)/9,0,1);la=la*la*(3-2*la)
# Keep the actual arch above the ledge and the small floating island itself.
# Re-register only the part of the donor cliff touching the cape edge.
shift=26*np.exp(-((x-93)/31)**2)*np.exp(-((y-725)/76)**2)
local_source=cv2.remap(source,x,(y-shift).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
out=np.rint(base*(1-la[...,None])+local_source*la[...,None]).astype(np.uint8)
# Keep the entire donor island silhouette unwarped; feather into surrounding sky.
island=np.zeros_like(mask)
cv2.fillPoly(island,[np.array([(105,679),(122,664),(155,665),(184,680),(195,695),(192,709),(179,733),(162,766),(136,771),(122,753),(111,733),(105,716),(104,701)],np.int32)],255)
idist=cv2.distanceTransform(255-island,cv2.DIST_L2,5)
ia=np.clip((5-idist)/5,0,1);ia=ia*ia*(3-2*ia)
# Limit restoration to already repaired areas; do not rewrite visible original scenery.
ia*=la
out=np.rint(out*(1-ia[...,None])+source*ia[...,None]).astype(np.uint8)
# The old donor ledge tip can remain as a detached duplicate after registration.
# Fill only that tip from adjacent sky, keeping the arch and floating island.
tip=np.zeros_like(mask)
cv2.fillPoly(tip,[np.array([(94,690),(102,691),(112,697),(113,704),(108,712),(101,711),(97,705),(93,698)],np.int32)],255)
repaired=cv2.inpaint(out,tip,4,cv2.INPAINT_TELEA)
out[tip!=0]=repaired[tip!=0]
la=np.maximum(la,tip.astype(np.float32)/255)
assert np.array_equal(out[la==0],base[la==0])
# Guard the visible landmark and surrounding scenery, not just overall pixel count.
assert np.array_equal(out[:640],base[:640]) and np.array_equal(out[815:],base[815:])
assert np.array_equal(out[:,:65],base[:,:65]) and np.array_equal(out[:,245:],base[:,245:])
detail_changed=int(np.any(out!=base,axis=2).sum())
assert 0<detail_changed<6000, 'Cape detail repair exceeds local budget'
a=np.maximum(a,la)
print('CAPE_DETAIL PASS:',detail_changed,'changed from Build 54; all pixels outside local support preserved')
assert np.array_equal(out[a==0],orig[a==0])
assert np.array_equal(out[:350],orig[:350]) and np.array_equal(out[1010:],orig[1010:])
assert np.all(a[mask==255]==1), 'Cast envelope incompletely replaced'
changed=int(np.any(out!=orig,axis=2).sum())
assert 0<changed<280000, 'Repair changed too much original scenery'
path=root/'game_loading_sky.webp'
Image.fromarray(out).save(path,lossless=True,method=6)
assert np.array_equal(np.array(Image.open(path).convert('RGB')),out)
print('SHARED_SCENE PASS: 864x1536 lossless; refined cast envelopes; changed',changed,'of',orig.shape[0]*orig.shape[1],'pixels; unchanged',orig.shape[0]*orig.shape[1]-changed)
