"""Build 70: new independent shaded 2.5D raster materials.
No screenshot extraction, no edits to previously approved resources, no changes to FX scheduler."""
from pathlib import Path
import hashlib,sys,math,json
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
root=Path(sys.argv[1]);res=root/'app/src/main/res';art=res/'drawable-nodpi';java=root/'app/src/main/java/com/gemblade/skies'
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in res.rglob('*') if p.is_file()}
def edit(p,pairs):
    s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        assert s.count(a)==1,(str(p),a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
def mask(size,polys=(),rounded=None):
    w,h=size; m=Image.new('L',(w*2,h*2));d=ImageDraw.Draw(m)
    if rounded:
        x,y,r,b,rad=rounded;d.rounded_rectangle((x*2,y*2,r*2,b*2),radius=rad*2,fill=255)
    for poly in polys:d.polygon([(round(x*2),round(y*2)) for x,y in poly],fill=255)
    return np.asarray(m.resize(size,Image.Resampling.LANCZOS)).astype(np.float32)/255
def coords(size):
    w,h=size;return np.mgrid[0:h,0:w].astype(np.float32)
def rgba(rgb,alpha):
    return Image.fromarray(np.clip(np.dstack([rgb,np.round(alpha*255)]),0,255).astype(np.uint8),'RGBA')
def rgb_color(t,colors):
    return np.stack([np.interp(t,np.linspace(0,1,len(colors)),[c[i] for c in colors]) for i in range(3)],axis=-1)
def metal(m,thickness=15):
    # Signed-distance surface normal and bevel profile. A fixed directional key,
    # broad warm reflection and narrow specular bands give real edge relief.
    y,x=coords((m.shape[1],m.shape[0]))
    d=cv2.distanceTransform((m>.45).astype(np.uint8),cv2.DIST_L2,5)
    dy,dx=np.gradient(d)
    length=np.maximum(.01,np.hypot(dx,dy))
    nx=dx/length;ny=dy/length
    light=np.clip(.50+.34*(-ny)+.18*(-nx),0,1)
    z=np.clip(d/thickness,0,1)
    bands=np.interp(z,[0,.12,.23,.39,.58,.76,1],[.18,.84,.99,.38,.69,.92,.56])
    shine=np.clip(bands*.80+light*.29-.08,0,1)
    shine+=.12*np.exp(-((x/m.shape[1]-.18)/.1)**2)+.08*np.exp(-((x/m.shape[1]-.81)/.08)**2)
    shine=np.clip(shine,0,1)
    colors=[(63,25,7),(124,61,11),(192,117,31),(246,183,74),(255,230,155),(255,250,216)]
    return rgba(rgb_color(shine,colors),m)
def blue_material(m,bright=False):
    h,w=m.shape;y,x=coords((w,h));u=x/max(1,w-1);v=y/max(1,h-1)
    d=cv2.distanceTransform((m>.45).astype(np.uint8),cv2.DIST_L2,5)
    top=np.exp(-((v-.12)/.24)**2);bottom=np.exp(-((v-.90)/.18)**2)
    center=np.exp(-((u-.48)/.45)**2)
    edge=np.exp(-((d-3)/3.5)**2)*.55
    value=np.clip(.10+(.25 if bright else .14)*top+(.38 if bright else .12)*bottom+center*.12+edge,0,1)
    colors=([(1,28,89),(5,62,150),(0,121,223),(5,193,250),(154,246,255)] if bright else
            [(3,13,49),(5,32,82),(10,64,136),(18,111,191),(106,204,251)])
    return rgba(rgb_color(value,colors),m)
def composite(dst,src):
    dst.alpha_composite(src)
def diamond(dst,x,y,r):
    w,h=dst.size
    poly=[(x,y-r),(x+r*.80,y),(x,y+r),(x-r*.80,y)]
    m=mask((w,h),[poly]);composite(dst,metal(m,max(3,r*.3)))
    r*=.69
    pts=[(x,y-r),(x+r*.80,y),(x,y+r),(x-r*.80,y)]
    d=ImageDraw.Draw(dst)
    cols=[(189,255,255,255),(37,196,255,255),(6,74,177,255),(22,134,225,255)]
    for i in range(4):d.polygon([(x,y),pts[i],pts[(i+1)%4]],fill=cols[i])
    d.line([pts[0],pts[1],pts[2],pts[3],pts[0]],fill=(137,239,255,255),width=1)
def cubic(a,b,c,d,n=24):
    return [((1-t)**3*a[0]+3*(1-t)**2*t*b[0]+3*(1-t)*t*t*c[0]+t**3*d[0],(1-t)**3*a[1]+3*(1-t)**2*t*b[1]+3*(1-t)*t*t*c[1]+t**3*d[1]) for t in np.linspace(0,1,n)]
def leaf(x,y,sx,sy,length,height):
    def p(u,v):return(x+sx*u,y+sy*v)
    return cubic(p(0,0),p(length*.23,-height),p(length*.72,-height*.6),p(length,0))+cubic(p(length,0),p(length*.55,-height*.09),p(length*.40,height*.53),p(0,0))
def outline_glint(im,points,width=1):
    d=ImageDraw.Draw(im)
    d.line(points,fill=(255,243,194,235),width=width,joint='curve')
def ornament(im,x,y,sx,sy,length,height):
    p=leaf(x,y,sx,sy,length,height)
    composite(im,metal(mask(im.size,[p]),max(5,height*.36)))
    outline_glint(im,p[2:20],2)
def make_panel():
    size=(814,631);w,h=size
    outer=mask(size,[[(407,2),(453,45),(407,74),(361,45)],[(407,554),(453,592),(407,628),(361,592)]],(9,26,805,605,64))
    mid=mask(size,rounded=(23,40,791,592,54))
    inner=mask(size,rounded=(35,52,779,579,47))
    result=Image.new('RGBA',size)
    composite(result,metal(outer,21))
    composite(result,rgba(np.broadcast_to([87,38,9],(h,w,3)),mid))
    composite(result,blue_material(inner))
    # Deep inner rim with blue bounce light and delicate edge highlight.
    y,x=coords(size);dist=cv2.distanceTransform((inner>.45).astype(np.uint8),cv2.DIST_L2,5)
    rim=np.exp(-((dist-3)/1.4)**2)*inner*.85
    composite(result,rgba(np.broadcast_to([89,209,255],(h,w,3)),rim))
    for x,y,sx,sy in [(35,65,1,1),(779,65,-1,1),(35,570,1,-1),(779,570,-1,-1)]:
        ornament(result,x,y,sx,sy,132,38)
        ornament(result,x,y,sy,sx,0,0) if False else None
        p=[(x+sx*u,y+sy*v) for u,v in leaf(0,0,1,1,111,30)]
        # Rotate a second small wing to follow the side border.
        p=[(x+sx*(v-y*0),y+sy*u) for u,v in leaf(0,0,1,1,102,25)]
        composite(result,metal(mask(size,[p]),10))
        diamond(result,x,y,17)
    for y,sy in [(35,1),(596,-1)]:
        for sx in (-1,1):ornament(result,407,y,sx,sy,104,29)
        diamond(result,407,y,23)
    d=ImageDraw.Draw(result)
    for x1,x2 in [(130,218),(596,684)]:
        d.line((x1,100,x2,100),fill=(195,153,74,210),width=1)
    diamond(result,218,100,9);diamond(result,596,100,9)
    return result
def button(size,bright=False,banner=False):
    w,h=size;c=round(h*.34);inset=12 if banner else 10
    def pts(i):
        return [(c+i,i),(w-c-i,i),(w-i,h/2),(w-c-i,h-i),(c+i,h-i),(i,h/2)]
    outer=mask(size,[pts(2)]);inner=mask(size,[pts(inset+5)])
    result=Image.new('RGBA',size)
    composite(result,metal(outer,14))
    composite(result,rgba(np.broadcast_to([95,40,7],(h,w,3)),mask(size,[pts(inset)])))
    composite(result,blue_material(inner,bright))
    if bright:
        # New faceted crystal surface rendered as a material, with a mesh of
        # subtle translucent triangles kept behind the native button label.
        facets=Image.new('RGBA',size);d=ImageDraw.Draw(facets)
        rng=np.random.default_rng(70)
        for x in range(35,w,42):
            for y in (18,h//2,h-18):
                col=(38,204,255,int(rng.integers(12,49)))
                d.polygon([(x,y),(x+42,y),(x+21,y+(-32 if y>h/2 else 32))],fill=col,outline=(137,232,255,52))
        fa=np.array(facets);fa[:,:,3]=(fa[:,:,3].astype(np.float32)*inner).astype(np.uint8)
        composite(result,Image.fromarray(fa,'RGBA'))
    if banner:
        for sx in [-1,1]:
            ornament(result,w/2,h*.16,sx,1,w*.29,h*.17)
            ornament(result,w/2,h*.84,sx,-1,w*.24,h*.15)
        diamond(result,w/2,h*.15,18)
    for x in (c*.50,w-c*.50):diamond(result,x,h/2,13 if not banner else 15)
    return result
def stage():
    # Newly rendered elliptical raised platform: top and front wall use
    # independent material equations, no pixels from the previous stage.
    size=(864,220);w,h=size;Y,X=coords(size)
    u=(X-431.5)/423;v=(Y-91)/83
    r=np.hypot(u,v);angle=np.arctan2(v,u)
    aa=np.clip((1-r)*90,0,1)
    lower=(Y-91-83*np.sqrt(np.maximum(0,1-u*u)))
    side=np.clip(1-np.abs(u),0,1)*0+np.clip((1-np.abs(u))*100,0,1)
    side*=np.clip(lower+1,0,1)*np.clip(30-lower,0,1)
    segment=.5+.5*np.cos(angle*20)
    sideT=np.clip(.4+.27*np.cos((lower-2)*.21)+.15*segment+.12*np.cos(u*10),0,1)
    result=rgba(rgb_color(sideT,[(68,28,7),(150,76,16),(219,150,47),(255,222,130),(255,245,192)]),side)
    # Deep lapis surface and concentric polished gold rings.
    light=np.clip(.32+.24*np.cos(angle-.4)+.18*(1-r)+.15*np.cos(r*25),0,1)
    rgb=rgb_color(light,[(2,20,74),(4,52,138),(5,116,216),(24,193,248),(124,237,255)])
    t=np.clip((r-.83)/.17,0,1)
    gold=np.clip(.4+.30*np.cos(t*math.pi*4)+.20*np.cos(angle*2-.9)+.11*np.cos(angle*16),0,1)
    goldrgb=rgb_color(gold,[(74,32,8),(155,75,16),(219,144,45),(255,217,121),(255,250,217)])
    m=np.clip((r-.82)*42,0,1)
    rgb=rgb*(1-m[:,:,None])+goldrgb*m[:,:,None]
    # Specular lines, narrow engraved tracks, inlay spokes and luminous glyphs.
    for rr,width,col,strength in [(.985,.008,[255,244,189],.9),(.918,.011,[255,229,144],.8),(.842,.008,[255,244,188],.8),(.785,.008,[124,247,255],.85),(.67,.008,[124,247,255],.92),(.46,.009,[118,233,255],.9),(.26,.010,[162,250,255],.83)]:
        s=np.exp(-((r-rr)/width)**2)*strength
        rgb=rgb*(1-s[:,:,None])+np.array(col)*s[:,:,None]
    rays=(np.abs(np.sin(angle*12))<.045)&(r>.50)&(r<.78)
    rgb[rays]=rgb[rays]*.22+np.array([113,238,255])*.78
    composite(result,rgba(rgb,aa))
    d=ImageDraw.Draw(result)
    # Glyph-like geometric inlays, evenly spaced in perspective.
    for i in range(24):
        theta=i*math.tau/24
        def point(rad,ang):return(431.5+423*rad*math.cos(ang),91+83*rad*math.sin(ang))
        p=[point(.72,theta-.028),point(.755,theta),point(.72,theta+.028),point(.685,theta)]
        d.line(p+[p[0]],fill=(173,249,255,245),width=2)
    for i in (1,3,5,7,9,11,13,17,21):
        theta=i*math.tau/24;x=431.5+423*.91*math.cos(theta);y=91+83*.91*math.sin(theta)
        d.line((x-7,y,x+7,y),fill=(255,247,210,255),width=2)
        d.line((x,y-4,x,y+4),fill=(255,247,210,255),width=2)
    return result
outputs={
 'character70_panel.webp':make_panel(),
 'character70_banner.webp':button((548,153),False,True),
 'character70_play.webp':button((389,146),True),
 'character70_back.webp':button((312,115)),
 'character70_stage.webp':stage(),
}
manifest=[]
for name,im in outputs.items():
    p=art/name;assert not p.exists();assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),(name,im.getchannel('A').getextrema())
    im.save(p,format='WEBP',lossless=True,method=4)
    with Image.open(p) as read:
        assert read.size==im.size and read.mode=='RGBA'
    manifest.append({'asset':name,'size':list(im.size),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source':'new procedural 2.5D material render; no screenshot'})
(root/'CHARACTER70_ASSET_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
# Swap only the Character Creation art references. Native controls, stateful
# pressed/disabled styling, safe area, callbacks and lifecycle are unchanged.
edit(java/'CharacterCreation.java',[
('R.drawable.character_creation_banner','R.drawable.character70_banner'),
('R.drawable.character_creation_panel','R.drawable.character70_panel'),
('R.drawable.character_creation_play_frame:R.drawable.character_creation_back_frame','R.drawable.character70_play:R.drawable.character70_back'),
('R.drawable.character_creation_platform','R.drawable.character70_stage'),
('''            // Independent luminous rune circles, positioned in platform perspective.
            paint.setStyle(Paint.Style.STROKE);
            for(int i=0;i<3;i++){
                paint.setColor(0xff4acaff);paint.setAlpha(90);paint.setStrokeWidth(5);
                cache.drawOval(119+i*44,728+i*8,745-i*44,813-i*8,paint);
                paint.setColor(0xffb9f8ff);paint.setAlpha(205);paint.setStrokeWidth(1.8f);
                cache.drawOval(119+i*44,728+i*8,745-i*44,813-i*8,paint);
            }
            for(int i=0;i<24;i++){
                double angle=i*Math.PI/12;
                float x=432+280*(float)Math.cos(angle),y=770+34*(float)Math.sin(angle);
                paint.setColor(0xff94e8ff);paint.setAlpha(150);paint.setStrokeWidth(1.8f);
                cache.drawLine(x,y,432+291*(float)Math.cos(angle),770+37*(float)Math.sin(angle),paint);
            }
            paint.setStyle(Paint.Style.FILL);paint.setAlpha(255);''','''            // The independent replacement platform contains engraved static
            // rune inlays; the existing dynamic pulse and arc remain live.
            paint.setStyle(Paint.Style.FILL);paint.setAlpha(255);'''),
('''        board.requestFocus();
        setOnApplyWindowInsetsListener''','''        if(!(panel.getBackground() instanceof android.graphics.drawable.BitmapDrawable)
            || !(banner.getBackground() instanceof android.graphics.drawable.BitmapDrawable))
            throw new IllegalStateException("Build 70 rendered art did not bind");
        android.util.Log.i("GembladeCharacterArt","fidelity70 rendered_assets=5 native=true previous_fx=true");
        board.requestFocus();
        setOnApplyWindowInsetsListener''')
])
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==v for p,v in before.items()),'Existing resource changed'
assert len([p for p in res.rglob('*') if p.is_file() and p not in before])==5
print('BUILD70 PASS: five newly rendered shaded raster assets, manifest and native integration; all existing resource hashes unchanged')
