package com.gemblade.skies;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.os.Looper;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Arrays;

/** Debug-only geometry evidence; not the approved replacement renderer. */
final class NeutralDraftRuntimeCheck {
    private static final int W=482,H=498;
    private static Bitmap load(Context c,String name)throws IOException{
        try(InputStream in=c.getAssets().open("neutral_draft96/"+name+".webp")){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,o);
            if(b==null||b.getWidth()!=W||b.getHeight()!=H){if(b!=null)b.recycle();throw new IOException("Invalid draft "+name);}
            b.setDensity(Bitmap.DENSITY_NONE);return b;
        }
    }
    private static int[] pixels(Bitmap b){int[] a=new int[W*H];b.getPixels(a,0,W,0,0,W,H);return a;}
    private static void check(boolean ok,String s){if(!ok)throw new AssertionError(s);}
    static void run(Context c){
        check(BuildConfig.DEBUG&&Looper.myLooper()!=Looper.getMainLooper(),"debug worker only");
        File dir=new File(c.getCacheDir(),"neutral96_qa");check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        Bitmap base=null;
        try{
            check(!StrictEquipmentRenderer.releaseReady(c),"art approval gate");
            base=load(c,"base_neutral");int[] a=pixels(base);int[] first=null;
            for(int y=160;y<H;y++)for(int x=0;x<195;x++)check((a[y*W+x]>>>24)==0,"unexpected legacy silhouette");
            for(String pose:new String[]{"grip","relaxed"}){
                Bitmap hand=load(c,"hands_"+pose),out=null;
                try{
                    int[] h=pixels(hand);int n=0;
                    for(int y=0;y<H;y++)for(int x=0;x<W;x++)if((h[y*W+x]>>>24)!=0){
                        check(y>=265&&y<325,"hand outside region");n++;
                    }
                    check(n>500,"missing hands");
                    out=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);out.setDensity(Bitmap.DENSITY_NONE);
                    Canvas canvas=new Canvas(out);canvas.drawBitmap(base,0,0,null);canvas.drawBitmap(hand,0,0,null);
                    int[] b=pixels(out);
                    for(int i=0;i<b.length;i++)if((h[i]>>>24)==0)check(b[i]==a[i],"unselected region changed");
                    if(first==null)first=b;else check(!Arrays.equals(first,b),"identical poses");
                    try(FileOutputStream f=new FileOutputStream(new File(dir,pose+".png"))){check(out.compress(Bitmap.CompressFormat.PNG,100,f),"write draft");}
                }finally{hand.recycle();if(out!=null)out.recycle();}
            }
            check(!StrictEquipmentRenderer.releaseReady(c),"draft promoted");
        }catch(IOException e){throw new AssertionError("neutral draft QA",e);}
        finally{if(base!=null)base.recycle();}
        android.util.Log.i("GembladeNeutralDraftQA","PASS independent_base=true hand_poses=2 legacy_gate_closed=true");
    }
}
