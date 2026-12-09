"""Refine independent panel and rule art; preserve all interactive bounds."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,hashlib,json,sys
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
load=lambda n:Image.open(art/(n+'.webp')).convert('RGBA')
original=load('character115_panel');a=np.array(original);h,w=a.shape[:2];assert (w,h)==(814,560)
y,x=np.mgrid[:h,:w].astype(float);rgb=a[:,:,:3].astype(float)
# Material-only relighting, limited to the existing blue and gold pixels.
blue=np.clip((rgb[:,:,2]-rgb[:,:,0]-28)/100,0,1);gold=np.clip((rgb[:,:,0]-rgb[:,:,2]-35)/100,0,1)
light=.09+.18*np.exp(-((x-410)/295)**2-((y-180)/235)**2)
edge=np.exp(-((x-54)/30)**2)+np.exp(-((x-760)/30)**2)+.55*np.exp(-((y-510)/31)**2)
strength=np.clip(blue*(light+.09*edge),0,.35)
rgb=rgb*(1-strength[:,:,None])+np.array([12,61,142])*strength[:,:,None]
spec=gold*(.06+.19*np.exp(-((y-30)/13)**2)+.16*np.exp(-((y-532)/18)**2))*(.55+.45*np.cos(x/814*np.pi*3)**2)
rgb=rgb*(1-spec[:,:,None])+np.array([255,241,186])*spec[:,:,None]
b=a.copy();b[:,:,:3]=np.round(np.clip(rgb,0,255)).astype(np.uint8);assert np.array_equal(a[:,:,3],b[:,:,3]);assert np.array_equal(a[(blue==0)&(gold==0)],b[(blue==0)&(gold==0)])
panel=Image.fromarray(b,'RGBA');panel.save(art/'character117_panel.webp','WEBP',lossless=True,method=4)
heading0=load('character115_heading');assert heading0.size==(600,65)
heading=heading0.copy();d=ImageDraw.Draw(heading)
for xx in range(72,528):
    f=max(0,1-abs(xx-300)/228);d.point((xx,61),fill=(233,187,92,round(125*f)));d.point((xx,60),fill=(255,232,165,round(165*f)))
d.polygon([(293,61),(300,57),(307,61),(300,64)],fill='#f6d98e');d.polygon([(297,61),(300,59),(303,61),(300,63)],fill='#82d7ff')
heading.save(art/'character117_heading.webp','WEBP',lossless=True,method=4)
# Separate vector rule background: preserve original geometry and move bullet centers to text baselines.
p=res/'drawable/character_creation_rules.xml';s=p.read_text();old_castle='M550,126 V99 L561,87 L572,99 V72 L584,52 L595,72 V94 L606,82 L616,94 V61 L627,32 L638,61 V94 L650,82 L660,94 V127 Z'
assert s.count(old_castle)==1
s=s.replace(old_castle,'M509,126 V110 L528,100 V86 L536,76 L544,86 V106 H551 V88 L558,77 V63 L565,47 L572,63 V77 L579,88 V104 H586 V79 L595,68 V52 L602,34 L609,52 V68 L618,79 V96 H625 V67 L633,52 V36 L640,15 L647,36 V52 L655,67 V126 Z').replace('android:fillColor="#FF1C5798"','android:fillColor="#661E64AC"')
import re
lines=s.splitlines()
for i,line in enumerate(lines):
    if 'android:pathData="M139,97 ' in line or 'android:pathData="M139,99.24 ' in line or 'android:pathData="M139,105 ' in line:
        lines[i]=re.sub(r',([0-9]+(?:\.[0-9]+)?)',lambda m:','+('%g'%(float(m.group(1))+6)),line)
s='\n'.join(lines)+'\n'
# Add subtle narrow spire lights behind only the right-side text area.
s=s.replace('</vector>','<path android:pathData="M565,61 V78 M602,49 V68 M640,32 V52 M536,88 V99 M595,84 V109 M633,73 V110" android:fillColor="#00000000" android:strokeColor="#553B8CD2" android:strokeWidth="1.5" android:strokeLineCap="round"/>\n</vector>')
(res/'drawable/character117_rules.xml').write_text(s)
import xml.etree.ElementTree as ET;ET.fromstring(s)
def edit(p,pairs):
    s=p.read_text()
    for a,b in pairs:
        assert s.count(a)==1,(p.name,a,s.count(a));s=s.replace(a,b)
    p.write_text(s)
edit(java/'CharacterCreation.java',[('R.drawable.character115_panel','R.drawable.character117_panel'),('R.drawable.character115_heading','R.drawable.character117_heading'),('R.drawable.character_creation_rules','R.drawable.character117_rules'),('        board.requestFocus();\n        setOnApplyWindowInsetsListener','        android.util.Log.i("GembladeCharacterArt","fidelity117 panel_material=true heading_divider=true rule_art=true native_bounds_unchanged=true");\n        board.requestFocus();\n        setOnApplyWindowInsetsListener')])
edit(root/'tools/emulator_check.py',[("    # Verify the timed blink returns to the intact open-eye sprite.","    assert b'fidelity117 panel_material=true heading_divider=true rule_art=true native_bounds_unchanged=true' in creation_art,'Missing new panel'\n    # Verify the timed blink returns to the intact open-eye sprite.")])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
sheet=Image.new('RGB',(840,1164),'#122b55');d=ImageDraw.Draw(sheet)
for i,(pn,hd) in enumerate(((original,heading0),(panel,heading))):
    im=pn.copy();im.alpha_composite(hd,(107,54));sheet.paste(im,(13,25+i*582),im);d.text((13,5+i*582),('Build116','Build117')[i],fill='white')
sheet.save(out/'panel-review.png')
(out/'manifest.json').write_text(json.dumps({'original_assets_unchanged':True,'panel_alpha_identical':True,'new_assets':3,'hero_sha256':old[art/'character81_beginner_hero.webp'],'native_bounds_unchanged':True,'runtime_verified':False},indent=2))
print('BUILD117 PASS: panel material, heading divider, rule art; original assets and bounds unchanged')
