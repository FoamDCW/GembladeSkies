package com.gemblade.skies;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.IOException;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

/** Provisional weapon + headgear compositor on the approved Beginner body.
 * No substituted complete-set image and no claim of other slot support. */
public final class HeroHeadgearRenderer {
    private static final int W=482,H=498;
    public static boolean supports(EquipmentCatalog.State state){
        return state!=null&&HeroWeaponRenderer.supports(state.unequip(EquipmentCatalog.Slot.HEADGEAR));
    }
    /** Caller owns bitmap. Null means unsupported outfit. */
    public static Bitmap render(Context c,EquipmentCatalog.State state)throws IOException{
        if(!supports(state))return null;
        Bitmap body=HeroWeaponRenderer.render(c,state.unequip(EquipmentCatalog.Slot.HEADGEAR));
        String id=state.equipped(EquipmentCatalog.Slot.HEADGEAR);
        if(id==null)return body;
        Bitmap hat=null,result=null;
        boolean done=false;
        try(InputStream in=c.getAssets().open("headgear_rig/"+id+".webp")){
            BitmapFactory.Options options=new BitmapFactory.Options();
            options.inScaled=false;options.inPreferredConfig=Bitmap.Config.ARGB_8888;
            hat=BitmapFactory.decodeStream(in,null,options);
            if(hat==null||hat.getWidth()!=W||hat.getHeight()!=H)throw new IOException("Invalid headgear layer "+id);
            hat.setDensity(Bitmap.DENSITY_NONE);
            result=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);result.setDensity(Bitmap.DENSITY_NONE);
            Canvas canvas=new Canvas(result);canvas.drawBitmap(body,0,0,null);canvas.drawBitmap(hat,0,0,null);
            done=true;return result;
        }finally{
            body.recycle();if(hat!=null)hat.recycle();if(!done&&result!=null)result.recycle();
        }
    }
    private static void check(boolean ok,String label){if(!ok)throw new AssertionError(label);}
    private static void write(Bitmap b,File file)throws IOException{
        try(FileOutputStream out=new FileOutputStream(file)){
            check(b.compress(Bitmap.CompressFormat.PNG,100,out),"write "+file.getName());
        }
    }
    static void runDebugCheck(Context c){
        check(BuildConfig.DEBUG,"debug only");
        EquipmentCatalog.State starter=EquipmentCatalog.beginner();
        check(EquipmentCatalog.Slot.values().length==6,"six categories only");
        File dir=new File(c.getCacheDir(),"headgear87_qa");check(dir.isDirectory()||dir.mkdirs(),"QA directory");
        int hats=0,combinations=0;
        Set<Integer> fingerprints=new HashSet<>();
        try{
            for(EquipmentCatalog.Item item:EquipmentCatalog.items()){
                if(item.slot!=EquipmentCatalog.Slot.HEADGEAR)continue;
                hats++;
                // Test seven sword choices and the empty weapon slot.
                for(int wi=-1;wi<EquipmentCatalog.SetType.values().length;wi++){
                    EquipmentCatalog.State state=starter.unequip(EquipmentCatalog.Slot.WEAPON);
                    if(wi>=0){
                        String weapon=EquipmentCatalog.SetType.values()[wi].id+"_weapon";
                        state=state.grant(weapon).equip(EquipmentCatalog.Slot.WEAPON,weapon);
                    }
                    state=state.grant(item.id).equip(item.slot,item.id);
                    Bitmap before=HeroWeaponRenderer.render(c,state.unequip(item.slot)),after=null;
                    try{
                        after=render(c,state);check(after!=null,"missing "+item.id);
                        int[] base=new int[W*H],actual=new int[W*H];
                        before.getPixels(base,0,W,0,0,W,H);after.getPixels(actual,0,W,0,0,W,H);
                        // No change anywhere below the headgear zone, including both eyes,
                        // face, cape, hands, sword, armor and boots.
                        boolean changed=false;
                        for(int i=0;i<111*W;i++)if(base[i]!=actual[i]){changed=true;break;}
                        check(changed,"invisible "+item.id);
                        for(int i=111*W;i<base.length;i++)check(base[i]==actual[i],"outside headgear zone "+item.id);
                        if(wi==0){
                            check(fingerprints.add(Arrays.hashCode(actual)),"duplicate headgear");
                            write(after,new File(dir,item.set.id+".png"));
                        }
                        if(item.set==EquipmentCatalog.SetType.RED_DRAGON&&wi==6)write(after,new File(dir,"red_dragon_mixed.png"));
                        combinations++;
                    }finally{if(before!=null)before.recycle();if(after!=null)after.recycle();}
                }
            }
            Bitmap original=HeroWeaponRenderer.render(c,starter),empty=null;
            try{
                empty=render(c,starter);check(empty!=null&&original.sameAs(empty),"no headgear differs");
                write(empty,new File(dir,"none.png"));
            }finally{original.recycle();if(empty!=null)empty.recycle();}
            EquipmentCatalog.State other=starter.grant("iron_armor").equip(EquipmentCatalog.Slot.ARMOR,"iron_armor");
            check(!supports(other)&&render(c,other)==null,"unsupported armor");
            check(hats==5&&combinations==40&&fingerprints.size()==5,"headgear coverage");
        }catch(IOException e){throw new AssertionError("headgear compositor",e);}
        android.util.Log.i("GembladeHeadgearQA","PASS headgear=5 combinations=40 unchanged_below_y111=true no_headgear_exact=true unsupported_rejected=true");
    }
}
