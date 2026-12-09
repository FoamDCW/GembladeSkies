package com.gemblade.skies;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Paint;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

/** Provisional hanging cape compositor; neck scarf retained in torso. */
public final class HeroCapeRenderer {
    private static final int W=482,H=498;
    private static final EquipmentCatalog.Slot CAPE=EquipmentCatalog.Slot.CAPE;
    private static EquipmentCatalog.State base(EquipmentCatalog.State s){
        return s.grant("cloth_cape").equip(CAPE,"cloth_cape");
    }
    public static boolean supports(EquipmentCatalog.State s){
        return s!=null&&HeroArmorRenderer.supports(base(s));
    }
    public static Bitmap render(Context c,EquipmentCatalog.State s)throws IOException{
        return render(c,s,0f);
    }
    /** Caller owns bitmap; sway is a pose input, not a running animator. */
    public static Bitmap render(Context c,EquipmentCatalog.State s,float swayDegrees)throws IOException{
        if(!Float.isFinite(swayDegrees))throw new IllegalArgumentException("Invalid cape angle");
        if(!supports(s))return null;
        String cape=s.equipped(CAPE);
        if("cloth_cape".equals(cape))return HeroArmorRenderer.render(c,base(s));
        Bitmap result=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);
        result.setDensity(Bitmap.DENSITY_NONE);
        boolean done=false;
        try{
            Canvas canvas=new Canvas(result);
            if(cape!=null){
                canvas.save();
                canvas.rotate(Math.max(-2f,Math.min(2f,swayDegrees)),293f,153f);
                draw(c,canvas,"cape_rig/"+cape+".webp",new Paint(Paint.FILTER_BITMAP_FLAG));
                canvas.restore();
            }
            String weapon=s.equipped(EquipmentCatalog.Slot.WEAPON);
            if("cloth_weapon".equals(weapon))draw(c,canvas,"cape_rig/cloth_exact_no_cape.webp",null);
            else{
                draw(c,canvas,"cape_rig/body_no_cape.webp",null);
                if(weapon!=null){draw(c,canvas,"weapon_rig/"+weapon+".webp",null);draw(c,canvas,"weapon_rig/grip.webp",null);}
            }
            String hat=s.equipped(EquipmentCatalog.Slot.HEADGEAR);
            if(hat!=null)draw(c,canvas,"headgear_rig/"+hat+".webp",null);
            String armor=s.equipped(EquipmentCatalog.Slot.ARMOR);
            if(!"cloth_armor".equals(armor))draw(c,canvas,"armor_rig/"+armor+".webp",null);
            done=true;return result;
        }finally{if(!done)result.recycle();}
    }
    private static void draw(Context c,Canvas canvas,String path,Paint paint)throws IOException{
        Bitmap b=null;
        try(InputStream in=c.getAssets().open(path)){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            b=BitmapFactory.decodeStream(in,null,o);
            if(b==null||b.getWidth()!=W||b.getHeight()!=H)throw new IOException("Invalid layer "+path);
            b.setDensity(Bitmap.DENSITY_NONE);canvas.drawBitmap(b,0,0,paint);
        }finally{if(b!=null)b.recycle();}
    }
    private static void check(boolean ok,String label){if(!ok)throw new AssertionError(label);}
    private static int[] pixels(Bitmap b){int[] p=new int[W*H];b.getPixels(p,0,W,0,0,W,H);return p;}
    private static void protectedPixels(int[] a,int[] b){
        for(int i=0;i<138*W;i++)check(a[i]==b[i],"upper protected pixels");
        for(int i=386*W;i<a.length;i++)check(a[i]==b[i],"lower protected pixels");
    }
    private static void write(Bitmap b,File f)throws IOException{
        try(FileOutputStream out=new FileOutputStream(f)){check(b.compress(Bitmap.CompressFormat.PNG,100,out),"write "+f);}
    }
    static void runDebugCheck(Context c){
        check(BuildConfig.DEBUG,"debug only");
        EquipmentCatalog.State starter=EquipmentCatalog.beginner();
        File dir=new File(c.getCacheDir(),"cape89_qa");check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        int tested=0;Set<Integer> fingerprints=new HashSet<>();
        try{
            for(int mix=0;mix<2;mix++){
                EquipmentCatalog.State s=starter;
                if(mix==1)s=s.grant("red_dragon_weapon").equip(EquipmentCatalog.Slot.WEAPON,"red_dragon_weapon")
                  .grant("mithril_headgear").equip(EquipmentCatalog.Slot.HEADGEAR,"mithril_headgear")
                  .grant("iron_armor").equip(EquipmentCatalog.Slot.ARMOR,"iron_armor");
                Bitmap bare=render(c,s.unequip(CAPE)),original=null;
                try{
                    check(bare!=null,"missing cape-free base");int[] baseline=pixels(bare);
                    original=HeroArmorRenderer.render(c,s);
                    for(EquipmentCatalog.SetType set:EquipmentCatalog.SetType.values()){
                        String id=set.id+"_cape";EquipmentCatalog.State equipped=s.grant(id).equip(CAPE,id);
                        String saved=equipped.encode();Bitmap b=render(c,equipped);
                        try{
                            check(b!=null&&saved.equals(equipped.encode()),"invalid state");
                            int[] actual=pixels(b);protectedPixels(baseline,actual);
                            check(!Arrays.equals(baseline,actual),"invisible cape "+id);
                            if(set==EquipmentCatalog.SetType.CLOTH)check(b.sameAs(original),"default changed");
                            if(mix==0){check(fingerprints.add(Arrays.hashCode(actual)),"duplicate cape");write(b,new File(dir,set.id+".png"));}
                            if(mix==1&&set==EquipmentCatalog.SetType.RED_DRAGON){
                                write(b,new File(dir,"red_dragon_mixed.png"));Bitmap sway=render(c,equipped,2f);
                                try{
                                    check(sway!=null,"missing sway pose");int[] moved=pixels(sway);
                                    protectedPixels(actual,moved);check(!Arrays.equals(actual,moved),"cape sway invisible");
                                    write(sway,new File(dir,"red_dragon_sway.png"));
                                }finally{if(sway!=null)sway.recycle();}
                            }
                            tested++;
                        }finally{if(b!=null)b.recycle();}
                    }
                    if(mix==0)write(bare,new File(dir,"none.png"));tested++;
                }finally{if(bare!=null)bare.recycle();if(original!=null)original.recycle();}
            }
            for(EquipmentCatalog.Slot slot:new EquipmentCatalog.Slot[]{EquipmentCatalog.Slot.ARMOR,EquipmentCatalog.Slot.GLOVES,EquipmentCatalog.Slot.BOOTS}){
                EquipmentCatalog.State invalid=starter.unequip(slot);
                check(!supports(invalid)&&render(c,invalid)==null,"unsupported "+slot);
            }
            check(tested==16&&fingerprints.size()==7,"coverage");
        }catch(IOException e){throw new AssertionError("cape compositor",e);}
        android.util.Log.i("GembladeCapeQA","PASS cape_variants=7 combinations=16 protected_pixels=true exact_cloth=true sway_pose=true unsupported_rejected=true");
    }
}
