package com.gemblade.skies;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.os.Looper;
import java.io.*;
import java.nio.charset.StandardCharsets;

/** Fail-closed replacement renderer. Never uses any provisional legacy compositor. */
public final class StrictEquipmentRenderer {
    private static final int W=482,H=498;
    // This is a separate release gate, deliberately not enabled in Build 94.
    // Set true only after independent artwork and actual visual QA are approved.
    private static final boolean INDEPENDENT_ART_APPROVED=false;
    public static boolean releaseReady(Context c)throws IOException{
        if(!INDEPENDENT_ART_APPROVED)return false;
        String approval;
        try(InputStream in=c.getAssets().open(EquipmentReplacementPlan.APPROVAL)){
            ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] buf=new byte[128];int n;
            while((n=in.read(buf))!=-1){out.write(buf,0,n);if(out.size()>256)return false;}
            approval=new String(out.toByteArray(),StandardCharsets.UTF_8).trim();
        }catch(FileNotFoundException e){return false;}
        if(!EquipmentReplacementPlan.APPROVAL_TEXT.equals(approval))return false;
        for(String path:EquipmentReplacementPlan.requiredImages()){
            try(InputStream in=c.getAssets().open(path)){
                BitmapFactory.Options o=new BitmapFactory.Options();o.inJustDecodeBounds=true;o.inScaled=false;
                BitmapFactory.decodeStream(in,null,o);
                if(o.outWidth!=W||o.outHeight!=H)return false;
            }catch(FileNotFoundException e){return false;}
        }
        return true;
    }
    /** Caller owns result. Null means independent art is not approved/available. */
    public static Bitmap render(Context c,EquipmentCatalog.State state)throws IOException{
        if(state==null||!releaseReady(c))return null;
        Bitmap result=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);result.setDensity(Bitmap.DENSITY_NONE);
        boolean success=false;
        try{
            Canvas canvas=new Canvas(result);
            for(EquipmentReplacementPlan.Layer layer:new EquipmentReplacementPlan(state).layers()){
                Bitmap sprite=null;
                try(InputStream in=c.getAssets().open(layer.path)){
                    BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
                    sprite=BitmapFactory.decodeStream(in,null,o);
                    if(sprite==null||sprite.getWidth()!=W||sprite.getHeight()!=H)throw new IOException("Invalid independent layer "+layer.path);
                    sprite.setDensity(Bitmap.DENSITY_NONE);canvas.drawBitmap(sprite,0,0,null);
                }finally{if(sprite!=null)sprite.recycle();}
            }
            success=true;return result;
        }finally{if(!success)result.recycle();}
    }
    static void runDebugCheck(Context c){
        if(!BuildConfig.DEBUG||Looper.myLooper()==Looper.getMainLooper())throw new AssertionError("debug worker only");
        EquipmentReplacementPlan.main(new String[0]);
        try{
            if(releaseReady(c))throw new AssertionError("Unapproved art gate open");
            EquipmentCatalog.State starter=EquipmentCatalog.beginner();
            EquipmentCatalog.State empty=starter;
            for(EquipmentCatalog.Slot slot:EquipmentCatalog.Slot.values())empty=empty.unequip(slot);
            if(render(c,starter)!=null||render(c,empty)!=null)throw new AssertionError("Legacy fallback used");
            for(EquipmentCatalog.Item item:EquipmentCatalog.items()){
                EquipmentCatalog.State state=starter.grant(item.id).equip(item.slot,item.id);
                if(render(c,state)!=null)throw new AssertionError("Unapproved equipment visible "+item.id);
            }
        }catch(IOException e){throw new AssertionError("replacement gate",e);}
        android.util.Log.i("GembladeReplacementQA","PASS logical_replacement=true legacy_overlay_rejected=true release_ready=false; independent artwork pending");
    }
}
