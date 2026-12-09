package com.gemblade.skies;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Looper;
import java.io.*;
import java.util.*;

 /** Independent draft-only persistence and pixel ownership audit. */
final class StarterRemovalAudit {
    private static final int W=482,H=498,N=W*H;
    private static final String ROOT="starter_draft97/";
    private static final EquipmentCatalog.Slot[] SLOTS={EquipmentCatalog.Slot.CAPE,EquipmentCatalog.Slot.ARMOR,EquipmentCatalog.Slot.BOOTS,EquipmentCatalog.Slot.WEAPON,EquipmentCatalog.Slot.GLOVES};
    private static void check(boolean ok,String label){if(!ok)throw new AssertionError(label);}
    private static String id(EquipmentCatalog.Slot s){return "cloth_"+s.name().toLowerCase(Locale.ROOT);}
    private static int[] render(Context c,EquipmentCatalog.State s)throws IOException{
        Bitmap b=StarterDraftRuntimeCheck.render(c,s);check(b!=null,"unsupported starter state");
        try{int[] p=new int[N];b.getPixels(p,0,W,0,0,W,H);return p;}finally{b.recycle();}
    }
    private static void mask(Context c,BitSet out,String path)throws IOException{
        try(InputStream in=c.getAssets().open(ROOT+path)){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,o);check(b!=null,"missing "+path);
            try{
                check(b.getWidth()==W&&b.getHeight()==H,"mask size "+path);
                int[] p=new int[N];b.getPixels(p,0,W,0,0,W,H);
                for(int i=0;i<N;i++)if((p[i]>>>24)!=0)out.set(i);
            }finally{b.recycle();}
        }
    }
    private static EquipmentCatalog.State expected(int bits){
        EquipmentCatalog.State s=EquipmentCatalog.beginner();
        for(int i=0;i<SLOTS.length;i++)if((bits&(1<<i))==0)s=s.unequip(SLOTS[i]);
        return s;
    }
    private static void toggle(EquipmentStore s,int bit,boolean on){
        check(on?s.equip(SLOTS[bit],id(SLOTS[bit])):s.unequip(SLOTS[bit]),"persist toggle "+SLOTS[bit]);
    }
    static void run(Context c){
        check(BuildConfig.DEBUG&&Looper.myLooper()!=Looper.getMainLooper(),"debug worker");
        SharedPreferences prefs=c.getSharedPreferences("starter102_qa_isolated",Context.MODE_PRIVATE);
        try{
            check(prefs.edit().clear().commit(),"clear isolated profile");
            EquipmentStore store=new EquipmentStore(prefs);
            check(store.saveCharacterName("HeroAudit"),"create audit profile");
            check(!StrictEquipmentRenderer.releaseReady(c),"gate open");
            // Gray-code cycle beginning at all equipped; each successive state changes one slot.
            int[][] frames=new int[32][];
            int previous=31;
            for(int i=0;i<32;i++){
                int bits=31^(i^(i>>1));
                int delta=previous^bits;
                if(i>0){check(Integer.bitCount(delta)==1,"gray transition");int bit=Integer.numberOfTrailingZeros(delta);toggle(store,bit,(bits&(1<<bit))!=0);}
                EquipmentCatalog.State restored=new EquipmentStore(prefs).load();
                check(restored.encode().equals(expected(bits).encode()),"persisted mismatch "+bits);
                check(restored.owned().size()==5,"ownership lost");
                frames[bits]=render(c,restored);
                previous=bits;
            }
            int last=previous^31;check(Integer.bitCount(last)==1,"gray closure");
            toggle(store,Integer.numberOfTrailingZeros(last),true);
            check(Arrays.equals(frames[31],render(c,new EquipmentStore(prefs).load())),"cycle did not restore");
            BitSet[] masks=new BitSet[5];
            for(int i=0;i<5;i++)masks[i]=new BitSet(N);
            mask(c,masks[0],"items/cloth_cape.webp");mask(c,masks[0],"items/cloth_cape_front.webp");
            mask(c,masks[1],"items/cloth_armor.webp");mask(c,masks[2],"items/cloth_boots.webp");
            mask(c,masks[3],"items/cloth_weapon.webp");
            for(String path:new String[]{"items/cloth_gloves_grip.webp","items/cloth_gloves_relaxed.webp","hands_grip.webp","hands_relaxed.webp"})mask(c,masks[4],path);
            // Weapon changes also select the matching hand pose.
            masks[3].or(masks[4]);
            int pairs=0;
            for(int slot=0;slot<5;slot++){
                int min=N,max=0;
                for(int bits=0;bits<32;bits++)if((bits&(1<<slot))==0){
                    int[] a=frames[bits],b=frames[bits|(1<<slot)];int changed=0;
                    for(int p=0;p<N;p++)if(a[p]!=b[p]){
                        check(masks[slot].get(p),"foreign pixel change "+SLOTS[slot]+" state "+bits+" pixel "+p);changed++;
                    }
                    check(changed>0,"invisible equipment change");min=Math.min(min,changed);max=Math.max(max,changed);pairs++;
                }
                toggle(store,slot,false);
                check(Arrays.equals(frames[31^(1<<slot)],render(c,new EquipmentStore(prefs).load())),"remove then load "+SLOTS[slot]);
                toggle(store,slot,true);
                check(Arrays.equals(frames[31],render(c,new EquipmentStore(prefs).load())),"re-equip then load "+SLOTS[slot]);
                android.util.Log.i("GembladeStarterAuditQA",SLOTS[slot]+" pairs=16 changed_min="+min+" changed_max="+max);
            }
            check(pairs==80&&!StrictEquipmentRenderer.releaseReady(c),"coverage or approval gate");
        }catch(IOException e){throw new AssertionError("starter removal audit",e);}
        finally{check(prefs.edit().clear().commit(),"cleanup isolated profile");}
        android.util.Log.i("GembladeStarterAuditQA","PASS persisted_states=32 single_slot_pairs=80 re_equip=5 outside_mask_unchanged=true release_ready=false");
    }
}
