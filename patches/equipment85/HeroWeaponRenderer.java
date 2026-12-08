package com.gemblade.skies;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashSet;
import java.util.Objects;
import java.util.Set;

/**
 * Provisional weapon-only compositor. No claim of armor rig compatibility.
 * Character Creation continues using the approved original sprite.
 */
public final class HeroWeaponRenderer {
    private static final String ROOT="weapon_rig/";
    private static final int W=482,H=498;
    public static boolean supports(EquipmentCatalog.State state){
        if(state==null)return false;
        EquipmentCatalog.State beginner=EquipmentCatalog.beginner();
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            if(slot!=EquipmentCatalog.Slot.WEAPON&&!Objects.equals(beginner.equipped(slot),state.equipped(slot)))return false;
        }
        return true;
    }
    /** Caller owns returned bitmap. Null means an unsupported outfit, not a substituted costume. */
    public static Bitmap render(Context context,EquipmentCatalog.State state)throws IOException{
        if(!supports(state))return null;
        String id=state.equipped(EquipmentCatalog.Slot.WEAPON);
        if("cloth_weapon".equals(id))return load(context,"cloth_exact.webp");
        Bitmap body=load(context,"body.webp");
        if(id==null)return body;
        Bitmap weapon=null,grip=null,result=null;
        boolean done=false;
        try{
            weapon=load(context,id+".webp");grip=load(context,"grip.webp");
            result=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);
            result.setDensity(Bitmap.DENSITY_NONE);
            Canvas canvas=new Canvas(result);
            canvas.drawBitmap(body,0,0,null);
            canvas.drawBitmap(weapon,0,0,null);
            canvas.drawBitmap(grip,0,0,null);
            done=true;
            return result;
        }finally{
            body.recycle();if(weapon!=null)weapon.recycle();if(grip!=null)grip.recycle();
            if(!done&&result!=null)result.recycle();
        }
    }
    private static Bitmap load(Context c,String name)throws IOException{
        try(InputStream in=c.getAssets().open(ROOT+name)){
            BitmapFactory.Options options=new BitmapFactory.Options();
            options.inScaled=false;options.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,options);
            if(b==null)throw new IOException("decode "+name);
            if(b.getWidth()!=W||b.getHeight()!=H){b.recycle();throw new IOException("size "+name);}
            b.setDensity(Bitmap.DENSITY_NONE);return b;
        }
    }
    private static void check(boolean ok,String message){if(!ok)throw new AssertionError(message);}
    private static void write(Bitmap image,File file)throws IOException{
        try(FileOutputStream out=new FileOutputStream(file)){
            check(image.compress(Bitmap.CompressFormat.PNG,100,out),"write "+file.getName());
        }
    }
    static void runDebugCheck(Context c){
        check(BuildConfig.DEBUG,"debug only");
        EquipmentCatalog.State starter=EquipmentCatalog.beginner();
        File dir=new File(c.getCacheDir(),"weapon85_qa");
        check(dir.isDirectory()||dir.mkdirs(),"QA directory");
        Set<Integer> fingerprints=new HashSet<>();
        Bitmap bare=null;
        try{
            bare=render(c,starter.unequip(EquipmentCatalog.Slot.WEAPON));
            check(bare!=null&&bare.getPixel(100,440)==0,"old sword not cleared");
            write(bare,new File(dir,"none.png"));
            int[] baseHead=new int[W*250];
            bare.getPixels(baseHead,0,W,0,0,W,250);
            for(EquipmentCatalog.SetType set:EquipmentCatalog.SetType.values()){
                String id=set.id+"_weapon";
                EquipmentCatalog.State state=starter.grant(id).equip(EquipmentCatalog.Slot.WEAPON,id);
                Bitmap b=render(c,state);
                check(b!=null,"missing weapon "+id);
                try{
                    check(b.getWidth()==W&&b.getHeight()==H,"canvas");
                    int[] head=new int[W*250];b.getPixels(head,0,W,0,0,W,250);
                    check(java.util.Arrays.equals(baseHead,head),"face changed "+id);
                    int[] pixels=new int[W*H];b.getPixels(pixels,0,W,0,0,W,H);
                    check(fingerprints.add(java.util.Arrays.hashCode(pixels)),"duplicate rendered weapon "+id);
                    check(!b.sameAs(bare),"weapon invisible "+id);
                    write(b,new File(dir,set.id+".png"));
                }finally{b.recycle();}
            }
            EquipmentCatalog.State otherArmor=starter.grant("iron_armor").equip(EquipmentCatalog.Slot.ARMOR,"iron_armor");
            check(!supports(otherArmor)&&render(c,otherArmor)==null,"wrong armor fallback");
            check(render(c,starter.unequip(EquipmentCatalog.Slot.CAPE))==null,"wrong missing cape fallback");
            check(fingerprints.size()==7,"seven distinct weapons");
        }catch(IOException e){throw new AssertionError("weapon rendering",e);}
        finally{if(bare!=null)bare.recycle();}
        android.util.Log.i("GembladeWeaponQA","PASS weapons=7 unequipped=true face_unchanged=true unsupported_rejected=true");
    }
}
