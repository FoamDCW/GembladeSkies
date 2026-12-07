package com.gemblade.skies;

import android.graphics.*;
import android.os.SystemClock;
import android.util.Log;
import java.util.Arrays;

/** Experimental alpha-aware indexed mesh, with conservative device-local pixel gate.
 * The original bitmap mesh is the safe default and remains available on every device.
 */
final class SparseMesh {
    interface Evaluator {void evaluate(float t,float[] dest);}
    private final Bitmap image;
    private final int nx,ny,kind,full,candidate;
    private final float[] tex;
    private final Paint indexedPaint;
    private short[] selected;
    SparseMesh(int kind,Bitmap image,int nx,int ny,float[] grid,Evaluator evaluator){
        this.kind=kind;this.image=image;this.nx=nx;this.ny=ny;full=2*nx*ny;
        int w=image.getWidth(),h=image.getHeight();
        tex=new float[grid.length];
        for(int y=0;y<=ny;y++)for(int x=0;x<=nx;x++){
            int k=2*(y*(nx+1)+x);
            tex[k]=w*x/(float)nx;tex[k+1]=h*y/(float)ny;
        }
        indexedPaint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
        indexedPaint.setShader(new BitmapShader(image,Shader.TileMode.CLAMP,Shader.TileMode.CLAMP));
        int[] pixels=new int[w*h];image.getPixels(pixels,0,w,0,0,w,h);
        short[] a=new short[full*3],b=new short[a.length];
        int n=0;
        for(int y=0;y<ny;y++)for(int x=0;x<nx;x++){
            // Keep a two-texel filter margin. Never remove a cell with nonzero alpha nearby.
            int l=Math.max(0,x*w/nx-2),r=Math.min(w,((x+1)*w+nx-1)/nx+2);
            int t=Math.max(0,y*h/ny-2),bottom=Math.min(h,((y+1)*h+ny-1)/ny+2);
            boolean visible=false;
            for(int yy=t;yy<bottom&&!visible;yy++)for(int xx=l;xx<r;xx++)if((pixels[yy*w+xx]>>>24)!=0){visible=true;break;}
            if(!visible)continue;
            short i=(short)(y*(nx+1)+x),j=(short)(i+1),m=(short)(i+nx+1),q=(short)(m+1);
            a[n]=i;a[n+1]=j;a[n+2]=m;a[n+3]=j;a[n+4]=q;a[n+5]=m;
            b[n]=i;b[n+1]=j;b[n+2]=q;b[n+3]=i;b[n+4]=q;b[n+5]=m;n+=6;
        }
        candidate=n/3;
        String reason="insufficient_saving";
        if(candidate>0&&candidate*100<=full*85){
            long deadline=SystemClock.elapsedRealtimeNanos()+150_000_000L;
            try{
                short[] first=Arrays.copyOf(a,n),second=Arrays.copyOf(b,n);
                if(matches(first,grid,evaluator,deadline)){selected=first;reason="pixel_match";}
                else if(matches(second,grid,evaluator,deadline)){selected=second;reason="pixel_match";}
                else reason="pixel_mismatch_or_budget";
            }catch(RuntimeException|OutOfMemoryError e){selected=null;reason="validation_fallback";}
        }
        Log.i("GembladeSparse","patch="+kind+" full="+full+" candidate="+candidate+" selected="+triangles()+" reason="+reason);
    }
    int triangles(){return selected==null?full:selected.length/3;}
    private void indexed(Canvas c,float[] vertices,short[] indices){
        c.drawVertices(Canvas.VertexMode.TRIANGLES,vertices.length,vertices,0,tex,0,null,0,indices,0,indices.length,indexedPaint);
    }
    private boolean matches(short[] indices,float[] grid,Evaluator evaluator,long deadline){
        if(SystemClock.elapsedRealtimeNanos()>deadline)return false;
        int w=(int)Math.ceil((image.getWidth()+32)*1.25),h=(int)Math.ceil((image.getHeight()+32)*1.25);
        Bitmap original=null,trial=null;
        try{
            original=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);
            trial=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);
            original.setDensity(Bitmap.DENSITY_NONE);trial.setDensity(Bitmap.DENSITY_NONE);
            Canvas c1=new Canvas(original),c2=new Canvas(trial);
            Paint reference=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
            float[] verts=new float[grid.length];
            int[] p1=new int[w*h],p2=new int[w*h];
            for(float scale:new float[]{1f,1.25f}){
                for(float t:new float[]{0f,.31f,1.27f}){
                    for(int background:new int[]{0,0xff17324e}){
                        if(SystemClock.elapsedRealtimeNanos()>deadline)return false;
                        evaluator.evaluate(t,verts);
                        original.eraseColor(background);trial.eraseColor(background);
                        c1.save();c2.save();
                        c1.scale(scale,scale);c2.scale(scale,scale);
                        c1.translate(16-grid[0],16-grid[1]);c2.translate(16-grid[0],16-grid[1]);
                        c1.drawBitmapMesh(image,nx,ny,verts,0,null,0,reference);
                        indexed(c2,verts,indices);
                        c1.restore();c2.restore();
                        original.getPixels(p1,0,w,0,0,w,h);trial.getPixels(p2,0,w,0,0,w,h);
                        if(!Arrays.equals(p1,p2))return false;
                    }
                }
            }
            return true;
        }finally{
            if(original!=null)original.recycle();if(trial!=null)trial.recycle();
        }
    }
    void draw(Canvas c,float[] vertices,Paint reference){
        // Pixel gate exercised software canvas only; never assume a GPU backend is equivalent.
        if(selected!=null&&!c.isHardwareAccelerated()){
            try{indexed(c,vertices,selected);return;}
            catch(RuntimeException e){
                selected=null;Log.w("GembladeSparse","patch="+kind+" runtime fallback",e);
            }
        }
        c.drawBitmapMesh(image,nx,ny,vertices,0,null,0,reference);
    }
}
