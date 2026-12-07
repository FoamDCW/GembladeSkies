package com.gemblade.skies;

import android.graphics.*;

/** Stationary reconstructed plate plus independently animated transparent fairy. */
final class FairyLayer {
    private static final int X=65,Y=465,W=250,H=215,NX=32,NY=28;
    private final Bitmap clean,sprite;
    private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final float[] grid=new float[(NX+1)*(NY+1)*2],verts=new float[grid.length];
    private final float[] left=new float[grid.length/2],right=new float[left.length];
    FairyLayer(Bitmap clean,Bitmap sprite){
        this.clean=clean;this.sprite=sprite;
        if(clean.getWidth()!=W||clean.getHeight()!=H||sprite.getWidth()!=W||sprite.getHeight()!=H)
            throw new IllegalArgumentException("Fairy layer dimensions");
        int k=0;
        for(int row=0;row<=NY;row++)for(int col=0;col<=NX;col++){
            float x=X+W*col/(float)NX,y=Y+H*row/(float)NY;
            grid[k*2]=x;grid[k*2+1]=y;
            left[k]=spot(x,y,113,557,39,29);
            right[k]=spot(x,y,291,574,19,17);
            k++;
        }
    }
    private static float spot(float x,float y,float cx,float cy,float rx,float ry){
        float u=(x-cx)/rx,v=(y-cy)/ry;
        float w=Math.max(0,1-u*u-v*v);return w*w*(3-2*w);
    }
    void draw(Canvas canvas,float t){
        // Never translate or deform the background plate.
        canvas.drawBitmap(clean,X,Y,paint);
        float bob=4f*(float)Math.sin(t*1.8f);
        float flutterL=2.8f*(float)Math.sin(t*6.2f);
        float flutterR=2.8f*(float)Math.sin(t*6.2f+.48f);
        for(int k=0;k<left.length;k++){
            verts[2*k]=grid[2*k]+.35f*(left[k]*flutterL-right[k]*flutterR);
            verts[2*k+1]=grid[2*k+1]+bob+left[k]*flutterL+right[k]*flutterR;
        }
        canvas.drawBitmapMesh(sprite,NX,NY,verts,0,null,0,paint);
    }
}
