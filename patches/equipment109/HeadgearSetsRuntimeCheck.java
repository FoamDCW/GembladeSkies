package com.gemblade.skies;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.os.Looper;
import java.io.*;
import java.util.*;

/** Debug candidate-only headgear fitting check; never production fallback. */
final class HeadgearSetsRuntimeCheck {
    private static final int W=482,H=498,N=W*H;
    private static final String ROOT="starter_draft97/";
    private static final String[] SETS={"bare","iron","mithril","dragon","crystal_knight","red_dragon"};
    private static final EquipmentCatalog.Slot B=EquipmentCatalog.Slot.HEADGEAR,A=EquipmentCatalog.Slot.ARMOR;
    private static void check(boolean ok,String s){if(!ok)throw new AssertionError(s);}
    private static Bitmap load(Context c,String p)throws IOException{
        try(InputStream in=c.getAssets().open(p)){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,o);
            if(b==null||b.getWidth()!=W||b.getHeight()!=H){if(b!=null)b.recycle();throw new IOException("Invalid "+p);}
            b.setDensity(Bitmap.DENSITY_NONE);return b;
        }
    }
    private static String path(String id){return "headgear_sets109/"+id+".webp";}
    private static int[] pixels(Bitmap b){int[] p=new int[N];b.getPixels(p,0,W,0,0,W,H);return p;}
    private static int[] read(Context c,String p)throws IOException{
        Bitmap b=load(c,p);try{return pixels(b);}finally{b.recycle();}
    }
    private static void draw(Context c,Canvas cv,String p)throws IOException{
        Bitmap b=load(c,p);try{cv.drawBitmap(b,0,0,null);}finally{b.recycle();}
    }
    private static Bitmap render(Context c,EquipmentCatalog.State s)throws IOException{
        if(!BuildConfig.DEBUG||s==null)return null;
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            String id=s.equipped(slot);
            if(id!=null&&slot!=B&&!(slot==A&&id.equals("cloth_armor")))return null;
        }
        Bitmap out=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);out.setDensity(Bitmap.DENSITY_NONE);boolean ok=false;
        try{
            Canvas cv=new Canvas(out);draw(c,cv,ROOT+"base_neutral.webp");
            if(s.equipped(A)!=null)draw(c,cv,ROOT+"items/cloth_armor.webp");
            if(s.equipped(B)!=null)draw(c,cv,path(s.equipped(B)));
            draw(c,cv,ROOT+"hands_relaxed.webp");ok=true;return out;
        }finally{if(!ok)out.recycle();}
    }
    static void run(Context c){
        check(BuildConfig.DEBUG&&Looper.myLooper()!=Looper.getMainLooper(),"debug worker");
        File dir=new File(c.getCacheDir(),"headgear109_qa");check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        try{
            check(!StrictEquipmentRenderer.releaseReady(c),"gate open");
            EquipmentCatalog.State base=EquipmentCatalog.beginner();
            for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values())base=base.unequip(slot);
            for(int i=1;i<6;i++)base=base.grant(SETS[i]+"_headgear");
            BitSet[] masks=new BitSet[6];masks[0]=new BitSet(N);
            for(int i=1;i<6;i++){
                int[] p=read(c,path(SETS[i]+"_headgear"));masks[i]=new BitSet(N);
                for(int n=0;n<N;n++)if((p[n]>>>24)!=0){
                    check(n/W>=4&&n/W<114&&n%W>=220&&n%W<380,"headgear out of bounds "+SETS[i]);masks[i].set(n);
                }
                check(!masks[i].isEmpty(),"empty headgear");
            }
            int states=0,pairs=0;
            for(int ar=0;ar<2;ar++){
                EquipmentCatalog.State current=ar==0?base:base.equip(A,"cloth_armor");int[][] frames=new int[6][];
                for(int i=0;i<6;i++){
                    current=i==0?current.unequip(B):current.equip(B,SETS[i]+"_headgear");
                    check(Objects.equals(current.equipped(A),ar==0?null:"cloth_armor"),"armor changed");
                    String saved=current.encode();Bitmap b=render(c,current);check(b!=null,"frame");
                    try{
                        frames[i]=pixels(b);check(saved.equals(current.encode()),"mutated state");
                        if(ar==1)try(FileOutputStream f=new FileOutputStream(new File(dir,SETS[i]+".png"))){check(b.compress(Bitmap.CompressFormat.PNG,100,f),"PNG");}
                    }finally{b.recycle();}
                    states++;
                }
                for(int a=0;a<6;a++)for(int b=0;b<6;b++){
                    BitSet allowed=(BitSet)masks[a].clone();allowed.or(masks[b]);boolean changed=false;
                    for(int p=0;p<N;p++)if(frames[a][p]!=frames[b][p]){check(allowed.get(p),"foreign pixel");changed=true;}
                    check(changed==(a!=b),"headgear identity");pairs++;
                }
                current=current.unequip(B);Bitmap cleared=render(c,current);check(cleared!=null,"remove");
                try{check(Arrays.equals(frames[0],pixels(cleared)),"old headgear retained");}finally{cleared.recycle();}
            }
            check(states==12&&pairs==72&&!StrictEquipmentRenderer.releaseReady(c),"coverage");
        }catch(IOException e){throw new AssertionError("headgear sets",e);}
        android.util.Log.i("GembladeHeadgearSetsQA","PASS candidates=5 states=12 headgear_pairs=72 release_ready=false");
    }
}
