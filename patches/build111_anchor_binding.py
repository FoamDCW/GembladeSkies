from pathlib import Path
import re,sys,shutil,hashlib,json
from PIL import Image,ImageDraw
root=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
here=Path(__file__).resolve().parent/'equipment111'
java=root/'app/src/main/java/com/gemblade/skies'; p=java/'HybridModularRig.java'; s=p.read_text()
anchors={'ROOT':(311,350),'PELVIS':(311,301),'SPINE':(314,251),'CHEST':(310,202),'NECK':(311,166),'HEAD':(310,109),'R_SHOULDER':(265,190),'R_ELBOW':(243,231),'R_WRIST':(219,270),'R_GRIP':(217,298),'L_SHOULDER':(351,209),'L_ELBOW':(369,244),'L_WRIST':(390,279),'L_GRIP':(400,304),'R_HIP':(282,313),'R_KNEE':(271,359),'R_ANKLE':(245,439),'L_HIP':(340,319),'L_KNEE':(351,360),'L_ANKLE':(365,438),'CAPE_ROOT':(283,174),'CAPE_MID':(181,270),'CAPE_TIP':(145,340)}
old_positions={}
for name,(x,y) in anchors.items():
 pattern=r'\b'+name+r'\((\w+),(\d+),(\d+)\)'; matches=re.findall(pattern,s); assert len(matches)==1,name
 parent,ox,oy=matches[0];old_positions[name]=(int(ox),int(oy),parent);s=re.sub(pattern,f'{name}({parent},{x},{y})',s)
for a,b in [('x,230,','x,229,'),('y,300,','y,290,'),('x,212,','x,201,'),('y,297,','y,288,'),('x,405,','x,410,'),('y,320,','y,324,')]:
 assert s.count(a)==1,a;s=s.replace(a,b)
p.write_text(s);shutil.copyfile(here/'HybridRigBindings.java',java/'HybridRigBindings.java')
p=root/'tools/check-layout.sh';s=p.read_text(); anchor='java -Xmx512m -cp "$OUT" com.gemblade.skies.HybridModularRig';assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\njavac --release 17 -cp "$OUT" -d "$OUT" app/src/main/java/com/gemblade/skies/HybridRigBindings.java\njava -cp "$OUT" com.gemblade.skies.HybridRigBindings'))
src=root/'app/src/main/assets/weapon_rig/cloth_exact.webp'; h=hashlib.sha256(src.read_bytes()).hexdigest(); im=Image.open(src).convert('RGBA');assert im.size==(482,498)
sheet=Image.new('RGB',(964,530),'#525b68');d=ImageDraw.Draw(sheet)
for i,pts in enumerate(({k:v[:2] for k,v in old_positions.items()},anchors)):
 xx=i*482;sheet.paste(im,(xx,26),im);d.text((xx+8,6),['Build 110 provisional','Build 111 traced landmarks'][i],fill='white')
 for k,(x,y) in pts.items():
  parent=old_positions[k][2]; color='#65e2dd' if not k.startswith('CAPE') else '#f7bd65'
  if parent!='null':px,py=pts[parent];d.line((xx+px,py+26,xx+x,y+26),fill=color,width=2)
  d.ellipse((xx+x-3,y+23,xx+x+3,y+29),fill=color,outline='#172733')
sheet.save(out/'anchor-review.png');(out/'manifest.json').write_text(json.dumps({'release_ready':False,'source_sha256':h,'coordinates':'482x498 reference pixels, right hand at image left','anchors':anchors,'previous':old_positions,'status':'manual visual estimates from clothed original; concealed anatomy not measured'},indent=2))
assert hashlib.sha256(src.read_bytes()).hexdigest()==h
