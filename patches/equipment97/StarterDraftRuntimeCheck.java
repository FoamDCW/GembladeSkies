package com.gemblade.skies;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.os.Looper;
import java.io.*;
import java.util.*;

/** Debug-only fitting preview. Not a production renderer or completed art. */
final class StarterDraftRuntimeCheck {
    private static final int W=482,H=498;
    private static final String ROOT="starter_draft97/";
    private static final EquipmentCatalog.Slot[] SLOTS={EquipmentCatalog.Slot.CAPE,EquipmentCatalog.Slot.ARMOR,EquipmentCatalog.Slot.BOOTS,EquipmentCatalog.Slot.WEAPON,EquipmentCatalog.Slot.GLOVES};
    private static String id(EquipmentCatalog.Slot s){return "cloth_"+s.name().toLowerCase(Locale.ROOT);}
    private static void check(boolean ok,String label){if(!ok)throw new AssertionError(label);}
    static Bitmap render(Context c,EquipmentCatalog.State state)throws IOException{
        if(!BuildConfig.DEBUG||state==null)return null;
        for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values()){
            String equipped=state.equipped(slot);
            if(equipped!=null&&(slot==EquipmentCatalog.Slot.HEADGEAR||!id(slot).equals(equipped)))return null;
        }
        Bitmap out=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);out.setDensity(Bitmap.DENSITY_NONE);
        boolean done=false;
        try{
            Canvas canvas=new Canvas(out);
            boolean cape=state.equipped(EquipmentCatalog.Slot.CAPE)!=null;
            for(EquipmentReplacementPlan.Layer layer:new EquipmentReplacementPlan(state).layers()){
                if(layer.slot==EquipmentCatalog.Slot.GLOVES||layer.path.endsWith("hands_grip.webp")||layer.path.endsWith("hands_relaxed.webp")){
                    if(cape)draw(c,canvas,"items/cloth_cape_front.webp");
                }
                String relative=layer.path.substring(EquipmentReplacementPlan.ROOT.length());
                draw(c,canvas,relative);
            }
            done=true;return out;
        }finally{if(!done)out.recycle();}
    }
    private static void draw(Context c,Canvas canvas,String relative)throws IOException{
        try(InputStream in=c.getAssets().open(ROOT+relative)){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,o);
            try{
                if(b==null||b.getWidth()!=W||b.getHeight()!=H)throw new IOException("Missing or invalid draft "+relative);
                b.setDensity(Bitmap.DENSITY_NONE);canvas.drawBitmap(b,0,0,null);
            }finally{if(b!=null)b.recycle();}
        }
    }
    private static int[] pixels(Bitmap b){int[] p=new int[W*H];b.getPixels(p,0,W,0,0,W,H);return p;}
    private static void write(Bitmap b,File dir,String name)throws IOException{
        try(FileOutputStream f=new FileOutputStream(new File(dir,name+".png"))){check(b.compress(Bitmap.CompressFormat.PNG,100,f),"write "+name);}
    }
    private static EquipmentCatalog.State subset(EquipmentCatalog.State s,int bits){
        for(int i=0;i<SLOTS.length;i++)s=(bits&(1<<i))==0?s.unequip(SLOTS[i]):s.grant(id(SLOTS[i])).equip(SLOTS[i],id(SLOTS[i]));
        return s;
    }
    static void run(Context c){
        check(BuildConfig.DEBUG&&Looper.myLooper()!=Looper.getMainLooper(),"debug worker only");
        File dir=new File(c.getCacheDir(),"starter97_qa");check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        EquipmentCatalog.State starter=EquipmentCatalog.beginner(),current=starter;
        Set<Integer> fingerprints=new HashSet<>();
        try{
            check(!StrictEquipmentRenderer.releaseReady(c),"gate open");
            for(int bits=0;bits<32;bits++){
                current=subset(current,bits);
                EquipmentCatalog.State direct=subset(starter,bits);
                String saved=current.encode();
                Bitmap a=render(c,current),b=null;
                try{
                    b=render(c,direct);check(a!=null&&b!=null&&a.sameAs(b),"history-dependent pixels "+bits);
                    check(saved.equals(current.encode()),"state mutation");
                    check(fingerprints.add(Arrays.hashCode(pixels(a))),"duplicate subset "+bits);
                    if(bits==0)write(a,dir,"empty");
                    if(bits==31)write(a,dir,"full");
                    for(int i=0;i<SLOTS.length;i++)if(bits==(31^(1<<i)))write(a,dir,"remove-"+SLOTS[i].name().toLowerCase(Locale.ROOT));
                }finally{if(a!=null)a.recycle();if(b!=null)b.recycle();}
            }
            for(EquipmentCatalog.Item item:EquipmentCatalog.items()){
                if(item.id.startsWith("cloth_"))continue;
                EquipmentCatalog.State unsupported=starter.grant(item.id).equip(item.slot,item.id);
                Bitmap b=render(c,unsupported);
                try{check(b==null,"unexpected fallback "+item.id);}finally{if(b!=null)b.recycle();}
            }
            check(fingerprints.size()==32&&!StrictEquipmentRenderer.releaseReady(c),"coverage or gate");
        }catch(IOException e){throw new AssertionError("starter draft QA",e);}
        android.util.Log.i("GembladeStarterDraftQA","PASS subsets=32 history_independent=true no_legacy_fallback=true release_ready=false");
    }
}
