package com.gemblade.skies;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.os.Looper;
import java.io.*;
import java.util.*;

/** Debug-only independent weapon and glove matrix, never production fallback. */
final class WeaponSetsRuntimeCheck {
    private static final int W=482,H=498,N=W*H;
    private static final String ROOT="starter_draft97/";
    private static final String[] SETS={"bare","cloth","leather","iron","mithril","dragon","crystal_knight","red_dragon"};
    private static final EquipmentCatalog.Slot WEAPON=EquipmentCatalog.Slot.WEAPON,GLOVES=EquipmentCatalog.Slot.GLOVES,ARMOR=EquipmentCatalog.Slot.ARMOR;
    private static void check(boolean ok,String s){if(!ok)throw new AssertionError(s);}
    private static Bitmap load(Context c,String path)throws IOException{
        try(InputStream in=c.getAssets().open(path)){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,o);
            if(b==null||b.getWidth()!=W||b.getHeight()!=H){if(b!=null)b.recycle();throw new IOException("Invalid "+path);}
            b.setDensity(Bitmap.DENSITY_NONE);return b;
        }
    }
    private static String hand(String id,boolean armed){
        String pose=armed?"grip":"relaxed";
        return id==null?ROOT+"hands_"+pose+".webp":(armed?"grip_gloves106/":"relaxed_gloves105/")+id+"_"+pose+".webp";
    }
    private static String weapon(String id){return "weapon_sets107/"+id+".webp";}
    private static int[] pixels(Bitmap b){int[] a=new int[N];b.getPixels(a,0,W,0,0,W,H);return a;}
    private static void draw(Context c,Canvas cv,String path)throws IOException{
        Bitmap b=load(c,path);try{cv.drawBitmap(b,0,0,null);}finally{b.recycle();}
    }
    private static BitSet mask(Context c,String path)throws IOException{
        BitSet bits=new BitSet(N);if(path==null)return bits;
        Bitmap b=load(c,path);try{int[] p=pixels(b);for(int i=0;i<N;i++)if((p[i]>>>24)!=0)bits.set(i);}finally{b.recycle();}return bits;
    }
    private static Bitmap render(Context c,EquipmentCatalog.State s)throws IOException{
        if(!BuildConfig.DEBUG||s==null)return null;
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            String id=s.equipped(slot);
            if(id!=null&&slot!=WEAPON&&slot!=GLOVES&&!(slot==ARMOR&&id.equals("cloth_armor")))return null;
        }
        Bitmap b=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);b.setDensity(Bitmap.DENSITY_NONE);boolean ok=false;
        try{
            Canvas cv=new Canvas(b);draw(c,cv,ROOT+"base_neutral.webp");
            if(s.equipped(ARMOR)!=null)draw(c,cv,ROOT+"items/cloth_armor.webp");
            String w=s.equipped(WEAPON);if(w!=null)draw(c,cv,weapon(w));
            draw(c,cv,hand(s.equipped(GLOVES),w!=null));ok=true;return b;
        }finally{if(!ok)b.recycle();}
    }
    static void run(Context c){
        check(BuildConfig.DEBUG&&Looper.myLooper()!=Looper.getMainLooper(),"debug worker");
        File dir=new File(c.getCacheDir(),"weapon107_qa");check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        try{
            check(!StrictEquipmentRenderer.releaseReady(c),"release gate");
            EquipmentCatalog.State base=EquipmentCatalog.beginner();
            for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values())if(slot!=ARMOR)base=base.unequip(slot);
            for(int i=1;i<8;i++)base=base.grant(SETS[i]+"_weapon").grant(SETS[i]+"_gloves");
            BitSet[] wm=new BitSet[8];wm[0]=mask(c,null);
            for(int i=1;i<8;i++)wm[i]=mask(c,weapon(SETS[i]+"_weapon"));
            int count=0,pairs=0;Set<Integer> signatures=new HashSet<>();
            for(int g=0;g<8;g++){
                String glove=g==0?null:SETS[g]+"_gloves";
                EquipmentCatalog.State current=glove==null?base:base.equip(GLOVES,glove);
                BitSet handMask=mask(c,hand(glove,false));handMask.or(mask(c,hand(glove,true)));
                int[][] frames=new int[8][];
                for(int w=0;w<8;w++){
                    current=w==0?current.unequip(WEAPON):current.equip(WEAPON,SETS[w]+"_weapon");
                    check(Objects.equals(current.equipped(GLOVES),glove),"glove state changed");
                    String saved=current.encode();
                    Bitmap b=render(c,current);check(b!=null,"missing matrix frame");
                    try{
                        frames[w]=pixels(b);check(signatures.add(Arrays.hashCode(frames[w])),"duplicate frame");
                        check(saved.equals(current.encode()),"state changed");
                        if(g==0||g==w&&w!=0){
                            String name=SETS[w]+".png";
                            try(FileOutputStream f=new FileOutputStream(new File(dir,name))){check(b.compress(Bitmap.CompressFormat.PNG,100,f),"PNG");}
                        }
                    }finally{b.recycle();}
                    count++;
                }
                for(int a=0;a<8;a++)for(int b=0;b<8;b++){
                    BitSet allowed=(BitSet)wm[a].clone();allowed.or(wm[b]);if((a==0)!=(b==0))allowed.or(handMask);
                    boolean changed=false;
                    for(int p=0;p<N;p++)if(frames[a][p]!=frames[b][p]){check(allowed.get(p),"foreign pixel change");changed=true;}
                    check(changed==(a!=b),"weapon replacement identity");pairs++;
                }
                current=current.unequip(WEAPON);
                Bitmap cleared=render(c,current);check(cleared!=null,"clear weapon");
                try{check(Arrays.equals(frames[0],pixels(cleared)),"old weapon retained");}finally{cleared.recycle();}
            }
            check(count==64&&pairs==512&&!StrictEquipmentRenderer.releaseReady(c),"coverage");
        }catch(IOException e){throw new AssertionError("weapon matrix",e);}
        android.util.Log.i("GembladeWeaponSetsQA","PASS weapon_candidates=7 states=64 weapon_pairs=512 release_ready=false");
    }
}
