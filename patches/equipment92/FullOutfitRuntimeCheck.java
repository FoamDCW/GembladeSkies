package com.gemblade.skies;

import android.content.Context;
import android.graphics.Bitmap;
import android.os.Looper;
import android.os.SystemClock;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

/** Isolated debug evidence for actual six-slot compositions, not visual acceptance. */
final class FullOutfitRuntimeCheck {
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
    static void run(Context c){
        check(BuildConfig.DEBUG&&Looper.myLooper()!=Looper.getMainLooper(),"debug worker only");
        File dir=new File(c.getCacheDir(),"outfit92_qa");
        check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        long start=SystemClock.elapsedRealtime();
        Set<String> covered=new HashSet<>();
        Set<Integer> fullFingerprints=new HashSet<>(),mixedFingerprints=new HashSet<>();
        EquipmentCatalog.SetType[] sets=EquipmentCatalog.SetType.values();
        int full=0,mixed=0;
        try{
            for(int mode=0;mode<2;mode++){
                for(int i=0;i<sets.length;i++){
                    EquipmentCatalog.State state=outfit(i,mode==1);
                    String saved=state.encode();
                    EquipmentAppearance appearance=new EquipmentAppearance(state);
                    check(appearance.completeSet()==(mode==0?sets[i]:null),"incorrect set classification "+sets[i].id);
                    check(HeroBootRenderer.supports(state),"unsupported outfit "+sets[i].id);
                    for(EquipmentCatalog.Item item:appearance.equippedItems().values()){
                        check(item.id.equals(state.equipped(item.slot)),"wrong equipped item");
                        if(mode==0)covered.add(item.id);
                    }
                    Bitmap b=HeroBootRenderer.render(c,state);
                    check(b!=null,"missing outfit");
                    try{
                        check(b.getWidth()==482&&b.getHeight()==498,"invalid canvas");
                        int[] pixels=new int[482*498];b.getPixels(pixels,0,482,0,0,482,498);
                        int opaque=0;for(int pixel:pixels)if((pixel>>>24)>128)opaque++;
                        check(opaque>10000,"empty outfit");
                        check(saved.equals(state.encode()),"state mutation");
                        check((mode==0?fullFingerprints:mixedFingerprints).add(Arrays.hashCode(pixels)),"duplicate outfit");
                        if(mode==0&&i==0){
                            Bitmap exact=HeroWeaponRenderer.render(c,EquipmentCatalog.beginner());
                            try{check(exact!=null&&b.sameAs(exact),"Beginner changed");}
                            finally{if(exact!=null)exact.recycle();}
                        }
                        String file=(mode==0?"full-":"mixed-")+sets[i].id+".png";
                        try(FileOutputStream out=new FileOutputStream(new File(dir,file))){
                            check(b.compress(Bitmap.CompressFormat.PNG,100,out),"write "+file);
                        }
                        if(mode==0)full++;else mixed++;
                    }finally{b.recycle();}
                }
            }
            check(full==7&&mixed==7&&covered.size()==40,"coverage");
        }catch(IOException e){throw new AssertionError("full outfit QA",e);}
        android.util.Log.i("GembladeOutfitQA","PASS full_sets=7 mixed_sets=7 items=40 exact_cloth=true state_unchanged=true elapsed_ms="+(SystemClock.elapsedRealtime()-start));
    }
}
