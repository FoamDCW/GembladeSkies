package com.gemblade.skies;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.os.Looper;
import java.io.*;
import java.util.*;

/** Debug-only independent relaxed glove candidate audit, not the production renderer. */
final class RelaxedGloveReplacementQA {
    private static final int W=482,H=498,N=W*H;
    private static final String ROOT="starter_draft97/";
    private static final EquipmentCatalog.Slot G=EquipmentCatalog.Slot.GLOVES;
    private static final EquipmentCatalog.Slot A=EquipmentCatalog.Slot.ARMOR;
    private static void check(boolean b,String msg){if(!b)throw new AssertionError(msg);}
    private static Bitmap load(Context c,String path)throws IOException{
        try(InputStream in=c.getAssets().open(path)){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,o);
            if(b==null||b.getWidth()!=W||b.getHeight()!=H){if(b!=null)b.recycle();throw new IOException("Invalid "+path);}
            b.setDensity(Bitmap.DENSITY_NONE);return b;
        }
    }
    private static int[] pixels(Bitmap b){int[] p=new int[N];b.getPixels(p,0,W,0,0,W,H);return p;}
    private static void draw(Context c,Canvas canvas,String path)throws IOException{
        Bitmap b=load(c,path);try{canvas.drawBitmap(b,0,0,null);}finally{b.recycle();}
    }
    private static String path(String id){return id==null?ROOT+"hands_relaxed.webp":"relaxed_gloves105/"+id+"_relaxed.webp";}
    private static Bitmap render(Context c,EquipmentCatalog.State state)throws IOException{
        if(!BuildConfig.DEBUG||state==null)return null;
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            String id=state.equipped(slot);
            if(id!=null&&slot!=G&&!(slot==A&&id.equals("cloth_armor")))return null;
        }
        Bitmap out=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);out.setDensity(Bitmap.DENSITY_NONE);boolean ok=false;
        try{
            Canvas canvas=new Canvas(out);draw(c,canvas,ROOT+"base_neutral.webp");
            if(state.equipped(A)!=null)draw(c,canvas,ROOT+"items/cloth_armor.webp");
            draw(c,canvas,path(state.equipped(G)));ok=true;return out;
        }finally{if(!ok)out.recycle();}
    }
    private static void change(EquipmentStore store,String id){check(id==null?store.unequip(G):store.equip(G,id),"glove change "+id);}
    static void run(Context c){
        check(BuildConfig.DEBUG&&Looper.myLooper()!=Looper.getMainLooper(),"debug worker");
        SharedPreferences prefs=c.getSharedPreferences("glove105_qa_isolated",Context.MODE_PRIVATE);
        File dir=new File(c.getCacheDir(),"glove105_qa");check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        try{
            check(!StrictEquipmentRenderer.releaseReady(c),"release gate");
            check(prefs.edit().clear().commit(),"clear");
            EquipmentStore store=new EquipmentStore(prefs);check(store.saveCharacterName("GloveAudit"),"profile");
            for(EquipmentCatalog.Slot s:EquipmentCatalog.Slot.values())check(store.unequip(s),"clear slot");
            List<String> ids=new ArrayList<>();ids.add(null);
            for(EquipmentCatalog.SetType set:EquipmentCatalog.SetType.values()){String id=set.id+"_gloves";check(store.grant(id),"grant");ids.add(id);}
            check(ids.size()==8,"set count");
            int owned=store.load().owned().size();int[][][] frames=new int[2][8][];BitSet[] masks=new BitSet[8];
            for(int i=0;i<8;i++){
                Bitmap b=load(c,path(ids.get(i)));
                try{masks[i]=new BitSet(N);int[] p=pixels(b);for(int n=0;n<N;n++)if((p[n]>>>24)!=0)masks[i].set(n);}finally{b.recycle();}
            }
            int pairs=0,transitions=0;
            for(int ar=0;ar<2;ar++){
                check(ar==0?store.unequip(A):store.equip(A,"cloth_armor"),"armor state");
                for(int i=0;i<8;i++){
                    change(store,ids.get(i));EquipmentCatalog.State state=new EquipmentStore(prefs).load();
                    Bitmap b=render(c,state);check(b!=null,"missing frame");
                    try{
                        frames[ar][i]=pixels(b);
                        if(ar==1)try(FileOutputStream f=new FileOutputStream(new File(dir,(i==0?"bare":ids.get(i).substring(0,ids.get(i).length()-7))+".png"))){check(b.compress(Bitmap.CompressFormat.PNG,100,f),"PNG");}
                    }finally{b.recycle();}
                }
                for(int i=0;i<8;i++)for(int j=0;j<8;j++){
                    boolean changed=false;
                    for(int n=0;n<N;n++)if(frames[ar][i][n]!=frames[ar][j][n]){
                        check(masks[i].get(n)||masks[j].get(n),"unrelated pixel");changed=true;
                    }
                    check(changed==(i!=j),"distinct candidate");pairs++;
                    if(ar==1){
                        change(store,ids.get(i));EquipmentCatalog.State before=store.load();change(store,ids.get(j));EquipmentCatalog.State after=new EquipmentStore(prefs).load();
                        check(Objects.equals(after.equipped(G),ids.get(j))&&after.owned().size()==owned,"persisted replacement");
                        for(EquipmentCatalog.Slot s:EquipmentCatalog.Slot.values())if(s!=G)check(Objects.equals(before.equipped(s),after.equipped(s)),"unrelated slot");
                        Bitmap b=render(c,after);check(b!=null,"render");
                        try{check(Arrays.equals(frames[ar][j],pixels(b)),"previous glove retained");}finally{b.recycle();}
                        transitions++;
                    }
                }
            }
            EquipmentCatalog.State armed=store.load().equip(EquipmentCatalog.Slot.WEAPON,"cloth_weapon");
            check(render(c,armed)==null,"unsupported gripping pose fallback");
            check(pairs==128&&transitions==64&&!StrictEquipmentRenderer.releaseReady(c),"coverage");
        }catch(IOException e){throw new AssertionError("relaxed glove candidates",e);}
        finally{check(prefs.edit().clear().commit(),"cleanup isolated profile");}
        android.util.Log.i("GembladeGloveSetsQA","PASS candidates=7 states=16 transitions=64 pixel_pairs=128 release_ready=false");
    }
}
