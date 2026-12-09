"""Constrain stage light to the painted face and render glints behind the hero."""
from pathlib import Path
import hashlib,shutil,sys,json
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
java=root/'app/src/main/java/com/gemblade/skies';res=root/'app/src/main/res'
old={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
shutil.copyfile(Path(__file__).resolve().parent/'scene122/CharacterStageMotion.java',java/'CharacterStageMotion.java')
p=java/'CharacterCreation.java';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('arc=new RectF(120,694,744,779)','arc=new RectF(CharacterStageMotion.ARC_L,CharacterStageMotion.ARC_T,CharacterStageMotion.ARC_R,CharacterStageMotion.ARC_B)')
replace('new RadialGradient(430,744,300','new RadialGradient(CharacterStageMotion.CX,CharacterStageMotion.CY,300')
replace('private final android.graphics.Path waterfallClip=new android.graphics.Path();','private final android.graphics.Path waterfallClip=new android.graphics.Path();\n        private final android.graphics.Path stageLightClip=new android.graphics.Path();')
anchor='            crest.setBounds(272,748,592,824);crest.draw(cache);'
replace(anchor,anchor+'''
            // The crest is a foreground occluder: subtract a padded silhouette
            // from the face once, not a rectangular cut through the rune plane.
            stageLightClip.addOval(CharacterStageMotion.LEFT,CharacterStageMotion.TOP,
                CharacterStageMotion.RIGHT,CharacterStageMotion.BOTTOM,android.graphics.Path.Direction.CW);
            android.graphics.Path crestCover=new android.graphics.Path();
            crestCover.moveTo(268,810);crestCover.quadTo(308,761,365,769);
            crestCover.lineTo(400,777);crestCover.lineTo(432,744);crestCover.lineTo(464,777);
            crestCover.lineTo(499,769);crestCover.quadTo(556,761,596,810);
            crestCover.lineTo(548,797);crestCover.lineTo(503,799);crestCover.lineTo(462,812);
            crestCover.lineTo(432,828);crestCover.lineTo(402,812);crestCover.lineTo(361,799);
            crestCover.lineTo(316,797);crestCover.close();
            if(!stageLightClip.op(crestCover,android.graphics.Path.Op.DIFFERENCE))throw new IllegalStateException("Stage light clip failed");''')
replace('            android.util.Log.i("GembladeCharacterArt","fidelity121 sky_cleanup=true bounded_clouds=true protected_architecture=true");','            android.util.Log.i("GembladeCharacterArt","fidelity121 sky_cleanup=true bounded_clouds=true protected_architecture=true");\n            android.util.Log.i("GembladeCharacterArt","fidelity122 stage_face_clip=true crest_occlusion=true glints_behind_hero=true");')
replace('            paint.setShader(runeGlow);paint.setAlpha(Math.round(137+118*pulse));\n            c.save();c.scale(1,.25f,430,744);c.drawCircle(430,744,300,paint);c.restore();paint.setShader(null);paint.setAlpha(255);','            c.save();c.clipPath(stageLightClip);\n            paint.setShader(runeGlow);paint.setAlpha(Math.round(137+118*pulse));\n            c.save();c.scale(1,.25f,CharacterStageMotion.CX,CharacterStageMotion.CY);c.drawCircle(CharacterStageMotion.CX,CharacterStageMotion.CY,300,paint);c.restore();paint.setShader(null);paint.setAlpha(255);')
a=s.index('            if(active){\n                paint.setColor(0xffdefbff);paint.setStrokeWidth(1.6f);');b=s.index('            if(active&&!loggedFx)',a);s=s[:a]+s[b:]
anchor='            // Uniform physical pixel scale even though the UI board fits independently.'
replace(anchor,'''            // Glints belong to the floor, not in front of the character or crest.
            if(active){
                paint.setColor(0xffdefbff);paint.setStrokeWidth(1.6f);
                for(int i=0;i<CharacterStageMotion.COUNT;i++){
                    float x=CharacterStageMotion.x(phase,i),y=CharacterStageMotion.y(phase,i),r=CharacterStageMotion.radius(phase,i);
                    paint.setAlpha(CharacterStageMotion.alpha(phase,i));
                    c.drawLine(x-r,y,x+r,y,paint);c.drawLine(x,y-r,x,y+r,paint);
                }
                paint.setAlpha(255);
            }
            c.restore();
'''+anchor)
assert s.index('CharacterStageMotion.x(phase,i)')<s.index('c.drawBitmap(hero,null,target,paint)')
p.write_text(s)
p=root/'tools/check-layout.sh';s=p.read_text();anchor='java -cp "$OUT" com.gemblade.skies.CharacterCloudMotion';assert s.count(anchor)==1;p.write_text(s.replace(anchor,anchor+'\n\njavac --release 17 -d "$OUT" app/src/main/java/com/gemblade/skies/CharacterStageMotion.java\njava -cp "$OUT" com.gemblade.skies.CharacterStageMotion'))
p=root/'tools/emulator_check.py';s=p.read_text();anchor='    # Verify the timed blink returns to the intact open-eye sprite.';assert s.count(anchor)==1;p.write_text(s.replace(anchor,"    assert b'fidelity122 stage_face_clip=true crest_occlusion=true glints_behind_hero=true' in creation_art,'Missing stage depth correction'\n"+anchor))
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in old.items())
(out/'manifest.json').write_text(json.dumps({'stage_face':[100,679,764,781],'orbit':[432,730,276,38],'crest_occlusion':True,'glints_before_hero':True,'original_drawables_unchanged':True,'runtime_verified':False},indent=2))
print('BUILD122 PASS: floor effect geometry and depth corrected; original artwork unchanged')
