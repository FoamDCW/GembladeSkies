package com.gemblade.skies;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.os.Looper;
import java.io.*;
import java.util.*;

/** Debug candidate-only test of pose selection; never a production fallback. */
final class GripSetsRuntimeCheck {
    private static final int W=482,H=498,N=W*H;
    private static final String ROOT="starter_draft97/";
    private static final String[] SETS={"bare","cloth","leather","iron","mithril","dragon","crystal_knight","red_dragon"};
    private static void check(boolean ok,String s){if(!ok)throw new AssertionError(s);}
    private static Bitmap load(Context c,String p)throws IOException{
        try(InputStream in=c.getAssets().open(p)){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,o);
            if(b==null||b.getWidth()!=W||b.getHeight()!=H){if(b!=null)b.recycle();throw new IOException("Invalid "+p);}
            b.setDensity(Bitmap.DENSITY_NONE);return b;
        }
    }
    private static String path(String s,boolean armed){
        String pose=armed?"grip":"relaxed";
        return s.equals("bare")?ROOT+"hands_"+pose+".webp":(armed?"grip_gloves106/":"relaxed_gloves105/")+s+"_gloves_"+pose+".webp";
    }
    private static int[] pixels(Bitmap b){int[] p=new int[N];b.getPixels(p,0,W,0,0,W,H);return p;}
    private static void draw(Context c,Canvas cv,String p)throws IOException{
        Bitmap b=load(c,p);try{cv.drawBitmap(b,0,0,null);}finally{b.recycle();}
    }
    private static BitSet mask(Context c,String p)throws IOException{
        Bitmap b=load(c,p);try{BitSet bits=new BitSet(N);int[] a=pixels(b);for(int i=0;i<N;i++)if((a[i]>>>24)!=0)bits.set(i);return bits;}finally{b.recycle();}
    }
    private static Bitmap render(Context c,EquipmentCatalog.State state)throws IOException{
        if(!BuildConfig.DEBUG||state==null)return null;
        String s="bare";String glove=state.equipped(EquipmentCatalog.Slot.GLOVES),weapon=state.equipped(EquipmentCatalog.Slot.WEAPON);
        if(weapon!=null&&!weapon.equals("cloth_weapon"))return null;
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            String id=state.equipped(slot);
            if(id!=null&&slot!=EquipmentCatalog.Slot.GLOVES&&slot!=EquipmentCatalog.Slot.WEAPON&&!(slot==EquipmentCatalog.Slot.ARMOR&&id.equals("cloth_armor")))return null;
        }
        if(glove!=null){
            EquipmentCatalog.Item item=EquipmentCatalog.item(glove);
            if(item==null||item.slot!=EquipmentCatalog.Slot.GLOVES)return null;
            s=item.set.id;
        }
        Bitmap b=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);b.setDensity(Bitmap.DENSITY_NONE);boolean ok=false;
        try{
            Canvas cv=new Canvas(b);draw(c,cv,ROOT+"base_neutral.webp");
            if(state.equipped(EquipmentCatalog.Slot.ARMOR)!=null)draw(c,cv,ROOT+"items/cloth_armor.webp");
            if(weapon!=null)draw(c,cv,ROOT+"items/cloth_weapon.webp");
            draw(c,cv,path(s,weapon!=null));ok=true;return b;
        }finally{if(!ok)b.recycle();}
    }
    private static void delta(int[] a,int[] b,BitSet permitted,boolean different){
        boolean changed=false;for(int i=0;i<N;i++)if(a[i]!=b[i]){check(permitted.get(i),"unrelated pixel change");changed=true;}
        check(changed==different,"pose identity");
    }
    static void run(Context c){
        check(BuildConfig.DEBUG&&Looper.myLooper()!=Looper.getMainLooper(),"debug worker");
        File dir=new File(c.getCacheDir(),"grip106_qa");check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        try{
            check(!StrictEquipmentRenderer.releaseReady(c),"gate open");
            EquipmentCatalog.State base=EquipmentCatalog.beginner();
            for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values())if(slot!=EquipmentCatalog.Slot.ARMOR)base=base.unequip(slot);
            int[][][] frames=new int[2][8][];BitSet[][] masks=new BitSet[2][8];
            int pairs=0,poses=0;
            for(int pose=0;pose<2;pose++)for(int i=0;i<SETS.length;i++){
                boolean armed=pose==1;String s=SETS[i];
                EquipmentCatalog.State state=base;
                if(armed)state=state.equip(EquipmentCatalog.Slot.WEAPON,"cloth_weapon");
                if(i!=0){String id=s+"_gloves";state=state.grant(id).equip(EquipmentCatalog.Slot.GLOVES,id);}
                String saved=state.encode();
                masks[pose][i]=mask(c,path(s,armed));Bitmap b=render(c,state);check(b!=null,"missing frame");
                try{
                    frames[pose][i]=pixels(b);
                    check(saved.equals(state.encode()),"state mutation");
                    try(FileOutputStream f=new FileOutputStream(new File(dir,s+"-"+(armed?"grip":"relaxed")+".png"))){check(b.compress(Bitmap.CompressFormat.PNG,100,f),"PNG");}
                }finally{b.recycle();}
            }
            for(int p=0;p<2;p++)for(int a=0;a<8;a++)for(int b=0;b<8;b++){
                BitSet allowed=(BitSet)masks[p][a].clone();allowed.or(masks[p][b]);delta(frames[p][a],frames[p][b],allowed,a!=b);pairs++;
            }
            BitSet sword=mask(c,ROOT+"items/cloth_weapon.webp");
            for(int i=0;i<8;i++){
                BitSet allowed=(BitSet)masks[0][i].clone();allowed.or(masks[1][i]);allowed.or(sword);
                delta(frames[0][i],frames[1][i],allowed,true);poses++;
            }
            EquipmentCatalog.State unsupported=base.grant("iron_weapon").equip(EquipmentCatalog.Slot.WEAPON,"iron_weapon");
            check(render(c,unsupported)==null,"unsupported weapon fallback");
            check(pairs==128&&poses==8&&!StrictEquipmentRenderer.releaseReady(c),"coverage");
        }catch(IOException e){throw new AssertionError("grip sets",e);}
        android.util.Log.i("GembladeGripSetsQA","PASS states=16 glove_pairs=128 pose_pairs=8 release_ready=false");
    }
}
