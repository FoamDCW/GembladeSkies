"""Build 96: independent neutral body and two hand-pose drafts. Not approved art."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, hashlib, json, sys, shutil
root=Path(sys.argv[1]); assets=root/'app/src/main/assets'; res=root/'app/src/main/res'
protected={p:hashlib.sha256(p.read_bytes()).hexdigest() for d in (assets,res) for p in d.rglob('*') if p.is_file()}
W,H,S=482,498,3
src=Image.open(assets/'weapon_rig/cloth_exact.webp').convert('RGBA');assert src.size==(W,H)
# Independent drawn geometry; original head only. Not a recolored dressed body.
YY,XX=np.indices((H*S,W*S),dtype=np.float32); XX/=S;YY/=S
skin=((252,205,163),(194,116,82),(116,65,49)); textile=((130,142,155),(76,85,99),(38,44,58))
def poly(points):
    for _ in range(2):
        points=[v for a,b in zip(points,points[1:]+points[:1]) for v in ((.85*a[0]+.15*b[0],.85*a[1]+.15*b[1]),(.15*a[0]+.85*b[0],.15*a[1]+.85*b[1]))]
    mask=Image.new('L',(W*S,H*S));ImageDraw.Draw(mask).polygon([(round(x*S),round(y*S)) for x,y in points],fill=255);return mask
def shape(canvas,points,palette,light,radius,edge=1.1):
    m=poly(points); a=np.asarray(m); d=np.sqrt(((XX-light[0])/radius[0])**2+((YY-light[1])/radius[1])**2)
    f=np.clip(d,0,1); hi,mid,lo=[np.array(c) for c in palette];rgb=np.where((f<.55)[...,None],hi+(mid-hi)*np.clip(f/.55,0,1)[...,None],mid+(lo-mid)*np.clip((f-.55)/.45,0,1)[...,None]);
    inner=np.asarray(m.filter(ImageFilter.MinFilter(2*round(edge*S)+1))); rgb=np.where(((a>0)&(inner==0))[...,None],lo,rgb)
    canvas.alpha_composite(Image.fromarray(np.dstack((rgb.clip(0,255).astype(np.uint8),a)),'RGBA'))
def line(canvas,points,color,width=1.0):
    ImageDraw.Draw(canvas).line([(round(x*S),round(y*S)) for x,y in points],fill=color,width=max(1,round(width*S)),joint='curve')
def blank():return Image.new('RGBA',(W*S,H*S))
def small(im):return im.resize((W,H),Image.Resampling.LANCZOS)
body=blank()
# Back leg, forward leg; soles stay aligned to the approved pose.
shape(body,[(329,335),(364,334),(376,353),(374,386),(364,418),(372,441),(392,455),(408,467),(414,478),(409,484),(350,484),(339,478),(339,462),(346,441),(338,411),(325,381),(321,355)],skin,(352,373),(39,99))
shape(body,[(258,329),(291,339),(304,352),(293,384),(275,417),(266,448),(268,471),(263,485),(247,492),(220,490),(215,482),(218,465),(232,444),(241,414),(242,383),(248,354)],skin,(264,372),(38,100))
# Arms end at the exact glove/wrist joins; hands are separate pose assets.
shape(body,[(339,171),(354,176),(365,191),(369,217),(380,238),(397,262),(397,278),(386,283),(376,272),(358,250),(347,234),(341,212),(329,193)],skin,(354,204),(35,76))
shape(body,[(263,170),(276,185),(265,210),(254,229),(239,251),(224,274),(212,275),(204,266),(211,251),(223,229),(233,209),(238,186),(249,175)],skin,(248,200),(40,77))
# Modest neutral foundation (not an inventory item): fitted sleeveless shirt and shorts.
shape(body,[(268,151),(300,157),(321,160),(340,165),(351,184),(346,210),(345,239),(356,267),(357,290),(341,308),(286,310),(258,293),(264,263),(264,239),(254,212),(252,184)],textile,(290,190),(75,120))
shape(body,[(270,282),(301,279),(338,282),(357,292),(373,320),(375,348),(365,366),(327,370),(313,347),(298,348),(289,375),(245,371),(241,349),(249,322),(257,300)],textile,(295,313),(85,76))
line(body,[(267,289),(293,295),(322,295),(348,288)],(47,53,65,255),1.3)
line(body,[(314,308),(310,330),(313,347)],(45,51,64,255),1.1)
line(body,[(247,365),(270,369),(289,365)],(52,59,73,255),1.1)
line(body,[(329,363),(349,365),(370,360)],(52,59,73,255),1.1)
shape(body,[(280,137),(328,139),(331,158),(322,170),(304,176),(285,168),(276,156)],skin,(302,151),(31,25))
# Copy only exposed head pixels; trace scarf boundary, no original equipment.
headmask=Image.new('L',(W,H));ImageDraw.Draw(headmask).polygon([(0,0),(482,0),(482,147),(354,147),(346,153),(334,163),(324,168),(309,161),(286,153),(267,151),(240,151),(0,151)],fill=255)
head=np.array(src); hm=np.asarray(headmask)>0
r,g,b=head[:,:,:3].astype(np.int16).transpose(2,0,1)
hm &= ~((np.indices((H,W))[0]>=138)&(b>r+15)&(b>g+8))
head[~hm]=0
base=small(body);base.alpha_composite(Image.fromarray(head,'RGBA'))
# Separate hand poses: independently drawn, never using the old brown glove pixels.
def hands(grip):
    c=blank()
    if grip:
        shape(c,[(208,271),(223,274),(231,282),(231,291),(225,297),(220,299),(215,307),(208,311),(201,307),(198,301),(199,289),(204,278)],skin,(211,283),(24,32))
        for x,y in [(205,293),(208,297),(211,301)]:line(c,[(x,y),(x+5,y+4)],(139,78,56,255),.8)
        shape(c,[(220,280),(225,277),(230,280),(230,286),(224,292),(218,290)],skin,(225,282),(12,12),.6)
    else:
        shape(c,[(208,271),(224,274),(228,284),(226,297),(221,309),(216,314),(211,313),(207,309),(203,306),(199,301),(199,293),(203,280)],skin,(212,284),(22,33))
        line(c,[(207,294),(205,302),(209,309)],(135,79,57,255),.9)
        line(c,[(214,296),(212,307),(216,312)],(135,79,57,255),.9)
    shape(c,[(386,273),(397,272),(405,281),(412,293),(415,302),(411,311),(404,317),(397,317),(390,312),(386,305),(382,295),(382,284)],skin,(396,288),(24,31))
    line(c,[(391,296),(392,305),(397,313)],(135,79,57,255),.9)
    line(c,[(398,296),(400,306),(404,312)],(135,79,57,255),.9)
    return small(c)
out=assets/'neutral_draft96';out.mkdir(exist_ok=False)
images={'base_neutral':base,'hands_grip':hands(True),'hands_relaxed':hands(False)}
for name,im in images.items():
    assert im.size==(W,H) and im.getbbox();im.save(out/(name+'.webp'),'WEBP',lossless=True)
    assert np.array_equal(np.asarray(Image.open(out/(name+'.webp')).convert('RGBA'))[np.asarray(im)[:,:,3]>0],np.asarray(im)[np.asarray(im)[:,:,3]>0])
# Exact exposed head content (opaque pixels) and no baked-in weapon, cape, or gloves.
b=np.asarray(base);assert np.array_equal(b[(head[:,:,3]==255)],head[(head[:,:,3]==255)])
assert not b[300:, :195,3].any();assert not b[160:, :195,3].any()
assert not np.array_equal(np.asarray(images['hands_grip']),np.asarray(images['hands_relaxed']))
for name in ('hands_grip','hands_relaxed'):
    h=np.asarray(images[name]);assert not h[:265,:,3].any() and not h[325:,:,3].any()
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in protected.items())
manifest={'release_ready':False,'classification':'procedural geometry draft, not final art; original head retained; independently drawn body and two hand poses; fit and quality not certified','canvas':[W,H],'grip_anchor':[218,296],'files':{name:hashlib.sha256((out/(name+'.webp')).read_bytes()).hexdigest() for name in images}}
(out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
if len(sys.argv)>2:
    sheet=Image.new('RGB',(W*3,540),'#59616b');d=ImageDraw.Draw(sheet)
    for i,(label,im) in enumerate([('Original reference',src),('Independent neutral + relaxed hands',Image.alpha_composite(base,images['hands_relaxed'])),('Independent neutral + grip hands',Image.alpha_composite(base,images['hands_grip']))]):
        sheet.paste(im,(W*i,28),im);d.text((W*i+10,7),label,fill='white')
    sheet.save(sys.argv[2])
java=root/'app/src/main/java/com/gemblade/skies'
shutil.copyfile(Path(__file__).resolve().parent/'equipment96/NeutralDraftRuntimeCheck.java',java/'NeutralDraftRuntimeCheck.java')
p=java/'EquipmentRuntimeCheck.java';s=p.read_text(encoding='utf-8')
anchor='            StrictEquipmentRenderer.runDebugCheck(c);';assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            NeutralDraftRuntimeCheck.run(c);'),encoding='utf-8')
print('BUILD96 DRAFT PASS: three independent candidate files, head and existing asset integrity preserved; release gate closed')
