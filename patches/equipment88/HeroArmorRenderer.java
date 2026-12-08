package com.gemblade.skies;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

/** Provisional torso overlay, not a bare-body or full armor rig. */
public final class HeroArmorRenderer {
    private static final int W=482,H=498;
    private static final EquipmentCatalog.Slot ARMOR=EquipmentCatalog.Slot.ARMOR;
    private static EquipmentCatalog.State base(EquipmentCatalog.State state){
        return state.grant("cloth_armor").equip(ARMOR,"cloth_armor");
    }
    public static boolean supports(EquipmentCatalog.State state){
        return state!=null&&state.equipped(ARMOR)!=null&&HeroHeadgearRenderer.supports(base(state));
    }
    /** Caller owns bitmap. Unsupported outfits return null, never a guessed complete set. */
    public static Bitmap render(Context c,EquipmentCatalog.State state)throws IOException{
        if(!supports(state))return null;
        Bitmap body=HeroHeadgearRenderer.render(c,base(state));
        String id=state.equipped(ARMOR);
        if("cloth_armor".equals(id))return body;
        Bitmap armor=null,result=null;
        boolean done=false;
        try{
            armor=load(c,id+".webp");
            result=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);
            result.setDensity(Bitmap.DENSITY_NONE);
            Canvas canvas=new Canvas(result);canvas.drawBitmap(body,0,0,null);canvas.drawBitmap(armor,0,0,null);
            done=true;return result;
        }finally{body.recycle();if(armor!=null)armor.recycle();if(!done&&result!=null)result.recycle();}
    }
    private static Bitmap load(Context c,String name)throws IOException{
        try(InputStream in=c.getAssets().open("armor_rig/"+name)){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,o);
            if(b==null)throw new IOException("Missing "+name);
            if(b.getWidth()!=W||b.getHeight()!=H){b.recycle();throw new IOException("Bad dimensions "+name);}
            b.setDensity(Bitmap.DENSITY_NONE);return b;
        }
    }
    private static void check(boolean ok,String message){if(!ok)throw new AssertionError(message);}
    private static void write(Bitmap b,File f)throws IOException{
        try(FileOutputStream out=new FileOutputStream(f)){check(b.compress(Bitmap.CompressFormat.PNG,100,out),"write "+f);}
    }
    static void runDebugCheck(Context c){
        check(BuildConfig.DEBUG,"debug only");
        EquipmentCatalog.State starter=EquipmentCatalog.beginner();
        File dir=new File(c.getCacheDir(),"armor88_qa");check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        Bitmap mask=null;int tested=0;Set<Integer> fingerprints=new HashSet<>();
        try{
            mask=load(c,"allowed.png");int[] allowed=new int[W*H];mask.getPixels(allowed,0,W,0,0,W,H);
            for(EquipmentCatalog.SetType set:EquipmentCatalog.SetType.values()){
                String id=set.id+"_armor";
                EquipmentCatalog.State state=starter.grant(id).equip(ARMOR,id);
                for(int variant=0;variant<2;variant++){
                    EquipmentCatalog.State mixed=state;
                    if(variant==1)mixed=mixed.grant("red_dragon_weapon").equip(EquipmentCatalog.Slot.WEAPON,"red_dragon_weapon")
                        .grant("mithril_headgear").equip(EquipmentCatalog.Slot.HEADGEAR,"mithril_headgear");
                    String persisted=mixed.encode();
                    Bitmap before=HeroHeadgearRenderer.render(c,base(mixed)),after=null;
                    try{
                        after=render(c,mixed);check(after!=null,"missing "+id);
                        check(persisted.equals(mixed.encode()),"render mutated inventory");
                        int[] a=new int[W*H],b=new int[W*H];before.getPixels(a,0,W,0,0,W,H);after.getPixels(b,0,W,0,0,W,H);
                        boolean changed=false;
                        for(int i=0;i<a.length;i++){
                            if((allowed[i]&255)==0)check(a[i]==b[i],"outside torso "+id);
                            else if(a[i]!=b[i])changed=true;
                        }
                        check(changed!=("cloth_armor".equals(id)),"unexpected armor change "+id);
                        if(variant==0){check(fingerprints.add(Arrays.hashCode(b)),"duplicate armor");write(after,new File(dir,set.id+".png"));}
                        if(variant==1&&set==EquipmentCatalog.SetType.RED_DRAGON)write(after,new File(dir,"red_dragon_mixed.png"));
                        tested++;
                    }finally{before.recycle();if(after!=null)after.recycle();}
                }
            }
            check(!supports(starter.unequip(ARMOR))&&render(c,starter.unequip(ARMOR))==null,"unsupported bare torso");
            for(EquipmentCatalog.Slot slot:new EquipmentCatalog.Slot[]{EquipmentCatalog.Slot.CAPE,EquipmentCatalog.Slot.GLOVES,EquipmentCatalog.Slot.BOOTS}){
                EquipmentCatalog.State incomplete=starter.unequip(slot);check(!supports(incomplete)&&render(c,incomplete)==null,"unsupported "+slot);
            }
            check(tested==14&&fingerprints.size()==7,"coverage");
        }catch(IOException e){throw new AssertionError("armor compositor",e);}
        finally{if(mask!=null)mask.recycle();}
        android.util.Log.i("GembladeArmorQA","PASS armor_variants=7 combinations=14 protected_pixels=true exact_cloth=true unsupported_rejected=true");
    }
}
