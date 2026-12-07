package com.gemblade.skies;

import android.graphics.*;

/** Single source of scene geometry for title, initial loading, game loading and atmospheric FX. */
final class SceneBands {
    private final Rect topSrc=new Rect(0,0,864,410),castSrc=new Rect(0,410,864,935),bottomSrc=new Rect(0,935,864,1536),nativeSrc=new Rect(0,0,864,525);
    private final Rect topDst=new Rect(),bottomDst=new Rect();
    private final RectF castDst=new RectF();
    static float scale(int width){return width/864f;}
    static float left(int width){return (width-864*scale(width))*.5f;}
    static int top(TitleLayout.Fit fit,int width,int height){
        int h=Math.round(525*scale(width));
        return Math.max(0,Math.min(height-h,Math.round(fit.y()+672.5f*fit.scale()-h*.5f)));
    }
    static int bottom(TitleLayout.Fit fit,int width,int height){return top(fit,width,height)+Math.round(525*scale(width));}
    void draw(Canvas c,Bitmap scene,Bitmap nativeBand,TitleLayout.Fit fit,int width,int height,Paint p){
        if(fit.scale()<=0)return;
        int a=top(fit,width,height),b=bottom(fit,width,height);
        p.setColor(Color.WHITE);p.setAlpha(255);p.setShader(null);p.setAntiAlias(false);
        topDst.set(0,0,width,a);bottomDst.set(0,b,width,height);
        castDst.set(left(width),a,left(width)+864*scale(width),b);
        c.drawBitmap(scene,topSrc,topDst,p);
        c.drawBitmap(nativeBand!=null?nativeBand:scene,nativeBand!=null?nativeSrc:castSrc,castDst,p);
        c.drawBitmap(scene,bottomSrc,bottomDst,p);
        p.setAntiAlias(true);
    }
    static void drawGameFx(Canvas c,GameLoadingAtmosphere fx,float time,TitleLayout.Fit fit,int width,int height){
        final int a=top(fit,width,height),b=bottom(fit,width,height);
        for(int band=0;band<3;band++){
            int sy=band==0?0:band==1?410:935,ey=band==0?410:band==1?935:1536;
            int dy=band==0?0:band==1?a:b,ed=band==0?a:band==1?b:height;
            if(ed<=dy)continue;
            c.save();c.clipRect(0,dy,width,ed);c.translate(0,dy);c.scale(scale(width),(ed-dy)/(float)(ey-sy));c.translate(0,-sy);
            fx.drawBand(c,time,band);c.restore();
        }
    }
    static void verifyAligned(Bitmap title,Bitmap game){
        if(!BuildConfig.DEBUG)return;
        if(title.getWidth()!=864||title.getHeight()!=1536||game.getWidth()!=864||game.getHeight()!=1536)throw new AssertionError("Scene dimension mismatch");
        int[] first=new int[864],second=new int[864];
        int rows=0;
        for(int y=0;y<1536;y++){
            if(y>=350&&y<1010)continue;
            title.getPixels(first,0,864,0,y,864,1);game.getPixels(second,0,864,0,y,864,1);
            if(!java.util.Arrays.equals(first,second))throw new AssertionError("Unchanged scene row differs "+y);
            rows++;
        }
        android.util.Log.i("GembladeSharedScene","PASS width=864 height=1536 shared_rows="+rows);
    }
}
