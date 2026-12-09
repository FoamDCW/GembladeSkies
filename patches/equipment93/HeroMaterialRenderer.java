package com.gemblade.skies;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Looper;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Locale;

/** Provisional material refinement. No new silhouettes; no production UI changes. */
public final class HeroMaterialRenderer {
    private static final int W=482,H=498;
    private static final EquipmentCatalog.Slot ARMOR=EquipmentCatalog.Slot.ARMOR,GLOVES=EquipmentCatalog.Slot.GLOVES;
    private static int[] palette(EquipmentCatalog.State s,EquipmentCatalog.Slot slot){
        EquipmentCatalog.Item item=EquipmentCatalog.item(s.equipped(slot));
        if(item==null)return null;
        switch(item.set){
            case LEATHER:return new int[]{107,100,72};
            case IRON:return new int[]{95,109,130};
            case MITHRIL:return new int[]{112,83,144};
            case DRAGON:return new int[]{72,91,138};
            case CRYSTAL_KNIGHT:return new int[]{111,132,153};
            case RED_DRAGON:return new int[]{125,53,61};
            default:return null;
        }
    }
    private static int[] read(Context c,String path)throws IOException{
        try(InputStream in=c.getAssets().open(path)){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,o);
            if(b==null)throw new IOException("Missing "+path);
            try{
                if(b.getWidth()!=W||b.getHeight()!=H)throw new IOException("Bad dimensions "+path);
                return pixels(b);
            }finally{b.recycle();}
        }
    }
    private static int[] pixels(Bitmap b){int[] a=new int[W*H];b.getPixels(a,0,W,0,0,W,H);return a;}
    private static int channel(int p,int shift){return (p>>>shift)&255;}
    private static int luminance(int r,int g,int b){return (54*r+183*g+19*b+128)/256;}
    private static int clamp(int n){return Math.max(0,Math.min(255,n));}
    private static boolean match(int p,int ref){
        if(channel(p,24)<240)return false;
        for(int shift=0;shift<=24;shift+=8)if(Math.abs(channel(p,shift)-channel(ref,shift))>3)return false;
        return true;
    }
    private static int recolor(int p,int mask,int[] color){
        if(color==null||mask==0)return p;
        int r=channel(p,16),g=channel(p,8),b=channel(p,0),lum=luminance(r,g,b),avg=luminance(color[0],color[1],color[2]);
        int weight=(mask*82+50)/100;
        r=(r*(255-weight)+clamp(lum+color[0]-avg)*weight+127)/255;
        g=(g*(255-weight)+clamp(lum+color[1]-avg)*weight+127)/255;
        b=(b*(255-weight)+clamp(lum+color[2]-avg)*weight+127)/255;
        return (p&0xff000000)|(r<<16)|(g<<8)|b;
    }
    public static Bitmap render(Context c,EquipmentCatalog.State s)throws IOException{return render(c,s,0f);}
    public static Bitmap render(Context c,EquipmentCatalog.State s,float sway)throws IOException{
        Bitmap body=HeroBootRenderer.render(c,s,sway);
        if(body==null)return null;
        int[] cloth=palette(s,ARMOR),gloves=palette(s,GLOVES);
        if(cloth==null&&gloves==null)return body;
        Bitmap out=null;boolean done=false;
        try{
            int[] reference=read(c,"weapon_rig/cloth_exact.webp");
            int[] textile=read(c,"material_rig/textile.png"),leather=read(c,"material_rig/leather.png"),a=pixels(body);
            out=body.copy(Bitmap.Config.ARGB_8888,true);
            if(out==null)throw new IOException("Unable to allocate material bitmap");
            // Only change matched residual pixels; leave all other pixels untouched.
            for(int y=0;y<H;y++)for(int x=0;x<W;x++){
                int i=y*W+x,p=a[i];if(!match(p,reference[i]))continue;
                int v=recolor(p,textile[i]&255,cloth);v=recolor(v,leather[i]&255,gloves);
                if(v!=p)out.setPixel(x,y,v);
            }
            done=true;return out;
        }finally{body.recycle();if(!done&&out!=null)out.recycle();}
    }
    private static void check(boolean ok,String label){if(!ok)throw new AssertionError(label);}
    private static EquipmentCatalog.State outfit(int index,boolean mixed){
        EquipmentCatalog.SetType[] sets=EquipmentCatalog.SetType.values();
        EquipmentCatalog.State s=EquipmentCatalog.beginner();
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            EquipmentCatalog.SetType set=sets[(index+(mixed?slot.ordinal():0))%sets.length];
            EquipmentCatalog.Item item=EquipmentCatalog.item(set.id+"_"+slot.name().toLowerCase(Locale.ROOT));
            s=item==null?s.unequip(slot):s.grant(item.id).equip(slot,item.id);
        }
        return s;
    }
    static void runDebugCheck(Context c){
        check(BuildConfig.DEBUG&&Looper.myLooper()!=Looper.getMainLooper(),"debug worker only");
        File dir=new File(c.getCacheDir(),"material93_qa");check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        try{
            int[] ref=read(c,"weapon_rig/cloth_exact.webp"),textile=read(c,"material_rig/textile.png"),leather=read(c,"material_rig/leather.png");
            int full=0,mixed=0;
            for(int mode=0;mode<2;mode++)for(int i=0;i<7;i++){
                EquipmentCatalog.State s=outfit(i,mode==1);String saved=s.encode();
                int[] cloth=palette(s,ARMOR),gloves=palette(s,GLOVES);
                Bitmap before=HeroBootRenderer.render(c,s),after=null;
                try{
                    after=render(c,s);check(before!=null&&after!=null,"missing material");
                    int[] a=pixels(before),b=pixels(after);int textileChanged=0,leatherChanged=0;
                    for(int n=0;n<a.length;n++){
                        check((a[n]>>>24)==(b[n]>>>24),"alpha changed");
                        boolean canCloth=cloth!=null&&(textile[n]&255)>0&&match(a[n],ref[n]);
                        boolean canLeather=gloves!=null&&(leather[n]&255)>0&&match(a[n],ref[n]);
                        if(a[n]!=b[n]){
                            check(canCloth||canLeather,"protected pixel changed");
                            if(canCloth)textileChanged++;if(canLeather)leatherChanged++;
                        }
                    }
                    check(cloth==null?textileChanged==0:textileChanged>1000,"textile coverage");
                    check(gloves==null?leatherChanged==0:leatherChanged>400,"glove coverage");
                    check(saved.equals(s.encode()),"state changed");
                    if(mode==0&&i==0)check(after.sameAs(before),"Beginner changed");
                    String name=(mode==0?"full-":"mixed-")+EquipmentCatalog.SetType.values()[i].id;
                    try(FileOutputStream out=new FileOutputStream(new File(dir,name+".png"))){check(after.compress(Bitmap.CompressFormat.PNG,100,out),"write "+name);}
                    android.util.Log.i("GembladeMaterialQA",name+" textile="+textileChanged+" leather="+leatherChanged);
                    if(mode==0)full++;else mixed++;
                }finally{if(before!=null)before.recycle();if(after!=null)after.recycle();}
            }
            check(full==7&&mixed==7,"coverage");
        }catch(IOException e){throw new AssertionError("material QA",e);}
        android.util.Log.i("GembladeMaterialQA","PASS full_sets=7 mixed_sets=7 protected_pixels=true alpha_unchanged=true exact_cloth=true");
    }
}
